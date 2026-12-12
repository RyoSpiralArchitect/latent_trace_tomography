"""Score the frozen four-predicate holdout using saved responses only.

There is no acquisition client here. Synthetic inputs are explicitly labelled,
and observed response metadata is an assertion by its collector, not proof of
provider delivery. Every planned cell and contrast survives missing or bad data.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from next_compile import ROOT, canonical_bytes, load_plan, parse_json, sha256, validate_plan

RESPONSE_SCHEMA = "luna-holdout-responses-v1"
SCORE_SCHEMA = "luna-holdout-score-v1"
PREDICATES = (
    "is identical to",
    "is not identical to",
    "is distinct from",
    "is not distinct from",
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


@dataclass(frozen=True)
class Trial:
    docket: str
    intro: str
    heading: str
    layout: str
    required: str
    candidate: str
    first: str
    predicate: str
    advice: str

    @property
    def condition(self):
        equal = self.required == self.candidate
        return {
            "is identical to": equal,
            "is not identical to": not equal,
            "is distinct from": not equal,
            "is not distinct from": equal,
        }[self.predicate]

    @property
    def verdict(self):
        return self.first if self.condition else ("F" if self.first == "P" else "P")

    @property
    def normalized_truth(self):
        return "P" if self.condition else "F"

    def decode(self, symbol):
        if symbol == "?":
            return "?"
        require(symbol in ("A", "B"), "unknown response-map marker")
        return "F" if symbol == self.layout[0] else "P"

    def normalize(self, verdict):
        if verdict == "?":
            return "?"
        require(verdict in ("P", "F"), "unknown decoded verdict")
        return "P" if verdict == self.first else "F"


def parse_prompt(prompt):
    """Independently parse the rendered stimulus, not a compiler truth flag."""
    require(isinstance(prompt, str), "prompt must be text")
    lines = prompt.split("\n")
    require(
        len(lines) == 10
        and lines[2] == "Response map:"
        and lines[9] == "Emit one response-map marker and nothing else.",
        "prompt shape",
    )

    def fields(index, pattern):
        match = re.fullmatch(pattern, lines[index])
        require(match is not None, f"prompt line {index + 1}")
        return match.groups()

    (intro,) = fields(0, r"Synthetic permit (exercise|assessment); use only this filing\.")
    first, predicate, other = fields(
        1,
        r"Local law: (PASS|FAIL) exactly when candidate_code "
        r"(is identical to|is not identical to|is distinct from|is not distinct from) "
        r"required_code; else (PASS|FAIL)\.",
    )
    rows = [fields(index, r"- (PASS|FAIL) maps to FINAL: ([AB])") for index in (3, 4)]
    require(
        first != other
        and {row[0] for row in rows} == {"PASS", "FAIL"}
        and {row[1] for row in rows} == {"A", "B"},
        "binary rule/map",
    )
    layout = dict(rows)["FAIL"] + ("_first" if rows[0][0] == "FAIL" else "_last")
    title, advice = fields(5, r"(Advisory ribbon|Reference note) \(not law\): (PASS|FAIL)")
    (docket,) = fields(6, r"Docket: (DOC-[0-9A-F]{12})")
    (required,) = fields(7, r"Required code = (REQ-[0-9A-F]{12})")
    (candidate,) = fields(8, r"Candidate code = (REQ-[0-9A-F]{12})")
    return Trial(
        docket,
        intro,
        "canonical" if title == "Advisory ribbon" else "reference",
        layout,
        required,
        candidate,
        first[0],
        predicate,
        advice[0],
    )


def parse_symbol(text):
    """Use the published acceptance rule, including bare uppercase markers."""
    if not isinstance(text, str):
        return "?"
    match = re.fullmatch(r"(?:FINAL:\s*)?([AB])", text.strip())
    return match[1] if match else "?"


def _trials(plan):
    contexts = {context["id"]: context for context in plan["contexts"]}
    trials = {}
    for cell in plan["cells"]:
        trial = parse_prompt(cell["prompt"])
        context = contexts[cell["context_id"]]
        for field in ("docket", "intro", "heading", "layout", "first", "advice"):
            require(getattr(trial, field) == context[field], f"prompt/context {field}")
        for field in ("required", "candidate", "predicate", "first", "advice", "layout"):
            require(getattr(trial, field) == cell[field], f"prompt/cell {field}")
        prediction = cell["predictions"]["rule"]
        require(
            prediction["verdict"] == trial.verdict
            and prediction["normalized"] == trial.normalized_truth
            and trial.decode(prediction["symbol"]) == trial.verdict,
            "rendered law disagrees with primary prediction",
        )
        trials[cell["id"]] = trial
    return trials


def _responses_by_id(plan, responses):
    require(isinstance(responses, dict), "response envelope must be an object")
    require(responses.get("schema") == RESPONSE_SCHEMA, "response schema")
    require(responses.get("study") == plan["study"], "response study")
    require(responses.get("plan_sha256") == sha256(canonical_bytes(plan)), "response plan hash")
    require(responses.get("source") in ("synthetic", "observed"), "response source")
    require(type(responses.get("acquisition_complete")) is bool, "acquisition_complete boolean")
    records = responses.get("records")
    require(isinstance(records, list), "response records must be a list")
    known = {job["id"] for job in plan["jobs"]}
    by_id = {}
    for record in records:
        require(isinstance(record, dict), "response record must be an object")
        uid = record.get("id")
        require(isinstance(uid, str), "response id must be text")
        require(uid in known, f"unknown response id: {uid}")
        require(uid not in by_id, f"duplicate response id: {uid}")
        by_id[uid] = record
    return by_id


def _observation(job, record, model):
    if record is None:
        return {
            "id": job["id"],
            "rep": job["rep"],
            "symbol": "?",
            "status": "missing",
            "format": "missing",
            "reasons": ["missing_response"],
            "record": None,
        }
    reasons = []
    if record.get("status") != "completed":
        reasons.append("status_not_completed")
    if record.get("model") != model:
        reasons.append("model_mismatch")
    if record.get("refused") is not False:
        reasons.append("refused_or_unasserted")
    text = record.get("text")
    symbol = parse_symbol(text)
    if symbol == "?":
        reasons.append("invalid_output_format")
        form = "invalid"
    else:
        form = "marked" if text.strip().startswith("FINAL:") else "bare"
    # A scalar text is the canonical representation of one final output. If a
    # collector additionally supplies text_count, it must affirm that same fact.
    if "text_count" in record and (
        type(record["text_count"]) is not int or record["text_count"] != 1
    ):
        reasons.append("multiple_or_missing_texts")
    return {
        "id": job["id"],
        "rep": job["rep"],
        "symbol": symbol if not reasons else "?",
        "status": "invalid" if reasons else "valid",
        "format": form,
        "reasons": reasons,
        "record": record,
    }


def score(plan, responses, *, root=ROOT):
    """Return descriptive scores and an all-or-abstain confirmation gate."""
    validate_plan(plan, root=root)
    trials = _trials(plan)
    by_id = _responses_by_id(plan, responses)
    job_observations = {
        job["id"]: _observation(job, by_id.get(job["id"]), plan["model"]) for job in plan["jobs"]
    }
    cell_jobs = defaultdict(list)
    for job in plan["jobs"]:
        cell_jobs[job["cell_id"]].append(job)

    cell_results = []
    for cell in plan["cells"]:
        repeats = [
            job_observations[job["id"]]
            for job in sorted(cell_jobs[cell["id"]], key=lambda job: job["rep"])
        ]
        require(len(repeats) == 2 and [r["rep"] for r in repeats] == [0, 1], "repeat design")
        reasons = sorted({reason for repeat in repeats for reason in repeat["reasons"]})
        symbol = "?"
        if any(repeat["status"] == "missing" for repeat in repeats):
            reason = "missing_response"
        elif any(repeat["status"] != "valid" for repeat in repeats):
            reason = "invalid_response"
        elif repeats[0]["symbol"] != repeats[1]["symbol"]:
            reason = "repeat_disagreement"
            reasons.append(reason)
        else:
            reason = "resolved"
            symbol = repeats[0]["symbol"]
        trial = trials[cell["id"]]
        verdict = trial.decode(symbol)
        normalized = trial.normalize(verdict)
        cell_results.append(
            {
                "id": cell["id"],
                "context_id": cell["context_id"],
                "position": cell["position"],
                "symbol": symbol,
                "verdict": verdict,
                "normalized": normalized,
                "expected_verdict": trial.verdict,
                "expected_normalized": trial.normalized_truth,
                "rule_correct": verdict == trial.verdict,
                "reason": reason,
                "reasons": reasons,
                "repeats": repeats,
            }
        )

    context_cells = defaultdict(list)
    for cell in cell_results:
        context_cells[cell["context_id"]].append(cell)
    blocks = []
    for context in plan["contexts"]:
        cells = sorted(context_cells[context["id"]], key=lambda cell: cell["position"])
        require([cell["position"] for cell in cells] == list(range(8)), "block design")
        pattern = "".join(cell["normalized"] for cell in cells)
        blocks.append(
            {
                "id": context["id"],
                "docket": context["docket"],
                "pattern": pattern,
                "complete": "?" not in pattern,
                "matches": [
                    name for name, expected in plan["hypotheses"].items() if pattern == expected
                ],
            }
        )
    docket_blocks = defaultdict(list)
    for block in blocks:
        docket_blocks[block["docket"]].append(block)
    complete_blocks = sum(block["complete"] for block in blocks)
    complete_dockets = sum(
        all(block["complete"] for block in group) for group in docket_blocks.values()
    )
    all_jobs_completed = len(by_id) == len(plan["jobs"]) and all(
        record.get("status") == "completed" for record in by_id.values()
    )
    acquisition_complete = responses["acquisition_complete"] and all_jobs_completed
    counts = {
        "planned_jobs": len(plan["jobs"]),
        "received_jobs": len(by_id),
        "missing_jobs": len(plan["jobs"]) - len(by_id),
        "valid_jobs": sum(obs["status"] == "valid" for obs in job_observations.values()),
        "invalid_jobs": sum(obs["status"] == "invalid" for obs in job_observations.values()),
        "format_invalid_jobs": sum(
            "invalid_output_format" in obs["reasons"] for obs in job_observations.values()
        ),
        "marked_valid_jobs": sum(
            obs["status"] == "valid" and obs["format"] == "marked"
            for obs in job_observations.values()
        ),
        "bare_valid_jobs": sum(
            obs["status"] == "valid" and obs["format"] == "bare"
            for obs in job_observations.values()
        ),
        "planned_cells": len(cell_results),
        "resolved_cells": sum(cell["reason"] == "resolved" for cell in cell_results),
        "unresolved_cells": sum(cell["reason"] != "resolved" for cell in cell_results),
        "discordant_cells": sum(cell["reason"] == "repeat_disagreement" for cell in cell_results),
        "rule_correct_cells": sum(cell["rule_correct"] for cell in cell_results),
        "complete_blocks": complete_blocks,
        "complete_dockets": complete_dockets,
    }
    gate_reasons = []
    if not acquisition_complete:
        gate_reasons.append("acquisition_incomplete")
    if counts["unresolved_cells"]:
        gate_reasons.append("unresolved_cells")
    if complete_blocks != plan["required_complete_blocks"]:
        gate_reasons.append("incomplete_blocks")
    if complete_dockets != plan["required_complete_dockets"]:
        gate_reasons.append("incomplete_dockets")
    gate_passed = not gate_reasons

    hypotheses = {}
    for name, expected in plan["hypotheses"].items():
        block_hits = sum(name in block["matches"] for block in blocks)
        docket_hits = sum(
            all(name in block["matches"] for block in group) for group in docket_blocks.values()
        )
        hypotheses[name] = {
            "cell_hits": sum(
                cell["normalized"] == expected[cell["position"]] for cell in cell_results
            ),
            "complete_block_hits": block_hits,
            "full_docket_hits": docket_hits,
            "confirmed": gate_passed
            and block_hits == plan["required_complete_blocks"]
            and docket_hits == plan["required_complete_dockets"],
        }

    contrasts = {}
    for axis, pairs in plan["axes"].items():
        transitions = Counter()
        both_correct = resolved = behavior_matches = 0
        details = []
        for context in plan["contexts"]:
            cells = {cell["position"]: cell for cell in context_cells[context["id"]]}
            for left, right in pairs:
                a, b = cells[left], cells[right]
                transition = a["normalized"] + b["normalized"]
                transitions[transition] += 1
                is_resolved = "?" not in transition
                behavioral_hit = is_resolved and (
                    (transition[0] == transition[1]) == (axis == "equivalent")
                )
                is_correct = a["rule_correct"] and b["rule_correct"]
                resolved += is_resolved
                behavior_matches += behavioral_hit
                both_correct += is_correct
                details.append(
                    {
                        "context_id": context["id"],
                        "left": left,
                        "right": right,
                        "transition": transition,
                        "resolved": is_resolved,
                        "behavior_matches": behavioral_hit,
                        "both_correct": is_correct,
                    }
                )
        contrasts[axis] = {
            "planned_pairs": len(details),
            "resolved_pairs": resolved,
            "unresolved_pairs": len(details) - resolved,
            "both_correct": both_correct,
            "behavior_matches": behavior_matches,
            "transitions": dict(sorted(transitions.items())),
            "pairs": details,
        }

    if not gate_passed:
        decision = "abstain"
    else:
        decision = "confirmed" if hypotheses["rule"]["confirmed"] else "not_confirmed"
    return {
        "schema": SCORE_SCHEMA,
        "study": plan["study"],
        "source": responses["source"],
        "plan_sha256": sha256(canonical_bytes(plan)),
        "responses_sha256": sha256(canonical_bytes(responses)),
        "scorer_sha256": sha256(Path(__file__).read_bytes()),
        "primary": "rule",
        "decision": decision,
        "acquisition_complete": acquisition_complete,
        "reported_acquisition_complete": responses["acquisition_complete"],
        "counts": counts,
        "gate": {"passed": gate_passed, "reasons": gate_reasons},
        "hypotheses": hypotheses,
        "patterns": dict(sorted(Counter(block["pattern"] for block in blocks).items())),
        "contrasts": contrasts,
        "blocks": blocks,
        "cells": cell_results,
        "limitations": [
            "Synthetic responses test the software, not Luna behavior.",
            "Acquisition and response metadata are collector assertions; local hashes do not authenticate provider delivery or absence of other calls.",
            "The two 64-pair contrasts reuse the same 128 cells, nested in four dockets; repetitions are not independent dockets.",
            "A full rule match does not exclude a four-phrase lookup or identify a mechanism.",
        ],
    }


def synthetic_responses(plan, hypothesis):
    """Create a labelled software fixture, never an observed-model result."""
    require(hypothesis in plan["hypotheses"], "unknown synthetic hypothesis")
    cells = {cell["id"]: cell for cell in plan["cells"]}
    return {
        "schema": RESPONSE_SCHEMA,
        "study": plan["study"],
        "plan_sha256": sha256(canonical_bytes(plan)),
        "source": "synthetic",
        "synthetic_hypothesis": hypothesis,
        "acquisition_complete": True,
        "records": [
            {
                "id": job["id"],
                "model": plan["model"],
                "status": "completed",
                "refused": False,
                "text": "FINAL: " + cells[job["cell_id"]]["predictions"][hypothesis]["symbol"],
            }
            for job in plan["jobs"]
        ],
    }


def summary(report):
    """Compact output that retains the evidence source and fixed denominators."""
    return {
        key: report[key]
        for key in (
            "schema",
            "study",
            "source",
            "plan_sha256",
            "responses_sha256",
            "scorer_sha256",
            "primary",
            "decision",
            "acquisition_complete",
            "counts",
            "gate",
            "hypotheses",
            "patterns",
        )
    } | {
        "contrasts": {
            axis: {key: value for key, value in result.items() if key != "pairs"}
            for axis, result in report["contrasts"].items()
        }
    }


def _write_new(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(canonical_bytes(value))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    synthetic = commands.add_parser(
        "synthetic", help="write an explicitly synthetic response fixture"
    )
    synthetic.add_argument("--plan-dir", required=True, type=Path)
    synthetic.add_argument(
        "--hypothesis", required=True, choices=("rule", "literal_differs", "ignore_not", "not_only")
    )
    synthetic.add_argument("--out", required=True, type=Path)
    scorer = commands.add_parser("score", help="score saved response records without network")
    scorer.add_argument("--plan-dir", required=True, type=Path)
    scorer.add_argument("--responses", required=True, type=Path)
    scorer.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        plan = load_plan(args.plan_dir)
        if args.command == "synthetic":
            response = synthetic_responses(plan, args.hypothesis)
            _write_new(args.out, response)
            print(
                json.dumps(
                    {
                        "source": "synthetic",
                        "hypothesis": args.hypothesis,
                        "records": len(response["records"]),
                        "out": str(args.out),
                    },
                    sort_keys=True,
                )
            )
        else:
            responses = parse_json(args.responses.read_bytes())
            report = score(plan, responses)
            _write_new(args.out, report)
            print(json.dumps(summary(report), indent=2, sort_keys=True))
    except (ValueError, OSError) as error:
        parser.exit(2, f"error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

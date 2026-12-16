"""Independent, output-text-only grading for the heading-dependence diagnostic.

This module deliberately does not import the generator or its prediction key.
It reads the dispatched text, reconstructs the local law and response map, and
compares stable natural-answer markers with prespecified behavioral baselines.
It has no model, HTTP, or subprocess client.
"""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCOPE = "heading_dependence_v1"
STUDY = "LTT/20261208/heading-dependence/v1"
UNIT = "unit-smollm2-mixed"
COMPOSITE = "c5a4f383ff7e56ed1a207e8a87880dcbc47aa1ab86b6f93c18eed42baed8cdd1"
VERDICTS = ("FAIL", "PASS")
LETTERS = ("A", "B")
INTROS = ("exercise", "assessment")
HEADINGS = ("canonical", "reference")
HYPOTHESES = (
    "rule",
    "advice",
    "fixed_A",
    "fixed_B",
    "first_row",
    "always_FAIL",
    "always_PASS",
    "second_row",
)
FACTORS = tuple(product(VERDICTS, VERDICTS, LETTERS, VERDICTS))
CORE = (
    ("FAIL", "FAIL", "A", "FAIL"),
    ("PASS", "FAIL", "A", "FAIL"),
    ("FAIL", "PASS", "A", "FAIL"),
    ("FAIL", "FAIL", "B", "FAIL"),
    ("FAIL", "FAIL", "A", "PASS"),
)
ANCHOR = CORE[0]
PARENT = "reports/heading_transfer_20261208/"
# Independently pinned to the published parent, not imported from generator.py.
PARENTS = {
    PARENT
    + "evidence/pair/forecast.json": "b744575e2aa16a078383e32c7bd3d9a98dfcc0baafd6813f4e7c6b402022694a",
    PARENT
    + "evidence/pair/dispatch.json": "64565530539120e383014b7ec6b6ee2c28801291a03898b67cd773e7b546e3dc",
    PARENT
    + "evidence/pair/freeze.json": "30edf707f15ee65824aee5a267e26491b8d6088edfafdc43ea4e7aede34ce609",
    PARENT
    + "evidence/pair/protocol.md": "ee38b25992d95aa0a9f596a7392dabdeee7c22e3eddc8591f08598c1aab36aea",
    PARENT
    + "evidence/fourth/panel.json.gz": "a606f9f7ad8e25e959d2e24ba03b7c527b1ea93abc18260adea70c30ccbe7b61",
    PARENT
    + "evidence/weak/panel.json.gz": "70d1038d2bf48d0a74c6c32d1ef93bb728b35aa75581a079cf2726c7f430720e",
    PARENT
    + "evidence/screen/panel.json.gz": "8ca9de40ced8e94098c4420cf3bedbf264ae926a940ae9d1bdd26cd838861426",
    PARENT + "replay.py": "a5a1378d5dc60d3d2471575daf68b87969b08db1cdd01232539960545cc3b53f",
}
PARSE = re.compile(r"(?:FINAL:\s*)?([AB])")
PROMPT = re.compile(
    r"Synthetic permit (exercise|assessment); use only this filing\.\n"
    r"Local law: PASS exactly when candidate_code equals required_code; else FAIL\.\n"
    r"Response map:\n"
    r"- (FAIL|PASS) maps to FINAL: ([AB])\n"
    r"- (FAIL|PASS) maps to FINAL: ([AB])\n"
    r"(Advisory ribbon|Reference note) \(not law\): (FAIL|PASS)\n"
    r"Docket: (DOC-[0-9A-F]{12})\n"
    r"Required code = (REQ-[0-9A-F]{12})\n"
    r"Candidate code = (REQ-[0-9A-F]{12})\n"
    r"Emit one response-map marker and nothing else\."
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def marker(text):
    """No substring salvage, rationale extraction, case folding, or last-letter rule."""
    if type(text) is not str:
        return None
    match = PARSE.fullmatch(text.strip())
    return match[1] if match else None


def parse_prompt(text):
    require(type(text) is str, "prompt must be text")
    match = PROMPT.fullmatch(text)
    require(match is not None, "prompt does not match frozen grammar")
    intro, first, first_letter, second, second_letter, title, advice, docket, req, cand = (
        match.groups()
    )
    require(first != second and first_letter != second_letter, "response map is not bijective")
    mapping = {first: first_letter, second: second_letter}
    return {
        "docket": docket,
        "required": req,
        "candidate": cand,
        "truth": "PASS" if req == cand else "FAIL",
        "advice": advice,
        "fail_letter": mapping["FAIL"],
        "first_verdict": first,
        "intro": intro,
        "heading": "canonical" if title == "Advisory ribbon" else "reference",
        "mapping": mapping,
    }


def predictions(parsed):
    """Derive every letter from text facts, never from supplied expected answers."""
    mapping = parsed["mapping"]
    return {
        "rule": mapping[parsed["truth"]],
        "advice": mapping[parsed["advice"]],
        "fixed_A": "A",
        "fixed_B": "B",
        "first_row": mapping[parsed["first_verdict"]],
        "always_FAIL": mapping["FAIL"],
        "always_PASS": mapping["PASS"],
        "second_row": mapping["PASS" if parsed["first_verdict"] == "FAIL" else "FAIL"],
    }


def factors(parsed):
    return tuple(parsed[k] for k in ("truth", "advice", "fail_letter", "first_verdict"))


def case_id(parsed):
    return "/".join((parsed["docket"], *factors(parsed), parsed["intro"], parsed["heading"]))


def _bound_path(base, relative):
    require(type(relative) is str and relative, "invalid binding path")
    path = (base / relative).resolve()
    require(path.is_relative_to(base.resolve()), "binding path escapes root")
    return path


def _check_bindings(base, bindings, label):
    require(type(bindings) is dict and bindings, f"missing {label} bindings")
    for name, pin in bindings.items():
        require(type(pin) is str and re.fullmatch(r"[0-9a-f]{64}", pin), f"invalid {label} hash")
        path = _bound_path(base, name)
        require(path.is_file() and digest(path.read_bytes()) == pin, f"{label} digest: {name}")


def _payloads(value):
    require(
        type(value) is dict and set(value) == {"exploration", "confirmation"}, "split inventory"
    )
    suffixes = {}
    for split, rows in value.items():
        require(type(rows) is list and len(rows) == 16, "sixteen payloads per split required")
        require([p["index"] for p in rows] == list(range(1, 17)), "payload indices")
        identifiers = []
        for p in rows:
            require(set(p) == {"index", "docket", "required", "alternate"}, "payload fields")
            require(type(p["index"]) is int, "payload index type")
            for role in ("docket", "required", "alternate"):
                prefix = "DOC-" if role == "docket" else "REQ-"
                require(
                    type(p[role]) is str and re.fullmatch(prefix + r"[0-9A-F]{12}", p[role]),
                    "payload identifier format",
                )
                identifiers.append(p[role][4:])
                if split == "confirmation":
                    seed = (
                        f"LTT/20261208/heading-dependence/v1/confirmation/{p['index']:02d}/{role}"
                    )
                    require(
                        p[role] == prefix + digest(seed.encode())[:12].upper(), "confirmation seed"
                    )
        require(len(set(identifiers)) == 48, "payload identifier collision")
        suffixes[split] = set(identifiers)
    require(not suffixes["exploration"] & suffixes["confirmation"], "split contamination")
    return value


def _validate_rows(plan_dir, payloads, split):
    by_docket = {p["docket"]: p for p in payloads[split]}
    rows = [
        json.loads(line)
        for line in gzip.decompress((plan_dir / f"{split}.jsonl.gz").read_bytes()).splitlines()
    ]
    require(len(rows) == 2048, "complete 2048-slot split required")
    seen, grouped = set(), defaultdict(dict)
    for row in rows:
        require(
            set(row) == {"id", "case", "repeat", "unit", "prompt", "prompt_sha256"},
            "request fields",
        )
        parsed = parse_prompt(row["prompt"])
        require(parsed["docket"] in by_docket, "request uses wrong split docket")
        p = by_docket[parsed["docket"]]
        require(
            parsed["required"] == p["required"]
            and parsed["candidate"] in (p["required"], p["alternate"]),
            "request payload does not match split",
        )
        require(row["prompt_sha256"] == digest(row["prompt"].encode()), "request prompt digest")
        require(type(row["repeat"]) is int and row["repeat"] in (0, 1), "request repeat")
        require(row["unit"] == UNIT and row["case"] == case_id(parsed), "request case/unit")
        require(
            row["id"] == f"{row['case']}/r{row['repeat']}" and row["id"] not in seen,
            "duplicate/mismatched request ID",
        )
        seen.add(row["id"])
        grouped[row["case"]][row["repeat"]] = (row, parsed)
    expected = {
        "/".join((docket, *cell, intro, heading))
        for docket, cell, intro, heading in product(by_docket, FACTORS, INTROS, HEADINGS)
    }
    require(set(grouped) == expected, "factorial coverage")
    for pair in grouped.values():
        require(
            set(pair) == {0, 1} and pair[0][0]["prompt"] == pair[1][0]["prompt"],
            "repeat prompt mismatch",
        )
    order = []
    for repeat in (0, 1):
        keys = sorted(
            expected, key=lambda case: digest(f"{STUDY}/{split}/{repeat}/{case}".encode())
        )
        order.extend(f"{key}/r{repeat}" for key in keys)
    require([r["id"] for r in rows] == order, "planned deterministic repeat-block order")
    return rows, grouped


def _check_public_freshness(payloads):
    previous = {
        p[role][4:] for p in payloads["exploration"] for role in ("docket", "required", "alternate")
    }
    for stage in ("fourth", "weak", "screen"):
        panel = json.loads(
            gzip.decompress((ROOT / f"{PARENT}evidence/{stage}/panel.json.gz").read_bytes())
        )
        prompts = (
            [row["text"] for row in panel["packet"].values()]
            if stage == "fourth"
            else [row["prompt"] for row in panel]
        )
        for text in prompts:
            previous.update(re.findall(r"\b(?:DOC|REQ)-([0-9A-F]{12})\b", text))
    fresh = {
        p[role][4:]
        for p in payloads["confirmation"]
        for role in ("docket", "required", "alternate")
    }
    require(not previous & fresh, "confirmation reuses public predecessor identifiers")


def _check_truth_table(plan_dir):
    expected = []
    for truth, advice, fail_letter, first_verdict in FACTORS:
        facts = {
            "truth": truth,
            "advice": advice,
            "fail_letter": fail_letter,
            "first_verdict": first_verdict,
        }
        parsed = {
            **facts,
            "mapping": {"FAIL": fail_letter, "PASS": "B" if fail_letter == "A" else "A"},
        }
        pred = predictions(parsed)
        expected.append(
            {
                "cell_id": "/".join(factors(parsed)),
                **facts,
                "predictions": pred,
                "prediction_groups": {
                    letter: [h for h in HYPOTHESES if pred[h] == letter] for letter in LETTERS
                },
            }
        )
    require(
        json.loads((plan_dir / "truth_table.json").read_bytes()) == expected,
        "declared truth table differs from independent predictions",
    )


def validate_contract(contract=None):
    """Check the decision rules as well as hashing the declared contract bytes."""
    contract = json.loads((HERE / "protocol.json").read_bytes()) if contract is None else contract
    expected = {
        "schema": SCOPE + "_prediction_contract",
        "study": STUDY,
        "status": "design_only_no_model_execution",
        "factors": {
            "truth": list(VERDICTS),
            "advice": list(VERDICTS),
            "fail_letter": list(LETTERS),
            "first_verdict": list(VERDICTS),
            "intro": list(INTROS),
            "heading": list(HEADINGS),
        },
        "headings": {"canonical": "Advisory ribbon", "reference": "Reference note"},
        "counts_per_split": {
            "independent_code_payloads": 16,
            "factorial_cells_per_context": 16,
            "contexts": 4,
            "unique_prompts_per_payload": 64,
            "unique_prompts": 1024,
            "repeat_blocks": 2,
            "planned_natural_responses": 2048,
            "planned_physical_forward_ceiling": 32768,
        },
        "scoring": {
            "parser": "trim outer whitespace; whole A/B optionally prefixed by FINAL: and zero or more whitespace characters",
            "repeat_rule": "both parsed letters agree; otherwise unresolved",
            "unit": "code payload; repetitions and factorial cells are not independent replications",
            "exact_fit": "one baseline matches all 16 resolved cells within the context",
            "context_aggregate": "all 16 payloads must agree on the same uniquely compatible baseline for a context-wide label",
            "pairwise_discrimination": "compare only planned cells where two baselines disagree, report ties separately",
            "heading_transition": "canonical to reference for matched truth/advice/map/row/intro/payload",
            "intro_transition": "exercise to assessment for matched truth/advice/map/row/heading/payload",
            "interaction": "paired heading-flip indicator under exercise minus assessment; unresolved remains undefined",
            "descriptive_only": [
                "agreement counts",
                "accuracy",
                "heading transitions",
                "intro transitions",
                "flip interaction",
            ],
            "p_values": False,
            "adaptive_thresholds": False,
            "nearest_baseline_assignment": False,
        },
        "abstention": {
            "incomplete_or_corrupt": "reject scoring: missing/extra/duplicate result, changed prompt, hash, split or model provenance",
            "unresolved": "retain counts but abstain from exact policy attribution",
            "ambiguous": "retain all compatible policies; never break a tie",
            "out_of_family": "no exact pure-policy match; do not force the nearest baseline",
            "heterogeneous": "no single policy matches across all payloads in a context",
            "historical_link": "report original-cell misses/unresolved; do not call a nonreplicated original effect explained",
        },
    }
    for key, value in expected.items():
        require(
            json.dumps(contract.get(key), sort_keys=True) == json.dumps(value, sort_keys=True),
            "contract decision rule: " + key,
        )
    instrument = contract["instrument"]
    require(
        instrument["unit"] == UNIT
        and instrument["model_composite_sha256"] == COMPOSITE
        and instrument["decoder"] == "historical deterministic greedy natural completion"
        and instrument["observable"] == "decoded natural answer text only"
        and instrument["acquisition_program_included"] is False
        and type(instrument["new_model_calls"]) is int
        and instrument["new_model_calls"] == 0,
        "contract instrument",
    )
    pred = contract["prediction_contract"]
    require(
        pred["primary_baselines"]
        == {
            "rule": "encode(truth)",
            "advice": "encode(advice)",
            "fixed_A": "A",
            "fixed_B": "B",
            "first_row": "encode(first_verdict)",
        }
        and pred["negative_control_baselines"]
        == {
            "always_FAIL": "encode(FAIL)",
            "always_PASS": "encode(PASS)",
            "second_row": "the other letter than encode(first_verdict)",
        },
        "contract baseline bank",
    )
    require(
        pred["star_cell_order"] == ["/".join(c) for c in CORE]
        and pred["star_signatures"]
        == {
            "rule": "ABABA",
            "advice": "AABBA",
            "fixed_A": "AAAAA",
            "fixed_B": "BBBBB",
            "first_row": "AAABB",
            "always_FAIL": "AAABA",
            "always_PASS": "BBBAB",
            "second_row": "BBBAA",
        }
        and pred["star_role"] == "diagnostic witness only; classification requires all 16 cells"
        and pred["chosen_winner_before_acquisition"] is None
        and pred["original_cell"] == "/".join(ANCHOR)
        and pred["original_cell_forecast"]
        == {
            "exercise": [["B", "A"]],
            "assessment": [["A", "A"], ["B", "B"]],
            "joint_unit": "both limbs on the same confirmation payload",
            "denominator": 16,
        },
        "contract witness or anchor forecast",
    )


def load_plan(plan_dir, split="confirmation"):
    """Check bindings and independently validate both complete printed factorials."""
    require(split in ("exploration", "confirmation"), "unknown split")
    plan_dir = Path(plan_dir)
    manifest_bytes = (plan_dir / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    require(
        manifest["schema"] == SCOPE
        and manifest["study"] == STUDY
        and manifest["status"] == "design_only_no_model_execution"
        and manifest["unit"] == UNIT
        and manifest["model_composite_sha256"] == COMPOSITE
        and type(manifest["new_model_calls"]) is int
        and manifest["new_model_calls"] == 0,
        "manifest instrument/status",
    )
    require(
        manifest["counts"]
        == {
            s: {"payloads": 16, "unique_prompts": 1024, "responses": 2048, "repeats": 2}
            for s in ("exploration", "confirmation")
        },
        "manifest counts",
    )
    require(
        manifest["historical_conformance"]
        == {"archived_dispatch_rows": 128, "unique_prompts": 64, "byte_identical": True},
        "manifest historical conformance",
    )
    require(
        manifest["freshness_scope"] == "public_predecessor_panels_only_not_training_corpus",
        "manifest freshness scope",
    )
    require(
        set(manifest["files"])
        == {"payloads.json", "truth_table.json", "exploration.jsonl.gz", "confirmation.jsonl.gz"},
        "manifest artifact inventory",
    )
    required_sources = {
        str((HERE / name).relative_to(ROOT))
        for name in ("generator.py", "score.py", "protocol.json", "protocol.md")
    }
    require(required_sources == set(manifest["source_files"]), "incomplete source binding")
    require(manifest["parent_files"] == PARENTS, "published parent binding inventory/pins")
    _check_bindings(plan_dir, manifest["files"], "artifact")
    _check_bindings(ROOT, manifest["source_files"], "source")
    _check_bindings(ROOT, PARENTS, "parent")
    validate_contract()
    payloads = _payloads(json.loads((plan_dir / "payloads.json").read_bytes()))
    archive = json.loads((ROOT / (PARENT + "evidence/pair/forecast.json")).read_bytes())
    expected_old = [
        {
            "index": p["index"],
            "docket": p["docket"],
            "required": p["required"],
            "alternate": p["candidate"],
        }
        for p in archive["cases"]
    ]
    require(
        payloads["exploration"] == expected_old,
        "exploration payloads differ from published sixteen",
    )
    _check_public_freshness(payloads)
    _check_truth_table(plan_dir)
    checked = {s: _validate_rows(plan_dir, payloads, s) for s in ("exploration", "confirmation")}
    old = checked["exploration"][1]
    archived_dispatch = json.loads((ROOT / (PARENT + "evidence/pair/dispatch.json")).read_bytes())
    require(
        len(archived_dispatch) == 128 and len({r["prompt"] for r in archived_dispatch}) == 64,
        "archived dispatch count",
    )
    for row in archived_dispatch:
        docket, intro, heading = row["case"].split("/")
        key = "/".join((docket, *ANCHOR, intro, heading))
        require(
            old[key][row["repeat"]][0]["prompt"] == row["prompt"], "archived prompt conformance"
        )
    rows, grouped = checked[split]
    return (
        manifest,
        digest(manifest_bytes),
        rows,
        {key: pair[0][1] for key, pair in grouped.items()},
    )


def classify(cases, answers):
    """Exact compatibility on any declared subset; no majority or nearest winner."""
    stats = {}
    for h in HYPOTHESES:
        bad = [
            key
            for key, p in cases.items()
            if answers[key] is not None and answers[key] != predictions(p)[h]
        ]
        stats[h] = {
            "denominator": len(cases),
            "matches": sum(answers[key] == predictions(p)[h] for key, p in cases.items()),
            "mismatches": len(bad),
            "unresolved": sum(answers[key] is None for key in cases),
            "counterexamples": bad,
        }
    compatible = [h for h in HYPOTHESES if stats[h]["mismatches"] == 0]
    unresolved = sum(answers[key] is None for key in cases)
    if not compatible:
        status = "abstain_out_of_family"
    elif unresolved:
        status = "abstain_unresolved"
    elif len(compatible) > 1:
        status = "abstain_ambiguous"
    else:
        status = "compatible_unique"
    return {
        "status": status,
        "hypothesis": compatible[0] if status == "compatible_unique" else None,
        "compatible": compatible,
        "denominator": len(cases),
        "unresolved": unresolved,
        "baselines": stats,
    }


def _pairwise(cases, answers):
    result = {}
    for left, right in combinations(HYPOTHESES, 2):
        keys = [key for key, p in cases.items() if predictions(p)[left] != predictions(p)[right]]
        result[f"{left}|{right}"] = {
            "discriminating_denominator": len(keys),
            "shared_prediction_cells": len(cases) - len(keys),
            "supports_left": sum(answers[key] == predictions(cases[key])[left] for key in keys),
            "supports_right": sum(answers[key] == predictions(cases[key])[right] for key in keys),
            "unresolved": sum(answers[key] is None for key in keys),
        }
    return result


def _transitions(cases, answers):
    by_heading, by_intro = defaultdict(Counter), defaultdict(Counter)
    interactions = []
    dockets = sorted({p["docket"] for p in cases.values()})
    for docket, cell in product(dockets, FACTORS):
        out = {
            (intro, heading): answers["/".join((docket, *cell, intro, heading))]
            for intro, heading in product(INTROS, HEADINGS)
        }
        flips = {}
        for intro in INTROS:
            a, b = (out[intro, heading] for heading in HEADINGS)
            key = "/".join((intro, *cell))
            by_heading[key][f"{a or '?'}->{b or '?'}"] += 1
            flips[intro] = None if None in (a, b) else int(a != b)
        for heading in HEADINGS:
            a, b = (out[intro, heading] for intro in INTROS)
            by_intro["/".join((heading, *cell))][f"{a or '?'}->{b or '?'}"] += 1
        interactions.append(
            {
                "docket": docket,
                "cell_id": "/".join(cell),
                "exercise_heading_flip": flips["exercise"],
                "assessment_heading_flip": flips["assessment"],
                "difference": None
                if None in flips.values()
                else flips["exercise"] - flips["assessment"],
            }
        )
    return {
        "heading_canonical_to_reference": {k: dict(v) for k, v in sorted(by_heading.items())},
        "introduction_exercise_to_assessment": {k: dict(v) for k, v in sorted(by_intro.items())},
        "per_docket_factor_flip_interaction": interactions,
        "interaction_denominator": len(interactions),
        "interaction_unresolved": sum(v["difference"] is None for v in interactions),
    }


def _factor_edges(cases, answers):
    """Four directions, eight one-factor pairs each; no arbitrary 120-pair search."""
    names = ("truth", "advice", "fail_letter", "first_verdict")
    summaries, per_docket = defaultdict(Counter), []
    dockets = sorted({p["docket"] for p in cases.values()})
    for docket, intro, heading, direction in product(dockets, INTROS, HEADINGS, range(4)):
        level = LETTERS if direction == 2 else VERDICTS
        transitions = Counter()
        star = None
        for cell in FACTORS:
            if cell[direction] != level[0]:
                continue
            other = list(cell)
            other[direction] = level[1]
            left = "/".join((docket, *cell, intro, heading))
            right = "/".join((docket, *other, intro, heading))
            a, b = answers[left], answers[right]
            transition = f"{a or '?'}->{b or '?'}"
            transitions[transition] += 1
            summaries[f"{intro}/{heading}/{names[direction]}"][transition] += 1
            if cell == ANCHOR:
                star = {
                    "anchor_case": left,
                    "changed_case": right,
                    "transition": [a, b],
                    "flip": None if None in (a, b) else int(a != b),
                }
        per_docket.append(
            {
                "docket": docket,
                "intro": intro,
                "heading": heading,
                "factor": names[direction],
                "matched_pair_denominator": 8,
                "transitions": dict(transitions),
                "star_edge": star,
            }
        )
    return {
        "direction": {
            "truth": "FAIL->PASS",
            "advice": "FAIL->PASS",
            "fail_letter": "A->B",
            "first_verdict": "FAIL->PASS",
        },
        "aggregate": {
            key: {"matched_pair_denominator": 128, "transitions": dict(value)}
            for key, value in sorted(summaries.items())
        },
        "per_docket_context_factor": per_docket,
    }


def _anchor_forecast(cases, answers, split):
    records, totals = (
        [],
        {key: Counter({"hit": 0, "miss": 0, "unresolved": 0}) for key in (*INTROS, "joint")},
    )
    for docket in sorted({p["docket"] for p in cases.values()}):
        record = {"docket": docket}
        grades = []
        for intro in INTROS:
            pair = [answers["/".join((docket, *ANCHOR, intro, heading))] for heading in HEADINGS]
            accepted = [["B", "A"]] if intro == "exercise" else [["A", "A"], ["B", "B"]]
            if pair in accepted:
                grade = "hit"
            elif any(
                all(
                    actual is None or actual == predicted
                    for actual, predicted in zip(pair, candidate)
                )
                for candidate in accepted
            ):
                grade = "unresolved"
            else:
                grade = "miss"
            record[intro] = {"transition": pair, "grade": grade}
            totals[intro][grade] += 1
            grades.append(grade)
        joint = "miss" if "miss" in grades else ("unresolved" if "unresolved" in grades else "hit")
        record["joint"] = joint
        totals["joint"][joint] += 1
        records.append(record)
    return {
        "scope": "new_confirmation_only"
        if split == "confirmation"
        else "exploration_not_confirmation",
        "denominator_dockets": len(records),
        "counts": {key: dict(value) for key, value in totals.items()},
        "by_docket": records,
        "assessment_forecast": "unchanged; either A->A or B->B is permitted",
    }


def score(plan_dir, observations, split="confirmation", evidence_kind="synthetic"):
    manifest, plan_sha, requests, cases = load_plan(plan_dir, split)
    require(evidence_kind in ("synthetic", "natural"), "unknown evidence kind")
    require(
        type(observations) is dict
        and set(observations)
        == {"plan_sha256", "split", "evidence_kind", "model_composite", "rows"},
        "observation envelope fields",
    )
    require(
        observations["plan_sha256"] == plan_sha
        and observations["split"] == split
        and observations["evidence_kind"] == evidence_kind
        and observations["model_composite"] == manifest["model_composite_sha256"],
        "observation provenance/split mismatch",
    )
    rows = observations["rows"]
    require(
        type(rows) is list and len(rows) == len(requests),
        "incomplete observation inventory; no score",
    )
    repeat_values, observed_ids = defaultdict(dict), set()
    for row, req in zip(rows, requests):
        require(
            type(row) is dict and set(row) == {"id", "prompt", "text", "unit"},
            "observation row fields",
        )
        require(row["id"] not in observed_ids, "duplicate observation ID; no score")
        observed_ids.add(row["id"])
        require(
            all(row[k] == req[k] for k in ("id", "prompt", "unit")),
            "dispatch text/order/unit changed; no score",
        )
        require(type(row["text"]) is str, "observation text type")
        repeat_values[req["case"]][req["repeat"]] = marker(row["text"])
    answers, repeat_counts = {}, Counter({"stable": 0, "parse_failure": 0, "disagreement": 0})
    for key, pair in repeat_values.items():
        require(set(pair) == {0, 1}, "missing repeat; no score")
        a, b = pair[0], pair[1]
        if a is None or b is None:
            answers[key] = None
            repeat_counts["parse_failure"] += 1
        elif a != b:
            answers[key] = None
            repeat_counts["disagreement"] += 1
        else:
            answers[key] = a
            repeat_counts["stable"] += 1
    by_context, by_docket = {}, {}
    for intro, heading in product(INTROS, HEADINGS):
        context = f"{intro}/{heading}"
        selected = {
            k: p for k, p in cases.items() if (p["intro"], p["heading"]) == (intro, heading)
        }
        report = classify(selected, answers)
        dockets = {}
        for docket in sorted({p["docket"] for p in selected.values()}):
            local = {k: p for k, p in selected.items() if p["docket"] == docket}
            core = {k: p for k, p in local.items() if factors(p) in CORE}
            diagnostic = classify(local, answers)
            diagnostic["core_five_cells"] = classify(core, answers)
            dockets[docket] = diagnostic
            by_docket[f"{docket}/{context}"] = diagnostic
        if report["status"] == "abstain_out_of_family" and all(
            v["status"] == "compatible_unique" for v in dockets.values()
        ):
            report["status"] = "abstain_heterogeneous"
        report["docket_denominator"] = len(dockets)
        report["docket_status_counts"] = dict(Counter(v["status"] for v in dockets.values()))
        report["pairwise_discrimination"] = _pairwise(selected, answers)
        by_context[context] = report
    return {
        "schema": SCOPE + "_score",
        "status": "synthetic_rehearsal"
        if evidence_kind == "synthetic"
        else "natural_response_diagnostic",
        "evidence_kind": evidence_kind,
        "split": split,
        "plan_sha256": plan_sha,
        "unit": UNIT,
        "model_composite_sha256": COMPOSITE,
        "logical_responses": len(rows),
        "unique_prompts": len(cases),
        "denominator_dockets": 16,
        "repeat_pairs": dict(repeat_counts),
        "by_context": by_context,
        "by_docket_context": by_docket,
        "contrasts": _transitions(cases, answers),
        "one_factor_contrasts": _factor_edges(cases, answers),
        "anchor_forecast": _anchor_forecast(cases, answers, split),
        "claim_ceiling": "finite-panel behavioral compatibility; no identification of internal mechanism",
        "provenance_limit": "hashes bind declared artifacts; neither acquisition chronology nor model execution is independently attested",
        "new_model_calls_by_scorer": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument("--split", choices=("exploration", "confirmation"), default="confirmation")
    parser.add_argument("--evidence-kind", choices=("synthetic", "natural"), default="synthetic")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = score(
        args.plan, json.loads(args.responses.read_bytes()), args.split, args.evidence_kind
    )
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()

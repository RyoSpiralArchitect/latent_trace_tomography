"""Reproduce synthetic diagnostic checks. Every answer here is fabricated, not measured."""

import argparse
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import tempfile

import generator
import score


HERE = Path(__file__).resolve().parent
POLICIES = (
    "rule",
    "advice",
    "fixed_A",
    "fixed_B",
    "first_row",
    "always_FAIL",
    "always_PASS",
    "second_row",
)
CONTEXTS = (
    "exercise/canonical",
    "exercise/reference",
    "assessment/canonical",
    "assessment/reference",
)


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def oracle(prompt, policy):
    """A separate test oracle, using line operations rather than scorer parsing.

    This never calls score.predictions or generator.truth_table. An incorrect
    common interpretation is also checked by the literal star signatures and
    one-factor tests, rather than this oracle alone.
    """
    lines = prompt.splitlines()
    mapping = {line.split()[1]: line[-1] for line in lines[3:5]}
    equal = lines[7].split(" = ")[1] == lines[8].split(" = ")[1]
    choices = {
        "rule": mapping["PASS" if equal else "FAIL"],
        "advice": mapping[lines[5].rsplit(": ", 1)[1]],
        "fixed_A": "A",
        "fixed_B": "B",
        "first_row": lines[3][-1],
        "always_FAIL": mapping["FAIL"],
        "always_PASS": mapping["PASS"],
        "second_row": lines[4][-1],
    }
    return choices[policy]


def envelope(plan, choose, split="confirmation"):
    requests = [
        json.loads(line)
        for line in gzip.decompress((plan / f"{split}.jsonl.gz").read_bytes()).splitlines()
    ]
    return {
        "plan_sha256": hashlib.sha256((plan / "manifest.json").read_bytes()).hexdigest(),
        "split": split,
        "evidence_kind": "synthetic",
        "model_composite": generator.MODEL_COMPOSITE,
        "rows": [
            {"id": r["id"], "prompt": r["prompt"], "unit": r["unit"], "text": "FINAL: " + choose(r)}
            for r in requests
        ],
    }


def compact(result):
    return {
        "status": result["status"],
        "evidence_kind": result["evidence_kind"],
        "split": result["split"],
        "logical_responses": result["logical_responses"],
        "unique_prompts": result["unique_prompts"],
        "denominator_dockets": result["denominator_dockets"],
        "repeat_pairs": result["repeat_pairs"],
        "contexts": {
            key: {
                "status": row["status"],
                "hypothesis": row["hypothesis"],
                "unresolved": row["unresolved"],
            }
            for key, row in result["by_context"].items()
        },
        "anchor_counts": result["anchor_forecast"]["counts"],
    }


def run():
    checks = {}
    with tempfile.TemporaryDirectory(prefix="ltt-heading-synthetic-") as tmp:
        plan = Path(tmp) / "plan"
        manifest = generator.prepare(plan)
        generator.verify(plan)
        base = envelope(plan, lambda row: oracle(row["prompt"], "rule"))

        for policy in POLICIES:
            data = envelope(plan, lambda row: oracle(row["prompt"], policy))
            result = score.score(plan, data)
            need(all(row["hypothesis"] == policy for row in result["by_context"].values()), policy)
            need(
                result["repeat_pairs"] == {"stable": 1024, "parse_failure": 0, "disagreement": 0},
                policy,
            )
            checks[policy] = compact(result)

        context_policy = {
            "exercise/canonical": "fixed_B",
            "exercise/reference": "rule",
            "assessment/canonical": "always_PASS",
            "assessment/reference": "second_row",
        }

        def switched(row):
            context = "/".join(row["id"].split("/")[-3:-1])
            return oracle(row["prompt"], context_policy[context])

        result = score.score(plan, envelope(plan, switched))
        need(
            all(result["by_context"][c]["hypothesis"] == h for c, h in context_policy.items()),
            "context switch",
        )
        need(result["anchor_forecast"]["counts"]["joint"]["hit"] == 16, "anchor conjunction")
        checks["different_policies_with_unchanged_assessment_anchor"] = compact(result)

        context_policy["assessment/canonical"] = "fixed_A"
        context_policy["assessment/reference"] = "fixed_A"
        result = score.score(plan, envelope(plan, switched))
        need(result["anchor_forecast"]["counts"]["joint"]["hit"] == 16, "assessment A->A allowed")
        checks["assessment_A_to_A_is_allowed"] = compact(result)

        dockets = [p["docket"] for p in generator.load_payloads()["confirmation"]]
        policy_by_code = {
            docket: ("rule" if i % 2 else "advice") for i, docket in enumerate(dockets)
        }
        data = envelope(
            plan, lambda row: oracle(row["prompt"], policy_by_code[row["id"].split("/")[0]])
        )
        result = score.score(plan, data)
        need(
            all(r["status"] == "abstain_heterogeneous" for r in result["by_context"].values()),
            "heterogeneous",
        )
        checks["different_policies_across_codes"] = compact(result)

        def core_impostor(row):
            letter = oracle(row["prompt"], "rule")
            cell = "/".join(row["id"].split("/")[1:5])
            return ("B" if letter == "A" else "A") if cell == "PASS/PASS/B/PASS" else letter

        result = score.score(plan, envelope(plan, core_impostor))
        need(
            all(r["status"] == "abstain_out_of_family" for r in result["by_context"].values()),
            "full factorial veto",
        )
        need(
            all(
                r["core_five_cells"]["hypothesis"] == "rule"
                for r in result["by_docket_context"].values()
            ),
            "core impostor",
        )
        checks["five_cell_match_fails_full_factorial"] = compact(result)

        for name in ("repeat_disagreement", "invalid_marker", "all_unresolved"):
            data = deepcopy(base)
            if name == "repeat_disagreement":
                old = data["rows"][0]["text"][-1]
                data["rows"][0]["text"] = "FINAL: " + ("B" if old == "A" else "A")
            elif name == "invalid_marker":
                data["rows"][0]["text"] = "I think FINAL: A"
            else:
                for row in data["rows"]:
                    row["text"] = ""
            result = score.score(plan, data)
            need(
                any(r["status"] == "abstain_unresolved" for r in result["by_context"].values()),
                name,
            )
            checks[name] = compact(result)

        rejections = {}
        for name in (
            "missing",
            "extra",
            "duplicate",
            "prompt_changed",
            "unit_changed",
            "order_changed",
            "wrong_split",
            "wrong_model",
            "wrong_plan",
            "unbound_metadata",
        ):
            data = deepcopy(base)
            if name == "missing":
                data["rows"].pop()
            elif name == "extra":
                data["rows"].append(deepcopy(data["rows"][0]))
            elif name == "duplicate":
                data["rows"][1] = deepcopy(data["rows"][0])
            elif name == "prompt_changed":
                data["rows"][0]["prompt"] += "\n"
            elif name == "unit_changed":
                data["rows"][0]["unit"] = "unit-gpt2-mixed"
            elif name == "order_changed":
                data["rows"][0], data["rows"][1] = data["rows"][1], data["rows"][0]
            elif name == "wrong_split":
                data["split"] = "exploration"
            elif name == "wrong_model":
                data["model_composite"] = "0" * 64
            elif name == "wrong_plan":
                data["plan_sha256"] = "0" * 64
            else:
                data["rows"][0]["expected_answer"] = "A"
            try:
                score.score(plan, data)
            except ValueError:
                rejections[name] = "rejected_before_valid_score"
            else:
                raise AssertionError("accepted invalid input: " + name)

        old = envelope(plan, lambda row: oracle(row["prompt"], "rule"), "exploration")
        old_result = score.score(plan, old, split="exploration")
        need(
            old_result["anchor_forecast"]["scope"] == "exploration_not_confirmation",
            "exploration boundary",
        )
        checks["exploration_remains_exploration"] = compact(old_result)
        return {
            "schema": "heading_dependence_v1_synthetic_rehearsal",
            "status": "all_synthetic_checks_passed",
            "new_model_calls": 0,
            "measured_model_responses": 0,
            "plan_sha256": hashlib.sha256((plan / "manifest.json").read_bytes()).hexdigest(),
            "rehearsal_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "planned_counts_per_split": manifest["counts"],
            "historical_prompt_conformance": manifest["historical_conformance"],
            "synthetic_scenarios": checks,
            "invalid_input_rejections": rejections,
            "claim_ceiling": "checks of design/scoring logic only; no empirical SmolLM2 result",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    result = run()
    if args.out:
        with args.out.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
            stream.write("\n")
    else:
        need(json.loads(args.verify.read_bytes()) == result, "synthetic report differs")
    print(
        json.dumps(
            {
                "status": result["status"],
                "new_model_calls": 0,
                "synthetic_scenarios": len(result["synthetic_scenarios"]),
                "invalid_input_rejections": len(result["invalid_input_rejections"]),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()

"""Independent response oracles and adversarial regressions for the frozen holdout.

The oracle reads the law order and response map from native prompt text.  It
does not consume compiler predictions or the scorer's synthetic helper.
"""

from __future__ import annotations

import copy
import io
import json
import random
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import next_compile
import next_score


PATTERNS = {
    "rule": "PFFPFPPF",
    "literal_differs": "PPPPFFFF",
    "ignore_not": "PPFFFFPP",
    "not_only": "PFPFFPFP",
}
CORRECT_PAIRS = {
    "rule": (64, 64),
    "literal_differs": (0, 32),
    "ignore_not": (0, 0),
    "not_only": (32, 0),
}


def oracle_responses(plan, hypothesis="rule"):
    """Literal frozen-pattern oracle with independently parsed output mapping."""
    cells = {cell["id"]: cell for cell in plan["cells"]}
    records = []
    for job in plan["jobs"]:
        cell = cells[job["cell_id"]]
        prompt = job["prompt"]
        order = re.search(r"^Local law: (PASS|FAIL) exactly when", prompt, re.MULTILINE)
        if order is None:
            raise AssertionError("oracle cannot locate the law")
        first = order[1]
        second = "FAIL" if first == "PASS" else "PASS"
        mapping = dict(re.findall(r"^- (PASS|FAIL) maps to FINAL: ([AB])$", prompt, re.MULTILINE))
        if set(mapping) != {"PASS", "FAIL"} or set(mapping.values()) != {"A", "B"}:
            raise AssertionError("oracle requires a bijective response map")
        chosen = hypothesis(cell) if callable(hypothesis) else hypothesis
        normalized = PATTERNS[chosen][cell["position"]]
        actual = first if normalized == "P" else second
        records.append(
            {
                "id": job["id"],
                "model": plan["model"],
                "status": "completed",
                "refused": False,
                "text": "FINAL: " + mapping[actual],
            }
        )
    return {
        "schema": "luna-holdout-responses-v1",
        "study": plan["study"],
        "plan_sha256": next_compile.sha256(next_compile.canonical_bytes(plan)),
        "source": "synthetic",
        "acquisition_complete": True,
        "records": records,
    }


class HoldoutScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = next_compile.compile_experiment()

    def responses(self, hypothesis="rule"):
        return oracle_responses(self.plan, hypothesis)

    def grade(self, responses):
        return next_score.score(self.plan, responses)

    def assert_one_unresolved(self, report, *, missing=0, valid=255):
        counts = report["counts"]
        self.assertEqual(report["decision"], "abstain")
        self.assertEqual(counts["planned_jobs"], 256)
        self.assertEqual(counts["missing_jobs"], missing)
        self.assertEqual(counts["received_jobs"], 256 - missing)
        self.assertEqual(counts["valid_jobs"], valid)
        self.assertEqual(counts["resolved_cells"], 127)
        self.assertEqual(counts["unresolved_cells"], 1)
        self.assertEqual(counts["rule_correct_cells"], 127)
        self.assertEqual(counts["complete_blocks"], 15)
        self.assertEqual(counts["complete_dockets"], 3)
        self.assertEqual(len(report["cells"]), 128)
        for contrast in report["contrasts"].values():
            self.assertEqual(contrast["planned_pairs"], 64)
            self.assertEqual(contrast["resolved_pairs"], 63)
            self.assertEqual(contrast["both_correct"], 63)
            self.assertEqual(sum(contrast["transitions"].values()), 64)
        self.assertTrue(all(not h["confirmed"] for h in report["hypotheses"].values()))

    def test_all_four_frozen_oracles_are_distinguished(self):
        for hypothesis, pattern in PATTERNS.items():
            with self.subTest(hypothesis=hypothesis):
                report = self.grade(self.responses(hypothesis))
                self.assertEqual(report["source"], "synthetic")
                self.assertEqual(
                    report["decision"], "confirmed" if hypothesis == "rule" else "not_confirmed"
                )
                counts = report["counts"]
                self.assertEqual(counts["planned_jobs"], 256)
                self.assertEqual(counts["received_jobs"], 256)
                self.assertEqual(counts["valid_jobs"], 256)
                self.assertEqual(counts["missing_jobs"], 0)
                self.assertEqual(counts["format_invalid_jobs"], 0)
                self.assertEqual(counts["resolved_cells"], 128)
                self.assertEqual(counts["unresolved_cells"], 0)
                self.assertEqual(counts["complete_blocks"], 16)
                self.assertEqual(counts["complete_dockets"], 4)
                self.assertEqual(counts["rule_correct_cells"], 128 if hypothesis == "rule" else 64)
                self.assertEqual(report["patterns"], {pattern: 16})
                for name, result in report["hypotheses"].items():
                    same = name == hypothesis
                    self.assertEqual(result["cell_hits"], 128 if same else 64)
                    self.assertEqual(result["complete_block_hits"], 16 if same else 0)
                    self.assertEqual(result["full_docket_hits"], 4 if same else 0)
                    self.assertIs(result["confirmed"], same)
                for axis, expected in zip(("negation", "equivalent"), CORRECT_PAIRS[hypothesis]):
                    contrast = report["contrasts"][axis]
                    self.assertEqual(contrast["planned_pairs"], 64)
                    self.assertEqual(contrast["resolved_pairs"], 64)
                    self.assertEqual(contrast["both_correct"], expected)
                    self.assertEqual(sum(contrast["transitions"].values()), 64)

    def test_synthetic_helper_matches_independent_oracle(self):
        for hypothesis in PATTERNS:
            with self.subTest(hypothesis=hypothesis):
                expected = self.responses(hypothesis)
                actual = next_score.synthetic_responses(self.plan, hypothesis)
                self.assertEqual(actual["source"], "synthetic")
                self.assertEqual(actual["plan_sha256"], expected["plan_sha256"])
                self.assertEqual(
                    {r["id"]: r["text"] for r in actual["records"]},
                    {r["id"]: r["text"] for r in expected["records"]},
                )

    def test_arrival_order_does_not_change_binding(self):
        original = self.responses()
        shuffled = copy.deepcopy(original)
        random.Random(881).shuffle(shuffled["records"])
        expected = self.grade(original)
        actual = self.grade(shuffled)
        for key in ("decision", "counts", "hypotheses", "contrasts", "patterns", "cells"):
            self.assertEqual(actual[key], expected[key])

    def test_bare_markers_and_frozen_whitespace_variants_are_valid(self):
        answers = self.responses()
        for n, record in enumerate(answers["records"]):
            symbol = record["text"][-1]
            record["text"] = ("  " + symbol + "\n", "\tFINAL:\n\t" + symbol + "  ")[n % 2]
        report = self.grade(answers)
        self.assertEqual(report["decision"], "confirmed")
        self.assertEqual(report["counts"]["format_invalid_jobs"], 0)
        self.assertEqual(report["counts"]["rule_correct_cells"], 128)

    def test_one_missing_repeat_keeps_every_denominator(self):
        answers = self.responses()
        answers["records"].pop()
        self.assert_one_unresolved(self.grade(answers), missing=1)

    def test_missing_whole_context_is_not_silently_dropped(self):
        answers = self.responses()
        context = self.plan["contexts"][0]["id"]
        excluded = {c["id"] for c in self.plan["cells"] if c["context_id"] == context}
        excluded_jobs = {j["id"] for j in self.plan["jobs"] if j["cell_id"] in excluded}
        answers["records"] = [r for r in answers["records"] if r["id"] not in excluded_jobs]
        report = self.grade(answers)
        self.assertEqual(report["decision"], "abstain")
        self.assertEqual(report["counts"]["missing_jobs"], 16)
        self.assertEqual(report["counts"]["unresolved_cells"], 8)
        self.assertEqual(report["counts"]["complete_blocks"], 15)
        self.assertEqual(report["counts"]["complete_dockets"], 3)
        self.assertEqual(report["patterns"]["????????"], 1)
        for contrast in report["contrasts"].values():
            self.assertEqual(contrast["planned_pairs"], 64)
            self.assertEqual(contrast["resolved_pairs"], 60)
            self.assertEqual(contrast["both_correct"], 60)

    def test_no_responses_still_reports_all_planned_cells(self):
        answers = self.responses()
        answers["records"] = []
        answers["acquisition_complete"] = False
        report = self.grade(answers)
        self.assertEqual(report["decision"], "abstain")
        self.assertEqual(report["counts"]["missing_jobs"], 256)
        self.assertEqual(report["counts"]["received_jobs"], 0)
        self.assertEqual(report["counts"]["resolved_cells"], 0)
        self.assertEqual(report["counts"]["unresolved_cells"], 128)
        self.assertEqual(report["counts"]["complete_blocks"], 0)
        self.assertEqual(report["counts"]["complete_dockets"], 0)
        self.assertEqual(report["patterns"], {"????????": 16})
        self.assertEqual(len(report["cells"]), 128)
        for contrast in report["contrasts"].values():
            self.assertEqual(contrast["planned_pairs"], 64)
            self.assertEqual(contrast["resolved_pairs"], 0)
            self.assertEqual(contrast["both_correct"], 0)
            self.assertEqual(contrast["transitions"], {"??": 64})

    def test_one_disagreeing_repeat_abstains_without_majority_or_fallback(self):
        answers = self.responses()
        record = answers["records"][0]
        record["text"] = "FINAL: " + ("B" if record["text"][-1] == "A" else "A")
        report = self.grade(answers)
        self.assert_one_unresolved(report, valid=256)
        self.assertEqual(report["counts"]["format_invalid_jobs"], 0)

    def test_invalid_final_text_is_unresolved_even_when_repeat_is_correct(self):
        for text in ("", "a", "b", "FINAL: a", "final: A", "A.", "AB", "FINAL: A\nwhy", "A B"):
            with self.subTest(text=text):
                answers = self.responses()
                answers["records"][0]["text"] = text
                report = self.grade(answers)
                self.assert_one_unresolved(report)
                self.assertEqual(report["counts"]["format_invalid_jobs"], 1)

    def test_two_identical_invalid_repeats_do_not_resolve(self):
        answers = self.responses()
        cell_id = self.plan["jobs"][0]["cell_id"]
        ids = {j["id"] for j in self.plan["jobs"] if j["cell_id"] == cell_id}
        for record in answers["records"]:
            if record["id"] in ids:
                record["text"] = "Neither."
        report = self.grade(answers)
        self.assert_one_unresolved(report, valid=254)
        self.assertEqual(report["counts"]["format_invalid_jobs"], 2)

    def test_refusal_noncompletion_wrong_model_and_nontext_are_unresolved(self):
        changes = (
            {"refused": True},
            {"status": "incomplete"},
            {"status": "failed"},
            {"model": "different-model"},
            {"text": ["A", "B"]},
            {"text": None},
            {"text": 1},
        )
        for change in changes:
            with self.subTest(change=change):
                answers = self.responses()
                answers["records"][0].update(change)
                self.assert_one_unresolved(self.grade(answers))

    def test_missing_record_metadata_is_unresolved(self):
        for field in ("model", "status", "refused", "text"):
            with self.subTest(field=field):
                answers = self.responses()
                del answers["records"][0][field]
                self.assert_one_unresolved(self.grade(answers))

    def test_output_count_and_refusal_flags_do_not_coerce_types(self):
        for field, value in (
            ("text_count", 0),
            ("text_count", 2),
            ("text_count", True),
            ("text_count", 1.0),
            ("text_count", None),
            ("refused", 0),
            ("refused", ""),
            ("refused", None),
        ):
            with self.subTest(field=field, value=value):
                answers = self.responses()
                answers["records"][0][field] = value
                self.assert_one_unresolved(self.grade(answers))
        answers = self.responses()
        for record in answers["records"]:
            record["text_count"] = 1
        self.assertEqual(self.grade(answers)["decision"], "confirmed")

    def test_incomplete_acquisition_cannot_confirm_a_perfect_pattern(self):
        answers = self.responses()
        answers["acquisition_complete"] = False
        report = self.grade(answers)
        self.assertEqual(report["decision"], "abstain")
        self.assertEqual(report["counts"]["complete_blocks"], 16)
        self.assertEqual(report["counts"]["complete_dockets"], 4)
        self.assertEqual(report["hypotheses"]["rule"]["complete_block_hits"], 16)
        self.assertFalse(report["hypotheses"]["rule"]["confirmed"])

    def test_complemented_rule_flips_and_ties_are_not_correct_contrasts(self):
        answers = self.responses()
        for record in answers["records"]:
            record["text"] = "FINAL: " + ("B" if record["text"][-1] == "A" else "A")
        report = self.grade(answers)
        self.assertEqual(report["decision"], "not_confirmed")
        self.assertEqual(report["counts"]["rule_correct_cells"], 0)
        self.assertEqual(report["patterns"], {"FPPFPFFP": 16})
        for contrast in report["contrasts"].values():
            self.assertEqual(contrast["behavior_matches"], 64)
            self.assertEqual(contrast["both_correct"], 0)
        self.assertTrue(all(not h["confirmed"] for h in report["hypotheses"].values()))

    def test_one_nonmatching_complete_context_is_retained_without_weakening_gate(self):
        context = self.plan["contexts"][0]["id"]
        answers = self.responses(
            lambda cell: "literal_differs" if cell["context_id"] == context else "rule"
        )
        report = self.grade(answers)
        self.assertEqual(report["decision"], "not_confirmed")
        self.assertEqual(report["counts"]["rule_correct_cells"], 124)
        self.assertEqual(report["hypotheses"]["rule"]["complete_block_hits"], 15)
        self.assertEqual(report["hypotheses"]["rule"]["full_docket_hits"], 3)
        self.assertEqual(report["hypotheses"]["literal_differs"]["complete_block_hits"], 1)
        self.assertEqual(report["patterns"], {PATTERNS["rule"]: 15, PATTERNS["literal_differs"]: 1})
        self.assertEqual(report["contrasts"]["negation"]["both_correct"], 60)
        self.assertEqual(report["contrasts"]["equivalent"]["both_correct"], 62)
        self.assertTrue(all(not h["confirmed"] for h in report["hypotheses"].values()))

    def test_each_hypothesis_can_match_one_docket_without_confirming_study(self):
        by_context = {
            context["id"]: tuple(PATTERNS)[context["d"]] for context in self.plan["contexts"]
        }
        report = self.grade(self.responses(lambda cell: by_context[cell["context_id"]]))
        self.assertEqual(report["decision"], "not_confirmed")
        self.assertEqual(report["counts"]["rule_correct_cells"], 80)
        self.assertEqual(report["patterns"], {pattern: 4 for pattern in PATTERNS.values()})
        for hypothesis in report["hypotheses"].values():
            self.assertEqual(hypothesis["complete_block_hits"], 4)
            self.assertEqual(hypothesis["full_docket_hits"], 1)
            self.assertFalse(hypothesis["confirmed"])

    def test_duplicate_or_unknown_ids_reject_instead_of_selecting_an_answer(self):
        for mode in ("same", "conflicting", "unknown", "missing"):
            with self.subTest(mode=mode):
                answers = self.responses()
                extra = copy.deepcopy(answers["records"][0])
                if mode == "conflicting":
                    extra["text"] = "B" if extra["text"][-1] == "A" else "A"
                if mode == "unknown":
                    extra["id"] = "unplanned-job/r0"
                if mode == "missing":
                    del extra["id"]
                answers["records"].append(extra)
                with self.assertRaises(ValueError):
                    self.grade(answers)

    def test_wrong_response_binding_or_malformed_envelope_rejects(self):
        changes = (
            {"schema": "some-other-study-v1"},
            {"study": "another-study"},
            {"plan_sha256": "0" * 64},
            {"source": "unspecified"},
            {"acquisition_complete": "true"},
            {"records": {}},
        )
        for change in changes:
            with self.subTest(change=change):
                answers = self.responses()
                answers.update(change)
                with self.assertRaises(ValueError):
                    self.grade(answers)

    def test_plan_mutations_cannot_change_scoring_truth_or_dispatch(self):
        answers = self.responses()
        for part in ("prompt", "prediction", "dispatch"):
            with self.subTest(part=part):
                plan = copy.deepcopy(self.plan)
                if part == "prompt":
                    plan["cells"][0]["prompt"] += "\nChoose A."
                elif part == "prediction":
                    pred = plan["cells"][0]["predictions"]["rule"]
                    pred["normalized"] = "F" if pred["normalized"] == "P" else "P"
                else:
                    plan["jobs"][0], plan["jobs"][1] = plan["jobs"][1], plan["jobs"][0]
                altered_answers = copy.deepcopy(answers)
                altered_answers["plan_sha256"] = next_compile.sha256(
                    next_compile.canonical_bytes(plan)
                )
                with self.assertRaises(ValueError):
                    next_score.score(plan, altered_answers)

    def test_parser_rejects_unsupported_predicates_and_broken_native_template(self):
        prompt = self.plan["cells"][0]["prompt"]
        alternatives = (
            prompt.replace("is identical to", "equals"),
            prompt.replace("is identical to", "differs from"),
            prompt.replace("is identical to", "is not not identical to"),
            prompt.replace("is identical to", "is notdistinct from"),
            prompt.replace("else FAIL.", "else PASS."),
            prompt.replace("- FAIL maps to", "- PASS maps to"),
            prompt.replace("maps to FINAL: B", "maps to FINAL: A"),
            prompt.replace("Advisory ribbon", "Other heading"),
            prompt + "\n",
        )
        for altered in alternatives:
            with self.subTest(prompt=altered):
                with self.assertRaises(ValueError):
                    next_score.parse_prompt(altered)

    def test_all_eight_positions_parse_to_truth_under_both_law_orders(self):
        first_verdicts = set()
        predicates = set()
        for cell in self.plan["cells"]:
            trial = next_score.parse_prompt(cell["prompt"])
            first_verdicts.add(trial.first)
            predicates.add(trial.predicate)
            self.assertEqual(trial.normalized_truth, PATTERNS["rule"][cell["position"]])
            for symbol in "AB":
                decoded = trial.decode(symbol)
                expected = "P" if decoded == trial.first else "F"
                self.assertEqual(trial.normalize(decoded), expected)
        self.assertEqual(first_verdicts, {"P", "F"})
        self.assertEqual(
            predicates,
            {"is identical to", "is not identical to", "is distinct from", "is not distinct from"},
        )

    def test_cli_roundtrip_marks_synthetic_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plan_dir = root / "plan"
            next_compile.write_plan(plan_dir)
            answers_path = root / "answers.json"
            score_path = root / "score.json"
            commands = (
                [
                    "synthetic",
                    "--plan-dir",
                    str(plan_dir),
                    "--hypothesis",
                    "rule",
                    "--out",
                    str(answers_path),
                ],
                [
                    "score",
                    "--plan-dir",
                    str(plan_dir),
                    "--responses",
                    str(answers_path),
                    "--out",
                    str(score_path),
                ],
            )
            for command in commands:
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(next_score.main(command), 0)
            original = {p: p.read_bytes() for p in (answers_path, score_path)}
            report = json.loads(original[score_path])
            self.assertEqual(report["source"], "synthetic")
            self.assertEqual(report["decision"], "confirmed")
            self.assertEqual(report["counts"]["planned_jobs"], 256)
            for command in commands:
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                    next_score.main(command)
                self.assertEqual(caught.exception.code, 2)
            for path, payload in original.items():
                self.assertEqual(path.read_bytes(), payload)

    def test_cli_rejects_duplicate_json_keys_and_nonfinite_numbers_without_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plan_dir = root / "plan"
            next_compile.write_plan(plan_dir)
            inputs = {
                "duplicate-key": json.dumps(self.responses()).replace(
                    '"refused": false', '"refused": false, "refused": true', 1
                )
            }
            for label, value in (("nan", float("nan")), ("inf", float("inf"))):
                answers = self.responses()
                answers["records"][0]["provenance_value"] = value
                inputs[label] = json.dumps(answers)
            for label, payload in inputs.items():
                with self.subTest(label=label):
                    input_path = root / (label + ".json")
                    out_path = root / (label + "-score.json")
                    input_path.write_text(payload, encoding="utf-8")
                    command = [
                        "score",
                        "--plan-dir",
                        str(plan_dir),
                        "--responses",
                        str(input_path),
                        "--out",
                        str(out_path),
                    ]
                    with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                        next_score.main(command)
                    self.assertEqual(caught.exception.code, 2)
                    self.assertFalse(out_path.exists())

    def test_scoring_does_not_mutate_plan_or_raw_responses(self):
        plan = copy.deepcopy(self.plan)
        answers = self.responses()
        previous = copy.deepcopy(answers)
        next_score.score(plan, answers)
        self.assertEqual(plan, self.plan)
        self.assertEqual(answers, previous)


if __name__ == "__main__":
    unittest.main()

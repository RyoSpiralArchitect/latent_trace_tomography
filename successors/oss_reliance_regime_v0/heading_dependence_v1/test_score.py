"""Model-free recovery, refusal, and artifact-integrity tests for the scorer."""

import copy
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


HERE = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


scorer = module("independent_heading_scorer", HERE / "score.py")
generator = module("heading_fixture_generator", HERE / "generator.py")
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
# Independently hand-derived full truth table, also printed in the design review.
HAND_TABLE = (
    ("FAIL/FAIL/A/FAIL", "AAABAABB"),
    ("FAIL/FAIL/A/PASS", "AAABBABA"),
    ("FAIL/FAIL/B/FAIL", "BBABBBAA"),
    ("FAIL/FAIL/B/PASS", "BBABABAB"),
    ("FAIL/PASS/A/FAIL", "ABABAABB"),
    ("FAIL/PASS/A/PASS", "ABABBABA"),
    ("FAIL/PASS/B/FAIL", "BAABBBAA"),
    ("FAIL/PASS/B/PASS", "BAABABAB"),
    ("PASS/FAIL/A/FAIL", "BAABAABB"),
    ("PASS/FAIL/A/PASS", "BAABBABA"),
    ("PASS/FAIL/B/FAIL", "ABABBBAA"),
    ("PASS/FAIL/B/PASS", "ABABABAB"),
    ("PASS/PASS/A/FAIL", "BBABAABB"),
    ("PASS/PASS/A/PASS", "BBABBABA"),
    ("PASS/PASS/B/FAIL", "AAABBBAA"),
    ("PASS/PASS/B/PASS", "AAABABAB"),
)


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.plan = Path(cls.temporary.name) / "plan"
        generator.prepare(cls.plan)
        cls.manifest = json.loads((cls.plan / "manifest.json").read_bytes())
        cls.plan_sha = hashlib.sha256((cls.plan / "manifest.json").read_bytes()).hexdigest()
        cls.requests = {
            split: [
                json.loads(line)
                for line in gzip.decompress(
                    (cls.plan / f"{split}.jsonl.gz").read_bytes()
                ).splitlines()
            ]
            for split in ("exploration", "confirmation")
        }
        # Fixture labels come from a hand-derived table, never either program's
        # parser, prediction function, or stored metadata about observations.
        cls.key = {cell: dict(zip(POLICIES, letters)) for cell, letters in HAND_TABLE}

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def observations(self, hypothesis="rule", split="confirmation", choose=None):
        rows = []
        for req in self.requests[split]:
            pieces = req["case"].split("/")
            h = choose(pieces) if choose is not None else hypothesis
            answer = self.key["/".join(pieces[1:5])][h]
            rows.append(
                {
                    "id": req["id"],
                    "prompt": req["prompt"],
                    "unit": req["unit"],
                    "text": "FINAL: " + answer,
                }
            )
        return {
            "plan_sha256": self.plan_sha,
            "split": split,
            "evidence_kind": "synthetic",
            "model_composite": scorer.COMPOSITE,
            "rows": rows,
        }

    def test_strict_markers(self):
        for raw in ("A", " B ", "FINAL: A", "\nFINAL:\n B\t", "FINAL:A"):
            self.assertIn(scorer.marker(raw), ("A", "B"))
        for raw in (
            "",
            "a",
            "FINAL: C",
            "A because",
            "FINAL: A\nFINAL: B",
            "AB",
            "B.",
            "prefix A",
            1,
            None,
        ):
            self.assertIsNone(scorer.marker(raw))

    def test_all_eight_baselines_recovered(self):
        for hypothesis in scorer.HYPOTHESES:
            with self.subTest(hypothesis=hypothesis):
                result = scorer.score(self.plan, self.observations(hypothesis))
                self.assertEqual(result["status"], "synthetic_rehearsal")
                self.assertEqual(
                    result["repeat_pairs"], {"stable": 1024, "parse_failure": 0, "disagreement": 0}
                )
                self.assertEqual(result["logical_responses"], 2048)
                for context in result["by_context"].values():
                    self.assertEqual(context["status"], "compatible_unique")
                    self.assertEqual(context["hypothesis"], hypothesis)
                for local in result["by_docket_context"].values():
                    self.assertEqual(local["hypothesis"], hypothesis)
                    self.assertEqual(local["core_five_cells"]["hypothesis"], hypothesis)

    def test_hand_derived_core_signatures(self):
        payload = generator.load_payloads()["confirmation"][0]
        actual = {h: "" for h in scorer.HYPOTHESES}
        for cell in scorer.CORE:
            prompt = generator.render(payload, *cell, "exercise", "reference")
            predictions = scorer.predictions(scorer.parse_prompt(prompt))
            for h in actual:
                actual[h] += predictions[h]
        self.assertEqual(
            actual,
            {
                "rule": "ABABA",
                "advice": "AABBA",
                "fixed_A": "AAAAA",
                "fixed_B": "BBBBB",
                "first_row": "AAABB",
                "always_FAIL": "AAABA",
                "always_PASS": "BBBAB",
                "second_row": "BBBAA",
            },
        )

    def test_original_layout_alone_cannot_identify(self):
        req = next(
            r
            for r in self.requests["confirmation"]
            if "/FAIL/FAIL/A/FAIL/exercise/reference/" in r["id"]
        )
        parsed = scorer.parse_prompt(req["prompt"])
        result = scorer.classify({req["case"]: parsed}, {req["case"]: "A"})
        self.assertEqual(result["status"], "abstain_ambiguous")
        self.assertEqual(
            set(result["compatible"]), {"rule", "advice", "fixed_A", "first_row", "always_FAIL"}
        )

    def test_repetition_disagreement_and_parse_failure_remain_unresolved(self):
        for bad_text, category in (("B", "disagreement"), ("A or B", "parse_failure")):
            with self.subTest(category=category):
                obs = self.observations("fixed_A")
                obs["rows"][0]["text"] = bad_text
                result = scorer.score(self.plan, obs)
                self.assertEqual(result["repeat_pairs"][category], 1)
                self.assertEqual(result["repeat_pairs"]["stable"], 1023)
                affected = [v for v in result["by_docket_context"].values() if v["unresolved"]]
                self.assertEqual(len(affected), 1)
                self.assertEqual(affected[0]["status"], "abstain_unresolved")
                self.assertIsNone(affected[0]["hypothesis"])
                self.assertEqual(affected[0]["compatible"], ["fixed_A"])

    def test_core_match_does_not_override_outside_counterexample(self):
        obs = self.observations("rule")
        docket = self.requests["confirmation"][0]["case"].split("/")[0]
        target = f"{docket}/PASS/PASS/B/PASS/exercise/reference"
        for row in obs["rows"]:
            if row["id"].rsplit("/", 1)[0] == target:
                row["text"] = "B"  # PASS maps to A here; the core remains untouched.
        result = scorer.score(self.plan, obs)
        local = result["by_docket_context"][f"{docket}/exercise/reference"]
        self.assertEqual(local["core_five_cells"]["hypothesis"], "rule")
        self.assertEqual(local["status"], "abstain_out_of_family")
        self.assertIn(target, local["baselines"]["rule"]["counterexamples"])

    def test_four_contexts_are_not_pooled(self):
        policies = {
            ("exercise", "canonical"): "fixed_B",
            ("exercise", "reference"): "rule",
            ("assessment", "canonical"): "advice",
            ("assessment", "reference"): "advice",
        }
        obs = self.observations(choose=lambda p: policies[tuple(p[5:7])])
        result = scorer.score(self.plan, obs)
        for key, h in policies.items():
            self.assertEqual(result["by_context"]["/".join(key)]["hypothesis"], h)
        # Assessment A->A meets the unchanged forecast just as B->B would.
        self.assertEqual(result["anchor_forecast"]["counts"]["joint"]["hit"], 16)
        self.assertTrue(
            all(
                r["assessment"]["transition"] == ["A", "A"]
                for r in result["anchor_forecast"]["by_docket"]
            )
        )

    def test_docket_heterogeneity_abstains(self):
        docket = self.requests["confirmation"][0]["case"].split("/")[0]
        obs = self.observations(choose=lambda p: "rule" if p[0] == docket else "advice")
        result = scorer.score(self.plan, obs)
        self.assertTrue(
            all(v["status"] == "abstain_heterogeneous" for v in result["by_context"].values())
        )
        self.assertTrue(all(v["hypothesis"] is None for v in result["by_context"].values()))

    def test_discrimination_denominators_exclude_agreement_cells(self):
        result = scorer.score(self.plan, self.observations("rule"))
        comparisons = result["by_context"]["exercise/canonical"]["pairwise_discrimination"]
        self.assertEqual(
            comparisons["rule|advice"],
            {
                "discriminating_denominator": 128,
                "shared_prediction_cells": 128,
                "supports_left": 128,
                "supports_right": 0,
                "unresolved": 0,
            },
        )
        self.assertEqual(comparisons["fixed_A|fixed_B"]["discriminating_denominator"], 256)
        edges = result["one_factor_contrasts"]["aggregate"]
        self.assertEqual(edges["exercise/canonical/truth"]["transitions"], {"A->B": 64, "B->A": 64})
        self.assertEqual(
            edges["exercise/canonical/advice"]["transitions"], {"A->A": 64, "B->B": 64}
        )

    def test_missing_duplicate_extra_changed_order_or_prompt_refuses_score(self):
        for mutation in ("missing", "duplicate", "extra", "order", "prompt", "unit"):
            with self.subTest(mutation=mutation):
                obs = self.observations()
                if mutation == "missing":
                    obs["rows"].pop()
                elif mutation == "duplicate":
                    obs["rows"][1] = copy.deepcopy(obs["rows"][0])
                elif mutation == "extra":
                    obs["rows"].append(copy.deepcopy(obs["rows"][0]))
                elif mutation == "order":
                    obs["rows"][0], obs["rows"][1] = obs["rows"][1], obs["rows"][0]
                elif mutation == "prompt":
                    obs["rows"][0]["prompt"] += "\n"
                else:
                    obs["rows"][0]["unit"] = "unit-gpt2-mixed"
                with self.assertRaises(ValueError):
                    scorer.score(self.plan, obs)

    def test_split_and_evidence_provenance_refuses_mismatches(self):
        for field, value in (
            ("split", "exploration"),
            ("plan_sha256", "0" * 64),
            ("model_composite", "0" * 64),
            ("evidence_kind", "natural"),
        ):
            with self.subTest(field=field):
                obs = self.observations()
                obs[field] = value
                with self.assertRaises(ValueError):
                    scorer.score(self.plan, obs)
        obs = self.observations(split="exploration")
        obs["split"] = "confirmation"
        with self.assertRaises(ValueError):
            scorer.score(self.plan, obs)
        result = scorer.score(
            self.plan, self.observations(split="exploration"), split="exploration"
        )
        self.assertEqual(result["anchor_forecast"]["scope"], "exploration_not_confirmation")

    def test_invalid_grammar_and_non_bijection(self):
        prompt = self.requests["confirmation"][0]["prompt"]
        for malformed in (
            prompt.replace("Local law:", "Local suggestion:"),
            prompt + "\n",
            prompt.replace("FINAL: B", "FINAL: A"),
        ):
            with self.assertRaises(ValueError):
                scorer.parse_prompt(malformed)

    def test_tampered_plan_digest_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            plan = Path(directory)
            for path in self.plan.iterdir():
                (plan / path.name).write_bytes(path.read_bytes())
            (plan / "confirmation.jsonl.gz").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                scorer.load_plan(plan)

    def test_resealed_bad_metadata_parent_or_order_is_rejected(self):
        for mutation in (
            "counts",
            "study",
            "conformance",
            "parents",
            "freshness",
            "order",
            "truth_table",
        ):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                plan = Path(directory)
                for path in self.plan.iterdir():
                    (plan / path.name).write_bytes(path.read_bytes())
                manifest = copy.deepcopy(self.manifest)
                if mutation == "counts":
                    manifest["counts"]["confirmation"]["payloads"] = 99
                elif mutation == "study":
                    manifest["study"] = "another-study"
                elif mutation == "conformance":
                    manifest["historical_conformance"]["byte_identical"] = False
                elif mutation == "parents":
                    manifest["parent_files"].pop(
                        next(k for k in manifest["parent_files"] if "/screen/" in k)
                    )
                elif mutation == "freshness":
                    manifest["freshness_scope"] = "training_corpus_verified"
                elif mutation == "order":
                    rows = copy.deepcopy(self.requests["confirmation"])
                    rows[0], rows[1] = rows[1], rows[0]
                    data = gzip.compress(
                        b"".join((json.dumps(row) + "\n").encode() for row in rows), mtime=0
                    )
                    (plan / "confirmation.jsonl.gz").write_bytes(data)
                    manifest["files"]["confirmation.jsonl.gz"] = hashlib.sha256(data).hexdigest()
                else:
                    value = json.loads((plan / "truth_table.json").read_bytes())
                    value[0]["predictions"]["rule"] = "B"
                    data = json.dumps(value).encode()
                    (plan / "truth_table.json").write_bytes(data)
                    manifest["files"]["truth_table.json"] = hashlib.sha256(data).hexdigest()
                (plan / "manifest.json").write_text(json.dumps(manifest))
                with self.assertRaises(ValueError):
                    scorer.load_plan(plan)

    def test_independent_contract_rule_mutations_are_rejected(self):
        contract = json.loads((HERE / "protocol.json").read_bytes())
        scorer.validate_contract(contract)
        for section, field, value in (
            ("scoring", "nearest_baseline_assignment", True),
            ("scoring", "repeat_rule", "use the first valid answer"),
            ("scoring", "exact_fit", "allow one mismatch"),
            ("abstention", "ambiguous", "prefer rule"),
            (
                "prediction_contract",
                "original_cell_forecast",
                {
                    "exercise": [["B", "A"]],
                    "assessment": [["B", "B"]],
                    "joint_unit": "both limbs on the same confirmation payload",
                    "denominator": 16,
                },
            ),
            ("prediction_contract", "chosen_winner_before_acquisition", "rule"),
        ):
            with self.subTest(section=section, field=field):
                bad = copy.deepcopy(contract)
                bad[section][field] = value
                with self.assertRaises(ValueError):
                    scorer.validate_contract(bad)


if __name__ == "__main__":
    unittest.main()

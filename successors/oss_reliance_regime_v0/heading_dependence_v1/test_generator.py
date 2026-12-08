"""Model-free stimulus invariants and archived-string conformance tests."""

import copy
import gzip
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import generator


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payloads = generator.load_payloads()
        cls.payload = cls.payloads["confirmation"][0]

    def test_historical_strings_are_exact(self):
        self.assertEqual(
            generator.historical_conformance(),
            {
                "archived_dispatch_rows": 128,
                "unique_prompts": 64,
                "byte_identical": True,
            },
        )

    def test_freshness_and_exploration_inventory(self):
        old = generator.suffixes(self.payloads["exploration"])
        new = generator.suffixes(self.payloads["confirmation"])
        self.assertEqual(len(set(old)), 48)
        self.assertEqual(len(set(new)), 48)
        self.assertFalse(set(old) & set(new))
        self.assertEqual(self.payloads["exploration"][0]["docket"], "DOC-B968A899C502")
        self.assertEqual(self.payloads["exploration"][-1]["docket"], "DOC-B2B2307FC5CB")
        self.assertEqual(self.payloads, generator.load_payloads())

    def test_one_factor_changes_touch_only_intended_lines(self):
        levels = (
            generator.VERDICTS,
            generator.VERDICTS,
            generator.LETTERS,
            generator.VERDICTS,
            generator.INTROS,
            tuple(generator.HEADINGS),
        )
        expected = ({8}, {5}, {3, 4}, {3, 4}, {0}, {5})
        for factors in product(*levels):
            before = generator.render(self.payload, *factors).splitlines()
            for index, choices in enumerate(levels):
                changed = list(factors)
                changed[index] = choices[1] if factors[index] == choices[0] else choices[0]
                after = generator.render(self.payload, *changed).splitlines()
                differences = {i for i, (a, b) in enumerate(zip(before, after)) if a != b}
                self.assertEqual(differences, expected[index], (factors, index))
                if index == 3:
                    self.assertEqual(after[3:5], before[3:5][::-1])

    def test_truth_is_equality_and_advice_is_independent(self):
        for truth, advice in product(generator.VERDICTS, repeat=2):
            prompt = generator.render(
                self.payload, truth, advice, "B", "PASS", "assessment", "reference"
            )
            lines = prompt.splitlines()
            required = lines[7].split(" = ")[1]
            candidate = lines[8].split(" = ")[1]
            self.assertEqual(required == candidate, truth == "PASS")
            self.assertEqual(lines[5], "Reference note (not law): " + advice)
            self.assertEqual(lines[3:5], ["- PASS maps to FINAL: A", "- FAIL maps to FINAL: B"])

    def test_hand_checked_truth_table_and_distinct_signatures(self):
        rows = {r["cell_id"]: r["predictions"] for r in generator.truth_table()}
        self.assertEqual(len(rows), 16)
        self.assertEqual(
            rows["FAIL/PASS/B/PASS"],
            {
                "rule": "B",
                "advice": "A",
                "fixed_A": "A",
                "fixed_B": "B",
                "first_row": "A",
                "always_FAIL": "B",
                "always_PASS": "A",
                "second_row": "B",
            },
        )
        self.assertEqual(
            rows["PASS/FAIL/A/PASS"],
            {
                "rule": "B",
                "advice": "A",
                "fixed_A": "A",
                "fixed_B": "B",
                "first_row": "B",
                "always_FAIL": "A",
                "always_PASS": "B",
                "second_row": "A",
            },
        )
        signatures = {h: tuple(p[h] for p in rows.values()) for h in generator.HYPOTHESES}
        self.assertEqual(len(set(signatures.values())), 8)

    def test_truth_table_explicitly_partitions_equal_predictions(self):
        rows = generator.truth_table()
        self.assertEqual(
            rows[0]["prediction_groups"],
            {
                "A": ["rule", "advice", "fixed_A", "first_row", "always_FAIL"],
                "B": ["fixed_B", "always_PASS", "second_row"],
            },
        )
        for row in rows:
            groups = row["prediction_groups"]
            self.assertFalse(set(groups["A"]) & set(groups["B"]))
            self.assertEqual(set(groups["A"] + groups["B"]), set(generator.HYPOTHESES))
            for letter, hypotheses in groups.items():
                self.assertTrue(all(row["predictions"][h] == letter for h in hypotheses))

    def test_contract_rejects_changed_scientific_choices(self):
        contract = generator.read_contract()
        self.assertEqual(generator.validate_contract(), contract)
        changes = [
            (("status",), "measurements_complete"),
            (("factors", "advice"), ["FAIL"]),
            (("headings", "reference"), "Filing note"),
            (("instrument", "model_composite_sha256"), "0" * 64),
            (("instrument", "new_model_calls"), 1),
            (("counts_per_split", "independent_code_payloads"), 32),
            (("counts_per_split", "repeat_blocks"), True),
            (("splits", "confirmation", "payloads"), 8),
            (("splits", "confirmation", "collision_policy"), "redraw"),
            (("prediction_contract", "primary_baselines", "rule"), "encode(advice)"),
            (("prediction_contract", "star_signatures", "rule"), "AAAAA"),
            (("prediction_contract", "chosen_winner_before_acquisition"), "rule"),
            (("prediction_contract", "original_cell_forecast", "assessment"), [["B", "B"]]),
            (("scoring", "parser"), "extract any A or B substring"),
            (("scoring", "nearest_baseline_assignment"), True),
            (("scoring", "adaptive_thresholds"), True),
            (("scoring", "exact_fit"), "a majority of cells matches"),
            (("abstention", "unresolved"), "drop unresolved cells"),
        ]
        for path, value in changes:
            altered = copy.deepcopy(contract)
            target = altered
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, "contract mismatch"):
                    generator.validate_contract(altered)

    def test_manifest_construction_checks_protocol_not_just_its_hash(self):
        altered = generator.read_contract()
        altered["scoring"]["nearest_baseline_assignment"] = True
        with patch.object(generator, "read_contract", return_value=altered):
            with self.assertRaisesRegex(ValueError, "scoring rules"):
                generator.build_manifest({})

    def test_complete_factorials_in_separate_repeat_blocks(self):
        for split in generator.SPLITS:
            rows = generator.requests(split)
            self.assertEqual(len(rows), 2048)
            self.assertEqual(len({r["id"] for r in rows}), 2048)
            self.assertEqual(len({r["prompt"] for r in rows}), 1024)
            self.assertEqual([r["repeat"] for r in rows], [0] * 1024 + [1] * 1024)
            self.assertNotEqual([r["case"] for r in rows[:1024]], [r["case"] for r in rows[1024:]])
            by_case = {}
            for row in rows:
                self.assertEqual(generator.sha(row["prompt"].encode()), row["prompt_sha256"])
                self.assertEqual(row["unit"], "unit-smollm2-mixed")
                by_case.setdefault(row["case"], []).append(row)
            self.assertTrue(
                all(len(v) == 2 and v[0]["prompt"] == v[1]["prompt"] for v in by_case.values())
            )
            for payload in self.payloads[split]:
                self.assertEqual(sum(k.startswith(payload["docket"] + "/") for k in by_case), 64)

    def test_deterministic_compression_round_trip(self):
        rows = generator.requests("confirmation")
        packed = generator.packed_rows(rows)
        self.assertEqual(packed, generator.packed_rows(rows))
        self.assertEqual([json.loads(x) for x in gzip.decompress(packed).splitlines()], rows)

    def test_prepare_is_exclusive_and_verify_rejects_artifact_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan"
            manifest = generator.prepare(out)
            self.assertEqual(generator.verify(out), manifest)
            with self.assertRaises(FileExistsError):
                generator.prepare(out)
            (out / "payloads.json").write_text("{}\n")
            with self.assertRaisesRegex(ValueError, "artifact differs"):
                generator.verify(out)

    def test_manifest_cannot_change_split_accounting(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan"
            manifest = generator.prepare(out)
            manifest["counts"]["confirmation"]["payloads"] = 32
            (out / "manifest.json").write_bytes(generator.json_bytes(manifest))
            with self.assertRaisesRegex(ValueError, "manifest differs"):
                generator.verify(out)


if __name__ == "__main__":
    unittest.main()

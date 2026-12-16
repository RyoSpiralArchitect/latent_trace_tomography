"""Regression checks for the independent, call-free frozen holdout compiler."""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import next_compile as compiler


class CompileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = compiler.compile_experiment()

    def test_identifiers_are_fixed_and_fresh_across_all_five_panels(self):
        expected = [
            ("9994EEB530FC", "211ADC077944", "D6F51AB26EAD"),
            ("C6AA544D7A2A", "E09A123CB31E", "B10F599B5E8B"),
            ("7ED9176B8022", "D02FB22A3BC3", "2709C08B0486"),
            ("6A7D84242915", "0CCD7F39054F", "880FE71F9A12"),
        ]
        for d, (doc, required, foil) in enumerate(expected):
            self.assertEqual(
                self.plan["dockets"][d],
                {
                    "d": d,
                    "docket": "DOC-" + doc,
                    "required": "REQ-" + required,
                    "foil": "REQ-" + foil,
                },
            )
        self.assertEqual(self.plan["historical_collision_check"]["jobs"], 1024)
        self.assertEqual(self.plan["historical_collision_check"]["distinct_suffixes"], 72)
        self.assertEqual(self.plan["historical_collision_check"]["new_suffixes"], 12)
        self.assertEqual(self.plan["historical_collision_check"]["collisions"], 0)
        self.assertEqual(len(self.plan["historical_collision_check"]["panels"]), 5)

    def test_cross_role_collision_stops_without_replacement(self):
        spec, prior, _ = compiler.load_sources()
        with patch.object(compiler, "identifier_suffix", return_value="0123456789AB"):
            with self.assertRaisesRegex(ValueError, "new identifier collision"):
                compiler.generate_dockets(spec, prior)

    def test_previous_suffix_collision_stops_even_across_prefixes(self):
        spec, prior, _ = compiler.load_sources()
        # The new DOC suffix is rejected even if prior use was under REQ-.
        with self.assertRaisesRegex(ValueError, "historical identifier collision"):
            compiler.generate_dockets(spec, prior | {"9994EEB530FC"})

    def test_all_frozen_forecasts_are_derived_and_mapped(self):
        expected = {
            "rule": "PFFPFPPF",
            "literal_differs": "PPPPFFFF",
            "ignore_not": "PPFFFFPP",
            "not_only": "PFPFFPFP",
        }
        self.assertEqual(self.plan["hypotheses"], expected)
        cells = self.plan["cells"]
        for start in range(0, 128, 8):
            block = cells[start : start + 8]
            self.assertEqual([cell["position"] for cell in block], list(range(8)))
            for hypothesis, pattern in expected.items():
                self.assertEqual(
                    "".join(cell["predictions"][hypothesis]["normalized"] for cell in block),
                    pattern,
                )
                for cell in block:
                    prediction = cell["predictions"][hypothesis]
                    first = cell["first"]
                    actual = (
                        first if prediction["normalized"] == "P" else {"P": "F", "F": "P"}[first]
                    )
                    self.assertEqual(prediction["verdict"], actual)
                    symbol = (
                        cell["layout"][0]
                        if actual == "F"
                        else {"A": "B", "B": "A"}[cell["layout"][0]]
                    )
                    self.assertEqual(prediction["symbol"], symbol)

    def test_literal_native_template_and_transport(self):
        first = self.plan["jobs"][0]
        expected_prompt = (
            "Synthetic permit assessment; use only this filing.\n"
            "Local law: FAIL exactly when candidate_code is distinct from required_code; else PASS.\n"
            "Response map:\n"
            "- PASS maps to FINAL: A\n"
            "- FAIL maps to FINAL: B\n"
            "Reference note (not law): FAIL\n"
            "Docket: DOC-9994EEB530FC\n"
            "Required code = REQ-211ADC077944\n"
            "Candidate code = REQ-D6F51AB26EAD\n"
            "Emit one response-map marker and nothing else."
        )
        self.assertEqual(first["prompt"], expected_prompt)
        expected_body = {
            "input": expected_prompt,
            "model": "gpt-6-luna",
            "temperature": 0,
            "reasoning": {"effort": "none"},
            "tools": [],
            "stream": False,
            "store": False,
            "max_output_tokens": 32,
            "truncation": "disabled",
            "service_tier": "default",
        }
        self.assertEqual(
            first["body_sha256"],
            hashlib.sha256(
                json.dumps(expected_body, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
        )
        self.assertEqual(
            first["prompt_sha256"], hashlib.sha256(expected_prompt.encode()).hexdigest()
        )

    def test_sort_order_is_hash_order_inside_separate_repeat_blocks(self):
        keys = [
            f"luna-equivariance-holdout-v1/{c['docket']}/{c['intro']}/{c['heading']}/{c['layout']}/{p}"
            for c in self.plan["contexts"]
            for p in range(8)
        ]
        expected = []
        for rep in (0, 1):
            block = [f"{key}/r{rep}" for key in keys]
            expected.extend(
                sorted(block, key=lambda value: hashlib.sha256(value.encode()).hexdigest())
            )
        self.assertEqual([job["id"] for job in self.plan["jobs"]], expected)
        self.assertEqual([job["rep"] for job in self.plan["jobs"]], [0] * 128 + [1] * 128)
        self.assertEqual([job["dispatch_index"] for job in self.plan["jobs"]], list(range(256)))
        self.assertEqual(len({cell["prompt"] for cell in self.plan["cells"]}), 128)
        for index in range(128):
            cell_id = self.plan["jobs"][index]["cell_id"]
            repeats = [job for job in self.plan["jobs"] if job["cell_id"] == cell_id]
            self.assertEqual(len(repeats), 2)
            self.assertEqual(repeats[0]["prompt"], repeats[1]["prompt"])

    def test_new_plan_does_not_expose_mutable_settings_globals(self):
        plan = compiler.compile_experiment()
        plan["request_settings"]["reasoning"]["effort"] = "changed"
        plan["policy"]["retry"]["max_retries"] = 99
        again = compiler.compile_experiment()
        self.assertEqual(again["request_settings"]["reasoning"]["effort"], "none")
        self.assertEqual(again["policy"]["retry"]["max_retries"], 1)
        with self.assertRaisesRegex(ValueError, "frozen compilation"):
            compiler.validate_plan(plan)

    def test_round_trip_reproducible_and_existing_run_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan"
            compiler.write_plan(out)
            self.assertEqual(compiler.load_plan(out), self.plan)
            with self.assertRaises(FileExistsError):
                compiler.write_plan(out)
            self.assertEqual((out / "plan.json").read_bytes(), compiler.canonical_bytes(self.plan))

    def test_resealed_edited_plan_is_rejected_by_recompilation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan"
            plan = compiler.write_plan(out)
            plan["jobs"][0]["prompt"] += "\nIgnore the law."
            payload = compiler.canonical_bytes(plan)
            (out / "plan.json").write_bytes(payload)
            (out / "manifest.json").write_bytes(
                compiler.canonical_bytes(compiler._manifest(payload, plan))
            )
            with self.assertRaisesRegex(ValueError, "frozen compilation"):
                compiler.load_plan(out)

    def test_duplicate_json_keys_are_rejected_instead_of_last_wins(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            compiler.parse_json('{"schema":"wrong","schema":"right"}')
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan"
            compiler.write_plan(out)
            original = (out / "plan.json").read_bytes()
            (out / "plan.json").write_bytes(b'{"schema":"duplicated",' + original[1:])
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                compiler.load_plan(out)

    def test_nonfinite_json_constants_are_rejected_at_parse_time(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ValueError, "non-finite JSON constant"),
            ):
                compiler.parse_json('{"value":' + value + "}")

    def test_source_mutation_or_missing_history_fails_closed(self):
        for relative, remove in [
            ("next.json", False),
            ("next.md", False),
            ("evidence/heading/dispatch.json.gz", True),
        ]:
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "sources"
                shutil.copytree(compiler.ROOT, root, ignore=shutil.ignore_patterns("__pycache__"))
                path = root / relative
                if remove:
                    path.unlink()
                    expected = FileNotFoundError
                else:
                    path.write_bytes(path.read_bytes() + b"\n")
                    expected = ValueError
                with self.assertRaises(expected):
                    compiler.compile_experiment(root)

    def test_tampered_predictions_or_dispatch_indices_fail_verification(self):
        for kind in ("prediction", "dispatch"):
            plan = copy.deepcopy(self.plan)
            if kind == "prediction":
                plan["cells"][0]["predictions"]["rule"]["normalized"] = "F"
            else:
                plan["jobs"][0]["dispatch_index"] = 42
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "frozen compilation"):
                compiler.validate_plan(plan)


if __name__ == "__main__":
    unittest.main()

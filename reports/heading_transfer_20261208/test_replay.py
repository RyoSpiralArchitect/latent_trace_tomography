"""Negative controls for the public replay; never contacts a model."""

import copy
import hashlib
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import replay as r


class ReplayTests(unittest.TestCase):
    def test_contradictory_independent_files_fail_digest(self):
        read = Path.read_bytes
        for label, fn in [("fourth", r.four), ("pair", r.pair)]:

            def changed(path):
                b = read(path)
                if path == r.E / label / "independent.json":
                    v = json.loads(b)
                    v["counts"] = {"miss": 6}
                    return json.dumps(v).encode()
                return b

            with (
                patch.object(Path, "read_bytes", changed),
                self.assertRaisesRegex(ValueError, "digest mismatch"),
            ):
                fn()

    def test_reject_duplicate_prior_code_and_wrong_parent(self):
        f = r.obj("pair/forecast.json")
        old = re.search(r"REQ-[A-F0-9]{12}", r.obj("screen/panel.json.gz")[0]["prompt"])[0]
        for replacement in (old, f["cases"][1]["candidate"]):
            forged = copy.deepcopy(f)
            forged["cases"][0]["required"] = replacement
            with self.assertRaisesRegex(ValueError, "not fresh"):
                r.check_fresh(forged)
        with self.assertRaisesRegex(ValueError, "confirmation parent"):
            r.check_fresh({**f, "parent_panel_sha256": "0" * 64})

    def test_verified_terminal_outcomes(self):
        s = r.replay()
        self.assertEqual(s["confirmation"]["joint_hits"], 16)
        self.assertEqual(s["weak"]["locked_abstentions"], 96)
        self.assertEqual(s["direction_screen"]["unforecast_slots"], 192)
        self.assertIsNone(s["transfer_eligibility"]["challenge_log_loss"])

    def test_strict_markers_and_direction(self):
        self.assertEqual(r.marker("\nFINAL: B"), "B")
        for text in ("FINAL: A. B", "FINAL:", "because A", "FAIL"):
            self.assertIsNone(r.marker(text))
        s = ("FAIL", "B", "FAIL")
        self.assertEqual(r.direction("B", "A", s), "toward_law")
        self.assertEqual(r.direction("A", "B", s), "away_from_law")
        self.assertEqual(r.direction("B", None, s), "unresolved")

    def test_duplicate_trial_not_a_repeat(self):
        receipt = r.obj("screen/receipt.json")
        rows = r.read_rows("screen/rows.jsonl.gz", receipt)
        with self.assertRaises(ValueError):
            r.norm(rows[:-1] + [rows[0]], ("D0T0", "D0T1", "D1T0", "D1T1"), r.HEADS)

    def test_changed_return_or_unregistered_prompt_breaks_regrade(self):
        read = r.read_rows
        for key in ("text", "prompt"):

            def edited(path, rc):
                rows = copy.deepcopy(read(path, rc))
                for row in rows:
                    if row["case"].endswith("/exercise/reference"):
                        row[key] = (
                            "FINAL: B"
                            if key == "text"
                            else row[key].replace("exercise", "assessment")
                        )
                return rows

            with patch.object(r, "read_rows", edited), self.assertRaises(ValueError):
                r.pair()

    def test_moving_forecast_after_opening_breaks_chronology(self):
        obj = r.obj

        def edited(path, pin=None):
            value = obj(path, pin)
            if path == "pair/forecast.json":
                value["locked_utc"] = "2100-01-01T00:00:00+00:00"
            return value

        with patch.object(r, "obj", edited), self.assertRaises(ValueError):
            r.pair()

    def test_original_uncompressed_bytes_are_bound(self):
        h = r.obj("pair/receipt.json")["rows_sha256"]
        self.assertEqual(hashlib.sha256(r.data("pair/rows.jsonl.gz", h)).hexdigest(), h)
        with self.assertRaises(ValueError):
            r.data("pair/rows.jsonl.gz", "0" * 64)

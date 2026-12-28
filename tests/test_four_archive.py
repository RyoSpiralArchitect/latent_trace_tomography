"""Audit the previously collected two-term panel at the individual prompt level."""

import unittest
from unittest.mock import patch

from reports.four_term import retrospective
from reports.luna_holdout_20261216 import replay


class FourArchiveTests(unittest.TestCase):
    def test_forecast_and_raw_rounds(self):
        forecast, _, answers = replay.load("glossary")
        raw = dict(answers)
        rows = retrospective.rows()
        self.assertEqual(len(rows), 128)
        self.assertEqual(
            {f"{row['id']}/r{i}": t for row in rows for i, t in enumerate(row["texts"])}, raw
        )
        self.assertEqual(sum(a != b for a, b in (row["texts"] for row in rows)), 1)
        blocks = {b["id"]: b for b in forecast["blocks"]}
        timings = retrospective.timings()
        self.assertEqual(
            {k for k, v in timings.items() if v == "predeclared"}, set(forecast["hypotheses"])
        )
        for row in rows:
            bid, position = row["id"].rsplit("/", 1)
            i = int(position)
            block = blocks[bid]
            self.assertEqual(row["docket"], block["docket"])
            p = row["predictions"]
            self.assertEqual(p.keys(), timings.keys())
            self.assertEqual(p["binding"], block["letters"][i])
            self.assertEqual([replay.symbol(t) for t in row["texts"]], [p["binding"]] * 2)
            for name, vector in forecast["hypotheses"].items():
                agrees = vector[i] == forecast["hypotheses"]["binding"][i]
                self.assertEqual(p[name] == p["binding"], agrees)

    def test_tied_vectors_not_just_equal_scores(self):
        rows = retrospective.rows()
        timings = retrospective.timings()
        self.assertEqual(timings["written_law"], "identity")
        self.assertEqual(
            {k for k, v in timings.items() if v == "post_hoc"},
            {"first_complement", "last_complement", "first_complement_and_intro", "intro"},
        )
        for name, timing in timings.items():
            differences = sum(
                row["predictions"][name] != row["predictions"]["binding"] for row in rows
            )
            expected = 64 if timing == "predeclared" and name != "binding" else 0
            self.assertEqual(differences, expected, name)

    def test_intro_shortcuts_ignore_response_map(self):
        _, jobs, _ = replay.load("glossary")
        lines = jobs[0]["prompt"].splitlines()
        original = retrospective._predictions(lines)
        for i in (6, 7):
            lines[i] = lines[i][:-1] + ("A" if lines[i][-1] == "B" else "B")
        swapped = retrospective._predictions(lines)
        for name in original:
            self.assertEqual(
                original[name] == swapped[name], name in {"intro", "first_complement_and_intro"}
            )

    def test_archive_verification_is_required(self):
        with patch.object(replay, "INDEX", "0" * 64), self.assertRaisesRegex(ValueError, "hash"):
            retrospective.rows()

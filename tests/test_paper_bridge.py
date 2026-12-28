"""Cross-check the deposited reconstruction against the original offline instruments."""

import csv
import json
from pathlib import Path
import unittest

from paper import reconstruct
from reports.branch_crossover import design as development, scoring as branch
from reports.equivalent_guard import design as transfer, scoring as guard


PAPER = Path(__file__).resolve().parents[1] / "paper"
COLUMNS = ("dpos", "dneg", "ipos", "ineg")


class PaperBridgeTests(unittest.TestCase):
    def regrade(self, panel, design, scoring):
        cases = design.build()
        jobs = design.dispatch(cases)
        self.assertEqual(
            (reconstruct.digest(jobs), reconstruct.digest(design.forecasts(cases))),
            reconstruct.PINS[panel],
        )
        with (PAPER / "observations.csv").open(newline="") as stream:
            bits = {
                (r["stem"], r["round"]): r for r in csv.DictReader(stream) if r["panel"] == panel
            }
        replies = []
        # Recover normalized answers, never raw strings or exact formatting.
        for job in jobs:
            name, role = job["id"].split("/")
            key = (name.rsplit("-", 1)[0], role[1:]) if panel == "dev" else (name, "0")
            m, n, equal, _, truth = reconstruct.parse(job["prompt"])
            col = "repeat" if role == "repeat" else COLUMNS[2 * m + n]
            marker = truth[equal]
            if bits[key][col] == "1":
                marker = "A" if marker == "B" else "B"
            replies.append(dict(id=job["id"], text=marker, prompt_sha256=job["prompt_sha256"]))
        return scoring.evaluate(replies)

    def test_development_preserves_both_rounds(self):
        actual = self.regrade("dev", development, branch)
        self.assertEqual(actual["total"]["valid"], 256)
        self.assertEqual(actual["primary"]["round_gaps"], [8, 9])
        self.assertTrue(actual["primary"]["supported"])

    def test_transfer_separates_the_two_decisions(self):
        actual = self.regrade("test", transfer, guard)
        expected = json.loads((PAPER / "summary.json").read_text())["transfer"]
        self.assertEqual(actual["valid"], 320)
        self.assertEqual([actual["risk"]["errors"][f] for f in transfer.FORMS], expected["errors"])
        self.assertEqual(actual["forecast"]["brier"]["form"], expected["brier"]["form"])
        self.assertTrue(actual["gates"]["research"]["supported"])
        self.assertFalse(actual["gates"]["application"]["supported"])
        integrated = actual["audit"]["methods"]["integrated"]
        self.assertEqual(
            (integrated["right"], integrated["wrong"], integrated["hold"]), (48, 0, 16)
        )
        self.assertEqual((actual["audit"]["recovered"], actual["audit"]["held_right"]), (4, 9))

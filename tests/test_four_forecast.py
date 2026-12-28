from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from reports.four_term import panel, screen
from reports.four_term.__main__ import demo, summary


class ForecastTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "plan"
        self.first = self.root / "first.json"
        self.second = self.root / "later.json"
        self.cases = panel.plan()
        panel.prepare(self.folder)

    def answers(self, screening, rule="binding"):
        by_id = {c["id"]: c["predictions"][rule] for c in self.cases}
        return [
            {
                "id": j["id"],
                "prompt_sha256": j["prompt_sha256"],
                "text": ("FINAL: " if j["id"].endswith("0") else "") + by_id[j["id"].split("/")[0]],
            }
            for j in panel.dispatch(self.cases, screening)
        ]

    def run_pair(self, first, held):
        panel.write(self.first, first)
        record = panel.commit(self.folder, self.first)
        panel.write(self.second, held)
        return panel.score(self.folder, self.first, self.second, record["commit_sha256"])

    def test_select_and_margin(self):
        data = summary()
        self.assertEqual(data["saved_two_term"]["hits"]["binding"], 128)
        old = data["saved_two_term"]["retrospective_four_question_check"]
        self.assertEqual(len(old["compatible"]), 5)
        self.assertIsNone(old["unique_rule"])
        self.assertEqual(old["remainder"]["hits"], 124)
        self.assertEqual(old["remainder"]["lead_over_law"], 0)
        design = data["planned_four_term_no_outcomes"]
        words = design["signatures"]
        self.assertEqual(words["binding"], "BAAB")
        self.assertEqual(len(set(words.values())), 11)
        self.assertTrue(8 < len(words) <= 16)
        self.assertEqual(set(design["different_from_binding"].values()), {64, 128})
        self.assertEqual(len(self.cases), 256)
        self.assertEqual(len(panel.dispatch(self.cases, True)), 8)
        self.assertEqual(len(panel.dispatch(self.cases, False)), 504)
        for i in range(4):
            answers = {
                uid: [("AB"[x == "A"] if i == j else x)] * 2
                for j, (uid, x) in enumerate(zip(panel.SCREEN, "BAAB", strict=True))
            }
            out = screen.predict(self.cases, panel.SCREEN, answers)
            self.assertEqual(out["abstain"], "outside_table")
            self.assertEqual(set(out["predictions"].values()), {None})

    def test_all_known_rules(self):
        rehearsal = demo()
        self.assertEqual(len(rehearsal["scores"]), 11)
        for k, r in rehearsal["scores"].items():
            self.assertEqual(r["forecast_rule"], k)
            self.assertEqual(r["hits"], 252)
            self.assertEqual(r["written_law_hits"] == 252, k == "binding")

    def test_success_is_not_incremental_lift(self):
        report = self.run_pair(self.answers(True), self.answers(False))
        self.assertTrue(report["meets_behavior_gate"])
        self.assertEqual(report["lead_over_best_shortcut"], 64)
        self.assertEqual(report["responses"]["exact_text_pairs"], 0)
        self.assertEqual(report["identical_forecasts"], [["binding", "written_law"]])
        self.assertEqual(len(report["contrasts"]), 8)
        for axis, r in report["contrasts"].items():
            self.assertEqual(r["both_correct"], r["pairs"])
            self.assertEqual(
                r["changed"] if r["expected_symbol"] == "flip" else r["same"], r["pairs"]
            )
        self.assertTrue(report["held_out"]["exact_forecast"])
        self.assertEqual(report["held_out"]["lead_over_law"], 0)
        self.assertFalse(report["held_out"]["strict_win_over_law"])

    def test_shortcut_recovery_and_mixed_policy(self):
        first = self.answers(True, "left_complement")
        report = self.run_pair(first, self.answers(False, "left_complement"))
        self.assertFalse(report["meets_behavior_gate"])
        self.assertTrue(report["held_out"]["strict_win_over_law"])
        self.assertEqual(report["held_out"]["lead_over_law"], 62)
        pred = panel.prepare_commit(self.cases, panel.encode(first))
        held = [
            {**c, "texts": [c["predictions"]["binding"]] * 2}
            for c in self.cases
            if c["id"] not in panel.SCREEN
        ]
        self.assertEqual(screen.evaluate(pred, held)["lead_over_law"], -62)

    def test_incomplete_pairs_keep_denominator_and_block_lift(self):
        later = self.answers(False, "advice")
        later[0]["text"] = "no"
        later[1]["text"] = "B" if later[1]["text"].endswith("A") else "A"
        report = self.run_pair(self.answers(True, "advice"), later[:2] + later[3:])
        self.assertEqual(report["held_out"]["hits"], 249)
        self.assertFalse(report["held_out"]["strict_win_over_law"])
        self.assertEqual(report["held_out"]["unresolved"], 3)
        for key in ("missing", "invalid", "disagree"):
            self.assertEqual(report["responses"][key], 1)

    def test_screen_abstains_and_keeps_misses(self):
        r = self.run_pair(self.answers(True)[:-1], self.answers(False))
        self.assertEqual(r["held_out"]["abstain"], "unstable_screen")
        self.assertEqual(r["held_out"]["coverage"], 0)
        self.assertIsNone(r["held_out"]["accuracy_if_issued"])
        self.assertEqual(r["held_out"]["written_law_hits"], 252)
        self.assertFalse(r["meets_behavior_gate"])

    def test_binding_and_commit_integrity(self):
        first = self.answers(True)
        for bad in (self.answers(False), first + first, [dict(first[0], prompt_sha256="wrong")]):
            with self.assertRaises(ValueError):
                panel.prepare_commit(self.cases, panel.encode(bad))
        self.run_pair(first, self.answers(False))
        with self.assertRaises(FileExistsError):
            panel.commit(self.folder, self.first)
        with self.assertRaises(ValueError):
            panel.score(self.folder, self.first, self.second, "wrong")
        with self.assertRaises(FileExistsError):
            panel.prepare(self.folder)

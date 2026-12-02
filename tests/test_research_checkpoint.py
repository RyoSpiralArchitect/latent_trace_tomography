"""Public replay checks; no private source bundles, network, or ML dependencies."""

import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "ltt_checkpoint_export", ROOT / "scripts/export_research_checkpoint.py"
)
checkpoint = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checkpoint)
PUBLIC = ROOT / "reports/research_checkpoint_20261202/evidence/paired_runs.json"


class PairedCheckpointTest(unittest.TestCase):
    def setUp(self):
        self.public = checkpoint.read(PUBLIC)
        self.final = self.public["runs"]["gpt2-two-docket-fail-first-20261202"]

    def test_published_replay(self):
        checkpoint.verify(self.public)
        self.assertEqual(self.final["grade_counts"], {"hit": 0, "miss": 6, "unresolved": 0})
        cells = self.final["targets"]["U2"]
        self.assertEqual({arm["letter"] for arm in cells["arms"].values()}, {"B"})
        self.assertLess(cells["result"]["margins"]["TT"] - cells["result"]["margins"]["SS"], -4.35)

    def test_reject_tamper(self):
        for path, value in [
            (("sha256", "score.json"), "e" * 64),
            (("logical_trials",), 35),
            (("first_row",), "PASS"),
            (("pass_letter",), "A"),
            (("docket_ids", "U1"), "changed"),
            (("targets", "U1", "arms", "SS", "letter"), "A"),
            (("targets", "U1", "arms", "SS", "logit_B"), float("nan")),
            (("targets", "U2", "result", "effects", "front_shift"), 2.0),
            (("targets", "U2", "result", "grades", "front_shift"), "hit"),
            (("grade_counts", "hit"), 1),
            (("private_context",), "not in schema"),
        ]:
            with self.subTest(path=path):
                p = copy.deepcopy(self.public)
                x = p["runs"]["gpt2-two-docket-fail-first-20261202"]
                for key in path[:-1]:
                    x = x[key]
                x[path[-1]] = value
                with self.assertRaises(ValueError):
                    checkpoint.verify(p)

    def test_edge_and_letter_orientation(self):
        # Make the front shift exactly the tolerance; equality is unresolved.
        z = {"logit_A": 0.0, "logit_B": 0.0, "letter": "A"}
        arms = {k: dict(z) for k in checkpoint.ARMS}
        arms["TS"].update(logit_B=0.0002, letter="B")
        self.assertEqual(checkpoint.derive(arms, "B")["grades"]["front_shift"], "unresolved")
        arms["TS"]["logit_B"] = 0.01
        self.assertEqual(checkpoint.derive(arms, "B")["grades"]["front_shift"], "hit")
        self.assertEqual(checkpoint.derive(arms, "A")["grades"]["front_shift"], "miss")

    def test_consistent_tamper_fails_release_commitment(self):
        for target in ("source", "reading", "donor"):
            with self.subTest(target=target):
                p = copy.deepcopy(self.public)
                r = p["runs"][checkpoint.FAIL_FIRST]
                if target == "source":
                    r["sha256"]["attempt/receipt.json"] = "f" * 64
                elif target == "reading":
                    # Preserve all letters, recompute published margins, keep grades.
                    cell = r["targets"]["U2"]
                    cell["arms"]["SS"]["logit_A"] += 0.125
                    cell["result"] = checkpoint.derive(cell["arms"], r["pass_letter"])
                    self.assertEqual(
                        cell["result"]["grades"], dict.fromkeys(checkpoint.TOL, "miss")
                    )
                else:
                    p["order_only_pairs"]["U1"]["matched"]["outside_legend_ids_offsets_sha256"] = (
                        "1" * 64
                    )
                with self.assertRaisesRegex(ValueError, "release commitment"):
                    checkpoint.verify(p)

    def test_all_six_row_pairs_and_rejected_donor_text_change(self):
        pairs = self.public["order_only_pairs"]
        self.assertEqual(
            {(u, k) for u, roles in pairs.items() for k in roles},
            {(u, k) for u in checkpoint.IDS for k in checkpoint.ROLES},
        )
        for item in (r for unit in pairs.values() for r in unit.values()):
            self.assertEqual(
                item["pass_first_sha256"], item["fail_first_reordered_to_pass_first_sha256"]
            )
        pre = "intro\nlaw\nResponse map:\n"
        a = "- PASS maps to FINAL: B\n"
        b = "- FAIL maps to FINAL: A\n"
        with self.assertRaisesRegex(ValueError, "changed text outside legend"):
            checkpoint.row_pair(pre + a + b + "donor X", pre + b + a + "donor Y", {}, {})
        with self.assertRaisesRegex(ValueError, "two frozen legend orders"):
            checkpoint.row_pair(pre + a + b + "donor X", pre + a + b + "donor X", {}, {})

    def test_first_row_foil_is_frozen_only_in_last_run(self):
        for name, run in self.public["runs"].items():
            fc = run["forecast"]
            self.assertEqual(fc["thresholds"], checkpoint.TOL)
            self.assertEqual(
                fc["first_row_foil"],
                dict.fromkeys(checkpoint.TOL, "negative")
                if name == checkpoint.FAIL_FIRST
                else None,
            )
        self.final["forecast"]["first_row_foil"] = dict.fromkeys(checkpoint.TOL, "positive")
        with self.assertRaisesRegex(ValueError, "forecast contract"):
            checkpoint.verify(self.public)

import json
import unittest
from pathlib import Path
from unittest.mock import patch

import replay as r


class TestReplay(unittest.TestCase):
    def test_holdout_predictions_before_collection(self):
        plan = json.loads((r.ROOT.parent / "next.json").read_bytes())
        self.assertEqual(
            plan["parent_seal"], r.sha((r.ROOT / "predicate/freeze.json").read_bytes())
        )
        self.assertEqual(plan["relations"], ["equal", "different"])
        bits = {
            "rule": lambda eq, opposite, neg: eq ^ opposite ^ neg,
            "literal_differs": lambda eq, opposite, neg: eq,
            "ignore_not": lambda eq, opposite, neg: eq ^ opposite,
            "not_only": lambda eq, opposite, neg: eq ^ neg,
        }
        for name, first in bits.items():
            expected = "".join(
                "P" if first(eq, "distinct" in p, " not " in p) else "F"
                for eq in (True, False)
                for p in plan["predicates"]
            )
            self.assertEqual(plan["hypotheses"][name], expected)
        goal = plan["hypotheses"][plan["primary"]]
        for axis, pairs in plan["axes"].items():
            self.assertEqual(sorted(i for pair in pairs for i in pair), list(range(8)))
            for a, b in pairs:
                self.assertEqual(goal[a] == goal[b], axis == "equivalent")
                self.assertEqual(a // 4, b // 4)

    def test_archive(self):
        s = r.replay()
        self.assertEqual(sum(v["posts"] for v in s.values()), 1024)
        self.assertEqual([v["full_docket_hits"] for v in s.values()], [0, 4, 4, 4, 4])
        self.assertEqual([v["marked"] for v in s.values()], [124, 119, 244, 250, 218])
        self.assertEqual([v["shared_with_previous"] for v in s.values()], [0, 0, 0, 32, 64])
        self.assertEqual(s["heading"]["assessment"], 16)
        self.assertEqual(s["heading"]["exercise"], 0)
        self.assertEqual(s["mapping"]["patterns"], {"AABB": 16})
        self.assertEqual(
            s["mapping"]["symbol_hits"], {"FAIL_mapped": 64, "always_A": 32, "first_row": 32}
        )
        self.assertEqual(s["conflict"]["patterns"], {"PF": 64})
        self.assertEqual(s["rule"]["patterns"], {"PPFFFFPP": 16})
        self.assertEqual(s["predicate"]["patterns"], {"PFFPFPPF": 16})
        for panel, axis in (("predicate", "double"), ("rule", "advice")):
            self.assertEqual(
                s[panel]["contrasts"][axis], {"both_correct": 64, "pairs": {"FF": 32, "PP": 32}}
            )
            self.assertEqual(
                s[panel]["contrasts"][panel], {"both_correct": 64, "pairs": {"PF": 32, "FP": 32}}
            )

    def test_answer_and_repeat_binding(self):
        f, jobs, answers = r.load(
            "predicate", json.loads((r.ROOT / "index.json").read_bytes())["predicate"]
        )
        with self.assertRaises(ValueError):
            r.observations("predicate", jobs, answers[::-1])
        answers[0][1] = "I think A"
        data, stats = r.observations("predicate", jobs, answers)
        self.assertEqual(stats["unresolved"], 1)
        self.assertEqual(r.regrade("predicate", f, data)["full_docket_hits"], 3)
        data.pop(next(iter(data)))
        with self.assertRaises(ValueError):
            r.regrade("predicate", f, data)

    def test_wrong_direction_is_not_a_hit(self):
        self.assertEqual(r.paired(["FP"], "PF", [(0, 1)])["both_correct"], 0)
        self.assertEqual(r.stable("FINAL: A", "A"), "A")
        self.assertEqual(r.stable("FINAL: B", "A"), "?")

    def test_index_pin(self):
        with (
            patch.object(Path, "read_bytes", return_value=b"{}"),
            self.assertRaisesRegex(ValueError, "index hash"),
        ):
            r.replay()

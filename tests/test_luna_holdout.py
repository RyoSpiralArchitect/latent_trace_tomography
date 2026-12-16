"""Text-only checks of the two published, completed Luna archives."""

from collections import Counter
import unittest
from unittest.mock import patch

from reports import december
from reports.luna_holdout_20261216 import replay as r


class LunaHoldoutTests(unittest.TestCase):
    def test_december_counting_units(self):
        counts = december.summarize()
        panels = counts.pop("panels")
        self.assertEqual(panels["heading"]["primary_dockets"], "0/16")
        self.assertEqual([p["reused_prompts"] for p in panels.values()], [0, 0, 0, 32, 64, 0, 0])
        self.assertEqual(
            counts,
            dict(
                distinct_dockets=32,
                distinct_prompts=672,
                posts=1536,
                texts=768,
                unresolved=0,
                marked=1407,
                law_correct=768,
                exact_repeats=739,
                prefix_only_differences=29,
            ),
        )

    def test_published_results(self):
        panels = r.replay()
        for name, primary, blocks, marked, exact in (
            ("equivalence", "rule", 16, 197, 125),
            ("glossary", "binding", 8, 255, 127),
        ):
            s = panels[name]
            self.assertEqual((s["posts"], s["texts"], s["unresolved"]), (256, 128, 0))
            self.assertEqual((s["dockets"], s["exact_dockets"]), (4, 4))
            self.assertEqual((s["marked"], s["exact_repeats"]), (marked, exact))
            for key, score in s["prospective"].items():
                expected = (128, blocks) if key == primary else (64, 0)
                self.assertEqual((score["cells"], score["blocks"]), expected)
            for key, score in s["contrasts"].items():
                self.assertEqual(score["correct_pairs"], 64)
                self.assertEqual(
                    score["changed"], 64 if key in {"meaning", "query", "negation"} else 0
                )
        self.assertEqual(
            panels["glossary"]["post_hoc_cells"],
            {"first_complement": 128, "last_complement": 128, "first_complement_and_intro": 128},
        )

    def test_actual_glossary_contrasts(self):
        f, jobs, answers = r.load("glossary")
        data, _ = r.observed(jobs, answers)
        changed = {"meaning": [2, 3], "order": [2, 3], "query": [4], "meaning_and_query": [2, 3, 4]}
        for block in f["blocks"]:
            for axis, pairs in f["axes"].items():
                for i, j in pairs:
                    a, b = [data[block["id"], k][0] for k in (i, j)]
                    self.assertEqual([k for k in range(len(a)) if a[k] != b[k]], changed[axis])
                    self.assertEqual(
                        Counter(" ".join(a[2:4]).split()), Counter(" ".join(b[2:4]).split())
                    )
                    if axis == "order":
                        self.assertEqual(a[2:4], b[2:4][::-1])
                    else:
                        self.assertEqual(
                            [x.split()[1] for x in a[2:4]], [x.split()[1] for x in b[2:4]]
                        )

    def test_wrong_reversals_are_not_hits(self):
        f, jobs, answers = r.load("glossary")
        for a in answers:
            a[1] = "B" if a[1].endswith("A") else "A"
        s = r.regrade("glossary", f, jobs, answers)
        self.assertEqual(s["contrasts"]["meaning"]["changed"], 64)
        self.assertEqual(s["exact_dockets"], 0)
        self.assertTrue(all(v["correct_pairs"] == 0 for v in s["contrasts"].values()))

    def test_missing_corrupt_or_disagreeing_repeat(self):
        f, jobs, answers = r.load("equivalence")
        with self.assertRaises(ValueError):
            r.observed(jobs, answers[:-1])
        with self.assertRaises(ValueError):
            r.observed(jobs, answers[::-1])
        original = answers[0][1]
        for bad in ("A or B", "A" if original.endswith("B") else "B"):
            answers[0][1] = bad
            s = r.regrade("equivalence", f, jobs, answers)
            self.assertEqual((s["unresolved"], s["exact_dockets"]), (1, 3))
            self.assertEqual(s["contrasts"]["negation"]["correct_pairs"], 63)
        with patch.object(r, "INDEX", "0" * 64), self.assertRaisesRegex(ValueError, "hash"):
            r.replay()

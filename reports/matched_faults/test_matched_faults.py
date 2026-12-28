"""Run with python3 -I -B -S test_matched_faults.py (Python 3.10+)."""

from itertools import product
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecast import Forecast, guess, mask, observed
from marker_audit import EDGES, FORMS, contrasts
from prospective import check_design, predict
from retrospective import HERE, compute, letters, panels


def strings():
    return ("".join(bits) for bits in product("AB", repeat=4))


class Tests(unittest.TestCase):
    def test_all_keys(self):
        for x in strings():
            result = contrasts([x])
            lo, hi = result["unknown_shared_offset_bounds"]
            offsets = set()
            for key in "AB":
                err = [int(c != key) for c in x]
                for name, edges in EDGES.items():
                    j = sum(err[i] * err[k] for i, k in edges)
                    self.assertEqual(2 * j, sum(err) - result["disagreements"][name])
                    offsets.add(j - result["two_two"][name])
            self.assertEqual(offsets, {lo, hi})
            self.assertEqual(result, contrasts([x.translate(str.maketrans("AB", "BA"))]))

    def test_nonexamples(self):
        # A fixed single pair AA vs AB can have one or zero joint faults.
        self.assertEqual([int(k != "A") - int(k != "A" and k != "B") for k in "AB"], [0, 1])
        # Ternary labels break the identity: with key C, A/B is two errors.
        self.assertNotEqual(2 * 1, (1 + 1) - 1)

    def test_inputs(self):
        for value in ("", "ABA", "AAAAA", "AABC", "AABA ", "1000", "AA?A", None, ["A"] * 4):
            with self.assertRaises(ValueError):
                contrasts([value])
        for x in ("AB??", "ABAB", "?ABC", "?AB"):
            with self.assertRaises(ValueError):
                observed(x)
        with self.assertRaises(ValueError):
            contrasts([])
        with self.assertRaises(ValueError):
            Forecast([])
        with self.assertRaises(ValueError):
            predict("A", None)

    def test_markers_and_shortcuts(self):
        dev, _ = panels()
        model = Forecast(map(letters, dev))
        seen = set()
        for x, j in product(strings(), range(4)):
            q = mask(x, j)
            seen.add(q)
            p = model.p_a(q)
            flip = model.p_a(q.translate(str.maketrans("AB", "BA")))
            self.assertTrue(all(0 <= v <= 1 and v + flip[name] == 1 for name, v in p.items()))
            i, h, k = model.order[j]
            self.assertEqual(p["two_nearest"], model.short(j, q[i], q[h]))
            self.assertEqual(p["near_far"], model.short(j, q[i], q[k], far=True))
            self.assertEqual(p["nearest"], model.short(j, q[i]))
            # Dataset-specific equivalence on all 32 queries, not a general law.
            for name in ("target_relative", "two_nearest", "near_far", "nearest"):
                self.assertEqual(guess(name, p[name], observed(q)[2], q[i]), q[i])
        self.assertEqual(len(seen), 32)

    def test_replay(self):
        r = compute()
        self.assertEqual(json.loads(json.dumps(r)), json.loads((HERE / "replay.json").read_text()))
        self.assertEqual([r[k]["filings"] for k in ("dev", "transfer")], [32, 64])
        self.assertEqual(r["transfer"]["observed"]["unknown_shared_offset_bounds"], [0, 89])
        self.assertEqual(r["transfer"]["law_minus_definition_by_template"], [2, 5, 0, 0])
        self.assertEqual(
            r["transfer"]["predict_dneg"],
            dict(
                n=64, copy_dpos=44, copy_ipos=39, key=41, wins=7, losses=4, excess_hits_over_key=3
            ),
        )
        self.assertEqual(
            [d["excess_hits_over_key"] for d in r["transfer"]["dneg_by_template"]], [0, 4, -1, 0]
        )
        self.assertEqual(
            r["transfer"]["expected_dpos_dneg_faults_under_shuffle"]["template_and_equality"], 5.625
        )
        self.assertEqual(r["marker_prediction"]["pooled"]["two_nearest"]["hits"], 207)
        self.assertEqual(r["form_order"], FORMS)

    def test_scheduling(self):
        self.assertEqual(
            check_design(), dict(filings=64, slots=512, before_lock=256, after_lock=256)
        )
        for a, b in product("AB", repeat=2):
            self.assertEqual(predict(a, b)["D-"], {"primary": a, "rival": b})


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    unittest.main()

"""Independent, offline checks of the manuscript and extra decision comparisons."""

from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import unittest


def module(name):
    return runpy.run_path(str(Path(__file__).with_name(name + ".py")))


gen, score, price = (module(k) for k in ("reconstruct", "replay", "decision"))
dev, test = score["panels"]()


class TestPaper(unittest.TestCase):
    def test_contract_files(self):
        here = Path(__file__).resolve().parent
        commits = json.loads((here / "commitments.json").read_text())
        self.assertEqual(set(commits), {"dev", "test"})
        for name, folder in (("dev", "branch_crossover"), ("test", "equivalent_guard")):
            row = commits[name]
            self.assertEqual(row["protocol"], "reports/" + folder + "/protocol.md")
            protocol = (here.parent / row["protocol"]).read_bytes()
            self.assertEqual(hashlib.sha256(protocol).hexdigest(), row["protocol_sha256"])
            self.assertEqual(gen["PINS"][name], (row["jobs_sha256"], row["forecasts_sha256"]))
        self.assertEqual(commits["dev"]["settings"], commits["test"]["settings"])

    def test_prompts(self):
        for panel in ("dev", "test"):
            jobs, _ = gen["verify"](panel)
            self.assertEqual(len(jobs), 256 if panel == "dev" else 320)
        row = next(r for r in test if r["stem"] == "t0-0111")
        self.assertEqual((row["start"], row["bits"], row["repeat"]), (1, (0, 1, 0, 0), "1"))
        example = gen["prompt"](row["stem"], 1)
        self.assertIn("TUP does not hold", example)
        self.assertEqual(gen["parse"](example), (0, 1, 0, False, ("B", "A")))

    def test_original_law_contrast(self):
        pairs, strict = Counter(), defaultdict(list)
        for x in dev:
            row = x["bits"]
            correct = []
            for j in (0, 2):
                k = j + (x["same"] == j // 2)
                pairs[row[k], row[k ^ 1]] += 1
                correct.append((row[k], row[k ^ 1]) == (1, 0))
            strict[x["stem"]].append(all(correct))
        self.assertEqual((sum(pairs.values()), pairs[1, 0], pairs[0, 1]), (128, 21, 4))
        self.assertEqual(sum(all(v) for v in strict.values()), 1)

    def test_locked_forecasts(self):
        _, forecasts = gen["verify"]("test")
        losses = Counter()
        for row in test:
            for role, mask in zip(
                ("start", "definition", "law", "same_branch"), (0, 2, 1, 3), strict=True
            ):
                spec = forecasts[row["stem"] + "/" + role]
                self.assertEqual(spec["answer"], "AB"[int(row["stem"][5])])
                error = row["bits"][row["start"] ^ mask]
                for key, risk in spec["probability"].items():
                    losses[key] += (risk - error) ** 2 / 256
        actual = score["compute"]()["transfer"]["brier"]
        for key, value in losses.items():
            self.assertEqual(actual["negation" if key == "polarity" else key], value)
        self.assertTrue(all(losses["form"] < v for k, v in losses.items() if k != "form"))

    def test_primary_and_subgroups(self):
        def gaps(group):
            d, dn, i, ine = score["totals"](group)
            return dn - i, d - ine

        self.assertEqual(gaps(test), (19, 10))
        self.assertEqual(
            [gaps([x for x in test if x["same"] == e]) for e in (0, 1)], [(8, 0), (11, 10)]
        )
        by_name = defaultdict(list)
        for x in test:
            name = gen["prompt"](x["stem"], 0).split("relation ")[1][:3]
            by_name[name].append(x)
        self.assertEqual([k for k, v in by_name.items() if gaps(v)[0] <= 0], ["WIM"])
        self.assertEqual((len(by_name["WIM"]), gaps(by_name["WIM"])[0]), (8, -1))
        templates = [gaps([x for x in test if x["stem"].startswith(f"t{k}")])[0] for k in range(4)]
        self.assertEqual(templates, [8, 7, 2, 2])
        self.assertTrue(sum(templates) >= 6 and sum(n > 0 for n in templates) >= 3)

    def test_guard_does_not_read_label(self):
        # Complement every marker in a square. Decisions must be invariant; only
        # the scoring labels can change. Exhaust all 128 combinations.
        for start, bits, repeat in product(range(4), product((0, 1), repeat=4), (0, 1)):
            a, consult = score["run_rule"](bits, start, repeat)
            b, other = score["run_rule"]([1 - n for n in bits], start, 1 - repeat)
            self.assertEqual(consult, other)
            expected = {"right": "wrong", "wrong": "right", "hold": "hold"}
            self.assertEqual(b, {k: expected[v] for k, v in a.items()})
            if a["integrated"] != "hold":
                self.assertEqual(a["integrated"], a["single"])

    def test_primary_guard_and_supplement(self):
        for last in ("0", "1"):
            rows = [dict(x, repeat=last) if x["stem"] == "t0-1010" else x for x in test]
            audit = score["guard"](rows)
            result = audit["methods"]["integrated"]
            self.assertEqual(result, dict(right=48, wrong=0, hold=16, calls=137))
            self.assertEqual(
                audit["changes"], {"right->hold": 5, "right->right": 4, "wrong->hold": 11}
            )
            self.assertGreater(audit["methods"]["repeat"]["wrong"], 0)
            self.assertEqual(score["contrast"](rows, 1, 2)["gap"], 19)
        eligibility = Counter()
        for x in test:
            z = x["bits"]
            f = x["start"]
            if z[f] != z[f ^ 2] and f in (0, 3):
                eligibility[z[f]] += 1
        self.assertEqual(eligibility, {0: 6, 1: 3})

    def test_exploratory_rewrites(self):
        cross = Counter()
        held_right = []
        for x in test:
            z = x["bits"]
            f = x["start"]
            cross[z[f], "hold" if z[2] != z[3] else z[2]] += 1
            if z[f] == 0 and score["run_rule"](z, f, int(x["repeat"]))[0]["integrated"] == "hold":
                held_right.append((f // 2, x["same"]))
        self.assertEqual(cross, {(1, 0): 8, (1, "hold"): 3, (0, 0): 51, (0, "hold"): 2})
        self.assertEqual(held_right, [(1, 1)] * 5)

    def test_loss_margin(self):
        def margin(rows):
            z = score["loss_rates"](dev, rows)["brier"]
            return round((z["definition"] - z["form"]) * 65536)

        # The maximum change in the difference of squared losses for one
        # binary response is 2*abs(p_form - p_definition) / n.
        counts = score["totals"](dev)
        moves = [abs(2 * x - counts[f & 2] - counts[(f & 2) + 1]) * 4 for f, x in enumerate(counts)]
        self.assertEqual((moves, margin(test)), ([64, 64, 36, 36], 202))
        self.assertGreater(margin(test) - 3 * max(moves), 0)
        hypothetical = list(test)
        for k, r in enumerate(test[:4]):
            self.assertTrue(r["stem"].startswith("t0") and r["bits"][1] == 1)
            hypothetical[k] = dict(r, bits=(r["bits"][0], 0, *r["bits"][2:]))
        self.assertEqual(margin(hypothetical), -54)
        self.assertEqual(score["contrast"](hypothetical, 1, 2)["gap"], 15)
        self.assertEqual(
            [score["contrast"](hypothetical[i : i + 16], 1, 2)["gap"] for i in range(0, 64, 16)],
            [4, 7, 2, 2],
        )

    def test_cost_thresholds(self):
        data = price["records"]()
        self.assertEqual(data["hold_highest*"], dict(right=43, wrong=5, hold=16, calls=64))
        for a, b, wrong, review, call in (
            ("integrated", "definition", 1, 9, 4),
            ("integrated", "hold_highest*", 73, 1, 5),
            ("I+ and I-", "I- alone", 69, 1, 1),
        ):
            amounts = list(map(Decimal, (wrong, review, call)))
            self.assertEqual(price["cost"](data[a], amounts), price["cost"](data[b], amounts))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    unittest.main(verbosity=2)

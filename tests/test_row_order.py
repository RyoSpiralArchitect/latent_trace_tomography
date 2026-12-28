"""Independently read the rendered law and verify the actual paired contrasts."""

import re
import unittest
from collections import Counter, defaultdict
from hashlib import sha256

from reports.row_order import design as d, scoring as s


def oracle(text):
    lines = text.splitlines()
    glossary = dict(re.findall(r"^- (\w+) means the two codes are (\w+)\.$", text, re.M))
    first, term, second = re.fullmatch(
        r"Local law: (\w+) exactly when the relation (\w+) holds between candidate_code and required_code; else (\w+)\.",
        lines[6],
    ).groups()
    holds = (glossary[term] == "identical") == (lines[12].split()[-1] == lines[13].split()[-1])
    table = dict(re.findall(r"^- (PASS|FAIL) maps to FINAL: ([AB])$", text, re.M))
    verdict = first if holds else second
    return (
        "if" if holds else "else",
        "top" if verdict == next(iter(table)) else "bottom",
        verdict,
        table[verdict],
    )


class RowOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = d.build()
        cls.jobs = d.dispatch(cls.cases)
        cls.idx = {c["id"]: c for c in cls.cases}

    def test_isolation(self):
        groups = defaultdict(list)
        factors = Counter()
        codes = defaultdict(list)
        for c in self.cases:
            text = c["prompt"]
            self.assertEqual(sha256(text.encode()).hexdigest(), c["prompt_sha256"])
            observed = oracle(text)
            self.assertEqual(
                observed, tuple(c[k] for k in ("branch", "row", "verdict", "expected"))
            )
            factors[observed] += 1
            groups[c["stem"]].append(c)
            codes[c["filing"], c["meaning"], c["mark"], c["order"]].append(text)
        self.assertEqual(len(factors), 16)
        self.assertEqual(set(factors.values()), {8})
        self.assertEqual(len(groups), 64)
        self.assertEqual(len(codes), 64)
        for x, y in codes.values():
            self.assertEqual(
                [
                    i
                    for i, (l1, l2) in enumerate(zip(x.splitlines(), y.splitlines(), strict=True))
                    if l1 != l2
                ],
                [13],
            )
        for x, y in groups.values():
            self.assertEqual(x["expected"], y["expected"])
            a, b = x["prompt"].splitlines(), y["prompt"].splitlines()
            a[8], a[9] = a[9], a[8]
            self.assertEqual(a, b)
            self.assertEqual(d.layout(y["prompt"], "aligned"), x["prompt"])
            self.assertEqual(d.layout(x["prompt"], "reversed"), y["prompt"])
            self.assertEqual(x["prompt"].splitlines()[8].split()[1], a[6].split()[2])
            self.assertNotEqual(x["original"], y["original"])

    def test_schedule(self):
        self.assertEqual(len(set(j["id"] for j in self.jobs)), 256)
        positions = {}
        for i, j in enumerate(self.jobs):
            k, r = j["id"].split("/")
            c = self.idx[k]
            self.assertEqual(r, f"r{i // 128}")
            self.assertEqual(j["prompt"], c["prompt"])
            positions[k, r] = (i // 64) % 2
        for k in self.idx:
            self.assertNotEqual(positions[k, "r0"], positions[k, "r1"])
        for i in range(0, 256, 64):
            phase = [self.idx[j["id"].split("/")[0]] for j in self.jobs[i : i + 64]]
            self.assertEqual(len({r["stem"] for r in phase}), 64)
            self.assertEqual(
                sorted(Counter((r["branch"], r["row"], r["filing"]) for r in phase).values()),
                [2] * 32,
            )
            self.assertEqual(
                sorted(Counter((r["row"], r["expected"]) for r in phase).values()), [16] * 4
            )

    def simulate(self, rule):
        out = []
        for j in self.jobs:
            k, r = j["id"].split("/")
            c = self.idx[k]
            y = c["expected"]
            if rule(c, r):
                y = "A" if y == "B" else "B"
            out.append(
                dict(
                    id=j["id"],
                    text=y if r == "r0" else "FINAL: " + y,
                    prompt_sha256=j["prompt_sha256"],
                )
            )
        return out

    def test_outcomes(self):
        for kind, rule, win in [
            ("row", lambda c, r: c["branch"] == "else" and c["row"] == "top", True),
            (
                "template",
                lambda c, r: c["branch"] == "else" and c["template"] in ("d0", "d1"),
                False,
            ),
            ("top", lambda c, r: c["row"] == "top", False),
            (
                "one round",
                lambda c, r: c["branch"] == "else" and c["row"] == "top" and r == "r0",
                False,
            ),
            ("law", lambda c, r: False, False),
        ]:
            with self.subTest(kind=kind):
                result = s.score(self.simulate(rule))
                self.assertIs(result["primary"]["supported"], win)
                if kind == "row":
                    self.assertTrue(result["risk"]["row_catches_more"])
                    self.assertTrue(result["risk"]["row_probability_wins"])
                    self.assertEqual(result["policies"]["guards"]["swap"]["wrong"], 0)
                    self.assertEqual(result["policies"]["guards"]["repeat"]["wrong"], 32)
                    self.assertEqual(result["policies"]["layout"]["aligned"]["wrong"], 0)
                if kind == "template":
                    self.assertFalse(result["risk"]["row_catches_more"])
                if kind == "top":
                    self.assertIsNone(result["policies"]["guards"]["swap"]["error_if_accepted"])
                if kind == "law":
                    self.assertEqual(result["total"]["stable_correct"], 128)
                    self.assertEqual(result["total"]["exact"], 0)

    def test_incomplete_or_unbound(self):
        rows = self.simulate(lambda c, r: False)
        for t in (None, "invalid"):
            result = s.score([{**rows[0], "text": t}] + rows[1:])
            self.assertFalse(result["complete_valid"])
            for name in ("primary", "policies", "risk"):
                self.assertIsNone(result[name])
        self.assertEqual(s.score(rows[:-1])["total"]["missing"], 1)
        for bad in (
            rows + rows[:1],
            [{**rows[0], "prompt_sha256": "bad"}],
            [{**rows[0], "leak": "yes"}],
        ):
            with self.assertRaises(ValueError):
                s.score(bad)

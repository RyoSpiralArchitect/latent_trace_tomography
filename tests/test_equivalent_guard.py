"""Independent truth tables, negative controls and held-correct recovery tests."""

from collections import Counter, defaultdict
import re
import unittest

from reports.equivalent_guard import design as d, guard as g, scoring as s


def oracle(text):
    lines = text.splitlines()
    glossary = {x.split()[1]: x.endswith("identical.") for x in lines[2:6]}
    rule = lines[6].split()
    identity = glossary[rule[7]]
    neg = "does not hold" in lines[6]
    actual = lines[12].split()[-1] == lines[13].split()[-1]
    codes = {x.split()[1]: x[-1] for x in lines[8:10]}

    def solve(same):
        condition = (same == identity) != neg
        verdict = rule[2] if condition else rule[-1][:-1]
        return verdict, codes[verdict], ("if" if condition else "else")

    return (
        solve(actual),
        tuple(solve(x)[:2] for x in (False, True)),
        actual,
        f"{int(identity)}{int(neg)}",
    )


class TestEquivalentGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = d.build()
        cls.grid = defaultdict(dict)
        for c in cls.cases:
            cls.grid[c["stem"]][c["role"]] = c

    def simulate(self, rule):
        return [
            dict(
                id=c["id"],
                text=("BA"[c["expected"] == "B"] if rule(c) else c["expected"]),
                prompt_sha256=c["prompt_sha256"],
            )
            for c in self.cases
        ]

    def test_design(self):
        self.assertEqual(len(self.grid), 64)
        self.assertEqual(len({c["prompt"] for c in self.cases}), 256)
        self.assertEqual(len({c["prompt"].splitlines()[11] for c in self.cases}), 64)
        self.assertEqual(
            d.fresh(self.cases), "c537c7ac5965494b372af33f59df6e30e641772a997010db54bc9ab3d7542acf"
        )
        for group in self.grid.values():
            self.assertEqual(set(group), set(d.ROLES))
            truth = set()
            orig = group["start"]
            for role, c in group.items():
                text = c["prompt"]
                value, table, actual, form = oracle(text)
                self.assertEqual(value, (c["verdict"], c["expected"], c["branch"]))
                self.assertEqual(form, c["form"])
                self.assertEqual(actual, bool(c["equal"]))
                self.assertEqual(c["row"] == "top", text.splitlines()[8][-1] == value[1])
                self.assertEqual(g.inequality(text), form in ("00", "11"))
                self.assertEqual(c["prompt_sha256"], d.sha(text.encode()))
                self.assertEqual(c["expected"], orig["expected"])
                truth.add(table)
                if role == "start":
                    continue
                self.assertEqual(g.alternate(text, role), orig["prompt"])
                self.assertEqual(c["branch"] == orig["branch"], role in ("repeat", "same_branch"))
                diffs = [
                    j
                    for j, (u, v) in enumerate(
                        zip(text.splitlines(), orig["prompt"].splitlines(), strict=True)
                    )
                    if u != v
                ]
                self.assertEqual(
                    diffs, [] if role == "repeat" else [6] if role == "law" else [2 + c["query"], 6]
                )
            self.assertEqual(len(truth), 1)
            self.assertEqual({x["form"] for x in group.values()}, set(d.FORMS))

    def test_dispatch(self):
        jobs = d.dispatch(self.cases)
        self.assertEqual(len(jobs), len({x["id"] for x in jobs}))
        index = {c["id"]: c for c in self.cases}
        self.assertEqual(len(index), 320)
        for i in range(5):
            wave = [index[j["id"]] for j in jobs[64 * i : 64 * (i + 1)]]
            self.assertEqual({c["wave"] for c in wave}, {i})
            self.assertEqual(len({c["stem"] for c in wave}), 64)
            for k, n in (
                ("role", 16 if i else 64),
                ("form", 16),
                ("template", 16),
                ("verdict", 32),
                ("expected", 32),
                ("equal", 32),
                ("row", 32),
                ("branch", 32),
                ("lexicon", 32),
                ("query", 32),
            ):
                self.assertEqual(set(Counter(c[k] for c in wave).values()), {n})
            if i == 0:
                for k in (
                    "equal",
                    "branch",
                    "row",
                    "expected",
                    "verdict",
                    "lexicon",
                    "query",
                    "template",
                ):
                    self.assertEqual(
                        set(Counter((c["form"], c[k]) for c in wave).values()),
                        {4 if k == "template" else 8},
                    )
        self.assertEqual(len(d.forecasts(self.cases)), 256)

    def test_blind_guard(self):
        for row in self.grid.values():
            p = row["start"]["prompt"]
            q = row["definition"]["prompt"]
            t = row["same_branch"]["prompt"]
            for y in ("A", "B"):
                other = "B" if y == "A" else "A"
                self.assertEqual(g.decide((p, y), (q, "FINAL: " + y)), (y, "agreed"))
                self.assertEqual(g.decide((p, y), (q, "A or B")), (None, "invalid"))
                self.assertEqual(g.decide((p, None), (q, y)), (None, "invalid"))
                self.assertEqual(
                    g.decide((p, y), (q, other), (t, y))[0], y if g.inequality(p) else None
                )
                self.assertIsNone(g.decide((p, y), (q, other), (t, other))[0])
                self.assertIsNone(g.decide((p, y), (q, other), (t, None))[0])
                if g.inequality(p):
                    with self.assertRaises(ValueError):
                        g.decide((p, y), (q, other), (p, y))
            # The predicate must not need the actual codes or the correct answer.
            masked = re.sub(r"(REQ|DOC)-\w+", "REDACTED", p)
            self.assertEqual(g.inequality(masked), g.inequality(p))
            with self.assertRaises(ValueError):
                g.decide((p, "A"), (t, "A"))
            with self.assertRaises(ValueError):
                g.alternate(p + "\nLocal law: bad", "law")

    def test_scoring(self):
        for kind, rule, expect in [
            ("none", lambda c: False, False),
            ("form", lambda c: c["form"] == "01", True),
            ("all equality", lambda c: c["form"] in ("10", "01"), False),
            ("one template", lambda c: c["form"] == "01" and c["template"] == "t2", False),
            ("else", lambda c: c["branch"] == "else", False),
        ]:
            with self.subTest(kind=kind):
                z = s.evaluate(self.simulate(rule))
                self.assertIs(z["gates"]["research"]["supported"], expect)
                if kind == "form":
                    # 16 initial errors withheld, only 48/64 accepted.
                    self.assertFalse(z["gates"]["application"]["supported"])
                    self.assertEqual(z["audit"]["methods"]["integrated"]["accepted"], 48)
                    self.assertEqual(z["audit"]["recovered"], 16)
                    self.assertEqual(z["audit"]["new_wrong"], 0)
                    self.assertEqual(z["audit"]["methods"]["integrated"]["calls"], 144)
        positive = s.evaluate(self.simulate(lambda c: c["form"] == "01" and c["equal"] == 0))
        self.assertTrue(positive["gates"]["application"]["supported"])
        self.assertEqual(positive["audit"]["recovered"], 8)
        leak = s.evaluate(self.simulate(lambda c: c["form"] in ("00", "11")))
        self.assertEqual(leak["audit"]["new_wrong"], 32)
        self.assertFalse(leak["gates"]["application"]["supported"])

    def test_fail_closed(self):
        rows = self.simulate(lambda c: False)
        for obj in [
            rows[:-1],
            [dict(rows[0], text="AB")] + rows[1:],
            [dict(rows[0], text=None)] + rows[1:],
        ]:
            z = s.evaluate(obj)
            for k in ("gates", "risk", "audit", "forecast"):
                self.assertIsNone(z[k])
        for obj in (
            rows + rows[:1],
            [dict(rows[0], prompt_sha256="changed")],
            [dict(rows[0], answer="B")],
        ):
            with self.assertRaises(ValueError):
                s.evaluate(obj)

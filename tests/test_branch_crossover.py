"""Read the actual prompt and compare the induced rules, not only the generator's tags."""

from collections import Counter, defaultdict
import re
import unittest

from reports.branch_crossover import design as d, scoring as s


def parse(text):
    rows = text.splitlines()
    glossary = dict(
        re.findall(r"^- (\w+) means the two codes are (distinct|identical)\.$", text, re.M)
    )
    table = dict(re.findall(r"^- (PASS|FAIL) maps to FINAL: ([AB])$", text, re.M))
    yes, word, pol, no = re.fullmatch(
        r"Local law: (PASS|FAIL) exactly when the relation (\w+) (.+) between candidate_code and required_code; else (PASS|FAIL)\.",
        rows[6],
    ).groups()
    if not (
        yes != no
        and pol in ("holds", "does not hold")
        and set(table.values()) == set("AB")
        and len(glossary) == 4
        and word in list(glossary)[1:3]
    ):
        raise ValueError("unscorable rule")
    decisions = {}
    for relation in ("identical", "distinct"):
        matches = glossary[word] == relation
        condition = matches if pol == "holds" else not matches
        verdict = yes if condition else no
        decisions[relation] = (verdict, table[verdict], "if" if condition else "else")
    actual = "identical" if rows[12].split()[-1] == rows[13].split()[-1] else "distinct"
    return decisions, actual, word, pol, table, glossary


class BranchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = d.build()
        cls.idx = {c["id"]: c for c in cls.cases}
        cls.jobs = d.dispatch(cls.cases)

    def test_logical_equivalence_and_minimal_changes(self):
        grid = defaultdict(dict)
        for c in self.cases:
            text = c["prompt"]
            decision, actual, word, pol, table, glossary = parse(text)
            self.assertEqual(decision[actual], (c["verdict"], c["expected"], c["branch"]))
            self.assertEqual(c["row"], "top" if next(iter(table)) == c["verdict"] else "bottom")
            self.assertEqual(c["meaning"], glossary[word] == "identical")
            self.assertEqual(c["negated"], pol == "does not hold")
            self.assertEqual(c["query"], word)
            self.assertEqual(c["equal"], actual == "identical")
            grid[c["stem"]][c["meaning"], c["negated"]] = c
        self.assertEqual(len(grid), 32)
        for variants in grid.values():
            self.assertEqual(len(variants), 4)
            meaning_vocab = set()
            for (m, n), c in variants.items():
                text = c["prompt"]
                decisions, actual, word, pol, table, glossary = parse(text)
                meaning_vocab.add(tuple(x[:2] for x in decisions.values()))
                reverse = d.reverse_law(text)
                self.assertEqual(reverse, variants[m, 1 - n]["prompt"])
                self.assertEqual(d.reverse_law(reverse), text)
                for other, lines in [
                    ((m, 1 - n), [6]),
                    ((1 - m, n), [2 + list(glossary).index(word), 6]),
                ]:
                    changed = [
                        i
                        for i, (before, after) in enumerate(
                            zip(
                                text.splitlines(),
                                variants[other]["prompt"].splitlines(),
                                strict=True,
                            )
                        )
                        if before != after
                    ]
                    self.assertEqual(changed, lines)
                    self.assertNotEqual(c["branch"], variants[other]["branch"])
            self.assertEqual(len(meaning_vocab), 1)
        for bad in ["", "Local law: invalid", text + "\n" + text]:
            with self.assertRaises(ValueError):
                d.reverse_law(bad)

    def test_schedule(self):
        self.assertEqual(len(self.idx), 128)
        self.assertEqual(len(self.jobs), 256)
        self.assertEqual(len({j["id"] for j in self.jobs}), 256)
        for w in range(8):
            phase = []
            for j in self.jobs[32 * w : 32 * w + 32]:
                k, round_id = j["id"].split("/")
                self.assertEqual(round_id, "r" + str(w // 4))
                c = self.idx[k]
                self.assertEqual(j["prompt"], c["prompt"])
                self.assertEqual(j["prompt_sha256"], d.sha(j["prompt"].encode()))
                self.assertEqual(c["wave"], w if w < 4 else 7 - w)
                phase.append(c)
            self.assertEqual(len({c["stem"] for c in phase}), 32)
            self.assertEqual(
                len(
                    {
                        (c["branch"], c["negated"], c["row"], c["verdict"], c["expected"])
                        for c in phase
                    }
                ),
                32,
            )
        self.assertEqual(
            set(Counter((c["filing"], c["branch"], c["negated"]) for c in self.cases).values()), {4}
        )

    def simulate(self, rule):
        rows = []
        for j in self.jobs:
            name, r = j["id"].split("/")
            c = self.idx[name]
            y = c["expected"]
            if rule(c, r):
                y = "AB"[y == "A"]
            rows.append(
                dict(
                    id=j["id"],
                    text=y if r == "r0" else "FINAL: " + y,
                    prompt_sha256=c["prompt_sha256"],
                )
            )
        return rows

    def test_controls(self):
        for kind, rule, win in [
            ("effective", lambda c, r: c["branch"] == "else", True),
            ("raw", lambda c, r: c["meaning"] != c["equal"], False),
            ("negation", lambda c, r: c["negated"], False),
            ("one_round", lambda c, r: c["branch"] == "else" and r == "r0", False),
            ("one_template", lambda c, r: c["branch"] == "else" and c["template"] == "d1", False),
            ("positive_only", lambda c, r: c["branch"] == "else" and c["negated"] == 0, False),
            ("inverse", lambda c, r: c["branch"] == "if", False),
            ("law", lambda c, r: False, False),
        ]:
            with self.subTest(kind=kind):
                result = s.evaluate(self.simulate(rule))
                self.assertIs(result["primary"]["supported"], win)
                if kind in ("effective", "raw", "negation"):
                    b = result["forecast"]["brier"]
                    self.assertEqual(min(b, key=b.get), kind)
                if kind == "effective":
                    self.assertEqual(result["pattern_counts"]["else_only"], 32)
                    self.assertEqual(result["contrasts"]["law"]["calls"]["else_only_wrong"], 128)
                    self.assertEqual(result["agreement"]["repeat"]["wrong"], 32)
                    self.assertEqual(result["agreement"]["rewrite"]["abstained"], 64)
                if kind == "law":
                    self.assertEqual(result["total"]["stable_right"], 128)
                    self.assertEqual(result["total"]["same_text"], 0)

    def test_invalid_missing_duplicates(self):
        good = self.simulate(lambda c, r: False)
        for data in (
            good[:-1],
            [dict(good[0], text="ambiguous")] + good[1:],
            [dict(good[0], text=None)] + good[1:],
        ):
            result = s.evaluate(data)
            self.assertEqual(result["total"]["valid"], 255)
            for k in ("primary", "forecast", "agreement"):
                self.assertIsNone(result[k])
        for bad in (
            good + good[:1],
            [dict(good[0], prompt_sha256="changed")],
            [dict(good[0], extra="label")],
        ):
            with self.assertRaises(ValueError):
                s.evaluate(bad)

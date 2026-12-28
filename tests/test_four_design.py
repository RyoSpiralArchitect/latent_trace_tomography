"""Reconstruct the four-term forecasts from the actual prompt, not the factor bits."""

import re
import unittest
from collections import Counter
from hashlib import sha256

from reports.four_term.design import build_cases


class FourDesignTests(unittest.TestCase):
    def test_text_oracle(self):
        contexts = {}
        for case in build_cases():
            with self.subTest(case=case["id"]):
                prompt = case["prompt"]
                self.assertEqual(sha256(prompt.encode()).hexdigest(), case["prompt_sha256"])
                lines = prompt.splitlines()
                intro = lines[0].split(";")[0].split()[-1]
                rows = re.findall(
                    r"^- (\w+) means the two codes are (distinct|identical)\.$", prompt, re.M
                )
                terms, meanings = zip(*rows)
                self.assertCountEqual(terms, ["KEL", "VUM", "ZIB", "NUF"])
                self.assertNotEqual(meanings[0], meanings[-1])
                first, query, second = re.fullmatch(
                    r"Local law: (PASS|FAIL) exactly when the relation (\w+) holds "
                    r"between candidate_code and required_code; else (PASS|FAIL)\.",
                    lines[6],
                ).groups()
                self.assertNotEqual(first, second)
                table = dict(re.findall(r"^- (PASS|FAIL) maps to FINAL: ([AB])$", prompt, re.M))
                self.assertCountEqual(table.values(), "AB")
                heading, advice = lines[10].split(" (not law): ")
                docket = lines[11].removeprefix("Docket: ")
                self.assertEqual(docket, case["docket"])
                required = lines[12].removeprefix("Required code = ")
                candidate = lines[13].removeprefix("Candidate code = ")
                actual = "identical" if candidate == required else "distinct"
                holds = dict(rows)[query] == actual
                bits = (
                    terms[1:3].index(query),
                    meanings[1] == "identical",
                    meanings[2] == "identical",
                    candidate == required,
                    ("exercise", "assessment").index(intro),
                    "AB".index(table[first]),
                )
                self.assertEqual(case["bits"], "".join(str(int(b)) for b in bits))
                context = (first, next(iter(table)), heading, advice, meanings[0], terms)
                self.assertEqual(contexts.setdefault(docket, context), context)

                law = {True: table[first], False: table[second]}
                by_intro = {"exercise": "AB", "assessment": "BA"}[intro]
                shortcuts = {}
                for name, (term, meaning) in zip(("first", "left", "right", "last"), rows):
                    truth = meaning == actual
                    shortcuts[name] = truth if term == query else not truth
                expected = {f"{name}_complement": law[v] for name, v in shortcuts.items()}
                expected.update(
                    binding=law[holds],
                    intro=by_intro[holds],
                    first_complement_and_intro=by_intro[shortcuts["first"]],
                    equality=law[candidate == required],
                    advice=table[advice],
                    always_a="A",
                    always_b="B",
                )
                self.assertEqual(case["predictions"], expected)

        self.assertEqual(len(contexts), 4)
        *balanced, rotations = zip(*contexts.values())
        for field in balanced:
            self.assertCountEqual(Counter(field).values(), [2, 2])
        for column in zip(*rotations):
            self.assertEqual(len(set(column)), 4)

    def test_isolated_contrasts(self):
        cases = build_cases()
        self.assertEqual(len(cases), 256)
        self.assertEqual(len({case["prompt"] for case in cases}), 256)
        index = {(c["docket"], c["bits"]): c for c in cases}
        self.assertEqual(len(index), 256)
        for (docket, bits), case in index.items():
            query, left, right = bits[:3]
            reverses = (left != right, query == "0", query == "1", True, False, True)
            for i, changes in enumerate(([6], [3], [4], [13], [0], [8, 9])):
                if bits[i] == "1":
                    continue
                with self.subTest(case=case["id"], axis=i):
                    other = index[docket, bits[:i] + "1" + bits[i + 1 :]]
                    a, b = case["prompt"].splitlines(), other["prompt"].splitlines()
                    changed = [j for j, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
                    self.assertEqual(changed, changes)
                    flipped = case["predictions"]["binding"] != other["predictions"]["binding"]
                    self.assertEqual(flipped, reverses[i])

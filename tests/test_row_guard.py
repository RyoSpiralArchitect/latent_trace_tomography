import unittest

from reports.row_order import design, guard


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.x = "Response map:\n- PASS maps to FINAL: B\n- FAIL maps to FINAL: A\n"
        self.y = guard.alternate(self.x)

    def test_flip_without_answer(self):
        groups = {}
        for case in design.build():
            groups.setdefault(case["stem"], {})[case["order"]] = case["prompt"]
        for pair in groups.values():
            self.assertEqual(guard.alternate(pair["aligned"]), pair["reversed"])
            self.assertEqual(guard.alternate(pair["reversed"]), pair["aligned"])

    def test_not_a_solver(self):
        for y in "AB":
            self.assertEqual(
                guard.decide(self.x, y, self.y, "FINAL: " + y), {"decision": y, "status": "agree"}
            )
        self.assertEqual(
            guard.decide(self.y, "A", self.x, "B"), {"decision": None, "status": "disagree"}
        )
        for value in (None, "", "a", "A because ...", "FINAL: A or B"):
            self.assertEqual(
                guard.decide(self.x, value, self.y, value),
                {"decision": None, "status": "missing_or_invalid"},
            )

    def test_contaminated_comparisons(self):
        for prompt in [self.x, self.y + " ", self.y.replace("FINAL: B", "FINAL: A")]:
            with self.assertRaises(ValueError):
                guard.decide(self.x, "B", prompt, "B")
        for prompt in [
            "",
            self.x + self.x,
            self.x.replace("PASS", "FAIL"),
            self.x.replace("FINAL: A", "FINAL: B"),
            self.x + "- FAIL maps to FINAL: B",
            "Response map:",
        ]:
            with self.assertRaises(ValueError):
                guard.alternate(prompt)

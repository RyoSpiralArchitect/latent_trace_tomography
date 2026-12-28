"""Independent checks for the post-review computations and their presentation."""

from collections import Counter
from datetime import datetime
from fractions import Fraction
from itertools import permutations, product
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "review_analysis.py"))
S, M = R["S"], R["M"]
dev, test = S["panels"]()
summary = R["compute"]()


def tex(key):
    return (HERE / f"{key}.tex").read_text()


class TestRevision(unittest.TestCase):
    def test_cross_round_development_starts(self):
        readings = {(r["stem"], int(r["round"])): r["bits"] for r in dev}
        results = []
        for comparison_round in (0, 1):
            tally = Counter()
            for stem, rnd in readings:
                if rnd:
                    continue
                t, j, e, k = map(int, (stem[1], stem[3], stem[5], stem[6]))
                for m in (0, 1):
                    f = 2 * m + ((t + j + e + k + m) % 2)
                    initial = readings[stem, 0][f]
                    checks = readings[stem, comparison_round]
                    if initial == checks[f ^ 2]:
                        tally["accepted_error" if initial else "accepted_right"] += 1
                    elif initial:
                        tally["deferred_error"] += 1
                    else:
                        tally["deferred_right"] += 1
                        tally["recovered"] += f in (0, 3) and checks[f ^ 3] == initial
            results.append(tally)
        # A same-round shortcut changes a count; only the second replay describes Section 5.
        self.assertEqual((results[0]["accepted_right"], results[0]["recovered"]), (48, 7))
        self.assertEqual(
            results[1],
            {"accepted_right": 47, "deferred_right": 10, "deferred_error": 7, "recovered": 8},
        )
        self.assertEqual(
            S["development_guard"](dev), {"right->hold": 2, "wrong->hold": 7, "right->right": 8}
        )

    def test_exact_example_and_transformations(self):
        text = tex("stimulus").split("\\begin{verbatim}\n")[1].split("\n\\end{verbatim}")[0]
        self.assertEqual(text, M["prompt"]("t0-0111", 1))
        for f, adj, op, v1, v0 in (
            (3, "identical", "does not hold", "FAIL", "PASS"),
            (0, "distinct", "holds", "FAIL", "PASS"),
            (2, "identical", "holds", "PASS", "FAIL"),
        ):
            alt = (
                text.replace(
                    "TUP means the two codes are distinct", f"TUP means the two codes are {adj}"
                )
                .replace("law: PASS", "law: " + v1)
                .replace("else FAIL", "else " + v0)
                .replace("TUP does not hold", "TUP " + op)
            )
            self.assertEqual(alt, M["prompt"]("t0-0111", f))

    def test_linked_assignments(self):
        for row in test:
            t = int(row["stem"][1])
            h, low = divmod(t, 2)
            doc = M["prompt"](row["stem"], row["start"])
            first_map = doc.split("Response map:\n")[1].splitlines()[0]
            m, n = divmod(row["start"], 2)
            self.assertEqual(m, int(first_map.endswith("B")) ^ h)
            self.assertEqual(n, row["same"] ^ int(row["stem"][4]) ^ low)
            self.assertEqual("law: FAIL exactly" in doc, m ^ low)
            self.assertEqual("(not law): FAIL" in doc, h ^ low)
            self.assertEqual(row["start"] in (0, 3), m == n)

    def test_overlap_iff_for_every_possible_square(self):
        # Exhaustive equivalence for all binary response patterns, not only observed ones.
        for bits in product(range(2), repeat=4):
            wrong = False
            for f in range(4):
                policy, _ = S["run_rule"](bits, f, 0)
                self.assertEqual(R["accepted"](bits, f), policy["integrated"] != "hold")
                wrong |= policy["integrated"] == "wrong"
            self.assertEqual(wrong, any(bits[a] and bits[b] for a, b in ((0, 2), (1, 3), (0, 3))))
        self.assertEqual(summary["test"]["joint_errors"], [0] * 3)
        self.assertEqual(summary["dev_within_round"]["joint_errors"], [0] * 3)
        self.assertEqual(summary["test"]["masks"]["0110"], 1)

    def test_assigned_alternatives(self):
        observed = summary["confirmation"]
        for name, right, wrong, defer, calls in (
            ("unrestricted_s", 49, 1, 14, 148),
            ("all_four", 33, 0, 31, 256),
            ("all_five", 32, 0, 32, 320),
        ):
            self.assertEqual(
                observed[name], dict(right=right, wrong=wrong, defer=defer, calls=calls)
            )
        for mask, entry in enumerate(summary["reassignment_xor"]):
            policy = S["guard"]([dict(r, start=r["start"] ^ mask) for r in test])["methods"]
            self.assertEqual(
                entry,
                dict(
                    initial_right=policy["single"]["right"],
                    accepted=policy["integrated"]["right"],
                    calls=policy["integrated"]["calls"],
                ),
            )
            self.assertEqual(policy["integrated"]["wrong"], 0)

    def test_assignment_extrema(self):
        # Exhaustive independent check with 4!=24 assignments in each small block.
        for offset in range(0, len(test), 4):
            rows = test[offset : offset + 4]
            values = []
            for p in permutations(range(4)):
                count = kept = 0
                for r, f in zip(rows, p):
                    tags, _ = S["run_rule"](r["bits"], f, 0)
                    count += tags["single"] == "right"
                    kept += tags["integrated"] != "hold"
                values.append((count, kept))
            bounds = [b for column in zip(*values) for b in (min(column), max(column))]
            self.assertEqual(bounds, R["balanced_range"](rows, 1))
        self.assertEqual(summary["balanced_extrema"], [36, 64, 35, 57])

    def test_forecast_and_filter_tables(self):
        names = [r"\Dpos", r"\Dneg", r"\Ipos", r"\Ineg"]
        counts = S["totals"](dev), S["totals"](test)
        for f, name in enumerate(names):
            before, after = (x[f] for x in counts)
            condition = "Equality" if f in (1, 2) else "Inequality"
            tenths = (1000 * after + 32) // 64  # round half up
            row = f"{name} & {condition} & {before} & {after} & {tenths / 10:.1f}"
            self.assertIn(row + r"\%", tex("forecast"))
        rates = S["loss_rates"](dev, test)["brier"]
        rates["additive"] = summary["brier_x65536"]["additive"] / 65536
        scores = [
            line.split(" & ")[-1].removesuffix("\\\\").removeprefix(r"\textbf{").rstrip("}")
            for line in tex("forecast").splitlines()
            if line.count(" & ") == 2 and not line.startswith("Predictor")
        ]
        keys = ("form", "condition", "negation", "branch", "constant", "definition", "additive")
        self.assertEqual(scores, [f"{rates[k]:.5f}" for k in keys])
        audit = tex("audit").replace(r"\textbf{", "").replace("}", "")
        methods = S["guard"](test)["methods"]
        for key, name in (
            ("single", "First answer"),
            ("repeat", "Repeat R"),
            ("law", "Law L"),
            ("same_branch", "Same branch S"),
            ("definition", "Definition D"),
            ("orientation_alone", "D, release eligible directly"),
            ("extra_repeat", "D, confirm eligible with R"),
            ("extra_law", "D, confirm eligible with L"),
            ("integrated", "D, confirm eligible with S"),
        ):
            item = methods[key]
            row = " & ".join([name, *(str(item[k]) for k in ("right", "wrong", "hold"))])
            pct = (1000 * (64 - item["hold"]) + 32) // 64
            self.assertIn(row + f" & {pct / 10:.1f}\\% & {item['calls']}", audit)
        left, right = S["pairs"](dev), S["pairs"](test)
        for key, triplet in left.items():
            first, second = [names[S["F"].index(x)] for x in key.split("+")]
            line = next(
                s for s in tex("overlap").splitlines() if s.startswith(f"{first}, {second} &")
            )
            self.assertEqual(
                line.split(" & ")[2:4], [" / ".join(map(str, v)) for v in (triplet, right[key])]
            )

    def test_independent_brier(self):
        # Directly group development responses. Use the additive risk p(m)+p(n)-mean.
        y = [(i // 2, i % 2, v) for r in dev for i, v in enumerate(r["bits"])]
        constant = Fraction(sum(row[-1] for row in y), len(y))
        total = Counter()
        for f in range(4):
            m, n = divmod(f, 2)
            pm = Fraction(sum(v for a, _, v in y if a == m), 128)
            pn = Fraction(sum(v for _, b, v in y if b == n), 128)
            full = Fraction(sum(v for a, b, v in y if (a, b) == (m, n)), 64)
            for name, p in (
                ("constant", constant),
                ("definition", pm),
                ("additive", pm + pn - constant),
                ("four", full),
            ):
                self.assertTrue(0 <= p <= 1)
                total[name] += sum((r["bits"][f] - p) ** 2 for r in test) * 256
        self.assertEqual(summary["brier_x65536"], total)
        self.assertEqual(total, dict(constant=8499, definition=7854, additive=7777, four=7652))

    def test_figure_and_templates(self):
        blocks = summary["by_template"]
        self.assertEqual([b["gain_vs_definition_x65536"] for b in blocks], [750, -18, -18, 94])
        self.assertEqual([b["assigned"]["right"] for b in blocks], [10, 9, 16, 13])
        for t, b in enumerate(blocks):
            joint = b["primary"]
            cells = [joint[k] for k in ("left", "right", "both", "neither")]
            self.assertEqual(sum(cells), 16)
            self.assertIn("\\stripe" + "".join("{%s}" % x for x in [t, *cells]), tex("paired"))
            d, dn, i, ine = b["errors"]
            lo, hi = b["initial_right_then_accepted_ranges"][2:]
            scale = b["gain_vs_definition_x65536"] / 65536
            line = (
                f"{t} & {dn} & {i} & {d} & {ine} & "
                + "$+"
                + str(dn - i)
                + "$ & "
                + f"${scale:+.5f}$ & {b['assigned']['right']} & {lo}--{hi}"
            )
            self.assertIn(line, tex("appendix"))

    def test_acquisition(self):
        acq = summary["acquisition"]
        self.assertEqual(acq["dev_errors_initial_59"], 8)
        self.assertEqual(acq["dev_errors_supplement_197"], 25)
        self.assertEqual(acq["dev_changed_of_128"], 1)
        self.assertEqual(acq["transfer_start_repeat_bits"], {"11": 10, "00": 52, "01": 1, "10": 1})
        extract = json.loads((HERE / "timeline.json").read_text())
        previous = None
        commits = json.loads((HERE / "commitments.json").read_text())
        for part, starts, texts in (
            ("dev_initial", 60, 59),
            ("dev_supplement", 197, 197),
            ("test_initial", 320, 319),
            ("test_supplement", 1, 1),
        ):
            e = extract[part]
            self.assertEqual((e["generation_starts"], e["responses"]), (starts, texts))
            if part.endswith("initial"):
                panel = commits[part.split("_")[0]]
                self.assertEqual(e["lock_sha256"], panel["parent_sha256"])
                self.assertEqual(e["locked_utc"], panel["locked_utc"])
            times = [
                datetime.fromisoformat(e[k]) for k in ("locked_utc", "first_start_utc", "ended_utc")
            ]
            self.assertEqual(times, sorted(times))
            self.assertTrue(previous is None or previous < times[0])
            self.assertIn(
                " & ".join([v.strftime("%H:%M:%S") for v in times] + [str(starts), str(texts)]),
                tex("acquisition"),
            )
            previous = times[-1]

    def test_public_record(self):
        self.assertEqual(summary, json.loads((HERE / "review_analysis.json").read_text()))
        main = tex("wording")
        self.assertIn("\\input{question}", main)
        self.assertIn("\\input{paired}", tex("question"))
        for key in ("stimulus", "overlap", "acquisition", "appendix"):
            self.assertIn("\\input{" + key + "}", main)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    unittest.main(verbosity=2)

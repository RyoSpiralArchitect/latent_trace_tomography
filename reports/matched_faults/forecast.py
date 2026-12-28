"""Forecast one withheld marker from three observations, never a correctness bit.

The fit set is a list of complete development squares, without gold labels.
Each prediction takes a string with exactly one question mark; its position
indicates the held form. Fractions keep small differences deterministic.
"""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations

from marker_audit import MATCH, validate


def mask(x, j):
    validate(x)
    if type(j) is not int or j not in range(4):
        raise ValueError("specify one of four held positions")
    return x[:j] + "?" + x[j + 1 :]


def observed(x):
    if type(x) is not str or x.count("?") != 1:
        raise ValueError("one hidden target required")
    validate(x.replace("?", "A"))
    j = x.index("?")
    majority = "A" if x.count("A") >= 2 else "B"
    dissent = next((name for k, name in MATCH.items() if x[j ^ k] != majority), "none")
    return j, dissent, majority


def groups(j, dissent):
    return {
        "pooled": (),
        "target": (j,),
        "target_split": (j, dissent != "none"),
        "relative_only": (dissent,),
        "target_relative": (j, dissent),
    }


class Forecast:
    """Add-one frequencies for deviating from the majority, including unseen cells."""

    def __init__(self, development):
        self.events = defaultdict(Counter)
        self.n = 0
        self.distance = Counter()
        train = []
        for raw in development:
            x = validate(raw)
            train.append(x)
            self.n += 1
            for i, j in combinations(range(4), 2):
                self.distance[i, j] += x[i] != x[j]
                self.distance[j, i] += x[i] != x[j]
            for j in range(4):
                _, dissent, majority = observed(mask(x, j))
                for name, group in groups(j, dissent).items():
                    self.events[name, group][x[j] != majority] += 1
        if not self.n:
            raise ValueError("empty development panel")
        self.order = tuple(
            tuple(sorted((k for k in range(4) if j != k), key=lambda k: (self.distance[j, k], k)))
            for j in range(4)
        )
        self.partner = tuple(p[0] for p in self.order)
        for j, (i, h, k) in enumerate(self.order):
            for x in train:
                for second in (h, k):
                    self.events["pair", (j, second, x[i] == x[second])][x[i] != x[j]] += 1

    def single(self, j, rank, marker):
        if type(j) is not int or j not in range(4) or type(rank) is not int or rank not in range(3):
            raise ValueError("invalid target or probe rank")
        if marker not in ("A", "B"):
            raise ValueError("invalid probe")
        p = Fraction(1 + self.distance[j, self.order[j][rank]], 2 + self.n)
        return p if marker == "B" else 1 - p

    def short(self, j, first, second=None, *, far=False):
        """One or two actual probes only. Never inspect a hidden third response."""
        if type(j) is not int or j not in range(4) or first not in ("A", "B"):
            raise ValueError("invalid target or first probe")
        i, h, k = self.order[j]
        if second is None:
            return self.single(j, 0, first)
        else:
            if second not in ("A", "B"):
                raise ValueError("invalid second probe")
            c = self.events.get(("pair", (j, k if far else h, first == second)), Counter())
            p = Fraction(1 + c[True], 2 + c.total())
        return p if first == "B" else 1 - p

    def p_a(self, query):
        j, dissent, majority = observed(query)
        forecasts = {"majority": Fraction(majority == "A")}
        for name, group in groups(j, dissent).items():
            c = self.events.get((name, group), Counter())
            p = Fraction(c[True] + 1, c.total() + 2)
            forecasts[name] = p if majority == "B" else 1 - p
        i, h, k = self.order[j]
        forecasts["nearest"] = self.short(j, query[i])
        forecasts["single_second"] = self.single(j, 1, query[h])
        forecasts["single_third"] = self.single(j, 2, query[k])
        forecasts["two_nearest"] = self.short(j, query[i], query[h])
        forecasts["near_far"] = self.short(j, query[i], query[k], far=True)
        return forecasts


def guess(name, p, majority, first):
    if name in {"single_second", "single_third"} and p == Fraction(1, 2):
        return "A"  # No access to another probe when resolving a tie.
    tie = first if name in {"nearest", "two_nearest", "near_far"} else majority
    return tie if p == Fraction(1, 2) else ("A" if p > Fraction(1, 2) else "B")


def score(predictions, outcome, majority, first):
    if any(v not in ("A", "B") for v in (outcome, majority, first)):
        raise ValueError("expected valid markers")
    results = {}
    for name, p in predictions.items():
        pick = guess(name, p, majority, first)
        results[name] = ((p - int(outcome == "A")) ** 2, int(pick == outcome))
    return results

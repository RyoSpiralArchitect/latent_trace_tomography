"""Binary marker contrasts. Fixed order: D+, D-, I+, I-. No prompt or key input."""

from collections import Counter
from itertools import combinations

FORMS = ("D+", "D-", "I+", "I-")
# XOR 1 flips the law bit; 2 flips the definition bit; 3 flips both.
MATCH = {1: "law", 2: "definition", 3: "both"}
EDGES = {name: tuple((i, i ^ k) for i in range(4) if i < i ^ k) for k, name in MATCH.items()}


def validate(markers):
    if type(markers) is not str or len(markers) != 4 or any(m not in "AB" for m in markers):
        raise ValueError("one complete four-marker A/B string in fixed form order is required")
    return markers


def contrasts(squares):
    """Compare two-pair checks on exactly the same four outputs per filing.

    Bounds have joint endpoints: one unknown offset for all three matchings.
    They are not probabilities, nor do we impute correctness from agreement.
    """
    disagree, split = Counter(), Counter()
    four = three = 0
    for raw in squares:
        x = validate(raw)
        minority = min(x.count("A"), x.count("B"))
        four += minority == 0
        three += minority == 1
        for name, edges in EDGES.items():
            n = sum(x[i] != x[j] for i, j in edges)
            disagree[name] += n
            split[name] += minority == 2 and n == 0
    total = four + three + sum(split.values())
    if not total:
        raise ValueError("empty panel")
    delta = {}
    for a, b in combinations(EDGES, 2):
        difference = split[a] - split[b]
        if 2 * difference != disagree[b] - disagree[a]:
            raise ArithmeticError("internal disagreement mismatch")
        delta[f"{a}-{b}"] = difference
    return dict(
        squares=total,
        pair_checks_per_matching=2 * total,
        unanimous=four,
        three_one=three,
        two_two=dict(split),
        disagreements=dict(disagree),
        joint_fault_difference=delta,
        unknown_shared_offset_bounds=[0, three + 2 * four],
    )

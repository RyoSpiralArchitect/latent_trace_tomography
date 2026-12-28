"""Recompute the manuscript from normalized error bits, Python 3.10+, no network."""

from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DIGEST = "9cfd0b0f31e840ebf5df20ab6de210fa2f8eb51c09c35daa1f0ef7c86d5c494d"
F = ("dpos", "dneg", "ipos", "ineg")
SIGNS = {"definition": (1, 1, -1, -1), "negation": (-1, 1, -1, 1), "condition": (-1, 1, 1, -1)}


def panels():
    path = HERE / "observations.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST
    with path.open(newline="") as stream:
        obs = list(csv.DictReader(stream))
    assert len(obs) == 128 and len(set((x["stem"], x["round"]) for x in obs)) == 128
    for row in obs:
        row["bits"] = tuple(int(row[k]) for k in F)
        assert set(row["bits"]) <= {0, 1}
        row["same"] = int(row["equal"])
        if row["panel"] == "test":
            t, e, v, answer, r = map(int, row["stem"][1] + row["stem"][3:])
            a, b = divmod(t, 2)
            assert e == row["same"] and row["round"] == "0"
            assert int(row["lex"]) == e ^ answer ^ a
            row["start"] = int(row["first"][1:], 2)
            assert row["start"] == 2 * (answer ^ r ^ a) + (e ^ v ^ b)
        row["errors_by_branch"] = dict(if_=0, otherwise=0)
        for error, sign in zip(row["bits"], SIGNS["condition"], strict=True):
            branch = "if_" if (sign == 1) == bool(row["same"]) else "otherwise"
            row["errors_by_branch"][branch] += error
    dev, test = ([x for x in obs if x["panel"] == p] for p in ("dev", "test"))
    assert len(dev) == len(test) == 64 and len({x["stem"] for x in dev}) == 32
    assert Counter(row["start"] for row in test) == dict.fromkeys(range(4), 16)
    return dev, test


def totals(rows):
    return [sum(x["bits"][j] for x in rows) for j in range(4)]


def contrast(rows, left, right):
    n = Counter((x["bits"][left], x["bits"][right]) for x in rows)
    return dict(left=n[1, 0], right=n[0, 1], both=n[1, 1], neither=n[0, 0], gap=n[1, 0] - n[0, 1])


def pairs(rows):
    return {
        F[i] + "+" + F[j]: [z["neither"], z["both"], z["left"] + z["right"]]
        for i, j in combinations(range(4), 2)
        for z in [contrast(rows, i, j)]
    }


def branches(rows):
    return [sum(z["errors_by_branch"][k] for z in rows) for k in ("if_", "otherwise")]


def loss_rates(dev, test):
    # Balance gives orthogonal contrasts. The definition baseline is retrospective.
    n = 4 * len(dev)
    base = totals(dev)
    mu = Q(sum(base), n)
    weights = {k: Q(sum(i * j for i, j in zip(base, z)), n) for k, z in SIGNS.items()}
    risk = {k: [mu + c * sign for sign in SIGNS[k]] for k, c in weights.items()}
    risk.update(constant=[mu] * 4, form=[Q(e, len(dev)) for e in base])
    by_branch = [Q(i, n // 2) for i in branches(dev)]
    all_bs = Counter()
    for x in test:
        for i, error in enumerate(x["bits"]):
            for name, q in risk.items():
                all_bs[name] += (error - q[i]) ** 2
            idx = int((SIGNS["condition"][i] > 0) != bool(x["same"]))
            all_bs["branch"] += (error - by_branch[idx]) ** 2
    bs = {k: v / (4 * len(test)) for k, v in all_bs.items()}
    resp = totals(test)
    terms = {
        k: 2 * w * Q(sum(i * j for i, j in zip(resp, SIGNS[k])), 4 * len(test)) - w * w
        for k, w in weights.items()
    }
    assert bs["constant"] - bs["form"] == sum(terms.values())
    assert all(bs["constant"] - bs[k] == val for k, val in terms.items())
    return dict(
        brier={k: float(v) for k, v in bs.items()}, gain={k: float(v) for k, v in terms.items()}
    )


def run_rule(bits, start, rep):
    # Bits encode correctness for scoring. Equality of two bits is equality of
    # their markers ONLY because the task is binary and the gold symbol is fixed.
    first = bits[start]
    clash = first != bits[start ^ 2]
    consult = clash and start in (0, 3)
    keep = {
        "single": True,
        "repeat": first == rep,
        "definition": not clash,
        "law": first == bits[start ^ 1],
        "same_branch": first == bits[start ^ 3],
        "orientation_alone": not clash or consult,
        "extra_repeat": not clash or (consult and first == rep),
        "extra_law": not clash or (consult and first == bits[start ^ 1]),
        "integrated": not clash or (consult and first == bits[start ^ 3]),
    }
    return {k: ("wrong" if first else "right") if ok else "hold" for k, ok in keep.items()}, consult


def guard(rows):
    report = {}
    tally = Counter()
    for x in rows:
        first = x["start"]
        tags, third = run_rule(x["bits"], first, int(x["repeat"]))
        for k, val in tags.items():
            state = report.setdefault(k, dict(right=0, wrong=0, hold=0, calls=0))
            state[val] += 1
            state["calls"] += (1 if k == "single" else 2) + int(
                third and k in ("extra_repeat", "extra_law", "integrated")
            )
        if tags["definition"] == "hold":
            tally[tags["single"] + "->" + tags["integrated"]] += 1
    return dict(methods=report, changes=tally)


def development_guard(dev):
    keyed = {(r["stem"], int(r["round"])): r["bits"] for r in dev}
    table = Counter()
    for stem in sorted({r["stem"] for r in dev}):
        for meaning in (0, 1):
            t, j, e, m = map(int, (stem[1], stem[3], stem[5], stem[6]))
            start = 2 * meaning + ((t + j + e + m + meaning) % 2)
            bits = list(keyed[stem, 1])
            rep = bits[start]
            bits[start] = keyed[stem, 0][start]
            tags, _ = run_rule(bits, start, rep)
            if tags["definition"] == "hold":
                table[tags["single"] + "->" + tags["integrated"]] += 1
    return dict(table)


def sensitivity(dev, test):
    groups = {}
    for axis, fn in [("template", lambda x: x["stem"][:2]), ("lex", lambda x: x["lex"])]:
        for value in sorted({fn(x) for x in test}):
            inside = [x for x in test if fn(x) == value]
            outside = [x for x in test if fn(x) != value]
            sub = loss_rates(dev, outside)["brier"]
            groups[axis + ":" + value] = dict(
                errors=totals(inside),
                gap=contrast(inside, 1, 2)["gap"],
                omitted_gap=contrast(outside, 1, 2)["gap"],
                omitted_n=len(outside),
                omitted_gain_vs_definition=sub["definition"] - sub["form"],
                integrated=guard(inside)["methods"]["integrated"],
            )
    return groups


def compute():
    dev, test = panels()
    return dict(
        dev=dict(
            errors=totals(dev),
            branch=branches(dev),
            initial_holds=development_guard(dev),
            pairs=pairs(dev),
        ),
        transfer=dict(
            errors=totals(test),
            branch=branches(test),
            equality=contrast(test, 1, 2),
            inequality=contrast(test, 0, 3),
            audit=guard(test),
            pairs=pairs(test),
            **loss_rates(dev, test),
        ),
        sensitivity=sensitivity(dev, test),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    stats = compute()
    rendered = json.dumps(stats, indent=2, sort_keys=True) + "\n"
    if sys.argv[1:] == ["--stdout"]:
        sys.stdout.write(rendered)
    else:
        assert rendered == (HERE / "summary.json").read_text()
        print("Verified 32 x 2 development squares and 64 transfer filings (576 decisions).")
        print(
            "Transfer:",
            stats["transfer"]["equality"],
            stats["transfer"]["audit"]["methods"]["integrated"],
        )

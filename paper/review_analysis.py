"""Post-review diagnostics on existing observations; no inference, fitting or writes.

Run python3 -I -B -S review_analysis.py [--stdout].  The historical scorer,
its decision criteria and its normalised inputs are unchanged.
"""

from collections import Counter
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "replay.py"))
M = runpy.run_path(str(HERE / "reconstruct.py"))
UNITS = 256**2
EDGES = ((0, 2), (1, 3), (0, 3))  # D(+), D(-), eligible S; unordered


def forecast(dev, rows):
    """Integer numerators over 256. The additive comparator is retrospective."""
    y = S["totals"](dev)
    n = len(dev) * 4
    assert n == 256
    signs = S["SIGNS"]
    coefs = {axis: sum(v * w for v, w in zip(y, z, strict=True)) for axis, z in signs.items()}
    const = [sum(y)] * 4
    definition = [c + coefs["definition"] * z for c, z in zip(const, signs["definition"])]
    additive = [q + coefs["negation"] * z for q, z in zip(definition, signs["negation"])]
    full = [q + coefs["condition"] * z for q, z in zip(additive, signs["condition"])]
    assert full == [4 * k for k in y] and 0 <= min(additive) <= max(additive) <= 256

    def scaled_loss(q):
        total = sum((n * bit - q[f]) ** 2 for row in rows for f, bit in enumerate(row["bits"]))
        score, rem = divmod(total, 4 * len(rows))
        assert not rem
        return score

    return {
        name: scaled_loss(q)
        for name, q in (
            ("constant", const),
            ("definition", definition),
            ("additive", additive),
            ("four", full),
        )
    }


def acquisition(dev, rows):
    """Rebuild the time split using the fixed dispatch order, not the CSV order."""
    bits = {
        f"{row['stem']}-{f:02b}/r{row['round']}": val
        for row in dev
        for f, val in enumerate(row["bits"])
    }
    ordered = [slot for _, _, slot, _ in sorted(M["plan"]("dev"))]
    assert set(ordered) == set(bits) and len(ordered) == 256
    assert sorted(M["plan"]("test"))[-1][2] == "t0-1010/repeat"
    rounds = [[r for r in dev if r["round"] == k] for k in "01"]
    discordant = sum(bits[slot] != bits[slot[:-1] + "1"] for slot in ordered[:128])
    repeat = Counter(str(r["bits"][r["start"]]) + r["repeat"] for r in rows)
    return {
        "dev_errors_initial_59": sum(bits[s] for s in ordered[:59]),
        "dev_errors_supplement_197": sum(bits[s] for s in ordered[59:]),
        "dev_first_missing_slot": ordered[59],
        "dev_form_errors_by_round": [S["totals"](part) for part in rounds],
        "dev_changed_of_128": discordant,
        "transfer_start_repeat_bits": dict(repeat),
    }


def confirmation(rows):
    """Use all D conflicts for S, or demand unanimous agreement, in replay."""
    any_s, all_four, all_five = Counter(), Counter(), Counter()
    for r in rows:
        f, y, rep = r["start"], r["bits"], int(r["repeat"])
        same_d = y[f] == y[f ^ 2]
        same_s = y[f] == y[f ^ 3]
        for method, keep, cost in (
            (any_s, same_d or same_s, 2 + int(not same_d)),
            (all_four, len(set(y)) == 1, 4),
            (all_five, len(set((*y, rep))) == 1, 5),
        ):
            method[("right", "wrong")[y[f]] if keep else "defer"] += 1
            method["calls"] += cost
    return {
        name: {k: table[k] for k in ("right", "wrong", "defer", "calls")}
        for name, table in (
            ("unrestricted_s", any_s),
            ("all_four", all_four),
            ("all_five", all_five),
        )
    }


def accepted(y, f):
    """Fixed policy on pairwise agreements; neither the key nor R enters."""
    return any(f in (a, b) and y[a] == y[b] for a, b in EDGES)


def balanced_range(rows, quota=4):
    """Sharp count extrema over all per-template assignments of quota per form.

    A state tracks numbers assigned to each form after processing the first
    i filings. Scores add and future choices depend only on those numbers.
    Min/max pruning is therefore lossless. The two objectives are marginal,
    not simultaneous; neither is an implementable policy.
    """
    assert len(rows) == quota * 4
    states = {(0, 0, 0, 0): (0, 0, 0, 0)}
    for row in rows:
        nxt = {}
        y = row["bits"]
        for counts, (c0, c1, a0, a1) in states.items():
            for f, used in enumerate(counts):
                if used == quota:
                    continue
                new = list(counts)
                new[f] += 1
                key = tuple(new)
                right, keep = 1 - y[f], int(accepted(y, f))
                lo, hi, low, high = nxt.get(key, (len(rows), 0, len(rows), 0))
                nxt[key] = (
                    min(lo, c0 + right),
                    max(hi, c1 + right),
                    min(low, a0 + keep),
                    max(high, a1 + keep),
                )
        states = nxt
    return list(states[(quota,) * 4])


def overlap(rows):
    counts = Counter("".join(map(str, r["bits"])) for r in rows)
    joint = [sum(r["bits"][a] * r["bits"][b] for r in rows) for a, b in EDGES]
    # The identity does not require independent responses.
    assert sum(joint) == 0
    assert not any(accepted(r["bits"], f) and r["bits"][f] for r in rows for f in range(4))
    return {"masks": dict(counts), "joint_errors": joint}


def assignment(rows):
    rotations = []
    for mask in range(4):
        # No counterfactual same-wording repeat is available: use only the four forms.
        counts = Counter()
        for row in rows:
            f, y = row["start"] ^ mask, row["bits"]
            counts["initial_right"] += 1 - y[f]
            counts["accepted"] += accepted(y, f)
            counts["calls"] += 2 + int(f in (0, 3) and y[f] != y[f ^ 2])
        rotations.append(dict(counts))
    return rotations


def compute():
    dev, test = S["panels"]()
    blocks = []
    for t in range(4):
        sub = [r for r in test if r["stem"].startswith(f"t{t}-")]
        assert Counter(r["start"] for r in sub) == dict.fromkeys(range(4), 4)
        scores = forecast(dev, sub)
        blocks.append(
            dict(
                errors=S["totals"](sub),
                primary=S["contrast"](sub, 1, 2),
                gain_vs_definition_x65536=scores["definition"] - scores["four"],
                assigned=S["guard"](sub)["methods"]["integrated"],
                initial_right_then_accepted_ranges=balanced_range(sub),
            )
        )
    return {
        "form_order": list(S["F"]),
        "acquisition": acquisition(dev, test),
        "brier_x65536": forecast(dev, test),
        "by_template": blocks,
        "dev_within_round": overlap(dev),
        "test": overlap(test),
        "confirmation": confirmation(test),
        "reassignment_xor": assignment(test),
        "balanced_extrema": [
            sum(b["initial_right_then_accepted_ranges"][i] for b in blocks) for i in range(4)
        ],
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    stats = compute()
    rendered = json.dumps(stats, indent=2, sort_keys=True) + "\n"
    if sys.argv[1:] == ["--stdout"]:
        sys.stdout.write(rendered)
    elif not sys.argv[1:]:
        assert rendered == (HERE / "review_analysis.json").read_text()
        print("Verified retrospective diagnostics; original gate decisions unchanged.")
    else:
        raise SystemExit("usage: review_analysis.py [--stdout]")

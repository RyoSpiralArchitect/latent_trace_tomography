"""Replay policy burdens; no network, no approval or deployment recommendation."""

import argparse
from decimal import Decimal
from pathlib import Path
import runpy

REPLAY = runpy.run_path(str(Path(__file__).with_name("replay.py")))
# The policy changes what the service is asked. It is not a guard on the first answer.
REWRITE = ("I- alone", "I+ and I-")


def records():
    dev, test = REPLAY["panels"]()
    audit = REPLAY["guard"](test)
    data = audit["methods"]
    high = max(range(4), key=REPLAY["totals"](dev).__getitem__)
    assert high == 1
    kept = [x for x in test if x["start"] != high]
    mistakes = sum(x["bits"][x["start"]] for x in kept)
    data["hold_highest*"] = dict(
        right=len(kept) - mistakes, wrong=mistakes, hold=len(test) - len(kept), calls=len(test)
    )
    errors = REPLAY["totals"](test)[3]
    data[REWRITE[0]] = dict(right=len(test) - errors, wrong=errors, hold=0, calls=len(test))
    right, wrong, hold = REPLAY["pairs"](test)["ipos+ineg"]
    data[REWRITE[1]] = dict(right=right, wrong=wrong, hold=hold, calls=2 * len(test))
    for row in data.values():
        assert row["right"] + row["wrong"] + row["hold"] == len(test)
    return data


def cost(metrics, prices):
    """Review price must include any residual harm after review. Call price is flat."""
    return sum(
        metrics[k] * price for k, price in zip(("wrong", "hold", "calls"), prices, strict=True)
    )


def amount(value):
    try:
        p = Decimal(value)
    except ArithmeticError:
        raise argparse.ArgumentTypeError("expected a decimal") from None
    if not p.is_finite() or p < 0:
        raise argparse.ArgumentTypeError("costs must be nonnegative and finite")
    return p


def table(prices=None, capacity=64):
    print("Paired replay | 64 synthetic filings | not a deployment estimate")
    print("Automatic decisions only. A review is not counted as a correction.")
    header = f"{'policy':19} {'right':>5} {'wrong':>5} {'hold':>5} {'calls':>5} {'capacity':>10}"
    print(header + ("   loss" if prices is not None else ""))
    for name, row in records().items():
        if name == REWRITE[0]:
            print("Different intervention: choose wording first (both retrospective)")
        ok = "within" if row["hold"] <= capacity else "exceeded"
        loss = f"   {cost(row, prices)}" if prices is not None else ""
        print(
            f"{name:19} {row['right']:5} {row['wrong']:5} {row['hold']:5} {row['calls']:5} {ok:>10}{loss}"
        )
    print("* Retrospective comparator: defer the largest fixed development risk group.")
    print("Calls are policy equivalents. Only integrated had an application pass/fail target.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--prices",
        nargs=3,
        type=amount,
        metavar=("WRONG", "REVIEW", "CALL"),
        help="Illustrative all-in costs in the same units. No default prices.",
    )
    cli.add_argument("--capacity", type=int, default=64, help="Available reviews per 64 filings")
    args = cli.parse_args()
    if not 0 <= args.capacity <= 64:
        cli.error("--capacity must be between 0 and 64")
    table(args.prices, args.capacity)

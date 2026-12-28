"""Descriptive compression of the known two-word archive. No prospective claim."""

from itertools import product

from . import audit, retrospective, screen


def choose(forecasts):
    """First four-row key preserving every distinct predicted vector in the archive."""
    pools = {}
    for case in forecasts:
        key = tuple(sorted(case["predictions"].items()))
        pools.setdefault(case["docket"], {}).setdefault(key, case)
    distinct = len(set(screen.signatures(forecasts).values()))
    for group in product(*(pool.values() for pool in pools.values())):
        if len(set(screen.signatures(group).values())) == distinct:
            return [r["id"] for r in group]
    raise ValueError("no one-per-filing key")


def replay():
    rows = retrospective.rows()
    forecasts = [{k: r[k] for k in ("id", "docket", "predictions")} for r in rows]
    ids = choose(forecasts)
    by_id = {r["id"]: r for r in rows}
    answers = "".join(audit.resolve(by_id[uid]["texts"])[0] or "?" for uid in ids)
    words = screen.signatures([by_id[uid] for uid in ids])
    matched = [name for name, word in words.items() if word == answers]
    # Do not pick a winner among identical rule vectors. Issue only unanimous predictions.
    predictions = {}
    for r in forecasts:
        if r["id"] not in ids:
            candidates = {r["predictions"][k] for k in matched}
            predictions[r["id"]] = candidates.pop() if len(candidates) == 1 else None
    score = screen.evaluate(
        {
            "forecast_rule": "consensus" if matched else None,
            "predictions": predictions,
            "abstain": None if matched else "no_match",
        },
        [r for r in rows if r["id"] not in ids],
    )
    return {
        "source": "retrospective_same_filings_not_blind",
        "screen": ids,
        "symbols": answers,
        "compatible": matched,
        "unique_rule": matched[0] if len(matched) == 1 else None,
        "remainder": score,
    }

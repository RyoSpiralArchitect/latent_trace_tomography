"""Find a small falsifiable prediction table. Screen selection never takes model outputs."""

from itertools import product

from .audit import IDENTITY, PRIMARY, resolve


def signatures(cases):
    return {
        k: "".join(c["predictions"][k] for c in cases)
        for k in sorted(cases[0]["predictions"])
        if k != IDENTITY
    }


def evaluate(commit, held):
    predictions = commit["predictions"]
    if {r["id"] for r in held} != set(predictions) or len(held) != len(predictions):
        raise ValueError("held-out coverage")
    issued = hits = baseline = unresolved = 0
    errors = []
    for r in held:
        value = predictions[r["id"]]
        answer, status = resolve(r["texts"])
        baseline += r["predictions"][PRIMARY] == answer
        unresolved += answer is None
        if value is not None:
            issued += 1
            hits += value == answer
            if value != answer:
                errors.append(
                    {
                        "id": r["id"],
                        "predicted": value,
                        "observed": answer,
                        "reason": "wrong" if answer else status,
                    }
                )
    return {
        "forecast_rule": commit["forecast_rule"],
        "abstain": commit["abstain"],
        "questions": len(held),
        "issued": issued,
        "coverage": issued / len(held),
        "hits": hits,
        "hits_per_planned": hits / len(held),
        "accuracy_if_issued": hits / issued if issued else None,
        "unresolved": unresolved,
        "written_law_hits": baseline,
        "lead_over_law": hits - baseline if issued == len(held) else None,
        "exact_forecast": hits == len(held),
        "strict_win_over_law": issued == len(held) and unresolved == 0 and hits > baseline,
        "errors": errors,
    }


def select(cases):
    """First separating four-tuple with two or more disagreements from the primary."""
    pools = {}
    for c in cases:
        preds = c["predictions"]
        pools.setdefault(c["docket"], {}).setdefault(tuple(preds[k] for k in sorted(preds)), c)
    if len(pools) != 4:
        raise ValueError("need four dockets")
    for group in product(*(pool.values() for pool in pools.values())):
        table = signatures(group)
        if len(set(table.values())) == len(table) == 11 and all(
            sum(a != b for a, b in zip(table[PRIMARY], v, strict=True)) >= 2
            for k, v in table.items()
            if k != PRIMARY
        ):
            return [r["id"] for r in group]
    raise ValueError("no separating screen")


def predict(cases, screen, answers):
    """Only four pairs in, no held-out outcomes. Never choose a nearest neighbor."""
    if set(answers) != set(screen) or len(screen) != 4:
        raise ValueError("only the four screen pairs are allowed")
    by_id = {r["id"]: r for r in cases}
    table = signatures([by_id[k] for k in screen])
    code = "".join(resolve(answers[k])[0] or "?" for k in screen)
    matches = [k for k, v in table.items() if v == code]
    choice = matches[0] if len(matches) == 1 else None
    return {
        "symbols": code,
        "forecast_rule": choice,
        "abstain": None if choice else ("unstable_screen" if "?" in code else "outside_table"),
        "predictions": {
            k: row["predictions"][choice] if choice else None
            for k, row in by_id.items()
            if k not in answers
        },
    }

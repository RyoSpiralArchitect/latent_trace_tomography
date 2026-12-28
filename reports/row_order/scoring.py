"""Score only the fixed panel and final markers. No credentials or model calls."""

from collections import Counter, defaultdict

from reports.four_term.audit import _symbol
from .design import ROUNDS, build, dispatch, forecasts


def bind(cases, results):
    slots = {j["id"]: j["prompt_sha256"] for j in dispatch(cases)}
    text = {}
    for r in results:
        if set(r) != {"id", "prompt_sha256", "text"}:
            raise ValueError("unexpected response fields")
        key = r["id"]
        if key not in slots or key in text or slots[key] != r["prompt_sha256"]:
            raise ValueError("unbound or repeated response")
        if not isinstance(r["text"], str) and r["text"] is not None:
            raise ValueError("unexpected text")
        text[key] = r["text"]
    data = []
    for c in cases:
        raw = [text.get(f"{c['id']}/r{i}") for i in ROUNDS]
        answers = list(map(_symbol, raw))
        status = "stable_correct" if answers[0] == c["expected"] else "stable_wrong"
        if None in raw:
            status = "missing"
        elif None in answers:
            status = "invalid"
        elif answers[0] != answers[1]:
            status = "disagree"
        data.append(
            {
                **c,
                "answers": answers,
                "status": status,
                "exact": None not in raw and raw[0] == raw[1],
            }
        )
    return data


def counts(rows):
    statuses = Counter(r["status"] for r in rows)
    valid = sum(y is not None for r in rows for y in r["answers"])
    wrong = [sum(r["answers"][i] not in (None, r["expected"]) for r in rows) for i in ROUNDS]
    return dict(
        items=len(rows),
        valid=valid,
        wrong=sum(wrong),
        by_round=wrong,
        exact=sum(r["exact"] for r in rows),
        **{
            s: statuses[s]
            for s in ("stable_correct", "stable_wrong", "disagree", "invalid", "missing")
        },
    )


def grid(rows):
    return {
        f"{b}/{p}": counts([c for c in rows if c["branch"] == b and c["row"] == p])
        for b in ("if", "else")
        for p in ("top", "bottom")
    }


def paired(stems, branch):
    calls = Counter()
    pairs = Counter()
    for orders in stems.values():
        top, bottom = orders["top"], orders["bottom"]
        if top["branch"] != branch:
            continue

        def classify(i):
            t, b = top["answers"][i], bottom["answers"][i]
            if t is None or b is None:
                return "unresolved"
            target = top["expected"]
            return {
                (False, False): "both_right",
                (True, False): "top_wrong_only",
                (False, True): "bottom_wrong_only",
                (True, True): "both_wrong",
            }[t != target, b != target]

        calls.update(classify(i) for i in ROUNDS)
        pairs[
            classify(0)
            if all(x["status"].startswith("stable") for x in (top, bottom))
            else "unresolved"
        ] += 1
    return dict(calls=calls, stable=pairs)


def gap(g, b):
    return g[b + "/top"]["wrong"] - g[b + "/bottom"]["wrong"]


def risk(rows, fore):
    flags = {}
    for rule in ("row_flag", "template_flag"):
        yes = [r for r in rows if fore[r["id"]][rule]]
        flags[rule] = dict(
            flagged=counts(yes),
            kept=counts([r for r in rows if r not in yes]),
            caught=sum(r["status"] in ("stable_wrong", "disagree") for r in yes),
        )
    sums = Counter()
    for r in rows:
        for y in r["answers"]:
            for k, prob in fore[r["id"]]["error_probability"].items():
                sums[k] += (prob - int(y != r["expected"])) ** 2
    brier = {k: x / (2 * len(rows)) for k, x in sums.items()}
    return dict(
        flags=flags,
        brier=brier,
        row_catches_more=flags["row_flag"]["caught"] > flags["template_flag"]["caught"],
        row_probability_wins=all(brier["row"] < v for k, v in brier.items() if k != "row"),
    )


def policies(rows, stems):
    # No law evaluation is needed to choose the first-mentioned verdict's row first.
    layout = {
        name: counts([r for r in rows if r["order"] == name]) for name in ("aligned", "reversed")
    }
    layout["original"] = counts([r for r in rows if r["original"]])
    layout["swapped"] = counts([r for r in rows if not r["original"]])
    guards = {}
    for change in (False, True):
        n = accepted = bad = 0
        for stem in stems.values():
            orders = {r["order"]: r for r in stem.values()}
            for a, b in (("aligned", "reversed"), ("reversed", "aligned")):
                x, y = orders[a]["answers"][0], orders[b if change else a]["answers"][1]
                n += 1
                if x == y and x is not None:
                    accepted += 1
                    bad += x != orders[a]["expected"]
        guards["swap" if change else "repeat"] = dict(
            n=n,
            accepted=accepted,
            correct=accepted - bad,
            wrong=bad,
            abstained=n - accepted,
            error_if_accepted=bad / accepted if accepted else None,
        )
    return dict(layout=layout, guards=guards)


def evaluate(g, by_t, by_origin):
    e = gap(g, "else")
    control = gap(g, "if")
    by_round = [g["else/top"]["by_round"][i] - g["else/bottom"]["by_round"][i] for i in ROUNDS]
    checks = dict(
        else_gap_at_least_8=e >= 8,
        if_gap_at_most_3=abs(control) <= 3,
        both_rounds=min(by_round) > 0,
        both_origins=all(gap(x, "else") > 0 for x in by_origin.values()),
        at_least_three_templates=sum(gap(x, "else") > 0 for x in by_t.values()) >= 3,
    )
    return dict(
        else_gap=e,
        if_gap=control,
        interaction=e - control,
        round_gaps=by_round,
        checks=checks,
        supported=all(checks.values()),
    )


def score(results):
    cases = build()
    fore = forecasts(cases)
    rows = bind(cases, results)
    stems = defaultdict(dict)
    for r in rows:
        stems[r["stem"]][r["row"]] = r
    g = grid(rows)
    totals = counts(rows)
    complete = totals["valid"] == 256
    by_t = {
        d: grid([r for r in rows if r["template"] == d])
        for d in sorted({c["template"] for c in rows})
    }
    by_f = {
        f: grid([r for r in rows if r["filing"] == f]) for f in sorted({c["filing"] for c in rows})
    }
    by_origin = {
        key: grid([r for r in rows if r["template"] in group])
        for key, group in [("formerly_top", ("d0", "d1")), ("formerly_bottom", ("d2", "d3"))]
    }
    return dict(
        complete_valid=complete,
        total=totals,
        cells=g,
        templates=by_t,
        filings=by_f,
        origins=by_origin,
        paired={b: paired(stems, b) for b in ("if", "else")},
        primary=evaluate(g, by_t, by_origin) if complete else None,
        risk=risk(rows, fore) if complete else None,
        policies=policies(rows, stems) if complete else None,
        exceptions=[
            dict(id=r["id"], answers=r["answers"], law=r["expected"], status=r["status"])
            for r in rows
            if r["status"] != "stable_correct"
        ],
    )

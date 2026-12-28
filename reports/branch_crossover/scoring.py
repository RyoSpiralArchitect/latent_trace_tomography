"""Frozen scoring. No model access, fitting or threshold selection."""

from collections import Counter, defaultdict
from reports.four_term.audit import _symbol
from . import design as d


def bind(cases, results):
    prompt_hash = {j["id"]: j["prompt_sha256"] for j in d.dispatch(cases)}
    text = {}
    for r in results:
        if set(r) != {"id", "prompt_sha256", "text"}:
            raise ValueError("unapproved response fields")
        key = r["id"]
        if key in text or key not in prompt_hash or r["prompt_sha256"] != prompt_hash[key]:
            raise ValueError("duplicate or unbound response")
        text[key] = r["text"]
    out = []
    for c in cases:
        raw = [text.get(f"{c['id']}/r{i}") for i in d.BITS]
        y = list(map(_symbol, raw))
        if None in raw:
            state = "missing"
        elif None in y:
            state = "invalid"
        elif y[0] != y[1]:
            state = "disagree"
        else:
            state = "right" if y[0] == c["expected"] else "wrong"
        out.append(dict(c, answers=y, state=state, identical=None not in raw and raw[0] == raw[1]))
    return out


def counts(rows):
    states = Counter(c["state"] for c in rows)
    valid = sum(x is not None for c in rows for x in c["answers"])
    misses = [sum(c["answers"][r] not in (None, c["expected"]) for c in rows) for r in d.BITS]
    return dict(
        prompts=len(rows),
        valid=valid,
        errors=sum(misses),
        rounds=misses,
        stable_right=states["right"],
        stable_wrong=states["wrong"],
        disagree=states["disagree"],
        invalid=states["invalid"],
        missing=states["missing"],
        same_text=sum(c["identical"] for c in rows),
    )


def contrast(rows):
    x = {branch: counts([r for r in rows if r["branch"] == branch]) for branch in ("if", "else")}
    x["gap"] = x["else"]["errors"] - x["if"]["errors"]
    return x


def squares(rows):
    grid = defaultdict(dict)
    for c in rows:
        grid[c["stem"]][c["meaning"], c["negated"]] = c
    return grid


def compare(grid, axis):
    # Within each matched pair index by effective branch, never just by wording.
    calls = Counter()
    stable = Counter()
    for square in grid.values():
        for fixed in d.BITS:
            pair = [
                r
                for (meaning, neg), r in square.items()
                if (meaning if axis == "law" else neg) == fixed
            ]
            start, end = sorted(pair, key=lambda r: r["branch"])
            if (start["branch"], end["branch"]) != ("else", "if") or start["expected"] != end[
                "expected"
            ]:
                raise ValueError("unmatched counterfactual")
            for u, v in zip(start["answers"], end["answers"], strict=True):
                if None in (u, v):
                    tag = "unresolved"
                elif u == v:
                    tag = "both_right" if u == start["expected"] else "both_wrong"
                else:
                    tag = "if_only_wrong" if u == start["expected"] else "else_only_wrong"
                calls[tag] += 1
            if all(c["state"] in ("right", "wrong") for c in pair):
                stable[tag] += 1
            else:
                stable["unresolved"] += 1
    return dict(calls=calls, stable_pairs=stable)


def pattern(square):
    if any(c["state"] not in ("right", "wrong") for c in square.values()):
        return "unresolved"
    bad = {key for key, r in square.items() if r["state"] == "wrong"}
    if not bad:
        return "all_right"
    if len(bad) == 4:
        return "all_wrong"
    for side in ("if", "else"):
        if bad == {key for key, r in square.items() if r["branch"] == side}:
            return f"{side}_only"
    return "other"


def check_agreement(grid):
    stats = {"repeat": Counter(), "rewrite": Counter()}
    for square in grid.values():
        for meaning in d.BITS:
            c = square[meaning, 0]
            initial = (
                int(c["template"][1]) + int(c["filing"][-1]) + c["equal"] + c["mark"] + meaning
            ) % 2
            start = square[meaning, initial]
            first = start["answers"][0]
            for name, j in [("repeat", initial), ("rewrite", 1 - initial)]:
                follow = square[meaning, j]["answers"][1]
                accept = first == follow
                stats[name]["abstained"] += not accept
                stats[name]["accepted"] += accept
                stats[name]["right"] += accept and first == start["expected"]
                stats[name]["wrong"] += accept and first != start["expected"]
    return stats


def evaluate(results):
    cases = d.build()
    rows = bind(cases, results)
    grid = squares(rows)
    facets = {
        k: {
            str(val): contrast([r for r in rows if r[k] == val])
            for val in sorted({r[k] for r in rows})
        }
        for k in ("negated", "equal", "meaning", "row", "verdict", "expected", "template", "filing")
    }
    by_branch = contrast(rows)
    patterns = {stem: pattern(square) for stem, square in grid.items()}
    report = dict(
        total=counts(rows),
        by_branch=by_branch,
        facets=facets,
        patterns=patterns,
        pattern_counts=Counter(patterns.values()),
        contrasts={axis: compare(grid, axis) for axis in ("law", "definition")},
        exceptions=[
            dict(
                id=c["id"],
                expected=c["expected"],
                answers=c["answers"],
                branch=c["branch"],
                state=c["state"],
            )
            for c in rows
            if c["state"] != "right"
        ],
        primary=None,
        forecast=None,
        agreement=None,
    )
    if report["total"]["valid"] != 256:
        return report
    gaps = [by_branch["else"]["rounds"][i] - by_branch["if"]["rounds"][i] for i in d.BITS]
    checks = dict(
        gap_at_least_12=by_branch["gap"] >= 12,
        both_rounds=min(gaps) > 0,
        both_polarities=all(g["gap"] > 0 for g in facets["negated"].values()),
        three_templates=sum(g["gap"] > 0 for g in facets["template"].values()) >= 3,
    )
    report["primary"] = dict(round_gaps=gaps, checks=checks, supported=all(checks.values()))
    scores = Counter()
    forecasts = d.forecasts(cases)
    for c in rows:
        f = forecasts[c["id"]]
        for y in c["answers"]:
            for name, risk in f["probability"].items():
                scores[name] += (risk - int(y != f["answer"])) ** 2
    report["forecast"] = dict(
        brier={k: x / 256 for k, x in scores.items()},
        strict_win=all(scores["effective"] < x for k, x in scores.items() if k != "effective"),
    )
    report["agreement"] = check_agreement(grid)
    return report

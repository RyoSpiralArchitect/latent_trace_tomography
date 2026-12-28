"""Prespecified endpoints. One application decision per filing. No network access."""

from collections import Counter, defaultdict
from . import design as d, guard as g


def decisions(inputs):
    """No label, filing ID, phase, branch or metadata. Only (prompt, text) pairs."""
    p, t = inputs["start"]
    if set(inputs) != set(d.ROLES):
        raise ValueError("expected five readings")
    for mode in g.MODES:
        if inputs[mode][0] != g.alternate(p, mode):
            raise ValueError("rewrite mismatch")
    y = {k: g.marker(raw) for k, (_, raw) in inputs.items()}
    if None in y.values():
        raise ValueError("invalid input to complete-case analysis")
    first = y["start"]

    def agree(k):
        return first if first == y[k] else None

    outcome, status = g.decide(inputs["start"], inputs["definition"])
    third = status == "needs_confirmation"
    if third:
        outcome, status = g.decide(inputs["start"], inputs["definition"], inputs["same_branch"])
    # The comparisons below share an initial observation but never replace it.
    decisions = dict(
        single=first,
        repeat=agree("repeat"),
        definition=agree("definition"),
        law=agree("law"),
        same_branch=agree("same_branch"),
        integrated=outcome,
        orientation_alone=first if third else agree("definition"),
        extra_repeat=agree("repeat") if third else agree("definition"),
        extra_law=agree("law") if third else agree("definition"),
    )
    return decisions, status, third


def risk_summary(rows):
    by_form = {k: sum(r["errors"][k] for r in rows) for k in d.FORMS}
    pairs = {}
    for name, left, right in (("equality", "01", "10"), ("inequality", "00", "11")):
        tally = Counter()
        for r in rows:
            a, b = r["errors"][left], r["errors"][right]
            tally[
                ("both" if a else "identical_only") if b else ("distinct_only" if a else "neither")
            ] += 1
        pairs[name] = dict(counts=tally, gap=by_form[left] - by_form[right])
    return dict(n=len(rows), errors=by_form, pairs=pairs)


def audit_summary(rows):
    methods = {}
    for k in rows[0]["audit"]:
        counts = Counter(r["audit"][k] for r in rows)
        third = (
            sum(r["third"] for r in rows) if k in ("integrated", "extra_repeat", "extra_law") else 0
        )
        methods[k] = {
            **{name: counts[name] for name in ("right", "wrong", "hold")},
            "accepted": counts["right"] + counts["wrong"],
            "calls": len(rows) * (1 if k == "single" else 2) + third,
        }
    holds = [r for r in rows if r["audit"]["definition"] == "hold"]
    good = [r for r in holds if r["audit"]["single"] == "right"]
    bad = [r for r in holds if r["audit"]["single"] == "wrong"]
    recovered = sum(r["audit"]["integrated"] == "right" for r in good)
    leaked = sum(r["audit"]["integrated"] == "wrong" for r in bad)
    assert recovered == methods["integrated"]["right"] - methods["definition"]["right"]
    assert leaked == methods["integrated"]["wrong"] - methods["definition"]["wrong"]
    return dict(
        n=len(rows),
        methods=methods,
        held_right=len(good),
        held_wrong=len(bad),
        recovered=recovered,
        new_wrong=leaked,
        third=sum(r["third"] for r in rows),
        status=Counter(r["status"] for r in rows),
    )


def verdicts(risk, templates, audit):
    research = dict(
        excess_at_least_six=risk["pairs"]["equality"]["gap"] >= 6,
        three_templates=sum(x["risk"]["pairs"]["equality"]["gap"] > 0 for x in templates.values())
        >= 3,
    )
    methods = audit["methods"]
    app = dict(
        accepted_at_least_55=methods["integrated"]["accepted"] >= 55,
        four_or_more_recovered=audit["recovered"] >= 4,
        recover_half=audit["held_right"] > 0 and 2 * audit["recovered"] >= audit["held_right"],
        no_added_wrong=audit["new_wrong"] == 0,
        fewer_wrong_than_repeat=methods["integrated"]["wrong"] < methods["repeat"]["wrong"],
    )
    return {
        k: dict(checks=z, supported=all(z.values()))
        for k, z in (("research", research), ("application", app))
    }


def evaluate(results):
    cases = d.build()
    index = {c["id"]: c for c in cases}
    observed = {}
    for row in results:
        if set(row) != {"id", "text", "prompt_sha256"}:
            raise ValueError("unexpected record")
        name = row["id"]
        if (
            name in observed
            or name not in index
            or index[name]["prompt_sha256"] != row["prompt_sha256"]
        ):
            raise ValueError("unbound or duplicate response")
        observed[name] = row["text"]
    invalid = [k for k, x in observed.items() if x is not None and g.marker(x) is None]
    missing = [k for k in index if observed.get(k) is None]
    report = dict(
        valid=320 - len(invalid) - len(missing),
        missing=missing,
        invalid=invalid,
        gates=None,
        risk=None,
        audit=None,
        forecast=None,
    )
    if invalid or missing:
        return report
    forecasts = d.forecasts(cases)
    loss = Counter()
    grid = defaultdict(dict)
    for c in cases:
        grid[c["stem"]][c["role"]] = c
    rows = []
    for stem, items in grid.items():
        inputs = {k: (c["prompt"], observed[c["id"]]) for k, c in items.items()}
        symbols, status, third = decisions(inputs)
        c0 = items["start"]
        label = c0["expected"]
        outcomes = {
            k: ("hold" if value is None else "right" if value == label else "wrong")
            for k, value in symbols.items()
        }
        errors = {}
        for k, c in items.items():
            if k == "repeat":
                continue
            f = forecasts[c["id"]]
            error = int(g.marker(inputs[k][1]) != f["answer"])
            errors[c["form"]] = error
            for name, prob in f["probability"].items():
                loss[name] += (prob - error) ** 2
        rows.append(
            dict(
                stem=stem,
                template=c0["template"],
                lexicon=c0["lexicon"],
                form=c0["form"],
                expected=label,
                branch=c0["branch"],
                row=c0["row"],
                equal=c0["equal"],
                answers={k: g.marker(raw) for k, (_, raw) in inputs.items()},
                errors=errors,
                audit=outcomes,
                status=status,
                third=third,
            )
        )

    def summarize(part):
        return dict(risk=risk_summary(part), audit=audit_summary(part))

    facets = {
        k: {
            str(level): summarize([x for x in rows if x[k] == level])
            for level in sorted({x[k] for x in rows})
        }
        for k in ("template", "lexicon", "form", "branch", "row", "equal", "expected")
    }
    risk = risk_summary(rows)
    audit = audit_summary(rows)
    report.update(
        risk=risk,
        audit=audit,
        facets=facets,
        rows=rows,
        gates=verdicts(risk, facets["template"], audit),
        forecast=dict(
            n=256,
            brier={k: x / 256 for k, x in loss.items()},
            strict_win=all(loss["form"] < x for k, x in loss.items() if k != "form"),
        ),
    )
    return report

"""Descriptive replay, not an unseen forecast. No API, raw receipts or new trials."""

from fractions import Fraction
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "paper"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from forecast import Forecast, mask, observed, score
from marker_audit import EDGES, FORMS, contrasts
from prospective import predict
from reconstruct import parse, square
from replay import panels, totals

HERE = Path(__file__).resolve().parent


def letters(row):
    # Reconstruct the recorded letters here, never inside either estimator.
    cases = [parse(text) for text in square(row["stem"])]
    keys = {truth[e] for _, _, e, _, truth in cases}
    if len(keys) != 1:
        raise ValueError("the four forms must share the same marker key")
    key = keys.pop()
    other = "B" if key == "A" else "A"
    return "".join(other if bit else key for bit in row["bits"])


def independent_gap(rows):
    # Reference if columns are shuffled independently within this stratum.
    a, b, c, d = totals(rows)
    return Fraction((a - d) * (b - c), len(rows))


def oracle_check(rows):
    data = contrasts(letters(x) for x in rows)
    faults = {
        name: sum(x["bits"][i] * x["bits"][j] for x in rows for i, j in edges)
        for name, edges in EDGES.items()
    }
    offsets = {faults[name] - data["two_two"][name] for name in EDGES}
    assert len(offsets) == 1
    offset = offsets.pop()
    assert 0 <= offset <= data["unknown_shared_offset_bounds"][1]
    return dict(observed=data, keyed=dict(joint_faults=faults, shared_offset=offset))


def tie_break(rows):
    letters_only = list(map(letters, rows))
    return {
        "predict_I-": {
            "I+_wins": sum(a != c and c == d for a, _, c, d in letters_only),
            "D+_wins": sum(a != c and a == d for a, _, c, d in letters_only),
            "both_miss": sum(a == c != d for a, _, c, d in letters_only),
            "both_hit": sum(a == c == d for a, _, c, d in letters_only),
        }
    }


def rule_comparison(rows):
    """Unblind only for scoring: is copying D+ better than returning the key?"""
    pairs = [(r, letters(r)) for r in rows]
    d_hit = i_hit = key_hit = wins = losses = 0
    for row, (a, b, c, _) in pairs:
        forecast = predict(a, c)["D-"]
        hit = forecast["primary"] == b
        key = row["bits"][1] == 0
        d_hit += hit
        i_hit += forecast["rival"] == b
        key_hit += key
        wins += hit and not key
        losses += key and not hit
    assert wins + losses == totals(rows)[0]
    assert wins - losses == d_hit - key_hit
    return dict(
        n=len(rows),
        copy_dpos=d_hit,
        copy_ipos=i_hit,
        key=key_hit,
        wins=wins,
        losses=losses,
        excess_hits_over_key=d_hit - key_hit,
    )


def shuffle(rows, stratum):
    """Exact mean shared errors after reallocating D+ error bits within strata."""
    groups = {}
    for row in rows:
        groups.setdefault(stratum(row), []).append(row)
    return sum(
        Fraction(totals(group)[0] * totals(group)[1], len(group)) for group in groups.values()
    )


def summarize(rows):
    strata = [[r for r in rows if int(r["stem"][1]) == t] for t in range(4)]
    return dict(
        **oracle_check(rows),
        filings=len({x["stem"] for x in rows}),
        probe_contest=tie_break(rows),
        contest_by_template=[tie_break(group) for group in strata],
        predict_dneg=rule_comparison(rows),
        dneg_by_template=[rule_comparison(group) for group in strata],
        expected_dpos_dneg_faults_under_shuffle={
            "pooled": float(shuffle(rows, lambda r: None)),
            "template": float(shuffle(rows, lambda r: r["stem"][1])),
            "template_and_equality": float(shuffle(rows, lambda r: (r["stem"][1], r["same"]))),
        },
        law_minus_definition_by_template=[
            contrasts(letters(x) for x in group)["joint_fault_difference"]["law-definition"]
            for group in strata
        ],
        keyed_marginal_shuffle_expectation=dict(
            pooled=float(independent_gap(rows)),
            within_template=float(sum(map(independent_gap, strata))),
        ),
    )


def performance(model, tests):
    by_form = {name: [] for name in FORMS}
    by_template = {f"t{i}": [] for i in range(4)}
    for template, x in tests:
        for j, form in enumerate(FORMS):
            question = mask(x, j)
            forecast = model.p_a(question)
            scores = score(forecast, x[j], observed(question)[-1], x[model.partner[j]])
            by_form[form].append(scores)
            by_template[template].append(scores)

    def report(scores):
        return {
            method: dict(
                brier=round(float(sum(row[method][0] for row in scores) / len(scores)), 8),
                hits=sum(row[method][1] for row in scores),
                n=len(scores),
            )
            for method in scores[0]
        }

    all_rows = [entry for group in by_form.values() for entry in group]
    return dict(
        pooled=report(all_rows),
        by_held_form={k: report(v) for k, v in by_form.items()},
        by_template={k: report(v) for k, v in by_template.items()},
    )


def compute():
    dev, transfer = panels()
    model = Forecast(letters(row) for row in dev)
    return dict(
        status="post_hoc_replay_not_prospective",
        form_order=FORMS,
        dev=summarize(dev),
        transfer=summarize(transfer),
        neighbors={FORMS[j]: [FORMS[i] for i in order] for j, order in enumerate(model.order)},
        marker_prediction=performance(model, [(x["stem"][:2], letters(x)) for x in transfer]),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    rendered = json.dumps(compute(), indent=2, sort_keys=True) + "\n"
    if sys.argv[1:] == ["--stdout"]:
        print(rendered, end="")
    elif sys.argv[1:]:
        raise SystemExit("Optional: --stdout")
    else:
        assert rendered == (HERE / "replay.json").read_text()
        print("Matched-fault contrasts and 4 masked views per transfer filing verified.")

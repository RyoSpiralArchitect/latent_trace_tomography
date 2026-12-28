"""Run with python3 -B -S -m reports.four_term from the checkout root."""

import argparse
import json
from pathlib import Path

from . import audit, backtest, panel, retrospective, screen


def summary():
    past = audit.compare(retrospective.rows(), retrospective.timings())
    cases = panel.plan()
    table = {c["id"]: c for c in cases}
    if screen.select(cases) != panel.SCREEN:
        raise ValueError("screen selection changed")
    words = screen.signatures([table[k] for k in panel.SCREEN])
    return {
        "saved_two_term": {
            "questions": past["questions"],
            "responses": past["responses"],
            "hits": {k: v["hits"] for k, v in past["scores"].items()},
            "identical_forecasts": past["identical_forecasts"],
            "retrospective_four_question_check": backtest.replay(),
        },
        "planned_four_term_no_outcomes": {
            "questions": len(cases),
            "screen": panel.SCREEN,
            "signatures": words,
            "held_questions": len(cases) - len(panel.SCREEN),
            "different_from_binding": {
                k: sum(c["predictions"][k] != c["predictions"][audit.PRIMARY] for c in cases)
                for k in words
                if k != audit.PRIMARY
            },
            "forecast_sha256": panel.manifest(cases)["forecast_sha256"],
        },
        "live_calls": 0,
    }


def demo():
    cases = panel.plan()
    results = {}
    for rule in sorted(cases[0]["predictions"]):
        rows = [{**r, "texts": [r["predictions"][rule]] * 2} for r in cases]
        answers = {r["id"]: r["texts"] for r in rows if r["id"] in panel.SCREEN}
        forecast = screen.predict(cases, panel.SCREEN, answers)
        report = screen.evaluate(forecast, [r for r in rows if r["id"] not in panel.SCREEN])
        results[rule] = {
            k: report[k] for k in ("forecast_rule", "hits", "written_law_hits", "coverage")
        }
    return {
        "source": "synthetic_fixed_rules_only",
        "held_questions_per_rule": 252,
        "live_calls": 0,
        "scores": results,
    }


def main():
    parser = argparse.ArgumentParser(description="Offline glossary prediction audit. No inference.")
    commands = parser.add_subparsers(dest="action")
    commands.add_parser("demo", help="Rehearse 11 exact policies using only synthetic text")
    commands.add_parser("archive", help="Compare predictions on the saved two-term run")
    commands.add_parser(
        "backtest", help="Reconstruct answers on the known archive with four examples"
    )
    for name in ("prepare", "commit", "score"):
        sub = commands.add_parser(name)
        sub.add_argument("folder", type=Path)
        if name != "prepare":
            sub.add_argument("responses", type=Path, help="Four screening pairs as JSON")
        if name == "score":
            sub.add_argument("held", type=Path, help="Held-out responses as JSON")
            sub.add_argument("--pin", required=True, help="SHA-256 printed by commit")
    args = vars(parser.parse_args())
    command = args.pop("action")
    actions = {
        None: summary,
        "archive": lambda: audit.compare(retrospective.rows(), retrospective.timings()),
        "backtest": backtest.replay,
        "demo": demo,
        "prepare": panel.prepare,
        "commit": panel.commit,
        "score": panel.score,
    }
    try:
        result = actions[command](**args)
    except (OSError, ValueError) as e:
        parser.error(str(e))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

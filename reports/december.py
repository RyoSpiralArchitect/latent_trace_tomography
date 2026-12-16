"""Regrade the seven December 2026 Luna panels. Run from the checkout with -m."""

import json
from collections import defaultdict

from reports.luna_consistency_20261212 import replay as first
from reports.luna_holdout_20261216 import replay as second


def summarize():
    early, late = first.replay(), second.replay()
    index = json.loads((first.ROOT / "index.json").read_bytes())
    prompts, dockets = set(), set()
    totals = defaultdict(int)
    panels = {}
    for name in [*early, *late]:
        if name in early:
            _, jobs, answers = first.load(name, index[name])
            score = early[name]
            exact = score["full_docket_hits"]
            correct = score["correct"]
        else:
            forecast, jobs, answers = second.load(name)
            score = late[name]
            exact = score["exact_dockets"]
            correct = score["prospective"][forecast["primary"]]["cells"]
        repeats = defaultdict(list)
        for job, (_, text) in zip(jobs, answers, strict=True):
            prompt = job["prompt"]
            repeats[prompt].append(text)
            dockets.add(prompt.splitlines()[-4])
        first.require(all(len(v) == 2 for v in repeats.values()), "two calls per question")
        panels[name] = dict(
            primary_dockets=f"{exact}/{score['dockets']}",
            new_prompts=len(set(repeats) - prompts),
            reused_prompts=len(prompts.intersection(repeats)),
        )
        prompts.update(repeats)
        for key in ("posts", "texts", "unresolved", "marked"):
            totals[key] += score[key]
        totals["law_correct"] += correct
        totals["exact_repeats"] += sum(a == b for a, b in repeats.values())
        totals["prefix_only_differences"] += sum(
            a == "FINAL: " + b or b == "FINAL: " + a for a, b in repeats.values()
        )
    first.require(all(line.startswith("Docket: DOC-") for line in dockets), "docket text")
    return dict(
        panels=panels, distinct_dockets=len(dockets), distinct_prompts=len(prompts), **totals
    )


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))

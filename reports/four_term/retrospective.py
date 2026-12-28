"""Reconstruct per-prompt predictions on the already observed two-term glossary."""

from reports.luna_holdout_20261216 import replay


def timings() -> dict[str, str]:
    """Timing is relative to collection of this archive, not a new experiment."""
    return {
        "binding": "predeclared",
        "first_row": "predeclared",
        "last_row": "predeclared",
        "always_equality": "predeclared",
        "fixed_left_equal": "predeclared",
        "written_law": "identity",
        "first_complement": "post_hoc",
        "last_complement": "post_hoc",
        "first_complement_and_intro": "post_hoc",
        "intro": "post_hoc",
    }


def _predictions(lines: list[str]) -> dict[str, str]:
    truths = replay.conditions(lines, glossary=True)
    law = lines[4].split()
    first, second = law[2], law[-1].removesuffix(".")
    table = {line.split()[1]: line[-1] for line in lines[6:8]}
    predictions = {name: table[first if holds else second] for name, holds in truths.items()}
    # The written law asks for the queried definition: no independent competitor.
    predictions["written_law"] = predictions["binding"]
    predictions["first_complement"] = replay.single_row(lines, 2)
    predictions["last_complement"] = replay.single_row(lines, 3)
    predictions["first_complement_and_intro"] = replay.single_row(lines, 2, use_intro=True)
    predictions["intro"] = "B" if ("exercise" in lines[0]) == truths["binding"] else "A"
    return predictions


def rows() -> list[dict]:
    """Verify the archive and keep both original response strings in round order."""
    forecast, jobs, answers = replay.load("glossary")
    cells, _ = replay.observed(jobs, answers)
    raw = dict(answers)
    result = []
    for block in forecast["blocks"]:
        for i, letter in enumerate(block["letters"]):
            lines, _ = cells[block["id"], i]
            predictions = _predictions(lines)
            replay.require(predictions["binding"] == letter, "forecast vs prompt")
            uid = f"{block['id']}/{i}"
            result.append(
                {
                    "id": uid,
                    "docket": block["docket"],
                    "predictions": predictions,
                    "texts": [raw[f"{uid}/r0"], raw[f"{uid}/r1"]],
                }
            )
    return result

"""Score precomputed A/B predictions on pairs of *final texts*, not logits."""

import re
from collections import Counter, defaultdict

PRIMARY = "binding"
IDENTITY = "written_law"


def _symbol(text):
    if text is not None and not isinstance(text, str):
        raise ValueError("answer must be final text or null")
    m = re.fullmatch(r"(?:FINAL:\s*)?([AB])", text.strip()) if text is not None else None
    return m[1] if m else None


def resolve(texts):
    a, b = map(_symbol, texts)
    if None in texts:
        return None, "missing"
    if not a or not b:
        return None, "invalid"
    if a != b:
        return None, "disagree"
    return a, "stable"


def compare(rows, timings):
    """Report support as well as scores. Every planned question stays in the denominator."""
    if not rows or PRIMARY not in timings or IDENTITY not in timings:
        raise ValueError("missing panel or comparator")
    primary = []
    observed = []
    by_docket = defaultdict(list)
    counts, ids, misses = Counter(), set(), []
    for i, row in enumerate(rows):
        preds, texts = row["predictions"], row["texts"]
        if row["id"] in ids or len(texts) != 2 or set(preds) != set(timings):
            raise ValueError("row coverage")
        if preds[PRIMARY] != preds[IDENTITY] or not set(preds.values()) <= {"A", "B"}:
            raise ValueError("bad predictions")
        ids.add(row["id"])
        by_docket[row["docket"]].append(i)
        answer, status = resolve(texts)
        counts[status] += 1
        counts["exact_text_pairs"] += int(None not in texts and texts[0] == texts[1])
        counts["received"] += sum(t is not None for t in texts)
        primary.append(preds[PRIMARY])
        observed.append(answer)
        if answer != primary[-1]:
            misses.append(
                {
                    "id": row["id"],
                    "predicted": primary[-1],
                    "observed": answer,
                    "reason": "wrong" if answer else status,
                }
            )

    def hits(vector, indices):
        return sum(vector[i] == observed[i] for i in indices)

    vectors = {key: [row["predictions"][key] for row in rows] for key in timings}
    groups = defaultdict(list)
    scores = {}
    for key, vector in vectors.items():
        groups[tuple(vector)].append(key)
        different = [i for i in range(len(rows)) if vector[i] != primary[i]]
        scores[key] = {
            "timing": timings[key],
            "hits": hits(vector, range(len(rows))),
            "by_docket": {d: hits(vector, ix) for d, ix in by_docket.items()},
            "different_predictions": len(different),
            "primary_wins": hits(primary, different),
            "alternative_wins": hits(vector, different),
            "unresolved": sum(observed[i] is None for i in different),
        }
    best = max(v["hits"] for v in scores.values())
    top = sorted(k for k, s in scores.items() if s["hits"] == best)
    return {
        "questions": len(rows),
        "docket_sizes": {d: len(ix) for d, ix in by_docket.items()},
        "responses": {
            k: counts[k]
            for k in ("received", "stable", "missing", "invalid", "disagree", "exact_text_pairs")
        },
        "scores": scores,
        "identical_forecasts": [sorted(v) for v in groups.values() if len(v) > 1],
        "best_by_hits": top,
        "primary_misses": misses,
    }


def contrasts(rows):
    """Match the same filing and all other bits. Score *both* endpoints."""
    grid = {(r["docket"], r["bits"]): r for r in rows}
    pairs = defaultdict(list)
    for (d, bits), r in grid.items():
        q, left, right, *_ = bits
        for axis, offset in (
            ("queried_definition", 1 + int(q)),
            ("other_definition", 2 - int(q)),
            ("code_match", 3),
            ("intro", 4),
            ("answer_map", 5),
        ):
            if bits[offset] == "0":
                pairs[axis].append((r, grid[d, bits[:offset] + "1" + bits[offset + 1 :]]))
        if (left, right) == ("0", "1"):
            pairs["swap_middle_meanings"].append((r, grid[d, q + "10" + bits[3:]]))
        if q == "0":
            key = "switch_query_synonyms" if left == right else "switch_query_opposites"
            pairs[key].append((r, grid[d, "1" + bits[1:]]))
    result = {}
    for axis, cases in pairs.items():
        change = axis not in ("intro", "other_definition", "switch_query_synonyms")
        correct = changed = stable = 0
        for x, y in cases:
            expected = (x["predictions"][PRIMARY], y["predictions"][PRIMARY])
            if (expected[0] != expected[1]) != change:
                raise ValueError(f"design mismatch: {axis}")
            answers = (resolve(x["texts"])[0], resolve(y["texts"])[0])
            correct += answers == expected
            if None not in answers:
                stable += 1
                changed += answers[0] != answers[1]
        result[axis] = dict(
            expected_symbol="flip" if change else "keep",
            pairs=len(cases),
            both_correct=correct,
            changed=changed,
            same=stable - changed,
            unresolved=len(cases) - stable,
        )
    return result


def four_term_score(rows, *, source):
    """The named milestone is about behavior, never a mechanism or calibration test."""
    if len(rows) != 256 or len({(r["docket"], r["bits"]) for r in rows}) != 256:
        raise ValueError("incomplete grid")
    timings = {k: "planned" for k in rows[0]["predictions"]}
    timings[IDENTITY] = "identity"
    out = compare(rows, timings)
    out["source"] = source
    out["contrasts"] = contrasts(rows)
    scores = out["scores"]
    target = scores[PRIMARY]
    out["exact_dockets"] = sum(target["by_docket"][d] == n for d, n in out["docket_sizes"].items())
    rivals = set(scores) - {PRIMARY, IDENTITY}
    out["lead_over_best_shortcut"] = target["hits"] - max(scores[k]["hits"] for k in rivals)
    out["lead_over_written_law"] = target["hits"] - scores[IDENTITY]["hits"]
    out["all_shortcuts_beaten_per_docket"] = all(
        n > scores[k]["by_docket"][d] for d, n in target["by_docket"].items() for k in rivals
    )
    out["meets_behavior_gate"] = (
        target["hits"] == 256
        and out["exact_dockets"] == 4
        and out["all_shortcuts_beaten_per_docket"]
    )
    return out

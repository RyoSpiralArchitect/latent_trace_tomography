"""Export or replay the bounded, public GPT-2 checkpoint evidence (stdlib only).

verify uses only the published branch readouts; it cannot replay private GPU
captures. export additionally checks pinned original evidence before redaction.
"""

import argparse
import ast
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path


# (PASS symbol, first row, SHA256 of original freeze and completed score).
RUNS = {
    "gpt2-two-unseen-docket-margins-20261201": (
        "A",
        "PASS",
        "9645aa193917257eb486f26011b81d513789247a93667bb7b5f750222beae272",
        "a185e3b273f3ee76d2f33b8acf3b56ddea4871f71d51ac80f10936215a2c726c",
    ),
    "gpt2-two-docket-answer-map-swap-20261202": (
        "B",
        "PASS",
        "d0d1f456a03bbf454356ded28383852f898c4372c7486ba2c65f1f476809d549",
        "cd9eb6ce30912e310d8e51e62cec7ea31567430ff2ac56072f5da0768b66570a",
    ),
    "gpt2-two-docket-fail-first-20261202": (
        "B",
        "FAIL",
        "2cd301b15950c3601008e314a15f404134513f91cb73ae17f4cd40d215ccca13",
        "de7db0da166af10cdc4e5af30832e33a06fc4094c3b9c11a4a6cd6b0714bbd11",
    ),
}
IDS = {"U1": "DOC-C5643E180C90", "U2": "DOC-FF04EB6E6738"}
TOL = {"front_shift": 0.0002, "rear_shift": 0.0002, "interaction": 0.0004}
ARMS = ("SS", "TS", "ST", "TT")
SOURCES = (
    "freeze.json",
    "forecast.json",
    "score.json",
    "attempt/receipt.json",
    "attempt/results.jsonl",
    "preflight.json",
    "independent.json",
    "cpu_replay.json",
)
CONTROL_COUNTS = {
    "matched_baseline_arms": 8,
    "matched_capture_hashes": 6,
    "verified_patches": 24,
    "verified_positions": 288,
}
SCHEMA = "ltt-paired-projection-checkpoint-v2"
PASS_FIRST = "gpt2-two-docket-answer-map-swap-20261202"
FAIL_FIRST = "gpt2-two-docket-fail-first-20261202"
ROLES = ("recipient", "cue", "matched")
# Release commitment, obtained from the pinned private bundles. Covers the schema
# and every public field, independently of whitespace or object key order.
PROJECTION_SHA256 = "ef97000a9c6a2f120e1172d071a69f577631ebae15f01de024491af2f6cf997a"


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def canonical_sha(obj):
    data = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def forecast_projection(root, name, fc):
    # Read but never execute the original frozen scoring code.
    nodes = [
        n.value
        for n in ast.parse((root / "score.py").read_bytes()).body
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "TOL" for t in n.targets)
    ]
    require(len(nodes) == 1 and ast.literal_eval(nodes[0]) == TOL, "frozen scoring thresholds")
    last = name == FAIL_FIRST
    require(
        fc["predict_for_each"] == dict.fromkeys(TOL, "positive")
        and fc.get("first_row_foil_for_each") == (dict.fromkeys(TOL, "negative") if last else None)
        and fc.get("sign_thresholds") == (TOL if last else None),
        "frozen competing forecasts",
    )
    return {
        "permit_prediction": fc["predict_for_each"],
        "first_row_foil": fc.get("first_row_foil_for_each"),
        "thresholds": ast.literal_eval(nodes[0]),
        "thresholds_source": "score.py + forecast.json" if last else "score.py",
    }


def row_pair(before, after, old_bind, new_bind):
    lines = before.splitlines(keepends=True)
    legend = ["- PASS maps to FINAL: B\n", "- FAIL maps to FINAL: A\n"]
    reordered = after.splitlines(keepends=True)
    require(
        lines[3:5] == legend and reordered[3:5] == legend[::-1], "not the two frozen legend orders"
    )
    reordered[3:5] = reordered[3:5][::-1]
    normalized = "".join(reordered)
    require(normalized == before, "changed text outside legend permutation")
    start = sum(map(len, lines[:3]))
    end = start + sum(map(len, legend))

    def token_blocks(binding, order):
        outside = []
        blocks = [[], []]
        middle = start + len(order[0])
        for i, (token, (lo, hi)) in enumerate(zip(binding["ids"], binding["offsets"], strict=True)):
            if hi <= start or lo >= end:
                outside.append([i, token, lo, hi])
            elif start <= lo < hi <= middle:
                blocks[0].append([token, lo - start, hi - start])
            else:
                require(middle <= lo < hi <= end, "token crosses legend row")
                blocks[1].append([token, lo - middle, hi - middle])
        return outside, blocks

    outside, blocks = token_blocks(old_bind, legend)
    outside2, blocks2 = token_blocks(new_bind, legend[::-1])
    require(
        outside == outside2 and blocks == blocks2[::-1] and [len(b) for b in blocks] == [8, 9],
        "token/offset change beyond whole-row permutation",
    )

    def sha(t):
        return hashlib.sha256(t.encode()).hexdigest()

    return {
        "pass_first_sha256": sha(before),
        "fail_first_sha256": sha(after),
        "fail_first_reordered_to_pass_first_sha256": sha(normalized),
        "outside_legend_ids_offsets_sha256": canonical_sha(outside),
    }


def paired_prompts(work):
    panels = []
    for name in (PASS_FIRST, FAIL_FIRST):
        root = work / name
        path = root / "panel.json"
        freeze = root / "freeze.json"
        require(
            digest(freeze) == RUNS[name][2]
            and digest(path) == read(freeze)["manifest"]["files"]["panel.json"],
            "panel source",
        )
        panels.append(read(path))
    evidence = {}
    for unit in IDS:
        evidence[unit] = {}
        for role in ROLES:
            texts = []
            bindings = []
            for panel in panels:
                cell = panel["groups"][unit][role]
                q = panel["packet"][cell]
                require(
                    q["doc"] == IDS[unit]
                    and hashlib.sha256(q["text"].encode()).hexdigest() == q["sha256"],
                    "pair binding",
                )
                texts.append(q["text"])
                bindings.append(panel["bindings"][cell])
            evidence[unit][role] = row_pair(*texts, *bindings)
    return evidence


def derive(arms, permit):
    require(set(arms) == set(ARMS), "four arms required")
    margins = {}
    for arm, row in arms.items():
        a, b = row["logit_A"], row["logit_B"]
        require(
            set(row) == {"logit_A", "logit_B", "letter"}
            and all(type(v) is float and math.isfinite(v) for v in (a, b))
            and row["letter"] == ("A" if a >= b else "B"),
            "branch readout",
        )
        margins[arm] = (a - b) if permit == "A" else (b - a)
    ss, ts, st, tt = (margins[a] for a in ARMS)
    effects = dict(front_shift=ts - ss, rear_shift=st - ss, interaction=tt - (ts + st - ss))
    grades = {
        k: "hit" if v > TOL[k] else "miss" if v < -TOL[k] else "unresolved"
        for k, v in effects.items()
    }
    return {"margins": margins, "effects": effects, "grades": grades}


def verify(public):
    require(set(public) == {"schema", "runs", "order_only_pairs"}, "unexpected public fields")
    require(public["schema"] == SCHEMA and set(public["runs"]) == set(RUNS), "run inventory")
    for name, (permit, first, freeze, score) in RUNS.items():
        run = public["runs"][name]
        require(
            set(run)
            == {
                "sha256",
                "pass_letter",
                "first_row",
                "docket_ids",
                "logical_trials",
                "physical_forwards",
                "api_calls",
                "training",
                "controls",
                "targets",
                "grade_counts",
                "forecast",
            },
            "unexpected run fields",
        )
        hashes = run["sha256"]
        last = name == FAIL_FIRST
        require(
            run["forecast"]
            == {
                "permit_prediction": dict.fromkeys(TOL, "positive"),
                "first_row_foil": dict.fromkeys(TOL, "negative") if last else None,
                "thresholds": TOL,
                "thresholds_source": "score.py + forecast.json" if last else "score.py",
            },
            "forecast contract",
        )
        require(
            set(hashes) == set(SOURCES)
            and hashes["freeze.json"] == freeze
            and hashes["score.json"] == score
            and all(
                len(h) == 64 and all(c in "0123456789abcdef" for c in h) for h in hashes.values()
            ),
            "source pins",
        )
        require(
            (run["pass_letter"], run["first_row"]) == (permit, first)
            and run["docket_ids"] == IDS
            and set(run["targets"]) == set(IDS),
            "panel identity",
        )
        require(
            run["controls"] == CONTROL_COUNTS
            and run["logical_trials"] == 36
            and run["physical_forwards"] == 216
            and run["api_calls"] == run["training"] == 0,
            "acquisition bounds",
        )
        grades = Counter()
        for unit in IDS:
            t = run["targets"][unit]
            require(set(t) == {"arms", "result"}, "unexpected target fields")
            results = derive(t["arms"], permit)
            require(results == t["result"], "contrasts or grades differ")
            grades.update(results["grades"].values())
        require(
            run["grade_counts"] == {k: grades[k] for k in ("hit", "miss", "unresolved")},
            "grade totals",
        )
    pairs = public["order_only_pairs"]
    require(
        set(pairs) == set(IDS) and all(set(roles) == set(ROLES) for roles in pairs.values()),
        "six row pairs",
    )
    for roles in pairs.values():
        for item in roles.values():
            require(
                item["pass_first_sha256"] == item["fail_first_reordered_to_pass_first_sha256"]
                and item["pass_first_sha256"] != item["fail_first_sha256"],
                "order-only commitment",
            )
    require(
        canonical_sha(public) == PROJECTION_SHA256,
        "public projection does not match release commitment",
    )


def export_run(root, name):
    permit, first, freeze_sha, score_sha = RUNS[name]
    hashes = {f: digest(root / f) for f in SOURCES}
    require(
        (hashes["freeze.json"], hashes["score.json"]) == (freeze_sha, score_sha), "wrong pinned run"
    )
    freeze, fc, sc, rc, pf, ind, cpu = (
        read(root / f)
        for f in (
            "freeze.json",
            "forecast.json",
            "score.json",
            "attempt/receipt.json",
            "preflight.json",
            "independent.json",
            "cpu_replay.json",
        )
    )
    require(
        all(digest(root / f) == h for f, h in freeze["manifest"]["files"].items()),
        "frozen inputs changed",
    )
    require(
        sc["pin"] == rc["pin"] == pf["pin"] == freeze_sha
        and sc["receipt_sha"]
        == ind["receipt_sha"]
        == cpu["receipt_sha"]
        == hashes["attempt/receipt.json"]
        and rc["forecast_sha"] == sc["forecast_sha"] == hashes["forecast.json"]
        and rc["preflight_sha"] == hashes["preflight.json"]
        and ind["score_sha"] == score_sha
        and sc["cpu_sha"] == hashes["cpu_replay.json"]
        and rc["state"] == "complete"
        and all(digest(root / "attempt" / f) == h for f, h in rc["artifacts"].items())
        and pf["state"] == "PASS"
        and ind["status"] == "AGREES"
        and cpu["valid"] is True,
        "receipt chain",
    )
    times = list(map(datetime.fromisoformat, [freeze["at"], pf["at"], rc["start"], rc["end"]]))
    require(
        all(a < b for a, b in zip(times, times[1:]))
        and fc["frozen_IDs"] == sc["unseen_dockets"] == IDS
        and fc["predict_for_each"] == dict.fromkeys(TOL, "positive")
        and fc["n_sign_calls"] == 6,
        "forecast lock",
    )
    rows = [json.loads(line) for line in (root / "attempt/results.jsonl").read_bytes().splitlines()]
    counts = rc["counts"]
    require(
        len(rows) == counts["logical_trials_started"] == counts["logical_trials_completed"] == 36
        and sum(row["out"]["physical_forward_calls"] for row in rows)
        == counts["physical_forwards_completed"]
        == counts["physical_forwards_started"]
        == 216
        and rc["counts"] == sc["counts"],
        "trial counts",
    )
    panel = read(root / "panel.json")
    anchors = read(root / "anchors.json")
    targets = {u: {} for u in IDS}
    repeat = {u: {} for u in IDS}
    known = set()
    caps = set()
    for row in rows:
        job = row["job"]
        stage = job["stage"]
        group = job["group"]
        arm = job["op"]
        c = row["cell"]
        if stage == "capture_known":
            require(row["tensor_sha"] == anchors["capture_sha"][c], "capture mismatch")
            caps.add(c)
        if stage == "anchor":
            key = group + "/" + arm
            old = anchors["entries"][key]
            step = row["steps"][4]
            require(
                row["out"] == {**old["out"], "operation_id": job["id"]}
                and row["hook"] == old["hook"]
                and all(step[k] == old[k] for k in ("logit_A", "logit_B")),
                "historical anchor",
            )
            known.add(key)
        if stage not in ("primary", "repeat"):
            continue
        q = panel["packet"][c]
        lines = q["text"].splitlines()
        other = "B" if permit == "A" else "A"
        legend = {
            "PASS": f"- PASS maps to FINAL: {permit}",
            "FAIL": f"- FAIL maps to FINAL: {other}",
        }
        require(
            c == panel["groups"][group]["recipient"]
            and group in IDS
            and q["doc"] == IDS[group]
            and "Docket: " + IDS[group] in lines
            and lines[3:5] == [legend[first], legend["FAIL" if first == "PASS" else "PASS"]]
            and hashlib.sha256(q["text"].encode()).hexdigest() == row["out"]["prompt_sha256"],
            "printed order/map/docket",
        )
        edits = [e["op"] for e in row["edits"] if 97 <= e["p"] <= 104]
        require(arm in ARMS and edits == [arm[0]] * 4 + [arm[1]] * 4, "intervention arm")
        letter = row["out"]["text"].removeprefix("\nFINAL: ")
        z = row["steps"][4]
        require(
            letter in ("A", "B")
            and row["out"]["generated_token_ids"]
            == [198, 37, 17961, 25, {"A": 317, "B": 347}[letter], 50256]
            and (z["token_A"], z["token_B"]) == (317, 347),
            "branch",
        )
        bucket = (targets if stage == "primary" else repeat)[group]
        require(arm not in bucket, "duplicate measurement")
        bucket[arm] = {"logit_A": z["logit_A"], "logit_B": z["logit_B"], "letter": letter}
    require(
        len(caps) == sc["known_capture_hashes"] == 6
        and len(known) == sc["known_anchors"] == 8
        and cpu["captures"] == 12
        and cpu["patches"] == 24
        and cpu["positions_checked"] == 288
        and targets == repeat,
        "control or exact repeat failed",
    )
    out = {}
    for unit, arms in targets.items():
        result = derive(arms, permit)
        original = sc["unseen"][unit]
        require(
            original["quality"] == "COMPARABLE"
            and result["grades"] == original["grades"]
            and result["margins"] == original["primary"]["margins"]
            and all(v == original["primary"][k] for k, v in result["effects"].items()),
            "private score mismatch",
        )
        out[unit] = {"arms": arms, "result": result}
    return {
        "sha256": hashes,
        "forecast": forecast_projection(root, name, fc),
        "pass_letter": permit,
        "first_row": first,
        "docket_ids": IDS,
        "logical_trials": len(rows),
        "physical_forwards": counts["physical_forwards_completed"],
        "api_calls": rc["external_api_calls"],
        "training": rc["training"],
        "controls": CONTROL_COUNTS,
        "targets": out,
        "grade_counts": {"hit": sc["hits"], "miss": sc["misses"], "unresolved": sc["unresolved"]},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="action", required=True)
    commands.add_parser("verify").add_argument("public", type=Path)
    ex = commands.add_parser("export")
    ex.add_argument("work", type=Path)
    ex.add_argument("public", type=Path)
    a = p.parse_args()
    if a.action == "export":
        public = {
            "schema": SCHEMA,
            "runs": {n: export_run(a.work / n, n) for n in RUNS},
            "order_only_pairs": paired_prompts(a.work),
        }
        verify(public)
        with a.public.open("x") as f:
            json.dump(public, f, sort_keys=True, indent=2, allow_nan=False)
            f.write("\n")
    else:
        verify(read(a.public))
    print(
        "Verified 3 paired runs, 24 primary arms, 18 directional contrasts; no model or API calls."
    )


if __name__ == "__main__":
    main()

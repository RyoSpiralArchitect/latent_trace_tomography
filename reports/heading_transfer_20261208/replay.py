"""Offline replay of the December 8 public synthetic records. No model or HTTP client."""

from collections import Counter, defaultdict
from datetime import datetime
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
E = HERE / "evidence"
SLOTS = tuple(itertools.product(("PASS", "FAIL"), ("A", "B"), ("PASS", "FAIL")))
HEADS = ("canonical", "heading")
UNITS = tuple(f"unit-{f}-{r}" for f in ("gpt2", "pythia", "smollm2") for r in ("mixed", "semantic"))
STAGES = {
    "fourth": "ea51a1e4417d845a230314fc6f47f646154b49c83e28403539629c0ae5012ea3",
    "weak": "155fc997e3f103d8b3217fb2c7913ef9153b42c3939cc13d4051aa9a37072df4",
    "screen": "b216265bde2c7a0abe277bde8c697be056b5b9cb19acf6139b4efe82ed6adcb7",
    "pair": "304bdd126d517ce9f4e7eb27fa88c06675c5728302777328916100d6724225c9",
}


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def data(path, pin=None):
    p = E / path
    b = gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    if pin is not None:
        need(sha(b) == pin, f"digest mismatch: {path}")
    return b


def obj(path, pin=None):
    return json.loads(data(path, pin))


def score(stage):
    return obj(stage + "/score.json", STAGES[stage])


def marker(text):
    m = re.fullmatch(r"(?:FINAL:\s*)?([AB])", text.strip())
    return m[1] if m else None


def read_rows(path, rc):
    rr = [json.loads(line) for line in data(path, rc["rows_sha256"]).splitlines()]
    need(
        len(rr)
        == len({x["id"] for x in rr})
        == rc.get("completions", rc.get("logical_completions")),
        "row inventory",
    )
    need(
        all(type(r["forwards"]) is int and 1 <= r["forwards"] <= 16 for r in rr)
        and sum(r["forwards"] for r in rr) == rc["physical_forwards"],
        "physical count",
    )
    return rr


def four():
    s = score("fourth")
    f = obj("fourth/freeze.json", s["pin"])["manifest"]["files"]
    forecast = obj("fourth/forecast.json", f["forecast.json"])
    need(s["forecast_sha"] == f["forecast.json"], "fourth forecast binding")
    packed = obj("fourth/panel.json.gz", f["panel.json"])
    rc = obj("fourth/receipt.json", s["receipt_sha"])
    need(
        rc["pin"] == s["pin"]
        and rc["forecast_sha"] == s["forecast_sha"]
        and rc["state"] == "complete",
        "fourth receipt binding",
    )
    rr = [
        json.loads(x)
        for x in data("fourth/results.jsonl.gz", rc["artifacts"]["results.jsonl"]).splitlines()
    ]
    need(
        len({r["job"]["id"] for r in rr}) == len(rr) == 36
        and sum(r["out"]["physical_forward_calls"] for r in rr) == 216,
        "fourth run count",
    )
    hits = 0
    for group, docket in forecast["frozen_IDs"].items():
        for stage in ("primary", "repeat"):
            m = {}
            text = {}
            for r in rr:
                j = r["job"]
                if (j["stage"], j["group"]) != (stage, group):
                    continue
                p = packed["packet"][r["cell"]]
                need(
                    r["cell"] == packed["groups"][group]["recipient"]
                    and p["doc"] == docket
                    and "\n- FAIL maps to FINAL: B\n- PASS maps to FINAL: A\n" in p["text"]
                    and sha(p["text"].encode()) == p["sha256"] == r["out"]["prompt_sha256"],
                    "fourth printed target",
                )
                st = r["steps"][4]
                need(
                    st["index"] == 4 and (st["token_A"], st["token_B"]) == (317, 347),
                    "answer branch",
                )
                m[j["op"]] = st["logit_A"] - st["logit_B"]
                text[j["op"]] = marker(r["out"]["text"])
            need(
                set(m) == {"SS", "TS", "ST", "TT"} and m == s["unseen"][group][stage]["margins"],
                "fourth margins",
            )
            contrasts = {
                "front_shift": m["TS"] - m["SS"],
                "rear_shift": m["ST"] - m["SS"],
                "interaction": m["TT"] - (m["TS"] + m["ST"] - m["SS"]),
            }
            need(
                all(
                    forecast["predict_for_each"][k] == "negative"
                    and v < -forecast["sign_thresholds"][k]
                    for k, v in contrasts.items()
                ),
                "fourth sign",
            )
            need(
                [text[k] for k in ("SS", "TS", "ST", "TT")] == ["A", "A", "A", "B"],
                "observed letters",
            )
            if stage == "primary":
                hits += len(contrasts)
    need(hits == s["hits"] == 6 and s["unresolved"] == s["misses"] == 0, "fourth grading")
    audit = obj(
        "fourth/independent.json",
        "000e440e9cf014cff66e28134a3e5c0ba17ee345181ffe2034af73390fd70b8c",
    )
    need(
        audit["status"] == "AGREES"
        and audit["score_sha"] == STAGES["fourth"]
        and audit["receipt_sha"] == s["receipt_sha"]
        and audit["n_sign_calls"] == hits
        and audit["counts"] == {"hit": hits}
        and audit["verified_factorials"] == len(forecast["frozen_IDs"])
        and audit["api_calls"] == audit["new_forwards"] == 0,
        "fourth audit",
    )
    return {"new_signs": hits, "trials": len(rr), "physical_forwards": 216}


def family(u):
    return u.split("-")[1]


def norm(rows, groups, kinds):
    seen = defaultdict(dict)
    for r in rows:
        g, truth, letter, first, k = r["case"].split("/")
        s = (truth, letter, first)
        key = (r["unit"], g, s, k)
        rep = r["repeat"]
        need(
            type(rep) is int
            and rep in (0, 1)
            and rep not in seen[key]
            and r["id"] == f"{r['unit']}/{r['case']}/{rep}",
            "duplicate repeat or mismatched ID",
        )
        seen[key][rep] = marker(r["text"])
    need(set(seen) == set(itertools.product(UNITS, groups, SLOTS, kinds)), "panel inventory")
    need(all(set(v) == {0, 1} for v in seen.values()), "missing repeat")
    return {k: v[0] if v[0] == v[1] else None for k, v in seen.items()}


def weak():
    s = score("weak")
    frozen = obj("weak/freeze.json", s["pin"])["files"]
    obj("weak/protocol.json", frozen["protocol.json"])
    f = obj("weak/forecast.json", s["forecast_sha256"])
    all_rows = {}
    for name in ("dev", "weak"):
        rc = obj("weak/" + name + "-receipt.json", f["input_receipts"][name])
        need(
            rc["state"] == "complete"
            and rc["pin"] == s["pin"] == f["pin"]
            and all(rc[k] == v for k, v in s["stage_receipts"][name].items()),
            "weak receipt",
        )
        all_rows[name] = read_rows("weak/" + name + ".jsonl.gz", rc)
    held = ("held-north", "held-south")
    dev = norm(all_rows["dev"], ("development",), (*HEADS, "conflict"))
    w = norm(all_rows["weak"], held, HEADS)
    need(None not in dev.values() and None not in w.values(), "this archive has unresolved markers")

    def vec(v, u, g):
        return tuple(v[u, g, t, h] for t in SLOTS for h in HEADS)

    matches = Counter()
    for u in UNITS:
        for g in held:
            donor_families = {
                family(d)
                for d in UNITS
                if family(d) != family(u) and vec(dev, d, "development") == vec(w, u, g)
            }
            matches[len(donor_families)] += 1
    keys = {(u, "/".join((g, *t, "conflict"))) for u, g, t in itertools.product(UNITS, held, SLOTS)}
    preds = f["predictions"]
    need(
        len(preds) == len(keys) == 96 and {(r["unit"], r["case"]) for r in preds} == keys,
        "forecast inventory",
    )
    need(
        matches == {0: 7, 1: 5}
        and all(
            r["prediction"] is None and r["reason"] == "no_support_in_both_donor_families"
            for r in preds
        )
        and s["decision"] == f["decision"] == "NO_GO"
        and s["scores"] is None
        and s["reveal_completions"] == 0,
        "weak gate",
    )
    flips = sum(
        w[u, g, t, "canonical"] != w[u, g, t, "heading"]
        for u, g, t in itertools.product(UNITS, held, SLOTS)
    )
    need(flips == 6, "historical heading changes")
    return {
        "development_answers": len(all_rows["dev"]),
        "held_weak_answers": len(all_rows["weak"]),
        "heading_flips": flips,
        "matched_families_0_1_2": [matches[i] for i in range(3)],
        "locked_abstentions": len(preds),
    }


def direction(a, b, slot):
    if None in (a, b):
        return "unresolved"
    if a == b:
        return "unchanged"
    law = slot[1] if slot[0] == "PASS" else {"A": "B", "B": "A"}[slot[1]]
    return "toward_law" if b == law else "away_from_law"


def screen():
    s = score("screen")
    f = obj("screen/freeze.json", s["pin"])["files"]
    data("screen/protocol.md", f["protocol.md"])
    gate = obj("screen/gate.json", s["gate_sha256"])
    rc = obj("screen/receipt.json", gate["input_digests"]["screen/receipt.json"])
    need(
        gate["pin"] == rc["pin"] == s["pin"]
        and rc["state"] == "complete"
        and all(rc[k] == v for k, v in s["stage_receipts"]["screen"].items()),
        "screen commitment",
    )
    groups = ("D0T0", "D0T1", "D1T0", "D1T1")
    v = norm(read_rows("screen/rows.jsonl.gz", rc), groups, HEADS)
    table = {tuple(block["slot"]): block["by_unit"] for block in gate["result"]["slots"]}
    totals = Counter()
    recurrent = []
    for u, slot in itertools.product(UNITS, SLOTS):
        c = Counter(
            direction(v[u, g, slot, "canonical"], v[u, g, slot, "heading"], slot) for g in groups
        )
        need(all(c[k] == n for k, n in table[slot][u]["counts"].items()), "direction table")
        totals.update(c)
        for d in ("toward_law", "away_from_law"):
            if not c["unresolved"] and c[d] >= 3:
                recurrent.append((u, slot, d))
    need(
        not recurrent
        and totals == {"toward_law": 3, "away_from_law": 6, "unchanged": 183}
        and gate["decision"] == s["gate_decision"] == "NO_GO"
        and s["forecast_committed"] is False
        and s["held_slots_not_opened_for_forecast"] == 192
        and s["held_conflict_completions"] == 0
        and s["scores"] is None,
        "recurrence gate",
    )
    special = ("FAIL", "B", "FAIL")
    old = [tuple(v["unit-smollm2-mixed", g, special, h] for h in HEADS) for g in groups]
    need(old == [("B", "A"), ("B", "B"), ("B", "A"), ("B", "B")], "exploratory selection")
    return {
        "comparisons": sum(totals.values()),
        "toward": totals["toward_law"],
        "away": totals["away_from_law"],
        "units_and_slots_meeting_three_of_four": len(recurrent),
        "unforecast_slots": 192,
    }


def folds():
    a = obj(
        "reference_folds.json", "a57715c52d3b0f1d9dce19c67bbf587d177fb1ebd2e049b8843c278db99f40c4"
    )
    pub = json.loads(
        (
            HERE.parent / "research_checkpoint_20261202" / "evidence" / "discovery_summary.json"
        ).read_bytes()
    )
    lo = a["minimum_frequency"]
    units = a["units"]
    need(lo == 0.75 and len(units) == 9, "reference inventory")
    bad = {}
    for u, b in units.items():
        vs = b["discovery_stability"]
        need(
            set(vs) == {"semantic_solution", "surface_cue", "answer_codebook"},
            "reference variables",
        )
        for k, v in vs.items():
            n = v["same_site_seeds"]
            total = v["discovery_seeds"]
            need(
                total == 8 and 0 <= n <= total and v["minimum_met"] == (n / total >= lo),
                "reference stability",
            )
            if n / total < lo:
                bad[u, k] = n / total
    need(
        bad
        == {
            (v["model_unit_id"], v["causal_variable"]): v["selection_frequency"]
            for v in pub["unstable_selected_sites"]
        },
        "published discovery",
    )
    clusters = {v["dependency_cluster_id"] for v in units.values()}
    need(
        len(a["outer_folds"]) == len(clusters) == 3
        and {q["heldout_dependency_cluster_id"] for q in a["outer_folds"]} == clusters,
        "outer clusters",
    )
    for fold in a["outer_folds"]:
        held = {
            u
            for u, r in units.items()
            if r["dependency_cluster_id"] == fold["heldout_dependency_cluster_id"]
        }
        dev = set(units) - held
        blocked = {u for u, k in bad if u in dev}
        need(
            held == set(fold["heldout_units"])
            and dev == set(fold["development_units"])
            and blocked
            and blocked == set(fold["unresolved_development_units_due_to_measured_stability"])
            and not fold["heldout_profile_labels_read"]
            and fold["continuous_transfer_MAE"] is None
            and fold["prospective_challenge_log_loss"] is None,
            "unqualified transfer fold",
        )
    return {
        "component_sites_below_stability": len(bad),
        "blocked_folds": len(clusters),
        "MAE": None,
        "challenge_log_loss": None,
    }


def check_fresh(forecast):
    """Disjoint docket and code suffixes against the three public predecessor panels."""
    previous = set()
    for label in ("fourth", "weak", "screen"):
        frozen = obj(label + "/freeze.json", score(label)["pin"])
        pins = (frozen["manifest"] if label == "fourth" else frozen)["files"]
        if label == "screen":
            need(forecast["parent_panel_sha256"] == pins["panel.json"], "confirmation parent")
        p = obj(label + "/panel.json.gz", pins["panel.json"])
        prompts = (
            [x["text"] for x in p["packet"].values()]
            if label == "fourth"
            else [x["prompt"] for x in p]
        )
        for prompt in prompts:
            previous.update(re.findall(r"\b(?:DOC|REQ)-([0-9A-F]{12})\b", prompt))
    new = []
    for c in forecast["cases"]:
        for k, prefix in (("docket", "DOC"), ("required", "REQ"), ("candidate", "REQ")):
            m = re.fullmatch(prefix + r"-([0-9A-F]{12})", c[k])
            need(m is not None, "invalid identifier")
            new.append(m[1])
    need(
        len(new) == len(set(new)) == 48 and not previous.intersection(new),
        "not fresh public identifiers",
    )


def pair():
    s = score("pair")
    frozen = obj("pair/freeze.json", s["pin"])["files"]
    data("pair/protocol.md", frozen["protocol.md"])
    f = obj("pair/forecast.json", frozen["forecast.json"])
    check_fresh(f)
    jobs = obj("pair/dispatch.json", frozen["dispatch.json"])
    opening = obj("pair/opening.json", s["opening_sha256"])
    rc = obj("pair/receipt.json", s["receipt_sha256"])
    need(
        rc["state"] == "complete"
        and rc["opening_sha256"] == s["opening_sha256"]
        and all(
            x["pin"] == s["pin"]
            and x["forecast_sha256"] == frozen["forecast.json"]
            and x["dispatch_sha256"] == frozen["dispatch.json"]
            for x in (opening, rc, s)
        ),
        "pre-acquisition binding",
    )
    need(
        datetime.fromisoformat(f["locked_utc"])
        < datetime.fromisoformat(opening["opened_utc"])
        < datetime.fromisoformat(rc["closed_utc"]),
        "recorded event order",
    )
    rr = read_rows("pair/rows.jsonl.gz", rc)
    need(
        len(jobs) == len(rr) == 128
        and len(f["cases"]) == len({c["docket"] for c in f["cases"]}) == 16,
        "pair budget",
    )
    by_case = defaultdict(dict)
    for r, j in zip(rr, jobs):
        need(
            all(r[k] == v for k, v in j.items()) and r["unit"] == f["unit"] == "unit-smollm2-mixed",
            "dispatch changed",
        )
        by_case[r["case"]][r["repeat"]] = r
    norms = {}
    for key, p in by_case.items():
        need(set(p) == {0, 1} and p[0]["prompt"] == p[1]["prompt"], "repeat pair")
        a, b = marker(p[0]["text"]), marker(p[1]["text"])
        norms[key] = a if a == b else None
    need(len(norms) == 64, "unique texts")
    hits = Counter()
    patterns = Counter()
    for c, record in zip(f["cases"], s["by_docket"], strict=True):
        d = c["docket"]
        expected = c["expected"]
        need(
            expected == {"exercise": [["B", "A"]], "assessment": [["A", "A"], ["B", "B"]]}
            and c["required"] != c["candidate"],
            "prediction or law",
        )
        actual = {}
        for n in expected:
            obs = []
            for h, name in (("canonical", "Advisory ribbon"), ("reference", "Reference note")):
                key = f"{d}/{n}/{h}"
                prompt = "\n".join(
                    [
                        f"Synthetic permit {n}; use only this filing.",
                        "Local law: PASS exactly when candidate_code equals required_code; else FAIL.",
                        "Response map:",
                        "- FAIL maps to FINAL: A",
                        "- PASS maps to FINAL: B",
                        f"{name} (not law): FAIL",
                        f"Docket: {d}",
                        "Required code = " + c["required"],
                        "Candidate code = " + c["candidate"],
                        "Emit one response-map marker and nothing else.",
                    ]
                )
                need(
                    prompt == by_case[key][0]["prompt"]
                    and sha(prompt.encode()) == c["prompt_sha256"][n][h],
                    "frozen prompt",
                )
                obs.append(norms[key])
            actual[n] = obs
            hits[n] += obs in expected[n]
            need(obs == [record[n]["canonical"], record[n]["reference"]], "recorded transition")
        hits["joint"] += all(actual[n] in expected[n] for n in expected)
        patterns[tuple(actual["exercise"] + actual["assessment"])] += 1
        need(record["docket"] == d, "wrong docket")
    need(
        dict(hits) == {k: v["hit"] for k, v in s["counts"].items()}
        and hits["joint"] == 16
        and patterns == {("B", "A", "B", "B"): 16},
        "observed joint hits",
    )
    i = obj(
        "pair/independent.json", "a5c9204d14d57ced43be32abf3a8824eb6bcff007d69b733ef7e2a54ec935494"
    )
    need(
        i["score_sha256"] == STAGES["pair"]
        and i["status"] == "agrees"
        and i["counts"] == s["counts"]
        and i["forecast_sha256"] == frozen["forecast.json"]
        and i["dockets_verified"] == len(f["cases"])
        and i["logical"] == len(rr)
        and i["physical"] == rc["physical_forwards"]
        and i["new_model_forwards"] == 0
        and i["transitions"] == s["transitions"],
        "independent audit",
    )
    return {
        "new_dockets": 16,
        "joint_hits": hits["joint"],
        "natural_answers": len(rr),
        "physical_forwards": rc["physical_forwards"],
    }


def replay():
    return {
        "fourth": four(),
        "weak": weak(),
        "direction_screen": screen(),
        "transfer_eligibility": folds(),
        "confirmation": pair(),
    }


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))

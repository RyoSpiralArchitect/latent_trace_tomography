"""An offline, two-stage forecast. No transport and no model access."""

import hashlib
import json
from pathlib import Path

from . import audit, design, screen

ROOT = Path(__file__).parent
SCREEN = ["d0-000100", "d1-100010", "d2-000000", "d3-100011"]


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dispatch(cases, screening):
    jobs = []
    for rep in range(2):
        chunk = [
            {"id": f"{c['id']}/r{rep}", "prompt": c["prompt"], "prompt_sha256": c["prompt_sha256"]}
            for c in cases
            if (c["id"] in SCREEN) == screening
        ]
        jobs.extend(sorted(chunk, key=lambda j: sha(j["id"].encode())))
    return jobs


def manifest(cases):
    return {
        "study": "four-term-v1",
        "model_target": "gpt-6-luna",
        "settings": {
            "temperature": 0,
            "max_output_tokens": 32,
            "reasoning": {"effort": "none"},
            "store": False,
            "service_tier": "default",
        },
        "screen": SCREEN,
        "forecast_sha256": sha(encode(cases)),
        "dispatch_sha256": {
            name: sha(encode(dispatch(cases, name == "screen"))) for name in ("screen", "challenge")
        },
        "sources_sha256": {
            name: sha((ROOT / name).read_bytes())
            for name in ("design.py", "screen.py", "audit.py", "panel.py", "protocol.md")
        },
    }


def plan():
    cases = design.build_cases()
    design.check_fresh(cases)
    if manifest(cases) != json.loads((ROOT / "freeze.json").read_bytes()):
        raise ValueError("the forecast, dispatch, or analysis contract changed")
    return cases


def prepare(folder):
    cases = plan()
    folder.mkdir(parents=True, exist_ok=False)
    for name in ("screen", "challenge"):
        write(folder / (name + ".json"), dispatch(cases, name == "screen"))
    write(folder / "forecast.json", cases)
    write(folder / "freeze.json", manifest(cases))
    return {"screen_jobs": 8, "challenge_jobs": 504, "live_calls": 0, "directory": str(folder)}


def write(path, data):
    with path.open("xb") as f:
        f.write(encode(data))


def bind(cases, records, screening):
    """Use only the planned job ID, prompt digest and final text. Gaps count as unresolved."""
    jobs = {j["id"]: j["prompt_sha256"] for j in dispatch(cases, screening)}
    if not isinstance(records, list):
        raise ValueError("expected an array of responses")
    raw = {}
    for r in records:
        if not isinstance(r, dict) or set(r) != {"id", "prompt_sha256", "text"}:
            raise ValueError("response schema")
        uid = r["id"]
        if (
            not isinstance(uid, str)
            or uid not in jobs
            or uid in raw
            or r["prompt_sha256"] != jobs[uid]
        ):
            raise ValueError("unplanned, duplicate or unbound response")
        raw[uid] = r["text"]
    return {
        c["id"]: [raw.get(f"{c['id']}/r{i}") for i in range(2)]
        for c in cases
        if (c["id"] in SCREEN) == screening
    }


def verify(folder):
    cases = plan()
    if (folder / "freeze.json").read_bytes() != encode(manifest(cases)):
        raise ValueError("unexpected study")
    if (folder / "forecast.json").read_bytes() != encode(cases):
        raise ValueError("unexpected forecast")
    for name in ("screen", "challenge"):
        if (folder / (name + ".json")).read_bytes() != encode(dispatch(cases, name == "screen")):
            raise ValueError("changed dispatch")
    return cases


def prepare_commit(cases, raw):
    answers = bind(cases, json.loads(raw), True)
    commit = screen.predict(cases, SCREEN, answers)
    return {
        "screen_sha256": sha(raw),
        "plan_sha256": sha(encode(manifest(cases))),
        **commit,
    }


def commit(folder, responses):
    cases = verify(folder)
    result = prepare_commit(cases, responses.read_bytes())
    write(folder / "commit.json", result)
    return {
        "commit_sha256": sha(encode(result)),
        "forecast_rule": result["forecast_rule"],
        "abstain": result["abstain"],
        "held_questions": len(result["predictions"]),
    }


def score(folder, responses, held, pin):
    cases = verify(folder)
    raw = responses.read_bytes()
    record = (folder / "commit.json").read_bytes()
    if sha(record) != pin or record != encode(prepare_commit(cases, raw)):
        raise ValueError("changed commitment or screen")
    later = held.read_bytes()
    pairs = bind(cases, json.loads(raw), True) | bind(cases, json.loads(later), False)
    rows = [
        {
            **c,
            "texts": pairs[c["id"]],
            "predictions": {**c["predictions"], audit.IDENTITY: c["predictions"][audit.PRIMARY]},
        }
        for c in cases
    ]
    report = audit.four_term_score(rows, source="supplied_text_unverified")
    report["held_out"] = screen.evaluate(
        json.loads(record), [r for r in rows if r["id"] not in SCREEN]
    )
    report.update(commit_sha256=pin, challenge_sha256=sha(later))
    return report

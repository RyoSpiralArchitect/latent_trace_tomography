"""Regrade the five committed output panels without network, credentials or model libraries."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "evidence"
INDEX_SHA = "7b37f5e8c3dee91ef1c0c2001c6489726de670f09be19d6e99fc3d2fa3e260a3"
SIZES = {"heading": 128, "mapping": 128, "conflict": 256, "rule": 256, "predicate": 256}
INTRO = ("exercise", "assessment")
HEAD = ("canonical", "reference")
MAPS = ("A_first", "A_last", "B_first", "B_last")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(name, record):
    folder = ROOT / name

    def read(file, pin):
        b = (folder / file).read_bytes()
        if file.endswith(".gz"):
            b = gzip.decompress(b)
        require(sha(b) == pin, "hash: " + file)
        return b

    lock = json.loads(read("freeze.json", record["seal_sha256"]))
    pins = lock["files_sha256"]
    read("protocol.md", pins["protocol.md"])
    f = json.loads(read("forecast.json", pins["forecast.json"]))
    jobs = json.loads(read("dispatch.json.gz", pins["dispatch.json"]))
    answers = json.loads(read("answers.json.gz", record["answers_sha256"]))
    times = [f["locked_utc"], lock["sealed_utc"], record["first_post"], record["last_response"]]
    require(
        all(
            datetime.fromisoformat(a) < datetime.fromisoformat(b) for a, b in zip(times, times[1:])
        ),
        "recorded chronology",
    )
    require(
        f.get("dispatch_sha256", pins["dispatch.json"]) == pins["dispatch.json"],
        "forecast dispatch",
    )
    require(
        record["model"] == f["model"] == "gpt-6-luna" and record["posts"] == SIZES[name], "scope"
    )
    return f, jobs, answers


@dataclass(frozen=True)
class Trial:
    docket: str
    intro: str
    heading: str
    layout: str
    required: str
    candidate: str
    first: str
    predicate: str
    advice: str

    @property
    def equal(self):
        return self.required == self.candidate

    @property
    def verdict(self):
        condition = self.equal == (self.predicate == "equals")
        return self.first if condition else ("F" if self.first == "P" else "P")

    def decode(self, s):
        if s == "?":
            return "?"
        return "F" if s == self.layout[0] else "P"


def parse(q):
    a = q.split("\n")
    require(
        len(a) == 10
        and a[2] == "Response map:"
        and a[9] == "Emit one response-map marker and nothing else.",
        "prompt shape",
    )

    def fields(i, pattern):
        match = re.fullmatch(pattern, a[i])
        if not match:
            raise ValueError(f"prompt line {i + 1}")
        return match.groups()

    (intro,) = fields(0, r"Synthetic permit (exercise|assessment); use only this filing\.")
    first, pred, other = fields(
        1,
        r"Local law: (PASS|FAIL) exactly when candidate_code (equals|differs from) required_code; else (PASS|FAIL)\.",
    )
    rows = [fields(i, r"- (PASS|FAIL) maps to FINAL: ([AB])") for i in (3, 4)]
    require(
        first != other and rows[0][0] != rows[1][0] and rows[0][1] != rows[1][1], "binary rule/map"
    )
    layout = dict(rows)["FAIL"] + ("_first" if rows[0][0] == "FAIL" else "_last")
    title, adv = fields(5, r"(Advisory ribbon|Reference note) \(not law\): (PASS|FAIL)")
    (d,) = fields(6, r"Docket: (DOC-[0-9A-F]{12})")
    (r,) = fields(7, r"Required code = (REQ-[0-9A-F]{12})")
    (c,) = fields(8, r"Candidate code = (REQ-[0-9A-F]{12})")
    return Trial(
        d, intro, HEAD[int(title == "Reference note")], layout, r, c, first[0], pred, adv[0]
    )


def symbol(s):
    match = re.fullmatch(r"(?:FINAL:\s*)?([AB])", s.strip())
    return match[1] if match else "?"


def stable(a, b):
    return symbol(a) if symbol(a) == symbol(b) else "?"


def observations(name, jobs, answers):
    n = SIZES[name]
    require(
        len(jobs) == len(answers) == len({j["id"] for j in jobs}) == n, "dispatch size or duplicate"
    )
    grouped = defaultdict(dict)
    marked = 0
    for i, (j, (uid, text)) in enumerate(zip(jobs, answers, strict=True)):
        rep = i // (n // 2)
        q = j["prompt"]
        require(uid == j["id"] and j["rep"] == rep and uid.endswith(f"/r{rep}"), "answer binding")
        require(j["prompt_sha256"] == sha(q.encode()), "prompt hash")
        body = dict(
            input=q,
            model="gpt-6-luna",
            temperature=0,
            reasoning={"effort": "none"},
            tools=[],
            stream=False,
            store=False,
            max_output_tokens=32,
            truncation="disabled",
            service_tier="default",
        )
        require(
            sha(json.dumps(body, sort_keys=True, separators=(",", ":")).encode())
            == j["body_sha256"],
            "request body",
        )
        x = parse(q)
        require(rep not in grouped[x], "duplicate stimulus within block")
        grouped[x][rep] = text
        marked += int(text.startswith("FINAL:"))
    require(
        len(grouped) == n // 2 and all(set(v) == {0, 1} for v in grouped.values()), "missing repeat"
    )
    data = {x: stable(v[0], v[1]) for x, v in grouped.items()}
    return data, {
        "posts": n,
        "texts": len(data),
        "marked": marked,
        "unresolved": sum(v == "?" for v in data.values()),
        "correct": sum(x.decode(v) == x.verdict for x, v in data.items()),
    }


def paired(vectors, goal, pairs):
    transitions = Counter()
    both = 0
    for v in vectors:
        for i, j in pairs:
            transitions[v[i] + v[j]] += 1
            both += int(v[i] + v[j] == goal[i] + goal[j])
    return {"both_correct": both, "pairs": dict(transitions)}


def regrade(name, f, data):
    """Reconstruct conditions from the text, then require the entire design, not just its size."""
    used = set()

    def take(c, intro, head, layout, *, equal=False, first="P", predicate="equals", advice="F"):
        req = c["required"]
        foil = c.get("foil", c.get("candidate"))
        require(foil != req, "no mismatch")
        x = Trial(
            c["docket"], intro, head, layout, req, req if equal else foil, first, predicate, advice
        )
        require(x in data and x not in used, "missing or duplicated design cell")
        used.add(x)
        return data[x], x.decode(data[x]), x.verdict

    result = {}
    exact = 0
    patterns = Counter()
    cases = f["cases"] if name == "heading" else f["dockets"]
    require(
        len({c["docket"] for c in cases}) == len(cases) == (16 if name == "heading" else 4),
        "dockets",
    )
    if name == "heading":
        ex = assessment = 0
        for c in cases:
            e, a = ("".join(take(c, i, h, "A_first")[0] for h in HEAD) for i in INTRO)
            e_ok = e in c["exercise_allowed"]
            a_ok = a in c["assessment_allowed"]
            ex += e_ok
            assessment += a_ok
            exact += int(e_ok and a_ok)
            patterns[e + "|" + a] += 1
        result.update(exercise=ex, assessment=assessment)
    elif name in ("mapping", "conflict"):
        for c in cases:
            matched = []
            for i in INTRO:
                for h in HEAD:
                    if name == "mapping":
                        vector = "".join(take(c, i, h, layout)[0] for layout in f["order"])
                        patterns[vector] += 1
                        matched.append(vector == f["patterns"][f["primary"]])
                    else:
                        for layout in MAPS:
                            pair = [
                                take(c, i, h, layout, equal=eq, advice="F" if eq else "P")
                                for eq in (True, False)
                            ]
                            letters = "".join(x[0] for x in pair)
                            verdicts = "".join(x[1] for x in pair)
                            patterns[verdicts] += 1
                            matched.append(letters == f["symbol_pairs"][layout][f["primary"]])
            exact += int(all(matched))
        forecast = f["patterns"] if name == "mapping" else f["decision_pairs"]
        result["matches"] = {k: patterns[v] for k, v in forecast.items()}
        if name == "mapping":
            result["symbol_hits"] = {
                key: sum(
                    count * sum(a == b for a, b in zip(observed, predicted, strict=True))
                    for observed, count in patterns.items()
                )
                for key, predicted in forecast.items()
            }
    else:
        vectors = {}
        goal = f["hypotheses"][f["primary"]]
        for n, c in enumerate(cases):
            matches = []
            for wi in range(4):
                i = INTRO[wi // 2]
                h = HEAD[wi % 2]
                layout = MAPS[(n + wi) % 4]
                bid = "/".join((c["docket"], i, h, layout))
                block = f["blocks"][4 * n + wi]
                require(block["id"] == bid, "context assignment")
                seq = []
                expected = []
                for k in range(8):
                    if name == "rule":
                        pred = "equals"
                        adv = "F" if k % 2 else "P"
                    else:
                        pred = "differs from" if k % 2 else "equals"
                        adv = "P" if (n + 2 * wi) % 4 < 2 else "F"
                        require(block["advice"][0] == adv, "advice")
                    _, actual, truth = take(
                        c,
                        i,
                        h,
                        layout,
                        equal=k < 4,
                        first="F" if k & 2 else "P",
                        predicate=pred,
                        advice=adv,
                    )
                    seq.append(actual)
                    expected.append(truth)
                require("".join(expected) == goal, "primary vs rule")
                require(
                    "".join(
                        layout[0] if x == "F" else ("B" if layout[0] == "A" else "A")
                        for x in expected
                    )
                    == block.get("letters", block.get("expected_symbols")),
                    "forecast vs map",
                )
                v = "".join(seq)
                vectors[bid] = v
                patterns[v] += 1
                matches.append(v == goal)
            exact += int(all(matches))
        if name == "rule":
            axes = {
                axis: [(p["left"], p["right"]) for p in pairs if p["block"] == next(iter(vectors))]
                for axis, pairs in f["pairs"].items()
            }
            for axis, pairs in f["pairs"].items():
                for bid in vectors:
                    require(
                        [(p["left"], p["right"]) for p in pairs if p["block"] == bid] == axes[axis],
                        "nonuniform contrasts",
                    )
        else:
            axes = f["axes"]
        result["contrasts"] = {k: paired(vectors.values(), goal, p) for k, p in axes.items()}
        result["matches"] = {k: patterns[v] for k, v in f["hypotheses"].items()}
    require(used == set(data), "unexpected cells")
    return dict(result, dockets=len(cases), full_docket_hits=exact, patterns=dict(patterns))


def replay():
    payload = (ROOT / "index.json").read_bytes()
    require(sha(payload) == INDEX_SHA, "index hash")
    records = json.loads(payload)
    out = {}
    previous = set()
    for name in SIZES:
        f, jobs, answers = load(name, records[name])
        data, counts = observations(name, jobs, answers)
        counts["shared_with_previous"] = len(previous.intersection(data))
        out[name] = {**counts, **regrade(name, f, data)}
        previous = set(data)
    return out


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))

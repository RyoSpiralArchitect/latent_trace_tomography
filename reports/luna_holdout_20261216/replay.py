"""Regrade two fixed Luna archives. No provider, credentials or model packages."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = "9b37797637e1876efd3ce18ed320881e5a08d2073c32a2214a91f55975239b9d"
PREDICATES = ("is identical to", "is not identical to", "is distinct from", "is not distinct from")
TERM_PAIRS = (("KEL", "VUM"), ("ZIB", "NUF"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    require(sha(raw) == pin, f"hash: {path.name}")
    return raw


def load(name):
    meta = json.loads(read(ROOT / "evidence/index.json", INDEX))[name]
    folder = ROOT / "evidence" / name
    seal = json.loads(read(folder / "freeze.json", meta["seal_sha256"]))
    pins = seal["files_sha256"]
    read(folder / "protocol.md", pins["protocol.md"])
    forecast = json.loads(read(folder / "forecast.json", pins["forecast.json"]))
    jobs = json.loads(read(folder / "dispatch.json.gz", pins["dispatch.json"]))
    answers = json.loads(read(folder / "answers.json.gz", meta["answers_sha256"]))
    times = [forecast["locked_utc"], seal["sealed_utc"], meta["first_post"], meta["last_response"]]
    require(
        all(
            datetime.fromisoformat(x) < datetime.fromisoformat(y) for x, y in zip(times, times[1:])
        ),
        "chronology",
    )
    require(
        forecast["dispatch_sha256"] == pins["dispatch.json"] and meta["posts"] == 256, "dispatch"
    )
    require(forecast["model"] == meta["model"] == "gpt-6-luna", "model")
    if name == "equivalence":
        base = ROOT.parent / "luna_consistency_20261212"
        for file in ("next.md", "next.json"):
            read(base / file, pins[file])
        plan = json.loads((base / "next.json").read_bytes())
        for key in ("study", "hypotheses", "axes", "primary", "parent_seal"):
            require(plan[key] == forecast[key], "published plan")
    return forecast, jobs, answers


def symbol(text):
    m = re.fullmatch(r"(?:FINAL:\s*)?([AB])", text.strip())
    return m[1] if m else "?"


def observed(jobs, answers):
    require(len(jobs) == len(answers) == len({j["id"] for j in jobs}) == 256, "size or duplicate")
    pairs = defaultdict(list)
    for k, (job, (uid, text)) in enumerate(zip(jobs, answers, strict=True)):
        block, i = job["block"], job["position"]
        require(
            job["rep"] == k // 128 and uid == job["id"] == f"{block}/{i}/r{k // 128}",
            "answer binding",
        )
        require(sha(job["prompt"].encode()) == job["prompt_sha256"], "prompt")
        pairs[block, i].append((job["prompt"], text))
    require(len(pairs) == 128 and len({v[0][0] for v in pairs.values()}) == 128, "prompt grid")
    data = {}
    for key, pair in pairs.items():
        require(len(pair) == 2 and pair[0][0] == pair[1][0], "repeat binding")
        a, b = [symbol(text) for _, text in pair]
        data[key] = (pair[0][0].splitlines(), a if a == b else "?")
    return data, dict(
        posts=len(jobs),
        texts=len(data),
        unresolved=sum(x == "?" for _, x in data.values()),
        marked=sum(t.startswith("FINAL:") for _, t in answers),
        exact_repeats=sum(v[0][1] == v[1][1] for v in pairs.values()),
    )


def conditions(lines, glossary):
    """Derive the truth of each rule from the actual words, independent of the forecast."""
    equal = lines[-3].split()[-1] == lines[-2].split()[-1]
    if not glossary:
        pred = lines[1].split("candidate_code ")[1].split(" required_code")[0]
        require(pred in PREDICATES, "predicate")
        return {
            "rule": equal == (pred in (PREDICATES[0], PREDICATES[3])),
            "literal_differs": equal,
            "ignore_not": equal == ("identical" in pred),
            "not_only": equal != (" not " in pred),
        }
    term = lines[4].split("relation ")[1].split()[0]
    rows = [(line.split()[1], line.endswith(" identical.")) for line in lines[2:4]]
    left, right = next(pair for pair in TERM_PAIRS if term in pair)
    require(set(dict(rows)) == {left, right} and rows[0][1] != rows[1][1], "glossary")
    return {
        "binding": equal == dict(rows)[term],
        "first_row": equal == rows[0][1],
        "last_row": equal == rows[1][1],
        "always_equality": equal,
        "fixed_left_equal": equal == (term == left),
    }


def single_row(lines, index, use_intro=False):
    """Post hoc: read only one row, complement its truth for the other label."""
    row = lines[index].split()
    matches = row[1] == lines[4].split("relation ")[1].split()[0]
    equal = lines[-3].split()[-1] == lines[-2].split()[-1]
    holds = matches == (equal == (row[-1] == "identical."))
    if use_intro:
        return "B" if ("exercise" in lines[0]) == holds else "A"
    law = lines[4].split()
    verdict = law[2] if holds else law[-1][:-1]
    return next(s[-1] for s in lines[6:8] if s.split()[1] == verdict)


def regrade(name, forecast, jobs, answers):
    data, result = observed(jobs, answers)
    glossary = name == "glossary"
    width = 16 if glossary else 8
    primary = forecast["primary"]
    hypotheses = forecast["hypotheses"]
    axes = forecast["axes"]
    blocks = forecast["blocks"]
    require(
        len(blocks) * width == 128
        and {(b["id"], i) for b in blocks for i in range(width)} == set(data),
        "blocks",
    )
    matches = {k: dict(cells=0, blocks=0) for k in hypotheses}
    contrasts = {k: dict(correct_pairs=0, changed=0, same=0, unresolved=0) for k in axes}
    dockets = defaultdict(list)
    alternatives = Counter()
    for block in blocks:
        bid = block["id"]
        observed_letters = ""
        expected = {k: "" for k in hypotheses}
        for i in range(width):
            lines, answer = data[bid, i]
            require(lines[-4] == "Docket: " + block["docket"], "docket")
            table = {s.split()[1]: s[-1] for s in lines[-7:-5]}
            require(set(table) == {"PASS", "FAIL"} and set(table.values()) == set("AB"), "map")
            law = lines[4 if glossary else 1].split()
            first, second = law[2], law[-1][:-1]
            require({first, second} == set(table) and first[0] == block["first"], "verdict order")
            truths = conditions(lines, glossary)
            require(set(truths) == set(hypotheses), "policies")
            for key, truth in truths.items():
                alphabet = "TF" if glossary else "PF"
                require(hypotheses[key][i] == alphabet[0 if truth else 1], "forecast vs prompt")
                expected[key] += table[first if truth else second]
            if glossary:
                for key, row, intro in (
                    ("first_complement", 2, False),
                    ("last_complement", 3, False),
                    ("first_complement_and_intro", 2, True),
                ):
                    alternatives[key] += int(single_row(lines, row, intro) == answer)
            observed_letters += answer
        target = expected[primary]
        require(target == block["letters"], "forecast letters")
        dockets[block["docket"]].append(target == observed_letters)
        for key, pred in expected.items():
            matches[key]["cells"] += sum(
                a == b for a, b in zip(observed_letters, pred, strict=True)
            )
            matches[key]["blocks"] += int(observed_letters == pred)
        for axis, pairs in axes.items():
            require(
                sorted(i for pair in pairs for i in pair) == list(range(width)), "pair coverage"
            )
            score = contrasts[axis]
            for i, j in pairs:
                a, b = observed_letters[i], observed_letters[j]
                score["unresolved" if "?" in (a, b) else "changed" if a != b else "same"] += 1
                score["correct_pairs"] += int((a, b) == (target[i], target[j]))
    require(
        len(dockets) == 4 and all(len(v) * width == 32 for v in dockets.values()), "docket grid"
    )
    result.update(
        dockets=4,
        exact_dockets=sum(map(all, dockets.values())),
        blocks=len(blocks),
        prospective=matches,
        contrasts=contrasts,
        post_hoc_cells=dict(alternatives),
    )
    return result


def replay():
    return {name: regrade(name, *load(name)) for name in ("equivalence", "glossary")}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))

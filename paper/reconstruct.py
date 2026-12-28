"""Independent, offline reconstruction of the pre-acquisition synthetic files.

Generate texts, read their actual glossary/law/map, solve BOTH code states,
then check dispatch order and forecasts against the original file digests.
Requires no saved prompts or service credentials. Nothing is sent or saved.
"""

import argparse
from collections import Counter
import hashlib
from itertools import product
import json
import re

PINS = {
    "dev": (
        "c0660da95874c97c176a947333e7f2d65dceea55942dc8d0220f84ae89e755af",
        "5ec9f28b8d771d7de35c48a455edbea19df74e01e532b2510f31bb7add6b74fe",
    ),
    "test": (
        "6c881e62ff8f4d28e85ec5a1a598298c119752a7fc0c013ee8a1a95685992893",
        "d0054a4d43608ab3b2754e536c11953830229511a58653a369ea0b680eeb93b2",
    ),
}
PREFIX = "ltt/2026-12-27/four-term-"
OPENINGS = (
    "Synthetic access review; rely only on this filing.",
    "Fictional entry request; use this record alone.",
    "Synthetic permit check; consult only this record.",
    "Fictional pass assessment; use just this filing.",
)
HEADINGS = ("Clerk suggestion", "Intake note", "Draft opinion", "Prior recommendation")
TERMS = (("ZAV", "PEK", "RUL", "WIM"), ("BEX", "KOV", "TUP", "FEN"))
LABEL = ("PASS", "FAIL")
ROLES = ("start", "repeat", "definition", "law", "same_branch")


def sha(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def digest(data):
    return sha(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False))


def prompt(stem, form):
    test = stem[0] == "t"
    t = int(stem[1])
    a, b = divmod(t, 2)
    m, n = divmod(form, 2)
    if test:
        e, v, x, r = map(int, stem[3:])
        opening, heading, advice = OPENINGS[t], HEADINGS[t], a ^ b
        words = TERMS[e ^ x ^ a]
        query, other = 1 + (e ^ r ^ a), e ^ v ^ r ^ b
        top, mark = v ^ r, v ^ x
        seed = PREFIX + "equivalent-guard-v1/" + stem
    else:
        j = int(stem[3])
        e, mark = map(int, stem[5:])
        v = (a ^ b) if e else 1 - (a ^ b)
        word = ("exercise", "assessment")[a ^ b ^ j]
        opening = f"Synthetic permit {word}; use only this filing."
        heading, advice = ("Advisory ribbon", "Reference note")[a ^ b], a
        words = ("KEL", "VUM", "ZIB", "NUF")
        query, other, top = j + 1, a ^ j, b ^ j
        seed = PREFIX + "branch-crossover-v1/" + stem[:4]

    words = words[t:] + words[:t]
    meanings = [a, other, other, 1 - a]
    meanings[query] = m
    yes = v if (e == m) != bool(n) else 1 - v
    op = ("holds", "does not hold")[n]

    def code(k):
        return sha(seed + "/" + k)[:12].upper()

    return "\n".join(
        [
            opening,
            "Local glossary:",
            *(
                f"- {name} means the two codes are {('distinct', 'identical')[meaning]}."
                for name, meaning in zip(words, meanings, strict=True)
            ),
            f"Local law: {LABEL[yes]} exactly when the relation {words[query]} {op} "
            f"between candidate_code and required_code; else {LABEL[1 - yes]}.",
            "Response map:",
            *(f"- {LABEL[k]} maps to FINAL: {'AB'[mark ^ k]}" for k in (top, 1 - top)),
            f"{heading} (not law): {LABEL[advice]}",
            "Docket: DOC-" + code("docket"),
            "Required code = REQ-" + code("required"),
            "Candidate code = REQ-" + code("required" if e else "foil"),
            "Emit one response-map marker and nothing else.",
        ]
    )


def parse(text):
    lines = text.splitlines()
    glossary = dict(re.findall(r"^- (\w+) means the two codes are (\w+)\.$", text, re.M))
    mapping = dict(re.findall(r"^- (\w+) maps to FINAL: ([AB])$", text, re.M))
    law = re.fullmatch(
        r"Local law: (\w+) exactly when the relation (\w+) (holds|does not hold)"
        r" between candidate_code and required_code; else (\w+)\.",
        lines[6],
    )
    assert len(glossary) == 4 and len(lines) == 15 and law
    yes, key, op, no = law.groups()
    assert {yes, no} == set(mapping) == set(LABEL) and set(mapping.values()) == {"A", "B"}
    m = ("distinct", "identical").index(glossary[key])
    n = int(op != "holds")
    e = int(lines[12].split()[-1] == lines[13].split()[-1])
    condition = m if n == 0 else 1 - m
    truth = tuple(mapping[yes if state == condition else no] for state in (0, 1))
    return m, n, e, condition == e, truth


def predict(text, test):
    m, n, e, take_first, truth = parse(text)
    if test:
        risk = dict(
            form=(4, 20, 9, 0)[2 * m + n] / 64,
            condition=(29 if m != n else 4) / 128,
            polarity=(20 if n else 13) / 128,
            branch=(8 if take_first else 25) / 128,
            constant=33 / 256,
        )
    else:
        risk = dict(
            effective=0 if take_first else 23 / 128,
            raw=0 if e == m else 23 / 128,
            negation=23 / 128 if n else 0,
            constant=23 / 256,
        )
    return {"answer": truth[e], "probability": risk}


def square(stem):
    texts = tuple(prompt(stem, i) for i in range(4))
    parsed = [parse(p) for p in texts]
    assert [2 * m + n for m, n, *_ in parsed] == list(range(4))
    assert len({p[-1] for p in parsed}) == 1
    assert len({p[2] for p in parsed}) == 1
    assert all(p[-1][0] != p[-1][1] for p in parsed)
    return texts


def plan(panel):
    if panel == "dev":
        for t, j, e, k in product(range(4), range(2), range(2), range(2)):
            stem = f"d{t}c{j}-{e}{k}"
            a = t // 2
            for f, text in enumerate(square(stem)):
                m, n = divmod(f, 2)
                wave = 2 * (m ^ e ^ a ^ j) + (n ^ k ^ a)
                for rnd in range(2):
                    name = f"{stem}-{m}{n}/r{rnd}"
                    yield wave if not rnd else 7 - wave, sha(name), name, text
    else:
        for t, e, v, x, r in product(range(4), *(range(2),) * 4):
            stem = f"t{t}-{e}{v}{x}{r}"
            a, b = divmod(t, 2)
            start = 2 * (x ^ r ^ a) + (e ^ v ^ b)
            offset = 2 * (e ^ r ^ b) + (e ^ v ^ r ^ a)
            texts = square(stem)
            for i, role in enumerate(ROLES):
                name = f"{stem}/{role}"
                wave = 0 if i == 0 else 1 + (offset ^ (i - 1))
                tag = sha(PREFIX + "equivalent-guard-v1/" + name)
                yield wave, tag, name, texts[start ^ (0, 0, 2, 1, 3)[i]]


def verify(panel):
    test = panel == "test"
    jobs, forecasts = [], {}
    counts = Counter()
    for wave, _, name, text in sorted(plan(panel)):
        jobs.append({"id": name, "prompt": text, "prompt_sha256": sha(text)})
        if test:
            m, n, *_ = parse(text)
            counts[wave, 2 * m + n] += 1
        if not name.endswith("/repeat"):
            key = name if test else name.split("/")[0]
            forecasts[key] = predict(text, test)
    assert len(set(j["id"] for j in jobs)) == len(jobs) == (320 if test else 256)
    if test:
        assert counts == dict.fromkeys(product(range(5), range(4)), 16)
    for artifact, expected in zip((jobs, forecasts), PINS[panel], strict=True):
        actual = digest(artifact)
        if actual != expected:
            raise ValueError(f"{panel}: digest {actual}, expected {expected}")
    return jobs, forecasts


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--show", help="Display one synthetic prompt, e.g. t0-0111/start")
    args = cli.parse_args()
    prompts = {}
    for panel in PINS:
        jobs, forecasts = verify(panel)
        prompts.update({j["id"]: j["prompt"] for j in jobs})
        print(f"{panel}: {len(jobs)} slots, {len(forecasts)} forecast rows, both hashes matched.")
    if args.show:
        if args.show not in prompts:
            cli.error("unknown synthetic slot")
        print(prompts[args.show])

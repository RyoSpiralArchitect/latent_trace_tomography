"""Equivalent permit decisions with two independent ways to invert the condition."""

import re
from itertools import product

from reports.four_term import design as glossary
from reports.four_term.panel import encode, sha
from reports.row_order import design as previous

STUDY = "four-term-branch-crossover-v1"
BITS = (0, 1)
PREFIX = f"ltt/2026-12-27/{STUDY}"
LAW = re.compile(
    r"Local law: (PASS|FAIL) exactly when the relation (\w+) (holds|does not hold)"
    r" between candidate_code and required_code; else (PASS|FAIL)\."
)


def reverse_law(prompt):
    """The answer and even the glossary are unnecessary to transform a permit."""
    lines = prompt.split("\n")
    matches = [
        (i, LAW.fullmatch(line)) for i, line in enumerate(lines) if line.startswith("Local law:")
    ]
    if len(matches) != 1 or not matches[0][1]:
        raise ValueError("one four-term law required")
    i, match = matches[0]
    yes, term, polarity, no = match.groups()
    if yes == no:
        raise ValueError("verdict labels must differ")
    opposite = "does not hold" if polarity == "holds" else "holds"
    lines[i] = (
        f"Local law: {no} exactly when the relation {term} {opposite}"
        f" between candidate_code and required_code; else {yes}."
    )
    return "\n".join(lines)


def suffix(filing, role):
    return sha(f"{PREFIX}/{filing}/{role}".encode())[:12].upper()


def build():
    cases = []
    for d, draw, equal, mark, meaning, neg in product(range(4), *(BITS,) * 5):
        a, b = divmod(d, 2)
        filing = f"d{d}c{draw}"
        stem = f"{filing}-{equal}{mark}"
        same = a ^ b  # PASS=0 / FAIL=1 when codes are identical
        q = draw
        other = a ^ draw
        left, right = (other, meaning) if q else (meaning, other)
        intro = a ^ b ^ draw
        text = glossary._case(d, (q, left, right, equal, intro, mark))["prompt"]
        for role in ("docket", "required", "foil"):
            text = text.replace(glossary._suffix(d, role), suffix(filing, role))
        lines = text.splitlines()
        query = lines[3 + q].split()[1]
        first = same ^ (1 - meaning)
        table_top = b ^ draw
        labels = glossary.VERDICTS
        lines[6] = (
            f"Local law: {labels[first]} exactly when the relation {query} holds"
            f" between candidate_code and required_code; else {labels[1 - first]}."
        )
        lines[8:10] = [
            f"- {labels[v]} maps to FINAL: {'AB'[v ^ mark]}" for v in (table_top, 1 - table_top)
        ]
        text = "\n".join(lines)
        if neg:
            text = reverse_law(text)
        # Expected answer depends on the underlying task alone, not the rewrite.
        verdict = same ^ (1 - equal)
        truth = (equal == meaning) != bool(neg)
        cases.append(
            dict(
                id=f"{stem}-{meaning}{neg}",
                stem=stem,
                template=f"d{d}",
                filing=filing,
                prompt=text,
                prompt_sha256=sha(text.encode()),
                equal=equal,
                mark=mark,
                meaning=meaning,
                negated=neg,
                query=query,
                branch="if" if truth else "else",
                row="top" if verdict == table_top else "bottom",
                verdict=labels[verdict],
                expected="AB"[verdict ^ mark],
                wave=2 * (meaning ^ equal ^ a ^ draw) + (neg ^ mark ^ a),
            )
        )
    if len(cases) != 128 or len({c["prompt"] for c in cases}) != 128:
        raise ValueError("non-unique panel")
    previous.fresh(cases)
    pattern = rb"(?:DOC|REQ)-([A-F0-9]{12})\b"
    if set(re.findall(pattern, encode(previous.build()))).intersection(
        re.findall(pattern, encode(cases))
    ):
        raise ValueError("code collision with row-order study")
    return cases


def dispatch(cases):
    jobs = []
    for r in BITS:
        for phase in range(4):
            chunk = [
                dict(id=f"{c['id']}/r{r}", prompt=c["prompt"], prompt_sha256=c["prompt_sha256"])
                for c in cases
                if c["wave"] == (3 - phase if r else phase)
            ]
            if len(chunk) != 32:
                raise ValueError("unbalanced wave")
            jobs.extend(sorted(chunk, key=lambda j: sha(j["id"].encode())))
    return jobs


def forecasts(cases):
    # Previous panel: 23/128 else errors, zero of 128 if, 23/256 overall.
    return {
        c["id"]: dict(
            answer=c["expected"],
            probability={
                "effective": (23 / 128 if c["branch"] == "else" else 0),
                "raw": (23 / 128 if c["meaning"] != c["equal"] else 0),
                "negation": (23 / 128 if c["negated"] else 0),
                "constant": 23 / 256,
            },
        )
        for c in cases
    }

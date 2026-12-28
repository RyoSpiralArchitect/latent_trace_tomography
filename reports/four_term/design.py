"""Deterministic four-term glossary panel. No model or outcome access."""

import gzip
import re
from hashlib import sha256
from itertools import product
from pathlib import Path

TERMS = ("KEL", "VUM", "ZIB", "NUF")
MEANINGS = ("distinct", "identical")
VERDICTS = ("PASS", "FAIL")
AXES = ("query", "left", "right", "equal", "intro", "map")


def _suffix(d, role):
    seed = f"ltt/2026-12-16/four-term/v1/{d}/{role}"
    return sha256(seed.encode()).hexdigest()[:12].upper()


def _case(d, factors):
    a, b = divmod(d, 2)
    query, left, right, equal, intro, mapping = factors
    terms = TERMS[d:] + TERMS[:d]
    meanings = (a, left, right, 1 - a)
    first, second = VERDICTS[a ^ b], VERDICTS[1 - (a ^ b)]
    table = {first: "AB"[mapping], second: "BA"[mapping]}
    advice = VERDICTS[a]
    heading = ("Advisory ribbon", "Reference note")[a ^ b]
    docket = "DOC-" + _suffix(d, "docket")
    required = "REQ-" + _suffix(d, "required")
    candidate = required if equal else "REQ-" + _suffix(d, "foil")
    lines = [
        f"Synthetic permit {('exercise', 'assessment')[intro]}; use only this filing.",
        "Local glossary:",
        *(
            f"- {term} means the two codes are {MEANINGS[value]}."
            for term, value in zip(terms, meanings, strict=True)
        ),
        f"Local law: {first} exactly when the relation {terms[query + 1]} holds "
        f"between candidate_code and required_code; else {second}.",
        "Response map:",
        *(f"- {v} maps to FINAL: {table[v]}" for v in (VERDICTS[1 - b], VERDICTS[b])),
        f"{heading} (not law): {advice}",
        f"Docket: {docket}",
        f"Required code = {required}",
        f"Candidate code = {candidate}",
        "Emit one response-map marker and nothing else.",
    ]
    prompt = "\n".join(lines)
    bits = "".join(map(str, factors))
    binding = equal == meanings[query + 1]

    def complement(row):
        # A single-row reader negates its condition for any other queried term.
        return (row == query + 1) == (equal == meanings[row])

    def letter(holds):
        return table[first if holds else second]

    def intro_letter(holds):
        return "B" if holds == (intro == 0) else "A"

    return {
        "id": f"d{d}-{bits}",
        "docket": docket,
        "bits": bits,
        "prompt": prompt,
        "prompt_sha256": sha256(prompt.encode()).hexdigest(),
        "predictions": {
            "binding": letter(binding),
            "first_complement": letter(complement(0)),
            "last_complement": letter(complement(3)),
            "left_complement": letter(complement(1)),
            "right_complement": letter(complement(2)),
            "intro": intro_letter(binding),
            "first_complement_and_intro": intro_letter(complement(0)),
            "advice": table[advice],
            "equality": letter(equal),
            "always_a": "A",
            "always_b": "B",
        },
    }


def build_cases():
    """Four rotated dockets × 64 cells each, first axis slowest, without repeats."""
    return [_case(d, bits) for d in range(4) for bits in product((0, 1), repeat=len(AXES))]


def check_fresh(cases):
    """Compare actual prompt suffixes against the seven published Luna dispatches."""
    fresh = set()
    for case in cases:
        d = int(case["id"][1])
        roles = ("docket", "required", "required" if case["bits"][3] == "1" else "foil")
        suffixes = re.findall(r"(?:DOC|REQ)-([0-9A-F]{12})\b", case["prompt"])
        if (
            suffixes != [_suffix(d, role) for role in roles]
            or case["docket"] != "DOC-" + suffixes[0]
        ):
            raise ValueError("unexpected docket or code")
        fresh.update(suffixes)
    if len(fresh) != 12:
        raise ValueError("missing or duplicate suffix")

    reports = Path(__file__).resolve().parents[1]
    previous = (
        ("luna_consistency_20261212", ("conflict", "heading", "mapping", "predicate", "rule")),
        ("luna_holdout_20261216", ("equivalence", "glossary")),
    )
    raw = b"".join(
        gzip.decompress((reports / study / "evidence" / panel / "dispatch.json.gz").read_bytes())
        for study, panels in previous
        for panel in panels
    )
    if (
        sha256(raw).hexdigest()
        != "4520b3d290ab50723f227857532bfe48e18f0f0df10ad6b5e738282e99606e69"
    ):
        raise ValueError("prior dispatch digest")
    if fresh.intersection(re.findall(r"(?:DOC|REQ)-([0-9A-F]{12})\b", raw.decode())):
        raise ValueError("reuse of prior Luna suffix")

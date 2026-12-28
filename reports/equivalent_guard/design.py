"""A prospective transfer panel. One genuine starting point per filing, four probes."""

from itertools import product
from pathlib import Path
import gzip
import re
from reports.four_term.panel import encode, sha
from reports.four_term import design as four
from reports.row_order import design as order
from reports.branch_crossover import design as branch
from . import guard

STUDY = "four-term-equivalent-guard-v1"
PREFIX = "ltt/2026-12-27/" + STUDY
WORDS = (("ZAV", "PEK", "RUL", "WIM"), ("BEX", "KOV", "TUP", "FEN"))
OPENINGS = (
    "Synthetic access review; rely only on this filing.",
    "Fictional entry request; use this record alone.",
    "Synthetic permit check; consult only this record.",
    "Fictional pass assessment; use just this filing.",
)
HEADINGS = ("Clerk suggestion", "Intake note", "Draft opinion", "Prior recommendation")
LABELS = ("PASS", "FAIL")
ROLES = ("start", "repeat", "definition", "law", "same_branch")
FORMS = ("00", "01", "10", "11")
RISKS = {"00": 4, "01": 20, "10": 9, "11": 0}


def code(stem, role):
    return sha(f"{PREFIX}/{stem}/{role}".encode())[:12].upper()


def seed(template, equal, verdict, answer, row):
    """The four within-template bits are independent. XORs balance the starting form."""
    a, b = divmod(template, 2)
    stem = f"t{template}-{equal}{verdict}{answer}{row}"
    meaning = answer ^ row ^ a
    negated = equal ^ verdict ^ b
    lexicon = equal ^ answer ^ a
    query = 1 + (equal ^ row ^ a)
    other = equal ^ verdict ^ row ^ b
    terms = WORDS[lexicon]
    terms = terms[template:] + terms[:template]
    meanings = [a, other, other, 1 - a]
    meanings[query] = meaning
    term = terms[query]
    mark = verdict ^ answer
    top = verdict ^ row
    # Invert verdicts if the sampled code relation will select else.
    first = verdict ^ equal ^ meaning ^ negated
    pol = ("holds", "does not hold")[negated]
    lines = [
        OPENINGS[template],
        "Local glossary:",
        *(
            f"- {t} means the two codes are {('distinct', 'identical')[s]}."
            for t, s in zip(terms, meanings, strict=True)
        ),
        f"Local law: {LABELS[first]} exactly when the relation {term} {pol} between candidate_code and required_code; else {LABELS[1 - first]}.",
        "Response map:",
        *(f"- {LABELS[k]} maps to FINAL: {'AB'[k ^ mark]}" for k in (top, 1 - top)),
        f"{HEADINGS[template]} (not law): {LABELS[a ^ b]}",
        "Docket: DOC-" + code(stem, "docket"),
        "Required code = REQ-" + code(stem, "required"),
        "Candidate code = REQ-" + code(stem, "required" if equal else "foil"),
        "Emit one response-map marker and nothing else.",
    ]
    prompt = "\n".join(lines)
    offset = 2 * (equal ^ row ^ b) + (equal ^ verdict ^ row ^ a)
    out = []
    for role in ROLES:
        text = prompt if role == "start" else guard.alternate(prompt, role)
        m = meaning ^ int(role in ("definition", "same_branch"))
        n = negated ^ int(role in ("law", "same_branch"))
        wave = 0 if role == "start" else 1 + (offset ^ (ROLES.index(role) - 1))
        out.append(
            dict(
                id=stem + "/" + role,
                stem=stem,
                template=f"t{template}",
                lexicon=lexicon,
                role=role,
                wave=wave,
                form=f"{m}{n}",
                equal=equal,
                query=query,
                term=term,
                expected="AB"[answer],
                row=("top", "bottom")[row],
                verdict=LABELS[verdict],
                branch="else" if equal ^ m ^ n else "if",
                prompt=text,
                prompt_sha256=sha(text.encode()),
            )
        )
    return out


def build():
    return [c for bits in product(range(4), *(range(2),) * 4) for c in seed(*bits)]


def fresh(cases):
    codes = rb"(?:DOC|REQ)-([A-F0-9]{12})\b"
    paths = sorted(
        Path(four.__file__).resolve().parents[1].glob("luna_*/evidence/*/dispatch.json.gz")
    )
    if len(paths) != 7:
        raise ValueError("review prior dispatches")
    history = [gzip.decompress(p.read_bytes()) for p in paths]
    history.extend(encode(panel) for panel in [four.build_cases(), order.build(), branch.build()])
    used = b"\n".join(history)
    active = set(re.findall(codes, encode(cases)))
    if len(active) != 160 or active.intersection(re.findall(codes, used)):
        raise ValueError("old code or code collision")
    for group in WORDS:
        if any(t.encode() in used for t in group):
            raise ValueError("term collision")
    return sha(used)


def dispatch(cases):
    return [
        dict(id=c["id"], prompt=c["prompt"], prompt_sha256=c["prompt_sha256"])
        for c in sorted(cases, key=lambda c: (c["wave"], sha((PREFIX + "/" + c["id"]).encode())))
    ]


def forecasts(cases):
    out = {}
    for c in cases:
        if c["role"] == "repeat":
            continue
        f = c["form"]
        out[c["id"]] = dict(
            answer=c["expected"],
            probability=dict(
                form=RISKS[f] / 64,
                condition=(29 if f[0] != f[1] else 4) / 128,
                polarity=(20 if f[1] == "1" else 13) / 128,
                branch=(25 if c["branch"] == "else" else 8) / 128,
                constant=33 / 256,
            ),
        )
    return out

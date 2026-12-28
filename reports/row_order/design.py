"""Cross the order of the response-map rows inside every four-term item."""

import gzip
import re
from itertools import product
from pathlib import Path

from reports.four_term import design as old
from reports.four_term.panel import encode, plan, sha

STUDY = "four-term-row-order-v1"
ORDERS = ("aligned", "reversed")
ROUNDS = (0, 1)
PREFIX = "ltt/2026-12-27/" + STUDY


def suffix(filing, role):
    return sha(f"{PREFIX}/{filing}/{role}".encode())[:12].upper()


def fresh(cases):
    codes = set(re.findall(rb"(?:DOC|REQ)-([A-F0-9]{12})\b", encode(cases)))
    used = set(re.findall(rb"(?:DOC|REQ)-([A-F0-9]{12})\b", encode(plan())))
    for path in Path(old.__file__).resolve().parents[1].glob("luna_*/evidence/*/dispatch.json.gz"):
        used.update(
            re.findall(rb"(?:DOC|REQ)-([A-F0-9]{12})\b", gzip.decompress(path.read_bytes()))
        )
    if len(codes) != 24 or codes & used:
        raise ValueError("non-fresh code")


def layout(prompt, order):
    """No answer, code comparison or predicate evaluation needed for this policy."""
    lines = prompt.split("\n")
    first = lines[6].split()[2]
    rows = {line.split()[1]: line for line in lines[8:10]}
    if order not in ORDERS or set(rows) != {"PASS", "FAIL"} or first not in rows:
        raise ValueError("invalid response map")
    other = "FAIL" if first == "PASS" else "PASS"
    keys = (first, other) if order == "aligned" else (other, first)
    lines[8:10] = [rows[k] for k in keys]
    return "\n".join(lines)


def build():
    cases = []
    for d, draw, meaning, equal, mark in product(range(4), *(ROUNDS,) * 4):
        # Same glossary across the code-match pair; nuisance factors are NOT estimands.
        a, b = divmod(d, 2)
        q = draw ^ meaning ^ mark
        intro = draw ^ mark ^ b
        other = draw ^ meaning ^ a
        left, right = (other, meaning) if q else (meaning, other)
        item = old._case(d, (q, left, right, equal, intro, mark))
        filing = f"d{d}c{draw}"
        text = item["prompt"]
        for role in ("docket", "required", "foil"):
            text = text.replace(old._suffix(d, role), suffix(filing, role))
        stem = f"{filing}-{meaning}{equal}{mark}"
        for order in ORDERS:
            prompt = layout(text, order)
            truth = equal == meaning
            top = truth == (order == "aligned")
            cases.append(
                dict(
                    id=f"{stem}-{order}",
                    stem=stem,
                    filing=filing,
                    template=f"d{d}",
                    prompt=prompt,
                    prompt_sha256=sha(prompt.encode()),
                    branch="if" if truth else "else",
                    order=order,
                    row="top" if top else "bottom",
                    expected=item["predictions"]["binding"],
                    verdict=old.VERDICTS[a ^ b ^ int(not truth)],
                    original=(text == prompt),
                    meaning=meaning,
                    equal=equal,
                    mark=mark,
                    query=q,
                    intro=intro,
                    other=other,
                )
            )
    if len(cases) != 128 or len({c["prompt"] for c in cases}) != 128:
        raise ValueError("invalid design")
    fresh(cases)
    return cases


def dispatch(cases):
    jobs = []
    for r, half in product(ROUNDS, repeat=2):
        chunk = []
        for c in cases:
            # Flip which order is seen first on round 2. Balance within filing x branch.
            first = c["mark"] ^ c["meaning"] ^ int(c["filing"][-1])
            if c["order"] == ORDERS[first ^ r ^ half]:
                chunk.append(
                    {**{k: c[k] for k in ("prompt", "prompt_sha256")}, "id": f"{c['id']}/r{r}"}
                )
        if len(chunk) != 64:
            raise ValueError("unbalanced phase")
        jobs.extend(sorted(chunk, key=lambda j: sha(j["id"].encode())))
    return jobs


def forecasts(cases):
    # Old observed counts, each out of 128 calls, not fitted on the new panel.
    rates = {"else/top": 33, "else/bottom": 2, "if/top": 1, "if/bottom": 1}
    out = {}
    for c in cases:
        otherwise = c["branch"] == "else"
        former = c["template"] in {"d0", "d1"}
        out[c["id"]] = dict(
            answer=c["expected"],
            row_flag=otherwise and c["row"] == "top",
            template_flag=otherwise and former,
            error_probability={
                "row": rates[c["branch"] + "/" + c["row"]] / 128,
                "template": rates[c["branch"] + ("/top" if otherwise == former else "/bottom")]
                / 128,
                "branch": (35 if otherwise else 2) / 256,
                "constant": 37 / 512,
            },
        )
    if any(sum(r[k] for r in out.values()) != 32 for k in ("row_flag", "template_flag")):
        raise ValueError("unequal review budget")
    return out

"""Equivalent rewrites of the synthetic two-code format. No model or task solver."""

import re

LAW = re.compile(
    r"Local law: (PASS|FAIL) exactly when the relation ([A-Z]{3}) (holds|does not hold)"
    r" between candidate_code and required_code; else (PASS|FAIL)\."
)
ENTRY = re.compile(r"- ([A-Z]{3}) means the two codes are (distinct|identical)\.")
MODES = ("repeat", "definition", "same_branch", "law")


def parse(prompt):
    """Read only the glossary and the shape of the law, never the two codes."""
    lines = prompt.split("\n")
    if (
        len(lines) != 15
        or lines[1] != "Local glossary:"
        or sum(s.startswith("Local law:") for s in lines) != 1
    ):
        raise ValueError("one 15-line synthetic filing required")
    entries = [ENTRY.fullmatch(s) for s in lines[2:6]]
    law = LAW.fullmatch(lines[6])
    if not all(entries) or len({e[1] for e in entries}) != 4 or not law or law[1] == law[4]:
        raise ValueError("ambiguous glossary or verdicts")
    yes, name, pol, no = law.groups()
    found = [(i, e[2]) for i, e in enumerate(entries, 2) if e[1] == name]
    if len(found) != 1:
        raise ValueError("unbound query")
    i, meaning = found[0]
    return lines, i, yes, name, pol, no, meaning


def inequality(prompt):
    """Does the *written condition* mean different? Not whether it is true."""
    _, _, _, _, pol, _, meaning = parse(prompt)
    return (meaning == "distinct") == (pol == "holds")


def alternate(prompt, mode):
    if mode not in MODES:
        raise ValueError("unknown probe")
    lines, i, yes, name, pol, no, meaning = parse(prompt)
    if mode in ("definition", "same_branch"):
        other = "identical" if meaning == "distinct" else "distinct"
        lines[i] = f"- {name} means the two codes are {other}."
    if mode in ("law", "same_branch"):
        pol = "holds" if pol == "does not hold" else "does not hold"
    if mode in ("law", "definition"):
        yes, no = no, yes
    lines[6] = (
        f"Local law: {yes} exactly when the relation {name} {pol} between candidate_code and required_code; else {no}."
    )
    return "\n".join(lines)


def marker(text):
    if not isinstance(text, str):
        return None
    match = re.fullmatch(r"(?:FINAL:\s*)?([AB])", text.strip())
    return match[1] if match else None


def decide(original, definition, confirmation=None):
    """Pairs are (prompt, text). Never substitute the other answer for the first."""
    p, t = original
    q, u = definition
    if alternate(p, "definition") != q:
        raise ValueError("unmatched definition probe")
    first, second = marker(t), marker(u)
    if not first or not second:
        return None, "invalid"
    if first == second:
        return first, "agreed"
    if not inequality(p):
        return None, "hold_equality"
    if confirmation is None:
        return None, "needs_confirmation"
    z, w = confirmation
    if alternate(p, "same_branch") != z:
        raise ValueError("unmatched confirmation")
    third = marker(w)
    if not third:
        return None, "invalid"
    if third == first:
        return first, "released"
    return None, "hold_unconfirmed"

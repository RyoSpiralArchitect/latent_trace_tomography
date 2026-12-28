"""Label-free check for the two-row A/B *synthetic permit* format, not a correctness oracle."""

import re

from reports.four_term.audit import _symbol

_HEADER = "Response map:"
_ENTRY = re.compile(r"- (PASS|FAIL) maps to FINAL: ([AB])")


def alternate(prompt):
    """Swap exactly two intact mapping lines; leave every other byte alone."""
    lines = prompt.split("\n")
    if lines.count(_HEADER) != 1:
        raise ValueError("expected exactly one response map")
    index = lines.index(_HEADER) + 1
    rows = [_ENTRY.fullmatch(s) for s in lines[index : index + 2]]
    if (
        len(rows) != 2
        or not all(rows)
        or {r[1] for r in rows} != {"PASS", "FAIL"}
        or {r[2] for r in rows} != {"A", "B"}
        or sum(" maps to FINAL:" in line for line in lines) != 2
    ):
        raise ValueError("expected a bijective PASS/FAIL to A/B map")
    lines[index : index + 2] = lines[index : index + 2][::-1]
    return "\n".join(lines)


def decide(first_prompt, first_text, second_prompt, second_text):
    """Return a marker only on agreement. No label, reference answer or task solver."""
    if second_prompt != alternate(first_prompt):
        raise ValueError("the second prompt must only exchange the two map rows")
    symbols = [_symbol(first_text), _symbol(second_text)]
    if None in symbols:
        return {"decision": None, "status": "missing_or_invalid"}
    if symbols[0] != symbols[1]:
        return {"decision": None, "status": "disagree"}
    return {"decision": symbols[0], "status": "agree"}

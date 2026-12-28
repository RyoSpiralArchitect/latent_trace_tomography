"""Proposed paired crossover. Dry design and marker-only prediction, not a live runner.

Positions 0,1,2,3 mean D+,D-,I+,I-. Vocabularies 0,1 correspond to
distinct/identical and different/the same. The caller must sequester keys,
other vocabularies and both targets until all forecasts are committed.
"""

from collections import Counter
from itertools import product


def schedule():
    for t, equal, verdict, symbol, row in product(range(4), *(range(2),) * 4):
        case = (t, equal, verdict, symbol, row)
        a, b = divmod(t, 2)
        positive = equal ^ verdict ^ a
        negative = equal ^ symbol ^ b
        first_vocab = equal ^ row ^ a ^ b
        order = [2 * positive, 2 - 2 * positive, 1 + 2 * negative, 3 - 2 * negative]
        for block, form in enumerate(order):
            for slot in (0, 1):
                wave = 2 * block + slot
                vocab = first_vocab ^ slot ^ (block % 2)
                yield case, wave, vocab, form


def check_design():
    """Check all cells including complements, not just totals."""
    rows = list(schedule())
    assert len(rows) == 512
    assert len({(case, wave) for case, wave, *_ in rows}) == 512
    assert len({(case, vocab, form) for case, _, vocab, form in rows}) == 512
    assert all((wave < 4) == (form in (0, 2)) for _, wave, _, form in rows)
    # Within each template and wave, exactly four possible vocab/form conditions.
    for wave in range(8):
        part = [(case, v, f) for case, w, v, f in rows if w == wave]
        choices = (0, 2) if wave < 4 else (1, 3)
        assert Counter((c[0], v, f) for c, v, f in part) == dict.fromkeys(
            product(range(4), range(2), choices), 4
        )
        for bit in range(1, 5):
            assert set(Counter((c[0], v, f, c[bit]) for c, v, f in part).values()) == {2}
    for t in range(4):
        orders = Counter()
        for case in {c for c, *_ in rows if c[0] == t}:
            by_wave = {w: (v, f) for c, w, v, f in rows if c == case}
            orders[by_wave[0][0], by_wave[0][1], by_wave[4][1]] += 1
        assert orders == dict.fromkeys(product(range(2), (0, 2), (1, 3)), 2)
    return dict(filings=64, slots=512, before_lock=256, after_lock=256)


def predict(dpos, ipos):
    """No fitted switches: one prediction per target plus a prespecified rival."""
    if dpos not in ("A", "B") or ipos not in ("A", "B"):
        raise ValueError("abstain: two valid affirmative markers needed")
    return {"D-": {"primary": dpos, "rival": ipos}, "I-": {"secondary": ipos, "rival": dpos}}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print("Feasibility only, no texts or API calls:", check_design())

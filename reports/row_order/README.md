# Response-map order audit

English · [日本語](README.ja.md) · [Prospective protocol](protocol.md)

Can a harmless reordering reveal an error that repeating the same prompt misses?
[Design](design.py) and [scoring](scoring.py) compare the same 64 synthetic
four-term permit tasks with two orders of an A/B response map and two repeats.
These are matched views, not independent samples. This is separate from the
[earlier screen](../four_term/protocol.md); no replacement forecast is issued.

The [offline guard](guard.py) swaps whole lines, keeping the meaning of A and B
fixed. It takes no answer key. With saved replies, it returns a symbol on agreement
and no decision on a missing, invalid or disagreeing answer. A nonmatching
second prompt raises an error. Agreement does **not** establish correctness.
This check is specific to the two-row format where order is not meaningful.
The following example is synthetic; it does not call an API.

```python
from reports.row_order.guard import alternate, decide

first = "Response map:\n- PASS maps to FINAL: A\n- FAIL maps to FINAL: B"
second = alternate(first)
assert decide(first, "FINAL: B", second, "A")["status"] == "disagree"
assert decide(first, "FINAL: B", second, "B")["decision"] == "B"
```

```sh
python3 -B -S -m unittest discover -s tests -p 'test_row_*.py'
```

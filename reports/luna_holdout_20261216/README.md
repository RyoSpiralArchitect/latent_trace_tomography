# Can we predict the answer without knowing which definition was read?

English | [日本語](README.ja.md) · [Earlier five panels](../luna_consistency_20261212/README.md)

**Yes, on these filings.** The forecast matched all 128 glossary questions.
A strategy that reads only the first definition also fits all 128. This is a
limit of the test: the two definitions always mean opposite things.

## One filing, five observations

Two codes are equal. Grant the permit if the named relation holds. In this
filing a grant is B and a refusal is A. Each row changes the *first* example,
not the preceding one. The entries abbreviate the actual English prompts
for `DOC-5C3BCA45E7D2`; the two calls per row agreed.

| Change | First definition | Second definition | Asked | Answer |
|---|---|---|---|---|
| None | KEL = same | VUM = different | KEL | B |
| Exchange meanings | KEL = different | VUM = same | KEL | A |
| Reorder intact rows | VUM = different | KEL = same | KEL | B |
| Change queried label | KEL = same | VUM = different | VUM | A |
| Exchange meanings and change label | KEL = different | VUM = same | VUM | B |

## Two prospective tests, one endpoint

Both tests used `gpt-6-luna`. For each, the plan required all complete blocks
on four fresh filings (dockets). A question counts only when the two valid
responses yield the same symbol. Contrasts require **both endpoints correct**.
Each contrast reuses the same 128 questions within a test. Neither 64 pairs
nor 256 calls represent independent models or filings.

**December 12 · [Negation and equivalence](evidence/equivalence/protocol.md).**
The [published design](../luna_consistency_20261212/next.md) crosses matching
and differing codes with four phrases in each of 16 contexts. Adding *not*
to *is identical to* or *is distinct from* correctly reversed the decision
in 64/64 pairs. Equivalent phrases such as *is identical to* and *is not
distinct from* preserved it in 64/64. Each context has only one allocation of
advice, response map and verdict order: their independent effects cannot be
read off these comparisons.

**December 16 · [Local definitions](evidence/glossary/protocol.md).**
Each of four other filings uses both KEL/VUM and ZIB/NUF. Within each block,
both queried terms, code relations, meanings and row positions are crossed.
Exchanging meanings reversed 64/64 decisions; reordering intact rows preserved
64/64. Changing just the query reversed 64/64; changing query and meanings
together preserved 64/64. Term pair and layout vary together across blocks.

| Forecast fixed before generation | Questions matched | Complete blocks |
|---|---:|---:|
| Equivalence: use relation and negation | 128/128 | 16/16 |
| Each of three controls: literal “differs”, ignore “not”, use only “not” | 64/128 | 0/16 |
| Glossary: use the queried definition | 128/128 | 8/8 |
| Each of four controls: first row, last row, equality only, fixed meaning per term | 64/128 | 0/8 |

The repeat **symbols** agreed on 128/128 questions in each test. Exact text
agreed on 125/128 and 127/128, respectively. The FINAL: prefix appeared on
197/256 and 255/256 calls. The tests differ in more than phrasing; this is
not an estimate of a format intervention.

## Explanations still tied

The predeclared first-row control uses its meaning unconditionally. A different
strategy, checked **afterward**, inverts that meaning when asked about the
other label. Reading just the last row works symmetrically. Both score 128/128.
In these eight glossary blocks, a true condition also always maps to B under
*exercise* and A under *assessment*. A one-row strategy using that shortcut
instead of the verdict order and response map also scores 128/128. None of
these constructions identifies which procedure Luna used.

## Offline replay

From the repository root with Python 3.10+ and no credentials:

```sh
python3 -B -S reports/luna_holdout_20261216/replay.py
python3 -B -S -m unittest discover -s tests -p test_luna_holdout.py
```

[The index](evidence/index.json) pins the two local seals and the exported
answers. Each folder contains the protocol, forecast, planned dispatch and
final strings keyed by synthetic job ID. Hashes of gzip files refer to the
decompressed bytes. The replay checks recorded chronology, repeat binding
and forecasts against the prompt text. It rejects incomplete archives; an
invalid or discordant answer in a complete panel is unresolved. The original
protocols govern acquisition. No new calls are made. The local seals and
private ledger digests do not independently authenticate timing, provider
delivery or the absence of other calls.

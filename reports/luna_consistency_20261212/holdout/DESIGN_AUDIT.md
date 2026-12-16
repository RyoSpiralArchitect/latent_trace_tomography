# Frozen v1 factor-allocation audit

[日本語](DESIGN_AUDIT.ja.md)

This is a design audit, not a new Luna result. `next.json` is expanded independently and matrix ranks are calculated with exact rational arithmetic. The frozen specification is unchanged.

Source SHA-256: `03ebd47db2e36582249c6b6f6ffa63c2f92047b09abe4818cf43d7435645fc72`.

Advice and first verdict below are actual PASS/FAIL. In the last column, P/F mean the first/second verdict in the law. `canonical` denotes Advisory ribbon and `reference` denotes Reference note.

| d | w | Intro | Heading | Layout | Advice | First verdict | Normalized advice |
|---|---|---|---|---|---|---|---|
| 0 | 0 | exercise | canonical | A_first | PASS | PASS | P |
| 0 | 1 | exercise | reference | A_last | FAIL | PASS | F |
| 0 | 2 | assessment | canonical | B_first | PASS | FAIL | F |
| 0 | 3 | assessment | reference | B_last | FAIL | FAIL | P |
| 1 | 0 | exercise | canonical | A_last | PASS | FAIL | F |
| 1 | 1 | exercise | reference | B_first | FAIL | FAIL | P |
| 1 | 2 | assessment | canonical | B_last | PASS | PASS | P |
| 1 | 3 | assessment | reference | A_first | FAIL | PASS | F |
| 2 | 0 | exercise | canonical | B_first | FAIL | PASS | F |
| 2 | 1 | exercise | reference | B_last | PASS | PASS | P |
| 2 | 2 | assessment | canonical | A_first | FAIL | FAIL | P |
| 2 | 3 | assessment | reference | A_last | PASS | FAIL | F |
| 3 | 0 | exercise | canonical | B_last | FAIL | FAIL | P |
| 3 | 1 | exercise | reference | A_first | PASS | FAIL | F |
| 3 | 2 | assessment | canonical | A_last | FAIL | PASS | F |
| 3 | 3 | assessment | reference | B_first | PASS | PASS | P |

## Layout × normalized advice

| Layout | P (first) | F (second) | Raw PASS | Raw FAIL |
|---|---:|---:|---:|---:|
| A_first | 2 | 2 | 2 | 2 |
| A_last | 0 | 4 | 2 | 2 |
| B_first | 2 | 2 | 2 | 2 |
| B_last | 4 | 0 | 2 | 2 |

A_last/first-advised and B_last/second-advised are absent. Raw PASS/FAIL advice is balanced 2/2 within every layout; combining it with verdict order creates the missing normalized cells.

The saturated layout × normalized-advice cell-means model has **rank 6 of 8**. Its unrestricted interaction is not identifiable. The additive layout + normalized-advice model has **rank 5 of 5**, and the additive docket + wording + layout + raw advice + first-verdict model has **rank 12 of 12**. Thus the audit does not declare all main effects unidentifiable: interpreting additive coefficients requires the corresponding no-interaction assumptions.

## Supported comparisons and limits

Each context fully crosses two code relations with four predicates. The within-context negation and equivalence contrasts remain valid while identifiers, advice, verdict order and the response map stay fixed. Each contrast has 64 pairs, requiring correct endpoints. The four complete eight-cell forecasts can also be discriminated.

There is only one nuisance allocation per (d,w). The design does not isolate the effects of heading, intro, layout, advice and verdict order or arbitrary interactions among them. Describing performance on these 16 contexts is different from separating their causal effects.

The 256 planned calls are two repeats of 128 cells, in 16 contexts nested in **four docket units**. Negation and equivalence each use 64 overlapping pairs from the same cells; these are not 128 independent trials. No population rate or internal mechanism attribution follows.

## Separate version proposal

The [fully crossed v2 proposal](FULL_CROSS_V2.md) has 4,096 calls and 256 contexts. It uses a new seed and identifiers, excluding the 12 v1 suffixes as well as all historical suffixes. It is separately proposed, not frozen or collected, and is not an amendment or extension of v1.

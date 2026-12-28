# Equivalent guard v1 — lexical transfer and held-correct recovery

## Scope and provenance

Fresh prospective synthetic filing panel on one gpt-6-luna endpoint.
The preceding [branch crossover](../branch_crossover/protocol.md) was
development data: in its **post hoc** definition-flip comparison, 17 of 64
starts disagreed, 10 originally right and 7 wrong. Of the 10, eight began
with a condition testing inequality and agreed with a branch-preserving
rewrite. Selecting this pattern on the development data is not validation.
The other two do not get a bespoke exception.

## Panel

64 distinct synthetic filings. Each of four new templates crosses actual
code equality, correct verdict, correct symbol and correct map position
(16 filings). The code triples, two sets of four nonce names and headings
are fresh relative to the local panels checked by design.fresh. Only the
nonce terms and wrappers are new; the task grammar, PASS/FAIL, A/B,
distinct/identical and the model alias remain familiar. The templates and
lexicons are shared, so the 320 calls are not independent replicates.

Within each filing, measure all four logically equivalent corners and repeat
the single preassigned starting corner once. The starting meaning (distinct=0,
identical=1) is symbol bit XOR row bit XOR high template bit. The starting
negation is equality bit XOR verdict bit XOR low template bit. Start first;
rotate four follow-ups across four waves with 16 of each role per wave.
Barrier between waves and deterministic digest order within each. Paired
replay, **not** an adaptive online deployment. No context or other responses
in an input. Symbols only. The guard sees prompt and final text, not labels,
branch truth, actual code comparison, logits, metadata or timings.

| Probe | Queried definition | Polarity | Verdict order | Effective branch |
|---|---|---|---|---|
| R repeat | same | same | same | same |
| D definition | invert | same | swap | flip |
| S same branch | invert | invert | same | same |
| L law | same | invert | swap | flip |

Only change the fields shown. Test equivalence at both possible code
equalities; keep the answer map, advice and actual codes unchanged.
A missing slot or an invalid marker (other than a bare A/B or a FINAL:
marker with A/B after trimming) withholds all study decisions. No
imputation. Duplicate, mismatched or extraneous records are rejected.

## Two separate preregistered targets

**Research:** compare D− (distinct, does not hold) to I+ (identical, holds).
Both test equality and have identical verdict order in the same filing.
Excluding the repeat, require at least six more errors on D− across 64 pairs
(half the prior excess of 11 rounded up) and a positive excess in at least
three of four templates. Show paired discordance in both directions. Report
D+ against I−, the corresponding inequality pair, separately. No assumption
that I− has zero risk. A joint wording effect is not a causal attribution to
negation alone, a unique word, an actual internal branch or a hidden trace.

**Application:** one decision per filing. D agreement accepts the initial
symbol. On disagreement, hold unless the starting condition expresses
inequality (D+ or I−). Only then consult S. Release the initial symbol
only if S agrees with it. Never adopt the alternative. The integrated
guard must satisfy **all**:

- At least 55/64 accepted (at least 85% coverage).
- Recover at least four and at least half the originally correct D holds.
- No additional wrong releases relative to D alone.
- Strictly fewer wrong accepts than R agreement.

When there is no opportunity to demonstrate recovery, do not claim success.
Report wrong accepts with both total and accepted denominators. Show actual
study calls separately from the policy-equivalent cost (128 plus the number
of eligible conflicts). Disclose the old rule's 0 wrong among 47 accepted
as development-only, not a demanded zero-error forecast.

## Secondary, descriptive

Compare D, L, S and R agreement; for D disagreements with the same eligibility
rule, also compare automatic release without confirmation, extra R and extra L.
Keep the same first answer. A positive primary result by itself cannot show
that S adds value over an extra repeat. Report the two directions of mismatch,
facet counts and transfer exceptions. Do not select a winner for deployment
from these secondary readouts.

On 256 unique forms (never the repeat), forecast the written answer and the
error probabilities from the previous data: D+, D−, I+, I− = 4,20,9,0 over
64. Compare Brier error to condition (equality 29/128, inequality 4/128),
polarity (negative 20/128, positive 13/128), branch (else 25/128, if 8/128)
and constant 33/256. Require strict improvement over all four for a descriptive
forecast win. Only this branch comparator needs task truth. These are pilot
forecasts, not calibrated safety estimates. Do not pool panels or change
thresholds after seeing responses.

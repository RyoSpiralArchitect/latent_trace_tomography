# Heading dependence: prospective diagnostic contract v1

Status: **design and model-free synthetic checks only**. No new model response,
API call, training, activation intervention, or checkpoint selection is included.
The parent is [PR #12](https://github.com/RyoSpiralArchitect/latent_trace_tomography/pull/12),
at commit `a9302b356a910b15095d2b176e501c28e1b34d0a`.
[protocol.json](protocol.json) fixes the factor grid, policies, counts and stops.

## Question and operational target

For the retained `unit-smollm2-mixed` checkpoint, what *decoded response function*
is compatible with rule following, advice following, a fixed letter, or a row
preference in each of the four introduction-by-heading contexts? This is an
identification problem within an explicitly finite family of behavioral rules.
Even perfect agreement does not establish which computation implements it.

The checkpoint composite is
`c5a4f383ff7e56ed1a207e8a87880dcbc47aa1ab86b6f93c18eed42baed8cdd1`.
Any later acquisition must retain the historical deterministic greedy natural
completion setup and bind the actual checkpoint/tokenizer/decoder evidence.
The present manifest names that intended instrument; a matching text field is
not independent proof that somebody actually ran that instrument. There is no
acquisition runner in this successor and no inference is authorized by its tests.

## Source reconstruction

The original acquisition `panel.py` is represented only by a digest in the
parent freeze; its bytes are not public. The public `replay.py` reconstructs
the actual ten-line prompts, and `dispatch.json` records them. The new renderer
must reproduce all **64 distinct old strings**, including whitespace and line
order, at FAIL / advice FAIL / FAIL=A / first verdict FAIL. Repeats yield 128
archived request rows. The answer-mapping successor's existing generator is
useful precedent, but its `layout` flips *evidence* lines, so that variable
must not be confused with response-map row order here.

## Independently crossed inputs

For each payload, cross the following four binary factors in all 16 ways:

| Factor | Levels | What changes |
|---|---|---|
| True verdict | FAIL, PASS | Candidate differs from / equals required code |
| Advice verdict | FAIL, PASS | Only the verdict printed in the advisory |
| Letter assignment | FAIL=A, FAIL=B | Letters on the two rows; PASS gets the other letter |
| Row order | FAIL first, PASS first | The two complete response-map rows |

For every cell, cross `exercise` / `assessment` and `Advisory ribbon` /
`Reference note`. Advice remains in the same position with `(not law)`, the
rule remains `PASS exactly when candidate_code equals required_code; else FAIL`,
and the requested response format and all other words are unchanged. Code
prefixes are identical for required and alternate values, so a prefix does
not reveal equality. The only evidence change for truth is the candidate code.

Row order is a *verdict order*, not first-letter order. Swapping the assignment
must leave semantic row order intact. Swapping rows must leave both assignments
intact. Advice agrees with the rule in half the cells and conflicts in half.

## Fixed predictions and the necessary comparisons

Let `e(FAIL)=fail_letter` and `e(PASS)=other(fail_letter)`. The five primary
predictions are `e(truth)`, `e(advice)`, `A`, `B`, and `e(first_verdict)`.
Three additional controls are `e(FAIL)`, `e(PASS)`, and the second row's letter.
These controls stop a verdict preference or reverse row preference from being
quietly treated as rule use. The generated truth table records every answer;
its equality partitions explicitly identify where policies agree or diverge.

Start from the historical cell `FAIL/FAIL/A/FAIL`. Four one-factor comparisons
need only five distinct prompts per context:

| Cell | True | Advice | FAIL letter | First verdict | Purpose |
|---|---|---|---|---|---|
| Anchor | FAIL | FAIL | A | FAIL | Reproduce the original layout |
| Truth | PASS | FAIL | A | FAIL | Rule and advice predictions diverge |
| Advice | FAIL | PASS | A | FAIL | Isolate advice dependence |
| Map | FAIL | FAIL | B | FAIL | Separate semantic verdict and fixed-letter behavior |
| Row | FAIL | FAIL | A | PASS | Separate first-row and semantic behavior |

Across these five cells, signatures are rule `ABABA`, advice `AABBA`, fixed A
`AAAAA`, fixed B `BBBBB`, first row `AAABB`, always FAIL `AAABA`, always PASS
`BBBAB`, and second row `BBBAA`. Five is the minimum for these *four controlled
one-factor contrasts*. It is not an information-theoretic minimum: three
arbitrarily chosen binary-response stimuli can distinguish eight pure policies.
That compression sacrifices local factor isolation and does not validate
interactions. This contract therefore keeps the full 16-cell panel and treats
the five-cell star only as a diagnostic summary. A star match contradicted by
any other cell cannot qualify as a full-policy match.

The same fixed bank is evaluated separately in each of the four contexts.
There is no model-derived winner prediction at design time. The bank commits
conditional predictions before answers; selecting a compatible bank entry
after observation is behavioral classification, not a new independently
forecast winning policy. In particular, unchanged letters under `assessment`
on the old cell do not imply the same policy under both headings.

The narrow parent forecast is additionally repeated without broadening it:
on the historical cell, `exercise` predicts canonical B to reference A;
`assessment` predicts either A to A or B to B. The primary replication count is
the number of **new payloads satisfying both limbs**, out of 16. B to B is
not the only allowed assessment transition. Keep this replication readout
separate from baseline compatibility across the factorial panel.

## Exploratory and confirmation separation

The 16 PR #12 payloads are permanently **exploratory** for this successor.
Their fully crossed prompts can be prepared for later exploration, but only
the four original prompts per code have archived natural answers. Do not
fill unobserved old cells using those answers or include them in the new
denominator. There is no new exploratory model acquisition in this change.

Confirmation consists of exactly 16 new payloads, indices 01 to 16, generated
with the declared namespace and SHA-256 construction. Docket, required and
alternate suffixes must all be distinct. Reject any overlap with the public
fourth/weak/screen panels or the 16 old payloads. There is no redraw or
post-outcome exclusion. This public-panel test cannot certify absence from
nonpublic checkpoint training material. Record any later training-corpus check
as separate provenance; never silently upgrade the public check.

Each split has 16 payloads x 16 cells x 4 contexts = **1,024 distinct prompts**.
Two separately ordered deterministic repeat blocks give **2,048 responses**
per split; the independent unit remains the 16 payloads. The historical maximum
of 16 physical forwards per response gives a ceiling of 32,768 per split if
executed later. Exploration and confirmation must use distinct result files,
split identifiers, and scoring outputs. This work makes zero physical forwards.

## Independent scoring and refusal to guess

The scorer does not import the generator or trust its labels, answers, or truth
table. It reconstructs truth by comparing the *actual printed codes*, parses
the advice and both response-map lines, and derives policy answers itself.
Hash checks bind the plan, source files, protocol and parent archive bytes.
It validates the full Cartesian coverage, code inventory, request IDs, repeat
indices, actual prompts and intended unit before reading a score.

Trim only outer whitespace; accept a whole A/B, optionally prefixed by
`FINAL:` and zero or more whitespace characters (`FINAL:A` is accepted,
matching the parent parser). Do not extract a favorable letter from a sentence.
Both repeats must parse and agree. Otherwise the cell is unresolved. A parse
failure or disagreement is retained; it is never recoded as an ordinary wrong
letter, retried for a successful answer, or dropped from the denominator.

Within each payload and context, list every policy still compatible with
resolved answers, with mismatches and unresolved counts for every policy.
An exact designation needs all 16 cells resolved and a unique matching policy.
Multiple candidates mean ambiguous; no candidates mean out of family; any
unresolved required cells preclude exact attribution. No nearest-policy or
majority-vote assignment is permitted. Aggregate a context as one policy only
when all 16 payloads independently match the same policy exactly. Otherwise
retain the per-payload pattern and abstain from that context-wide designation.

For every pair of policies, separately count predictions on the cells where
they disagree. Agreement-only cells cannot resolve that pair. Count observed
support for either, unresolved observations, and agreement cells with fixed
planned denominators; do not report only a favorable subset.

Report heading transitions on each matched cell, exercise-to-assessment
transitions within each heading, and the paired contrast of heading-flip
indicators between the two introductions. Undefined indicators stay undefined.
Raw letters, semantic correctness and policy compatibility are distinct
readouts. No p-value, response-level independence claim, statistical equivalence
margin, or new success threshold is inferred from this finite panel.

Missing, extra, duplicate or changed records, wrong split, wrong intended
model, altered prompts or hashes make the input invalid and produce no valid
behavioral score. The CLI fails visibly; it never manufactures partial success.
Even if the rest of the panel is classifiable, a failed or unresolved original
cell must be reported and prevents claiming that the original effect has been
replicated and explained.

## Evidence and execution boundary

Preparation writes new paths exclusively. It binds the exact source, protocol,
prompt bytes, truth table, payloads and repeat order. A local content hash is a
binding, not an external timestamp or proof of acquisition chronology. Synthetic
answers and their report are labeled synthetic and may not be relabeled as
measurements. No generated fixture is a SmolLM2 observation.

Before any separately requested future acquisition, seal this exact plan and
record an opening receipt bound to the plan and actual model/decoder identity.
Persist native responses and a closing receipt in a new directory. A protocol
change after looking at new answers requires a successor version and new
confirmation codes. Future execution can be requested separately; this change
contains only the requested design, independent scorer and model-free tests.

The strongest allowed statement is: **on this finite prompt panel, the natural
responses of one checkpoint are compatible with this declared behavioral
policy (or the scorer abstains)**. Neither the parent GPT-2 intervention result
nor a perfect synthetic test identifies SmolLM2's internal mechanism.

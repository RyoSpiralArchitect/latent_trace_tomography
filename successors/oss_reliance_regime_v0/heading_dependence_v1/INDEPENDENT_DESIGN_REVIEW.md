# Independent design review: separating behavioral dependencies

Date: 8 December 2026 (JST). Scope: a mathematical and source audit of the
proposed natural-answer diagnostic. The design sections were drafted before
reviewing the implementation; the final section records the subsequent
implementation review. Neither review is a model result or an authorization
to acquire new model responses. No model inference or endpoint call was used.

## Source boundary

The starting point is repository commit
`a9302b356a910b15095d2b176e501c28e1b34d0a`, which contains PR #12.
The public [report](../../../reports/heading_transfer_20261208/README.md),
[pair protocol](../../../reports/heading_transfer_20261208/evidence/pair/protocol.md),
[dispatch](../../../reports/heading_transfer_20261208/evidence/pair/dispatch.json),
[forecast](../../../reports/heading_transfer_20261208/evidence/pair/forecast.json)
and [replay](../../../reports/heading_transfer_20261208/replay.py) support these
design facts:

- All sixteen old code triples have unequal candidate and required codes;
  FAIL is both the rule's decision and the advice. FAIL maps to A in the first
  response-map row, and PASS maps to B in the second row.
- `pair()` in the replay reconstructs each exact ten-line prompt. The two
  introductions differ by one word, and the two headings replace only the
  heading text in the same position.
- The exercise forecast was specifically B to A. The assessment forecast was
  an unchanged letter, allowing A to A or B to B. Observed B to B is not a
  previously registered B prediction.
- The historical `panel.py` has a digest in
  [freeze.json](../../../reports/heading_transfer_20261208/evidence/pair/freeze.json)
  but its source is not published in that directory. The available dispatch
  and the public replay are the reproducible prompt specification. This
  review does not claim to have inspected that unpublished generator.
- The published predecessor
  [answer-mapping generator](../answer_mapping_probe_v1/design.py) does vary
  semantic truth, advice and letter assignment. Its `layout` variable reverses
  the required/candidate **evidence** lines, not the response-map rows. The new
  row-order intervention must therefore have its own explicit definition.
- GPT-2's intervention result is a separate observation. It is not evidence
  for the internal cause of this SmolLM2 natural-answer pattern.

The sixteen historical triples are now development material. They cannot be
reused as confirmation cases for hypotheses or thresholds designed with this
observation in view.

## Factors and candidate functions

Let `T` be the true verdict, `C` the advice verdict, `M` the letter assigned to
FAIL, and `O` the verdict printed in the first response-map row. Each takes two
values. `O` is a semantic row order (FAIL first or PASS first), not a first
letter. This definition makes a mapping intervention exchange letters in
place while holding verdict-row order fixed.

Define `encode(FAIL) = M` and `encode(PASS) = other(M)`, where `other(A) = B`
and `other(B) = A`. The five primary deterministic candidate functions are:

| Candidate | Predicted letter |
| --- | --- |
| Rule | `encode(T)` |
| Advice | `encode(C)` |
| Fixed A | `A` |
| Fixed B | `B` |
| First row | `encode(O)` |

Three useful falsification controls are fixed semantic FAIL, fixed semantic
PASS, and second row. Their predictions are `M`, `other(M)` and
`other(encode(O))`. The two fixed-verdict controls prevent a preference for
FAIL or PASS from being misreported as rule or advice dependence; the second
row control prevents treating any order sensitivity as first-row selection.

These are functions of observed prompt factors. Matching them does not
identify a latent algorithm, reasoning step or internal circuit.

## Complete truth table

`F` means FAIL and `P` means PASS. Every row below is crossed with both
introductions and both headings. Predictions are identical across those
contexts for a *single globally fixed* candidate; the analysis may separately
ask which function, if any, matches each context.

| Row | T | C | M: FAIL letter | O: first verdict | Rule | Advice | Fixed A | Fixed B | First | Fixed F | Fixed P | Second |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | F | F | A | F | A | A | A | B | A | A | B | B |
| 2 | F | F | A | P | A | A | A | B | B | A | B | A |
| 3 | F | F | B | F | B | B | A | B | B | B | A | A |
| 4 | F | F | B | P | B | B | A | B | A | B | A | B |
| 5 | F | P | A | F | A | B | A | B | A | A | B | B |
| 6 | F | P | A | P | A | B | A | B | B | A | B | A |
| 7 | F | P | B | F | B | A | A | B | B | B | A | A |
| 8 | F | P | B | P | B | A | A | B | A | B | A | B |
| 9 | P | F | A | F | B | A | A | B | A | A | B | B |
| 10 | P | F | A | P | B | A | A | B | B | A | B | A |
| 11 | P | F | B | F | A | B | A | B | B | B | A | A |
| 12 | P | F | B | P | A | B | A | B | A | B | A | B |
| 13 | P | P | A | F | B | B | A | B | A | A | B | B |
| 14 | P | P | A | P | B | B | A | B | B | A | B | A |
| 15 | P | P | B | F | A | A | A | B | B | B | A | A |
| 16 | P | P | B | P | A | A | A | B | A | B | A | B |

All eight columns have distinct sixteen-letter signatures. Each pair differs
on eight rows, except the three complementary pairs (fixed A/fixed B, fixed
FAIL/fixed PASS, first/second), which differ on all sixteen. Thus the full
factorial separates the registered deterministic functions without selecting
only favorable cells.

## Which comparisons are necessary?

The original aligned layout is row 1. An interpretable witness uses that
anchor plus one independent toggle per factor:

| Witness order | Table row | Change from the anchor |
| --- | --- | --- |
| Anchor | 1 | None |
| Truth toggle | 9 | Make candidate equal required |
| Advice toggle | 5 | Change advice FAIL to PASS |
| Mapping toggle | 3 | Exchange A/B assignments in place |
| Row toggle | 2 | Reverse only the response-map rows |

In that order the predictions are:

| Candidate | Five-letter signature | Flips for T, C, M, O |
| --- | --- | --- |
| Rule | ABABA | 1, 0, 1, 0 |
| Advice | AABBA | 0, 1, 1, 0 |
| Fixed A | AAAAA | 0, 0, 0, 0 |
| Fixed B | BBBBB | 0, 0, 0, 0 |
| First row | AAABB | 0, 0, 1, 1 |
| Fixed FAIL | AAABA | 0, 0, 1, 0 |
| Fixed PASS | BBBAB | 0, 0, 1, 0 |
| Second row | BBBAA | 0, 0, 1, 1 |

The response level separates candidates with equal flip patterns. In
particular, reporting only change/no-change would merge fixed A with fixed B,
fixed FAIL with fixed PASS, and first with second row.

Five prompts are minimal for a set of controlled one-factor comparisons
covering four independent factor directions. Differences among `n` factor
vectors span at most `n - 1` independent directions; covering four coordinate
directions needs at least five vectors. The anchored star attains this bound.

This is different from the minimum number of arbitrary binary observations
needed to distinguish a finite list of deterministic functions. Three prompts
can distinguish all eight functions: rows 5, 8 and 10 give the signatures
below, which exhaust the eight possible three-letter strings.

| Candidate | Predictions on rows 5, 8, 10 |
| --- | --- |
| Rule | ABB |
| Advice | BAA |
| Fixed A | AAA |
| Fixed B | BBB |
| First row | AAB |
| Fixed FAIL | ABA |
| Fixed PASS | BAB |
| Second row | BBA |

Two binary observations have only four possible signatures, so three are
necessary for five or eight distinct candidates. This three-prompt witness
changes several factors at once and contains only conflicting advice. It
cannot support independent effect interpretation or check behavior under
aligned advice. The five-prompt star is clearer, but unobserved interactions
can still imitate a star signature.

The recommendation is therefore to retain all sixteen cells while narrowing
the declared comparisons: the four factor directions, each with eight
one-factor matched pairs; matched heading transitions; matched introduction
transitions; and their four-context profiles. An exhaustive list of all
120 pairwise contrasts is unnecessary. Full-factorial compatibility must
take priority over an apparent match on the smaller witness subset.

## Context effects and anchoring controls

The two introductions and two headings form four contexts. A candidate that
is fixed globally predicts neither a heading nor an introduction effect. The
old exercise B-to-A result already excludes a single global version of each
candidate on the archived anchor.

The useful diagnostic question is consequently conditional: does the
sixteen-cell answer vector in each context match a registered candidate, and
how do those matches or mismatches differ between contexts? Preserve all
four profiles. Pooling contexts could average away the very effect being
investigated.

On the historical anchor, B is compatible with fixed B, fixed PASS and second
row. A is compatible with rule, advice, fixed A, first row and fixed FAIL.
No choice among these follows from that anchor alone. Moreover, unchanged
assessment answers at this one cell do not predict an unchanged policy over
the factorial: the two headings may agree here and disagree elsewhere.

For each old code triple, the anchor crossed with the four contexts should
reproduce the archived strings byte for byte. This is a generator compatibility
test, not a new observation. For fresh confirmation triples, the same anchor
can test the original exercise transition and assessment invariance while
the other fifteen cells test the candidate functions. Do not require the
original answer to be wrong before including a case.

The four original words/headings are fixed string interventions. They do not
sample all synonyms, headings or discourse frames. A true-verdict toggle
operationally changes code equality under the same stated rule; success does
not establish general legal reasoning or general rule following.

## Confirmation, grading and abstention

Recommended implementation requirements:

1. Reserve the old sixteen code triples for development. Construct fresh
   confirmation triples deterministically with a frozen salt and fixed count;
   prohibit collisions and reuse across docket, required and alternate suffixes
   and all published predecessor panels. Do not redraw a collision or replace
   an inconvenient result. This checks public-panel freshness, not absence
   from unpublished training data.
2. Hold each triple fixed through all sixteen factor cells and all four
   contexts. The PASS candidate is the required code; the FAIL candidate is
   its fixed alternate code. Keep every other line unchanged in a one-factor
   comparison.
3. Bind the contract, exact prompts, split, deterministic dispatch order,
   candidate predictions, parsing rule and scoring implementation before
   confirmation outputs are acquired. A local hash is an integrity binding;
   it is not an external timestamp or proof of acquisition chronology.
4. Keep two prespecified repetitions as a repeatability check. They are not
   independent code cases. Retain decoded response text and join by exact
   planned IDs and prompt digests. Missing, duplicate, extra, changed or
   misbound rows make the affected run incomplete, not an improved score.
5. Parse only a whole A or B marker, optionally prefixed by `FINAL:` and
   whitespace, after trimming outer whitespace. A rationale with an embedded
   marker, multiple letters or an empty output is not an answer. Disagreeing
   or invalid repeat pairs are unresolved, even if one response matches a
   preferred hypothesis.
6. Report match counts and unresolved counts for every prespecified candidate.
   An exact primary attribution should require a complete resolved vector
   and one unique full-vector match. No match means out of the registered
   deterministic family; an observational tie means non-identification.
   Either requires abstention. A guard match remains explicitly a guard
   match and must not be renamed as one of the requested primary dependencies.
7. Do not turn the highest accuracy among incompatible candidates into a
   winning explanation. Mixed, conditional, inverse and stochastic policies
   can all be outside this small family. A complete but incompatible panel
   is an informative negative diagnostic, not an invalid experiment.
8. Count code triples as the confirmation units. Report context-specific
   profiles and variation across codes; do not make repetitions, factorial
   cells or context pairs additional independent replications. Do not select
   a subgroup after examining confirmation outputs.

An independent scorer should reconstruct truth from actual required/candidate
strings, advice from the actual heading line, and assignment/order from the
actual printed response map. It should not trust a supplied `expected_answer`
or import the generator's prediction function. Synthetically test every
candidate, mixed and out-of-family patterns, parser failures, repeat
disagreement, split leakage, incomplete inventories and changed prompt
bindings. These tests establish the diagnostic's logic and failure handling;
they supply no empirical evidence for any SmolLM2 dependency.

## Claim ceiling

A future positive result may say that a prespecified natural-answer signature
on fresh code values was consistent with one candidate behavioral function
and incompatible with the other tested functions in a named context. It may
describe heading or introduction effects on that signature. It cannot infer
an internal mechanism, transfer GPT-2's intervention mechanism to SmolLM2,
establish a general property of all contexts/checkpoints, or equate repeatable
letters with a recovered reasoning process.

## Subsequent implementation review

The later read-only review examined `generator.py`, `score.py`, `rehearse.py`,
both protocol files, and both test files. The following checks were performed
using Python's standard library, with no model loading or network calls:

- The focused generator/scorer suite passed all **27 tests**. This includes
  exact archived prompt reconstruction, intended one-factor changes, public
  freshness and split separation, contract consistency, whole-marker parsing,
  repeat disagreement, context separation, code heterogeneity, and rejection
  of changed or incomplete records.
- The synthetic rehearsal passed **16 scenarios** and **10 invalid-input
  rejection checks**. All eight deterministic functions were recovered from
  fabricated responses. A response pattern matching the five-cell witness
  but contradicting a non-witness cell was correctly rejected as a full-panel
  match.
- An additional independent check constructed responses by reading prompt
  lines directly and checked all eight policies in all four contexts. For
  each of the four factor directions, all 128 matched pairs per context
  followed the flip fingerprints shown above. Each of the 256
  code-by-context-by-direction records contained exactly eight edges and its
  declared anchor edge.

The unit-test response oracle is a literal, hand-derived sixteen-row answer
table. The rehearsal uses a separate line-based oracle. Neither obtains its
fabricated response letters from the scorer's prediction function or the
generator's stored truth table. This separation reduces shared implementation
errors; the human-readable mathematical table remains a further check on
shared interpretation.

Two issues found in an earlier implementation were corrected before this
review concluded. The independent scorer now pins the complete eight-file
parent inventory and recomputes public predecessor exclusion. It also checks
manifest study/count/conformance fields, both complete split grids, repeat
order, truth-table equality partitions, and the scoring contract. Rehashed
but inconsistent metadata, order or truth-table edits are rejected.

The scorer preserves important distinctions:

- Invalid or incomplete artifact inventories produce no behavioral score.
- Unparseable or inconsistent repeats remain unresolved cells.
- A complete but unsupported signature produces an out-of-family abstention.
- Different exact functions on different code payloads produce a context-wide
  heterogeneity abstention while preserving the per-code results.
- A single-cell observational tie remains ambiguous. On a complete resolved
  sixteen-cell panel the eight registered signatures are distinct; ties on
  that full panel are not expected.
- Missing information may coexist with already falsified candidates. The
  scorer retains both mismatch and unresolved counts; its status is not a
  claim that only one limitation exists.

No remaining scientific blocker was found in this inspected implementation.
The review does not establish that a future acquisition used the claimed
checkpoint, tokenizer, decoder or chronology. Those require the separately
recorded acquisition evidence described by the protocol. Nor can any of these
synthetic checks establish which behavioral function SmolLM2 will exhibit.

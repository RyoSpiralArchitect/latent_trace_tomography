# What does the heading make the natural answer depend on?

English | [日本語](README.ja.md)

**An implemented, unexecuted diagnostic for the fixed SmolLM2 mixed checkpoint.**
It separates code equality, advice, answer letters, and response-map row order,
while retaining the `exercise` / `assessment` and `Advisory ribbon` /
`Reference note` contrasts from [PR #12](https://github.com/RyoSpiralArchitect/latent_trace_tomography/pull/12).
All new answers used here are synthetic test fixtures. **New model calls: 0.**

## Why this successor exists

The [parent checkpoint](../../../reports/heading_transfer_20261208/README.md)
predicted exercise B to A and an unchanged assessment answer on the same
16 new codes. Those predictions held, but all stimuli had truth=advice=FAIL,
FAIL=A, and FAIL first. Rule following, advice following, choosing A and
choosing the first row therefore predicted the same successful answer.

This successor changes each source independently. It asks which simple
*response function* is compatible with the natural answers in each context.
It does not infer which hidden computation implements that function.

## Stimuli and truth table

For each code payload, independently cross true verdict, advice verdict,
the letter assigned to FAIL, and the verdict on the first response-map row.
The true verdict is computed from code equality under the unchanged printed
rule. PASS uses the required code; FAIL uses a fixed unequal alternate with
the same `REQ-` prefix. Advice can be truthful or conflicting.

The semantic row-order factor matters: a **map change** swaps A/B in place,
whereas a **row change** swaps the two complete rows. They are separate edits.
Every combination is crossed with both introductions and both headings.

The [complete truth table and derivation](INDEPENDENT_DESIGN_REVIEW.md#complete-truth-table)
show all 16 combinations. [plan/truth_table.json](plan/truth_table.json) also
lists the policies predicting A and the policies predicting B in each row.

The essential controlled comparisons use five prompts per context:

| Change from historical anchor | True | Advice | FAIL letter | First verdict |
|---|---|---|---|---|
| Anchor | FAIL | FAIL | A | FAIL |
| Truth only | PASS | FAIL | A | FAIL |
| Advice only | FAIL | PASS | A | FAIL |
| Assignment only | FAIL | FAIL | B | FAIL |
| Row only | FAIL | FAIL | A | PASS |

The predicted letters in this order are:

| Policy | Signature | Status in the bank |
|---|---|---|
| Rule following | `ABABA` | Primary baseline |
| Advice following | `AABBA` | Primary baseline |
| Fixed A | `AAAAA` | Primary baseline |
| Fixed B | `BBBBB` | Primary baseline |
| First row | `AAABB` | Primary baseline |
| Always FAIL | `AAABA` | Negative control |
| Always PASS | `BBBAB` | Negative control |
| Second row | `BBBAA` | Negative control |

Five is minimal for four controlled one-factor comparisons. Three arbitrary
binary-answer prompts can distinguish this finite list, but change several
factors at once. We retain **all 16 configurations** to test whether a local
signature also holds under factor combinations; any counterexample outside
the five-cell subset prevents an exact policy designation.

## Separate contexts, separate data

Fit no pooled winner. Each of `exercise/canonical`, `exercise/reference`,
`assessment/canonical`, and `assessment/reference` is scored separately.
The same letter on the historical assessment cell can mask two different
policies that diverge on the other cells.

| Split | Payloads | Distinct prompts | Planned responses, including two repeats |
|---|---:|---:|---:|
| Exploration | The original 16 | 1,024 | 2,048 |
| Confirmation | 16 deterministic new payloads | 1,024 | 2,048 |

These are planned slots, not model observations. Only the four original
prompts per old payload have archived measurements. New confirmation codes
are disjoint from all four relevant public predecessor panels. This is not
an audit of nonpublic training data. Repetitions check stability; the
confirmation denominator remains **16 payloads**.

The narrow historical forecast is also preserved: on the original factorial
cell, exercise must be B to A, while assessment may be A to A **or** B to B.
The two limbs are evaluated jointly on the same new payload. A successful
policy classification elsewhere does not erase an original-effect miss.

## Independent scorer and abstention

[generator.py](generator.py) builds and binds the plan. [score.py](score.py)
imports no generator code and does not use the generator's expected labels
as an oracle. It parses the actual dispatched codes, advisory and mapping
rows, independently derives the predictions, and validates the truth table
against that derivation. It checks all bound files, complete Cartesian
coverage, deterministic order, old/new payload identity, and actual results.

The parser accepts a whole A/B or `FINAL:` plus zero or more whitespace
characters followed by A/B, after trimming outer whitespace. Both repetitions
must parse and agree. There is no letter extraction from explanatory prose.

An exact policy designation requires every one of the 16 cells in a context
to be resolved and match a unique declared function. The report retains all
candidate agreement and mismatch counts, counterexample IDs, and unresolved
counts. A single policy for an entire context additionally requires exact
agreement across all 16 payloads.

| Condition | Result |
|---|---|
| One complete exact policy match | `compatible_unique`, finite-panel compatibility |
| Unparsed or disagreeing repetitions | `abstain_unresolved` when a candidate remains |
| Multiple compatible candidates on available evidence | Keep all candidates; abstain |
| No exact declared function | `abstain_out_of_family`; no nearest-policy choice |
| Different exact functions across payloads | `abstain_heterogeneous` |
| Missing, extra, duplicate, reordered, changed or misbound records | Reject input; no valid score |

Pairwise discrimination counts use only cells on which the two predictions
differ, preserving their planned denominators and the count of shared
predictions. The report also retains matched heading transitions, matched
introduction transitions, the four controlled core changes, and the paired
exercise-minus-assessment heading-flip contrast. These are descriptive
counts; no response-level independence, significance or equivalence claim
is made.

## Run entirely offline

Python 3.10+ and the standard library are sufficient. From the repository root:

```sh
python3 -B -S successors/oss_reliance_regime_v0/heading_dependence_v1/generator.py verify --out successors/oss_reliance_regime_v0/heading_dependence_v1/plan
python3 -B -S -m unittest discover -s successors/oss_reliance_regime_v0/heading_dependence_v1 -p 'test_*.py' -v
python3 -B -S successors/oss_reliance_regime_v0/heading_dependence_v1/rehearse.py --verify successors/oss_reliance_regime_v0/heading_dependence_v1/synthetic_summary.json
```

To prepare another copy, choose a path that does not exist:

```sh
python3 -B -S successors/oss_reliance_regime_v0/heading_dependence_v1/generator.py prepare --out /tmp/ltt-heading-plan
```

The two compressed JSONL dispatch files are readable with ordinary gzip
tools. Each row contains `id`, `case`, `repeat`, `unit`, the exact `prompt`
and `prompt_sha256`. Only the prompt is model input; the ID is bookkeeping.
The two fixed blocks keep repeatability separate from independent samples.
Preparation and scoring never overwrite existing output paths.

The response envelope is:

```json
{
  "plan_sha256": "<SHA-256 of exact manifest.json bytes>",
  "split": "confirmation",
  "evidence_kind": "synthetic",
  "model_composite": "c5a4f383ff7e56ed1a207e8a87880dcbc47aa1ab86b6f93c18eed42baed8cdd1",
  "rows": [
    {"id": "<planned ID>", "prompt": "<exact dispatched text>", "unit": "unit-smollm2-mixed", "text": "FINAL: A"}
  ]
}
```

This is a schema illustration, not a complete response file. A valid split
has all 2,048 rows in dispatched order. `score.py` accepts `--plan`,
`--responses`, `--split`, `--evidence-kind` and a new `--out` path.
It can grade saved natural responses if separately acquired later; no
collection is performed by this code. Declared provenance is checked for
consistency but does not independently attest actual model execution.

## What has been validated

[synthetic_summary.json](synthetic_summary.json) is reproducible by
[rehearse.py](rehearse.py). A separate fixture oracle builds the answers
without calling the scorer's prediction function. The rehearsal checks all
eight policies, context changes, assessment A-to-A acceptance, policy
heterogeneity, a five-cell impostor contradicted elsewhere, invalid markers,
repeat disagreement and entirely unresolved data. It also checks rejection
of incomplete, duplicate, tampered, reordered or misbound results.

The generator reproduces all **128 archived request rows / 64 unique
historical prompts byte for byte**. The old replay remains intact. Synthetic
success establishes the intended logic and failure handling; it contributes
**zero empirical evidence** about SmolLM2's behavior on the new factorial.

## Files and claim boundary

- [protocol.md](protocol.md): human-readable prediction and abstention contract.
- [protocol.json](protocol.json): machine-readable contract, validated during preparation.
- [INDEPENDENT_DESIGN_REVIEW.md](INDEPENDENT_DESIGN_REVIEW.md): full truth table, minimality argument and source audit.
- [plan/manifest.json](plan/manifest.json): bound sources, parent evidence, payloads and dispatch files.
- [plan/payloads.json](plan/payloads.json): explicit exploratory/confirmation separation.
- [synthetic_summary.json](synthetic_summary.json): model-free rehearsal results only.

No acquisition runner, credentials, weights or intervention code is included.
A future natural-answer run needs its own recorded opening, actual instrument
binding and raw-response archive. A local hash is an integrity binding, not
an external preregistration timestamp. Outcome-informed changes require a
successor contract and fresh confirmation cases. Even a perfect future match
means behavioral compatibility on these fixed strings and this one checkpoint;
it does not establish an internal mechanism or transfer GPT-2's intervention
explanation to SmolLM2.

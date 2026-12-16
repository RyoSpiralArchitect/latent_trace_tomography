# Frozen holdout: compiler, scorer and allocation audit

[日本語](README.ja.md) · [Frozen contract](../next.md) · [Specification](../next.json) · [Prior results](../README.md)

This implementation compiles the published `luna-equivariance-holdout-v1`
without collecting new Luna outputs. It produces **16 contexts, 128 unique
prompts and 256 planned jobs**. The original specification, contract, historical
evidence and `replay.py` remain unchanged. All responses used by the regression
tests are synthetic.

## Compile and verify the experiment

From the repository root, with Python 3.10 or later and its standard library:

```sh
run_dir=$(mktemp -d)
python3 -B -S reports/luna_consistency_20261212/next_compile.py compile --out-dir "$run_dir/plan"
python3 -B -S reports/luna_consistency_20261212/next_compile.py verify --out-dir "$run_dir/plan"
```

The compiler writes `plan.json` and `manifest.json` into a **new** directory.
The plan contains every native prompt, request setting, prompt/request-body
digest, prediction and dispatch position. The manifest commits to the exact
canonical plan bytes and frozen source identities. Verification reconstructs
the plan from those sources; editing a plan and recalculating its manifest
does not make the edited plan valid. No module imports the historical replay
or its two-predicate parser.

Before compilation, it checks the published index, all five seals, protocols,
forecasts and decompressed dispatches. The 12 new identifier suffixes must be
distinct across roles and absent from all **1,024 historical jobs** (72 distinct
suffixes). Any collision or unavailable/mutated source stops compilation.
There is no replacement identifier or seed search.

Each repeat is a separate 128-job block. Jobs are sorted within each block by
SHA-256 over the exact UTF-8 key:

```text
{study}/{docket}/{intro}/{heading}/{layout}/{position}/r{rep}
```

`position` is 0–7, with the four predicates varying fastest and equal codes
before different codes. `rep` is 0 or 1. The plan records the frozen Responses
settings and retry/stop policy; it contains no acquisition client. The native
request body is `request_settings` plus `input=job["prompt"]`. Predictions and
the rest of the plan are offline analysis material, outside that request body.

The compiler's source digest is part of plan identity. Replay a saved plan and
its answers with the **same repository commit** that produced it. A changed
compiler, including a formatting change, requires a new plan; do not relabel
old responses with a new plan digest. Local seals commit to content, not an
independent timestamp, provider delivery, or the absence of other calls.

## Rehearse scoring with clearly labelled synthetic answers

Continue in the same shell:

```sh
python3 -B -S reports/luna_consistency_20261212/next_score.py synthetic --plan-dir "$run_dir/plan" --hypothesis rule --out "$run_dir/rule.responses.json"
python3 -B -S reports/luna_consistency_20261212/next_score.py score --plan-dir "$run_dir/plan" --responses "$run_dir/rule.responses.json" --out "$run_dir/rule.score.json"
```

The `synthetic` command also supports `literal_differs`, `ignore_not` and
`not_only`. Its files and the resulting score retain `"source":"synthetic"`.
`confirmed` on such a file confirms a **software fixture**, not a Luna result.
Both commands refuse to overwrite an existing output file. The scorer prints
a compact summary and saves all planned cells, both repeat records, unresolved
reasons, eight-cell patterns and individual contrast pairs.

### Saved-response contract

The scorer accepts a JSON object with these fields:

| Field | Requirement |
|---|---|
| `schema` | `luna-holdout-responses-v1` |
| `study` | Exactly the compiled study |
| `plan_sha256` | SHA-256 of the exact canonical `plan.json` bytes |
| `source` | `synthetic` or `observed`; this is a collector assertion |
| `acquisition_complete` | Boolean declaration that acquisition finished |
| `records` | List of saved outcomes bound by planned job `id` |

Each outcome has `id`, `model`, `status`, `refused` and `text`. A usable outcome
has the exact model `gpt-6-luna`, `status="completed"`, `refused=false`, and one
scalar final text. The collector must preserve only a genuinely single text
as that scalar; if it supplies `text_count`, the value must be integer `1`.
Multiple-output lists, missing metadata, refusals, incomplete responses and
model mismatches remain invalid. Additional provenance fields are retained in
the report but never become scoring features. This adapter does not validate
the collector's HTTP attempt ledger or authenticate provider metadata.

Records may arrive in any order: the scorer binds by ID and repetition, never
by arrival position. A missing record remains in the planned denominator.
Unknown IDs, duplicate IDs, duplicate JSON keys, incorrect plan bindings and
malformed envelopes stop scoring, instead of selecting a convenient answer.

The frozen parser accepts trimmed uppercase `A` or `B`, optionally preceded by
`FINAL:` and whitespace. Bare uppercase markers remain valid under the
published contract; lowercase, punctuation, explanations and other text do not.
Marker-prefixed and bare accepted texts are counted separately.

## Normalization, contrasts and abstention

The scorer parses the rendered law, code relation and response map independently.
It decodes A/B into actual PASS/FAIL, then normalizes **P to the first verdict in
the law and F to the second**. If FAIL is first, actual FAIL therefore normalizes
to P. This is different from using P as an abbreviation for PASS.

The normalized forecasts in equal / different code order are:

| Hypothesis | Equal | Different |
|---|---|---|
| `rule` | PFFP | FPPF |
| `literal_differs` | PPPP | FFFF |
| `ignore_not` | PPFF | FFPP |
| `not_only` | PFPF | FPFP |

A cell resolves only when **both** repetitions are usable and agree on their
symbol. Missing, invalid or discordant repetitions yield `?`, without majority
vote, substitution or content retry. Complete patterns are scored against all
four hypotheses; other and partial patterns remain visible. Full confirmation
requires acquisition complete, all 128 cells resolved, all 16 eight-cell blocks
and all four dockets matching the hypothesis. The primary decision is
`confirmed`, `not_confirmed`, or `abstain`; a complete alternative pattern is
`not_confirmed` for the rule, while incomplete data produce `abstain`.

Each contrast keeps a denominator of 64 pairs. `both_correct` requires both
ends to agree with the written law. `behavior_matches` separately counts a
mere reversal for negation or a mere tie for equivalence. A flipped or tied
pair of wrong answers earns no correct-pair credit. The two sets reuse the
same cells; 256 calls and 128 scored pairs do not create 128 independent trials.
All comparisons are nested within four docket units.

## Regression coverage and expected outcomes

`test_next_score.py` constructs an independent oracle from frozen eight-position
vectors and maps parsed directly from native prompts. It does not use compiler
predictions or the scorer's synthetic helper as its oracle.

| Synthetic response rule | Correct cells /128 | Correct negation pairs /64 | Correct equivalence pairs /64 |
|---|---:|---:|---:|
| `rule` | 128 | 64 | 64 |
| `literal_differs` | 64 | 0 | 32 |
| `ignore_not` | 64 | 0 | 0 |
| `not_only` | 64 | 32 | 0 |
| Complement of `rule` | 0 | 0 | 0 |

The complemented rule still makes all 64 reversals and all 64 ties. This checks
that behavioral shape alone cannot pass. Additional cases cover missing data,
invalid formats, discordant repeats, status/refusal/model errors, mixed block
patterns, reordered answers, collisions, mutated artifacts, and CLI roundtrips.

```sh
python3 -B -S -m unittest discover -s reports/luna_consistency_20261212 -v
python3 -B -S reports/luna_consistency_20261212/next_audit.py --verify-dir reports/luna_consistency_20261212/holdout
```

These checks are included in `make test`, with lint/format checks in `make lint`
and offline replay/audit checks in CI.

## Factor audit and a separate full-cross proposal

The [16-context audit](DESIGN_AUDIT.md) and its
[machine-readable result](design_audit.json) distinguish within-context
predicate comparisons from nuisance-factor interactions. Raw PASS/FAIL advice
is balanced within every layout, but normalized advice is not:

| Layout | First verdict advised | Second verdict advised |
|---|---:|---:|
| A_first | 2 | 2 |
| A_last | 0 | 4 |
| B_first | 2 | 2 |
| B_last | 4 | 0 |

The unrestricted layout × normalized-advice cell-means design has rank **6/8**.
The additive layout + normalized-advice model has rank **5/5**, but its
interpretation assumes no interaction. The complete relation × predicate
crossing within each context preserves the frozen negation/equivalence test.

[Full-cross v2](FULL_CROSS_V2.md) is an **unfrozen, uncollected proposal** with a
separate identity and seed: 4 dockets × 4 wordings × 4 layouts × 2 advisories ×
2 verdict orders × 2 relations × 4 predicates × 2 repeats = **4,096 calls**.
It is not accepted by the v1 compiler or mixed into its 256-call denominator.
Successful predictions under either design would still permit a four-phrase
lookup explanation and would not identify an internal mechanism.

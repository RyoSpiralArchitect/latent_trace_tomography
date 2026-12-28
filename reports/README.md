# Interim findings: predicting a decision is not identifying its cause

English | [日本語](README.ja.md) · 29 December 2026 · [Project](../README.md) · [Evidence requirements](../docs/tomography_readiness.md)

**A model can get every answer right while our prediction about it fails.**
On one [SmolLM2 checkpoint](heading_transfer_20261208/README.md), renaming
an advisory corrected a wrong decision under *exercise* and left the answer
unchanged under *assessment* on 16/16 fresh filings. We forecast the same
two transitions on another 16 filings for Luna. The forecast scored
[0/16](luna_consistency_20261212/README.md). Luna was already correct under
both headings. The failed forecast is as informative as the successful one:
the pattern traveled to new codes on one checkpoint, but not to this endpoint.

The practical result so far is an **output audit**: for a specified set of
inputs we can measure when a decision changes, when it stays put and when
only its printed form changes. We have **not** shown that these measurements
recover an intervention effect on a model from an unseen weight lineage.

## One task, three different questions

A synthetic permit normally passes when two codes match. A note can agree
or disagree with the rule. A separate table tells the model which letter to
print for PASS or FAIL. This lets us distinguish the decision from its encoding.

| Question | Strongest useful observation here | Why it does not settle the next question |
|---|---|---|
| Did the interface return the requested form? | [October Luna](gpt6luna_answer_mapping_20261031/README.md): 112/112 correct decisions but only 86/112 marked answers. | An accepted bare letter is still a format deviation. |
| Can we forecast a new answer? | [Last-digit challenge](weak_projection_checkpoint_20261102/README.md): six predictions fixed before the answers, 6/6 correct. | Applying the written rule or copying the control also got 6/6. |
| Can we estimate the effect of an internal change from text? | [Two references](weak_projection_checkpoint_20261102/README.md) produced identical answers on 40 texts but had cue effects of 9/16 and 12/16. | On those observations a single deterministic estimate must miss at least one value by at least 3/32. A different probe might separate them. |

The last comparison uses a small open-weight assay: count how often an
internal substitution moves an answer toward a donor, minus a matched
control count, divided by 16 pairs. It is not the complete OSS-1 profile.
If no donor and recipient answers differ, this assay is **undefined**, not zero.

## What the interventions and the misses changed

- **Checks with a known answer.** In [Phantom-0, seed 7](../examples/reference_seed7_summary.json),
  the full panel distinguished deliberately constructed routes (accuracy 1.0)
  that the baseline could not (0.5). With the informative probes removed,
  coverage fell to zero. This exercises the estimator and abstention logic;
  the routes were put there by design.
- **When to decline a prediction.** The [first API bridge](output_only_bridge_20261023/README.md)
  issued 0/32 challenge predictions. In the [Mistral run](mistral_bridge_20261029/README.md)
  no reference matched the full observation. Adding [larger references](scaled_reference_screen_20261102/README.md)
  left six candidates on the aligned panel, allowing both answers on every
  conflict. Only after seeing conflicts could we pick one. A [placement change](../successors/oss_reliance_regime_v0/aligned_reference_separator_v1/README.md)
  still left a conflicting pair tied, so the forecast remained an abstention.
- **A narrower interval can still miss.** In the retrospective [nine-anchor comparison](weak_projection_checkpoint_20261102/README.md)
  the strict rule abstained on all nine. A conditional interval covered 3/4
  scored targets; both it and the baseline missed the same target. The
  predeclared no-misses requirement failed. These are not four independent lineages.
- **An intervention is not an API observation.** Transplanting a rejection
  advisory at a [fixed GPT-2 site](advisory_interventions_20261104/README.md)
  flipped 24/24 decisions on one checkpoint and 0/24 on another. In a separate
  [layout test](research_checkpoint_20261202/README.md), reversing the map rows
  reversed all six effect signs; the permit forecast missed all six.
  A change in the internal margin need not flip the winning answer.

## December: what the seven Luna panels count

The [first five](luna_consistency_20261212/README.md) varied headings,
the answer map, conflicts, verdict order and predicates in succession.
[Two new tests](luna_holdout_20261216/README.md) added negation, equivalent
phrases and definitions supplied in the prompt. The primary forecast for
each test was fixed before that test, **not** before the series. These
are selected tasks on one served alias, not a population benchmark.

| Unit | Count | Interpretation |
|---|---:|---|
| Filings | 32 | Different code sets; not independent models |
| Distinct prompt strings | 672 | Byte-identical prompts counted once across panels |
| Questions within panels | 768 | Includes 32 and 64 earlier prompts sent again |
| Generation calls | 1,536 | Two per question; 1,407 responses carried the requested prefix |
| Stable and law-correct decisions | 768/768 | Decode A/B using the applicable map |
| Exact text agreement | 739/768 | The remaining 29 pairs differed in the prefix |

For the glossary test, swapping meanings correctly reversed 64/64 decisions;
reordering rows preserved 64/64 on the same questions. Yet a **post-hoc**
rule can read one definition and infer its opposite for the other term.
It matches 128/128. In that layout the introductory word also predicts how
to encode a true condition. Neither shortcut is evidence that Luna used it.
These are constructive examples of **observational equivalence**: different
procedures make identical predictions on all the inputs we tried.

Recount these seven archives from the checkout root with Python 3.10+.
This reads saved text only. It does not rerun inference.

```sh
python3 -B -S -m reports.december
```

## From a failed screen to a prediction about wording

These are **later** panels, not additions to the seven-panel denominator.
The first two entries report aggregate observations from local records.
Their designs and scorers are here, but the paper's replay does not contain
their responses.

| Test | Result | What changed |
|---|---|---|
| [Four-term screen](four_term/README.md) | One of four pairs disagreed. **0/252 forecasts issued**; accuracy undefined. | The supplement filled missing slots, not the forecast. A proposed concentration of errors did not recur: 0/6 vs 14/194 on previously unsent first presentations. |
| [Row order](row_order/README.md) | With the same filing and the two response-map rows exchanged, else errors were 13/64 at the top vs 10/64 at the bottom. | +3 fell short of the required +8. All 23 errors still occurred on else. |
| [Branch crossover](branch_crossover/protocol.md) | The four wordings had 4, 20, 9 and 0 errors per 64 replies on 32 filings asked twice. | We chose the D− vs I+ contrast **after** this panel, then fixed its prediction before the next panel. |
| [Equivalent wordings](equivalent_guard/README.md) | On 64 new filings D− had 23 errors, I+ had 4. Both used the same verdict order and correct branch. | The directional forecast passed. The filter accepted 48/64 with no observed errors, missing its target of 55. |

[Same Rule, Different Errors](../paper/README.md) includes only the last two
panels. The [later masking analysis](matched_faults/README.md) reuses the same
data. It is not a third prospective experiment.

## What would change the conclusion?

1. **Predict individual replies.** Can a response to an equivalent prompt beat
   both the correct-answer baseline and a matched prompt whose code values
   differ? Commit predictions before sending the target. A tie is not a gain.
2. **Test transfer on open weights first.** Qualify the intervention reference
   with controls. Hold out a whole group of models sharing learned weights.
   From non-conflicting text alone, estimate its reference profile or abstain.
   Lock all predictions before revealing results. The [frozen pilot](../docs/tomography_readiness.md)
   requires, among other checks, mean absolute error ≤0.25 on the semantic-minus-cue
   contrast and ≥10% lower prospective log loss than the stronger global baseline.
   Three groups would establish at most an engineering pilot.
3. **Keep the endpoint claim conditional.** Until that bridge works, report
   measured behavior and unresolved alternatives. Even a successful open-weight
   test would not identify a proprietary circuit. See the [research contract](../docs/research_contract.md)
   and [protocol](../protocols/oss_reliance_regime_v0/protocol.json) for the exact rules.

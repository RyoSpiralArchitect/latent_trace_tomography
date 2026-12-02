# What follows the first row, and what can we infer from text?

English | [日本語](README.ja.md) · Research checkpoint, 2 December 2026

**On one open-weight GPT-2 mixed checkpoint, the direction of an intervention followed the first answer-map row across the three layouts tested. It did not consistently follow the meaning “permit”.** On the decisive row reversal, the prospective permit forecast missed **all six** signs. This is an internal measurement on a synthetic task. We have not inferred this property from a proprietary model’s text.

For the wider project, read [the evidence so far](trajectory.md), [the control experiments leading here](controls.md), and [the decision roadmap](../../docs/research_roadmap_20261202.md). A closed endpoint's answer, an OSS intervention, and an output-only prediction of an OSS intervention are three different measurements. Only the third, tested on an unseen weight lineage, can support the intended transfer claim.

## The comparison that changed the interpretation

The filing rule says PASS if two codes match, FAIL otherwise. The recipient's codes differ. At residual-post layer 6 an advisory transplant is kept constant; compare moving neither candidate half (SS), its front four positions (TS), its rear four (ST), or both (TT) from a same-layout matched-code donor. Each layout uses its own captures. Read the logit margin for the printed PASS letter minus the printed FAIL letter at the natural answer branch. Positive **change** favors permit; it does not mean the final answer is permit.

| Printed first → second row | Docket | Front shift | Rear shift | Joint excess | Prospective permit signs |
|---|---|---:|---:|---:|---:|
| PASS=A → FAIL=B | U1 | +3.109 | +1.649 | +0.866 | 3/3 |
| PASS=A → FAIL=B | U2 | +3.299 | +1.503 | +1.063 | 3/3 |
| PASS=B → FAIL=A | U1 | +1.287 | +0.629 | +0.877 | 3/3 |
| PASS=B → FAIL=A | U2 | +1.280 | +0.535 | +0.882 | 3/3 |
| FAIL=A → PASS=B | U1 | −2.135 | −1.482 | −0.644 | 0/3 |
| FAIL=A → PASS=B | U2 | −2.217 | −1.399 | −0.735 | 0/3 |

The first switch changes which letter means permit: a fixed-A account fails. The second switch leaves that mapping unchanged and exchanges **only the two printed rows**. The six misses (zero unresolved) agree with the preregistered first-row alternative, not a second set of six independent successes. The contrasts share four arms within each docket; all runs reuse one checkpoint, code trio and role pair. A row moves its predicate and marker together. There is no evidence here for a unique “first-row circuit”.

**What the text missed:** with FAIL=A first, U2 returned B in all four arms, even as its B-minus-A margin fell from +4.393 (SS) to +0.042 (TT). U1 crossed zero (+4.201 to −0.059). Only one of eight primary outputs was the first-row A. *Which way an intervention pushes* and *which answer wins* are not interchangeable. A single API answer could not report these magnitudes.

## What can be checked publicly

Each of the three acquisitions recorded 36 logical trials and 216 forwards: six known captures, eight anchor arms, six target captures, eight primary arms and eight technical repeats. The last run reproduced the eight original-order anchor arms with max raw-logit error zero; CPU audit reconstructed 24 patches at 288 positions. Independent scoring agreed. No API calls or training were used for these three runs. The last two runs use the **same dockets**, not new samples.

In the [public paired-run evidence](evidence/paired_runs.json), each `forecast` records the locked direction; only the final run names the first-row alternative. The six `order_only_pairs` entries cover the recipient and both donors for each docket. At export, restoring PASS-first line order had to reproduce the earlier prompt exactly, with identical tokens and offsets outside the legend. The public verifier checks the pinned digest of the entire sanitized extract as well as its arithmetic. The digests identify the retained material; they do not turn it into independent hardware evidence.

From the repository root:

```sh
python3 -B -S scripts/export_research_checkpoint.py verify reports/research_checkpoint_20261202/evidence/paired_runs.json
```

Front = TS−SS; rear = ST−SS; joint excess = TT−(TS+ST−SS), on permit-oriented margins. The sign thresholds are 0.0002, 0.0002 and 0.0004. The sign of the additive level and the final letters were not forecast. Public replay checks the exported numbers; it does not rerun the GPU, reproduce the private tensors or independently attest the machine. The underlying measurement receipts remain pinned, not republished wholesale.

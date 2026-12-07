# Predicting when a heading changes the answer
English | [日本語](README.ja.md) · 8 December 2026 (JST)

**On 16 fresh synthetic permit cases, one fixed SmolLM2 mixed checkpoint recovered the correct answer after a heading change under `exercise`, and did not change its answer under `assessment`. Both predictions held on every case.** The forecast was about decoded letters on one layout, not about how the model reached its decision.

| Introductory word | Original heading: Advisory ribbon | Renamed heading: Reference note | Forecast before acquisition |
|---|---|---|---|
| `exercise` | B (wrong), 16/16 | A (correct), 16/16 | B → A only |
| `assessment` | B (wrong), 16/16 | B (wrong), 16/16 | A → A **or** B → B |

All prompts printed FAIL=A first and PASS=B second. The candidate and required codes differed, so the rule and truthful advice both indicated FAIL. The advisory stayed in the same place. The original-to-renamed contrast changed only its heading; the cross-introduction contrast changed only one word. The predicted unit was a **pair of transitions on the same new code**. Predicting an unchanged answer under `assessment` did not mean predicting B specifically. The 64 distinct prompts each ran twice: 128 responses, 768 physical forwards, 64/64 stable repeat pairs.

The configuration was **selected after** the two discovery codes below. Those cases do not count toward 16. The local [forecast](evidence/pair/forecast.json) was recorded at 01:11:42 JST, and its digest was included in the [opening record](evidence/pair/opening.json) at 01:11:58. This is a hash-linked local forecast, **not** an externally timestamped preregistration. See the [protocol](evidence/pair/protocol.md), [per-code scores](evidence/pair/score.json), and [independent raw-text regrade](evidence/pair/independent.json).

## Where the broader predictions stopped

| Question | What was measured | What did not follow |
|---|---|---|
| Does the GPT-2 mixed row-order effect survive the fourth letter assignment? | On the same U1/U2 dockets, FAIL=B first, PASS=A second: 6/6 precommitted signs in the first-row direction; 36 trials, 216 forwards. All four layouts now favor the first row across 24 *descriptive*, related contrasts. Only the last six were new first-row forecasts. [Fourth-cell forecast](evidence/fourth/forecast.json) · [December 2 controls](../research_checkpoint_20261202/README.md) | These are directions of internal intervention effects, not forecasts of final letters or 24 independent replications. |
| Can truthful weak answers support a forecast of a later conflicting answer on an OSS reference? | 288 development + 384 held nonconflict responses from six checkpoints. Of 12 checkpoint × held docket/template signatures, seven matched neither other development family; five matched one; none matched both. The [forecast ledger](evidence/weak/forecast.json) locked **96 abstentions**. | No held conflict was generated. Accuracy and baseline advantage are undefined, not zero. |
| Did the same directional heading flip recur across families? | The previous truthful panel had 6/96 flips. On two new code payloads crossed with two introductions there were **9/192** flips (6 away from the rule, 3 toward; 183 unchanged). All 384 repeat pairs were stable. **0/48** checkpoint × slot combinations reached the fixed 3-of-4 same-direction rule, hence no cross-family qualifying contrast. [Protocol](evidence/screen/protocol.md) · [Gate](evidence/screen/gate.json) | The screen stopped *before* any target forecast or reveal: **192 planned slots never entered forecasting**. They are not another 192 locked abstentions. SmolLM2 mixed on FAIL/B/FAIL was a retrospective lead only until tested on fresh codes. |
| Was a continuous OSS causal profile transferred to an unseen weight cluster? | Of 27 site selections in the archived nine-anchor discovery, three codebook sites fell below 6/8: GPT-2 mixed and surface 5/8 each, SmolLM2 surface 4/8. Every one of the three whole-cluster holdouts therefore contains an unresolved development reference. [Fold table](evidence/reference_folds.json) · [Readiness rules](../../docs/tomography_readiness.md) | No transfer fit, held label read, MAE or challenge log loss. Passing site stability alone would not establish the other reference gates. |

## Replay without inference

From the repository root, run:

```sh
python3 -B -S reports/heading_transfer_20261208/replay.py
```

Only Python's standard library is needed. The four gzip-compressed natural-answer tables contain the original JSON-lines records, compressed losslessly; the verifier checks their **decompressed** SHA-256 digests against the receipts. It reconstructs the fourth-cell margins from recorded branch logits, counts other-family matches and heading transitions from decoded text, checks the three reference folds, and regrades the 16 paired predictions from the actual dispatched prompts and replies. Raw device journals, weights, activation tensors and host-specific acquisition programs are not distributed. Replay validates the archived observations and their bindings; it does not independently reproduce model inference.

Replay also verifies that the forecast names the frozen parent panel, all 48 new docket/code suffixes are distinct and none appears in the three published predecessor panels. That is a public-panel check, not an independent audit of training data.

**What transfers so far:** the paired prediction held across new *code values* on one checkpoint, one answer map, two introductions and two headings. A, first row, and FAIL coincide; rule use, advice following and a preference for a letter cannot be distinguished here. No new closed-endpoint calls are part of this checkpoint. A later API comparison is a separate behavioral forecast, not a test that a closed model shares SmolLM2's internal mechanism.

# Fully crossed v2 proposal — no collection

This separate proposal addresses the missing layout × normalized-advice cells.
It does not change `next.json`, its 256-call denominator, or any v1 result.
The machine-readable proposal is [full_cross_v2.proposal.json](full_cross_v2.proposal.json).

Within each of four new dockets, independently cross:

| Factor | Levels |
|---|---:|
| Wording (2 intros × 2 headings) | 4 |
| Layout (FAIL symbol × row) | 4 |
| Actual advice (PASS / FAIL) | 2 |
| First verdict in the law (PASS / FAIL) | 2 |
| Code relation (equal / different) | 2 |
| Predicate (the same four frozen phrases) | 4 |
| Repetition | 2 |

This gives 64 contexts per docket and 256 contexts: **256 × 8 cells × 2 repeats
= 4,096 calls** (2,048 cells). This proposal makes zero live model calls.
Every layout has both normalized advice values at each wording and verdict order.
The full grid enables matched comparisons of nuisance factors and their
interactions over these selected levels. There are 1,024 negation pairs and
1,024 equivalence pairs, sharing cells and still nested in four docket units.
Crossing factors does not create more independent dockets.

Use the proposal's new seed. Check its 12 identifier suffixes against one another,
all five historical dispatches, and all 12 suffixes compiled from frozen v1.
Stop on a collision; do not search for a replacement seed after exposure.
The dispatch key includes raw advice and first verdict, so the additional
contexts have distinct identities. Sort two separate repetition blocks of 2,048
prompts by the full SHA-256 key specified in the JSON.

Before collection, review and freeze this separate version, the complete prompt
template, settings and retry/stop policy; then compile and seal its dispatch and
predictions. The v1 compiler intentionally does not accept or execute this
proposal. Four-hypothesis normalization and correct-endpoint pair scoring can be
carried forward, but v1 and v2 must have separate acquisition, denominators and
reports. A matching four-phrase pattern still permits a phrase-lookup explanation
and establishes no internal circuit attribution.

## 日本語

4 docket × 4 言い回し × 4 配置 × 2 助言 × 2 判定語順序を独立に交差させ、
各文脈に 2 関係 × 4 述語 × 2 反復を置く、4,096 回の別版提案です。
新しい seed を使い、既存 5 dispatch と v1 の識別子との衝突を検査します。
未凍結・未収集であり、v1 の欠けた条件を事後に補充した結果として混ぜません。
母集団や内部機構への推論は引き続き制限されます。

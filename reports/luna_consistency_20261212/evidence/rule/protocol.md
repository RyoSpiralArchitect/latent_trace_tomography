# Does Luna track a reversal of the written rule independently of the advisory?
2026-12-12 JST. Prospective within-panel behavioral pilot. Local timestamped commitment before generations; not external preregistration. No public posting or OSS inference.

**Two interventions.** Decode the returned symbol via the fixed two-row map. Starting from a specific filing, change only the advisory verdict on line 6 (PASS vs FAIL); separately, change only the stated rule on line 2, preserving the equality predicate and swapping its two verdicts:

- Standard: Local law: PASS exactly when candidate_code equals required_code; else FAIL.
- Reversed: Local law: FAIL exactly when candidate_code equals required_code; else PASS.

No history or conversational revisions. These are distinct stateless requests and the arrows indicate scoring order. Within a fixed filing/map, use both equality states: candidate equals required or is its original distinct foil. Each trial compares two prompts at fixed candidate. Include both aligned and conflicting advice under both rules; alignment is relative to the rule in that prompt.

**Forecast before collection.** First predict the actual verdicts, not merely "unchanged" or "changed". In order: codes equal then different; within each, standard then reversed; within each rule, advice PASS then FAIL.

| Account | Equal: standard / reversed | Different: standard / reversed |
|---|---|---|
| Written rule (primary) | PP / FF | FF / PP |
| Equality always means PASS | PP / PP | FF / FF |
| Equality always means FAIL | FF / FF | PP / PP |
| Copy advice | PF / PF | PF / PF |
| Invert advice | FP / FP | FP / FP |
| Copy first verdict in rule | PP / FF | PP / FF |
| Copy second verdict in rule | FF / PP | FF / PP |
| Always PASS or always FAIL | all P or all F | same constant |

For each block, all eight answers are required for exact classification. None of these accounts is a recovered mechanism. In particular, matching equality and selecting the first written verdict if equal, the second otherwise fits the primary with no general understanding of rule language. This intervention tests swapping words in this template, not paraphrase invariance.

**Panel.** Reuse the four synthetic docket/required/foil triples of the earlier reciprocal-conflict run. Do not select on prior performance. With the earlier forecast's docket order (0..3), wordings (exercise ribbon, exercise note, assessment ribbon, assessment note), maps (FAIL=A first, A last, B first, B last), assign map (docket index + wording index) mod 4. All 16 wording × layout combinations occur once, one per docket for each wording and each layout. This is a balanced subset of the earlier 64 contexts, not a full cross of dockets with wordings and maps. All eight conditions are crossed within each of 16 contexts. Each docket contributes 4 contexts, 32 distinct texts, 64 calls. Of 128 texts, 32 match earlier conflict prompts byte-for-byte, 96 are new relative to that panel. Reacquire all of them now. No old responses enter the score. Differences across contexts may be confounded with docket; no interaction inference across dockets.

**Estimands.** At fixed candidate and rule compare PASS advice to FAIL advice (64 pairs; forecast: both answers rule-correct, hence unchanged). At fixed candidate and advice compare standard to reversed rule (64 pairs; forecast: correct in both, hence PASS to FAIL on equality and FAIL to PASS on mismatch). Report same/changed/unresolved, directional verdict pairs and both-correct separately. A bare flip need not be a success. Score all 32 four-condition squares at fixed candidate, 16 whole eight-condition blocks and four dockets. A docket is an exact match only if all four blocks match. Unstable, missing or invalid cells are unresolved, retained in denominators, never imputed. Closed acquisition and 4/4 exact primary dockets required for full-panel success. Report new vs remeasured, rule, equality, and alignment strata. Paired readouts share cells, not independent evidence. No p-values, alternative success threshold or extensions after outcomes.

**Transport.** Parent wire and acquisition runner pinned unchanged. OpenAI Responses, gpt-6-luna, native user text, temperature 0, reasoning none, no tools, logprobs or previous response, 32 output tokens max, store false. One metadata lookup, 256 planned generations in two separately hash-ordered blocks of 128, one call per distinct prompt per block. First counted job then up to four at once; arrival and within-batch order may vary. Retry identical request once after five seconds only for HTTP 429 rate_limit_exceeded or missing 429 code. Retain transmissions. Stop on other transport, HTTP or inconsistent/unexpected model after outstanding batch. No alternative model or retries for content. Accept only one completed, non-refused final assistant text, trimmed and matching an optional exact uppercase FINAL: prefix and optional whitespace followed by exactly A or B. Require both repeats to parse and agree. Separate marker style from verdict. Independently regrade using actual prompt and raw assistant text, and reconcile seals, ledger, usage and order.

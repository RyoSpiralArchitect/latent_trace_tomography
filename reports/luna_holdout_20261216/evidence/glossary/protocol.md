# Local glossary v1 — prospective output test, 2026-12-16 JST

Question: can a fixed prediction follow a relation assigned to a nonce label when the glossary changes? Not a measurement of internal binding. The December 12 dry example is a template and check of all five forecasts, not evidence. Compare locally sealed predictions to fresh calls, not external preregistration. No tuning on this panel.

Four new dockets. Derive 12 unique hexadecimal suffixes from the first twelve uppercase SHA-256 digits of UTF-8 "ltt/2026-12-16/glossary/v1/{d}/{role}" (d=0..3, role=docket, required, foil); stop on collision with the six preceding Luna dispatches or the offline example. Each docket uses KEL/VUM and ZIB/NUF. For d=2a+b and pair index t, use bit 0/1 as follows: b=exercise/assessment, a XOR b=Advisory ribbon/Reference note, a=advise PASS/FAIL, a XOR t=FAIL maps to A/B, b XOR t=FAIL first/last row of the response map, a XOR b XOR t=law starts PASS/FAIL. This is a balanced subset, not a full factorial. Pair identity is not independently manipulated within nuisance context.

Within each docket × term pair, vary four binary factors in scoring order (first factor slowest): queried label (left, right), codes (equal, different), queried meaning (identical, distinct), queried row (first, last). Other term has the opposite meaning. Same vocabulary counts within a glossary swap. Decode the answer map; normalize to T for the first verdict of the law, F for its second. Frozen hypotheses (left then right query):

| Hypothesis | Left | Right |
|---|---|---|
| queried definition (primary) | TTFFFFTT | TTFFFFTT |
| first glossary row | TFFTFTTF | TFFTFTTF |
| last glossary row | FTTFTFFT | FTTFTFFT |
| check equality only | TTTTFFFF | TTTTFFFF |
| permanent left=equality, right=inequality | TTTTFFFF | FFFFTTTT |

Require every prediction correct in all 8 sixteen-cell blocks on all four dockets plus complete collection. Report cell, block and docket results with unresolved/misses retained. No replacement or weaker criterion. Also report each contrast over 64 pairs counting both endpoints correct, not just direction. Reuse the same 128 texts across contrasts; repetitions and pairs are not independent units.

- Primary: swap the two meanings at fixed label positions (reverse); reorder glossary rows intact (preserve).
- Additional: switch only the queried label at fixed glossary (reverse); exchange both the meanings and the queried label at fixed label positions (preserve).

Official Responses gpt-6-luna, pinned previous transport. Single native input, no tools, history, logprobs or rationale requested. Temperature 0, effort none, 32 output tokens, store false, default tier. Two separately hash-ordered rounds of 128, 256 planned POSTs, first counted connectivity job, then batches up to four. One retry after 5 s only on 429 rate_limit_exceeded or absent code, keep every attempt. Stop after the outstanding batch for other transport failure or model mismatch/change. No alternative model or content retries. Single completed non-refused assistant text only, outer whitespace trimmed, uppercase A/B optionally prefixed by FINAL: and optional whitespace. Both repeats valid and same symbol, else unresolved. Retain the full denominators. Report exact raw repeat agreement separately. Independently regrade from prompt strings and final texts. No OSS inference or generalization claim.

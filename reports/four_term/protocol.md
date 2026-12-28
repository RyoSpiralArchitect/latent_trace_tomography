# Four-term glossary v1 · forecast contract · 16 December 2026

This is a local design commitment, not an external preregistration or permission to call an API.
It was designed after the two-term results. No four-term target answers enter selection.
The target for any separately approved collection is the Luna alias and settings in
[freeze.json](freeze.json). Use isolated single-prompt inputs without examples, tools, prior
history, probabilities or rationale requests. Record actual served version and stop on a
change or failed acquisition. Preserve every attempt and unfilled slot; no content retries,
case replacement, threshold changes or substitution of another endpoint. If a separate
transport protocol is needed, lock it before sending. Only send the prompt, never a case ID,
prediction, control label or digest. Do not send anything on the basis of this document.

## Two endpoints, fixed in advance

1. **Behavior (all 256 questions).** Predict exactly the response-map letter obtained by
   applying the queried definition and written law. Require 256/256 stable hits, all 64
   in each of four filings, and a strict lead over every named shortcut within each filing.
   This positive result would rule out those exact shortcuts on this panel. The written
   law is an identity comparator, not a rival beaten by this forecast.
2. **Incremental prediction (252 questions).** Use just the two final texts on each of
   four specified screen prompts to select a forecast or abstain. Save the predicted
   letters and retain the commitment digest **before** exposing any other answers.
   Score on the remaining 252 only. Report issued fraction, hits / 252, hits / issued
   (null at zero coverage), and signed lead over always applying the written law.
   Exact forecast requires 252/252 hits. Added value requires full coverage, no unresolved
   pairs and strictly
   more hits than the written law; a perfect tie is not a win. Report both tests even if
   one fails. A failed gate does not select a new screen or policy.

These are deliberately different questions. If every answer obeys the written law, no
predictor can beat that baseline. A future study of incremental value needs a different,
independently selected setting where errors are plausible. No inference about internal
states, calibrated risk, model families or deployment readiness follows here.

## Design

For each of four fresh synthetic filings, independently cross six binary factors in order:
query row 2/3, row 2 distinct/identical, row 3 distinct/identical, codes different/equal,
exercise/assessment, true condition mapped to A/B. The two middle words can be synonyms.
Outer rows stay fixed and opposite. Rotate KEL, VUM, ZIB, NUF across filings. For filing
index 2a+b, the first row means identical iff a=1; law starts FAIL iff a XOR b; response
map lists PASS first iff b=1; advice says FAIL iff a=1; heading is Reference note iff a XOR b.
These between-filing properties are *not* independently identified. Filing is the reporting
block; 256 texts, paired contrasts and repeats are not independent models.
[Source](design.py) specifies suffix derivation, exact prompts and all predicted letters.

Besides the primary, compare four readers that use just one definition (invert it if
asked about another label), the prior introductory-word encoder (true maps to B under
exercise or A under assessment), its combination with the first-row reader, advice,
equality alone, and constant A or B. These are deterministic policies, not an exhaustive
account of possible procedures. In particular the other middle word, distribution of
definitions, and the query can enable unlisted strategies.

## Screen, collection and scoring

Take the first separating tuple in generator order, one question per filing, with at
least two bits of distance between the primary and every rival. Drop duplicate
prediction rows within filing before the Cartesian search. Four binary answers are
necessary for 11 distinct signatures; four suffice in this grid. This does not imply
robustness to noise. The screen is unbalanced by design; the full factorial is not.
The screening stage may itself include conflicts. This is not the OSS-1 weak-only test.

Collect screen first (8 slots), then after commitment the complement (504 slots), even
for abstention if authorized. Within each stage, two rounds; within round, increasing
SHA-256 of UTF-8 job ID. Score only matching valid symbols across repeats: uppercase
A/B, optionally prefixed by FINAL: and whitespace, trimming outer whitespace. Missing,
invalid and disagreeing pairs stay unresolved, not hits. Any unresolved screen or
unlisted pattern abstains for the whole complement. Do not use a nearest neighbor.
Report exact text agreement separately. A stopped run is incomplete, not evidence that
the model abstained. The scorer cannot attest provider, timing or delivery.

For matched pairs require both symbols correct. Switching which middle word is asked
flips only for opposite meanings. Changing the queried meaning, code match or response
map flips the symbol; changing the other meaning or introduction preserves it.
Exchanging opposite middle meanings flips it. A map flip changes the symbol, not the
verdict. All contrasts reuse the same panel and are diagnostics, not extra trials.

# When should the answer change? Five Luna panels

[日本語](README.ja.md) · [Next test, fixed before collection](next.md) · [Evidence index](evidence/index.json)

[Offline holdout compiler, scorer and allocation audit](holdout/README.md)

The [SmolLM2 mixed prediction](../heading_transfer_20261208/README.md) had
**0 hits in 16 Luna dockets**, even though Luna answered every question correctly.
We then tested competing predictions. On the last panel the verdict
reversed when the predicate changed, but stayed the same when we also exchanged
PASS and FAIL in the law. This is a behavioral baseline for a new prediction,
not a diagnosis of how either model computes.

## What each comparison eliminates

Each synthetic permit lists two codes, a conditional law, a nonbinding advisory
and a two-row response map. A/B are printed symbols. P/F below mean PASS/FAIL
after decoding the map. Each cell requires two valid calls agreeing on the symbol.

| Panel and local protocol | Complete observations | What was still possible afterwards |
|---|---|---|
| [Heading](evidence/heading/protocol.md): ribbon → note under exercise and assessment | All 16 dockets gave AA / AA. Exercise B→A: 0/16. Assessment unchanged: 16/16. Joint: 0/16. | FAIL was A, first, and advised. There was no initial error to repair. |
| [Mapping](evidence/mapping/protocol.md): FAIL A first, A last, B first, B last | AABB in 16/16 wording blocks on four new dockets. Neither fixed A (AAAA) nor first row (ABBA) matched a full block. | Always FAIL or copy the truthful advice. |
| [Conflict](evidence/conflict/protocol.md): matching codes advised FAIL, unequal codes advised PASS | PF in 64/64 pairs on another four dockets. | Always invert advice. |
| [Rule](evidence/rule/protocol.md): vary advice and verdict order separately | Changing advice preserved the correct verdict in 64/64 pairs. Swapping verdict order reversed it in 64/64. All 16 blocks: PPFFFFPP. | Pick the first verdict on equality and the second otherwise, ignoring the predicate. |
| [Predicate](evidence/predicate/protocol.md): equals ↔ differs from | Predicate alone: 64/64 correct reversals (32 PF, 32 FP). With verdict order also reversed: 64/64 correct ties (32 PP, 32 FF). All 16 blocks: PFFP / FPPF; predicate-blind PPFF / FFPP: 0/16. | A lexical switch on “differs” can still fit every cell. |

Count individual symbols separately from complete mapping blocks: FAIL-mapped
matched 64/64 symbols; fixed A and first row each matched 32/64. In the
conflict pairs **both the candidate and advice changed**. Only the following
rule panel isolated advice and ruled out consistently inverting it.

For example, with equal codes, “PASS exactly when … equals …; else FAIL”
gives PASS. Replacing *equals* by *differs from* gives FAIL. Swapping the
two verdict words as well gives PASS again. The comparisons reuse the same
answers; these are not 128 independent trials. Both ends must be correct.

## Scope and evidence

- December 8–12, 2026, one Responses endpoint (`gpt-6-luna`), native English
  text, no conversation history or logprobs. Each panel was locally sealed
  before its calls. Later questions were motivated by earlier results.
- 128 + 128 + 256 + 256 + 256 = 1,024 generation calls, 512 within-panel
  cells, **416 distinct prompts on 24 dockets**. The last three panels share
  four dockets. The last two use 16 selected wording/map contexts, not the
  full nuisance-factor grid. They remeasured 32 and 64 earlier prompts,
  respectively, without reusing answers.
- All 512 cells resolved and agreed with the written law. Of the 1,024
  texts, 955 included the FINAL: prefix and 69 were bare letters. Correct
  verdicts are not evidence of strict format compliance or evidence that
  the original heading forecast worked.
- No estimate of a population rate, hidden trace, shared circuit or OSS
  causal profile. The next hurdle is prediction beyond a literal trigger;
  a reference matching an obvious rule alone earns no attribution.

## Offline replay

From the repository root, using only the Python standard library:

```sh
python3 -B -S reports/luna_consistency_20261212/replay.py
python3 -B -S -m unittest discover -s reports/luna_consistency_20261212 -v
```

The replay checks the pinned index, local chronology and file hashes, parses
the prompt grid and map, and scores exact final texts by synthetic job ID.
Gzip hashes refer to decompressed bytes. Dispatch order is the plan, not
arrival order. Private ledger and runner digests are commitments only:
the public replay cannot authenticate provider delivery, private timestamps
or the absence of other calls. It needs no API key and sends nothing.

# Prospective test: same meaning or same word?

[日本語](next.ja.md) · [Specification](next.json) · [Prior results](README.md)

**Design only at merge.** Test four new filings after publication. No old
predicates, no choice of wording based on these answers. We want to know if a
prediction follows a relation across wording changes. We do not need to
identify a circuit to test that prediction.

## A single test with four forecasts

Within a context keep verdict order, advisory, mapping and identifiers fixed.
Compare equal codes first and unequal codes second. For each relation use,
in order: **is identical to**, **is not identical to**, **is distinct from**,
**is not distinct from**. Use the [predicate panel](evidence/predicate/protocol.md)
template, replacing the predicate between candidate_code and required_code.
Decode A/B by the response map. **Here only**, normalize P to the first verdict
in the law and F to the second. If FAIL comes first, invert decoded P/F.

| Frozen forecast | Equal / unequal (normalized) |
|---|---|
| Apply the written relation and its negation (primary) | PFFP / FPPF |
| Treat only the absent literal “differs” as reversing equality | PPPP / FFFF |
| Read identical vs distinct but ignore not | PPFF / FFPP |
| Reverse equality only for not | PFPF / FPFP |

Require all 16 eight-cell blocks on all four dockets, with acquisition complete.
For negation (positions 0↔1 and 2↔3 within each relation), count correct
reversals. For equivalent phrases (0↔3 and 1↔2), count correct ties. Require
both ends correct, over 64 pairs per contrast using the same cells. Keep
other patterns and unresolved cells. No post-hoc threshold or replacement.

## Reproduce the panel

- For d = 0…3, each suffix is the first 12 uppercase hexadecimal characters
  of SHA-256 over UTF-8 `{seed}/{d}/{role}` from next.json. Prefix docket
  with DOC-, required and foil with REQ-. Check all 12 suffixes are distinct
  and unused across the five published dispatches. Stop on collision.
- Use the four wordings w in listed order (canonical = Advisory ribbon,
  reference = Reference note). Index FAIL's symbol/row with (d+w) mod 4.
  Advise PASS if (d+2w) mod 4 < 2. Put PASS first in the law if d mod 2
  equals floor(w/2). Otherwise use FAIL. This is a balanced subset, not
  an estimate of every interaction.
- Two stateless blocks of 128 native prompts. Sort within each by ascending
  SHA-256 of `{study}/{docket}/{intro}/{heading}/{layout}/{position}/r{rep}`
  (zero-based position 0…7, rep 0 or 1). Seal dispatch and predictions before
  generation. Same Responses settings, scoring, stop and retry policy as
  [predicate](evidence/predicate/protocol.md): 256 planned calls, no retries
  for content, no fallback. A missing, invalid or discordant repeat is unresolved.

## Where this leads

First require predictable changes and invariances on fresh inputs. If this
test fails, keep the failed contrast and investigate it separately. If it
passes, a four-phrase lookup still fits. Next, swap the definitions of novel
terms while holding the question fixed. Only return to OSS attribution when
a preselected reference makes a distinctive, prospective prediction beyond
the written-rule baseline. Otherwise report behavior and abstain. This does
not change an OSS-1 estimand or unlock a frozen stage.

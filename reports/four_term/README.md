# Four questions to choose a forecast

English | [日本語](README.ja.md) · [Interim findings](../README.md) · [Forecast contract](protocol.md)

Can four answers forecast the next 252? **The screen abstained.** One pair of
replies disagreed, leaving `?AAB`. We issued **0/252** predictions, so neither
forecast accuracy nor gain over the written law is defined. The 475/512
correct answers after the supplement describe model performance, not forecast
hits. The [study history](../README.md) reports this as a local result. This
offline tool provides the design, not the private response log.

## A concrete result and its limit

On the [already observed two-word Luna archive](../luna_holdout_20261216/README.md),
the four letters `BAAA` leave **five** explanations in agreement. All five also
match the other 124/124 answers. Following the law scores 124/124 too. This is
retrospective compression, **zero extra hits**, not blind transfer. We chose the
first one-question-per-filing tuple preserving every distinct predicted vector,
not by checking model hits. Some rival rules were invented after seeing the archive.
We count the written law as an alias of the primary, not a sixth explanation.

In the new design, a glossary has four rows. Ask about either middle word. Vary
their meanings independently (including synonyms), code equality, introduction
and answer mapping. Rotate the words across four filings. Previously, reading
one definition and reversing it for another word was enough. Now that shortcut
fails on synonyms. Each of four previously tied shortcuts disagrees with the
primary on 128/256 questions. This is a property of the **prediction table**.

## A minimal screen, not an identification theorem

| Rule | Predicted symbols |
|---|---|
| Apply the queried definition and law | BAAB |
| Use one row and invert for other words (rows 1 to 4) | ABAB, BBAA, AABB, BABA |
| Use the introduction to encode the answer | AABA |
| Combine the first-row and introduction shortcuts | BBBA |
| Follow advice / test equality alone | ABAA / ABBA |
| Always A / always B | AAAA / BBBB |

With three binary answers there are at most eight signatures. Four suffice
for these eleven fixed, noiseless policies. Even 64 questions on **one**
filing distinguish only ten. The primary signature differs in at least two
positions from each rival; some rivals differ by one. A repeat disagreement,
missing answer or absent signature means abstention. An unlisted procedure
can mimic a listed one, and behavior can change after the screen.

## Run locally

From the repository root with Python 3.10+ and no dependencies or API key:

```sh
python3 -B -S -m reports.four_term
python3 -B -S -m reports.four_term archive
python3 -B -S -m reports.four_term backtest
python3 -B -S -m reports.four_term demo
```

The first command verifies the design and reports both panels separately.
`archive` compares saved answers, including wins and losses **only where
predictions differ**. `backtest` replays the four-example comparison above.
`demo` is a synthetic instrument test: all eleven fixed policies give 252/252
on their own held-out questions. This follows by construction. A reader using
only row 2 gains 62 hits over the law if it persists. If it switches to the
law after the screen, the same forecast loses 62 hits (see the [tests](../../tests/test_four_forecast.py)).

### Audit separately supplied text

These are **three separate stages**, not a script that collects data.
`prepare` writes a new directory containing two dispatches, all forecasts and
the freeze. For the other commands, supply JSON arrays of
`{"id":"<job ID>","prompt_sha256":"<from dispatch>","text":"FINAL: A"}`.
Use the IDs and digests from `screen.json` for `first.json` (8 slots) and
`challenge.json` for `later.json` (504). Omit missing slots or use null text.
Do not pass provider records or secrets. After `commit`, retain its printed
`commit_sha256` separately as `COMMIT_SHA256` **before** collecting the challenge.
`score` verifies that pin. It cannot prove collection order or authenticity.

```sh
python3 -B -S -m reports.four_term prepare work/four-term-v1
python3 -B -S -m reports.four_term commit work/four-term-v1 first.json
python3 -B -S -m reports.four_term score work/four-term-v1 first.json later.json --pin "$COMMIT_SHA256"
```

## Milestones and stop rules

At every new panel, record these together. After **two diagnostic panels**,
either test the best forecast on a fresh filing template or report the blocker
before splitting another factor. Do not retry until a gate passes.

1. **Behavior:** 256/256 stable hits, ahead of each specified shortcut in all
   four filings. Report all mismatches and unresolved pairs, even on failure.
2. **Predictive value:** separate the four screening questions from the other
   252. Report coverage, hits, baseline and incremental hits. A perfect tie
   supports accuracy, not lift. If tied, the next target is a fresh setting
   where errors are plausible, chosen before seeing answers.
3. **Transfer:** a reproducible gain needs fresh tasks. For intervention
   attribution, return to the [independent-lineage gates](../../docs/tomography_readiness.md).
   This screen includes conflicts; it cannot substitute for that weak-only test.

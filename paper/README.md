# Same Rule, Different Errors

English | [日本語の検算ガイド](README.ja.md) · [Zenodo · v1.0](https://doi.org/10.5281/zenodo.25676620) · [Reproduction guide](REPRODUCE.md)

**Predicting model errors across equivalent wordings of a binary decision rule**

Ryo Higa · SpiralReality / Enginee Inc. · English preprint, 27 December 2026

A glossary says whether a made-up term means *distinct* (D) or *identical* (I).
The rule tests whether the relation holds (+) or does not hold (−). We swap the
two verdicts when needed to preserve the answer for both possible code relations.
For example, “not distinct” and “identical” both test equality.

| Question on 64 new filings | Observation | Decision |
|---|---|---|
| Which wording produces more errors? | D− 23, I+ 4. Only D− wrong: 22; only I+ wrong: 3; both wrong: 1; both right: 38. | The difference was positive in all four templates (+8, +7, +2, +2). |
| Can a check preserve enough correct first answers? | 48 accepted, 0 wrong among them, 16 deferred. Only 53 starts were right. | The target of at least 55 accepted and no extra wrong releases was unreachable on these starts. |

The filter recovered four of nine correct answers deferred by the first
check, one short of the required half. The four-rate predictor beat four specified alternatives on error probability,
not on the number of symbols predicted correctly. A definition-only predictor
added **after scoring** captured 76.2% of the gain over a constant. These are
observations of one endpoint, not evidence about its internal computation.

## Reproduce from the repository root

Python 3.10+, standard library only. The first command checks the paper;
the second checks a [subsequent exploratory analysis](../reports/matched_faults/README.md).

```sh
python3 -I -B -S paper/replay.py
python3 -I -B -S reports/matched_faults/retrospective.py
```

Run `make replay-paper` for the independent reconstruction and both test suites.
The [manifest](REPLAY-SHA256SUMS) lists the original companion inputs, including
the two protocols and the license. The protocols were locked locally, not
externally registered. The [timeline](timeline.json) retains both supplements
(59 + 197 and 319 + 1). The table allows recovery of normalized binary choices,
not service logs. See [component licenses](RIGHTS.md) for CC BY 4.0 study materials
and AGPL-3.0-only code. This navigation page and the later analyses are outside
the deposit.

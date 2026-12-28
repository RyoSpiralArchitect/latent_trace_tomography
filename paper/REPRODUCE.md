# Same Rule, Different Errors — replication companion, public version 1.0

Ryo Higa · SpiralReality / Enginee Inc. · [Component licenses and attribution](RIGHTS.md)

This is an offline replay of a fixed synthetic study, not a way to ask a provider for fresh responses. No API key, installed packages, model files or internet connection are required to check the numbers. Keep the two sibling `reports/` directories: the tests check both protocol digests.

## Quick check

From `paper/`, with Python 3.10+ and assertions enabled:

```sh
shasum -a 256 -c REPLAY-SHA256SUMS
python3 -I -B -S reconstruct.py
python3 -I -B -S replay.py
python3 -I -B -S review_analysis.py
python3 -I -B -S test_paper.py
python3 -I -B -S test_review.py
```

On Linux, `sha256sum -c REPLAY-SHA256SUMS` also works. To see the exact example in Appendix A, run `python3 -I -B -S reconstruct.py --show t0-0111/start`. To inspect rather than compare an analysis, append `--stdout` to either replay script (`replay.py` or `review_analysis.py`). To typeset the English text separately, use Tectonic on [wording.tex](wording.tex), or XeLaTeX twice, with the other TeX files alongside it. Installing TeX dependencies may require network access.

## What to compare

| Paper | Target and denominator | Check |
|---|---|---|
| Fig. 1, Tables 1–2 | D− only / I+ only / both / neither wrong = **22 / 3 / 1 / 38**, 64 filings | `replay.py`, both test suites |
| Table 3 | Four rates, constant, definition, additive: **7652, 8499, 7854, 7777** divided by 65536, on the same 256 outcomes | `replay.py`, `review_analysis.py` |
| Table 4 | **48 right, 0 wrong, 16 deferred**, 137 policy calls. Four of nine correct deferrals recovered. The five-part target failed. | `replay.py`, `test_paper.py` |
| Table 5 | No shared error on either D pair or the inequality S pair. Consulting S on *all* D disagreements admits one error. | `summary.json`, `review_analysis.py` |
| Tables 6–7 | 59 + 197 and 319 + 1 answers; template gaps +8, +7, +2, +2. Balanced reassignment gives **35–57** accepts. | `timeline.json`, `review_analysis.py`, `test_review.py` |

## How to read the files

- [Development](../reports/branch_crossover/protocol.md) and [transfer](../reports/equivalent_guard/protocol.md) are the original protocols. “Preregistered” in the latter means specified in local files before acquisition, not registered with a third party. The hashes and times in [commitments.json](commitments.json) and [timeline.json](timeline.json) come from local records. The request settings describe the recorded calls, not a guarantee of identical future behavior.
- [observations.csv](observations.csv) contains **error indicators** in the order D+, D−, I+, I−. Zero means correct, one wrong; `-` means inapplicable. Bits in a form ID are definition (distinct 0, identical 1) and polarity (holds 0, does not hold 1). The synthetic key plus one bit recovers a normalized A/B answer. These are not raw response strings, request envelopes or independent evidence about the provider.
- Development: `dTcJ-EK` indexes template, draw, equality and PASS-to-B bit. Two rows per item, one per round. Table 5 pairs forms **within** a round. Section 5 uses the first round for the initial answer and the second for its checks. Swapping the second round for the first would change the count of correct recoveries from eight to seven.
- Transfer: `tT-ECXR` indexes template, equality, correct FAIL, correct B and correct bottom row. One row per filing. `lex` selects the name list; `first` gives the assigned form; `repeat` scores the identical repeat. Only the four nonrepeat forms enter the probability comparisons.
- [summary.json](summary.json) and [review_analysis.json](review_analysis.json) are expected outputs. In method counts `hold` means defer; in pair arrays the order is right / wrong / deferred. In `balanced_extrema` the first two numbers bound correct first answers, the last two bound acceptances. They are separate extrema over recorded answers, not joint outcomes, uncertainty intervals or new observations.
- The definition-only and additive baselines, overlap explanation, fixed-pair selection comparisons and reassignment analysis are retrospective. `decision.py` is an optional cost illustration, not a pricing recommendation or evidence from deployment.

All examples are synthetic. Hashes check consistency, not authorship, acquisition order, model identity or the validity of the original labels. No live inference, private request log, review transcript or future experiment is part of this package. The paper and tables use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); the Python code uses [AGPL-3.0-only](../LICENSE).

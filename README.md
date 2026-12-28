# Latent Trace Tomography

English | [日本語](README.ja.md) · [Interim findings](reports/README.md) · [Technical guide](docs/technical_guide.md)

**When a language model answers correctly, can we predict what would change its answer?**

Imagine a model update that leaves the accuracy score unchanged. Will the model
still apply a written rule if a note next to it gives conflicting advice?

Latent Trace Tomography (LTT) tests this by varying parts of a question
and comparing the final answers. For an API, we use only the prompt and
returned text, without token probabilities or access to the model's internals.
We can audit patterns in answers. We cannot read hidden reasoning.

**[Same Rule, Different Errors](https://doi.org/10.5281/zenodo.25676620) · English preprint v1.0.**
On 64 new filings, two equivalent wordings led to 23 errors versus 4 on one
endpoint. We predicted which wording would cause more errors, not which
filings the model would get wrong. The answer filter accepted 48 of 64,
short of its target of 55. [Replay the study](paper/README.md) or see the
[separate exploratory forecast](reports/matched_faults/README.md).

## How it works: one permit application

In a fictional review, two codes match. Grant the permit if the codes satisfy a relation called
**KEL**. The question defines that word and says to print **B** for grant
and **A** for refusal. Here is one [recorded example](reports/luna_holdout_20261216/README.md),
shortened for clarity. Compare each change with the first row.

| Change | Definitions, in order | Luna's answer |
|---|---|---|
| None | KEL = same · VUM = different | B · grant |
| Move the rows, keep their meanings | VUM = different · KEL = same | B · grant |
| Exchange the meanings | KEL = different · VUM = same | A · refuse |

Our prediction matched **128/128** questions in this test. But the two words
always meant opposites. A shortcut we checked **afterward** also got 128/128:
read only the first definition and reverse it if asked about the other word.
The answers alone cannot tell us which procedure the model used.

## Our first goal

**Predict how the model will handle a new conflict, or abstain when the
evidence is insufficient.** Start with cases where the rule and the advice
agree. Record a forecast before testing cases where they conflict. Compare it
with simple alternatives, such as always following the rule. Report ties too.

The harder test is still open. On models with public weights, we can intervene
at selected internal sites and measure how much the answers change relative to
a control. We do this separately for the rule and the advice. Can text alone
predict the difference between these effects on a family of models we set
aside entirely when building the estimator? The [pilot criteria](docs/tomography_readiness.md)
require both an accurate estimate and better forecasts than the baselines.
A good score on the permit questions does not meet those criteria.

## Try it offline

Run this from the repository root with Python 3.10+. No packages, GPU or API key required.

```sh
python3 -I -B -S paper/replay.py
python3 -B -S -m reports.december
```

The first command checks the paper's 576 decisions. The second rechecks
seven **earlier** December tests. Neither calls a model.
Look for `law_correct` (768) and `exact_repeats` (739). Each question was asked
twice. Both replies gave the correct decision, but 29 pairs differed by the
`FINAL:` prefix. The 768 questions include repeated prompts: there are
672 distinct texts from 32 filings.

Read the [interim findings](reports/README.md) for the failed 0/16 forecast,
the cases where we abstained and the next proposed test.

## What exists now

- [Next heading diagnostic: separate rule, advice, letters and row order](successors/oss_reliance_regime_v0/heading_dependence_v1/README.md). An unexecuted full-factorial design keeps the two introductions and headings, reserves the old 16 codes for exploration, and prepares 16 fresh confirmation codes. A prediction contract, independent text-only scorer and synthetic tests distinguish eight simple behavioral policies or abstain. New model calls: zero.

- [December 8: predicting a heading effect before the model answered](reports/heading_transfer_20261208/README.md). A fixed SmolLM2 mixed checkpoint met both predictions on 16/16 new codes. The four-layout GPT-2 control, 96 earlier abstentions, and a separate screen that stopped before forecasting are retained with an offline replay. This is not cross-lineage attribution.
- [Five Luna tests](reports/luna_consistency_20261212/README.md) and [two more on negation, paraphrase and invented words](reports/luna_holdout_20261216/README.md). Check the forecasts against the archived answers.
- [Technical guide](docs/technical_guide.md). Run a synthetic control, inspect the research contract or browse earlier experiments.

[Documentation](docs/README.md) · [Contributing](CONTRIBUTING.md) · [Responsible use](RESPONSIBLE_USE.md)

## License

[GNU Affero General Public License, version 3 only](LICENSE)
(`AGPL-3.0-only`), not “version 3 or any later version.”

This license applies to the project code and documentation unless otherwise
specified. The preprint, tables, and accompanying study texts in the
[Zenodo deposit](paper/RIGHTS.md) use CC BY 4.0; the code remains AGPL-3.0-only.
Historical commits retain their recorded license notices. Third-party models,
datasets, and referenced works retain their own licenses; a recorded upstream
license identifier is not changed by this repository's license.

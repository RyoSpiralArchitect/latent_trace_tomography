# Can another wording predict the model's actual answer?

[日本語と当初の試験案](README.ja.md) · [Derivation](identification.md) · [Results](replay.json) · [Preprint](../../paper/README.md)

**Retrospective only.** We hid each wording in turn and chose D− *after*
looking at all four targets. These are the same filings as the paper, not
another holdout. The target is the **reply**, not the correct decision.

| Predict the D− reply using… | Development: 32 filings twice | Transfer: 64 filings once |
|---|---:|---:|
| D+ reply on the same filing | 48/64 | 44/64 |
| Correct answer from the law | 44/64 | 41/64 |
| I+ reply on the same filing | 41/64 | 39/64 |

On 53 transfer filings, D+ and the key predicted the same letter. On the other
11, copying D+ won seven times and lost four. Its net gains by template were
0, +4, −1 and 0: remove template two and the gain becomes **−1**.
Keeping template and code equality fixed while breaking case alignment gives
5.625 expected shared errors versus seven observed. That is a descriptive
comparison, not a significance test.

The [reconstruction](retrospective.py) uses the rule and archived error bits
to recover A/B markers. The [predictor](forecast.py) receives markers, not
keys. No replies were withheld at acquisition for this retrospective question.

From the checkout root, run `make replay-paper` with Python 3.10+.
[prospective.py](prospective.py) checks only the **original**, unrun
256-before / 256-after plan. A different proposal would replace the second
negative target with a D+ control changing only the code values, preserving
equality, wording, map and key (384 probes / 128 targets). Neither design
is a measurement. Success would predict behavior, not identify a circuit.

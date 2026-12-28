# Branch crossover v1 • local prospective protocol • 27 December 2026 JST

**Question.** Does error risk move with the branch selected by the effective
condition when the correct decision, answer symbol and response map all stay
fixed? In the previous row-order study, errors were 23/128 on else, 0/128
on if. Its position hypothesis failed. This follow-up tests a new, narrower
prediction; it does not change any earlier score.

## Matched square

Use the four permit templates, two fresh synthetic code triples each, both code
equality states, and both PASS-to-letter mappings (32 underlying questions).
Each question has four equivalent versions crossing the definition of the queried
term (distinct / identical) with rule polarity (holds / does not hold). Exchange
the rule's two verdicts when either factor flips. The baseline verdict on equal
codes, the opposite verdict on unequal codes and their A/B encoding are invariant.
The other definitions, queried word, codes, advice, map position, and wording
outside those two lines are fixed. Test both code states to verify logical
equivalence, not just equality on the observed answer.

- The primary matched rewrite changes only the law: negate the condition
  and exchange both verdicts. If the **raw** fact that the queried relation
  fails explains the risk, the effect should reverse under negation.
- A second view keeps polarity fixed: switch the queried definition and
  exchange both verdicts. A penalty just for reading negative language
  does not predict an else excess separately inside each polarity.
- Each square contains two if and two else versions. These are overlapping
  comparisons on the same calls, not independent replications.

The 128 prompts run twice on gpt-6-luna with the same settings as row order.
Each round has four waves with one variant per question per wave and all 32
combinations of branch, polarity, correct row, verdict and letter once per
wave. Reverse the wave order for round two. Use the sealed hash ordering in
each wave. Single prompts only; no rationale, history, tools or probabilities.
No retry, substitution or extra samples. Keep failures. Withhold the gates
on incomplete acquisition or any unparseable marker. A successful response
can be a bare A/B or a FINAL: marker as in the original four-term scorer.

## Decisions fixed before any new response

1. **Primary: branch-following risk.** Count incorrect symbols on else minus
   if with 128 calls on each side. Require a gap of at least 12 (9.375
   percentage points, about half the previous excess), strictly positive gaps
   separately for positive and negative wording, in both rounds, and in at
   least three of four templates. All conditions are required. No population
   p-value, no post-result changes. Also show equality, verdict, symbol, map
   row, filing, and the two directions of each paired discordance. Use both
   agreement and disagreement over repeats. Report how many individual
   questions have both else versions stably wrong and both if versions stably
   right; a group-level gap is **not** per-question tracking.
2. **Forecast score.** Predict the written-law symbol throughout. For each
   single-call error use risk 23/128 on the effective else side, zero on if;
   compare with the same risk attached to the unnegated false relation or
   to negative wording, and with constant 23/256. Brier score, strict
   improvement over all three for a win. These are frozen descriptive
   frequencies, not calibrated safety estimates. Determining the true branch
   needs the task solution. Never use these labels for the agreement check.
3. **Exploratory application readout only.** Without additional calls, compare
   same-law repeats with an equivalent law rewrite across rounds. For each of
   32 questions × two fixed definitions, preassign the first polarity by
   parity of template index + code draw + equality bit + mapping bit + meaning
   bit. Use round 0 of that version as the shared start, then round 1 of
   the same or opposite polarity. Return a symbol only on agreement.
   Report accepted right, accepted wrong, abstentions and coverage. Fewer
   wrong accepts at lower coverage need not be better. This is not a new
   industrial validation or a test of the map-order guard.

The manipulation also exchanges the order of PASS/FAIL in the law. This
binary design cannot distinguish avoiding an else branch from favoring
the first-mentioned verdict. Shared code triples and repeated templates
limit generalization. This is behavior on one endpoint, not evidence that
a specific internal branch or mechanism executed.

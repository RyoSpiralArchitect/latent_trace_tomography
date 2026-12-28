# What the four markers identify

[Research proposal (Japanese)](README.ja.md) · [Marker-only code](marker_audit.py) · [Scored replay](replay.json)

This working note is **outside** the English preprint. The experiments below are retrospective checks on its two panels, not another acquisition. A future target is a model response, not the correct answer.

## A contrast, not an absolute error rate

Four valid binary responses must share one correct marker per filing. Order them as D+, D−, I+, I− and number them 0 to 3. Each matching compares two pairs, using every recorded response once:

| Matching | Pairs | Change |
|---|---|---|
| L | 01, 23 | law polarity and compensating verdict swap |
| D | 02, 13 | definition and compensating verdict swap |
| S | 03, 12 | both, no verdict swap |

Let $Y_i$ be the bit indicating that marker $i$ is wrong. The observable disagreement between markers $i$ and $j$ equals $Y_i+Y_j-2Y_iY_j$. For matching $M$ let $J_M$ count pairs where both are wrong and $d_M$ count disagreements. Let $E$ count errors over the four individual responses. Sum per filing and then over filings:

$$
2J_M=E-d_M,\qquad J_L-J_D=(d_D-d_L)/2 .
$$

This is ordinary binary disagreement arithmetic, not a new general theory of identifiability. See [Giacinto & Roli (2001)](https://doi.org/10.1016/S0262-8856%2801%2900045-2), [Kuncheva & Whitaker (2003), §3.4](https://doi.org/10.1023/A:1022859003006) for the double-fault measure, and [Germain et al. (2015), §5.3](https://www.jmlr.org/papers/volume16/germain15a/germain15a.pdf#page=26) for joint error, agreement and disagreement under a voter distribution. Here the pairs are deterministic and the same marker appears once on each side.

Example: A A B B gives one wrong agreement under L and none under D or S, whichever key is correct. By contrast A A A A gives either zero or two under **every** matching. In a three-to-one split, each matching has one majority agreement and one disagreement. Let $n_M$ count two-to-two splits that agree on both edges of matching $M$. Then

$$
J_M=n_M+K,\quad K=\#\{\text{wrong majorities in 3:1}\}
+2\#\{\text{wrong unanimities}\}.
$$

With unrestricted, unknown keys per square, both endpoints $0$ and $N_{31}+2N_4$ are attainable for the shared offset. This ignores any external restrictions on the keys (including answer balance and repeated filings). The offset is common, not independently selectable for each matching. Do not infer safety from a zero lower bound. If labels are expensive, no labels on two-to-two rows are needed for these absolute totals, but transfer still has **56 of 64** non-two-to-two rows.

| Panel | 4:0 / 3:1 / 2:2 | $n_L,n_D,n_S$ | $d_L,d_D,d_S$ | Offset bounds, markers alone | Actual $J_L,J_D,J_S$ with key |
|---|---:|---:|---:|---:|---:|
| Development, 32 filings × 2 rounds | 38 / 19 / 7 | 4, 0, 3 | 25, 33, 27 | 0–95 | 4, 0, 3 |
| Transfer, 64 filings | 33 / 23 / 8 | 7, 0, 1 | 25, 39, 37 | 0–89 | 7, 0, 1 |

The difference L minus D is +4 and +7 wrong agreements respectively, per 128 potential pair checks. The four template contributions were +2, +2, 0, 0 and +2, +5, 0, 0. This contrast does **not** evaluate the paper's assigned-start guard. It compares two potential checks per filing, not 128 independent filings.

## What cancels, and what cannot

For a fixed pair multigraph with no loops, $2J=\sum_i g_iY_i-d$, with $g_i$ the degree of vertex $i$. Differences of two such graphs are key-free for **all possible** responses if their degrees match at every vertex, filing by filing. This is also necessary when keys can flip freely: for degree differences $b_i$, invariance under complementing all errors requires $\sum_i b_i(1-2Y_i)=0$ for every binary vector. The all-zero vector gives $\sum b_i=0$; each singleton gives $b_i=0$. One observed vector may happen to cancel even if degrees differ. Missing markers, unequal keys and multiclass outputs invalidate the general guarantee. With three classes, two different markers can both be wrong.

If both policies accept each agreeing pair and otherwise defer, a change $\Delta J$ changes right accepts by $\Delta J$ and deferrals by $-2\Delta J$. With equal per-query cost, fixed cost $W$ per wrong accept, zero cost per right accept and $H$ per deferral, the change in loss is $(W-2H)\Delta J$. This assumes two charged decisions for each filing and additive costs. It is not a cost formula for the original filter or a recommendation to deploy.

A separate **keyed** reference shuffles the error column of each form independently within strata. If their error counts in a stratum of size $N$ are $a,b,c,d$, the expected L-minus-D contrast is $(a-d)(b-c)/N$. It is 2.969 for transfer pooled, 4.625 summed within templates, versus 7 observed. This is a descriptive counterfactual, not a randomization test or proof of exchangeability.

## Predicting a target is a different question

For a hidden target $T$ and a visible probe $P$, predicting the probe rather than the correct answer gains exactly $2J_{PT}-E_P$ hits, where $E_P$ counts probe errors. A positive gain requires the target to be wrong on more than half of the probe's errors. This **comparison to the key** does require scoring labels. It cannot be computed by the estimator.

- For D+ → D− the transfer gain is $2(7)-11=3$. The query would beat the correct-answer predictor on this sample **as a forecast of the model**, not as a decision rule. Within-template gains are 0, +4, −1, 0. Under a shuffle of D+ errors within template and equality, expected joint errors are 5.625 instead of 7. A gain of just 0.25 would be expected even after breaking case alignment.
- For I−, the I+ versus D+ contest can be scored from markers alone. Neither probe had a shared error with I− on either panel. Thus the change in the winner, from D+ by five to I+ by seven, is exactly the change in **relative probe accuracy**. It is not evidence that the probes anticipate exceptions to the rule.

For each masked target, rank the other forms by development disagreement with it. For one probe, estimate the chance of differing from the probe as $(m+1)/(n+2)$ for $m$ mismatches in $n$ development rows. With two probes, condition that count on whether the probes agree. Three-probe estimates use the event “target differs from the observed majority”, optionally conditioned on target form and the dissenting probe's relation to it (L, D, S, or unanimous). The Brier loss is $(p_A-\mathbf{1}\{\text{actual response}=A\})^2$, not a loss on correctness. The estimates use the same add-one convention; empty cells give one half. Ties use only available markers as defined in [forecast.py](forecast.py).

No transfer keys enter this estimation, but the archived representation used to reconstruct actual response letters is a keyed error table. The choice of target, comparisons and schedule was made **after** seeing these results. The four masked views share a filing. Only a fresh, sealed measurement can test a forward prediction.

# NSW Assembly calibration, second pass

**Keep the 2027 forecast private.** The clearest improvement was identifying returning independents. In the three elections where the adjustment was available, the model identified nine of 14 independent winners, up from two, with no additional independent calls. It still missed all three non-Green minor-party victories in 2019.

## Four historical replays

Each method used 50,000 joint draws per election. The 2011 replay used the original model because there were no earlier candidate-level errors to learn from. Only earlier elections supplied training observations for each subsequent replay. The [first pass](calibration.md), original model, equal-weight benchmark and uniform swing benchmark reproduced their saved scores exactly.

| Election | Correct out of 93, first → second | Brier, first → second | Primary MAE / RMSE (points) | Labor / Coalition seat error | 95% coverage |
|---|---:|---:|---:|---:|---:|
| 2011 | 83 → 83 | .1677 → .1677 | 4.57 / 7.07 | −2.09 / +3.21 | 4/5 |
| 2015 | 83 → 84 | .1875 → .1725 | 4.33 / 5.65 | −1.67 / +1.77 | 4/5 |
| 2019 | 83 → 82 | .1576 → .1581 | 3.65 / 5.65 | +2.94 / −1.03 | 5/6 |
| 2023 | 76 → 82 | .2596 → .1828 | 4.10 / 5.86 | −1.84 / +1.33 | 6/6 |

Seat errors are expected minus observed seats. Across all four elections, correct calls rose from 325 to 331 of 372 and Brier fell from .1931 to .1703. The original model called 326 correctly and both simple benchmarks called 323. Both 80% and 95% intervals covered 19 of 22 bloc totals. The 95% misses were independents in 2011, Greens in 2015 and Others in 2019. In 2023, the estimated independent total was 7.93 against nine actual wins. The 95% range moved from 0–5 to 5–12.

## What changed in the three adjusted elections

| Actual outcome or change, 2015–2023 | Correct, first → second | Mean Brier, first → second |
|---|---:|---:|
| Independent winner | 2 → 9 of 14 | 1.224 → .585 |
| Minor-party winner including Greens | 7 → 7 of 12 | .740 → .705 |
| Large change in major-party support | 36 → 37 of 45 | .319 → .280 |

These groups can overlap. Brier is the sum of squared candidate probability errors per district, averaged over the indicated group. Lower is better. The first two groups are selected by observed winner and measure missed winners. All seven correct minor-party calls were Greens. The large-change group uses an absolute movement of at least ten percentage points in half the Labor minus Coalition primary-share gap. This is a scoring diagnostic, not a two-party-preferred swing. Only matching district names are compared, and redistribution in 2015 and 2023 can change the electorate even when its name is unchanged.

| 2015–2023 experiment | Correct / 279 | Brier | 95% covered | Average 95% width | 95% interval score |
|---|---:|---:|---:|---:|---:|
| First pass | 242 | .20157 | 14/17 | 5.88 | 24.71 |
| Candidate reweighting alone added to first pass | 249 | .17106 | 15/17 | 5.71 | 15.12 |
| Full second pass | 248 | .17112 | 15/17 | 8.24 | 12.94 |

The wider model helped with the size of 95% interval misses. The score adds 40 times the distance outside the interval to the width in seats. At 80%, reweighting alone scored 6.65 against 7.00 for the full model. Neither variant dominates. Retain both for evaluation on new evidence. The wider model still gave Others only 0–2 seats in 2019 against three observed.

## Assumptions and limits

- The historical reweighting keeps the pooled primary total unchanged. It uses exact same-district candidate matches, previous primary support, prior winners and published pre-election finalist labels. A returning previous winner receives at least 80% of the pool, including when their affiliation changes. That floor is an assumption. Newly named seats, spelling changes, by-elections and replacement nominees can defeat matching.
- The simulation adds shared and local Student t swings with four degrees of freedom and scale 1.25 percentage points to the first-pass major-party contrast. The shift is bounded by available votes.
- Independent and other-party candidates with a starting share below 15% can draw a breakthrough share from 20% to 60% using a scaled Beta(2,4) distribution. Rates use prior elections' frequencies of reaching 20% from a model mean below 15%, with Beta(1,9) and Beta(1,49) smoothing respectively. Other-party draws vary with the party's concentration in districts with or without a Nationals candidate and a shared campaign shock. These are scenario assumptions. The existing residual model can already produce breakthroughs, so the additional shocks may overstate them. Votes are reconciled before the preference count.
- The [ballot reconstruction](opv-review.md) remains retrospective. The design was informed by previously observed misses, with only three adjusted elections and 17 correlated bloc totals. These results do not establish 95% calibration on new elections. The private 2027 scenario uses unnamed 2023 party slots and a One Nation option in every seat. It cannot apply historical name matching to an unconfirmed ballot. The separate One Nation group has no validated statewide surge analogue in this archive.

## Offline reproduction

With the original ignored inputs and first-pass archive available, run the following from the project root.

~~~powershell
.venv\Scripts\python -m model.swing_calibration
.venv\Scripts\python engine/compare_calibration.py
.venv\Scripts\python -m pytest engine -q
~~~

The ignored directory `.local-data/opv-review/` contains `calibration-replay-v2.json`, `calibration-v2-attribution.json`, `forecast2027-calibration-v2.json` and `draws2027-calibration-v2.npz`. The original and first-pass outputs remain separate. Seeds 4713–4715 control the simulation, first-pass shared error and second-pass shocks. The second-pass replay and draw archive matched on repetition. No hosted release or pipeline change was made.

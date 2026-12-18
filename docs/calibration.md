# NSW Assembly calibration review

18 December 2026 · Private modelling experiment

**Keep the forecast private.** Estimated win probabilities improved on average, but the model still misses large local shifts. For example, the adjusted 2023 central 95% range for independents was zero to five seats. They won nine. The expected shortfall fell from 8.85 to 7.17 seats.

## Results

Each election used 93 districts and 50,000 joint draws per method. In 2011 there was no earlier full candidate replay to learn from, so both columns use the original run. The other rows compare the [original model](backtest-results.md) with the adjusted simulation.

| Election | Earlier elections used for calibration | Correct winners before → after | Brier before → after | Adjusted primary MAE / RMSE (points) | Adjusted 95% coverage | Adjusted Labor / Coalition seat errors |
|---|---|---:|---:|---:|---:|---:|
| 2011 | None | 83 → 83 | .168 → .168 | 4.57 / 7.07 | 4/5 | −2.09 / +3.21 |
| 2015 | 2011 | 82 → 83 | .219 → .188 | 4.42 / 6.02 | 4/5 | −0.62 / +3.40 |
| 2019 | 2011, 2015 | 84 → 83 | .146 → .158 | 3.58 / 5.71 | 5/6 | +3.35 / +0.43 |
| 2023 | 2011, 2015, 2019 | 77 → 76 | .303 → .260 | 4.64 / 7.24 | 5/6 | +1.20 / +4.93 |

Seat errors are expected minus actual. The Brier score sums squared candidate probability errors within each district and averages across districts. Lower is better. All four years combined gave 325/372 correct, compared with 326/372 originally. Brier fell from .209 to .193. Both central 80% and 95% coverage rose from 15/22 to 18/22.

### Only elections with earlier calibration evidence

| Method, 2015–2023 | Correct / 279 | Brier | 80% covered | 95% covered | Mean 95% width (seats) | Mean 95% interval score |
|---|---:|---:|---:|---:|---:|---:|
| Uniform swing | 241 | .2391 | 11/17 | 11/17 | 3.18 | 43.18 |
| Equal poll weights | 241 | .2391 | 11/17 | 11/17 | 2.88 | 49.94 |
| Original candidate model | 243 | .2228 | 11/17 | 11/17 | 3.82 | 43.82 |
| Adjusted candidate model | 242 | .2016 | 14/17 | 14/17 | 5.88 | 24.71 |

The 95% interval score adds 40 times the distance outside the interval to its width. Lower scores reward narrower ranges and smaller misses. The improvement came with wider intervals. The other misses were Greens in 2015 (three seats against zero to two) and Others in 2019 (three against zero to zero). Brier worsened in 2019. Among candidates given at least 90% in 2023, the average probability was 97.2% and 57 of 59 won.

## Method and limits

For each earlier election, subtract the original model's simulated mean primary share from each observed share. In districts contested by both major blocs, take half the difference between Labor and Coalition errors. Centre these contrasts within election and resample them for local swings. Estimate additional shared variance from the earlier mean contrasts, allowing for existing common poll variance and shrinking towards zero with two prior election equivalents. Each shared draw applies across districts.

Resample centred minor and independent errors by bloc, then divide the remaining support between the major blocs using the perturbed contrast. Preserve relative shares within a major bloc. Where a major bloc is absent, use the original major candidate noise and normalise. One Nation and unseen groups retain the original local noise. Historical evidence does not validate a large new statewide One Nation vote. Clipping and balancing can shift mean primaries. Local errors drawn separately cannot fully capture coordinated minor-party gains.

The [ballot and transfer reconstruction](opv-review.md) and polling windows are unchanged. The design responds to previously observed weaknesses. Each fold excludes its own outcomes from fitting, but there is no untouched election for independent validation. Three adjusted elections and 17 correlated bloc totals give limited evidence about 95% coverage. The historical tests are election-eve simulations. They cannot establish accuracy months ahead.

## Offline reproduction

With the original ignored inputs in place, run `.venv\Scripts\python -m model.calibration` from the project root. Seed 4713 drives the election simulations and 4714 drives the extra shared shock. Original scores and both benchmarks must match the existing archives. In `.local-data/opv-review/`, `calibration-replay-v1.json` records source hashes, training years, primary errors, seat errors, Brier scores, calibration bins and interval checks. The separate adjusted projection and draws have the suffix `2027-calibration-v1`. They are excluded from Git and the website. The production simulation remains unchanged unless explicitly passed a calibrator.

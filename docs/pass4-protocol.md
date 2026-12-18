# Pass 4 pre-implementation decision record

Private • 18 December 2026 • Freeze before 4A. Record the SHA-256 separately. No threshold changes, retrospective model selection, retries to improve scores or district exceptions. A failed or unverifiable mandatory gate blocks promotion.

## Development gates

Use election-eve 2011, 2015, 2019 and 2023 NSW Assembly fields and poll vintages from the Pass 3 audit. Train forward only. Reconstructed ballots and inspected by-elections are development evidence. Compare uniform swing, simple average, Original, Passes 1–3 and component ablations with matched inputs. Primary decision run uses seed 4713 and 50,000 joint draws per election. Repeat with independent seeds 8713 and 12713. Report ranges and investigate instability (Brier spread above .002 or more than three calls difference). Never choose a seed by results.

| Mandatory historical test | Requirement |
|---|---|
| Highest-probability candidate correct | ≥330/372 |
| Mean summed candidate Brier | ≤.16500 |
| Brier across the 272 adjusted contests outside the seven audited district-years | ≤ frozen Pass 2 on those contests |
| Native mean negative natural log of winner probability | Finite, no floor |
| Audit half-count loss on ordinary wins | ≤.36500 using (wins + .5)/(50000 + .5 × field size) |
| Central inclusive 80% and 95% bloc seat coverage | ≥18/22 and ≥21/22 respectively |
| Mean 95% interval score | ≤11.41 using width + 40 × outside distance |
| Every standing candidate | Positive native probability, disclose zero simulated wins |
| Joint draws | 93 winners, majority at 47, probabilities reconcile |
| Data and invariance | No future results, no selective adjustments, sole Coalition relabelling and removal of Greens names invariant |
| Budget | At most six global calibration scalars |

Report primary MAE and RMSE, seat errors, reliability by year and candidate class, ordinary zero-win outcomes, seed sensitivity, interval widths and scores. Investigate Orange and comparable candidates without using their results for overrides. Separate by-elections by major participation and evidence availability. Never pool them into the 372.

## Design lock

Use a full dated register, latest intervening comparable two-major contest, verified returning identities and boundary-compatible seats, including losers. Estimate one blend by prior squared-error projection. Keep personal continuity separate from party support. No winner floors, breakthrough gates, geographic proxy from ballots or individual exceptions. Use a fixed pre-election geographical crosswalk. Replace stacked local shocks with standardised t(4) regional and local errors, estimating local scale, regional correlation and challenger scale from earlier residuals. Use positive conditional majority integration alongside ordinary joint draws. Estimate one pooling strength each for regional OPV (including exhaustion) and nomination rates from earlier comparable observations. Sparse fallbacks use the inherited local scale, no unsupported effects and statewide pooling. No invented recruitment scenario probabilities. Freeze source hashes, estimation and fallback details before evaluating outcomes.

## Prospective decisions

Reserve unseen NSW by-elections by major participation, the 2027 nomination field and the 2027 general election (all 93 districts). Freeze private versioned source, configuration, seeds, cutoffs and prediction digests before opening labels. Allow only predeclared dated input refreshes. Score entry before switching to the official ballot. Record comparable frozen Pass 2 and 3 runs with the same field and poll vintages. Promotion requires all development gates, better prospective candidate Brier than both predecessors, finite native loss, credible intervals without excessive widening (report both interval scores and widths against both predecessors), nomination Brier below both universal entry and previous-field persistence, and a clean provenance/leakage audit. No claim of independent validation from any previously inspected race. Retire each holdout after scoring. No automatic promotion, publication or hosted activity.

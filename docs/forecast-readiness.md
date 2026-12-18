# Private forecast readiness | 18 December 2026

**Keep frozen Pass 4b as the research reference. Withhold promotion and publication.** The combined experiment improved probability scores on all three paired seeds. It failed the overall Brier and 95% coverage gates. It passed the unselected-contest test on the primary seed by just 0.000034 and missed it on both repeats. These four elections and 28 previously examined by-elections are development evidence.

## Decision record

[Protocol R1](readiness-protocol.md) SHA-256 `befccb7b38f47229bae8c3c7155ca927f291b122dbca7abe3b2328ed3f6bd9ce` preceded scoring. The [read-only verifier](../engine/readiness/lock.py) checked the original freeze `cb74b1e750f5d4c1d1ad0eb08dd70188f3de2e36364faf18e3c0409bf38f9e42`, all 24 referenced files, 40 base inputs, 53 additional entries and runtime. No baseline regeneration. All 12 Pass 4b prediction signatures, parameters, training vintages, matches and full fold scores reproduced exactly. The historical ballot reconstructions are identity-only extracts, without contemporaneously sealed fields. See the [earlier audit](pass3-audit.md).

[G](../engine/readiness/experiment.py) changes One Nation geography. I replaces the independent shock scale. GI applies both. Each uses earlier elections only for fitting the same five Stage C estimates, with one extra pooled scale for I and GI. All arms retain the same statewide draws, regional and candidate streams, changing finalists, NSW optional preferences and exhaustion. The [runner](../engine/readiness/replay.py) checks eligible file reads, writes each signature before scoring, and reuses identical district draws across arms. Each general-election run has 50,000 joint draws. Calls, summed full-field Brier and natural log loss use native candidate probabilities without floors. Ordinary counts supply the half-count diagnostic and joint seat distributions.

### Every original gate

| Test | Requirement | 4b | GI | GI decision |
|---|---:|---:|---:|---|
| Winner calls | ≥330 / 372 | 331 | 331 | Pass |
| Brier | ≤0.165000 | 0.166971 | 0.166418 | **Fail** |
| Outside the seven audited contests, 272 in 2015–23 | ≤0.14741866918529412 | 0.148303 | 0.147385 | Pass on 4713 only |
| Native log loss | Finite | 0.351431 | 0.342050 | Pass |
| Half-count log loss | ≤0.365 | 0.350949 | 0.341741 | Pass |
| 80% coverage | ≥18 / 22 | 18 | 18 | Pass |
| 95% coverage | ≥21 / 22 | 20 | 20 | **Fail** |
| 95% interval score | ≤11.41 | 11.00 | 11.09 | Pass |
| Native probabilities | All positive | 2,168 | 2,168 | Pass |
| Allocation | 93 winners, 47 majority, unit probability | Yes | Yes | Pass |
| Brier / call spread | ≤0.002 / ≤3 | 0.000169 / 1 | 0.000189 / 1 | Pass |
| Earlier data and both announcement tests | No leakage or numerical change | Frozen checks | Passed | Pass within reconstruction limits |
| Global calibration scalars | ≤6 | 5 | 6 | Pass |

The comparison uses the exact Pass 2 value read from the pinned components archive, including the original exclusion set. No candidate with zero ordinary victories actually won on any arm or seed. Primary zero counts were 190 for 4b and G, 189 for I and GI. The minimum integrated primary-run probability was 3.87 × 10⁻⁸. [Machine-readable gate results](../engine/pass4/metrics.py) use the original decision function. The additional allocation, invariance, provenance and parameter checks are separate.

### Seeds and ablations

| Arm | Seed | Correct | Brier | Outside | Native log | Half-count | Zero counts | 95% width / score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4b | 4713 | 331 | .166971 | .148303 | .35143 | .35095 | 190 | 5.55 / 11.00 |
| 4b | 8713 | 330 | .167111 | .148313 | .35655 | .35590 | 182 | 5.50 / 12.77 |
| 4b | 12713 | 331 | .167140 | .148524 | .35391 | .35328 | 192 | 5.55 / 11.00 |
| G | 4713 | 331 | .166778 | .148040 | .35103 | .35055 | 190 | 5.55 / 11.00 |
| G | 8713 | 330 | .166944 | .148086 | .35617 | .35552 | 182 | 5.55 / 11.00 |
| G | 12713 | 331 | .166946 | .148259 | .35350 | .35286 | 192 | 5.55 / 11.00 |
| I | 4713 | 331 | .166617 | .147656 | .34238 | .34207 | 189 | 5.64 / 11.09 |
| I | 8713 | 330 | .166768 | .147695 | .34602 | .34570 | 182 | 5.64 / 11.09 |
| I | 12713 | 331 | .166814 | .147932 | .34563 | .34522 | 191 | 5.64 / 11.09 |
| GI | 4713 | 331 | .166418 | .147385 | .34205 | .34174 | 189 | 5.64 / 11.09 |
| GI | 8713 | 330 | .166583 | .147443 | .34569 | .34537 | 182 | 5.64 / 11.09 |
| GI | 12713 | 331 | .166607 | .147648 | .34529 | .34487 | 191 | 5.64 / 11.09 |

All 12 comparisons covered 18/22 at 80% with width 3.68 and score 6.41, and 20/22 at 95%. The score is width plus outside distance multiplied by 10 or 40 respectively. Intervals use inclusive inverted empirical quantiles. The 22 totals are correlated. The original 8713 endpoint miss remains in the comparison. GI's Brier range is .166418–.166607, outside .147385–.147648 and calls 330–331. Primary candidate MAE / RMSE in percentage points were 3.957 / 5.929 for 4b, 3.949 / 5.926 for G, 3.960 / 5.915 for I and 3.953 / 5.913 for GI.

### Locked benchmarks

The [primary-seed runner](../engine/readiness/benchmarks.py) uses the original configurations on matched poll vintages and fields, seals each fold, and reproduces the archived Pass 2 totals exactly. Full Pass 4 is the archived matched comparator. An infinite log loss indicates a winning candidate had zero native probability in the older simulator.

| Model | Correct | Brier | Native log | 80% hits / width / score | 95% hits / width / score |
|---|---:|---:|---:|---|---|
| Uniform swing | 323 | .232809 | ∞ | 14 / 2.18 / 13.55 | 14 / 3.50 / 39.86 |
| Simple average | 323 | .232846 | ∞ | 14 / 2.18 / 13.55 | 14 / 3.27 / 45.09 |
| Original | 326 | .209010 | ∞ | 15 / 3.00 / 12.09 | 15 / 4.27 / 37.00 |
| Pass 1 | 325 | .193103 | ∞ | 18 / 4.00 / 8.55 | 18 / 5.86 / 22.23 |
| Pass 2 | 331 | .170263 | ∞ | 19 / 5.05 / 6.86 | 19 / 7.68 / 13.14 |
| Pass 3 | 333 | .157054 | ∞ | 19 / 5.18 / 6.55 | 20 / 7.77 / 11.41 |
| Pass 4 | 334 | .168938 | .35679 | 18 / 3.73 / 6.45 | 20 / 5.64 / 11.09 |

Pass 3 retains a better development Brier and two more calls than GI. Its evidence selection was retrospective, and two eventual winners had zero simulated probability.

### GI general elections and reliability

| Year | Correct | Brier 4b → GI | GI log | MAE / RMSE, pp | ≥90% mean predicted | Observed |
|---|---:|---:|---:|---:|---:|---:|
| 2011 | 83 | .17010 → .17010 | .35732 | 4.58 / 7.08 | 99.35% | 74/77 |
| 2015 | 82 | .20403 → .20353 | .38924 | 3.87 / 5.50 | 98.68% | 65/68 |
| 2019 | 85 | .11061 → .11099 | .23937 | 3.34 / 4.96 | 97.69% | 65/66 |
| 2023 | 81 | .18315 → .18106 | .38227 | 4.09 / 6.04 | 98.05% | 65/69 |

The 2023 lowest bin also underpredicted wins, with 0.41% expected against 5/444 observed. Private diagnostics contain ten-point bins by year, bloc and independent class. Signed seat errors below use the joint mean less observed seats.

| Year | Labor | Coalition | Greens | Independents | One Nation | Others |
|---|---:|---:|---:|---:|---:|---:|
| 2011 | −2.22 | +3.31 | +.08 | −2.08 | — | +.90 |
| 2015 | −.75 | +2.74 | −1.89 | −.19 | — | +.10 |
| 2019 | +3.81 | −.76 | −.68 | −.51 | +.005 | −1.87 |
| 2023 | −.54 | +4.18 | +.07 | −3.82 | +.007 | +.10 |

The largest single Brier gain was Wollondilly in 2023 (−.15958), roughly 78% of the summed net gain. Judy Hannan rose from 5.56% to 9.82% and still won against the model's call. The 2015 Tamworth miscall was less confident. Conversely, GI reduced the probability of the actual 2019 winners in Murray (65.15% to 63.43%) and Wagga Wagga (55.19% to 53.58%). In Orange, Philip Donato fell from 11.16% to 10.95% with a 26.06% predicted primary against 49.15% actual. Extra dispersion for an opponent does little to correct the low starting support for a returning minor-party winner. No local exceptions were added.

## One Nation geography and entry

The [2021 Parliamentary analysis of the final redistribution](https://www.parliament.nsw.gov.au/researchpapers/Documents/NSW2019_FinalRedistribution.pdf) gives transferred enrolments and redistributed first preferences. Only Camden (55,526 incoming from Camden, 6,216 of 46,492 formal votes) and Wollondilly (56,014 incoming from Wollondilly, 5,432 of 48,970) meet the full-exposure rule. These are estimates for the new footprint. Even Maitland includes 11 electors from Cessnock. Hornsby, Holsworthy, Penrith and Maitland are mixed, as are Badgerys Creek, Campbelltown, Leppington and Londonderry. The seven without prior contested territory are Cessnock, Cronulla, Hawkesbury, Parramatta, Port Stephens, Wallsend and Wyong. The [Commission's boundary history](https://elections.nsw.gov.au/elections/how-voting-works/electoral-boundaries) supports the same 2023/27 geography.

A flat estimate uses the 2019 unweighted contested mean of 8.135%. Regional adds one observation at that mean to each region, pooling completely when empty. G uses local where compatible and regional elsewhere, with other shares rescaled, followed by the 4b swing, errors and renormalisation. This makes the predicted share differ from its starting prior. Historical polls group One Nation in Rest. There is no preceding contested sample for 2019. G therefore reproduces 4b for all 12 new contests in 2019, with 3.87 pp MAE, 2.93 pp centred MAE and −.280 rank correlation. No earlier flat, regional or local estimate is identifiable for that fold.

Each 2023 cell shows MAE in points, centred MAE in points and Spearman correlation with average ranks. Centring subtracts the method's mean error across its eligible contests for the year, exclusively for diagnosis. A dash denotes constant predictions or no eligible observation.

| Method | All 17 | Verified 2 | Mixed 8 | New 7 |
|---|---|---|---|---|
| 4b | 3.02 / 2.37 / .294 | 5.42 / 3.06 / −1 | 1.87 / 1.57 / .548 | 3.65 / 3.09 / .464 |
| Flat | 2.43 / 2.59 / — | 4.62 / 3.04 / — | .64 / 1.59 / — | 3.84 / 3.61 / — |
| Local only | — | .53 / .14 / 1 | — | — |
| Regional | 2.42 / 2.47 / .238 | 3.58 / 2.74 / — | 1.28 / 1.70 / .436 | 3.40 / 3.28 / .356 |
| G | 2.22 / 2.05 / .458 | 1.64 / .30 / 1 | 1.04 / 1.36 / .381 | 3.73 / 3.34 / .464 |
| GI | 2.23 / 2.06 / .422 | 1.63 / .31 / 1 | 1.06 / 1.37 / .238 | 3.73 / 3.35 / .536 |

On the two repeats alone, centring every method on the same pair gives 1.32 pp for 4b, 1.00 flat, .14 local, 1.00 regional, .30 G and .31 GI. Two points guarantee an absolute rank correlation of one unless tied. The new-seat regression and mixed-seat flat advantage argue against extrapolating the overall gain.

The [paired experiment](../engine/readiness/scenarios.py) uses frozen 4b slots, GI and 2023 formal vote weights. It tests a hypothetical five-group prompt, separate from the historical Rest replays. The [questionnaire review](research-checks.md) does not establish equivalent prompts across all five waves. First reconcile universal shares using [iterative proportional fitting](../engine/availability.py) to below 10⁻¹⁰ absolute error, preserving structural zeros and within-group ratios. Then apply each historical, announced, expanded and full-entry mask and recount each alternative ballot. All entry frequencies matched the freeze. Removing Greens names and independently changing the sole Port Stephens Coalition label from Nationals to Liberal changed neither the numerical paths nor any results. No probability mixture is assigned.

The private table in `.local-data/readiness/availability.md` reports vote shares, seats, majority probabilities and paired category changes. These extremes are stress tests. Candidate absence gives no observation of latent support. Obtain ballot-specific prompts and alternative first choices, independently of post-elimination OPV transfers.

## Independent uncertainty

The new scale is the root mean square of earlier independent primary residuals around their respective election means, pooling candidates. The earlier errors are actual share minus frozen pre-shock centre. The 2011 fallback is unchanged. The 2015, 2019 and 2023 scales were 8.09, 7.70 and 7.41 pp, against frozen challenger scales of 6.95, 5.73 and 5.27. No class-specific bonuses or probability floors. The 196 races containing independents improved from .220849 to .220176 Brier with I alone. All 176 other races were unchanged at .106971. Across 355 races won by someone else, I moved .138858 to .138809.

[2007 evidence](identity07.md) adds earlier winners and losers for diagnosis. Later years use full names, case-insensitive, in the same district from the prior general election and latest intervening [dated register](../engine/pass4/evidence.py). This establishes candidate linkage, without assuming geographic continuity of personal votes. Exact matches can still be ambiguous. Unmatched names remain unknown. Each cell gives **candidate count / expected wins 4b → GI / actual wins**. Expected wins sum native probabilities.

| Year | Returning independent winner | Former party winner | Returning loser | Unknown |
|---|---|---|---|---|
| 2011 | 6 / .906 → .906 / 3 | — | 12 / .008 → .008 / 0 | 85 / .004 → .004 / 0 |
| 2015 | 2 / .956 → .949 / 2 | 1 / <.001 → <.001 / 0 | 9 / .836 → .819 / 0 | 47 / .022 → .039 / 0 |
| 2019 | 3 / 2.479 → 2.432 / 3 | — | 7 / .003 → .009 / 0 | 42 / .015 → .046 / 0 |
| 2023 | 3 / 2.959 → 2.933 / 3 | 4 / 2.071 → 2.038 / 4 | 11 / .080 → .160 / 1 | 50 / .014 → .053 / 1 |

| Year | Expected 4b / I / GI | Won | Joint 80% GI | Joint 95% 4b → GI | Draws at least actual, 4b → GI |
|---|---|---:|---|---|---|
| 2011 | .918 / .918 / .918 | 3 | 0–2 | 0–2 → 0–2 | 263 → 263 |
| 2015 | 1.815 / 1.808 / 1.808 | 2 | 1–2 | 1–2 → 1–3 | 40,045 → 39,000 |
| 2019 | 2.496 / 2.488 / 2.488 | 3 | 2–3 | 1–3 → 1–4 | 26,140 → 25,442 |
| 2023 | 5.124 / 5.175 / 5.183 | 9 | 4–6 | 4–7 → 4–7 | 0 → 15 |

The extra dispersion widened the two intervals that already covered, increasing the 95% score. It did not rescue either miss. In 2011 the three winners were all returning independents. In 2023 the shortfall was concentrated among party switchers, returning losers and unknowns. Gareth Ward rose only from .21% to .62% in Kiama. Seek dated local evidence on party departures, candidate returns and credible new entrants including unsuccessful ones.

## Separate by-elections

The 19 dated cases are a subset of 28. All were previously inspected. Each variant used 50,000 draws, cutoff the day before polling. The [replay](../engine/readiness/replay.py) stores predictions by date before scoring. The unchanged control reproduced all four aggregate records exactly.

| Evidence and major participation | Calls, all arms | Brier 4b / G / I / GI | Log 4b → GI | GI MAE / RMSE, pp |
|---|---|---|---|---|
| Neutral, both | 8/13 | .66025 / .66048 / .65980 / .65997 | 2.184 → 2.098 | 5.45 / 8.60 |
| Neutral, one absent | 13/15 | .29778 / .29778 / .29610 / .29610 | .966 → .871 | 5.81 / 9.67 |
| Dated, both | 4/7 | .71524 / .71524 / .71571 / .71571 | 2.030 → 2.035 | 5.37 / 8.28 |
| Dated, one absent | 11/12 | .20615 / .20615 / .20414 / .20414 | .488 → .428 | 5.24 / 8.31 |

The dated two-major subset regressed on both probability losses. Keep future by-elections separate by participation. Do not add any of these observations to the 372.

## Release decisions

* **Model validation remains incomplete.** Keep the original [prospective rules](pass4-protocol.md). The 2023 retrospective nomination Brier was .14425 against .18280 persistence and .81720 universal. Score the sealed 2027 entry forecast against verified nominations before adopting that exact ballot. Preserve unseen by-elections and the 2027 general election. Seal matched predecessor forecasts and input vintages before opening outcomes. Require all development gates, better prospective Brier than Passes 2 and 3, finite loss, credible interval scores and widths, better entry Brier than both benchmarks and an independent leakage audit.
* **Polling permissions remain unresolved.** See the [pilot decision](private-intake.md). Live collection stays disabled.
* **Private automation passed locally** with synthetic evidence on frozen 4b. The [rehearsal and reproduction guide](readiness-runbook.md) covers the tested command, comparisons, limitations and file inventory. It does not establish hosted operation.
* **Public release is blocked.** The historical Worker remains unchanged. No public forecast, remote write, job activation, billing, delivery or deployment.

Historical calculations use [NSW Electoral Commission returns](https://elections.nsw.gov.au/elections/past-results/state-election-results), © State of New South Wales through NSW Electoral Commission, 2018, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The project reformatted results, grouped candidates, reconstructed fields and calculated these diagnostics.

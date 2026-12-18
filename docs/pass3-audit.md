# Frozen Pass 3 audit and NSW by-election evaluation

18 December 2026 · Private review · Pass 4 paused

**Pass 3 beat uniform swing by 10 calls out of 372. The size of that advantage on new elections is unknown.** I found no direct use of the target general election's vote counts, winners or transfers in prediction. Strictly pre-election validation remains unproven. The ballots were reconstructed later and earlier errors informed the choice of rules and cases. Seven districts selected for by-election evidence account for **99.2% of the Brier improvement from Pass 2 to Pass 3**.

Only **three** by-elections with both major blocs met the conservative holdout and polling criteria. The frozen simulator called two correctly. It called all ten qualifying races with one major bloc absent. There is no independent test here of a statewide One Nation surge. Removing the Greens announcements changed no numerical projection. One Coalition relabelling affected two regional scenarios.

## Same-contest benchmark

I replayed the working tree identified by the private Pass 3 manifest, including its uncommitted code. The [Original](opv-review.md) is the candidate OPV model at `20916ab`. All six methods reproduced their saved scores exactly. Each used the same 93 districts per year, 2,168 candidate identities in total, election-eve cut-offs and 50,000 joint draws. The 2011 model has no earlier candidate residuals and is identical across Original and Passes 1–3.

[Uniform swing](../engine/model/simulation.py) uses the unadjusted local baselines, same dated polls, recency weights, statewide uncertainty, drift and NSW optional preferential count. It applies the same group swing everywhere, apportioned within each group, with no local or regional shocks, reweighting or calibrator. Simple average also gives each poll equal weight. Both allow the final pair to change.

| 2011–23 | Correct | Accuracy | Brier | Log loss¹ | Winners with zero draws | 80% | 95% | Mean 95% width, seats |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Uniform swing | 323/372 | 86.83% | 0.23281 | 1.01029 | 25 | 14/22 | 14/22 | 3.50 |
| Simple average | 323/372 | 86.83% | 0.23285 | 1.01721 | 25 | 14/22 | 14/22 | 3.27 |
| Original | 326/372 | 87.63% | 0.20901 | 0.74051 | 14 | 15/22 | 15/22 | 4.27 |
| Pass 1 | 325/372 | 87.37% | 0.19310 | 0.45559 | 4 | 18/22 | 18/22 | 5.86 |
| Pass 2 | 331/372 | 88.98% | 0.17026 | 0.38091 | 2 | 19/22 | 19/22 | 7.68 |
| **Pass 3** | **333/372** | **89.52%** | **0.15705** | **0.34638** | **2** | **19/22** | **20/22** | **7.77** |

¹ **Raw mean log loss is infinite for every method** because at least one eventual winner never won a draw. For Pass 3 these were Sydney 2011 and Ballina 2015. For a finite comparison only, I used the natural log and half a count per candidate, `−mean ln((winner draws + 0.5) / (50,000 + 0.5 × field size))`. Flooring the winner probability at one draw instead gives 0.96480 for uniform swing and 0.34281 for Pass 3. Neither convention changes the simulation or any other score.

| Election | Correct, uniform → Pass 3 | Brier | Log loss¹ | Winners with zero draws | 80% covered | 95% covered |
|---|---:|---:|---:|---:|---:|---:|
| 2011 | 82 → 83 | .21405 → .16770 | .68973 → .40753 | 3 → 1 | 3 → 4 of 5 | 3 → 4 of 5 |
| 2015 | 82 → 85 | .22012 → .15893 | 1.14622 → .35983 | 8 → 1 | 3 → 4 of 5 | 3 → 4 of 5 |
| 2019 | 83 → 83 | .15351 → .11927 | .62938 → .25503 | 4 → 0 | 4 → 5 of 6 | 4 → 6 of 6 |
| 2023 | 76 → 82 | .34356 → .18231 | 1.57583 → .36316 | 10 → 0 | 4 → 6 of 6 | 4 → 6 of 6 |
| 2015–23 only | 241 → 250 of 279 | .23906 → .15351 | 1.11714 → .32600 | 22 → 1 | 11 → 15 of 17 | 11 → 16 of 17 |

[Scoring](../engine/model/backtest.py) gives each district one vote. Accuracy uses the highest-probability candidate. Brier sums squared probability errors over the entire field before averaging across districts. Coverage counts actual **bloc seat totals** inside inclusive central draw quantiles. There are five blocs in 2011 and 2015 and six thereafter, with One Nation separate. The 22 totals are correlated. The 95% intervals missed independents in 2011 and Greens in 2015. The 80% intervals also missed Others in 2019.

Against uniform swing, Pass 3 gained **2.69 percentage points** in accuracy, reduced Brier by **0.07575** (32.5%) and reduced smoothed log loss by **0.66390**. Coverage rose from 63.6% at both levels to 86.4% and 90.9% respectively. Its 95% intervals more than doubled in width, but mean 95% interval score improved from 39.86 to 11.41 (width plus 40 times the distance outside).

Among candidates at or above 90%, uniform swing averaged 99.70% and 312/349 won (89.40%). Pass 3 averaged 97.40% and 238/243 won (97.94%). The methods place different candidates in this group. The 2019 accuracy result illustrates the limits of the average gain. Pass 3 tied uniform swing at 83 and trailed Original's 84, despite having the best Brier of the three.

## Evidence audit against the [specification](../SPEC.md)

| Requirement | What the frozen path actually does | Finding |
|---|---|---|
| §§3, 7 · Timing and repeatability | [Snapshot and replay](../engine/model/replay.py) use 25 March 2011, 27 March 2015, 22 March 2019 and 24 March 2023, Sydney dates. I checked the eight [dated reports](pendulum-review.md) and the selected rows. Two waves per fold feed Labor, Coalition, Greens and Rest. | The primary figures agree. Report days and updated articles cannot establish precise first availability or revisions. A shared poll file contains later rows, but the code selects the target year's list and rejects future dates. |
| §3 · Candidate and outcome separation | [Ballot extraction](../engine/model/counts.py) keeps district, name and affiliation and serialises sorted keys. All four exports matched. I repeated prediction under a file-read allowlist that excluded target and future results CSVs, target counts and saved predictions. The scores were unchanged. | No direct target-result read detected. The identity files come from later returns, including three shortened 2011 Penrith names. No sealed nomination-day snapshots. A hash establishes consistency only. |
| §7 · Geography and transfers | All 93 [2007 primary rows and preference totals](https://www.parliament.nsw.gov.au/_media/documents/parliamentary-business/research/background-paper/nsw-2007-election-final-analysis.pdf) and both 93-seat pendulums for [2015](https://www.tallyroom.com.au/archive/nsw2015/pendulumnsw2015) and [2023](https://www.tallyroom.com.au/archive/nsw2023/pendulumnsw2023) agreed with the stored figures. The 2019 baseline uses local 2015 results. | Notional margins and pairs are pre-election concepts. They do not use the target finalists. Name continuity across redistributions is an approximation. |
| §§1, 7 · NSW Assembly and OPV | I re-extracted 77, 354, 382 and 376 exclusion events for 2011–23. Each fold uses only earlier events, with the 2007 indicative flows for 2011. The simulator eliminates candidates with exhaustion and supports non-classic pairs and separate Liberal and Nationals candidacies before aggregation. | All 1,189 events matched. Penrith and 19 inconsistent 2011 distributions remain excluded. Early transfers are sparse. The count approximates onward preferences. |
| §7 · Simulation and diagnostics | The joint draws reconcile to one winner in each of 93 seats and a majority at 47. [Primary MAE, RMSE and seat errors](calibration-v3.md) matched. Target winners, ten-point swing groups, errors, calibration bins and interval hits are scored after prediction. | These are retrospective election-eve tests. Four elections yield only three adjusted folds. They do not establish accuracy earlier in the campaign. |
| §7 · Model scope | The offline passes use [report-date aggregation](../engine/model/replay.py), distinct from [production polling](../engine/model/__init__.py). No fitted historical sample precision, house, mode, overlap or undecided corrections. No mapped ABS effects, local polls or fitted regional hierarchy. | Partial compliance. The Nationals proxy and candidate continuity are limited substitutes. The private scenarios test election-day simulations only. These replays cannot validate production intake or nowcasts. |

### What changed since Original

The [first](calibration.md), [second](calibration-v2.md) and [third](calibration-v3.md) passes mix quantities estimated from earlier elections with judgement calls. Risk below concerns fitting to observed 2015–23 errors. Even a rule with correctly dated inputs can reflect hindsight. The historical run calculates residuals and breakthrough counts only after each fold. The year guards check the training keys, but the selection of thresholds, weights and evidence has no independent freeze date before these elections.

| Pass and code | Added parameters and rules | Risk |
|---|---|---|
| 1 · [Residuals](../engine/model/calibration.py) | Observed minus Original mean primary. Half the Labor minus Coalition error in seats with both blocs. Centre within election, pool by contrast or candidate bloc and sample with replacement. Independent, Green and Other pools are separate. One Nation and unseen groups keep 2.5-point normal noise. | **Moderate.** Few elections, rare large errors, repeated seats and independence across local draws. |
| 1 · Common shock | Add a shared normal draw with variance `max(0, Σ(mean contrast² − 0.012²) / (n + 2))`. Two prior-election equivalents shrink excess variance towards zero. Preserve within-major proportions, split remaining support by the perturbed contrast, clip and normalise. Missing-major fallback uses original major noise. | **High** for the common variance. Only one to three earlier elections. The shrinkage strength is assumed. |
| 2 · [Candidate reweighting](../engine/model/swing_calibration.py) | Reallocate the Rest pool by exact district and name. Minimum weight .02, previous share if larger, .40 floor for prior winners, .20 for an Independent or Shooters matching an IND or SFF notional pair. A returning winner gets at least four times all other weights combined (80% of the pool), including after a party switch. Disabled for unnamed 2027 slots. | **High.** Chosen floors and switch treatment matter greatly for a handful of incumbents. The size of the pool limits the personal vote. |
| 2 · Major swings | Add shared and local Student t draws, both with 4 degrees of freedom and scale `seat_sd / 2` (1.25 points), bounded by available major support. | **High.** Both terms coexist with Pass 1 errors. Their scales and tails are weakly identified. |
| 2 · Breakthroughs | Train on earlier Original means below 15% and actual shares at least 20%. Smooth independent hits with Beta(1,9) and Others with Beta(1,49). At simulation use starting share below 15% and current draw below 20%. Target `.20 + .40 × Beta(2,4)`, rebalance simultaneous claims proportionally. | **High.** Different training and application gates, arbitrary thresholds, two Other hits before 2023 and possible double counting with residuals. |
| 2 · Party concentration | A Nationals candidacy defines the regional proxy. For each affiliation use `e = (regional districts + 2) / (all its districts + 10)`, `r = Nationals districts / 93`. Multiply the Others rate by `(e/r)²` or `((1−e)/(1−r))²` and a shared Gamma(shape 1, scale 1) per label. | **High.** Sparse labels, assumed smoothing, squared multiplier and campaign variance. Rates above one always pass the random gate. |
| 3 · [Selected by-elections](../engine/model/third/regional.py) | Use 75% prior by-election share and 25% anchor. Anchor winners at 40%, other candidates at their existing prior. Use 37.5% evidence weight for Upper Hunter 2021 alone. Scale all other candidates proportionally, refresh the local profiles and retain the statewide anchor. | **Very high.** Hand-selected districts, winner anchor, blend and a district-specific exception after inspecting errors. |
| 3 · Historical One Nation | Give a standing candidate half the previous same-name district share and half the median across previously contested districts. Substitute the median if no local observation. Skip if there is no earlier field. Rebalance locally as above. | **High.** Only one applicable general election. The 50% pooling weight has no independent replication. |
| 3 · [Forward-only inputs](../engine/model/third/candidates.py) | Pittwater uses the returning winner blend. Kiama replaces one former winner slot with the aggregate 2025 independent share. Port Stephens assumes one Nationals position replacing Liberal. No name coefficient. | **Scenario risk.** These use earlier information for 2027 only. The two by-election results have already been inspected. |
| 3 · [Conditional scenarios](../engine/model/third/scenarios.py) | One Nation level changes of −5, 0 or +5 points, regional contrast 0 or +10, or a separate Shooters stress up to +15 protecting One Nation. Half the 2023 local One Nation share with median fallback plus 2.5-point normal noise, centred on 2023 formal-vote weights. Common bound scaling with .999999 safety factor, then proportional redistribution. | **Unvalidated assumptions.** Six specified cases, no fitted likelihoods. These settings never enter historical scoring. |

Fitted values below use only **earlier Original runs**. Fractions in brackets are cumulative hits over eligible candidates before smoothing. The empirical residual pools are the centred observations themselves. One Nation residuals are collected when available but excluded from resampling.

| Target | Training years | Extra shared SD, points | Independent rate | Others rate |
|---|---|---:|---:|---:|
| 2011 | None | Off | Off | Off |
| 2015 | 2011 | 0 | 4.762% (4/95) | 0.645% (0/105) |
| 2019 | 2011, 2015 | 0 | 6.098% (9/154) | 0.280% (0/307) |
| 2023 | 2011, 2015, 2019 | 0.620 | 6.542% (13/204) | 0.522% (2/525) |
| 2027 | All four | 0.288 | 9.319% (25/269) | 0.392% (2/716) |

Inherited settings include the 120-day window, 30-day half-life, common and pollster SDs of 1.2 and 0.8 points, 1-point drift per square root of 30 days, 2.5-point local SD, zero regional SD, 1,000-unit transfer smoothing, 0.5-point group floor, .02 unmatched weight and 75% notional-pair allocation. The 2023-slot carry-forward and all-seat One Nation assumption also predate these passes. Seeds 4713–4716 control the core simulation, extra shared error, second-pass shocks and forward local noise respectively. They are reproducibility settings.

## Where the gains came from

### Eleven of 14 independent winners, 2015–23

This is recall among actual independent winners, selected **after** scoring. Pass 1 found two, Pass 2 nine and Pass 3 eleven. All eleven Pass 3 calls were sitting winners with either a prior general-election victory in the district or a selected intervening by-election win. There were no additional independent calls in those three elections.

| Election | Correct from prior general-election evidence | Added by Pass 3 | Missed |
|---|---|---|---|
| 2015 | Greg Piper, Lake Macquarie | Alex Greenwich, Sydney | None |
| 2019 | Piper and Greenwich | Joe McGirr, Wagga Wagga | None |
| 2023 | Piper, Greenwich, McGirr, Roy Butler in Barwon, Helen Dalton in Murray and Philip Donato in Orange | None | Gareth Ward in Kiama, Michael Regan in Wakehurst and Judy Hannan in Wollondilly |

Butler, Dalton and Donato won in 2019 for Shooters, Fishers and Farmers (SFF). Their earlier winner flags and their 2023 independent ballot labels drove the switch rule. The 2023 pendulum still listed **SFF** for all three. Ward also matched a previous winner, but the Rest pool was small. Regan had no exact previous match and Hannan had stood without winning. This record gives little evidence of detecting new independents.

### One Nation in 2023

The previous 12 contested seats supplied a **7.63955%** median. Six of the 17 target districts had a same-name 2019 observation. Their primary MAE fell from 4.71 to 2.47 points. The other eleven received the median and improved from 5.05 to 3.50. Thirteen individual errors fell. The code used the 2023 identities to determine where the party stood, with historical poll support pooled under Rest. I independently checked each starting share against the 2019 returns. Neither the target primaries nor a fitted 2023 statewide One Nation share entered the rule.

| 2023 input comparison, same seeds | One Nation primary MAE, points |
|---|---:|
| Pass 2 | 4.92882 |
| Pass 2 plus only the by-election inputs | 4.92709 |
| Pass 2 plus only the One Nation inputs | 3.13655 |
| Pass 3 | 3.13554 |

The median rule explains the gain. Its design was informed by the historical errors and its only applicable test is 2023. With no 2015 One Nation field, 2019 MAE moved from 4.216 to 4.234. Neither year had a One Nation winner. These candidate errors in contested districts cannot validate a statewide swing.

### Intervening winners and the 2019 misses

I checked all eight historical candidate entries against the [by-election evidence](calibration-v3.md#evidence-and-selection-limits), including year, formal denominator, first preferences and win flag. The code checks identities, years and vote bounds. It trusts the hand-entered results, flags and selection of districts. The historical priors below are pre-swing shares.

| Evidence → next general election | Status at the by-election | Prior, Pass 2 → Pass 3 |
|---|---|---:|
| Sydney 2012 → 2015, Greenwich | Won | 16.40% → 45.47% |
| Orange 2016 → 2019, Donato | Won | 0.72% → 27.82% |
| Murray 2017 → 2019, Dalton | Lost | 14.85% → 27.31% |
| Cootamundra 2017 → 2019, Matthew Stadtmiller | Lost | 1.55% → 17.85% |
| Wagga Wagga 2018 → 2019, McGirr | Won | 3.30% → 29.07% |
| Wagga Wagga 2018 → 2019, Seb McDonagh | Lost | 3.30% → 8.26% |
| Upper Hunter 2021 → 2023, Dale McNamara | Lost, One Nation to independent | 3.78% → 6.98% |
| Willoughby 2022 → 2023, Larissa Penn | Lost | 12.93% → 25.48% |

**Neither Orange nor Wagga Wagga was missing in Pass 3.** Both winners had been absent from the 2015 general-election baseline. Across [all ten 2016–18 by-election districts](https://www.parliament.nsw.gov.au/_media/documents/parliamentary-business/research/background-paper/nsw-2019-legislative-assembly-election.pdf#page=45), Pass 3 called eight correctly. All ten by-election winners contested in 2019. Only Donato and McGirr got explicit winner adjustments.

| District | Eventual 2019 winner | Win probability, Pass 2 → 3 | Diagnosis |
|---|---|---:|---|
| Wagga Wagga | McGirr | 5.65% → 60.26% | Corrected. Adding only McGirr's prior to Pass 2 gave 54.94%, enough to change the call. |
| Orange | Donato | 0.66% → 43.82% | Still missed. The Nationals led at 51.52%. The signal was present but insufficient. |
| Murray | Dalton | 0.54% → 30.23% | The model favoured Austin Evans, the actual 2017 winner. Rewarding that winner would favour the wrong candidate. |
| Barwon | Butler | 1.01% → 1.01% | No intervening by-election. Prior winner continuity cannot explain this miss. |

The seven other 2019 misses were Ballina, Coogee, East Hills, Lismore, Monaro, Tweed and Upper Hunter. None had a by-election in that term. The only changes in most likely winner from Pass 2 to 3 across all years were Greenwich in 2015 and McGirr in 2019. The model missed all three 2019 SFF wins. All seven correct minor-party calls out of twelve in 2015–23 were Greens.

Across the seven selected district-years the sum of district Brier reductions was **4.87190 of 4.91363** overall. The remaining 272 adjusted contests improved by only **0.00015 per contest**. This decomposition describes where the change occurred. It cannot establish causation. The simulator consumes a shared stream of random numbers, so changing eligibility or the number of breakthrough draws can also move later seats slightly.

## By-election holdout

**There is no native by-election mode.** [The historical wrapper](../engine/model/replay.py) admits only specified general-election dates and a four-year lag. Reusing the next general-election snapshot would introduce future candidates, polls and sometimes the by-election result itself. I used a separate local input adapter to call the unchanged `_draws`, `SwingCalibration` and OPV routines. This evaluates the frozen simulation under reconstructed conditions. It cannot certify an end-to-end by-election forecast.

I found 28 Assembly contests on 16 dates between the 2011 general election and the review date in the [NSWEC results](https://elections.nsw.gov.au/elections/past-results/state-election-results) and [reports](https://elections.nsw.gov.au/about-us/reports/election-reports). All 191 candidates had opponents. A missing major bloc is different from an unopposed return. I counted a race as standard when Labor or Country Labor faced at least one Liberal or National. Port Macquarie had both Coalition parties and no Labor.

### What counts as unused

* **Nine already used.** The seven historical districts in the evidence table plus Pittwater 2024 and Kiama 2025. Even the forward-only inputs make those outcomes unsuitable for a claim of untouched validation.
* **Two held aside.** [Bega 2022](https://www.tallyroom.com.au/archive/nsw2023/bega2023) appears in the 2023 pendulum as Labor +5.1, the by-election result. [Northern Tablelands 2013](https://www.tallyroom.com.au/archive/nsw2015/ntablelands2015) changed from independent to Nationals before the 2015 pair was selected. The numerical 27.6-point margin is redistributed, so I conservatively excluded the seat for possible holder information. [Monaro](https://www.tallyroom.com.au/archive/nsw2023/monaro2023) and [Strathfield](https://www.tallyroom.com.au/archive/nsw2023/strathfield2023) use the earlier general-election margins, including redistribution.
* **Seventeen with no identified use.** Five had both majors and twelve lacked one. Thirteen had a qualifying dated statewide report in this review. “Unused” means no identified by-election result input or known tuning on that contest. The historical design and subsequent general elections were already inspected. No sealed, prospectively reserved sample exists.

### Scores

The main test covers 19 races on nine dates. It uses one documented, pre-election statewide poll per eligible date. Ballot and scoring records were transcribed separately from public results, so the exercise was retrospective. The evaluation script read the outcomes only after fixing predictions for all dates. There was no fitting on the by-elections. Log loss below uses raw probabilities, since every actual winner won at least one draw. Primary MAE weights candidates equally. The general-election measure of statewide 80% and 95% coverage is inapplicable because the rest of the Assembly was not up for election.

| Dated polls | Field | Correct | Brier | Log loss | Primary MAE, points |
|---|---|---:|---:|---:|---:|
| **Unused** | **Both major blocs** | **2/3** | **.36423** | **.53600** | **3.47** |
| Unused | Labor absent | 6/6 | .09074 | .18733 | 4.19 |
| Unused | Coalition absent | 4/4 | .00417 | .04633 | 4.43 |
| Unused | Either absent, subtotal | 10/10 | .05611 | .13093 | 4.28 |
| All eligible, including exposed | Both major blocs | 4/7 | .68723 | 1.65791 | 6.06 |
| All eligible, including exposed | Either absent | 11/12 | .17322 | .28104 | 4.61 |

The standard holdout spans just **two dates**. Gosford was missed (31.15% for winner Liesl Tesch), Monaro was correct (91.87% for Nichole Overall) and Strathfield was correct (69.99% for Jason Yat-Sen Li). All three were party holds. The four unused contests after the last general election were Northern Tablelands, Epping, Hornsby and Port Macquarie. All four lacked Labor. There is **no unused post-2023 two-major test**. In Port Macquarie the leading candidate won only 45.94% of draws. Candidate-level scoring matters even with a major absent.

### Coverage of the historical record

I also ran all 28 under a common **no-swing sensitivity**. This holds the statewide mean at the prior with the original 1.2-point common uncertainty and one day of drift, omitting poll-specific variance. This separate experiment uses no poll observations. On the five unused standard contests it scored 3/5, Brier .51870 and raw log loss 1.84406. Miranda's winner received just 16 wins in 50,000 draws. On the twelve unused missing-major contests it scored 12/12, .04662 and .10967. Including exposed cases, the corresponding results were 8/13 (.65303, 1.80947) and 13/15 (.26241, .47583).

In the ledger, **bold** means missed in the no-swing test. The top call was the same in each of the 19 paired runs. A dagger (†) marks prior use and a double dagger (‡) marks a margin exclusion. A dash in the last column means no complete, timely poll was verified for this test. For example, [5 October 2017 fieldwork](https://theconversation.com/nsw-reachtel-coalition-leads-52-48-as-one-nation-slumps-xenophon-tied-or-ahead-in-sas-hartley-85525) was described after polling. The [19 May 2021 report](https://www.thenewdaily.com.au/news/politics/2021/05/19/poll-berejiklian) confirmed the major primaries but lacked the required Greens figure.

| Polling day | Both major blocs | Labor absent | Coalition absent | Statewide evidence by Sydney date |
|---|---|---|---|---|
| 19 Nov 2011 | Clarence | | | — |
| 25 Aug 2012 | | | Heffron | — |
| 27 Oct 2012 | | **Sydney**† | | — |
| 25 May 2013 | Northern Tablelands‡ | | | [Nielsen, 26 Mar](https://www.pollbludger.net/2013/03/26/nielsen-63-37-to-coalition-in-nsw/) |
| 19 Oct 2013 | **Miranda** | | | — |
| 25 Oct 2014 | | | Charlestown, Newcastle | [Morgan, 5 Oct](https://theconversation.com/state-polling-and-nz-final-results-32542) |
| 12 Nov 2016 | **Orange**† | | Canterbury, Wollongong | [Newspoll, 11 Oct](https://theconversation.com/labor-maintains-52-48-lead-in-newspoll-66362) |
| 8 Apr 2017 | **Gosford** | Manly, North Shore | | [ReachTEL, 21 Jan](https://theconversation.com/nsw-reachtel-coalition-has-big-lead-with-one-nation-at-16-3-71683) |
| 14 Oct 2017 | Cootamundra†, Murray† | | Blacktown | — |
| 8 Sep 2018 | **Wagga Wagga**† | | | — |
| 22 May 2021 | Upper Hunter† | | | — |
| 12 Feb 2022 | **Bega**‡, Monaro, Strathfield | Willoughby† | | [Resolve, 6 Dec 2021](https://theconversation.com/labor-maintains-clear-newspoll-lead-but-theres-been-an-overall-shift-to-the-coalition-since-october-172956) |
| 22 Jun 2024 | | Northern Tablelands | | [Resolve, 20 Jun](https://www.pollbludger.net/2024/06/20/resolve-strategic-labor-32-coalition-35-greens-11-in-new-south-wales/) |
| 19 Oct 2024 | | Epping, Hornsby, **Pittwater**† | | [Resolve, 19 Aug](https://www.pollbludger.net/2024/08/19/new-south-wales-resolve-strategic-poll-hornsby-and-epping-by-elections-liberal-council-candidates-fiasco/) |
| 15 Mar 2025 | | Port Macquarie | | [RedBridge, 20 Dec 2024](https://www.pollbludger.net/2024/12/20/nsw-state-polls-resolve-strategic-and-redbridge-group/) |
| 13 Sep 2025 | Kiama† | | | [Resolve, 24 Jul](https://www.pollbludger.net/2025/07/24/resolve-strategic-labor-38-coalition-32-greens-13-in-new-south-wales/) |

I used the NSW Parliamentary Research Service's by-election tables for [2011–15](https://www.parliament.nsw.gov.au/_media/documents/parliamentary-business/research/background-paper/nsw-2015-election-analysis.pdf), [2015–19](https://www.parliament.nsw.gov.au/_media/documents/parliamentary-business/research/background-paper/nsw-2019-legislative-assembly-election.pdf) and [2019–23](https://www.parliament.nsw.gov.au/_media/documents/parliamentary-business/research/research-paper/2023-nsw-election-analysis-with-supplement-2025.pdf), with NSWEC ballot affiliations, returns and later reports. The [Charlestown count](https://results.elections.nsw.gov.au/SB1401/Charlestown/Parliamentary/FirstPreferencesReport.html) reconciles to 39,434 formal votes, resolving a transposed total in the parliamentary table. Credit for NSWEC results data goes to the State of New South Wales through the NSW Electoral Commission, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The private analysis uses aggregate facts and identity matches.

**Adapter assumptions.** For each date I used the preceding general election's boundaries, votes and identity fields. I replaced only districts voting that day with sorted ballot identities and affiliations, retaining exact prior matches and unique surname identifiers for other entrants. Non-voting fields provide the 93-seat context for the swing anchor, exposure and joint draws. Only contested districts were scored. The adapter reproduced the 2019 pre-evidence priors, transfers and profiles exactly when given the corresponding field.

The next general-election year tells the code which earlier elections may supply training data. Transfers, residuals, breakthrough counts and One Nation pooling stop at the previous general election. The adapter excludes later ballots, notional pairs, by-election results, 2027 assumptions and synthetic nominees. Dated runs use the unchanged historical four-group aggregator, one day to polling and the 120-day window. The poll sample is selective and includes secondary reporting. Incumbent departures, tactical non-entry and local campaigns can make general-election assumptions unreliable.

## 2027 announcement check

The [register](../engine/model/third/candidates.py) at the 18 December cut-off contains 76 names across 60 districts, including 43 Greens. Its date guard rejects earlier cut-offs and historical elections. It records one check date for the whole register. This tests the supplied snapshot without certifying each announcement date. The [announcements and assumptions](calibration-v3.md#candidate-evidence-checked-on-18-december-2026) are applied **after** priors, transfer matrices and party profiles have been assembled. There is no vote bonus or penalty for an empty name.

| Input comparison, same seeds and 50,000 draws per case | Result |
|---|---|
| Full register versus removing all 43 Greens | Exact numerical equality in **all six** cases, including each candidate's mean primary, win probability, winner–runner counts, exhaustion, joint winners, margins and bloc summaries. Only identifiers differed. |
| Full register versus no announcements | Exact numerical equality for central, lower, surge and SFF breakthrough. In both regional cases probabilities changed, including for unannounced candidates. No most likely winner changed. |
| Isolate the structural difference | Removing identifiers and reversing only Port Stephens' Liberal to Nationals change made the input objects identical. Greens-only inputs also matched the empty register after stripping names. |

Port Stephens raises the Nationals proxy from 20 to 21 districts. Both parties map to Coalition in the count. The updated field affects One Nation targets only in the two cases with a non-zero regional contrast. Statewide centring then moves support elsewhere. The earlier profiles still use the 2023 labels for concentration and the SFF stress. There is no SFF position in Port Stephens.

In the regional and regional-surge cases respectively, mean primaries changed for all **562 unannounced positions** and win probabilities changed for 393 and 452. Among those positions the maximum absolute win-probability changes were **5.47 and 25.20 percentage points** in Port Stephens, and 0.954 and 0.980 points elsewhere. No bloc moved by as much as 0.17 expected seats. These are sensitivity differences only. Forecast levels, district projections and draw files remain private.

The 638 positions include 93 Labor, 74 Liberal, 21 Nationals, 93 Greens, 93 One Nation, 68 independent and 196 other positions. Unknowns include 75 Labor, 72 Liberal, 15 Nationals and 88 One Nation. The skew towards Greens names did not suppress rivals. Keeping the 2023 field, assuming universal One Nation entry, reusing prior local support and retaining one Coalition slot in Port Stephens remain substantive risks. The [official ballot draw on 25 February 2027](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) is the appropriate point to reconcile entrants, withdrawals and dual nominations.

## Reproduction and safeguards

The local freeze used Python 3.15.3, NumPy 2.5.5, batches of 10,000 and the 13 code hashes in `private-manifest-v3.json`. The historical Pass 3 archive SHA-256 is `1e9438a86d5932ae5937ffbd5362fd2b8197ec931af02c1d3650163bee528108`. The by-election script held predictions in memory and hashed them before it read outcomes. Their digest across both tests was `39034868c06b00b07f676c7e54bf8ea83b2487e569c639266f1656880a21cc88`.

For local review, the audit scripts, identity-only fields, dated waves and separate scoring file reside in the Git-ignored `.local-data/pass3-audit/` directory. These commands require the original private checkout. They bypass the archive-writing entry points.

~~~powershell
.venv\Scripts\python.exe -B .local-data\pass3-audit\evidence.py
.venv\Scripts\python.exe -B .local-data\pass3-audit\history.py
.venv\Scripts\python.exe -B .local-data\pass3-audit\attribution.py
.venv\Scripts\python.exe -B .local-data\pass3-audit\holdout.py
.venv\Scripts\python.exe -B .local-data\pass3-audit\register.py
.venv\Scripts\python.exe -B -m pytest engine -q -p no:cacheprovider
~~~

All 200 engine tests passed. File hashes matched before and after, including the model, specification, original inputs and archived forecast files. Public reports were checked for reference only. No restricted reader, paid service, billing, deployment, Neon write, GitHub Actions run or publication was initiated. The hosted settings were left untouched. The by-elections scored here must now be treated as seen in any later model review.

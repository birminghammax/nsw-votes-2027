# Pass 4 | Private calibration and decision

18 December 2026 · Stages 4A–4E · **Do not promote.** Retain the frozen Pass 2 and Pass 3 comparators. No live model, published output or existing forecast changed.

Pass 4 called 334/372 correctly and gave every winner a finite raw log score. Its probabilities were less accurate than Pass 3's by Brier score. Three mandatory gates failed, including the comparison outside the seven previously selected contests. The largest remaining systematic weakness was assigning too little probability to candidates outside the major blocs. No adjustment followed scoring.

## Frozen decision

The [decision record](pass4-protocol.md) was written and hashed before implementation. Its SHA-256 is `74d264e703aab22c441943395a672961a3d787cd39393d6588a141e0fba56698`. The [review runner](../engine/pass4/review.py) checks it, seals inputs and code before scoring, and refuses conflicting archives. Primary seed 4713, 50,000 joint draws per election, same election-eve fields and polling rules as the [Pass 3 audit](pass3-audit.md). Lower loss and interval score are better.

| Test | Frozen requirement | Observed | Decision |
|---|---:|---:|---|
| Most likely candidate correct | ≥330/372 | 334/372 (89.78%) | Pass |
| Mean field Brier | ≤.16500 | .16894 | **Fail** |
| Brier outside the seven, 2015–23 | ≤ Pass 2's .14742 | .14899 over 272 | **Fail** |
| Native log loss | Finite | .35679 | Pass |
| Audit half-count log loss | ≤.36500 | .35627 | Pass |
| 80% coverage | ≥18/22 | 18/22 | Pass |
| 95% coverage | ≥21/22 | 20/22 | **Fail** |
| Mean 95% interval score | ≤11.41 | 11.09 | Pass |
| Seed spread | ≤.002 Brier and ≤3 calls | .000134 and 2 | Pass |
| Positive standing-candidate probabilities | All | 2,168/2,168 | Pass |
| Allocation and reconciliation | 93 winners, majority at 47 | Checked every general-election draw | Pass |
| Free scalar count | ≤6 | 6 | Pass |

No district-specific weights or winner bonuses remain in Pass 4. Input read restrictions, numerical invariance and archive checks passed within the scope below. Historical provenance still falls short of sealed pre-election nominations. Prospective gates remain open. The runner's numeric gate file is only one part of the decision.

## 4A–4D | What changed

**4A.** The [register](../engine/pass4/evidence.py) validates 191 candidates in 28 Assembly by-elections on 16 dates against the audited local fields, first preferences, formal totals and winners. Scoring files are split by date. A fixed nine-area district-name crosswalk uses broad physical geography independently of nominations. It covers all four historical vintages. Same-name continuity through redistributions is a proxy, with no overlap-weighted historical GIS or fitted demographic effects. The inherited pendulums can already embed intervening results, particularly Bega. A new source freeze cannot establish when a reconstructed ballot or revised article first became available.

**4B.** [Field preparation](../engine/pass4/fields.py) starts from Original. It considers the latest intervening contest in every matching district. The same blend applies to every matched candidate when both major blocs stood. Missing-major events retain identity and winner metadata only. In particular Sydney 2012 and Willoughby 2022 supply no numerical blend. Orange, Cootamundra, Murray, Wagga Wagga and Upper Hunter use the register. Pittwater and Kiama have no special forward adjustments.

Returning independent and other-party candidates use observed personal support. For a change away from an organised party, subtract its earlier contested-seat median and retain any positive excess. An unmatched independent cannot directly inherit a departed independent's personal result. Rebalance the unreserved field proportionally. The inherited notional-pair baseline, unmatched weights and within-group swing still matter. Winner status is audited separately and has no fitted premium. Removed the 75% and 37.5% evidence weights, 40% anchor, prior-winner share floors, forced Rest allocation, breakthrough thresholds, Beta targets, squared concentration and Gamma multipliers. Original's separate 75% notional-pair allocation remains.

The register expands abbreviated identities using public [NSWEC reports](https://elections.nsw.gov.au/about-us/reports/election-reports), including [Clarence](https://elections.nsw.gov.au/getmedia/e07e0ba9-a140-4bff-a1ac-62e622f38cc7/2011-clarence-state-by-election-report.pdf#page=19), [Gosford](https://elections.nsw.gov.au/getmedia/4d072812-4815-4b9f-8420-60ac50b2233c/2017-gosford-state-by-election.pdf#page=18), [Cootamundra](https://elections.nsw.gov.au/getmedia/fdec316a-6302-40cc-9295-18b5b02d2dba/2017-cootamundra-state-by-election-report.pdf#page=5), [Murray](https://elections.nsw.gov.au/getmedia/f487a007-8621-45a0-9c74-105cbeda6afe/2017-murray-state-by-election-report.pdf#page=5), [Wagga Wagga](https://elections.nsw.gov.au/getmedia/b8fdfe83-a83c-43e2-ae55-e44f4b3f632e/2018-wagga-wagga-state-by-election-report.pdf#page=7) and [Bega](https://elections.nsw.gov.au/getmedia/6904219b-627d-4bbc-847c-07048e02857d/2022-bega-state-by-election-report.pdf#page=6). Unresolved surnames and differing given names are left unmatched. The manual crosswalk is incomplete, so the register is exhaustive at contest level only. All 41 identified returns have paired diagnostics. Of these, 28 had comparable fields (4, 14 and 10 by target year). Primary MAE in this group fell from 7.84 points in Original to 5.94 in Pass 4. For 13 missing-major matches it moved from 8.77 to 8.22.

**4C.** [Joint simulation](../engine/pass4/draws.py) keeps the existing statewide polling and drift draws. Standardised t(4) local and shared region-by-affiliation shocks replace stacked residuals and breakthrough gates. Non-major candidates, including Greens, share a scale multiplier. Independents share an area factor, while labelled minor parties have their own. Random streams use stable seat and slot keys. Negative support is clipped and renormalised, with the highest latent score winning an all-nonpositive primary draw.

One local shock per draw rotates across the ballot. Integrate its exact t-tail above the sum of opponents' positive scores. Above that threshold the candidate has an outright majority. Below it, reuse the ordinary draw or sample the lower truncated law and run OPV again. This accounts for non-monotone elimination paths. The resulting marginal probabilities sum to one and drive Brier, reliability, accuracy and raw negative natural log loss. Ordinary joint draws drive seat counts, intervals and government probabilities. The estimators agree in expectation, with a maximum observed marginal difference of .0895 percentage points.

The minimum native probability was 3.87 × 10⁻⁸. Although 192 candidates recorded no ordinary victories, none was an actual winner. Sydney 2011 and Ballina 2015 winners received about .022% and .084% respectively. Rare-event support fixes infinite scores without establishing well-calibrated tails. The comparison-only half-count loss uses (ordinary wins + .5)/(50,000 + .5 × field size).

**4D.** [Regional pooling](../engine/pass4/fit.py) uses only earlier verified exclusions. Pool exhaustion by source and destination weights by source, continuing group and available exposure. Shrink each local ratio towards its statewide estimate with one shared pseudo-count. Renormalise transfers over surviving candidates at each elimination. The statewide layer retains its inherited 1,000-unit smoothing and 2007 indicative fallback. Sparse flows and the historical approximation of onward preferences remain limitations.

### Six estimated scalars

| Target | Continuity | Local SD, pp | Regional correlation | Challenger multiplier | OPV strength | Entry strength |
|---|---:|---:|---:|---:|---:|---:|
| 2011 | 0 | 2.500 | 0 | 1 | pooled | pooled |
| 2015 | 0 | 7.130 | .0405 | .9749 | 66.69 | pooled |
| 2019 | 1 | 7.130 | .1222 | .8035 | 137.10 | pooled |
| 2023 | 1 | 6.661 | .1180 | .7907 | 120.82 | 32.74 |
| 2027 inputs | 1 | 6.744 | .1080 | .7936 | 141.13 | 5.16 |

Estimate continuity by bounded least squares on earlier candidate changes. The estimate hit the upper boundary from 2019 onwards, initially from just four comparable matches. This is weak identification. Local SD is the RMS of election-and-group-centred earlier major errors relative to pre-noise poll centres. Regional correlation uses within-area major residual pairs. The challenger multiplier is the corresponding non-major to major RMS ratio. Both pooling strengths use beta-binomial moments. No earlier information gives zero continuity and correlation, inherited 2.5-point scale, unit multiplier and statewide pooling. Candidate histories, regional cell statistics, fixed distribution, geography, scenario definitions and inherited polling settings are additional model assumptions outside the six free scalars.

## 4E | Paired replay

| Method | Correct /372 | Brier | Raw log | Half-count | 80% /22 | 95% /22 | Mean 95% width | 95% score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Uniform swing | 323 | .23281 | ∞ | 1.01029 | 14 | 14 | 3.50 | 39.86 |
| Simple average | 323 | .23285 | ∞ | 1.01721 | 14 | 14 | 3.27 | 45.09 |
| Original / A | 326 | .20901 | ∞ | .74051 | 15 | 15 | 4.27 | 37.00 |
| Pass 1 | 325 | .19310 | ∞ | .45559 | 18 | 18 | 5.86 | 22.23 |
| Pass 2 | 331 | .17026 | ∞ | .38091 | 19 | 19 | 7.68 | 13.14 |
| Pass 3 | 333 | .15705 | ∞ | .34638 | 19 | 20 | 7.77 | 11.41 |
| B · universal inputs with Original noise | 331 | .17477 | ∞ | .51629 | 17 | 17 | 4.18 | 16.91 |
| C · add correlated tails | 331 | .16697 | .35143 | .35095 | 18 | 20 | 5.55 | 11.00 |
| D · add regional OPV | 334 | .16894 | .35679 | .35627 | 18 | 20 | 5.64 | 11.09 |

All six predecessor methods reproduced archived scores. A is Original with the evidence infrastructure available. B includes the change to regional contested-seat medians for One Nation. Historical ballots fix actual entrants, so nomination uncertainty is evaluated separately. Adding regional OPV gained three calls while worsening Brier by .00197. C also fails the Brier gates. Neither stage qualifies as a substitute. Pass 4 beat Pass 2 by .00133 overall, behind Pass 3 by .01189. Across the seven formerly selected cases the summed Brier fell from 7.644 to 6.501 against Pass 2. The remaining 272 adjusted cases worsened by .00157 each on average.

| Election | Correct | Brier | Native log | Primary MAE / RMSE, pp | 80% | 95% | ≥90% predicted / won |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2011 | 83 | .17010 | .35732 | 4.58 / 7.08 | 4/5 | 4/5 | 99.35% / 74 of 77 |
| 2015 | 83 | .20322 | .39729 | 3.86 / 5.52 | 4/5 | 5/5 | 98.79% / 64 of 67 |
| 2019 | 87 | .11523 | .25373 | 3.34 / 4.97 | 5/6 | 6/6 | 97.81% / 64 of 66 |
| 2023 | 81 | .18721 | .41881 | 4.12 / 6.08 | 5/6 | 5/6 | 97.94% / 67 of 71 |
| All | 334 | .16894 | .35679 | 3.96 / 5.93 | 18/22 | 20/22 | 269 of 281 won |

Mean signed seat errors below are simulated minus actual. The last column compares summed native candidate probabilities with actual wins outside Labor and the Coalition. Private archives retain ten-point calibration bins by election and bloc.

| Year | Labor | Coalition | Greens | Independents | One Nation | Others | Non-major expected / won |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2011 | −2.22 | +3.31 | +.08 | −2.08 | — | +.90 | 2.91 / 4 |
| 2015 | −1.04 | +2.90 | −1.78 | −.18 | — | +.10 | 3.14 / 5 |
| 2019 | +4.01 | −.82 | −.47 | −.59 | +.005 | −2.13 | 5.81 / 9 |
| 2023 | −.70 | +4.36 | +.13 | −3.89 | +.006 | +.09 | 8.34 / 12 |

The 95% intervals now contain the 2015 Greens total but miss independents in 2011 (0–2 versus 3) and 2023 (4–7 versus 9). At 80%, Greens 2015 and Others 2019 also miss. Mean 80% width was 3.73 and interval score 6.45. Scores use width plus 2/α times the distance outside. The 22 inclusive central bloc intervals are correlated. Narrower intervals improved average score without curing under-coverage.

Pass 4 found 9/14 independent and 9/12 minor-party winners in 2015–23. Tamworth 2015 alone added 1.37 district Brier against Pass 2. Rebalancing around a returning independent left the Nationals at 29.7% before swing despite an earlier 55.0% primary. Sydney 2015 lost Greenwich's old exception. These are diagnostics, with no overrides.

| Seed | Correct | Brier | Native log | Half-count | 80% / 95% |
|---|---:|---:|---:|---:|---:|
| 4713 | 334 | .168938 | .35679 | .35627 | 18 / 20 |
| 8713 | 332 | .169061 | .36231 | .36163 | 18 / 20 |
| 12713 | 334 | .169072 | .35916 | .35850 | 18 / 20 |

Aggregate stability passed. Correctness changed in Northern Tablelands and Wallsend 2011, Murray 2019 and Port Macquarie 2023 across repeats. The matched component run exactly reproduced the primary run's full district scores.

### Orange 2019 and intervening results

Donato's [2016 first preferences](https://elections.nsw.gov.au/getmedia/ae9365df-faa9-4e65-b490-3031b1cf6df0/2016-orange-state-by-election-report.pdf) replaced the .72% starting share with 23.76%. His actual 2019 primary was 24,718/50,295 (49.15%). The 2016 win was present. The universal rule had no separate mechanism for subsequent consolidation.

| Orange diagnostic | Mean primary | Final pair | Win | Mean exhausted in district |
|---|---:|---:|---:|---:|
| B · continuity | 27.49% | 97.09% | 1.21% | 16.38% |
| C · correlated tails | 26.21% | 81.33% | 11.16% | 18.28% |
| D with regional correlation set to zero for diagnosis | 26.27% | 80.87% | 4.47% | 19.80% |
| D · full | 26.21% | 80.21% | 4.52% | 19.87% |

The primary shortfall was 22.94 points. Turning off shared regional error while holding scale constant had little effect. Changing the transfer layer reduced his estimated win probability by 6.64 points. These contrasts cannot identify a causal incumbency effect. Regional OPV also reduced Dalton's probability in Murray from 65.15% to 49.75% and McGirr's in Wagga Wagga from 55.19% to 44.61%. Both were still the most likely winners on seed 4713. Pass 3 assigned Donato 43.82% and also missed Orange. The comparison does not justify an Orange-specific fix.

### By-election development replay

All 28 outcomes are seen. Use prior general-election training only, earlier intervening evidence, a day-before cutoff and the reconstructed actual local field. The adapter rebuilds the 93-seat anchor and simulates each target district for 50,000 draws. The neutral run has zero mean statewide swing. The dated subset uses the same qualifying poll file as the earlier audit. Rows overlap between designs and are excluded from the general-election metrics.

| Evidence | Major participation | Correct | Brier | Raw log | Primary MAE / RMSE, pp |
|---|---|---:|---:|---:|---:|
| Neutral | Both | 8/13 | .66899 | 2.35768 | 5.44 / 8.66 |
| Neutral | One absent | 13/15 | .29735 | .94003 | 5.89 / 9.84 |
| Dated | Both | 4/7 | .71874 | 2.12822 | 5.40 / 8.35 |
| Dated | One absent | 11/12 | .20621 | .49084 | 5.32 / 8.48 |

These are contested races. A missing major is a separate field condition. Standard-contest performance is weak. These samples include cases previously used for development, so the earlier 2/3 and 10/10 unused subsets are different denominators. Prediction digest before by-election scoring was `b2b7ac694043026fbb7173303ed63c4713edc3dec2dc5ac18f215bdf06bdff14`.

### One Nation, nominations and Port Stephens

Conditional primary MAE was 3.87 points in 2019 and 3.02 in 2023 (Pass 3 in 2023 was 3.14). Earlier regional contested-seat medians replace the fixed local/median blend, with a statewide contested-seat fallback. No absent-seat primary zeros enter the median. In the one possible historical entry comparison, a 2019-only model expected 12.41 entrants against 17 in 2023. Binary Brier across 93 seats was .14425, versus .18280 for previous-field persistence and .81720 for universal entry. This is one retrospective comparison with a known district list, no comparable dated announcement history and no test of a statewide surge.

The private 2027 recruitment model uses earlier local entries and regional neighbours shrunk towards the statewide rate. Draw a common historical slate-size deviation, then district participation conditional on that deviation. The primary nomination benchmark is the historical propensity alone. There are no verified announcement-to-nomination retention rates. An explicit announced-field scenario conditions the five announcements on standing. A separate expansion stress halves the remaining gap to full entry, and full entry is a fourth sensitivity. No probabilities are assigned to these scenarios. Announcements change the conditional scenario, with no invented retention uplift in the historical benchmark.

If One Nation is absent, its slot and transfer destinations are removed for that draw. Remaining votes are renormalised locally. The statewide polling share is a swing input, with no requirement to concentrate all reported support into the smaller field. Realised statewide support can differ materially from that input. Other unconfirmed positions remain inherited slots. New entrants and withdrawals outside this entry experiment require a verified field. No new 2027 district or seat forecast is included here.

The fixed geography removed the Nationals-candidacy dependency. Removing Greens names or Coalition announcements produced identical canonical numeric inputs. Separate 50,000-draw runs for the announced scenario matched all margins, winners, marginal estimates and government summaries exactly. A genuine Liberal/Nationals dual nomination splits one Coalition prior, retains separate candidates in OPV and aggregates after counting. Synthetic tests covered this distinction and the nomination handover.

## Audit boundary and next holdout

The four general elections, all 28 by-elections and 2023 nomination diagnostic are development data. Earlier-only training keys, dated result partitions, poll cutoffs and a local file-open allowlist separate prediction from scoring. Hashing the input inventory and preparing dated splits occur outside prediction. The combined field and wave files still contain multiple dates. Selection is by election or event date. The predecessor evidence rerun checked all 1,189 retained exclusion events. The prior 2011 exclusions still apply. The offline path does not validate production polling intake, earlier campaign performance, nowcasts, or every [SPEC §7](../SPEC.md) feature.

Keep future unseen by-elections separate by major participation. The private pre-nomination freeze has SHA-256 `0a20087793e6078598b584f68249456c050375af287e791f59335197537a56e5`. At the [NSWEC ballot release](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) on or after 25 February 2027, verify and preserve the complete Assembly field and release timestamp. Run [release_score](../engine/audit_pass4.py) on that field against the frozen digest before [official_field](../engine/pass4/fields.py) rebuilds the candidate and transfer arrays. The release helper requires supplied verified inputs. No automatic download or publication is configured.

Freeze matched Pass 2, 3 and 4 election-eve predictions with the same official field, dated evidence, code and seeds before results. Score all 93 after finalisation. The real nomination and election gates cannot yet be evaluated. Keep the failure above on record even if a later holdout favours Pass 4. Any subsequent model revision needs its own freeze and separate evaluation.

## Reproduction and privacy

From the private checkout with its existing virtual environment, run the following PowerShell commands. The four legacy checks use the original local audit scripts. New prediction runs require an identical input and code manifest. Every archived result is write-once or byte-checked.

~~~powershell
$env:PYTHONPATH = 'engine'
foreach ($step in 'evidence','history','holdout','register') {
    .venv\Scripts\python.exe -B ".local-data/pass3-audit/$step.py"
    if ($LASTEXITCODE) { throw "Legacy audit failed" }
}
foreach ($step in 'freeze','main','components','repeat','future','check') {
    .venv\Scripts\python.exe -B -m pass4.review $step
    if ($LASTEXITCODE) { throw "Pass 4 review failed" }
}
.venv\Scripts\python.exe -B engine/audit_pass4.py
.venv\Scripts\python.exe -B -m pytest engine -q -p no:cacheprovider
~~~

Private run key `89f6e8e67e5f0ffd63bfa16ae627fc0d79a6a9ac5e034255cf05e8e367aed30d`. Manifest file SHA-256 `96f3324fcfc7e5255c0b28cefce89d74b7adb443df8767dd19a728ff8177bedd`. The post-freeze reporting utility and synthetic tests are outside the prediction manifest. All **219 engine tests passed**. The original 76-file inventory, including 13 model code hashes and prior archives, matched after the runs.

The local outputs and raw data stay under Git-ignored `.local-data/`. Only private aggregate review material and code are intended for workspace review. Existing dependencies and public reports only. No paid services, billing changes, deployment, Neon writes, GitHub Actions runs, publication, staging or commits. Hosted settings were untouched.

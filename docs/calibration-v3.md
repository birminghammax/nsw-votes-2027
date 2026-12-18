# NSW Assembly calibration, third pass

18 December 2026 · Offline evaluation

**Keep the 2027 scenarios private.** More accurate estimates of local primary votes helped the historical model. They did not establish that it could predict a statewide One Nation surge or reliably identify minor-party seat wins.

## Four replays

Each run used 50,000 joint draws across 93 districts. The original and [second-pass](calibration-v2.md) results matched the archived scores exactly. The 2011 run remains the common starting point because it has no earlier full candidate replay. The next three elections used only earlier results for fitting. First preferences from selected intervening by-elections supplement the preceding general election.

| Election | Correct, pass 2 → 3 | Brier, pass 2 → 3 | Primary MAE / RMSE, points | Labor / Coalition seat error | 95% coverage |
|---|---:|---:|---:|---:|---:|
| 2011 | 83 → 83 | .1677 → .1677 | 4.57 / 7.07 | −2.09 / +3.21 | 4/5 |
| 2015 | 84 → 85 | .1725 → .1589 | 4.29 / 5.56 | −1.79 / +1.15 | 4/5 |
| 2019 | 82 → 83 | .1581 → .1193 | 3.41 / 4.84 | +2.94 / −2.34 | 6/6 |
| 2023 | 82 → 82 | .1828 → .1823 | 4.01 / 5.76 | −1.85 / +1.22 | 6/6 |

Seat errors are expected minus observed totals. Lower Brier scores indicate better candidate win probabilities. In all four years combined, the model called 333/372 correctly, with Brier .1571. The 80% intervals covered 19/22 bloc totals and the 95% intervals covered 20/22. The 95% misses were independents in 2011 and Greens in 2015.

Across 2015–2023 alone the model called 250/279 winners correctly, up from 248. Brier fell from .1711 to .1535. The 95% intervals covered 16/17 totals, up from 15/17. Their mean width rose from 8.24 to 8.35 seats and their mean interval score improved from 12.94 to 10.71. The [first review](calibration.md) defines the score. Correct calls in large-swing seats stayed at 37/45. Independent winner calls rose from 9/14 to 11/14, while minor-party calls stayed at 7/12, all Greens. The small number of elections and correlated seat totals limit what these coverage figures can establish.

### Regional parties and One Nation

Use a Nationals candidate on the reconstructed ballot as a proxy for regional contests. This leaves out some regional seats and is not an official geographic classification.

| Candidate group | Candidates | Primary MAE in points, pass 2 → 3 |
|---|---:|---:|
| One Nation statewide, 2019 | 12 | 4.22 → 4.23 |
| One Nation statewide, 2023 | 17 | 4.93 → 3.14 |
| Shooters, Fishers and Farmers in Nationals contests, 2019 | 15 | 11.12 → 7.85 |
| Shooters, Fishers and Farmers in Nationals contests, 2023 | 12 | 2.97 → 2.97 |

For the 2019 regional group, expected Shooters, Fishers and Farmers seats rose from 0.12 to 0.85 against three wins. The party still ranked first in none of those three seats. The gains in headline accuracy came from independents. No One Nation candidate won in either historical field. The 2023 prior blends the median 2019 One Nation share in contested districts with that district's previous share where available. It cannot test an all-seat campaign.

## Evidence and selection limits

The [original electoral inputs](opv-review.md) are unchanged. For selected returning candidates, the model blends 75% by-election primary share with 25% of the existing prior, using a 40% anchor for by-election winners. The weight halves for the Upper Hunter party switch. Other candidates split the balance proportionally. The statewide swing anchor stays fixed. These choices and the by-election sample were informed by inspecting earlier errors. The replays are retrospective and are not independent validation of those choices.

| Next election | NSWEC first-preference evidence |
|---|---|
| 2015 | [Sydney 2012](https://elections.nsw.gov.au/getmedia/2e7ce528-aa89-464b-af31-4c5e59897023/2012-sydney-state-by-election-report.pdf) uses the first-preference table for Alex Greenwich, 17,687 of 37,395. |
| 2019 | [Orange 2016](https://elections.nsw.gov.au/getmedia/ae9365df-faa9-4e65-b490-3031b1cf6df0/2016-orange-state-by-election-report.pdf), [Murray 2017](https://results.elections.nsw.gov.au/SB1702/Murray/Parliamentary/FirstPreferenceVotes.htm), [Cootamundra 2017](https://results.elections.nsw.gov.au/SB1702/Cootamundra/Parliamentary/FirstPreferenceVotes.htm) and [Wagga Wagga 2018](https://elections.nsw.gov.au/getmedia/b8fdfe83-a83c-43e2-ae55-e44f4b3f632e/2018-wagga-wagga-state-by-election-report.pdf) supply four returning Shooters candidates and Joe McGirr. |
| 2023 | [Upper Hunter 2021](https://results.elections.nsw.gov.au/SB2101/Upper_Hunter/Parliamentary/CheckCountPreferencesReport.html) and [Willoughby 2022](https://results.elections.nsw.gov.au/SB2201/Willoughby/Parliamentary/CheckCountPreferencesReport.html) supply Dale McNamara and Larissa Penn. |
| 2027 only | [Pittwater 2024](https://results.elections.nsw.gov.au/SB2402/Pittwater/Parliamentary/CheckCountPreferencesReport.html) informs the assumed independent position. [Kiama 2025](https://results.elections.nsw.gov.au/SB2502/Kiama/Parliamentary/CheckCountPreferencesReport.html) replaces the former winner's prior with aggregate independent support. These are hypothetical positions. |

## Candidate evidence checked on 18 December 2026

The [NSW Electoral Commission timetable](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) schedules the official announcement and ballot draw for 25 February 2027. The [source register](../engine/model/third/candidates.py) includes 76 public announcements in 60 districts. It is partial. It excludes Legislative Council selections and does not treat membership of parliament alone as a declaration.

| Evidence | Assembly candidates |
|---|---:|
| [One Nation leader](https://nsw.onenation.org.au/candidates), [Camden and Penrith](https://nsw.onenation.org.au/press/nsw-one-nation-announces-first-legislative-assembly-candidates), [Bathurst and Dubbo](https://nsw.onenation.org.au/press/ian-north-for-bathurst-and-peter-rothwell-for-dubbo) | 5 |
| [Nationals team](https://www.nswnationals.org.au/state-team/), [Orange](https://www.nswnationals.org.au/marg-applebee-for-orange/), [Port Stephens](https://www.nswnationals.org.au/mark-watson-for-port-stephens/) | 6 |
| Liberals in [Camden](https://your.nswliberal.org.au/news/mick-willing-will-champion-camden%E2%80%99s-needs) and [South Coast](https://nswliberal.org.au/paul-ell) | 2 |
| [NSW Labor candidate listings](https://www.nswlabor.org.au/state_mps) | 18 |
| [Greens NSW candidate listings](https://greens.org.au/nsw/candidates/state) | 43 |
| Reported independent declarations in [Orange](https://www.orangecitylife.com.au/news/donato-marks-decade-as-orange-mp-will-run-again-in-2027-lsb9iabd) and [Murray](https://thegrazier.com.au/helen-dalton-i-will-be-standing-for-re-election-in-2027/) | 2 |

Names are applied only after historical scoring and add no automatic vote bonus. Port Stephens assumes a single Nationals position in place of the previous Liberal position. Other unconfirmed positions are inherited from 2023, with one One Nation position assumed in every seat. Only five of those 93 were matched to announcements. Reconcile replacements, withdrawals, dual Coalition contests and all other gaps against the official ballot before publication.

## Private scenario design

All six cases use the same poll cohort, seeded state draws, OPV rules and underlying local shocks. The central case uses the reviewed polling model. The lower and surge cases move One Nation's statewide share by five percentage points in opposite directions. Two further cases add a ten-point regional contrast at the original and higher statewide levels. The last case adds up to 15 points to Shooters, Fishers and Farmers in the 12 assumed fields shared with a Nationals candidate, protecting One Nation's primary share. These are conditional stress tests with no assigned likelihoods.

District deviations use half the prior local One Nation difference from the median where available, plus random local error. The model centres deviations using 2023 formal votes and scales extremes to stay within vote bounds. Other candidates share the remaining support proportionally. The simulation checks the weighted statewide target in every draw. Turnout, preference responses to a surge and the all-seat assumption remain uncertain.

## Reproduction

With the original ignored data and second-pass scores present, run the following from the checkout.

~~~powershell
.venv\Scripts\python -m model.third.regional
.venv\Scripts\python -m model.third.scenarios
.venv\Scripts\python -m pytest engine -q
~~~

The second command repeats the historical run and generates six private archives in `.local-data/opv-review/`. The manifest records the announced names, code hashes and scenario file hashes. No deployment, workflow activation, external database operation or paid service is required.

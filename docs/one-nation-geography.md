# Where the frozen model missed One Nation support

The 2019 and 2023 replays suggest testing previous local results as a starting point in repeat contests. The six same-name districts are too few to select a weighting or change the forecast. Boundaries changed between elections.

## Primary vote in contested districts

Each district has equal weight. These are shares where a One Nation candidate stood. They exclude uncontested districts and cannot be read as statewide vote estimates.

| Election | Districts | Actual mean | Model mean | Mean absolute error | Spearman rank correlation |
|---|---:|---:|---:|---:|---:|
| 2019 | 12 | 8.14% | 5.00% | 3.87 pp | −0.28 |
| 2023 | 17 | 9.71% | 7.35% | 3.02 pp | 0.29 |

The model missed both the level and location of support. In 2023 the four strongest results were Cessnock, Wyong, Camden and Port Stephens. The model underestimated all four. In Wyong it gave 6.66% against 14.56% observed.

To isolate geography, subtract each year's mean from the model and actual shares separately. In 2019 the model's mean absolute error after centring was 2.93 percentage points, compared with 2.05 for a flat profile. In 2023 the figures were 2.37 and 2.59. Centring uses the observed mean for diagnosis only.

## Six repeat contests

Absolute errors in percentage points for the 2023 election, comparing the unchanged 2019 local share with the frozen model.

| District | Previous result | Frozen model |
|---|---:|---:|
| Camden | 0.48 | 6.75 |
| Holsworthy | 0.44 | 1.52 |
| Hornsby | 3.44 | 3.66 |
| Maitland | 2.38 | 0.88 |
| Penrith | 1.00 | 1.25 |
| Wollondilly | 0.56 | 4.10 |
| Mean | 1.38 | 3.03 |

Omitting each district in turn leaves a mean advantage of 0.72 to 2.27 points for the previous result. This check cannot distinguish persistent local support from candidate effects, ballot composition or redistribution. Eleven of the 17 contests in 2023 have no same-name 2019 comparison.

## Implications

Prespecify a comparison of previous local vote, regional estimates and the frozen model using boundary-matched evidence. Score repeat and new contests separately. Do not infer a zero local vote when a party was absent. Keep candidate availability and statewide reconciliation as separate tests.

## Reproduction

Run `.venv/Scripts/python -B engine/audit_geography.py` from the project root with the local Pass 4b archive. Both 50,000-draw replays use seed 4713 and must match the frozen prediction signatures before results are read for scoring. District rows and metrics stay under the ignored `.local-data/geography` directory.

Pass 4b groups One Nation with other minor parties for historical polling. This diagnostic evaluates that frozen model. It does not validate the separate [2027 availability experiment](availability.md). These elections are development data. No prospective outcomes were used.

Source: [NSW Electoral Commission state results](https://elections.nsw.gov.au/elections/past-results/state-election-results). © State of New South Wales through NSW Electoral Commission, 2018. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). District shares and errors calculated from reformatted candidate tables.

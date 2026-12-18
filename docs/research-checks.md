# Historical model and source review

Run `.venv/Scripts/python -B engine/research_checks.py` from the repository root. This offline diagnostic verifies the saved inputs and reads the original three seeds. It does not change the forecast or consume prospective election results.

## One Nation district estimates

For a district contested in both elections, carry forward its 2019 share. Elsewhere, average the 2019 contested shares for that region with one additional observation equal to the mean of all 12 contested districts. An unrepresented region gets the 12-district mean. The prior uses only 2019 votes. The choice of method follows inspection of 2023 errors, so this is exploratory.

| 2023 contests | Districts | Flat 2019 mean | Frozen Pass 4b | Local prior |
|---|---:|---:|---:|---:|
| All | 17 | 2.43 | 3.02 | 2.24 |
| Same name in both years | 6 | 1.72 | 3.03 | 1.38 |
| Other districts | 11 | 2.82 | 3.01 | 2.71 |

Values are mean absolute primary-vote errors in percentage points. Most of the improvement over the flat mean comes from repeat districts. The difference in new contests is just 0.11 points. District names do not guarantee equivalent boundaries. The frozen historical model groups One Nation with other minor parties for polling. These results do not validate a 2027 seat projection.

## Independent uncertainty

| Year | Expected winners from candidate probabilities | Actual | Frozen 95% seat interval |
|---|---:|---:|---:|
| 2011 | 0.92 | 3 | 0–2 |
| 2015 | 1.82 | 2 | 1–2 |
| 2019 | 2.50 | 3 | 1–3 |
| 2023 | 5.12 | 9 | 4–7 |

In 2023 the three returning independent winners accounted for 2.96 expected wins. Four previous party winners standing as independents accounted for 2.07 expected wins and all four won. Returning challengers accounted for 0.08 expected wins and won one. Candidates without an identity match accounted for 0.014 expected wins and won one. The identity categories come from the earlier local candidate audit.

The 2023 miss is concentrated outside the established returning independents. Test party changes and candidates with a local profile separately, using only evidence dated before the relevant ballot. Avoid raising all independent probabilities together. The 2011 audit lacks earlier candidate identities. The script also computes an illustrative independent-district tail by summing mutually exclusive candidates in each district before convolution. This sensitivity calculation discards shared shocks and cannot replace the frozen joint intervals.

## Calibration across 372 contests

The experiment mixes each candidate probability with an equal share of the ballot. It selects a single mixing weight by minimising whole-field Brier loss on earlier elections only. The 2011 baseline has no earlier training fold. The diagnostic reconstructs the loss exactly from the archived Brier score, winner probability and field size. It changes no simulated winners or seat intervals.

| Seed | Frozen Brier | Mixed Brier | Frozen log loss | Mixed log loss |
|---|---:|---:|---:|---:|
| 4713 | 0.166971 | 0.167117 | 0.351431 | 0.348575 |
| 8713 | 0.167111 | 0.167262 | 0.356548 | 0.351804 |
| 12713 | 0.167140 | 0.167274 | 0.353906 | 0.350714 |

Lower is better for both scores. The primary run improved in 2015 and 2023 but lost more in 2019. All three seeds worsened Brier and improved log loss. Keep the original model frozen. The existing promotion conditions remain unmet.

Results derived from [NSW Electoral Commission historical results](https://elections.nsw.gov.au/elections/past-results/state-election-results). © State of New South Wales through NSW Electoral Commission, 2018. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Calculations and grouping by this project.

## DemosAU source review

The two existing research rows match the Assembly primary figures, sample sizes and estimated two-party split in the original releases. The archived report dates are separate from fieldwork dates. No precise publication time was inferred.

| Wave | Fieldwork | Respondents | Effective sample | Evidence |
|---|---|---:|---:|---|
| August 2026 | 19–26 August | 1,028 | 630 | [Release](https://demosau.com/news/labor-steady-as-coalition-wins-back-voters-from-one-nation-in-new-nsw-state-poll/) and [report, pages 1–3](https://demosau.com/wp-content/uploads/2026/09/DemosAUPremierNational-NSW-Poll-August-2026.pdf) |
| November 2026 | 4–11 November | 1,023 | 616 | [Release](https://demosau.com/news/minns-labor-retains-edge-despite-softening-primary/) and [methodology, pages 1–2](https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_November_2026_Methodology_Statement.pdf) |

Both waves included respondents who indicated a leaning and removed remaining undecideds from the final denominator. The two-party split uses earlier preference flows. It cannot identify first choices when a candidate is missing. A release, chart and methodology for the same wave count once. The offline checks reject missing, duplicate and changed rows. No grant for recurring extraction or republication was identified in these materials. Keep collection disabled pending evidence of permission and a validated intake path.

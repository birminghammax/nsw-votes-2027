# Pass 4b | Final pre-election research candidate

18 December 2026 · Private · **Frozen for prospective research. Promotion withheld.**

The [Pass 4 ablation](calibration-v4.md#4e--paired-replay) supplied the candidate. We selected Stage C after inspecting historical performance. This is a development decision. The same four elections and 28 by-elections cannot independently validate that selection. The original [decision record](pass4-protocol.md) and all gate definitions remain in force. No retrospective fit changes, new parameters, district exceptions, seed selection or interval padding.

## Model and verification

[Pass 4b](../engine/pass4b.py) uses the existing Stage C field and simulation paths. It removes regional OPV shrinkage. Statewide transfers still use earlier exclusion data, exhaustion and continuing-candidate eligibility. Regional primary shocks, standardised t(4) local errors, conditional win-probability integration, candidate continuity and One Nation participation remain. The five estimated scalars are continuity weight, local scale, regional correlation, challenger scale and entry shrinkage. The shared adapter's regional OPV flag is permanently disabled.

The [verification runner](../engine/verify_pass4b.py) checked the predecessor manifest and independently reconstructed each rolling fit. Every retained estimate, training year, cutoff and matched-candidate record agreed with the frozen component archive. Every district's transfer matrix and exhaustion vector matched the statewide baseline. On seed 4713 all four SHA-256 prediction signatures matched Stage C exactly, including simulated winners, margins and candidate summaries. All district scores, reliability bins, interval endpoints and aggregate figures matched. Each prediction digest was saved before reading that fold's scoring returns. Earlier-only file restrictions remained enabled. All 2,168 historical ballot identities matched the source returns. The reconstructed-field and boundary limitations in the [original audit](pass3-audit.md) remain.

### Primary development decision

| Test | Original gate | Pass 4b | Decision |
|---|---:|---:|---|
| Correct | ≥330/372 | 331/372 (88.98%) | Pass |
| Field Brier | ≤.165000 | .166971 | **Fail** |
| Brier outside the seven in 2015–23 | ≤.147419 (Pass 2) | .148303 over 272 | **Fail** |
| Native log loss | Finite | .351431 | Pass |
| Half-count log loss | ≤.365 | .350949 | Pass |
| Central 80% coverage | ≥18/22 | 18/22 | Pass |
| Central 95% coverage | ≥21/22 | 20/22 | **Fail** |
| Mean 95% interval score | ≤11.41 | 11.00 | Pass |
| Positive native probabilities | All candidates | 2,168/2,168 | Pass |
| Allocation | 93 winners, 47 for majority | All joint draws reconciled | Pass |
| Free scalars | ≤6 | 5 | Pass |

Pass 2 scored .170263 overall. Pass 4b improved by .003292 overall but lost .000884 on the 272 unselected contests. The 2015 deficit there exceeded gains in 2019 and 2023. Against full Pass 4, pruning gained .001967 on Brier and .00536 on native log loss while costing three correct calls. Both 95% misses were independent totals, 2011 with three against 0–2 and 2023 with nine against 4–7. The 22 correlated totals provide limited evidence on tail calibration. Mean 80% width and score were 3.68 and 6.41. Mean 95% width was 5.55.

### General elections

| Year | Correct /93 | Brier | Native log | Primary MAE / RMSE, pp | ≥90% mean predicted | Actual wins in bin |
|---|---:|---:|---:|---:|---:|---:|
| 2011 | 83 | .17010 | .35732 | 4.58 / 7.08 | 99.35% | 74/77 |
| 2015 | 82 | .20403 | .39626 | 3.86 / 5.52 | 98.70% | 65/68 |
| 2019 | 85 | .11061 | .23776 | 3.34 / 4.97 | 97.76% | 65/66 |
| 2023 | 81 | .18315 | .41439 | 4.12 / 6.08 | 98.06% | 66/70 |

Primary MAE and RMSE across all candidates were 3.96 and 5.93 points. Of 190 candidates with zero ordinary victories, none was the actual winner. Minimum integrated probability was 3.87 × 10⁻⁸. Native marginals drive accuracy, Brier and raw natural log loss. Joint draws drive totals and central intervals. Half-count loss remains a comparison diagnostic only.

| Year | Labor error | Coalition | Greens | Independents | One Nation | Others | Non-major expected / won |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2011 | −2.22 | +3.31 | +.08 | −2.08 | — | +.90 | 2.91 / 4 |
| 2015 | −.72 | +2.70 | −1.89 | −.18 | — | +.10 | 3.02 / 5 |
| 2019 | +3.83 | −.81 | −.68 | −.50 | +.005 | −1.85 | 5.98 / 9 |
| 2023 | −.55 | +4.26 | +.08 | −3.88 | +.005 | +.09 | 8.30 / 12 |

Signed error is the joint draw mean minus actual seats. The last column uses summed candidate probabilities. Ten-point reliability bins by bloc and year are retained privately. Underestimation outside the major blocs persisted across all four elections. In Orange 2019 Donato's victory probability was 11.16% despite the complete earlier primary signal. The estimated 26.21% primary remained well below 49.15% actual. Murray and Wagga Wagga were called correctly. No special adjustments were introduced.

### Repeat seeds

| Seed | Correct | Brier | Unselected | Raw log | Half-count | 80% / 95% hits | 95% score |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4713 | 331 | .166971 | .148303 | .35143 | .35095 | 18 / 20 | 11.00 |
| 8713 | 330 | .167111 | .148313 | .35655 | .35590 | 18 / 20 | 12.77 |
| 12713 | 331 | .167140 | .148524 | .35391 | .35328 | 18 / 20 | 11.00 |

The prespecified stability test passed. Brier spread was .000169 against .002 allowed and correct calls varied by one against three allowed. Correctness changed in Northern Tablelands and Wallsend in 2011, Tweed and Upper Hunter in 2019 and Port Macquarie in 2023. No eventual winner had zero simulated wins on any seed.

Seed 8713 put the independent 2023 upper bound at six instead of seven. The extra one-seat miss added 40 penalty units and total width fell by one, raising mean score by 39/22 to 12.77. This exceeds the 11.41 threshold on that repeat. The original protocol assigns the primary decision to 4713 and specifies repeat tolerances for calls and Brier. The sensitivity is material even though the primary interval score passed. No endpoint was changed.

### By-elections

All 28 are development evidence. The 19 dated cases are a subset. These scores are separate from the 372 general-election contests. Each reconstructed by-election used the previous general election and evidence available by the day-before cutoff. All 47 case and evidence combinations reconciled to 50,000 draws apiece and were rescored from their saved predictions.

| Evidence | Major blocs | Correct | Brier | Native log | Primary MAE / RMSE, pp |
|---|---|---:|---:|---:|---:|
| Neutral swing | Both | 8/13 | .66025 | 2.18421 | 5.44 / 8.66 |
| Neutral swing | One absent | 13/15 | .29778 | .96558 | 5.89 / 9.84 |
| Dated poll | Both | 4/7 | .71524 | 2.02977 | 5.40 / 8.35 |
| Dated poll | One absent | 11/12 | .20615 | .48789 | 5.32 / 8.48 |

Weak standard-contest performance remains a limitation. Races missing a major still had opponents.

## Nomination and scenario controls

The single 2023 entry replay gave binary Brier .14425, versus .18280 for previous-field persistence and .81720 for universal entry. Conditional One Nation primary MAE remained 3.87 points in 2019 and 3.02 in 2023. These are retrospective diagnostics.

The four separate 2027 sensitivities are historical recruitment, announced candidates standing, expansion and universal entry. All kept the same entry frequencies and mean primaries as the corresponding Pass 4 run. The historical rates remain the primary pre-nomination benchmark. There is no estimated retention rate for announcements or probability mixture over scenarios.

For each scenario, paired removals of Greens names and Coalition announcements were run separately. The Coalition comparison explicitly changed Port Stephens from a sole Nationals slot to a sole Liberal slot. All eight comparisons preserved winner and margin arrays, numerical candidate summaries, entry frequencies and government results exactly. All four base runs reconciled to 93 seats and unit probability. Synthetic tests covered a real dual field, absent entrants, the release cutoff, entry scoring before field replacement and rejection of a changed ballot. The actual nomination field and general-election results are still prospective.

## Private freeze and reproduction

The [verification command](../engine/verify_pass4b.py) captured inputs before scoring and sealed the candidate after verification. On the existing private checkout, run from the repository root with the existing virtual environment. Runs are write-once or byte-checked. A changed source or archived result causes a conflict.

~~~powershell
$env:PYTHONPATH = 'engine'
foreach ($step in 'prepare','primary','repeat','forward') {
    .venv\Scripts\python.exe -B engine/verify_pass4b.py $step
    if ($LASTEXITCODE) { throw "Pass 4b verification failed" }
}
.venv\Scripts\python.exe -B -m pytest engine -q -p no:cacheprovider
if ($LASTEXITCODE) { throw "Engine tests failed" }
.venv\Scripts\python.exe -B engine/verify_pass4b.py seal
~~~

All **223 engine tests passed**. The prior 76-file inventory and Pass 4 reference hashes matched. The private archive under `.local-data/pass4b/` includes a source snapshot, environment and input hashes, settings, prediction digests, fold scores, by-election records and conditional outputs. Only fingerprints and historical diagnostics are included here.

| Record | SHA-256 |
|---|---|
| Original decision protocol | `74d264e703aab22c441943395a672961a3d787cd39393d6588a141e0fba56698` |
| Pass 4 component reference | `9295683fba0735b0e3dd3b6340b5edb571a65932fe2b7f74dfed163f880617cf` |
| Pass 4b pre-nomination snapshot | `2e41f8c254c0c2a6512270d030b29dab2874f2ced413c31ff2e1f4965d0fad79` |
| Pass 4b final freeze record | `cb74b1e750f5d4c1d1ad0eb08dd70188f3de2e36364faf18e3c0409bf38f9e42` |

Keep this archive unchanged. For subsequent dated inputs use a separate private vintage with a verified copy of the frozen entry snapshot. After actual NSWEC release on or after 25 February 2027, use [release_score](../engine/audit_pass4.py) with the Pass 4b snapshot digest before [nominated_field](../engine/pass4b.py) loads that same ballot. Independently validate source, release time and polling vintage. The handover rebuilds candidate and transfer arrays only. No automatic polling refresh or publication is enabled.

Preserve future by-elections by major participation, and seal matched Pass 2, Pass 3 and Pass 4b forecasts before opening election outcomes. Keep full Pass 4 as a comparator. Retire each holdout after scoring. The prospective requirements and the historical failures stand. No automatic promotion or further retrospective parameter search.

All data and simulation outputs remain Git-ignored. No billing, deployment, Neon write, Actions run, external distribution or commit was initiated.

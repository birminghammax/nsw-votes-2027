# NSW Assembly model · version 3.0

This local engine uses aggregate public polling and district evidence. It is **not respondent-level MRP**. There are no respondent records, fitted demographic cells or poststratification weights. See the [retrospective OPV evaluation](opv-review.md) for measured accuracy and unresolved limitations. All default uncertainty scales, decay and optional adjustments are modelling assumptions pending validation.

## Local operation

Install the engine with the [data guide](data-dependencies.md). Run from the checkout root with a reviewed private snapshot. Each output directory must be new.

```powershell
$python = '.venv\Scripts\python'
& $python -m model .local-data/input.json .local-data/average POLLING_AVERAGE
& $python -m model .local-data/input.json .local-data/now NOWCAST
& $python -m model .local-data/input.json .local-data/election ELECTION_DAY
& $python -m model.backtest
```

A run saves the supplied input bytes, summary, full Config including seed, Python and NumPy versions, model file hashes and output hashes. Seat runs include a compressed winner matrix indexed by summary blocs and districts, and winning margins. Retain the checkout and matching environment for replay. Nothing is published or written to the database. Keep inputs and outputs private.

## Snapshot contract

Use a reviewed UTF-8 JSON export. See [the synthetic fixture](../engine/tests/test_model.py) for structure only. All vote shares, effects and standard deviations are fractions. Supply offset-aware ISO timestamps and calendar dates in ISO format. Sydney determines the cut-off date.

- Supply `as_of`, `polls`, optional `config` matching [Config](../engine/model/__init__.py) and a consistent set of polling categories. The standalone average accepts `groups` or uses the keys of `prior`.
- Each poll combines normalised Milestone 2 fields with scope, canonical wave, revision number, unique numeric review_id, reviewed_at and review tier. Export all relevant decisions including downgrades. The latest known revision and review per firm and wave must be VERIFIED. Exclude local, partial, future, interstate, federal and Council evidence. Complete primary splits must match the categories after pooling Liberal and Nationals. Undecideds included in primary reduce precision and are removed proportionally. No separate undecided question is added to the denominator.
- For simulation supply `tier` VERIFIED, `available_at` (latest availability of **all** non-poll inputs including parameters), earlier `baseline_year`, `prior` statewide shares including Labor and Coalition, and `seats` keyed by 93 distinct district names. The default election_day is 2027-03-13. Preserve source IDs, checksums, boundary vintage, correspondence, release dates and estimation history in `sources`. The snapshot preparer must certify the maximum date, candidate identities, party mapping and evidence provenance. The engine rejects later availability dates and non-verified tiers in seats and sources but cannot detect omitted dates, mislabelled evidence or hindsight in hand-fitted parameters.
- Each seat needs region, candidates, flows and exhaustion. Candidate id must match the official CSV candidate name within that seat. Use distinct Liberal and Nationals party labels, Independents for unaffiliated candidates, Others for unresolved groups and consistent names for actual parties. Use optional group to map a named party to a pooled polling category. Supply a reviewed primary baseline for every candidate, including entrants, mapped to the target geography. Do not silently fill missing baselines with zero.
- Optional candidate terms are incumbent (boolean), effect, by_election and boundary_effect. Supply seat regional_effect by polling group and centred features for configured demographic_beta by bloc. Use only reviewed geographic matches. A local estimate requires candidate shares keyed by id and an explicit blending weight between zero and one. Omitted adjustments are disabled. No automatic estimation from unmapped Census records occurs.
- Supply one exhaustion fraction per candidate and a square matrix of non-negative relative transfer weights, rows from and columns to candidates in array order. Require reviewed NSW evidence or separately documented assumptions. Final totals alone cannot identify this matrix.

## Computation and interpretation

Effective sample size takes precedence over nominal size. Multiply decided sample by mode precision and exponential recency weight (default 30-day half-life), dividing by the count sharing an overlap group. Subtract configured pollster biases before normalising. Unspecified modes have unit precision and unspecified biases are zero. The marginal variance combines binomial sampling, fully correlated sampling within overlap groups, shared firm error and common error. Standard deviations are approximate before truncation and normalisation.

The nowcast shares statewide shocks across districts, regional shocks within regions and adds independent candidate noise. The election-day model adds drift variance proportional to days remaining. Apply additive statewide change from the prior, splitting pooled shifts by local baseline share (equal split when all are zero). Add configured effects, blend local evidence, clip negatives and renormalise. This does not force district totals to reproduce statewide polling exactly. Strong local weights attenuate shared swings.

Each draw eliminates the lowest continuing candidate and transfers the unexhausted pile pro rata to remaining weighted recipients. With none eligible the whole pile exhausts. Continue to two for indicative 2CP, including non-classic and three-cornered contests. Input order breaks exact ties. This approximates onward preferences using the eliminated candidate's row regardless of the pile's origin. It does not reconstruct individual ballots. The winner-by-runner matrix retains candidate outcomes before Coalition aggregation.

`simulate(data).road({"district name": ("Labor", True)})` filters complete joint draws. False means a loss. Multiple conditions intersect. Zero matches raise an error and small subsets carry high Monte Carlo error. Seat histograms start at zero and quantiles are 2.5%, 10%, 50%, 90% and 97.5%. Integer outcome counts reconcile exactly. Independent and unresolved seats cannot form a collective majority. Each majority contributes one tipping seat, the 47th strongest win by final continuing-vote gap, breaking ties by sorted district name. Frequencies use all retained draws, including hung draws without a pivot.

## Historical validation

Place reviewed [returns](data-dependencies.md) in `.local-data/YEAR.csv` and separately frozen inputs in `.local-data/YEAR.json`. Running model.backtest writes .local-data/candidate-backtest.md. The separate [fixed-pair report](fixed-pair-results.md) uses model.pendulum. Use a consistent lead time strictly before polling day. Fit any adjustments only with evidence available at that fold's cut-off, including earlier boundary mappings and prior returns. Never select parameters using the target result. The CSV is used only for scoring. Mismatched district or candidate sets fail closed.

Polling dates follow NSW Electoral Commission records for [2011](https://files.parliament.nsw.gov.au/fileapi/ParlFiles/GetArtifact/SGE_2010-2011_Amended.pdf?serverRelativeUrl=%2Ftp%2Ffiles%2F45327%2FSGE_2010-2011_Amended.pdf#page=18), [2015](https://files.parliament.nsw.gov.au/fileapi/ParlFiles/GetArtifact/NSWEC%20Annual%20Report%202014-15_Part%201-Part%205.pdf?serverRelativeUrl=%2Ftp%2Ffiles%2F37908%2FNSWEC+Annual+Report+2014-15_Part+1-Part+5.pdf#page=25), [2019](https://files.parliament.nsw.gov.au/fileapi/ParlFiles/GetArtifact/NSWEC%20Annual%20Report%202018-19.pdf?serverRelativeUrl=%2Ftp%2Ffiles%2F76877%2FNSWEC+Annual+Report+2018-19.pdf#page=8) and [2023](https://files.parliament.nsw.gov.au/fileapi/ParlFiles/GetArtifact/Administration%20of%20the%202023%20NSW%20state%20election%20and%20other%20matters.pdf?serverRelativeUrl=%2Fladocs%2Finquiries%2F3024%2FAdministration+of+the+2023+NSW+state+election+and+other+matters.pdf#page=13).

Uniform swing uses the adjusted poll average. Simple average gives each eligible wave equal weight without bias correction and translates that estimate to seats via uniform swing. Both retain statewide uncertainty, drift and OPV, omitting local adjustments and regional and seat shocks. They can coincide with identical polls.

MAE and RMSE use candidate primary percentage points with equal candidate weight. Seat error is expected minus actual seats per bloc. Accuracy uses the most probable candidate per district. Brier is the district mean sum of squared candidate probability errors. Calibration rows give probability decile index (0–9), count, mean probability and observed win rate. Coverage is the fraction of bloc totals inside inclusive central 80% and 95% intervals. Four elections and few blocs limit inference even with complete evidence.

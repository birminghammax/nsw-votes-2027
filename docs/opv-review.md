# NSW candidate and preference review, 18 December 2026

The [candidate backtest](backtest-results.md) reconstructs four eve-of-election forecasts. The [poll register and pre-election margins](pendulum-review.md) identify the eight historical reports and five recent reports used. No new paid service, external database, automated collection schedule or publication is required.

## Ballot evidence

NSWEC published the ballot timetables and reported nomination totals. Each reconstructed Assembly field agrees with its year total and has 93 distinct districts.

| Election | Ballot draw | Assembly candidates | Verified exclusions used for training later elections |
|---|---|---:|---:|
| [2011](https://elections.nsw.gov.au/elections/past-results/state-election-results/2011-nsw-state-election-results) | 10 March | [498](https://elections.nsw.gov.au/getmedia/07b58cc1-a134-4535-ab4c-a51a68c4d072/2011-state-election-report.pdf#page=56) | 77 |
| [2015](https://elections.nsw.gov.au/elections/past-results/state-election-results/2015-nsw-state-election-results) | 12 March | [540](https://elections.nsw.gov.au/getmedia/99b92897-7683-4762-aaf9-9c3bee4f52f5/2015-state-election-report-%28pdf-8-4mb%29.pdf#page=14) | 354 |
| [2019](https://elections.nsw.gov.au/elections/past-results/state-election-results/2019-nsw-state-election-results) | 7 March | [568](https://elections.nsw.gov.au/getmedia/84a97c91-cd34-4356-a4da-7a6350d1dd75/sge2019-report_full.pdf#page=10) | 382 |
| [2023](https://elections.nsw.gov.au/elections/past-results/state-election-results/2023-nsw-state-election-results) | 9 March | [562](https://elections.nsw.gov.au/getmedia/2face257-3e97-4804-ae55-0b3e880b3f95/2023-state-election-report-part-1-part-2.pdf#page=6) | 376 |

The identity export keeps only district, candidate and ballot affiliation from the archived NSWEC candidate files. Sorting discards source order. Three Penrith identifiers in 2011 are surnames, corroborated against [the contemporary guide](https://www.tallyroom.com.au/archive/nsw2011/penr2011). The export is a reconstruction from later records. It cannot prove every spelling and affiliation against a separately archived nomination-day file. No post-election review was backdated. Tests check invariance to outcomes, primary counts and order. Prediction reads pinned identity exports, prior votes and earlier counts. Target returns enter scoring only after all three methods finish.

## Transfers

The [2007 NSW Parliamentary analysis](https://www.parliament.nsw.gov.au/_media/documents/parliamentary-business/research/background-paper/nsw-2007-election-final-analysis.pdf) supplies all district primary groups on printed pages 10-11 and indicative Labor/Coalition preferences in 73 seats on page 59. The 2011 fold uses Green and residual flows, with pooled fallback for major-party exclusions and mean major-party weight for other destinations. These are extrapolations to unseen pairs.

The [NSWEC sources and licence](pendulum-review.md) apply to the later count sheets. Credit State of New South Wales through NSW Electoral Commission, 2018, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Local copies were converted to candidate exclusion, continuing gains and exhaustion records. We check hashes, primary totals, lowest continuing candidate, each progressive tally, conservation of the excluded pile and cumulative exhaustion. Where the count reaches two we require agreement with the separate final summary.

For 2011 Penrith had no readable distribution PDF. Nineteen distributions disagreed with separate summary figures and were excluded. Of the remaining 73 districts, 50 reported no exclusion before the count stopped. This gives sparse, selective evidence for 2015. All 93 distributions per election reconciled in 2015, 2019 and 2023. Each exclusion is an event. Ballots may transfer through several events.

After 2011 each fold pools only earlier NSWEC events. For each source group we estimate the fraction exhausted and, for each recipient group, gains divided by non-exhausted votes when a recipient was available. Each estimate receives 1,000 units of smoothing towards its pooled rate. These relative weights are renormalised across remaining candidates at each exclusion. Sparse One Nation evidence, grouped minor parties and onward transfers of earlier preferences add uncertainty. No federal preference rule is used.

## Model and limits

The runs use the [candidate simulation and scoring code](statistical-engine.md) with an offline aggregation step. Report dates bound availability. A 120-day window, 30-day half-life and equal initial weights avoid inventing missing field dates, sample sizes or review timestamps. The simple comparator removes recency weighting. State variance combines common variance with the sum of squared weights times pollster variance plus weighted between-wave variance inside that multiplier. The two baselines omit candidate noise. All methods use the same transfer process, campaign drift and 50,000 draws with seed 4713. Regional effects are off pending a consistent historical mapping. This does not validate the production intake, sample weighting or house adjustments.

For unchanged geography the starting shares use prior local results. In 2015 and 2023 a classic redistributed margin shifts the previous statewide major-party primaries by its difference from statewide two-party support. For non-classic seats the notional pair shares 75% according to the published margin, with the remainder allocated proportionately. These are assumed baselines. A group present on the ballot has a 0.5-point starting floor before normalisation. Within groups, prior local name matches receive their former primary weights and unmatched entrants receive a relative weight of 0.02. With no matches the split is equal. The mean of district baselines anchors statewide change. Grouping and clipping mean simulated aggregate primaries need not exactly match the polling average. No target result was used to tune these choices.

For 2027 the [announced plan to contest all 93 seats](https://www.abc.net.au/news/2026-11-16/illawarra-local-news-briefing/107388776) supports modelling a One Nation option everywhere. [The party's candidate page](https://nsw.onenation.org.au/candidates) is not a final ballot. The forecast uses unnamed party slots based on 2023 fields, adding One Nation where absent. No invented nominees. All five recent primary polls contribute, including December. Historical polling combines smaller parties where necessary, so the backtest does not validate a statewide One Nation surge. The model misses changes to other nominations, by-elections, individual campaigns and local variation in new support. Intervals undercovered actual historical totals. Treat probabilities as conditional and exploratory.

## Private replay

Run from the original checkout with the ignored NSWEC source archive, provenance, 2007 primary table, pre-election margins and reviewed poll register in .local-data.

    .venv\Scripts\python -m model.counts
    .venv\Scripts\python -m model.replay
    .venv\Scripts\python -m pytest engine -q

The opv-review directory contains identity exports, exclusions, verified events, fold inputs, unrounded scores, forecast2027.json, draws2027.npz and replay-manifest.json. Existing replay outputs must match. The separate districts2027.csv inspection export gives each district's One Nation final-pair probability, bloc win probabilities and mean exhaustion in percentage points. The final-pair probability sums the One Nation row and column of the winner-by-runner table, divided by draws. No raw data is bundled with the report.

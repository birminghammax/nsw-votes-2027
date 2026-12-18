# Essential Research and Freshwater Strategy

Source review on 18 December 2026. Both sources remain disabled. The existing
structured adapters support authorised transcriptions. Neither source has a
verified public layout suitable for automated NSW Assembly extraction in this batch.

## Essential Research

The earlier collector check flagged an access challenge on the home page.
Do not retry through another access route. The [November 2026 questionnaire](https://essentialreport.com.au/wp-content/uploads/2026/11/Essential-Report-Disclosure-Statement-Full-Questionnaire-1.pdf)
alone provides no NSW Assembly result. The [21 March 2023 report](https://essentialreport.com.au/reports/21-march-2023)
covers preferred premier, expectations and policy questions. A voting intention
breakdown of those answers cannot establish statewide first preferences.
The [March questionnaire, question E683](https://essentialreport.com.au/wp-content/uploads/2023/03/Essential-Report-Disclosure-Statement-21_03_23-Full-Questionnaire-F1.pdf#page=9)
confirms a NSW-only premier question. The accessible report text showed
chart controls without numeric results. Neither the NSW response base nor
permission for reuse was established. Seek these with the original table
before recording a separate `preferred_premier` series. Revisit vote shares with an
authorised statewide lower-house results table, its NSW sample and field dates.

## Freshwater Strategy

**RESTRICTED for project collection and storage.** The [website terms](https://freshwaterstrategy.com/terms/)
limit temporary copies to viewing and designated downloads to personal use.
Obtain a licence covering extraction, retention and reuse before importing.

The [March 2023 NSW poll article](https://freshwaterstrategy.com/2023/03/22/afr-fws-polling-labor-on-path-to-form-government-in-nsw/)
publicly reports historical statewide two-party preferred results. The
[associated methodology statement](https://freshwaterstrategy.com/wp-content/uploads/Polling-Methodology-Statement-AFR-NSW-Poll-210323-1.pdf)
describes the sample, questionnaire and preference handling without a results
table. Neither a questionnaire nor reported changes from the previous election
can supply missing primary estimates. A licensed historical import would need
the original figures paired with that wave's disclosure and kept separate
from current-cycle polling.

## Verification

Run `.venv\Scripts\python -m pytest engine/tests/test_essential.py engine/tests/test_freshwater.py engine/tests/test_firms.py -q`
from the repository root. Synthetic checks cover missing results, ambiguous
contest, restricted records and the existing structured import path.

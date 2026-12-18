# NSW polling sources and release dates

Review date 19 December 2026, Sydney. This review covers recurring data for the 2027 NSW Legislative Assembly. It supersedes earlier findings about the absence of a licensed feed. It does not grant access to the original publishers’ sites.

## Recurring data

Use the [Australian Election Tracker NSW JSON export](https://electiontracker.au/data/nsw2027/polls.json). Its [terms](https://electiontracker.au/terms) expressly permit bulk downloads and adaptation of election data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). No login or subscription is needed. The [public ledger](https://electiontracker.au/elections/nsw/2027/polls) describes its Assembly scope. The [source repository](https://github.com/coldix/elections/tree/main/data/nsw2027) provides an independent way to inspect changes to the export. Treat both as one source.

Credit the adaptation wherever readers can find the forecast sources. Suggested wording follows.

> NSW Votes adapts polling data from [Australian Election Tracker (OZE), electiontracker.au](https://electiontracker.au/elections/nsw/2027/polls), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Coverage is incomplete. NSW Votes calculates its own averages and projections. OZE is independent of this forecast.

Use the poll records in `polls.json`. The tracker’s own average applies a different window and weighting. Check `jurisdiction`, `population`, fieldwork, sample, mode, undecided handling, statewide primary shares, eligibility and dated citations. A report can cite several outlets. Its publication date, dates of fieldwork, OZE’s access date, export generation and our retrieval are distinct. Never infer a publication date from a fetch timestamp. Preserve uncertainty about exact dates in the source notes. Keep missing pair estimates null. A changed export date alone gives no evidence of a new poll.

Only the data export carries this licence. Retain original reference links for provenance. Avoid ingesting third-party article bodies or following their links as part of this adapter. Recheck [terms history](https://github.com/coldix/elections/commits/main/) before extending the scope.

The [DemosAU RSS feed](https://demosau.com/feed/) provides a second discovery path. Check [robots rules](https://demosau.com/robots.txt) and follow explicit links to the firm’s own NSW charts. Match the release, field dates, sample, mode and partner. Keep only the Assembly figures and distinguish the published preference estimate from first choices. Store normalised facts, links and hashes. Exclude article text, charts and questionnaire wording from publication. Credit DemosAU and PremierNational when applicable. A DemosAU survey subsequently listed in OZE still counts once. The feed can rotate out past releases, so a missing item alone does not retract a poll.

## Independent wave checks

Two Resolve Political Monitor releases absent from the original December study fall within its 120-day window. Both pool two monthly samples, each counted as one NSW survey. The following cross-checks support a genuine historical backfill.

| Report | Fieldwork and respondent count | Cross-check |
|---|---|---|
| 18 September 2026 | 9–15 August and 7–12 September, total 1,100 | [Nine report](https://www.brisbanetimes.com.au/politics/nsw/voters-deliver-verdict-on-guns-as-political-division-widens-20260918-p60y9d.html) and [The Poll Bludger](https://www.pollbludger.net/2026/09/18/resolve-strategic-labor-29-one-nation-25-coalition-24-in-new-south-wales/) |
| 13 November 2026 | 6–10 October and 2–7 November, total 1,100 | [Nine report](https://www.brisbanetimes.com.au/politics/nsw/the-key-issues-giving-minns-an-edge-four-months-out-from-election-20261113-p61diu.html) and [The Poll Bludger](https://www.pollbludger.net/2026/11/13/resolve-strategic-labor-30-one-nation-26-coalition-23-in-new-south-wales/) |

[Resolve on 10 December](https://www.brisbanetimes.com.au/politics/nsw/coalition-one-nation-tied-on-preferences-in-three-horse-race-with-nsw-labor-20261210-p61l38.html) and [Roy Morgan on 11 December](https://www.roymorgan.com/findings/10421-new-south-wales-state-voting-intention-december-2026) are the same two surveys covered in the [15 December report](https://www.pollbludger.net/2026/12/15/new-south-wales-polls-resolve-strategic-and-roy-morgan/) used by the original study. Morgan gives conflicting fieldwork end dates of 9 and 10 December in one release. Preserve one observation. No later eligible release was identified in this review.

## Coverage and gaps

| Firm | Evidence and limits of direct integration |
|---|---|
| DemosAU / PremierNational | Covered by OZE. [November results](https://demosau.com/wp-content/uploads/DemosAU/nsw-poll-nov-2026.html) cover both chambers. [Methods](https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_November_2026_Methodology_Statement.pdf) separate leaners and remaining undecideds. No equivalent data licence identified for direct reuse of charts or reports. |
| Resolve Strategic / Nine | Covered by OZE. [Resolve](https://resolvestrategic.com/) did not expose a recurring structured NSW release in this review. Count syndicated coverage once. |
| Newspoll / Pyxis | Covered by OZE. [Pyxis](https://pyxispolling.com/public-polling/) distinguishes its disclosures from results in The Australian. No open structured direct results feed identified. |
| Roy Morgan | Covered by OZE. [Rules of conduct, items m and n](https://www.roymorgan.com/terms-of-use) restrict systematic storage and retrieval. No direct collection. |
| RedBridge | [Historical NSW PDF](https://redbridgegroup.com.au/wp-content/uploads/2024/12/NSW-state-vote-intention.pdf) and earlier [AFR polling](https://electionbench.com/au/nsw/2027/polls.html) predate the current window. No current statewide wave found in OZE. |
| Freshwater Strategy | [NSW methodology](https://freshwaterstrategy.com/wp-content/uploads/Polling-Methodology-Statement-AFR-NSW-Poll-210323.pdf) concerns 2023. [Terms](https://freshwaterstrategy.com/terms/) limit storage and reuse. No current licensed NSW release identified. |
| Essential | The [December report](https://essentialreport.com.au/reports/december-2026) and [methods](https://essentialreport.com.au/methodology) do not establish a separate NSW Assembly survey. A NSW subset of federal voting intention is ineligible. |
| YouGov and Insightfully | [YouGov’s licence](https://yougov.com/about/terms/public-data-license) requires written permission for automated extraction. OZE identifies the August Insightfully survey as advocacy-commissioned and ineligible. |

## Sydney calendar

The [NSW Electoral Commission timetable](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) and [change summary](https://elections.nsw.gov.au/getmedia/3251d6d3-a5e0-44da-afe9-ea59a7184c90/change-summary-nsw-state-election-2027-accessible.pdf#page=10) give Saturday 13 March 2027, 08:00–18:00 local time. Use `Australia/Sydney` for slot boundaries. [NSW daylight saving](https://www.nsw.gov.au/about-nsw/daylight-saving) runs from 4 October 2026 to 4 April 2027. A 04:00 Sydney run during that period occurs at 17:00 UTC on the preceding date.

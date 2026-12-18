# Private poll intake rehearsal

This document records the original synthetic rehearsal. The [production collector](continuous.md) and [live source register](automatic-sources.md) supersede its offline operating assumptions. The test transport remains isolated.

**Synthetic evidence only.** The three model calls use an invented polling firm and deliberately different test waves. They provide no information about the election. The [offline intake module](../engine/readiness/intake.py) registers no job, reads no production credentials and has no network transport to a live source.

## Why this is separate

The [workflow](../.github/workflows/pipeline.yml) gates the hosted job on the default branch and `ENABLE_PIPELINE`. Its scheduled path runs [collection](../engine/pipeline/collection.py) and [publication](../engine/pipeline/publish.py). That publisher calls `model.simulation.simulate` and inserts election-day winner matrices into `public_draws` before it branches on preview status. **Do not run that publisher for experimental updates.** The hosted workflow, source register and public site remain outside this rehearsal.

The rehearsal reuses the Sydney [slot calendar](../engine/pipeline/schedule.py), [bounded collector](../engine/scrapers/http.py), [firm and syndication parsers](../engine/scrapers/firms.py) and [disclosure checks](../engine/src/nsw_votes/polls.py). An in-memory HTTP transport serves only synthetic robots rules and releases on reserved `.invalid` hosts. It never resolves a name or opens a socket. A disposable SQLite file contains just `scans` and `batches`. Within this checkout it must be under `.local-data`.

## Evidence and replay

1. Each Sydney scan hour has one key. Scans are chronological. The 04:00 Monday examples simulate delayed receipt of already released evidence. The scheduler rejects report hours and this rehearsal stops before 25 February 2027. The nomination holdout remains sealed.
2. Store the source URL, permission, body digest, parser version, retrieval time, disposition and normalised evidence, including fieldwork, release timestamp and nulls. The fixture reviewer separately pins each accepted response hash. Missing review, an incomplete disclosure or a syndicated report cannot authorise a forecast. A challenge is restricted. Invalid layouts, conflicts and ambiguous waves are quarantined.
3. Accept only complete, reviewed statewide NSW Assembly waves with five reconciled decided-vote groups. The extractor checks dates against the real clock and the simulated Sydney cutoff. The callback receives Pass 4b percentage-point rows in report-date order. The two unused pair fields stay null. The final group is the reconciled residual. Preserve the frozen 120-day report-date window.
4. Count one wave per firm and wave key. A copy links to its source. A correction requires a known wave, unchanged fieldwork, later release and independent hash approval. It replaces the estimates from review time onward and keeps the original date for weighting. Same-firm releases on the same day or repeated fieldwork under different keys need manual resolution. Never treat a correction as another interview sample.
5. Insert the scan and complete model batch in one SQLite transaction. A failed model call rolls back the pending scan and permits retry of that slot. A parser failure commits only the quarantine entry. Existing batches are never updated. During replay, verify the hash chain, reconstruct each wave set from its contemporary log prefix and compare source slots, rows, cutoff and batch hash. These checks detect ordinary corruption. They do not authenticate a party able to rewrite the entire database.

| Synthetic slot at 04:00 Sydney | Observed intake behaviour | Eligible waves sent to model |
|---|---|---:|
| 21 Dec 2026 | First reviewed poll, repeat invocation skipped | 1 |
| 28 Dec | Unchanged response | No call |
| 4 Jan 2027 | Syndicated duplicate linked | No call |
| 11 Jan | Additional reviewed wave | 2 |
| 18 Jan | Unrecognised layout quarantined | No call |
| 25 Jan | Correction awaits review | No call |
| 1 Feb | Forced failure after scan insertion, then successful retry | 2 |

The model callback runs on a changed eligible wave only. Time passing without new evidence does not schedule a drift-only update. `scan(folder, cutoff, body, forecast, approval=...)` also accepts a single offline synthetic JSON disclosure as bytes. `snapshots(folder)` returns the stored rows, aware cutoff and products for each good batch. Keep this disposable database separate from real evidence. To run just the storage, parser and isolation tests with an inexpensive stand-in for the model, use PowerShell from the project root.

~~~powershell
.venv/Scripts/python -B -m pytest engine/tests/test_readiness_intake.py -q -p no:cacheprovider
~~~

## Real pilot decision

**DemosAU remains disabled for recurring collection and republication.** The [November chart](https://demosau.com/wp-content/uploads/DemosAU/nsw-poll-nov-2026.html) and [methodology statement](https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_November_2026_Methodology_Statement.pdf) describe one wave with fieldwork from 4 to 11 November 2026, 1,023 participants and an effective sample of 616. The online survey includes leaners and excludes remaining undecideds from the party shares. Its estimated pair uses previous preference flows. Those flows cannot identify alternative first choices on a different ballot.

The [website privacy policy](https://demosau.com/website-privacy-policy/) concerns personal information. The firm's [disclosure commitment](https://demosau.com/news/demosau-joins-the-australian-polling-council/) covers methods and transparency. I found no explicit permission for repeated extraction, archiving or republication in these materials. Confirm terms, rights including any partner rights, permitted retention and attribution, endpoint, robots rules and rate limits before live use. No correspondence was sent.

For an authorised local copy, the [existing chart reader](data-dependencies.md#demosau-nsw-chart-review) checks Assembly totals and separates undecideds. Keep its output provisional pending a verified publication timestamp, methodological cross-check and review of the source mapping, corrections and wave linkage. Fieldwork end, a report date and a first retrieval are distinct. Do not invent a time of day. The synthetic rehearsal grants no pilot approvals.

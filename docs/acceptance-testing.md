# Acceptance testing

The checklist below preserves the requested wording. **Local pass** means a deterministic test with synthetic evidence in a disposable database, HTTP fixture or loopback browser. **Blocked** means the local test cannot establish the requested outcome on its own. Follow [the verification commands](../README.md#verify) to reproduce both data states. The Python tests are in [engine/tests](../engine/tests). Browser evidence comes from [the browser harness](../frontend/tests/browser.mjs) and [its PostgreSQL fixture](../frontend/tests/public.test.mjs).

1. Retrieve newly published polling

   **Local pass.** test_pipeline.py retrieves a new JSON release with a mock transport. A 304 and an identical body leave one poll review. The test asserts both conditional headers.
2. Extract polling figures from HTML

   **Local pass.** test_firms.py selects the configured table, reads a sample of 1,200 and a 50% primary and preserves a missing response as null.
3. Extract polling figures from PDF documents

   **Local pass.** test_upload_formats uploads a generated PDF and checks the stored primary fractions of 0.4, 0.4 and 0.2 against CSV and XLSX. test_firms.py rejects an unreconciled labelled pair.
4. Identify the same poll across multiple publications

   **Local pass.** test_4_syndication counts one poll, one revision and two outlet links after a second release with a later timestamp.
5. Reject federal polling from the NSW state polling average

   **Local pass.** test_5_jurisdiction returns EXCLUDED with no poll ID for federal and NSW federal evidence. Neither can join the average.
6. Detect revised polling publications

   **Local pass.** test_6_corrections quarantines a sample change until reviewed. Replaying the releases leaves revisions with samples 100 and 101.
7. Handle inaccessible websites

   **Local pass.** test_robots_rate_retries_and_restrictions checks a robots exclusion, redirects, forbidden access, 429 and 503 backoff, and a human challenge.
8. Detect changed website layouts

   **Local pass.** test_mapped_table_and_csv rejects changed headings and merged cells. test_cache_layout_audit_and_review records an unexpected body as QUARANTINED.
9. Quarantine unreliable data

   **Local pass.** test_9_quarantine covers bad totals, duplicate labels, invalid sample sizes, reversed dates and malicious text. Each intake has no poll ID.
10. Recalculate polling averages

    **Local pass.** test_asof_and_weights exercises recency and weighting. The integrated pipeline checks the committed fixture's 40.0% Labor primary average in the report.
11. Run election simulations

    **Local pass.** test_collection_simulation_atomic_publication_and_rollback stores separate nowcast and election-day simulations with 50,000 draws each.
12. Allocate exactly 93 seats in every simulation

    **Local pass.** test_engine checks a 50,000 by 93 winner matrix. The model validates every index and the seat sum per draw. Outcomes reconcile to 50,000.
13. Update all electorate pages

    **Local pass.** The browser harness requests all 93 profile URLs in each database state. Each has the correct heading. Win probabilities appear only after publication with the expected fixture share.
14. Update the electoral map

    **Local pass.** Browser-only polygons exercise the statewide map and two insets. The margin layer shows 1.0 pp and all ten layers can be selected.
15. Update the electoral pendulum

    **Local pass.** The browser switches to the published forecast and checks 93 ranked districts, 93 margins of 1.0 pp and 93 flip probabilities of 50.0%.
16. Update The Road to 47

    **Local pass.** The browser conditions 50,000 simulations on Albury, leaving 25,000 and a 100% majority chance. A contradictory Auburn choice yields no matches.
17. Generate a weekly intelligence report

    **Local pass.** test_verified_edition checks 300–500 words and 12 rows. Repeating the same Monday produces no second publication.
18. Verify report figures against the database

    **Local pass.** test_verified_edition checks this week, last week, change and four weeks ago against PGlite. Separate edits to prose and a table cell both fail verification.
19. Preserve historical forecasts

    **Local pass.** Database tests enforce append-only snapshots. The pipeline test compares all three original snapshot keys and archive counts after an interrupted publication.
20. Restore an earlier forecast

    **Local pass.** test_scheduled_preview_restore publishes a second batch, restores the original election-day ID and checks the activation view and restoration audit key. All six publication records remain.
21. Generate an administrator notification

    **Local pass.** test_alert_types captures three distinct Resend requests including a threshold alert at +5.00 percentage points. Missing credentials suppress requests.
22. Complete a scheduled update without human intervention

    **Local pass.** test_scheduled_preview_restore supplies the Sydney 04:00 slot on 2 February 2027 to the runner. It commits three products without intervention and rejects the repeated slot. test_schedule.py checks daylight saving, Monday triggers and campaign cadence.
23. Preserve the previous forecast after a failed update

    **Local pass.** The integrated pipeline test forces invalid model evidence after writing an average. The publisher rolls back that batch and leaves three prior publications.
24. Operate independently of the development computer

    **Blocked.** The workflow guard test checks the schedule, concurrency group and disabled-by-default switch. No independently running hosted system has been demonstrated.
25. Display correctly on desktop and mobile devices

    **Local pass.** The browser harness checks 320, 360, 768 and 1280 CSS pixels for horizontal overflow. It checks axe tags at 360 and 1280, keyboard skip navigation, keyboard electorate lookup and page metadata in empty and demo states.

## External verification register

The local administration browser check also exercised all six sections at the four widths, ran axe at 360 and 1280 pixels and submitted a private preview job. The Worker emulator independently denied anonymous requests to the console, API and backup endpoint and returned a controlled 503 for an unconfigured public database. Neither check makes a hosted request.

| Items | Missing evidence | How to close |
| --- | --- | --- |
| 1–9 | Approved source permissions and current release samples | Compare a permitted live release, republication and correction against the stored records and check access limits. |
| 10–16, 19–20, 23 | Reviewed model inputs, official geometry and hosted database roles | Repeat in isolated staging with verified geography. Observe a publication, restore its predecessor and force an invalid batch. Compare published IDs and archive digests. |
| 17–18, 21 | Real reporting history, verified sender and authorised recipients | Reconcile a scheduled edition with staging SQL and check the authorised test inbox. Mock requests do not demonstrate delivery. |
| 22, 24 | Hosted Worker, database and enabled Actions runner | With the development computer off, record the scheduled run ID, Sydney slot, completed database row, public snapshot IDs and remote HTTP responses. Confirm no duplicate run or fallback to development data. |
| 25 | Physical devices and assistive technology | Check keyboard focus, zoom, VoiceOver and NVDA on supported devices. Automated checks alone cannot certify WCAG conformance. |

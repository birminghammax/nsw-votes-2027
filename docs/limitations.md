# Limitations and release decisions

## Evidence and modelling

- The repository contains no verified live polling series, production forecast or complete set of reviewed historical returns. The four [backtest years](backtest-results.md) remain unscored. The model's default parameters lack empirical calibration. Synthetic checks demonstrate behaviour only.
- This is an aggregate Assembly model. It cannot claim respondent-level MRP. Missing candidate evidence, changes in local support, OPV exhaustion, non-classic final pairs and uncertain transfers can materially change seat estimates. Conditional views need stored joint draws. The simulator illustrates hypothetical assumptions.
- The local ABS import uses an older Census geography. A verified correspondence and official district polygons, locality mappings, candidate lists and returns are prerequisites for complete profiles. Browser-only polygons have no electoral significance.
- Polling adapters support specified formats. Live endpoint layouts, licences and rate limits need review. Restricted sources require authorised manual evidence. Scanned PDFs and arbitrary spreadsheets are unsupported. Discovery is a review queue. The 20 queries are derived from the project topics.

## Operations and assurance

- The [acceptance record](acceptance-testing.md) separates synthetic tests from external evidence. No production independence, mail delivery, live collection or hosted access policy is established by local testing. A release remains conditional on staging and a confirmed zero-cost plan.
- The administration console supports one configured HTTP Basic identity. It has no built-in multi-user roles, MFA or browser logout. Enforce HTTPS, access restrictions, rate limiting and password rotation. Admin exports contain sensitive data. Do not publish them or the server's database URLs.
- Workflow timing depends on runner availability. A delayed run can miss the eligible Sydney hour. Slot claims prevent repeated work and require investigation after interruptions. Pausing scheduled publication leaves queued administration jobs eligible. A successful email request does not prove receipt.
- PostgreSQL holds private replay objects and public winner matrices. The optional R2 mirror does not reclaim database space. The frontend reads forecast history and district summaries. Measure database size, query time, Worker CPU, transfer and memory with a realistic archive before launch. Guard all free allowances and stop before overages.
- The dashboard export is a logical JSON snapshot. It does not capture roles, migrations, provider secrets or the complete deployment. Rehearse a separate database dump and restore. A forecast override ends at the next publication. Historical reports continue to describe their original publication windows.
- Automated axe and layout checks cover selected Chromium widths. They do not establish physical device compatibility, screen-reader usability or formal WCAG compliance. Confirm keyboard interaction, high zoom, map alternatives and screen-reader output in supported browsers. A public corrections contact still needs approval.

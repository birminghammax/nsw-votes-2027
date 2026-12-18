# Autonomous collection and reporting

The workflow and source register start disabled. No hosted database, API account or paid service is needed for the tests. Run the commands in [STATUS.md](../STATUS.md) from the repository root.

## Operator configuration

Apply migrations 001 through [006](../db/migrations/006_pipeline.sql) in order. Keep writer credentials private and separate from the frontend. Only the pipeline writer should access private model inputs, source configuration, review leads and archived objects. Use a TLS PostgreSQL DATABASE_URL. The scheduled entry point is `python -m pipeline`. The workflow requires the repository variable ENABLE_PIPELINE=true on the default branch. Leave it disabled until hosting, credentials, free allowances and data rights have been checked.

Choose one authorised, direct, public HTTPS endpoint per source. Prefer official structured CSV or JSON, then RSS/Atom, then static HTML and finally text PDFs. No browser automation is needed for the implemented layouts. Dynamic pages, redirects, scanned documents and restricted releases require separate review or authorised manual transcription. Use the [data guide](data-dependencies.md) for uploads. Never store tokens in source URLs.

After reviewing the terms and testing a fixture, set homepage to that endpoint, access_method to PUBLIC_WEB or PUBLIC_FILE, access_tier to VERIFIED, min_interval_seconds to the permitted positive interval and enabled to true. A changed URL or extraction_config invalidates cached validators. Increment version after a parser change. An unchanged body or HTTP 304 records the check without creating another poll. The original website body is discarded after parsing. The register, digest, retrieval history and normalised observations stay in PostgreSQL.

- Primary firms accept a JSON object or array, CSV headers, an HTML table, definition list or labelled article, and labelled text or PDF lines. Map headings to fields in [polls.py](../engine/src/nsw_votes/polls.py), using percentage points. For example, `{"version":"1","selector":"table","field_map":{"ALP FP":"primary.Labor"}}`. Use rows_key for a nested JSON array or field_selectors for an HTML field map from canonical keys to CSS selectors. Scope, house and estimates must be explicit. Set parser to leads for an index.
- ABC, Guardian Australia and the four analysis adapters default to leads. Set parser to syndicated for explicit structured polling disclosures naming the original firm. Discovery and feed leads enter discovery_queue as PROVISIONAL and are never followed or enabled automatically.
- A named approved_by in an independently reviewed primary adapter configuration authorises automatic validation of complete releases. Omit it for review-only intake. Syndicated reports and corrections cannot authorise themselves. Keep verification authority separate from scraped content.
- For NSW Electoral Commission returns set year to 2027 and parser to partial for staging. Switch to results only on a reviewed final-only endpoint. Use approved_by only after confirming finality and the candidate mapping. The [canonical columns](../engine/scrapers/media.py) match the historical CSV reader. A final release must reconcile across all 93 districts before ingestion. Detection of final returns for every seat stops further result runs.
- Activate one reviewed model_inputs row with reviewed_by and the [Milestone 3 snapshot](statistical-engine.md) in snapshot. Supply prior, seats, source provenance, baseline_year, tier, available_at and any config. The pipeline replaces polls and as_of from PostgreSQL. No active snapshot or no verified statewide data leaves the run waiting. Never use synthetic fixtures in a persistent store.

## Timing and safeguards

The [workflow](../.github/workflows/pipeline.yml) uses Australia/Sydney and a second Python calendar check. Monday scans start at 04:00 with a first-Monday source audit and optional weekly discovery. Reporting runs at 07:00. February 2027 scans are daily. From 1 to 12 March they run at 04:00, 10:00, 16:00 and 22:00. Results checks run hourly on 13 March and daily at 04:00 afterwards until finalised.

Workflow concurrency serialises runs. A committed unique slot claim also protects against duplicate collection and discovery. Dispatch only runs within an eligible Sydney hour. A missed hour is skipped. Interrupted or failed claims remain in pipeline_runs for investigation and are not automatically replayed. Check for unfinished claims after runner timeouts.

Source failures are recorded separately and block a new forecast batch. The polling average, nowcast, election-day forecast, winner matrices and publication records commit together. The previous publications remain available on rollback. Private pg/ keys address pipeline_objects by SHA-256. Manifests and summaries are UTF-8 JSON. Draw objects are zlib-compressed row-major bytes with district and bloc order in the summary. Monitor database size before activation. R2 is not connected.

The Monday edition uses the latest eligible publication per product in each seven-day window ending at 07:00 Sydney. It compares four primary averages and four majority or hung probabilities each for the nowcast and election-day forecast. Missing comparisons remain null. The generator re-reads PostgreSQL, checks the body and all cells and cross-checks the numeric tokens before insertion. No eligible election-day publication means no edition.

## Optional integrations

Use GitHub secrets for DATABASE_URL, TAVILY_API_KEY, RESEND_API_KEY, RESEND_FROM and ADMIN_EMAILS. RESEND_FROM is a verified bare address. ADMIN_EMAILS is comma-separated. Enable the repository variables ENABLE_DISCOVERY and ENABLE_EMAIL independently only with confirmed free-tier access. Discovery uses at most 20 basic requests per Monday slot without retries. The default ALERT_THRESHOLD_PP is 5 percentage points of absolute change in any election-day outcome. Resend uses idempotency keys. Missing settings and delivery errors are logged without message contents. ENABLE_LLM_EXTRACTION stays false. There is no model API client.

## Verification scope

The brief cites #1–#3, #7–#8 and #17–#23 without supplying their definitions. The following is a local coverage guide by subject, not a claim about unseen wording.

| Requested range | Working interpretation | Offline tests in engine/tests |
| --- | --- | --- |
| #1–#3 | Source checks, extraction, fingerprint and conditional replay | test_firms, test_media, test_pipeline |
| #7–#8 | Restricted access, changed layouts, retry and quarantine | test_pipeline, test_media, test_firms |
| #17–#23 | Discovery budget, Sydney timing, audit, duplicate locks, rollback, report accuracy and notifications | test_discovery, test_schedule, test_pipeline, test_report, test_alerts |

The supplied SPEC lists polling topics and firms without literal discovery templates. The derived queries are in [discovery.py](../engine/scrapers/discovery.py). Test fixtures exercise supported formats. Live release layouts, terms and permissions must be assessed before enabling a source.

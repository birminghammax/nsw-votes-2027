# Deployment runbook

The intended operating budget is $0 per month. This is a setup guide. It does not establish that any service has been provisioned. Check the account's free plan, spending controls, database capacity, outbound traffic, Worker size and CPU limits, runner minutes and API quotas before activation. Stop if setup requires payment, automatic charges or an unapproved subscription. Use isolated staging first. A live release requires closing the [external checks](acceptance-testing.md#external-verification-register).

## 1. Provision PostgreSQL

Use a private [Supabase connection](https://supabase.com/docs/guides/database/connecting-to-postgres) or [Neon connection](https://neon.com/docs/connect/connect-from-any-app). Choose an endpoint reachable from both Workers and Linux runners with trusted TLS. Use a session connection for administrative operations. Keep the votes schema out of any public data API. Apply [migrations](../db/migrations) 001 through 007 in order as the schema owner on a fresh database. On upgrades apply only missing migrations after taking and rehearsing a backup.

Create distinct non-owner login roles for public reads, administration and the pipeline. Configure strong generated passwords outside version control. All require CONNECT to the database and USAGE on votes. The following grants assume the example roles already exist. Review these against the installed PostgreSQL version and role inheritance before applying.

```sql
GRANT USAGE ON SCHEMA votes TO votes_read, votes_admin, votes_pipeline;
GRANT SELECT ON votes.active_override, votes.publications, votes.forecasts,
  votes.forecast_polls, votes.electorate_forecasts, votes.simulations,
  votes.public_draws, votes.sources, votes.retrievals, votes.polls,
  votes.poll_revisions, votes.poll_links, votes.reviews, votes.electorates,
  votes.localities, votes.contests, votes.candidates, votes.results,
  votes.candidate_results, votes.transfers, votes.abs_demographics,
  votes.boundary_sets, votes.district_geometries, votes.public_events,
  votes.weekly_reports TO votes_read;
GRANT SELECT ON ALL TABLES IN SCHEMA votes TO votes_admin, votes_pipeline;
GRANT SELECT, USAGE ON ALL SEQUENCES IN SCHEMA votes TO votes_admin, votes_pipeline;
GRANT INSERT ON votes.admin_jobs, votes.reviews, votes.audit_log, votes.publications,
  votes.forecast_activations, votes.sources TO votes_admin;
GRANT UPDATE ON votes.sources, votes.admin_settings, votes.reviews,
  votes.publications, votes.forecasts TO votes_admin;
GRANT EXECUTE ON FUNCTION votes.activate_forecast(bigint,text,text,text) TO votes_admin;
GRANT INSERT ON votes.retrievals, votes.intake, votes.polls, votes.poll_revisions,
  votes.reviews, votes.poll_links, votes.audit_log, votes.parties,
  votes.candidates, votes.results, votes.candidate_results, votes.source_cache,
  votes.discovery_queue, votes.staged_returns, votes.pipeline_runs,
  votes.pipeline_objects, votes.forecasts, votes.forecast_polls, votes.simulations,
  votes.public_draws, votes.electorate_forecasts, votes.publications,
  votes.weekly_reports, votes.draft_products, votes.archive_mirrors TO votes_pipeline;
GRANT UPDATE ON votes.admin_jobs, votes.sources, votes.source_cache,
  votes.pipeline_runs, votes.model_inputs, votes.intake, votes.publications,
  votes.forecasts TO votes_pipeline;
```

Some lock modes need more than INSERT. Consult [PostgreSQL locking privileges](https://www.postgresql.org/docs/current/sql-lock.html) and retain the append-only triggers. Test that public reads cannot write or access pipeline_objects, admin_jobs or audit_log. Test the admin and pipeline rights with the full staging workflow. Restrict role access to the server and runner. The read role can see unpublished rows internally, so never give its URL to a browser. Use the schema owner separately for reviewed model snapshots and official imports. Follow [data dependencies](data-dependencies.md) and the [pipeline guide](pipeline.md) before enabling any source.

## 2. Prepare the web service

This project uses App Router server rendering and authenticated route handlers. Use the [OpenNext Workers adapter](https://opennext.js.org/cloudflare/get-started) with [wrangler.jsonc](../frontend/wrangler.jsonc). Static Pages alone cannot provide authenticated writes, dynamic reads or restoration. A Pages deployment would require a separate Worker for those operations.

Run the [local checks](../README.md#verify) first. Use Linux or WSL for the adapter build, with dependencies installed there. From frontend run the following.

```sh
npm ci
npm run workers:build
npm run workers:check
```

The check runs Wrangler in dry-run mode and starts a local emulator with empty credentials. Expect HTTP 401 on all administration paths and HTTP 503 for the overview without its required database. [The server packaging step](../frontend/prepare-worker.mjs) includes the private Next.js preview and middleware manifests and avoids a redundant dynamic cache loader in OpenNext 1.20.3. Keep the package lock, run both commands after upgrades and review this compatibility code when either dependency changes. Do not publish the server bundle as a static asset. Node middleware support in this adapter is experimental.

With `REQUIRE_DATABASE=1`, each public read uses its own PostgreSQL client
and awaits shutdown before returning. The admin client also awaits shutdown.
The [Worker socket compatibility step](../frontend/worker-socket.mjs) handles
a pending read rejected during normal local shutdown by pg-cloudflare 1.4.1.
Packaging stops if the expected driver version or code changes. On upgrades,
check whether the workaround can be removed. Run the frontend tests and
repeat the local Worker tests with staging credentials, including repeated
overview requests, authenticated admin reads and the full boundaries download.
Check runtime logs for unhandled rejections even on successful HTTP responses.

The check is a dry run. Check the uncompressed bundle against the [Workers limits](https://developers.cloudflare.com/workers/platform/limits/). If it exceeds the free allowance, stop and reduce the bundle. Keep the Worker name and self-reference aligned. Set the following as server-only Worker settings using the Cloudflare dashboard. Never use NEXT_PUBLIC_ for credentials.

| Setting | Value |
| --- | --- |
| DATABASE_URL | TLS read-role PostgreSQL URL with certificate verification, for example using sslmode=verify-full |
| REQUIRE_DATABASE | 1, already set in the Worker configuration |
| ADMIN_DATABASE_URL | Separate admin-role TLS URL for the same database |
| ADMIN_ORIGIN | Exact HTTPS origin including host and any non-default port, without a trailing slash |
| ADMIN_USER | Authorised operator identity, 1–128 characters using letters, digits or @ . _ + - |
| ADMIN_PASSWORD | Secret from a password manager, 32–256 printable ASCII characters without spaces |

Leave ADMIN_TEST_MEMORY and PGLITE_SNAPSHOT unset. Require HTTPS, prevent caching on /admin and /api/admin and protect both paths with rate limits. Use a dedicated browser profile for administration. Test locally with `npx opennextjs-cloudflare preview` and private staging settings. Check the authentication challenge and the page and API guards in the deployed runtime before exposing the console. Confirm that the authorised host matches the forwarded Host header. After verifying free-plan compatibility and obtaining release authorisation, deploy from frontend with `npx opennextjs-cloudflare deploy`. Check the public overview, active IDs, 93 districts, missing-data behaviour and map assets. Revert the Worker release separately if an application update fails.

## 3. Configure GitHub Actions

Use [Actions secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets) and repository variables for the [pipeline workflow](../.github/workflows/pipeline.yml). Protect the default branch and review changes to workflows and executable dependencies before granting access to secrets.

- Set the Actions secret DATABASE_URL to the **pipeline** role. This differs from the Worker setting of the same name.
- Leave ENABLE_PIPELINE off until migrations, source reviews and quota checks pass. Set it to true to permit jobs. Review the [Sydney schedule](pipeline.md#timing-and-safeguards). Inspect the workflow logs and Activity after each trial. Confirm that manual dispatch processes queued jobs and that an eligible scheduled run commits exactly one batch.
- Leave ENABLE_LLM_EXTRACTION false. Optional discovery requires ENABLE_DISCOVERY=true and secret TAVILY_API_KEY with approved free access. It runs up to 20 basic searches per eligible Monday.
- Verify a sending domain using [Resend domain instructions](https://resend.com/docs/dashboard/domains/introduction). Configure secrets RESEND_API_KEY, RESEND_FROM (bare verified address) and ADMIN_EMAILS (comma-separated authorised addresses). Set ENABLE_EMAIL=true only after approval for delivery. Check the console's email setting and use ALERT_THRESHOLD_PP for the fallback percentage-point threshold. Incomplete settings suppress delivery.

## 4. Archive and recover

PostgreSQL retains private replay objects. Leave ENABLE_R2_MIRROR off by default. [Cloudflare's R2 authentication guide](https://developers.cloudflare.com/r2/api/tokens/) requires purchasing R2 before token generation. Do not activate a new subscription without explicit approval. For an already authorised account, use a private bucket with public access disabled, a bucket-scoped object read/write token and the S3 endpoint from Cloudflare. Store R2_ENDPOINT, R2_BUCKET, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY as Actions secrets. Enable ENABLE_R2_MIRROR only after checking storage and operation quotas. Verify a copied object against its recorded digest. The mirror does not replace a database backup.

Export the console backup and take an encrypted PostgreSQL custom-format dump before upgrades. Restore the dump into an isolated empty database with the correct roles. Verify counts, snapshots, digests and access restrictions before switching credentials. For a bad forecast use [forecast restoration](admin-manual.md) instead of replacing evidence. With the development machine off, observe a scheduled publication from a separate device and record the evidence for item 24.

# Operating NSW Votes 2027

The [site](https://nsw-votes-2027.maxfbirmingham.workers.dev/) reads the [current release](https://nsw-votes-2027.maxfbirmingham.workers.dev/forecast.json) from a separate Cloudflare Worker. The [production workflow](https://github.com/birminghammax/nsw-votes-2027/actions/workflows/pipeline.yml) on main runs the [continuous entry point](../engine/continuous/__main__.py). It does not use Neon, the admin queue, the former ENABLE_PIPELINE switch, paid APIs or the draw publisher. Those tools and the historical calibration remain available offline. The old launch decisions apply only to their archived packages.

## Calendar and monitoring

The [NSW Electoral Commission](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) lists Saturday 13 March 2027, 08:00–18:00. [GitHub cron](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) and the [runner calendar](../engine/continuous/calendar.py) both use Australia/Sydney. These dates fall in daylight saving. The runner accepts a delayed trigger and performs one current scan for missed slots, without backdating any observation.

| Sydney period | Collection | Health and retry |
|---|---|---|
| 21 December through January | Mondays at 04:00 | Daily at 03:45 and 04:37 |
| February | Daily at 04:00 | Daily at 03:45 and 04:37 |
| 1–12 March | 04:00, 10:00, 16:00, 22:00 | 03:45 and 37 minutes past each collection hour |
| 13 March | 04:00, 08:00, 12:00, 16:00 | 03:45 and 37 minutes past each collection hour |

### If GitHub cron is late

GitHub can [delay or drop scheduled events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). A [reserve workflow](../.github/workflows/reserve.yml) also books the next slot in advance using a [GitHub environment wait timer](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments#wait-timer). These waits do not occupy a runner. Both paths depend on GitHub Actions. Neither path requires a running local machine. The workflow's initial state is **Waiting** until the timer expires.

The [planner](../engine/continuous/timer.py) reads the public [calendar](../frontend/continuous/calendar.json). It schedules each slot in Sydney time. If the next available timer would overshoot the target by more than 15 whole minutes, a shorter wait runs first and recalculates the remaining time. Intermediate waits do not collect. GitHub queue delays can still postpone a job. A late start spanning multiple slots requests one current check and continues at the first future slot. The first collection is booked for [Monday 21 December at 04:00:24 AEDT](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50347190767).

At the end of a wait, a job without a checkout uses its temporary Actions token to arm the successor and request a due-only forecast on main. GitHub labels this event `workflow_dispatch` by `github-actions[bot]`. Primary runs carry the event `schedule`. Both share the same production concurrency group and consult the persisted slot. The final slot is index 85. No timer is armed after it.

After a successful production check with future collections remaining, a separate job checks [the reserve runs](https://github.com/birminghammax/nsw-votes-2027/actions/workflows/reserve.yml). It requests `resume` only if no active collection timer exists. This job has no checkout, model inputs or signing key. Replaying a forecast skips the job. A standalone `probe` uses the one-minute timer for a single due-only check. Neither a probe nor a retry counts as the next regular timer.

If a due-only run fails or reports an outstanding partial check, it starts one 15-minute `retry` timer. This keeps retries available when the regular schedule is late. The timer runs separately so the next production job can still start. Its `follow_up` dispatch checks the persisted slot again and cannot schedule another retry. A concurrent successful collection therefore makes the follow-up a health check.

If the chain stops, run the production workflow on main with **Use the Sydney schedule** selected. It catches up if needed and checks for a missing timer. Verify the next waiting job and its environment. Keep the 18 empty `nsw-poll-<minutes>m` environments configured to the lengths returned by `waits()`. Each uses a wait timer with no secrets or reviewers. The commissioned `nsw-poll-first` remains at 2,865 minutes for the original first booking. No manual timer calculation is needed. An early wake fails before dispatch.

### Health and recovery

Health runs check credentials, model digest, manifest, snapshot, disclosure and HTML release identifiers without advancing the survey check time. If one source was unavailable or a record was quarantined, the site marks the check as partial. The next check at least 15 minutes later retries once for that collection slot. This consumes the retry even if both sources fail. An initial failure of both sources leaves the slot open. A manual check before the first slot cannot trigger an early automated scan. Intake and promotion stop at 18:00 on election day.

Weekly verified digests and manual collection receipts go to a separate [public audit branch](https://github.com/birminghammax/nsw-votes-2027/commits/codex/forecast-receipts/). This keeps a public history without committing evidence or allowing the forecast job to write code. It also addresses GitHub’s 60-day inactivity rule. Check the Actions job summary for the digest, date and survey count. Warnings report partial access or quarantines. An all-source failure, invalid publication, lost credentials or failed verification fails the job. No additional email service is configured.

The workflow’s Run workflow action on main performs a genuine immediate check. It first recovers an interrupted publication. Select **Replay the current release without collecting or publishing** for a read-only reconstruction from the encrypted ledger. Routine polling needs no operator action. Review the [source register](automatic-sources.md) before changing an adapter.

The independent [Cloudflare health endpoint](https://nsw-votes-releases.maxfbirmingham.workers.dev/health.json) compares the last confirmed check against the same 86 Sydney slots. The Durable Object alarm checks every 15 minutes until election close. A pending release temporarily brings that alarm forward to protect its five-minute rollback deadline. The endpoint reports HTTP 503 if collection is 90 minutes overdue, the alarm is more than 35 minutes late or no verified forecast exists. This monitor can log an overdue collection during a GitHub outage. Only GitHub runs intake.

After each successful production run, the runner reads the monitor independently. If the alarm is delayed, the runner sends a single signed request to `/monitor` with the current revision and verifies the heartbeat. Persistent errors fail the check while preserving the confirmed forecast. Alarm recovery never changes survey dates. Replaying a release performs no repairs or writes.

### Primary scheduler checks

The workflow name includes the trigger and the cron expression for each scheduled event. On Saturday 19 December, the 04:37 Sydney health check had not appeared in GitHub’s event history by 06:32 AEDT. The workflow was active on the default branch. Two temporary cron entries test delivery at 06:11, 06:23 and 06:41 Sydney via UTC and 06:17, 06:29 and 06:47 via Australia/Sydney. Neither path had produced a recorded event at that inspection. No survey is due at those times. Remove both commissioning entries and restore the all-Sydney test once delivery has been checked. Keep all eight regular schedules.

### First Monday watch

The [hosted watcher](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50368727786) is a one-time check of the 21 December 2026 collection. Its GitHub environment wait expires at 03:58:15 AEDT. The existing [collection timer](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50347190767) expires at 04:00:24. The two jobs have independent timers and both depend on GitHub Actions. Queue time is additional. No local process is required for either job.

The [readiness run](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50368631820) tested the read-only checks against the existing release. The [Monday verification](../engine/continuous/first_publication.py) additionally requires a confirmed check during the new slot, complete source access and a next slot of 28 December at 04:00. It compares the confirmed service response to the website, snapshot hash, 72 settings, 93 districts, draw count, homepage, Scenario Explorer, public receipt and successful workflow run. A quiet scan must advance the confirmed check time. It keeps the earlier forecast date.

If verification is still incomplete after ten minutes and the production workflow is idle, an isolated job can request one due-only recovery. It cannot access the signing key. An active job has priority. The watcher checks for up to 25 minutes initially and up to 75 more minutes during recovery. A persistent problem fails the watch. Check the job summary and production logs before intervening. A failed watch does not withdraw a confirmed release or disable later collection.

To confirm the primary scheduler, use [runs filtered to scheduled events](https://github.com/birminghammax/nsw-votes-2027/actions/workflows/pipeline.yml?query=event%3Aschedule) on main. Check the trigger and the forecast job result separately. When the timer wins the race, the scheduled run should verify the same release without collecting a second time. Weekly receipt eligibility follows the confirmed Sydney slot even when a late check recovers it. An identical receipt from a successful run retains the original run link.

### Production verification on 19 December 2026

The [deployed update](https://github.com/birminghammax/nsw-votes-2027/commit/446e85d6fd4f4dbdb2308883b1e4b7ef4418979c) passed a [hosted scan](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50350474975) at 04:32 AEDT. DemosAU and Australian Election Tracker returned eight repeat reports in total, with no new, revised or quarantined records. The [public receipt](https://github.com/birminghammax/nsw-votes-2027/blob/6baa97eca9013d63ec028389ae69696cad2a67d5/verified.json) shows the new check time and the unchanged 03:41 forecast time. The [one-minute timer](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50350515142) triggered a [due-only run](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50350773827) at 04:34. It verified the live release and found the original Monday timer still waiting.

The [read-only replay](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50350836282) matched all 56 matrices and 1,540 paired comparison vectors. The largest continuous difference was below 8 × 10⁻¹⁶. The public bytes matched the published hash. Hosted browser checks covered the current and archived versions, 93 districts, 72 settings, touch navigation, release dates and both homepage examples. The [offline campaign test](../engine/tests/test_continuous_qa.py) exercises all 86 slots with simulated survey revisions and outages.

## Data and isolation

1. [Intake](../engine/auto_poll/) requests anonymous HTTPS feeds subject to robots rules, bounded sizes, per-host pacing and backoff. It restricts links, pollsters, chamber, scope, populations, methods, dates and decided-voter totals. A report, interview sample and revision have separate identities. An outlet copy counts once. Conflicting waves stay in the encrypted review list. A newer correction for the same identified sample replaces the original with its weighting date preserved. Explicit exclusions of known tracker releases can withdraw them. A missing record alone cannot. Release URLs, reported and publication dates, hashes and methodological fields stay in the ledger.
2. [Signed requests](../engine/continuous/transport.py) carry a short-lived Ed25519 signature covering path, method, time and body hash. Private revisions are compressed and encrypted with AES-GCM using a separate derived key, a fresh nonce and authenticated revision number. The SQLite-backed Durable Object stores immutable encrypted checkpoints. Each write requires the current revision. Only the private runner holds the key. The forecast service has the corresponding **public** verification key.
3. A new eligible wave, correction or withdrawal triggers [Path A](../engine/auto_model/). The cohort uses up to 120 days of report dates with a 30-day half-life. A quiet scan leaves all forecast bytes, dates and the fitted cohort intact. A release records the source cutoff, poll sources, five weighted means and actual generation time. Publication dates can differ from model report dates. The 18 December candidate assumptions, prior, optional preferential counts and substitution rules remain fixed. Candidate scenarios remain conditional after the ballot draw.
4. The runner validates 72 settings with 50,000 simulations each, 93 winners per draw, statewide constraints, entry masks, comparisons and outcomes. The [release service](../frontend/continuous/service.mjs) independently enforces the [closed aggregate contract](path-a-contract.md), December district slots, geometry, dates, election count and version. It derives the homepage examples itself. All public snapshots are addressed by SHA-256. Dated explorer links resolve the corresponding verified version. The [shell](../frontend/continuous/site.mjs) isolates each request so a simultaneous archived link cannot change the current page.
5. Promotion is conditional on the last pointer and database revision. The runner checks the public URL, snapshot bytes and page markers before confirming. An exception restores the previous pointer and checks it again. A Durable Object alarm and read-time expiry withdraw an unconfirmed candidate after five minutes, including when the runner disappears. Accepted records survive both failed simulations and failed writes. A subsequent attempt resumes the pending work, or incorporates newer evidence in a later slot. Browser and downstream caches can retain copies.

## Recovery and verification

The two repository secrets are PATH_A_INPUTS, the base64 representation of the frozen compressed input, and PATH_A_KEY, the base64 Ed25519 seed. Neither is a Cloudflare account credential. Keep the local protected key backup and original research archive private. Replacing the seed requires re-encrypting the ledger and changing the service verification key together. The input export is generated once by `python -m auto_model.freeze` from the intact original private experiment. Its decompressed hash is pinned in code. The one-time [bootstrap](../engine/continuous/bootstrap.py) refuses to overwrite an existing release.

From the checkout root with the existing local dependencies, verify the site with these commands.

~~~powershell
.venv/Scripts/python -B -m pytest engine -q
npm.cmd --prefix db test
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
Set-Location frontend
node continuous/rehearse.mjs
node continuous/check.mjs --hosted
~~~

The rehearsal uses an ephemeral key, Miniflare and the local December aggregate. Its simulated updates cannot reach a remote service. The hosted browser check validates the current digest, 72 settings, archived URLs, summaries, source credits, changes, dates, mobile navigation, district map, historical records and access denials. It is read-only. Forecast receipts bind the cohort, cutoff, code digest, numeric input digest, software versions and outputs. Use [replay](../engine/continuous/replay.py) to reconstruct a release from the encrypted ledger using the corresponding code. Matrix counts, intervals, outcomes and all 1,540 paired vectors must agree exactly. Different processors may round continuous shares differently. The read-only replay bounds those differences at 10⁻¹². Each published file must always match its own SHA-256 exactly.

For a code release, use the local TEMP and TMP preparation in [deployment](deployment.md), then run the following from frontend. A routine poll release does none of these build steps.

~~~powershell
npm.cmd run workers:build
npm.cmd run staging:restore
node continuous/prepare.mjs
node node_modules/wrangler/bin/wrangler.js deploy --dry-run -c wrangler.live.jsonc
~~~

The preparation checks the historical shell, geometry and pinned December fallback. Use `continuous/wrangler.jsonc` only for changes to the release service. Use `wrangler.live.jsonc` for the website. Test them together using Wrangler local mode and an isolated database before deployment. The server bundle and static fallback do not include research files. If the data service becomes unreachable, the shell explicitly labels the December fallback. Recover a broken website code deployment using the last known healthy Cloudflare version. The pre-automation December version is `c3cd54fe-5311-4210-9304-ff571d0f5274`. Restoring it disconnects live display until the live shell is restored. It leaves the separate database intact.

The $0 operating target uses [standard public GitHub runners](https://docs.github.com/en/billing/concepts/product-billing/github-actions) and [Workers Free SQLite Durable Objects](https://developers.cloudflare.com/durable-objects/platform/pricing/). No paid capacity or third-party delivery service was activated. Check free quotas if traffic grows. Quota exhaustion can interrupt service.

# NSW Votes 2027 | Path A runbook

**19 December 2026, Sydney. Local review only.** Keep the historical site online unchanged. The dated study has no live intake and carries no forecast approval. Use this Windows checkout, existing Node 26 installation and original Python environment. Never load admin, database or cloud credentials.

## Open and verify

From the checkout root, start the real explorer with `npm.cmd --prefix frontend run preview:scenarios`. Open the printed private URL in a local browser. It sets a tab-only key and replaces itself with /scenarios. Do not distribute the link, private screenshots or payload. Refresh and history work in that tab. Reopen the original URL for a new session. Stop with Ctrl+C. If any check fails, stop using the data and restore the verified files. Do not change pins.

Run `npm.cmd --prefix frontend run check:scenarios` to check the prepared candidate, research records, regression fingerprint, pair mappings, bundle markers, browser and rollback. Evidence and screenshots stay in ignored `.local-data/path-a/`. Open `desktop.png`, `mobile.png`, `sydney.png` and `zoom.png`. Run `npm.cmd --prefix frontend run preview:fixture` for a separate, bannered synthetic rehearsal. The legacy `preview:4b` dashboard and /simulator retain their separate calculations.

## Reproduce locally

1. Run `.venv/Scripts/python -B engine/path_a.py --verify` to check the receipt, source pins and freeze. Only for a full replay, omit `--verify`. Outputs are write-once or byte-compared. The [exporter](../engine/path_a.py) resolves the [decision](ballot-decision.md) archive by hash, verifies the matching report code and notes, runs both announcement removals and checks all 80 rows. It discards eight unreconciled controls. See the [contract](path-a-contract.md).
2. Rebuild only when needed. Use the [local deployment prerequisites](deployment.md#rehearse-the-historical-release) including TEMP and TMP, and set `WRANGLER_LOG_PATH` to the absolute ignored Path A directory. Keep Wrangler metrics and Next telemetry off. Run each command separately and stop at the first failure.

~~~powershell
npm.cmd --prefix frontend run workers:build
npm.cmd --prefix frontend run staging:restore
.venv/Scripts/python -B frontend/tests/results_archive.py
npm.cmd --prefix frontend run staging:check -- --browser
npm.cmd --prefix frontend run history:check
npm.cmd --prefix frontend run history:backup
# Supply the exact digest printed by history:backup
Push-Location frontend
node path-a/release.mjs <digest>
Pop-Location
npm.cmd --prefix frontend run scenarios:dry-run
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run check:scenarios
~~~

The verified local history bundle recorded in `site.txt` remains independent of later Next builds. The existing history entry does not set the explorer descriptor. The private server verifies the original archive, historical score table and aggregate digest before binding to loopback. Its Worker receives no study data. The dedicated GET endpoint requires the random key and enforces host, origin, fetch-site and no-store controls. The rehearsal uses a separate generated Worker with only synthetic, immutable hashed assets. Roll back locally by stopping the preview and running `npm.cmd --prefix frontend run history:recover -- <digest>` against the unmodified history bundle. The browser suite also reopens that shell and requires /scenarios to return 404. Production rollback would require separate authorisation and a verified previous version.

## Further checks and evidence

- `.venv/Scripts/python -B -m pytest engine -q -p no:cacheprovider -k 'not scheduled_preview_restore and not cache_layout_audit_and_review and not collection_simulation_atomic_publication_and_rollback and not run_once_and_failure_alert'` passed 277 tests. Four tests that call the forecast publisher directly or through the runner were excluded. No publisher invoked. `.venv/Scripts/python -B -m pip check`, `npm.cmd --prefix db test` (3), `npm.cmd --prefix frontend test` (32), and `git diff --check` passed.
- From frontend, `npm.cmd run` with each of `typecheck`, `check:browser`, `check:browser -- --demo`, `check:admin`, `check:4b` and `workers:check` passed. This covers both ordinary browser states, six admin sections, a queued disposable fixture request, four legacy dashboard scenarios and a controlled 503 without the required DB. Both historical Worker configurations passed 19 sections, 93 profiles, empty polling and forecast APIs, denied draws, scenario isolation and admin challenges. The 2023 CSV matched all 562 candidates and 4,701,930 formal votes. `node path-a/clean.mjs` passed a separate production Webpack build without the archive or geometry. Windows junction creation and the local Wrangler dev harness required expanded sandbox permissions. No external services were activated.
- Chrome/Playwright covered 320, 360, 768 and 1280 CSS pixels, keyboard focus, reduced motion, actual 200% zoom in an isolated profile, selection, rapid changes, stale URLs, map failure, unavailable and corrupt data, retry, privacy and caching. Axe checked tagged WCAG A/AA rules at 360 and 1280. No violations found in tested states. No human assistive technology session for this release. Existing Narrator evidence concerns the older historical site only. Require physical keyboard, screen-reader and mobile review before public approval.

## Release gate

Keep the [rights register](path-a-rights.md) open. Hold public historical evaluation separately for earlier evidence reuse and editorial review. Hold public scenarios, live polling and any headline forecast. The [release builder](../frontend/path-a/release.mjs) accepts public bytes only against the exact reviewed hash and a separately pinned decision. Its approval set is empty. A future record needs decision `approve-public-scenarios`, version, payload SHA-256, history bundle ID, monthlyCost 0 and evidence entries for sourcePermissions, derivedOutputs, attribution, editorial, privacy, accessibility and workersFree. Each requires approved true, named reviewer, dated review and SHA-256 of the inspected evidence. Verify scope and expiry manually. Pin the reviewed JSON digest in a separate code review, retest that exact candidate and request separate deployment authorisation. No environment switch or local build is an approval.

On 19 December the [Workers limits](https://developers.cloudflare.com/workers/platform/limits/) listed 100,000 Free requests/day, 10 ms CPU per invocation, 128 MB memory and 25 MiB per asset. [Direct static asset requests](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) are free. Keep assets first. Budget roughly one dynamic request per page navigation and none for setting changes. The bannered rehearsal measured about 1.6 MiB compressed for the Worker. Local timings do not measure hosted CPU. Reconfirm account plan, shared headroom, zero spend, startup and CPU before approval. Do not enable database reads, paid overages or jobs.

## Before and after the draw

Keep each permitted update in a new dated private directory. Review original source rights, question, chamber, fieldwork, first release and timezone, duplicate waves, corrections, weighting and announcement status. Preserve the source hashes and decision trail. Freeze each input set, code version, seed and comparison before running it. Never edit December evidence or silently replace a version. Keep speculative returns separate from confirmed intentions. Follow the [offline intake rules](private-intake.md). The synthetic adapter confers no live collection rights.

The [Commission timetable](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) checked on 19 December 2026 scheduled close of nominations for noon on 24 February and candidate announcements and ballot draws for 10 am on 25 February 2027, Sydney time. Recheck the actual release. A date alone changes nothing.

1. After official release, independently verify all 93 Assembly districts, affiliation mappings, dual Coalition contests, names, withdrawals, candidate order, source version and release timestamp. Archive the reviewed original and checksum. Make a new `.local-data/path-a/handover/<vintage>/` with a byte-identical copy of the sealed Pass 4b pre-nomination file. Leave the original untouched.
2. Use [handover](../engine/path_a_handover.py) only after manual verification. Supply the folder, raw ordered district-to-candidate-to-affiliation JSON bytes, review record (source, released with offset, field SHA-256, reviewer, verified), and aware cutoff. First call with adopt false. Inspect and preserve the write-once nomination scores against historical recruitment, persistence and universal entry. Only then call with adopt true using the identical approved bytes. The helper checks ordering as well as the frozen model’s canonical field hash. Fixture tests include early, incomplete approval, changed order and missing score failures. No real nominations or results were accessed.
3. Rebuild priors and NSW OPV arrays under the verified field. Retest statewide constraints, absent parties and transfer destinations, zero support, missing recipients, exhaustion, dual fields, ties, invariances, paired totals and substitution sensitivity. Check changed ballot feasibility before adapting the all-party experiment. Freeze matched Passes 2, 3 and 4b and full Pass 4 before opening any outcomes. Keep unseen by-elections separate by major participation. Apply all [unchanged gates](pass4-protocol.md), retire scored holdouts and retain the old explorer as a dated snapshot. No automatic promotion.

For new research ask the same respondents a statewide question followed by a hypothetical local ballot omitting One Nation. Preserve the neutral wording from the study brief.

> Suppose the candidates shown below were the only candidates standing in your district at the NSW Legislative Assembly election. Which candidate, if any, would you give your first preference to?

Randomise the remaining candidates with affiliations. Include “I would not give any of these candidates a first preference”, “Undecided” and “Prefer not to answer”. Retain routing, district coverage, weights, sample sizes and non-response. Later transfers cannot supply this split.

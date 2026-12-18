# NSW Votes 2027 | Path A runbook

## Live polling updates

The [continuous release process](continuous.md) supersedes the per-snapshot decisions and disabled collection instructions below for validated polling updates. The calibration, pre-nomination candidate assumptions and original snapshot remain fixed. Retain these older release records for recovery.

## Public forecast beta archive

**19 December 2026, Sydney.** The [2027 NSW election forecast](https://nsw-votes-2027.maxfbirmingham.workers.dev/) and [Scenario Explorer](https://nsw-votes-2027.maxfbirmingham.workers.dev/scenarios) run on Worker version `c3cd54fe-5311-4210-9304-ff571d0f5274`. The publisher requested this mobile navigation fix after the initial beta release. The update uses base shell `9c87620bc1d517f8a01279117ae44696f75535a4201c4337bf46ccca52fe0b34` and preserves the forecast snapshot and service settings.

The original beta launched with a sitewide work-in-progress notice and further attribution to follow. The original decision superseded the earlier HOLD for that release. The original evidence and the seven-area process below remain on file. Neither decision records additional third-party permissions, independent model validation or human accessibility review.

The 18 December snapshot supplies all 72 settings. The homepage compares the proportional and Coalition-first examples using the same data as the explorer. No weighting over settings was estimated. Simulations, including downloadable aggregate values and paired differences, are public. The live polling and database forecast APIs stay empty. Credentials, private preview links, source records, raw draws and holdouts stay private. The site credits current sources and links to corrections. Complete the outstanding [reuse and attribution review](path-a-rights.md) and recheck [electoral material guidance](https://elections.nsw.gov.au/political-participants/electoral-material) before the [scheduled regulated period](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election).

Each decision is pinned separately by digest in `frontend/path-a/release.mjs` and binds the exact shell, payload, scope and target. A new build or changed data requires its own decision. To verify the current package from the repository root in PowerShell, use the saved launch directory and the installed local dependencies.

~~~powershell
$decision = '../.local-data/launch/mobile-nav-20261219/decision.json'
$manifest = 'eb744dbdccff1c84afbbb9649cfdb25e37a3f0dd2299c0865f75afd29a702eef'
npm.cmd --prefix frontend run scenarios:package -- $decision $manifest
npm.cmd --prefix frontend run scenarios:public-test -- $decision $manifest
npm.cmd --prefix frontend run scenarios:public-test -- $decision $manifest --hosted
~~~

The previous Worker `e5cf3e86-11d2-49ab-bc5f-8e290f9693f8` restores the initial forecast beta, including the original mobile menu. Its decision is `../.local-data/launch/forecast-beta-20261219/decision.json`, manifest digest `fbcb957236962aa3827b88a3b607af8f39d96c799849d7cf3a81548af832bd80` and base shell `33e8721419997da597860611f46ed6c8b17a857c326179525d158b3bb84b3e20`.

Returning to historical results only requires the earlier Worker `0d3eceef-e789-4265-b77b-5abbdd648ef1` and recovery bundle `34faa0ab36993789412191a24d482a7ffabbe81449e414c2383e3ffb08cfa768`. See step 5 of the release gate for forecast withdrawal. The snapshot advertises a five-minute cache lifetime. Anyone who saved a copy can retain it.

The following sections describe local rehearsal and the full review workflow. Use this Windows checkout, existing Node 26 installation and original Python environment. Keep builds and local reviews free of admin, database and cloud credentials.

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

**Historical procedure for the original static package.** The [live release checks](continuous.md) now govern routine data updates. The manual steps below remain for reproducing the original launch only.

For a full review, keep the [rights register](path-a-rights.md) open. The historical validation page retains its original benchmarks. Keep the separate research scores, live polling and automatic forecast publisher off. The [guard](../frontend/path-a/release.mjs) has no full-review digest. Preserve the original HOLD as evidence. Keep each review in a fresh ignored launch folder. Set `SCENARIO_EVIDENCE_DIR` to its absolute path for screenshots and the synthetic manifest. Match `site.txt` to the corresponding candidate receipt before using the walkthrough. The standalone encrypted beta cannot establish integrated accessibility. Never put review URLs in logs.

1. Reuse the verified recovery bundle for the unchanged site. Rerun affected checks after changes and refresh expired observations. Compare the current payload, geometry, source and build hashes to the private receipts. If the study changes, freeze a new reproducible version and repeat review. Keep production on history. For synthetic checks from frontend use `node path-a/public-surface.mjs <site> <fixture-manifest-path>` after the fixture dry run. This checks the labelled fixture on loopback including intercepted canonical URLs. The local real-data server supplies the private request adapter only to loopback HTML.
2. Require seven dated decisions covering sourcePermissions, derivedOutputs, attribution, editorial, privacy, accessibility and workersFree. Only after genuine approval create a separate record with decision `approve-public-scenarios`, version, payload SHA-256, site (history bundle ID), monthlyCost 0 and evidence keyed by those names. Each entry needs approved true, reviewer, scope, reviewedAt and expiresAt (ISO timestamps with seconds and offset), and documentHash (SHA-256 of the exact file bytes). Beside the record keep one UTF-8 JSON file per area named `<area>.json`. Include area, version, payload, site, findings, the same approval, reviewer, dates and scope, plus the supporting evidence and hashes. Independently verify the findings, authority, expiry and every referenced document. Separately review and pin only the lowercase SHA-256 of UTF-8 `JSON.stringify(JSON.parse(recordText))` in approvedDecisions. Do not sort the keys. Never pin a HOLD, test or unsigned substitute.
3. From frontend run `npm.cmd run scenarios:package -- <decision-path>`. This offline command invokes candidate with the verified bytes and decision. It writes a dedicated no-bundle Worker, assets, scenarios.jsonc and a manifest outside the served tree. It checks the dry-run script and all bytes. Keep the manifest SHA-256 separately. Run `npm.cmd run scenarios:public-test -- <decision-path> <manifest-sha256>` locally. Check the exact Worker size, startup, response credits, public metadata, canonical copying and stale state. Rehearse recovery separately with the verified **live** historical bundle. A passing fixture never clears these steps.
4. Verify target, live script and assets, version traffic, plan, shared quota, CPU, bindings and settings. Present the seven approvals, manifest, evidence, test results and prior version. Obtain explicit deployment and emergency rollback authority separately for this exact release. Immediately before upload repeat the drift checks and `npm.cmd run scenarios:package -- <decision-path> <manifest-sha256>` for read-only verification. Any mismatch stops release. Only with authority, from frontend use the installed Wrangler with `deploy --no-bundle -c <verified-package>/scenarios.jsonc`. Keep the package intact. Do not rebuild, substitute a fixture, use the history or database configuration, enable preview URLs, add bindings or activate billing.
5. Confirm the new production version receives 100% and compare the hosted script digest with the manifest. Immediately run `npm.cmd run scenarios:public-test -- <decision-path> <manifest-sha256> --hosted` in frontend. Check errors, CPU, quota, credits and corrections. On a hash mismatch, exposure, core failure, history outage or material cost risk, use the separately authorised [Cloudflare rollback](https://developers.cloudflare.com/workers/versions-and-deployments/rollbacks/) with `wrangler rollback <prior-version-id> -c wrangler.history.jsonc` from frontend. Verify 100% prior traffic, Worker and asset hashes, `npm.cmd run history:hosted`, and denial of the actual withdrawn snapshot URL from a fresh session. Escalate failed restoration immediately as INCIDENT with observed state. This restores the prior version and its assets as deployment propagates. It cannot recall copies. Record residual access and retire links. Correct through a new version, review and manifest.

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

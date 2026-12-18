# Automatic Path A forecasts | 19 December 2026 Sydney

The [live site](https://nsw-votes-2027.maxfbirmingham.workers.dev/) now reads [verified releases](https://nsw-votes-2027.maxfbirmingham.workers.dev/forecast.json) from a separate SQLite-backed Worker. The [operating guide](docs/continuous.md) supersedes the older launch gates and disabled-job instructions for data updates. Current Worker versions at 03:48 AEDT were `9fc80069-3279-4974-bc48-5ff026db9b59` for the website and `3f85f95e-c885-4240-9a40-5cc49518dcbb` for releases, each with 100% traffic and zero reported invocation errors since site deployment. At 04:03 the release service moved to `970a3913-dbf9-40a1-a342-dddc0e4c0138` to add an [independent Cloudflare monitor](https://nsw-votes-releases.maxfbirmingham.workers.dev/health.json). Its first alarm verified the next Monday collection slot without changing the site or forecast dates.

The [initial hosted forecast job](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50340512468/job/155291566368) added two missing Resolve surveys from September and November via [Australian Election Tracker](https://electiontracker.au/data/nsw2027/polls.json), reran all 72 settings and verified publication. Direct DemosAU access temporarily failed at the robots check. The subsequent public audit job received HTTP 403. After identifying the project audit client, a [second complete run](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50341117628) reached both sources, linked eight repeat reports and [recorded the same digest](https://github.com/birminghammax/nsw-votes-2027/blob/c7f8a78c77a7507b61bf237510056eaf6e8a0f18/verified.json). Checking at 03:43 left the 03:41 update date intact. The seven surveys include Roy Morgan’s 11 December release, weighted from the original study’s 15 December report. Candidate assumptions remain as at 18 December.

The first automatic aggregate `20261219-d6437c91d1b11021` has SHA-256 `ddffb487c99a106570bfa3d05fb37a28dd3b04ffe2431efd29e1e8bc47c34290`. Independent Windows replay from the encrypted ledger matched every matrix, seat and outcome count and all 1,540 paired vectors. The largest floating-point difference from the Linux run was 1.45 × 10⁻¹⁵ or less. Independent browser verification covered both homepage examples, attribution, responsive navigation, historical and current comparisons, disclosures and privacy. All 62 deployed assets matched local bytes and all 93 electorate pages linked to the live version. Interrupted confirmation and a simulated page failure both restored the previous release in a separate local Worker database. The experimental disclaimer remains in place. No billing changes.

The [clean runner replay](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50342121415) independently decrypted the cohort and reconstructed every simulation summary without changing the publication or survey check time. All 348 engine, 44 frontend and three database tests passed. The separate Miniflare rehearsal rejected unsigned, stale, conflicting and malformed releases, restored the previous pointer, denied the withdrawn asset and preserved the update date through a quiet check.

At 04:15 the primary GitHub cron was enabled but had yet to deliver its launch-day preflight. A [hosted wait timer](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50346728785) successfully started a [production run under the GitHub Actions bot](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50347001291). The runner verified the live release at 04:14 without advancing either date. GitHub confirmed the [first collection timer](https://github.com/birminghammax/nsw-votes-2027/actions/runs/50347190767) was waiting from 04:15:24 on 19 December for 2,865 minutes until 04:00:24 AEDT on Monday 21 December. The planned collection time is 04:00. Both triggers check the same persisted Sydney slot. The temporary launch probes were removed.

# Archive of the initial forecast beta | 19 December 2026 Sydney

The [forecast](https://nsw-votes-2027.maxfbirmingham.workers.dev/) and [Scenario Explorer](https://nsw-votes-2027.maxfbirmingham.workers.dev/scenarios) are live. Cloudflare confirmed version `c3cd54fe-5311-4210-9304-ff571d0f5274` serves 100% of traffic. The mobile menu now stays open through a link tap even if the summary loses focus. The hosted Chrome touch test navigated from Overview to the 2023 map, then to 2023 margins and back to Overview. The deployed script, bindings, 61 public assets, 20 sections and 93 profiles passed verification.

The publisher requested an immediate beta with a visible work-in-progress notice and further attribution to follow. The [release record](docs/path-a.md#public-forecast-beta-archive) documents the initial launch, mobile update and recovery versions. All earlier records below are historical.

The homepage compares two conditional forecasts from the verified 18 December snapshot. The explorer covers all 93 districts and 72 settings with 50,000 simulations each. The assumptions have no estimated probabilities. Live polling, database publishing, collection jobs, raw draws and the private beta remain separate. No billing changes.

The first hosted check saw the previous build ID during propagation. A fresh check verified the Worker, MapLibre licence, 61 served assets, 20 sections, all 93 district profiles, public sharing, source credits, access controls and the forecast. Desktop and mobile homepage screenshots matched the local package byte for byte. All 5,184 ordered scenario comparisons, 39 frontend tests, three database tests, 277 applicable engine tests, type checks, browser and automated accessibility checks passed. Four tests involving the separate forecast publisher were excluded. The recovery rehearsal passed.

At 02:26 Sydney time Cloudflare reported zero production errors for 430 requests so far that UTC day. CPU time at the 90th percentile was about 16 ms. Monitor capacity. The current login cannot read the subscription. Further attribution, third-party reuse review, model validation and physical-device testing remain open.

# Path A private editorial review

The [nine-member audit](docs/path-a-independent-audit.md) flags sitting independents whose personal results are missing. Barwon and Pittwater remain unmatched under both settings. The explorer now shows total Coalition replacement shares, three examples, rounded figures, sticky desktop controls and separate redistribution and copyright dates. The archived study and frozen calibration are unchanged.

Local checks passed for the export, 35 frontend tests, TypeScript, 5,184 comparisons, browser interactions, accessibility, 200% zoom, screen and print colours, private access and historical rollback. No hosted changes. Keep the missing candidate histories visible until a separate candidate study addresses them.

# Path A.1 local checkpoint

The existing export and freeze passed verification. All four scenario tests, 5,184 paired comparisons and the bundle checks passed. Personal review is pending. Production remains historical.

Private results remain in local working copies. For replay on a fresh checkout, restore the three marked percentages in engine/ballot/report.py from the matching sentences in the private decision report.md (polling mean, normalised share and R1 result, in order). Preserve mixed line endings and verify SHA-256 d4956e2cc361977c940e09f5b25a5a4508df48eb44a5f058578a500a0ad7d00f before use. Keep the original .local-data tree and Python environment.

# Path A private scenario explorer | 19 December 2026

**Ready for local review. Production remains historical.** Run `npm.cmd --prefix frontend run preview:scenarios` from the project root. Verify with `npm.cmd --prefix frontend run check:scenarios`. The [runbook](docs/path-a.md), [aggregate contract](docs/path-a-contract.md) and [rights review](docs/path-a-rights.md) cover the 18 December study, browser checks, release gates and February handover. Private screenshots and receipts stay under ignored `.local-data/path-a/`.

Two deterministic replays matched all 80 archived settings. The explorer offers 72 reconciled configurations, 56 distinct winning-bloc matrices and arbitrary paired comparisons. The private dashboard and illustrative final-pair simulator remain separate. The history-only entry rejects scenario requests. A synthetic release candidate and rollback passed local tests. No approved public snapshot exists.

Passed 277 applicable engine tests, three database and 32 frontend tests. Four publisher-dependent tests were excluded by scope. Type checking, normal and isolated builds, browser, admin, historical and Worker rehearsals, Chrome zoom, automated accessibility and the original inventory checks passed. Human assistive technology review of this experience and hosted free-tier performance verification remain outstanding.

Hold new public historical evaluation and scenarios pending separate rights, editorial, accessibility and budget review. Keep live polling disabled. The research model still misses three historical targets and lacks prospective validation. The frozen model, nominations and future results remain protected. No deployment, remote writes, jobs, paid activity or forecast publication.

# Private ballot comparison | 18 December 2026 snapshot

**Private experiment complete. Model promotion and public release remain withheld.** The [locked comparison](docs/ballot-protocol.md) separated candidate recognition, statewide balancing and alternative first choices. All eight forward controls matched their archived signatures and government summaries. Repeated runs agreed byte for byte. Both announcement removals preserved numerical inputs. The [runbook](docs/ballot-decision.md) documents the one-command replay, tests, evidence requirements and private outputs. The source review found no direct evidence of first choices when a party is absent. Survey reuse, independent nomination checks and prospective validation remain open.

Passed 272 engine tests, dependency and whitespace checks, and the original freeze and inventory verification. No forecast data added to the frontend or Git. No hosted changes, live ingestion, public release or charges.

# Private forecast readiness | 18 December 2026

**Historical site unchanged. Forecast publication and model promotion withheld.** The [locked experiment](docs/readiness-protocol.md) reproduced all 12 frozen Pass 4b prediction signatures. The [results](docs/forecast-readiness.md) show 331/372 correct on the primary seed. Combined Brier improved from .166971 to .166418, still above .165000. Unselected Brier of .147385 narrowly passed on 4713 and missed on both repeats. The 95% intervals still covered only 20/22 totals. The 2011 and 2023 independent misses remain. Two fully exposed One Nation repeats support very limited inference. New-seat error rose. Both announcement tests and all paired allocation checks passed.

Run `.venv/Scripts/python -B engine/private_update.py` for the complete [offline polling rehearsal](docs/readiness-runbook.md). Four synthetic snapshots including an additional file scan replayed exactly. Duplicate, correction, quarantine, forced rollback and private storage checks passed. [DemosAU permissions](docs/private-intake.md) remain unresolved. No live sources, hosted jobs, remote writes, deployment, publication, billing or messages. Prospective nominations and results remain sealed. Score entry before adopting the official ballot.

Passed 266 engine, three database and 28 frontend tests, dependency checks, local build, TypeScript, browser checks with empty and synthetic data, admin checks, whitespace and the original 25-file freeze plus inventory. Outputs stay under Git-ignored `.local-data/readiness/`.

# Historical site live | 18 December 2026

[Production](https://nsw-votes-2027.maxfbirmingham.workers.dev) deployed with `wrangler.history.jsonc` as Worker version `0d3eceef-e789-4265-b77b-5abbdd648ef1`. The final dry-run hash matched the Windows-tested build. The saved recovery bundle is `34faa0ab36993789412191a24d482a7ffabbe81449e414c2383e3ffb08cfa768`. This first production deployment has no earlier production version to restore.

Windows Narrator 10.0.26100.10075 with Chrome 159.0.8154.110 passed the local PC check. Spoken output covered the skip link, main landmark, first heading, Albury match and link, Justin Clancy, 16.33 percentage points, candidate table, map text list and corrections email. The 200% zoom check covered visible focus, keyboard navigation to the map, profile selection and return. Zoom was restored and Narrator stopped. NVDA and Apple VoiceOver remain untested. This is not WCAG certification.

After deployment, the hosted checks passed 19 sections, 93 profiles, historical API and map checks, no forecast, no draw and authentication challenges for the admin routes. The production overview matched the saved snapshot with its corrected source URL. The public corrections link was present. After a transient fetch failure all 54 assets matched byte for byte on retry. No forecast, database credentials, automatic collection or email pipeline was deployed.

# Background research and recovery checks

[Research results](docs/research-checks.md) cover the regional One Nation benchmark, independent winners, three-seed historical calibration and two DemosAU source checks. No forecast changes or polling automation. The historical [local recovery rehearsal](docs/deployment.md#recover-a-historical-build-locally) passed on bundle `34faa0ab36993789412191a24d482a7ffabbe81449e414c2383e3ffb08cfa768` with 54 public assets, 19 sections and 93 profiles. No hosted changes. Physical screen-reader testing remains paused.

# Private One Nation geography check

The [district audit](docs/one-nation-geography.md) reproduced the 2019 and 2023 Pass 4b prediction signatures. In six same-name repeat contests, the prior local result had a mean absolute error of 1.38 percentage points, compared with 3.03 for the frozen model. The sample is small and boundaries changed. Two new diagnostic tests passed. No forecast, screen-reader session or deployment was started.

# Historical accessibility rehearsal and private availability experiment

The updated historical production dry run passed the archive comparison, 19 sections and 93 district pages. The new Worker script SHA-256 is `8ff42e45486384b9ce6fff32791ba6f79e8dfa930477b75430884aa96176e655`. Keyboard navigation, accessibility tree and layout checks include a single search match, the Albury winner and margin, the map's text alternative and the corrections address. The Windows screen-reader session is deferred at the owner's request. No production deployment.

The [candidate availability experiment](docs/availability.md) reconciled all five statewide groups before simulating missing candidates. The test isolates an accounting issue. Replacement choices remain unresolved. All 226 engine tests passed. The experiment is separate from Pass 4b and the live pipeline.

# Historical release rehearsal archive | 18 December 2026

**Publication pending physical assistive technology checks.** The account owner confirmed Workers Free. Cloudflare analytics returned 252 requests and zero errors for the UTC day to the check. Only the staging Worker was present for this project. No new deployment. The production dry-run script SHA-256 was `ba8d812b0bc2dc69a5c7387ba94b02972884bfd910c86c87122c0870b6046e31`.

The [2023 archive](https://pastvtr.elections.nsw.gov.au/SG2301) links directly to the [Commission copyright notice](https://elections.nsw.gov.au/copyright). The build credits the Commission, links CC BY 4.0, identifies modifications and uses the stable results summary. Review covers Commission results and geometry only. The licence excludes personal information and third-party material. No blanket clearance for excluded material or future polling is implied. All 562 candidate rows and 4,701,930 formal votes matched the pinned conversion. The [production checklist](docs/deployment.md#historical-production-checklist) adds keyboard and accessibility tree checks across nine pages, including the text alternative to the map. Actual VoiceOver and NVDA checks remain open.

## Private forecast review

The private dashboard now requires the original Pass 4d manifest and baseline audit alongside the Pass 4b freeze. It checks outcome counts and exposes One Nation poll input, realised primary, candidate coverage and the fraction of infeasible draws. All four scenarios passed the dashboard test.

The [November DemosAU questionnaire, page 2](https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_November_2026_Methodology_Statement.pdf) lists One Nation in the statewide prompt. This cannot establish replacement preferences where no local candidate stands. Do not equate statewide polling with realised votes under limited entry. No model, thresholds, holdouts or published forecasts changed.

# Historical release rehearsal | 18 December 2026

The local historical Worker now opens on 2023 results, limits navigation to historical and reference sections, and displays a historical notice and an approved corrections link. The [rehearsal commands](docs/deployment.md#rehearse-the-historical-release) rebuilt the Worker and restored the pinned historical snapshot. The Cloudflare dry run passed. No release, pipeline activation or hosted configuration change was made.

Both the existing hosted staging site and local candidate passed 19 section pages, 93 district profiles, map and result reconciliation, empty forecast and polling checks, a missing draw and three unauthenticated admin checks. Local Chrome checks covered the overview, electorates, Albury, pendulum and About at four widths, with automated accessibility checks at 360 and 1280 pixels. All 223 engine, 3 database and 26 frontend tests passed, along with TypeScript and Python dependency checks.

Before public rollout confirm source reuse and attribution, physical device and assistive technology checks, and account limits. The [external verification register](docs/acceptance-testing.md#external-verification-register) remains open for live operation. Pass 4c explored candidate continuity only. Pass 4b still misses three development thresholds and needs prospective validation. No 2027 forecast is cleared for publication.

# Private local Pass 4b dashboard

Run `npm.cmd --prefix frontend run preview:4b` from the project root and open the private loopback URL printed for that session. Stop it with Ctrl+C. Requires the original ignored Pass 4b archive and display GeoJSON. The separate read-only server reuses the dashboard stylesheet and seat explorer. It builds in memory without Next.js routes, database access or publication. Keep the URL private.

All 25 freeze hashes matched. Four separate recruitment scenarios reconciled across 93 districts and 50,000 draws each. The historical scenario opens by default. Seat win rates use simulation counts. Tipping counts support ranking, but the archive lacks joint winner draws for conditional paths. Promotion remains withheld.

`npm.cmd --prefix frontend run check:4b` passed Chrome checks at 320, 360 and 1280 pixels, including scenario totals, district selection, the map, seat target, tipping, blocked writes and network isolation. All 14 frontend tests, TypeScript and whitespace checks passed. No deployment or hosted changes.

# Final private research candidate | Pass 4b | 18 December 2026

**Frozen for prospective research. Promotion withheld.** [Verification and freeze record](docs/calibration-v4b.md) confirms exact Stage C reproduction in all 372 contests with five retained parameters. The primary run called 331 correctly and recorded finite raw log loss .35143. Three [original gates](docs/pass4-protocol.md) still fail. Overall Brier was .166971, unselected Brier .148303 and 95% coverage 20/22. Both repeat seeds passed the stability test, though one raised the 95% interval score to 12.77. All four nomination scenarios passed both announcement checks. All 223 engine tests passed. The 2027 holdouts remain prospective. No retuning, forecast publication, deployment or charges. All 25 private archive files stay local and Git-ignored.

# Fourth private calibration pass | 18 December 2026

**Pass 4 completed and held back.** The [frozen protocol](docs/pass4-protocol.md) preceded implementation. The [4A–4E review](docs/calibration-v4.md) recorded 334/372 correct, finite native log loss .35679 and three failed gates. Brier was .16894 against .16500, the 272 unselected contests scored .14899 against Pass 2's .14742, and 95% coverage was 20/22 against 21/22. All 28 by-elections are development data. Dated runs called 4/7 with both majors and 11/12 with one absent. The Greens and Coalition invariance checks passed. All 219 engine tests passed. The 2027 nominations and general election remain prospective. Previous models and forecasts are unchanged. New runs are private, local and Git-ignored. No hosted changes or charges.

# Frozen Pass 3 audit | 18 December 2026

[Audit and by-election evaluation](docs/pass3-audit.md) reproduced 333/372 correct for Pass 3 against 323/372 for uniform swing. No direct use of target results was detected. Seven selected districts account for 99.2% of the Brier gain over Pass 2. In unused by-elections with dated polls, the frozen simulator called 2/3 with both majors and 10/10 with one absent. Removing Greens names changed no estimates. Port Stephens affected two regional scenarios. All 200 engine tests passed. Pass 4 remains paused. Model, forecasts and hosted settings are unchanged.

# Third private calibration pass | 18 December 2026

[Regional evidence and scenario review](docs/calibration-v3.md) covers 333/372 correct calls, Brier .1571 and 20/22 bloc totals inside the 95% intervals. Historical One Nation fields were small and all three 2019 Shooters victories remained missed. The partial 2027 register contains 74 party announcements and two reported independent declarations. Six conditional runs remain local. No publication or hosted changes. All 200 engine tests passed.

# Second private calibration pass | 18 December 2026

[Four replays and component comparison](docs/calibration-v2.md) gave 331/372 correct, Brier .1703 and 19/22 bloc totals inside 95% intervals. The adjusted years identified nine of 14 independent winners and seven of 12 minor-party winners. Reweighting alone gave one more correct call than the full model. All 195 engine tests passed. The 2027 scenario remains offline and excluded from Git. No deployment or paid usage.

# Private calibration review | 18 December 2026

[Four historical replays](docs/calibration.md) matched the original scores and both benchmarks. With 2011 as the starting point, the adjusted model improved 2015–2023 Brier from 0.223 to 0.202 and 95% coverage from 11/17 to 14/17. Correct calls fell from 243 to 242 of 279. Independent and minor-party misses remain unresolved. The private experimental 2027 simulation is separate from the original. No deployment or publication. All 190 engine tests passed.

# Cloudflare Free staging | 18 December 2026

[Historical staging site](https://nsw-votes-2027-staging.maxfbirmingham.workers.dev)
deployed as version `a39db60b-6574-4f09-bfe2-fe085f1f85da`. The staging
entry point embeds a public historical snapshot. No database or admin
credentials were uploaded. The map API uses the simplified display geometry.
The private 2027 forecast stays local. No automatic updates are enabled.

Hosted checks returned 200 on 19 navigation pages and 93 district profiles.
The overview contained no forecast, nowcast, average, reports or forecast
history. The forecast API returned null, the sampled draw returned 404,
and admin and backup requests returned 401.

To rebuild from frontend, run `npm run workers:build`, then in a separate
local session with the staging read role run `node prepare-staging.mjs`.
Use a clean deployment session without database credentials for
`npx wrangler deploy -c wrangler.staging.jsonc --dry-run` and the corresponding
staging deployment. Confirm Workers Free and repeat privacy checks each time.

# Candidate OPV replay | 18 December 2026

[Scores](docs/backtest-results.md) and [source audit](docs/opv-review.md) cover 2,168 reconstructed ballot records and 1,189 checked NSWEC exclusions. Earlier counts only informed later elections. The 2011 fold used 2007 Parliamentary data. Penrith 2011 and 19 conflicting distributions are excluded from transfer training. The historical fields are identity-only reconstructions from official records, without contemporaneously sealed snapshots.

The candidate model called 326/372 winners correctly. Its 95% intervals covered only 15/22 bloc totals. Report-date weights replace unavailable sample and fieldwork metadata. The 50,000-draw private forecast allows changing finalists, assumes One Nation contests all 93 districts and otherwise holds 2023 party fields. See .local-data/opv-review/forecast2027.json and districts2027.csv. Neither is approved for publication.

Verified exact replay, count conservation, all 93 winner matrices against the saved draw archive, 181 engine tests and Git exclusion. No hosted jobs, billing changes, deployment, remote database operations or paid requests.

# Local NSW polling review and historical benchmark | 18 December 2026

[Results](docs/backtest-results.md) and [evidence and replay](docs/pendulum-review.md) cover eight campaign observations and eight post-election waves. Wikimedia REST was excluded by robots and the public article triggered the challenge detector. Dated public reports supplied the private cohort. Coverage is selective and includes secondary sources. No automated reader or production review state changed.

The fixed-pair model scored 327 of 372 winning blocs against checked NSWEC returns. The 95% intervals covered nine of twelve bloc totals. Pre-election reconstruction avoids target returns in predictions but lacks contemporaneous sealed snapshots. The candidate-level OPV engine still needs reviewed candidate and transfer evidence.

The private 50,000-draw run is in `.local-data/nsw-review-2026-12-18.json`. Five recent polls inform statewide primaries. Only two DemosAU polls inform the seat swing. Fixed 2023 pairs preclude new One Nation finalists. Keep this exploratory output local. Raw files and the forecast remain ignored.

Passed 173 engine tests, 13 frontend tests, TypeScript, report parsing, deterministic forecast replay and whitespace checks. GitHub reported the pipeline manually disabled and activation flags off. No deployment, Neon write, paid service or billing change.

# Optional NSW polling intake · 18 December 2026

**Both readers remain off.** No deployment, billing change, Neon write, GitHub
Actions activation, live Gemini request or new published poll. GitHub reported
the pipeline manually disabled. [Setup and reuse guidance](docs/optional-intake.md)
includes the source permissions, free-tier safeguards and review steps.

- The Wikimedia reader extracts cited statewide Assembly rows, keeps original
  reference links, the page revision and CC BY-SA 4.0 attribution, and stages
  candidates for review. Unrecognised firms become leads. English Wikipedia's
  robots rules currently exclude the REST path. A separately configured public
  article reader also checks robots and requires a revision permalink.
- The optional google-genai reader requires ENABLE_LLM_EXTRACTION=true, a
  GEMINI_API_KEY, an unbilled-project attestation and approval of the exact
  document hash. Valid results enter PROVISIONAL even for approved firms.
  Google now routes gemini-2.5-flash to a replacement model. Confirm unpaid
  access and document sharing rights before activation.

Offline verification passed 171 engine tests including 13 new cases, 13
frontend tests and TypeScript. Mock HTTP and disposable PGlite covered
attribution, intake and review isolation. A separate mocked SDK request checked
inline PDF handling. Live extraction and provider quotas remain unverified.

## NSW pollster review · 18 December 2026

Two workers reviewed four sources. **One historical reader passed verification.
No current NSW Assembly poll was added.**

- [Resolve Strategic and Focaldata](docs/resolve-focaldata.md) — The opt-in
  `resolve-nsw-v1` reader extracted only Resolve's March 2023 column from
  the public comparison PDF in memory. The historical record remains
  PROVISIONAL and lacks a publication timestamp. No current Resolve disclosure
  or public Focaldata NSW Assembly release was identified.
- [Essential Research and Freshwater Strategy](docs/essential-freshwater.md) —
  Essential's access challenge and incomplete NSW evidence prevented verification.
  Freshwater's historical results are public but reuse is RESTRICTED.
  Neither source was enabled. YouGov and Roy Morgan remain skipped pending permission.

The full `.venv\Scripts\python -m pytest engine -q` run passed all 158 tests.
An additional synthetic Resolve replay in disposable PGlite retained one revision
and quarantined conflicting sample sizes. Dependency checks passed. Unsupported
parser names now raise a layout error before generic intake.

Raw local data remains excluded from Git. GitHub reported the pipeline workflow
manually disabled. No Neon writes, deployment, billing changes or paid services.

## Milestone 6 archive · 18 December 2026

**Deployment package ready for staging. Production sign-off remains open.** Both workers finished. The [exact 25-point acceptance checklist](docs/acceptance-testing.md) records 24 local passes and one external blocker. Item 24 requires an independently scheduled hosted run with the development computer off. No remote migration, deployment, live publication, email, paid service or billing change occurred.

The [installation guide](README.md), [deployment runbook](docs/deployment.md), [admin manual](docs/admin-manual.md) and [limitations](docs/limitations.md) cover configuration, verification, access and recovery. Apply migration 007 before using this release. The dashboard manages source configuration, manual intake, file uploads, quality decisions, duplicate exclusion, model overrides, private previews, publication and restoration, schedule and email controls, health, audit and logical backups. The private runner processes queued tasks on workflow dispatch and scheduled runs. Optional R2 mirroring remains disabled.

## Final verification

- Passed 101 Python tests, three database tests and six frontend tests, plus dependency, whitespace, production build and TypeScript checks. Synthetic evidence exercised CSV, XLSX and PDF intake, scheduled simulation, preview isolation, publication, restoration of all three products and automatic rollback.
- Chrome checked 21 public routes with empty and demonstration data, all 93 electorate profiles in both states, and all six administration sections. Layout checks passed at 320, 360, 768 and 1280 pixels. Automated axe checks passed at 360 and 1280. The authenticated console submitted a preview job and anonymous requests to the page, API and backup returned 401.
- OpenNext packaged the Worker using Webpack. Wrangler dry-run reported 1,574.41 KiB compressed and 91 asset files. Local emulation confirmed authentication enforcement and a controlled 503 without a configured database. The adapter's Node middleware support is experimental. Recheck the private manifest and cache compatibility step after upgrades.

## Release conditions

Review staging credentials and database grants, restrict the single HTTP Basic admin identity to HTTPS with external rate limiting, check free allowances, and verify hosted delivery and scheduling. Authorised source samples, reviewed model inputs, historical calibration, real geography and assistive technology checks remain outstanding. The tests establish behaviour on fixtures. They do not provide a real forecast or certify accessibility. See the external verification register in the acceptance report.

## Milestone 5 archive · 18 December 2026

Autonomous collection, scheduling and reporting are implemented locally. **Milestone 6 has not started.** No live data collection, real forecasts, remote database changes, email, deployment, scheduled runs or billing were activated.

The [pipeline guide](docs/pipeline.md) covers migration 006, source permissions and layouts, reviewed inputs, workflow settings, test coverage and operational limits. Three workers delivered eight primary adapters, media and official adapters, weekly Tavily discovery, verified reports, Resend notifications and the Sydney schedule. The shared collector and transaction coordinator integrate those components with the existing ingestion and simulation packages.

## Milestone 5 verification

Passed 98 Python tests, three database tests and three frontend tests. Dependency, package import and whitespace checks passed. Tests used disposable PGlite and mock HTTP. A synthetic approved release produced a polling average, nowcast and election-day forecast with 50,000 draws per simulation and 93 seats. A forced failure after the next average was written rolled back the entire new batch, preserving the prior publications and archive. The integrated report test read the committed synthetic batch and verified the weekly edition. Other tests covered conditional requests, PDF text, restrictions, layout changes, discovery limits, result staging and finalisation, Sydney daylight saving, duplicate claims, audit, report tampering and email controls.

~~~powershell
.venv\Scripts\python -m pip install -e './engine[test]'
.venv\Scripts\python -m pytest engine -q
npm.cmd --prefix db test
npm.cmd --prefix frontend test
.venv\Scripts\python -m pip check
git diff --check
~~~

## Remaining verification and evidence gaps

The supplied specifications omit the numbered acceptance definitions and literal discovery queries. The guide records the working coverage mapping for #1–#3, #7–#8 and #17–#23. Exact correspondence cannot be certified. The 20 search templates derive from the listed NSW polling topics and firms.

The source register and integrations remain disabled. Live layouts, permissions, hosted PostgreSQL, GitHub scheduling and external delivery remain untested. No real poll releases or reviewed seat inputs were supplied. The collector retains retrieval metadata and normalised records. Forecast archives use private PostgreSQL objects locally. R2 is not connected. Jobs delayed beyond the eligible hour are skipped. The missing historical evidence and calibration limitations below still apply.

## Milestone 4 archive · 18 December 2026

Frontend and Public API implemented locally. **Milestone 5 has not started.** No live forecasts, remote database changes, deployment, scheduled jobs, messages or billing.

The [frontend guide](docs/public-frontend.md) covers running the site, the API, migration 005 and verification commands. The Next.js server replaces the static shell to support read-only PostgreSQL queries. Without a configured database it uses an isolated in-memory PGlite instance with the migration seeds. The three workers delivered the 14 public modules, 93 electorate profiles and four transparency pages. The weekly archive displays existing publications only.

## Milestone 4 verification

- Production build, TypeScript, three frontend tests, three database tests and whitespace checks passed. The Windows sandbox blocked Turbopack junction creation, so the production build ran with expanded permissions.
- Chrome checked 21 representative routes at 320, 360, 768 and 1280 pixels with empty and demonstration databases. No page overflow or axe violations at the tested accessibility widths (360 and 1280). All 93 electorate URLs returned the correct headings. This is a basic automated check, not WCAG certification.
- Disposable fixtures exercised publication filtering, the persistent demo banner, polling chart selection, CSV download, ambiguous postcode search, conditional paths over 50,000 draws, nine scenario presets, URL replay and reset. Browser-only test polygons exercised the statewide map, two Sydney insets and ten layers. Fixed a chart hydration mismatch and MapLibre worker loading before the successful rerun.

## Remaining evidence and verification gaps

No verified polls, official results, current polygons, locality correspondence, reviewed candidates or forecasts have been loaded into the public site. Historical validation displays the four unscored years from Milestone 3. The ABS geography still requires correspondence. Conditional probabilities require published joint winners. The simulator illustrates a hypothetical Labor–Coalition final pair with a regional adjustment and does not estimate seat totals. Hosted PostgreSQL, real spatial data and assistive technology remain untested. No public corrections contact was supplied.

## Milestone 3 archive · 18 December 2026

The [statistical engine](docs/statistical-engine.md) is implemented locally in engine/model. It produces separate polling averages, nowcasts and election-day simulations with NSW OPV, conditional Road to 47 calculations, tipping frequencies and replay manifests. Milestone 4 has not started. No real forecast was generated, no services activated and no data published.

**Historical validation remains unscored.** The [backtest report](docs/backtest-results.md) records missing frozen inputs and official returns for 2011, 2015, 2019 and 2023. No verified polls, reviewed transfer matrices or historical Assembly returns are available locally. The aggregate model and its default parameters are uncalibrated. Reviewed snapshot preparation, including dated evidence and boundary correspondence, remains a manual dependency.

## Milestone 3 verification

The editable package installed with Python 3.15 and NumPy 2.5.5. All 41 Python tests and 3 database tests passed. Synthetic tests exercised all four years and both baselines, scoring, cut-offs, reproducibility, OPV, majority reconciliation, conditional paths and archive replay inputs. A local 50,000-draw run with 93 four-candidate seats took 1.36 seconds including the summary. GitHub Actions runtime has not been measured. Dependency and whitespace checks passed.

```powershell
.venv\Scripts\python -m pip install -e './engine[test]'
.venv\Scripts\python -m model.backtest
.venv\Scripts\python -m pytest engine -qs
npm.cmd --prefix db test
.venv\Scripts\python -m pip check
git diff --check
```

## Milestone 2 archive · 18 December 2026

Data Foundation & Validation is complete locally. Milestone 3 has not started. No hosting, billing, scheduled scraping or forecasting was activated.

## Current data and dependencies

- Migration 004 extends the 20 seeded organisations with editable access methods and extraction configuration. Automated collection remains disabled. Local PGlite has all 20 records.
- [Data dependencies and commands](docs/data-dependencies.md) cover authorised uploads, poll transcription, database setup, source links and manual file preparation.
- Imported the official ABS 2021 NSW SED DataPack locally. Verified 93 divisions and 465 demographic values, with no duplicates on replay. ABS-SED-2021 remains separate from the current geography pending a verified correspondence. The import uses first observed availability, not a historical release timestamp.
- The 2011, 2015, 2019 and 2023 Assembly candidate return CSV adapters and 2027 GeoJSON adapter passed synthetic tests. Real NSWEC files still require manual preparation and review. No live historical results, polygons or polls have been loaded. Test fixtures exist only in automated tests. Local data and credentials are excluded from Git.
- Python ingestion records all five quality outcomes, normalises percentage points, links syndicated reports and appends reviewed revisions. Hosted PostgreSQL connectivity and permissions remain untested.

## Milestone 2 verification

Passed with Python 3.15, Node 26 and local PGlite. After setup in the data guide, run from the checkout root.

```powershell
.venv\Scripts\python -m pytest engine -q
npm.cmd --prefix db test
.venv\Scripts\python -m pip check
git diff --check
```

33 pytest cases and 3 database tests passed. Acceptance checks covered #4 multi-outlet deduplication, #5 federal and interstate exclusion, #6 correction history and #9 quarantine. Other checks covered rounding, missing values, restrictions, ambiguous waves, official file imports and repeat imports. Dependency and whitespace checks passed.

## Milestone 1 archive · 18 December 2026

Research, electoral parameters, architecture, project structure and PostgreSQL migrations are complete locally. Milestone 2 has not started. No live ingestion, forecasting, deployment or billing has occurred.

## Deliverables

- [Reference comparison](docs/research.md) records redirects and access limits. The AEC archive was indexed but direct opening failed. YouGov dashboard interactions and some dynamic DemosAU values were unavailable.
- [Election parameters](docs/electoral-parameters.md) confirm Saturday 13 March 2027, the 47-seat threshold and the shared 2023/2027 boundaries. All 93 district names matched the NSWEC map index.
- [Architecture and budget](docs/architecture.md) target US$0/month initially. The frontend is a static Next.js, TypeScript and Tailwind shell. Python packages under engine/src/nsw_votes separate scraping and statistics.
- [Database notes](db/README.md) cover three ordered [migrations](db/migrations), constraints and publication responsibilities. The source register starts disabled.

## Local verification

Passed on Windows with Node 26 and Python 3.15. Run npm ci in frontend and db on a fresh checkout. From the repository root in PowerShell run

```powershell
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix db test
$env:PYTHONPATH = 'engine/src'
python -B -c "import nsw_votes.scraping, nsw_votes.statistics"
git diff --check
```

Static export and type checking passed. All three PostgreSQL tests passed in a disposable PGlite instance, including clean migrations, revision integrity, quality checks, district coverage, simulation totals and immutable publications. Python imports and metadata parsing passed. Hosted PostgreSQL permissions and infrastructure remain untested.

## Outstanding dependencies for later milestones

- Confirm licences and source access, then obtain official spatial files, older boundary vintages, results and transfers for 2011–2023, by-elections, candidates, ABS data and geographic correspondences. Obtain NSW poll releases and disclosures. No real observations or predictions have been seeded.
- Local verification needs no secrets. Later deployment needs Supabase database and auth configuration, scoped Cloudflare deployment and R2 access, GitHub Actions secrets and an approved admin identity. Tavily discovery and Resend alerts require separate credentials and a verified sender for email. Leave them disabled until configured. Keep LLM extraction disabled. No paid service is authorised.

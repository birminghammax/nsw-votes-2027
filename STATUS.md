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

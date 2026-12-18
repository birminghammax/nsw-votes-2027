# Milestone 2 complete · 18 December 2026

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

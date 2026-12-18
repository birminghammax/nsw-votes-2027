# NSW Votes 2027 — The Road to 47

**[The experimental 2027 forecast](https://nsw-votes-2027.maxfbirmingham.workers.dev/) is public.** The homepage and [Scenario Explorer](https://nsw-votes-2027.maxfbirmingham.workers.dev/scenarios) use the same [versioned forecast](https://nsw-votes-2027.maxfbirmingham.workers.dev/forecast.json). [GitHub Actions](https://github.com/birminghammax/nsw-votes-2027/actions/workflows/pipeline.yml) checks for polling, regenerates all 72 settings on changed evidence and verifies publication. See the [operating guide](docs/continuous.md) and [source coverage](docs/automatic-sources.md).

The Python engine simulates optional preferential voting for 93 Legislative Assembly districts. The live site combines the historical archive with aggregate Path A releases. A SQLite-backed Cloudflare Durable Object holds those releases and encrypted intake history. The older PostgreSQL tools for administration, nowcasts and joint draws remain separate.

**Local development starts without a live forecast.** No account or payment is needed. The public site uses disposable PGlite when no database is configured. The administration console requires separate authentication and database settings.

## Install and run

Use Node.js 26 with npm and Python 3.13 or later. Run in PowerShell from the project root with no production credentials loaded. On Linux use npm instead of npm.cmd and .venv/bin/python for the virtual environment.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -e './engine[test]'
npm.cmd --prefix db ci
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Open [the local site](http://localhost:3000). Stop it with Ctrl+C before the production build. The development and build scripts prepare the local map assets and bundle the [backtest report](docs/backtest-results.md). Regenerate them after changing the report. Tests use synthetic inputs in disposable databases. Keep these separate from real evidence.

## Verify

```powershell
.venv/Scripts/python -m pytest engine -q
.venv/Scripts/python -m pip check
npm.cmd --prefix db test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run typecheck
New-Item -ItemType Directory -Force .local-data | Out-Null
$env:SAVE_BROWSER_TEST='1'
npm.cmd --prefix frontend test
Remove-Item Env:SAVE_BROWSER_TEST
npm.cmd --prefix frontend run check:browser
npm.cmd --prefix frontend run check:browser -- --demo
npm.cmd --prefix frontend run check:admin
git diff --check
```

Browser tests use installed Windows Chrome when detected. Otherwise run `npx playwright install chromium` inside frontend first. The demo check needs the disposable snapshot created above. The browser harnesses start and stop the production server on loopback ports 3167, 3168 and 3171. Run the [Workers verification](docs/deployment.md#2-prepare-the-web-service) separately. It replaces the local Next.js build with a server bundle that requires hosted PostgreSQL. Run the regular frontend build again before repeating local browser checks.

## Operating guides

- [Acceptance results and blocked checks](docs/acceptance-testing.md) and [limitations](docs/limitations.md)
- [Deployment and credential separation](docs/deployment.md) and [administration](docs/admin-manual.md)
- [Data preparation](docs/data-dependencies.md), [statistical engine](docs/statistical-engine.md) and [pipeline](docs/pipeline.md)
- [Public API](docs/public-frontend.md), [specification](SPEC.md) and [project status](STATUS.md)

The production schedule uses the free public GitHub runner and Workers Free. The monthly operating budget is $0. Never put source evidence, signing material or raw simulations in the website or repository.

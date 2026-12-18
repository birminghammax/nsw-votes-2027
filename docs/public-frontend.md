# NSW Votes public frontend

Run from the repository root with Node 26. The Next.js App Router now serves pages and read-only route handlers together. Static export cannot run these handlers. This local implementation makes no hosting changes.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Open http://localhost:3000. Without configuration the server creates an isolated in-memory PostgreSQL database using migrations 001–005. It contains the 93 districts and source register. This leaves the ingestion database untouched. The server also needs read access to docs/backtest-results.md.

For a populated database, apply all migrations in order and supply DATABASE_URL on the server with a read-only role, USAGE on votes and SELECT on the relations referenced in [the queries](../frontend/app/queries.ts) and [data loader](../frontend/app/data.ts). Keep credentials private. REQUIRE_DATABASE=1 disables the empty fallback. PGLITE_SNAPSHOT optionally loads a trusted local PGlite dump in memory for testing. DATABASE_URL takes precedence. A configured connection failure does not switch to another dataset.

## Public reads

GET /api/overview returns [Data](../frontend/app/types.ts). GET /api/forecast, /api/history, /api/polls, /api/districts, /api/reports and /api/sources return the named field and the active demo flag. GET /api/boundaries returns GeoJSON. GET /api/draws?id=NUMBER returns a published election-day winner matrix or 404. Requests use read-only transactions and no-store responses. The poll database generates CSV for the current filters locally.

- The latest published record of each kind determines the active view. Set forecasts.synthetic for all demonstration runs. The display also honours boolean demo or synthetic in assumptions and statewide. History labels synthetic snapshots separately. Never mix test polls into a live evidence store.
- Polls show the latest revision only if its most recent review is VERIFIED and its release is public. Model weights apply to the exact reviewed revision. Only publish cleared questions, public URLs and correction reasons. Publication records exclude object keys, review identities and internal manifests.
- Store fractions, ISO dates and nulls. In statewide, mean, lower and upper map metric to series to share. Optional scorecard maps firm to mae and houseEffect. In electorate_forecasts, win_probabilities and primary_estimates map display names to shares, tcp_pairs maps final pair labels such as Labor v Liberal to shares, and margin_intervals may hold margin above 50%, swing, uncertainty and flip. Tipping probability is unconditional across all draws.
- simulations.seat_distribution follows the Milestone 3 counts, mean, mode and five quantiles per bloc. To enable conditional paths, public_draws holds district and bloc names in engine order and a row-major byte array of zero-based bloc indices. Supply it before publication. Never expose the private archive. Without the matrix only seat arithmetic is available.
- Localities and event annotations require verified retrievals. Boundaries use the active geometry source. Census and result records must match the district geography. No name-only matching across boundary vintages.
- The simulator is a deterministic hypothetical final-pair exercise. The nine presets are user-adjustable assumptions. No scenarios are persisted. Weekly analysis reads previously published reports only.

## Verification

After the production build, npm run check:browser starts and stops a loopback server. It uses Chrome on Windows or Playwright Chromium elsewhere. The demo test uses a temporary synthetic publication and intercepts the boundaries request with test shapes in the browser. No real polling, forecast or geometry is inferred.

```powershell
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix db test
New-Item -ItemType Directory -Force .local-data | Out-Null
$env:SAVE_BROWSER_TEST='1'
npm.cmd --prefix frontend test
Remove-Item Env:SAVE_BROWSER_TEST
npm.cmd --prefix frontend run check:browser
npm.cmd --prefix frontend run check:browser -- --demo
```

The demo snapshot is ignored by Git. Automated axe checks cover selected WCAG A and AA rules. Manual assistive technology testing is still needed before claiming conformance.

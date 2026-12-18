# Reproduce the private readiness milestone

Use PowerShell from the project root in the original private checkout. The archive pins Python, NumPy, configuration, source bytes and data. Keep the existing virtual environment. A public clone lacks the private inputs. A mismatch blocks the affected run. Never regenerate the baseline, refresh its pins or point this at production credentials.

## One command for the complete private update

~~~powershell
.venv/Scripts/python -B engine/private_update.py
~~~

The [entry point](../engine/private_update.py) creates a new disposable `.local-data/readiness/updates/<UTC run identifier>/private.sqlite3`. It verifies the freeze, reproduces the archived historical-recruitment forward signature and government summary, then exercises the [synthetic intake](private-intake.md). Each successful transaction saves three products. The command checks the no-op, quarantine, correction and rollback cases, replays all three batches and compares the correction with the previous estimates at an identical cutoff. Rerunning this demonstration starts a fresh isolated database. Within a database each Sydney hour is idempotent.

**Synthetic verification results only.** No real survey contributes to these mock batches. The control replay uses the original historical-recruitment archive separately.

| Scan at 04:00 Sydney | Eligible waves | Labor polling average | Mean nowcast seats | Mean election-day seats | Campaign SD, pp |
|---|---:|---:|---:|---:|---:|
| 21 Dec 2026 | 1 | 30.000% | 46.949 | 46.932 | 1.653 |
| 11 Jan 2027 | 2 | 33.308% | 53.407 | 53.395 | 1.426 |
| 1 Feb, after correction | 2 | 31.323% | 49.504 | 49.495 | 1.155 |
| 2 Feb, separate file scan | 3 | 31.182% | 49.227 | 49.219 | 1.140 |

Holding 1 February, entry masks and seed fixed, the uncorrected second wave produced 33.308%, 53.407 and 53.399 respectively. The changed verified figures alone lowered election-day Labor expectation by 3.904 seats. No wave was counted twice. A second attempt at the 2 February slot returned `DUPLICATE_SLOT`. All four snapshots matched on complete replay.

The [adapter](../engine/readiness/update.py) accepts only `private-4b-v1` with the full product set. It verifies actual imported module locations and [adapter hashes](../engine/readiness/update-sources.json) plus the original [Pass 4b inventory](../engine/verify_pass4b.py) before and after simulation. Supplementary parser and adapter pins normalise Windows CRLF to LF. The original freeze remains byte-exact. The synthetic adapter accepts only the mock firm and a pre-nomination vintage from 18 December 2026 through 24 February 2027. It holds the field at 18 December and uses only the eligible synthetic poll cohort for updates. It never silently adopts nominations.

* `POLLING_AVERAGE` uses the original 120-day report-date window, 30-day half-life, between-wave scatter and common error. Only the four explicit party shares and residual are used. Sample size stays in the disclosure. The frozen estimator does not weight by it.
* `NOWCAST` uses the same 4b district draws, conditional integration, recruitment masks and poll uncertainty with zero campaign drift. This horizon adapter is new. It makes no claim to a previously archived 4b nowcast.
* `ELECTION_DAY` calls the checked Stage C simulation with campaign drift of 1 percentage point times the square root of days remaining divided by 30, combined in quadrature. Both products use seed 4713 and 50,000 draws. Frozen 4b retains its original unreconciled ballot behaviour. The separate R1 availability experiment has no effect on this update path.

The snapshot includes the normalised rows, retrieval and review evidence in the linked scan log, cutoff, source versions, Python and NumPy, model and reconstruction hashes, configuration, seed, ordered districts, candidate summaries, joint distributions and winner/margin signature. Replay regenerates the arrays from the pinned original archive. Neither the database nor the hash chain alone is a self-contained backup. The artificial failure occurs after inserting the pending scan and before committing the batch. The last two valid snapshots remained byte-equivalent as JSON and the failed slot could be retried. A failed transaction does not leave a durable attempt record.

The command denies socket connections, DNS resolution, subprocesses, SQLite connections outside the update directory and Python file writes elsewhere. Mock HTTP uses reserved hosts. Only SQLite tables `scans` and `batches` were created. Tests block network and database calls, exercise invalid disclosures and tampering and reject writes to frontend route and asset paths. There is no publisher, public table, hosted scheduler or frontend import in the update flow.

### Append or replay a local file

This checkout contains the reviewed **synthetic** file `.local-data/readiness/inbox/additional.json`. Use the run identifier printed by a fresh demonstration to append it. The example identifier below already has the fourth wave, so rerunning that exact slot safely skips it.

~~~powershell
$run = '20261218T124156457640Z'
.venv/Scripts/python -B engine/private_update.py --scan $run --file .local-data/readiness/inbox/additional.json --cutoff 2027-02-02T04:00:00+11:00 --approval e76e59907b09fc5751cc2870fe6223167dd505d94f9841548f8dce79c97bd716
.venv/Scripts/python -B engine/private_update.py --replay $run
~~~

For another mock file use the same format and a later eligible Sydney scan. Approval must independently match the reviewed bytes. Missing approval stages the release for review. A replacement must reference the original wave and have a later release time. Keep the mock source separate from real evidence. The optional fourth fixture can be reconstructed from the repository root if missing.

~~~powershell
$env:PYTHONPATH = 'engine'
.venv/Scripts/python -B -c "from readiness.intake import _fixture; from pathlib import Path; p=Path('.local-data/readiness/inbox/additional.json'); p.parent.mkdir(parents=True,exist_ok=True); p.open('xb').write(_fixture('2026-12-11','2026-12-14','2026-12-15',31,29))"
~~~

The earlier disposable development run `20261218T123931177947Z` predates the final adapter inventory. It is superseded. Use the final run above or start a new rehearsal. The [source and permission audit](private-intake.md) explains why this cannot enable recurring live polling.

## Recreate the historical and paired experiments

The [locked protocol](readiness-protocol.md) and [score report](forecast-readiness.md) document the design, numbers, original gates and pending evidence. Run in this order. The seed workers execute a fixed experiment and never search parameters.

~~~powershell
$env:PYTHONPATH = 'engine'
foreach ($step in 'lock','benchmarks','replay','diagnostics','scenarios','report','lock') {
    .venv/Scripts/python -B -m "readiness.$step"
    if ($LASTEXITCODE) { throw "Failed readiness.$step" }
}
~~~

The [verifier](../engine/readiness/lock.py) checks the original archive read-only. Each run writes or byte-compares new files under ignored `.local-data/readiness/`. The benchmark and experiment folders use a manifest digest. The [diagnostic reader](../engine/readiness/diagnostics.py) supplies strata and reliability bins. The [scenario runner](../engine/readiness/scenarios.py) repeats all four recruitment masks and reassignment policies for both announcement removals. The [private report](../engine/readiness/report.py) creates `.local-data/readiness/availability.md`. Its full conditional results stay outside Git and the frontend.

| Local evidence | SHA-256 |
|---|---|
| Replay gates | `87f8d598ee1d5c8dfae09c3f5efe94a9684921fc950ed8a787bc9293b0e82d4e` |
| Paired scenario JSON | `36e322f23949db418a271d73d738e9d04bea6f98a92f072c9366686ebe81b636` |
| Fourth synthetic product batch | `ee9fe862ef9c1112451ceef14c8540620afbb674aae8dab6198b358148648ded` |

## Local regression checks

~~~powershell
.venv/Scripts/python -B -m pytest engine -q -p no:cacheprovider
.venv/Scripts/python -B -m pip check
npm.cmd --prefix db test
$env:NEXT_TELEMETRY_DISABLED = '1'
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run typecheck
$env:SAVE_BROWSER_TEST = '1'
npm.cmd --prefix frontend test
Remove-Item Env:SAVE_BROWSER_TEST
npm.cmd --prefix frontend run check:browser
npm.cmd --prefix frontend run check:browser -- --demo
npm.cmd --prefix frontend run check:admin
git diff --check
$env:PYTHONPATH = 'engine'
.venv/Scripts/python -B -m readiness.lock
~~~

All 266 engine, three database and 28 frontend tests passed. Python dependencies, Next.js production build, TypeScript, both local Chrome modes, admin access and preview checks, whitespace and final freeze verification passed. The sandbox initially denied a Turbopack junction. The same build passed with expanded local permissions. Node module-type and Git line-ending warnings remain. No Workers build, deployment, live source, hosted database, charge or external notification was used.

## File inventory

The milestone adds `engine/private_update.py`, `engine/readiness/` (including the [identity register](../engine/readiness/identity07.py), [model](../engine/readiness/experiment.py), [benchmarks](../engine/readiness/benchmarks.py), [replay](../engine/readiness/replay.py), intake, locks and reporting), and `engine/tests/test_readiness.py`, `test_readiness_intake.py` and `test_identity07.py`. Documentation consists of this guide, the protocol, score report, [2007 evidence](identity07.md), [intake review](private-intake.md) and the new status entry. The additions to `.gitattributes` preserve line endings for the new protocol and scripts. Pre-existing tracked and untracked work, the frozen modules, public site, workflow and schemas are preserved.

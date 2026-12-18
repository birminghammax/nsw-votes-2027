# Reproduce the private ballot comparison

Run this PowerShell command from the project root in the original private checkout.

~~~powershell
.venv/Scripts/python.exe -B engine/ballot_decision.py
~~~

The [entry point](../engine/ballot_decision.py) runs the [controls](../engine/ballot/controls.py), [experiment](../engine/ballot/experiment.py) and [report](../engine/ballot/report.py) offline. The printed path points to the Markdown report. Open summary.csv alongside it for the full vote, seat, central interval and outcome table. The parent results.json stores paired comparisons including a district breakdown, transition matrices and input hashes. The report manifest binds the source notes, scripts and outputs. All these products stay under ignored `.local-data/decision/`. Preserve this directory for replay, including brief.md, poll-audit.md and candidate-audit.md. The notes are reviewed inputs. The runner never fetches or refreshes them.

## Conditions for replay

The reference environment requires the original virtual environment, Pass 4b archive and dependencies, Pass 4c protocol, manifest, script and four fields, plus the original availability study. The controls extract the source register from the checked Pass 4c syntax tree without executing its private script. A public checkout alone cannot reproduce the report. Failed pins or mismatched results block the affected step. Never update an expected hash to force a match.

The [protocol](ballot-protocol.md) was hashed before the first run. Its SHA-256 is `05a65b178652aafa44080623be2c60f8cc599a4d57b7ecabf0c85d31c10b02fb`. Checks use the existing read-only verifier before simulation and after the paired counts. Results from identical inputs must match byte for byte. Expected results.json SHA-256 is `8d8ee155fc11cbe69e72d0b62b409839df2d95596e20f1365a366968066f42a8`. The independent check against the earlier availability study covers all proportional vote vectors, seat means and Labor majority frequencies plus the two extreme replacement policies and their paired changes of Labor majority status.

## Method and safeguards

* The archived 18 December 2026 cutoff applies to all scenarios. All eight controls must match complete original forward signatures and road summaries. Rebuilding the two announcement removals for both identity fields checks equality of numerical inputs, including stream keys, before any paired count. Only display names and the sole Coalition label are canonicalised. The guard verifies Port Stephens actually switches party labels.
* The experiment reuses the original district shocks via the R1 raw vote helper with the independent scale disabled and no geography change. It checks every unbalanced winning bloc against its control. Five-group balancing precedes removal. Removal also excludes the absent candidate from all transfer destinations. The calculation reuses the same full and reduced OPV counts for every applicable entry mask.
* Rows use four recruitment assumptions, two identity fields and ten accounting or substitution policies. All 80 rows are reported, including deliberately identical universal-entry controls. A zero recipient pool means its current primary mass is zero, even where a candidate is present. Directed replacement can give that candidate positive support. The proportional remainder uses all surviving candidates. The denominator for the actual recipient fraction is aggregate displaced vote mass, with formal-vote weights.
* Paired matrices run from row outcome to column outcome. Each policy compares with the reference in the CSV. The separate returns object compares five identities against original 4b under the same allocation. Intervals come from within-scenario joint draws. No weight is assigned across scenarios. The exercise does not estimate actual replacement behaviour.
* The two source reviews use historical returns and dated public material, kept outside model inputs. Existing rights and prospective validation requirements remain unchanged. The synthetic update adapter, hosted pipeline, public site, and frozen dependencies are untouched.

## Regression checks

~~~powershell
.venv/Scripts/python.exe -B -m pytest engine -q -p no:cacheprovider
.venv/Scripts/python.exe -B -m pip check
git diff --check
$env:PYTHONPATH = 'engine'
.venv/Scripts/python.exe -B -c "from readiness.lock import verify; print(len(verify()), 'archive members verified')"
~~~

The [new tests](../engine/tests/test_ballot.py) include a hand-computed split, an entire toy count with different fields, recipient fallback and failure, majority boundaries, pairing, ties and reversals. Existing availability tests cover structural zeros, infeasible margins and non-convergence. The only repository changes for this milestone are the files linked here, this guide, the new source line-ending rules in .gitattributes and the entry in STATUS.md.

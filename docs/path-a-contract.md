# Path A aggregate schema 1

The [TypeScript validator](../frontend/app/scenarios/contract.ts) and [exporter](../engine/path_a.py) define the same closed JSON object. All keys are mandatory. Reject extra fields, mixed versions, wrong order, non-finite values or a digest mismatch. Only recipient can be null. No raw draws, respondent data, candidate names, forecast records or per-poll observations.

| Field | Meaning and units |
|---|---|
| schema, version, cutoff | Integer 1. The original 20261218-v1 and separately bannered fixture-v1 have Sydney cutoff 2026-12-18. Automatic releases use YYYYMMDD followed by a hyphen and the first 16 lowercase hexadecimal characters of the study and evidence digest. Their valid ISO cutoff matches the prefix and falls between 18 December 2026 and 13 March 2027 inclusive. |
| draws, seed | Integers 50,000 and 4713. All counts refer to that many joint elections per setting. |
| geometry | SHA-256 of the attributed display GeoJSON bytes. Check the served bytes before drawing. |
| blocs | Ordered Labor, Coalition, Greens, One Nation, Independents, Others. Coalition combines Liberal and Nationals. |
| districts | 93 records in exact sorted geometry-name order. id is the existing lower-case space-to-hyphen slug, name the display label and present six booleans indicating slots before removal. One Nation entry below overrides its initial slot. |
| settings | 72 exact IDs using mode-field-rule. Modes are historical, announced, expanded, full. Fields are 4b and five. These refer to identity matching. The original accounting controls are excluded. Rules are proportional or Labor or Coalition followed by 25, 50, 75 or 100. |
| settings[id].matrix | Zero-based index into 56 distinct winner matrices. All nine full-entry rules within a field share one index. |
| contests, capacity | Mean districts contested out of 93 and mean fraction of 2023 formal votes there. |
| input, displaced, primary | Simulated One Nation fraction before removal, fraction of total statewide vote displaced and six mean realised first-choice fractions. Multiply by 100 for percentages or percentage-point gaps. Use unrounded values. |
| recipient | Actual recipient gain divided by aggregate displaced mass, formal-vote weighted. Includes its proportional portion. Null if no directed recipient or no displacement. An exact 100% allocation and universal capacity are stored as one after checking machine precision. |
| matrices[].wins, entry | 93 by six integer counts of winning bloc and 93 integer One Nation standing counts. Each row awards one win per run. Zero wins with an available slot is a finite observation. No slot or no entry is absence. |
| seats, intervals | Six expected seat totals, each equal to the column sum divided by draws. Six arrays of integer seat quantiles at 2.5, 10, 90 and 97.5 percent by inverse empirical CDF. |
| outcomes | Five joint counts, in the first four bloc positions then hung. Count at least 47 within a draw. Pooled independents and residual parties are ineligible. |
| pairs | 1,540 arrays of 94 integers. For distinct indices i less than j, use j × (j − 1) / 2 + i. First 93 count a different winning bloc by district, last counts a different majority or hung category. Divide by draws. Reverse is identical. Diagonal is all zero. A marginal difference instead subtracts A from B. |

The ignored manifest binds the model lineage, verified report and evidence, archive, source, cutoff, seed, assumptions, reconciliation errors, geometry and aggregate digest. The private loader separately pins the payload. Reconciliation uses five groups, with independents and residual parties combined, and fixed 2023 formal-vote weights before applying the recruitment masks. Earlier NSW exclusions inform later transfers and exhaustion. No fitted replacement fractions, mixtures or interpolation.

Shareable state accepts only v, b, optional a and optional seat. A missing query opens the labelled example. The production Worker resolves a published version to its archived aggregate. An invalid or retired query requires an explicit reset. Only the public build at the canonical HTTPS origin offers copying. The URL is rebuilt from validated fields. Private access keys never enter the query.

The [live service](continuous.md) returns the hash, version, cutoff, check time, update time, public sources, weighted means, two scenario summaries and the preceding comparison in a separate manifest. The browser verifies the entire snapshot by SHA-256 before interpreting any of its projections.

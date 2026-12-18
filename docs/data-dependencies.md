# Data imports · Milestone 2

Run from the checkout root in PowerShell. Local mode uses Node and a persistent PGlite PostgreSQL database under ignored `.local-data/postgres`. Use one process at a time. Run these commands on a fresh checkout.

```powershell
npm.cmd --prefix db ci
python -m venv .venv
$python = '.venv\Scripts\python'
& $python -m pip install -e './engine[test]'
$env:PYTHONPATH = 'engine/src'
& $python -m nsw_votes.ingest register
```

For a separate PostgreSQL 15+ database, apply migrations 001–004 in order once, set DATABASE_URL privately and add `--postgres` to each import. The remote adapter requires verified TLS. Grant the operator access to the votes schema, required sequences, SELECT and INSERT, UPDATE on boundary_sets.geometry_source and permission to lock intake. Keep connection strings out of Git. The CLI assumes a trusted operator. Supply an actual reviewer identifier in `$reviewer` only after checking authority, reuse rights and file contents. It is an audit attribution, not authentication.

The register has 20 organisations. Automated retrieval starts disabled. MANUAL_UPLOAD means a permitted local copy only. BLOCKED prevents processing. PUBLIC_WEB and PUBLIC_FILE require separate policy review before enabling a connector. Configure parser, selector, field_map and version in extraction_config. A provisional source can supply individually reviewed manual evidence. Restrictions override the reviewer flag. Retain lawful originals and any transformations privately with checksums. The database records the SHA-256 of the imported bytes, not the original binary. Never pass test files to the importer.

## NSW Electoral Commission returns · manual

The [NSWEC results index](https://elections.nsw.gov.au/elections/past-results/state-election-results) links to different generations of the virtual tally room. Use authorised manual exports. No crawler is enabled. There is no common validated direct CSV contract across these archives.

| Election | Start here | Selection |
| --- | --- | --- |
| 2011 | [Assembly final results by district](https://pastvtr.elections.nsw.gov.au/SGE2011/la_landing-fc.htm) | Open each district's final count. |
| 2015 | [Assembly home](https://pastvtr.elections.nsw.gov.au/SGE2015/la-home.htm) | Select the Legislative Assembly district results and open each district. |
| 2019 | [Assembly results](https://pastvtr.elections.nsw.gov.au/SG1901/LA/results) | Select LA results by district, then each district. |
| 2023 | [Assembly results](https://pastvtr.elections.nsw.gov.au/sg2301/la/results) | Use final declared figures including recounts. |

1. For each district save the final first preference totals, declaration of elected candidate and, where published, the final two-candidate count and exhaustion. Use download links where offered. Otherwise save the tables and transcribe their totals. Keep a record of district URLs and release dates. Do not add polling-place rows to an already aggregated total.
2. Prepare one UTF-8 CSV per election with this exact header and one row per candidate. Quote text containing commas. Preserve names and party labels. Use whole vote counts without thousands separators.

   `year,district,candidate,party,primary,tcp,elected,formal,informal,exhausted`

3. Repeat district totals on each row. Set elected to 1 for the declared winner and 0 for other candidates. Leave unavailable party, informal, exhausted or TCP fields empty. Supply TCP for both finalists or neither. Never substitute statewide 2PP. Check all 93 districts, one winner each, formal totals and the continuing vote denominator.
4. Save each as `.local-data/YEAR.csv`. Run for each prepared file. Add `--available-at` with the verified ISO 8601 release timestamp including offset if known. Without it the import time is the conservative first-observed cut-off, unsuitable for earlier backtests. A rejected file rolls back as one transaction. Earlier years use separate election-specific geography keys pending verified spatial correspondences.

```powershell
foreach ($year in 2011,2015,2019,2023) {
  & $python -m nsw_votes.ingest results ".local-data/$year.csv" --year $year --reviewer $reviewer
  if ($LASTEXITCODE) { break }
}
```

This adapter imports candidate totals and aggregate exhaustion. Detailed round-by-round transfers require separate source files and are not inferred.

## 2027 Assembly polygons · manual

1. Use the [NSWEC 2021 redistribution](https://elections.nsw.gov.au/voters/electoral-districts-redistribution/2021-redistribution) for [both elections](https://elections.nsw.gov.au/elections/how-voting-works/electoral-boundaries). Under ESRI shapefiles download the [GDA2020 ZIP](https://elections.nsw.gov.au/getmedia/c78ee1ef-2fea-46d3-a3c6-8e679314853c/2021-gda-2020.zip). The binary was unavailable through the research tool. Keep all sidecar files together.
2. In QGIS open the extracted .shp as a vector layer. Confirm the source CRS from its .prj. Identify the district name column in the attribute table. Use Refactor fields to output that field as `name`, matching the Commission's spelling and case. Dissolve by name if the layer has separate islands. Check geometry validity and investigate errors against the original.
3. Export all features as GeoJSON with EPSG:4326, longitude first, RFC7946 enabled, 2D, no legacy crs member. Save as `.local-data/districts.geojson`. The importer expects exactly one Polygon or MultiPolygon for each current name. It stores a versioned geometry and updates the current boundary reference atomically.

```powershell
& $python -m nsw_votes.ingest boundaries .local-data/districts.geojson --reviewer $reviewer
```

### Local display map

Keep the reviewed full-resolution file in `.local-data/districts.geojson`.
The generator checks its SHA-256 against the entry for `districts.geojson`
under `sha256` in `.local-data/boundaries-provenance.json`. Use the
engine's optional `map` dependencies with GEOS 3.14 or newer. From the
repository root in PowerShell, with the virtual environment active, run

```powershell
python -m nsw_votes.display_map
npm.cmd --prefix frontend run build -- --webpack
```

Rebuild after a boundary change. The build packages the attributed
`districts.display.geojson` under a content hash. The browser uses this copy
only when its source hash matches the full verified set in PostgreSQL.
Without a matching asset the site loads `/api/boundaries`, which always
provides the original geometry. Use the original for analysis.

To refresh the historical report after updating reviewed year files, run
`python -m model.backtest` from the repository root before building.
Verified result counts come from the database. Scoring also requires
the corresponding pre-election JSON snapshots.

## ABS Census · tested with the official ZIP

On [ABS DataPacks](https://www.abs.gov.au/census/find-census-data/datapacks) choose 2021, General Community Profile, State Electoral Divisions (SED), New South Wales, short headers. Save the [NSW ZIP](https://www.abs.gov.au/census/find-census-data/datapacks/download/2021_GCP_SED_for_NSW_short-header.zip) unchanged as `.local-data/abs.zip`. Check its metadata and acknowledgement requirements. The file tested on 18 December 2026 had SHA-256 `1fab8d6418332e7890b93d1a6a9ed5747be3730db9988103762f228615c4befd`. Investigate changed releases before approval.

```powershell
& $python -m nsw_votes.ingest census .local-data/abs.zip --reviewer $reviewer
```

The reader joins the geographic workbook to G01 and G02 by SED code and omits two non-district records. It stores population, median age, median weekly household income, median weekly rent and average household size. Source attribution is Australian Bureau of Statistics, 2021 Census of Population and Housing, General Community Profile.

**Do not join by name to 2027.** The [ABS geography history](https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs/edition-3-july-2021-june-2026/non-abs-structures/state-electoral-divisions) describes NSW changes in the 2022 release. Keep ABS-SED-2021 separate until a reviewed correspondence or new tabulation is available. Medians cannot be reconstructed by averaging district medians.

## DemosAU NSW chart review

The optional `demosau-nsw-v1` parser reads the embedded JSON in the NSW
interactive chart. For an authorised local HTML copy, use the engine
environment from the repository root. The URL is a citation only.

```powershell
python -m scrapers.demosau .local-data/chart.html --url https://demosau.com/wp-content/uploads/DemosAU/nsw-poll-nov-2026.html
python -m pytest engine/tests/test_demosau.py -q
```

The command prints one provisional poll without fetching pages, executing
scripts or writing to a database. It compares statewide party percentages
and two-party estimates with separate chart summaries. Undecided respondents
are reported separately. Legislative Council and subgroup results are ignored.
PDFs, press releases and other chart formats need separate review.

Check the release and methodology for sample, mode, population, preference
flows and publication time. Never substitute fieldwork end or midnight for
an unknown timestamp. The wave key is local to this adapter and uses
fieldwork dates. Reconcile date corrections manually. Do not enable scheduled
collection or publish records based on this test. No explicit permission for
those uses was found in the reviewed [release](https://demosau.com/news/minns-labor-retains-edge-despite-softening-primary/),
[methodology](https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_November_2026_Methodology_Statement.pdf)
or [privacy policy](https://demosau.com/website-privacy-policy/).

## RedBridge NSW PDF review

The optional `redbridge-nsw-v1` parser supports the layout of the
[November 2024 NSW snapshot](https://redbridgegroup.com.au/wp-content/uploads/2024/12/NSW-state-vote-intention.pdf).
For an authorised local copy, run these commands from the repository root
in the engine environment. The URL is only a citation.

```powershell
python -m scrapers.redbridge .local-data/snapshot.pdf --url https://redbridgegroup.com.au/wp-content/uploads/2024/12/NSW-state-vote-intention.pdf
python -m pytest engine/tests/test_redbridge.py -q
```

The command prints one provisional record without making network requests
or database changes. It requires matching statewide totals from the first
two Assembly tables. It reports excluded respondents separately and derives
Coalition 2PP as the complement of the printed Labor 2PP. It preserves the
combined Other category. The report cover supplies a year for same-year
fieldwork only. Publication time and preference methodology remain unknown.

Review new layouts separately. Reconcile corrections to fieldwork dates
manually because the local wave key uses those dates. The report carries
a copyright notice. The [publisher](https://redbridgegroup.com.au/) and
[privacy policy](https://redbridgegroup.com.au/privacy-policy/) reviewed
did not establish permission for recurring collection or republication.
Keep automated intake and publication off pending clarification.

## Additional NSW source reviews

See [Resolve Strategic and Focaldata](resolve-focaldata.md) for the historical
Resolve PDF reader and [Essential Research and Freshwater Strategy](essential-freshwater.md)
for disclosure and reuse limits. Keep local copies under `.local-data/`.
None of these reviews enables collection or publication.

For a manually authorised structured disclosure, leave the primary adapter's
`parser` unset. Use `leads` for discovery only. A named release parser must
match the registered firm and supported version. An unknown name raises
`LayoutError` so it cannot silently select the generic disclosure reader.

## Poll transcription

Run `& $python -m nsw_votes.ingest poll .local-data/poll.json --source $outlet --reviewer $reviewer` for one authorised UTF-8 JSON object. Use the registered reporting outlet as source and the actual survey firm as pollster. Retain the same pollster-issued wave_id on corrections. Do not generate a new ID per outlet.

| Fields | Input |
| --- | --- |
| scope, house, pollster | NSW_STATE, ASSEMBLY or COUNCIL, and registered firm. Use FEDERAL or the applicable state code followed by _STATE for out-of-scope records. |
| district, wave_id | Optional current district name for Assembly, optional stable pollster wave identifier. Omit district for statewide. |
| field_start, field_end, sample_size, population, questionnaire | ISO dates, positive integer, target population and stable questionnaire identifier. Together these identify the wave when wave_id is missing. |
| published_at, url, mode | ISO timestamp with offset, public citation and survey mode. |
| estimates | Object keyed by primary, 2pp, 2cp, 3pp, approval, disapproval, net_approval, preferred_premier, undecided or exhaustion. Each value maps response labels to percentage points from 0 to 100 or null. Net approval can be negative. |
| effective_size, sponsor, weighting, undecided_method, preference_method, overlap_group | Optional disclosed metadata. Preserve missing values as null. |
| restricted, partial, correction | Optional booleans. Mark partial denominators explicitly. Use correction only after verifying the changed disclosure. |

Primary totals have a one percentage point rounding tolerance. Pair and three-party totals allow 0.1 point. No rescaling occurs. A missing value or explicitly partial total cannot be verified. Distinguish a Coalition total from component parties. A non-classic pair belongs under 2cp. Unusual but internally consistent observations remain eligible.

Reviewed complete evidence can become VERIFIED. Incomplete or unreviewed evidence is PROVISIONAL. RESTRICTED records stop at access checks. EXCLUDED covers other jurisdictions. QUARANTINED covers malformed inputs, unexplained changes and ambiguous matches. Exit code 2 indicates a recorded non-verified outcome. Inspect votes.intake and votes.audit_log. Matching content attaches a supporting URL. A reviewed correction appends a revision. If identity fields change without a stable identifier, reconcile manually before retrying. Never edit an earlier revision in place.

Tests construct labelled fixtures only in `engine/tests` and use in-memory PostgreSQL. No fallback data is generated on import failure.

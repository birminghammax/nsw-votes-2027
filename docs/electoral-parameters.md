# NSW election parameters

Checked 18 December 2026 against the NSW Electoral Commission (NSWEC).

| Parameter | Finding and implementation |
| --- | --- |
| Polling day | **Saturday 13 March 2027**, local date in Australia/Sydney. The [election heading and timetable](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) identify 2027. An isolated recruitment paragraph says 2026 in error. Use the event date, never the first date matched on a page. Recheck the timetable before switching to results. |
| Assembly | The [election overview](https://elections.nsw.gov.au/elections/state-elections/2027-nsw-state-election) specifies 93 districts returning one member each. An outright majority requires floor(93/2) + 1 = **47**. A hung result means no party or pre-defined bloc reaches 47. It does not predict confidence agreements. |
| Voting | [NSWEC counting guide](https://elections.nsw.gov.au/candidate-handbook-nsw-state-by-elections/counting-and-results/legislative-assembly-voting-and-counting) confirms optional preferential voting. A first preference suffices. Transfer to the next available preference on exclusion, otherwise exhaust. Compare the final two on continuing votes and record exhaustion separately. Retain actual finalists even when they differ from Labor versus Coalition. |
| Council | The same election returns 21 of 42 members statewide. Keep one separate multi-member contest, outside the Assembly totals and OPV model. |

## Boundaries and provenance

[NSWEC electoral boundaries](https://elections.nsw.gov.au/elections/how-voting-works/electoral-boundaries) confirms that the **2021 redistribution applies to both 2023 and 2027**. Use one version for both. The [2021 determination and maps](https://elections.nsw.gov.au/voters/electoral-districts-redistribution/2021-redistribution) are the destination of the older names-and-boundaries link. All 93 names in migration 001 were checked against this index and the [ABC A–Z](https://www.abc.net.au/news/elections/nsw/2023/guide/electorates). NSW-2021 is an internal key.

The Commission lists GDA94 and GDA2020 shapefiles. No separate 2027 GeoJSON was verified. Before map publication, confirm reuse conditions, archive the GDA2020 file with its checksum, transform coordinates to WGS84 longitude/latitude and validate 93 distinct, valid geometries against the index. Geometry and official identifiers remain null pending import. Use vintage-specific districts for earlier elections and document any crosswalk. A shared name alone cannot establish geographic continuity.

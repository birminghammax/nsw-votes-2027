"""Strict readers for official Assembly returns, district polygons and ABS DataPacks."""
import csv
from collections import defaultdict
from io import BytesIO, StringIO
import json
from zipfile import ZipFile

from openpyxl import load_workbook
from shapely.geometry import shape

RESULTS = {
    "2011": "https://pastvtr.elections.nsw.gov.au/SGE2011/la_landing-fc.htm",
    "2015": "https://pastvtr.elections.nsw.gov.au/SGE2015/la-home.htm",
    "2019": "https://pastvtr.elections.nsw.gov.au/SG1901/LA/results",
    "2023": "https://pastvtr.elections.nsw.gov.au/sg2301/la/results",
}
ABS = "https://www.abs.gov.au/census/find-census-data/datapacks/download/2021_GCP_SED_for_NSW_short-header.zip"
MAPS = "https://elections.nsw.gov.au/voters/electoral-districts-redistribution/2021-redistribution"
UNITS = {"Tot_P_P": "persons", "Median_age_persons": "years",
         "Median_tot_hhd_inc_weekly": "AUD/week", "Median_rent_weekly": "AUD/week",
         "Average_household_size": "persons/household"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def boundaries(raw, names):
    doc = json.loads(raw)
    require(doc["type"] == "FeatureCollection" and not doc.get("crs"), "expected RFC 7946")
    polygons = {}
    for feature in doc["features"]:
        name = feature["properties"]["name"]
        geometry = feature["geometry"]
        require(feature["type"] == "Feature" and name in names and name not in polygons,
                "unknown or repeated district")
        require(geometry["type"] in ("Polygon", "MultiPolygon"), "expected polygon")
        parts = geometry["coordinates"]
        if geometry["type"] == "Polygon":
            parts = [parts]
        for part in parts:
            for ring in part:
                require(len(ring) >= 4 and ring[0] == ring[-1], "unclosed polygon ring")
                require(all(len(point) == 2 and 140 < point[0] < 160 and -38 < point[1] < -27
                            for point in ring), "check NSW longitude/latitude")
        polygon = shape(geometry)
        require(polygon.is_valid and not polygon.is_empty and polygon.area > 0, "invalid polygon")
        polygons[name] = geometry
    require(len(polygons) == 93 and set(polygons) == names, "expected 93 districts")
    return polygons


def census(raw):
    with ZipFile(BytesIO(raw)) as archive:
        def member(suffix):
            files = [x for x in archive.infolist() if x.filename.endswith(suffix)]
            require(len(files) == 1 and files[0].file_size < 32_000_000, "unexpected ABS archive")
            return archive.read(files[0])

        book = load_workbook(BytesIO(member("2021Census_geog_desc_1st_2nd_3rd_release.xlsx")),
                             read_only=True, data_only=True)
        codes = {f"SED1{i:04}" for i in range(1, 94)}
        names = {}
        for row in book["2021_ASGS_Non_ABS_Structures"].values:
            if row[1] in codes:
                require(row[1] not in names and row[3], "ambiguous geography")
                names[row[1]] = row[3]
        book.close()
        require(names.keys() == codes and len(set(names.values())) == 93, "missing SED names")
        output = []
        for table, variables in (("G01", list(UNITS)[:1]), ("G02", list(UNITS)[1:])):
            data = member(f"2021Census_{table}_NSW_SED.csv").decode("utf-8-sig")
            seen = set()
            for record in csv.DictReader(StringIO(data)):
                code = record["SED_CODE_2021"]
                if code in {"SED19494", "SED19797"}:
                    continue
                require(code in codes and code not in seen, "unexpected SED")
                seen.add(code)
                for variable in variables:
                    value = record[variable]
                    require(value == "" or (float(value) >= 0 and float(value) < float("inf")),
                            "invalid demographic value")
                    output.append((code, names[code], variable, UNITS[variable], value or None))
            require(seen == codes, "incomplete Census table")
        return output


def results(raw, year):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    require(reader.fieldnames == "year district candidate party primary tcp elected formal informal exhausted".split(),
            "unexpected return layout")
    groups = defaultdict(list)
    for row in reader:
        require(None not in row and None not in row.values(), "ragged return")
        row = {k: v.strip() for k, v in row.items()}
        require(row["year"] == year and row["district"] and row["candidate"], "invalid year or name")
        require(row["elected"] in {"0", "1"}, "expected elected indicator")
        row["elected"] = row["elected"] == "1"
        for key in ("primary", "tcp", "formal", "informal", "exhausted"):
            value = row[key]
            if key in {"primary", "formal"} or value:
                require(value.isdecimal() and int(value) <= 2147483647, "invalid vote count")
                row[key] = int(value)
            else:
                row[key] = None
        groups[row["district"]].append(row)
    require(len(groups) == 93, "expected 93 districts")
    for rows in groups.values():
        first = rows[0]
        require(len({r["candidate"].casefold() for r in rows}) == len(rows), "duplicate candidate")
        require(sum(r["elected"] for r in rows) == 1, "expected one winner")
        for key in ("formal", "informal", "exhausted"):
            require(all(r[key] == first[key] for r in rows), "inconsistent district counts")
        require(sum(r["primary"] for r in rows) == first["formal"] > 0, "primary count mismatch")
        require(first["exhausted"] is None or first["exhausted"] <= first["formal"], "exhausted count")
        pair = [r for r in rows if r["tcp"] is not None]
        if pair:
            require(len(pair) == 2 and any(r["elected"] and r["tcp"] == max(x["tcp"] for x in pair)
                                           for r in pair), "invalid TCP winner")
            total = sum(r["tcp"] for r in pair)
            require(total <= first["formal"] and (first["exhausted"] is None or
                    total + first["exhausted"] == first["formal"]), "TCP count mismatch")
    return groups

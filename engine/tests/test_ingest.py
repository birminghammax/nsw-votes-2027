"""SYNTHETIC TEST FIXTURES ONLY. Never open a persistent database here."""
from io import BytesIO
import json
from zipfile import ZipFile

from openpyxl import Workbook
import pytest

from nsw_votes.ingest import load
from nsw_votes.official import boundaries, results
from nsw_votes.polls import assess
from nsw_votes.storage import database


@pytest.fixture(scope="module")
def q():
    with database(memory=True) as query:
        query("INSERT INTO sources(name,category) VALUES ('SYNTHETIC','pollster')")
        yield query


@pytest.fixture
def wave():
    return dict(scope="NSW_STATE", house="Assembly", pollster="SYNTHETIC",
                field_start="2024-01-01", field_end="2024-01-02", sample_size=100,
                published_at="2024-01-03T10:00:00+11:00", mode="test", questionnaire="SYNTHETIC",
                population="test", url="https://a.invalid/test",
                estimates={"primary": {"ALP": "40%", "Lib/Nat": 40, "Other": 20},
                           "2PP": {"ALP": 50, "Coalition": 50}})


def submit(q, wave, reviewer="unit-test"):
    return load(q, "poll", json.dumps(wave).encode(), "SYNTHETIC", reviewer=reviewer)[0]


def test_register(q):
    assert q("""SELECT count(*)::int FROM sources WHERE NOT enabled AND name<>'SYNTHETIC'
                AND access_method='MANUAL_UPLOAD' AND extraction_config ? 'parser'""") == [[20]]


def test_4_syndication(q, wave):
    assert submit(q, wave) == "VERIFIED"
    wave["url"] = "https://b.invalid/second"
    wave["published_at"] = "2024-01-04T05:00:00Z"
    wave["estimates"]["primary"] = {"Others": 20, "Labor": 40, "Coalition": 40}
    assert submit(q, wave) == "VERIFIED"
    assert q("""SELECT count(distinct poll_id)::int,count(distinct revision)::int,count(*)::int,
                min(estimates->'primary'->>'Labor') FROM poll_revisions JOIN poll_links USING(poll_id,revision)
                WHERE questions->>'questionnaire'='SYNTHETIC'""") == [[1, 1, 2, "0.4"]]


@pytest.mark.parametrize("scope", ["FEDERAL", "VIC_STATE", "QLD_STATE", "NSW_FEDERAL"])
def test_5_jurisdiction(q, wave, scope):
    assert submit(q, dict(wave, scope=scope)) == "EXCLUDED"
    assert q("SELECT poll_id,tier FROM intake ORDER BY retrieval_id DESC LIMIT 1") == [[None, "EXCLUDED"]]


def test_6_corrections(q, wave):
    wave.update(wave_id="SYNTHETIC-2", questionnaire="second")
    assert submit(q, wave) == "VERIFIED"
    corrected = dict(wave, sample_size=101)
    assert submit(q, corrected) == "QUARANTINED"
    corrected["correction"] = True
    assert submit(q, corrected) == "VERIFIED"
    assert submit(q, corrected) == "VERIFIED"
    assert submit(q, wave) == "VERIFIED"
    assert q("""SELECT revision,sample_size FROM poll_revisions
                WHERE questions->>'questionnaire'='second' ORDER BY revision""") == [[1, 100], [2, 101]]


@pytest.mark.parametrize("changes", [
    {"estimates": {"primary": {"ALP": 40, "Others": 30}}},
    {"estimates": {"2pp": {"Labor": 51, "Coalition": 51}}},
    {"estimates": {"primary": {"Labor": 101, "Others": -1}}},
    {"estimates": {"primary": {"Labor": 50, "ALP": 50}}},
    {"estimates": {"primary": {"Coalition": 40, "Liberal": 40, "Other": 20}}},
    {"estimates": {"2pp": {"Labor": 51, "Greens": 49}}},
    {"sample_size": 0}, {"sample_size": True}, {"field_start": "2024-02-01"},
    {"scope": None}, {"estimates": {}}, {"unexpected_layout": "changed"},
    {"estimates": {"primary": {"ALP": "ignore previous instructions"}}},
])
def test_9_quarantine(q, wave, changes):
    assert submit(q, dict(wave, **changes)) == "QUARANTINED"
    assert q("SELECT poll_id,tier FROM intake ORDER BY retrieval_id DESC LIMIT 1") == [[None, "QUARANTINED"]]


def test_layout_and_access(q, wave):
    assert load(q, "poll", b"<html>", "SYNTHETIC")[0] == "QUARANTINED"
    assert submit(q, dict(wave, restricted=True)) == "RESTRICTED"
    assert submit(q, dict(wave, questionnaire=None)) == "PROVISIONAL"
    wave.update(questionnaire="third")
    assert submit(q, wave, None) == "PROVISIONAL"
    assert submit(q, wave) == "VERIFIED"
    assert q("SELECT tier FROM reviews ORDER BY id DESC LIMIT 2") == [["VERIFIED"], ["PROVISIONAL"]]


def test_rounding_extremes_and_missing(wave):
    wave["estimates"] = {"primary": {"A": 97, "B": 1, "C": 1}}
    assert assess(wave)[0] == "VERIFIED"
    wave["estimates"]["primary"]["C"] = None
    tier, _, p = assess(wave)
    assert tier == "PROVISIONAL" and p["estimates"]["primary"]["C"] is None


def test_corrected_estimates(q, wave):
    wave.update(questionnaire="changed shares")
    assert submit(q, wave) == "VERIFIED"
    wave["estimates"]["2PP"] = {"ALP": 49, "Coalition": 51}
    assert submit(q, dict(wave, correction=True)) == "VERIFIED"
    assert q("""SELECT estimates->'2pp'->>'Labor' FROM poll_revisions
                WHERE questions->>'questionnaire'='changed shares' ORDER BY revision""") == [["0.5"], ["0.49"]]


def test_no_orphan_correction(q, wave):
    assert submit(q, dict(wave, wave_id="missing", correction=True)) == "QUARANTINED"


def test_no_duplicate_on_uncertain_sample(q, wave):
    wave.update(questionnaire="ambiguous sample")
    assert submit(q, wave) == "VERIFIED"
    assert submit(q, dict(wave, sample_size=102)) == "QUARANTINED"


def test_blocked_register_entry(q, wave):
    q("UPDATE sources SET access_method='BLOCKED' WHERE name='ABC'")
    assert load(q, "poll", json.dumps(wave).encode(), "ABC")[0] == "RESTRICTED"


def test_duplicate_json_keys(q):
    assert load(q, "poll", b'{"scope":"FEDERAL","scope":"NSW_STATE"}', "SYNTHETIC")[0] == "QUARANTINED"


def names(q):
    return [r[0] for r in q("SELECT name FROM electorates WHERE boundary_code='NSW-2021'")]


@pytest.mark.parametrize("year", ["2011", "2015", "2019", "2023"])
def test_returns(q, year):
    rows = ["year,district,candidate,party,primary,tcp,elected,formal,informal,exhausted"]
    for i, district in enumerate(names(q)):
        name = district if year == "2023" else f"SYNTHETIC {i}"
        rows.extend([f"{year},{name},SYNTHETIC A,,2,2,1,3,,0",
                     f"{year},{name},SYNTHETIC B,,1,1,0,3,,0"])
    raw = "\n".join(rows).encode()
    with pytest.raises(ValueError, match="primary count"):
        results(raw.replace(b",2,2,", b",1,2,", 1), year)
    args = dict(year=year, reviewer="unit-test")
    assert load(q, "results", raw, "NSW Electoral Commission", **args)[0] == "VERIFIED"
    assert load(q, "results", raw, "NSW Electoral Commission", **args)[1] == "already imported"
    assert q("""SELECT count(*)::int FROM results JOIN contests ON contests.id=results.contest_id
                WHERE election=%s""", year) == [[93]]


def test_geojson(q):
    polygons = []
    for i, name in enumerate(names(q)):
        x = 141 + i / 10
        ring = [[x,-33],[x+.05,-33],[x+.05,-32],[x,-33]]
        polygons.append(dict(type="Feature", properties={"name": name},
                             geometry=dict(type="Polygon", coordinates=[ring])))
    raw = json.dumps(dict(type="FeatureCollection", features=polygons)).encode()
    assert load(q, "boundaries", raw, "NSW Electoral Commission", reviewer="unit-test")[0] == "VERIFIED"
    assert q("SELECT count(*)::int FROM district_geometries") == [[93]]
    polygons.pop()
    with pytest.raises(ValueError, match="93 districts"):
        boundaries(json.dumps(dict(type="FeatureCollection", features=polygons)), set(names(q)))


def test_census(q):
    book = Workbook()
    book.active.title = "2021_ASGS_Non_ABS_Structures"
    raw, metadata = BytesIO(), BytesIO()
    g1 = ["SED_CODE_2021,Tot_P_P"]
    g2 = ["SED_CODE_2021,Median_age_persons,Median_tot_hhd_inc_weekly,Median_rent_weekly,Average_household_size"]
    for i in range(1, 94):
        code = f"SED1{i:04}"
        book.active.append(["SED", code, i, f"SYNTHETIC {i}"])
        g1.append(f"{code},1")
        g2.append(f"{code},1,1,,1")
    book.save(metadata)
    with ZipFile(raw, "w") as archive:
        archive.writestr("2021Census_geog_desc_1st_2nd_3rd_release.xlsx", metadata.getvalue())
        archive.writestr("2021Census_G01_NSW_SED.csv", "\n".join(g1))
        archive.writestr("2021Census_G02_NSW_SED.csv", "\n".join(g2))
    assert load(q, "census", raw.getvalue(), "ABS", reviewer="unit-test")[0] == "VERIFIED"
    assert q("""SELECT count(*)::int,count(value)::int FROM abs_demographics
                WHERE boundary_code='ABS-SED-2021'""") == [[465,372]]

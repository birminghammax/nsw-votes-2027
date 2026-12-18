from datetime import date
import pytest
from nsw_votes.storage import database
from pipeline import report, alerts


def fixture(q, day, count, demo=False):
    stamp = f"{day}T04:00:00+10:00"
    fid, = q("""INSERT INTO forecasts(election,house,kind,as_of,calculated_at,model_version,
                seed,manifest_key,manifest_hash,statewide,synthetic)
                VALUES('2027','ASSEMBLY','ELECTION_DAY',%s,%s,'fixture',1,'fixture',
                repeat('0',64),'{}',%s) RETURNING id""", stamp, stamp, demo)[0]
    q("""INSERT INTO simulations VALUES(%s,50000,'fixture',repeat('0',64),
         %s,0,0,%s,'{}')""", fid, count, 50000-count)
    q("""INSERT INTO electorate_forecasts(forecast_id,contest_id,election,win_probabilities)
         SELECT %s,id,election,'{"fixture":1}' FROM contests
         WHERE election='2027' AND house='ASSEMBLY'""", fid)
    q("INSERT INTO publications VALUES(%s,%s,%s,repeat('0',64))", fid, stamp, str(fid))


def test_verified_edition(monkeypatch):
    day = date(2024, 4, 29)
    monkeypatch.delenv("ENABLE_EMAIL", raising=False)
    with database(memory=True) as q:
        assert report.publish(q, day) is None
        fixture(q, "2024-04-01", 10000)
        fixture(q, "2024-04-22", 15000)
        fixture(q, "2024-04-29", 25000)
        fixture(q, "2024-04-29", 30000, True)
        assert not alerts.threshold(q, "test")
        fid, body, table = report.generate(q, day)
        assert 300 <= len(body.split()) <= 500
        assert len(table) == 12 and table[0]["this_week"] is None
        assert list(table[8].values())[1:] == ["50.0%", "30.0%", "+20.0 pp", "20.0%"]
        with pytest.raises(ValueError):
            report.verify(q, day, (fid, body.replace("50.0%", "51.0%"), table))
        table[8]["change"] = "0 pp"
        with pytest.raises(ValueError):
            report.verify(q, day, (fid, body, table))
        assert body in report.publish(q, day)
        assert report.publish(q, day) is None
        assert q("SELECT body FROM weekly_reports")[0][0] == body


def test_full_edition():
    def q(*args):
        return [("POLLING_AVERAGE", 1, dict.fromkeys(report.PARTIES, .25), *[None]*4),
                ("NOWCAST", 2, None, *[.25]*4), ("ELECTION_DAY", 3, None, *[.25]*4)]

    day = date(2024, 4, 29)
    edition = report.generate(q, day)
    report.verify(q, day, edition)
    assert edition[1].count("25.0%") == 12

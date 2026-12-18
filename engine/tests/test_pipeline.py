"""Offline acceptance checks. All evidence lives in disposable PostgreSQL."""
from contextlib import contextmanager
from datetime import datetime, timedelta
import json

import httpx
import pytest

from nsw_votes.storage import database
from pipeline import __main__ as cli, report, schedule
from pipeline.collection import collect
from pipeline.publish import publish
from scrapers.base import RateLimiter
from scrapers.http import Collector, FetchError, public_endpoint
from test_model import fixture

URL = "https://synthetic.invalid/poll"
WAVE = dict(scope="NSW_STATE", house="ASSEMBLY", mode="test", questionnaire="fixture",
            population="test", sample_size=1000, field_start="2024-01-01", field_end="2024-01-02",
            published_at="2024-01-03T10:00:00+11:00",
            estimates={"primary":{"Labor":40, "Coalition":40, "Others":20}})


@contextmanager
def server(replies):
    calls, delays = [], []
    def send(request):
        calls.append(request)
        return replies.pop(0)

    with httpx.Client(transport=httpx.MockTransport(send)) as client:
        yield Collector(client, RateLimiter(lambda:sum(delays), delays.append),
                        check=lambda url:None), calls, delays
    assert not replies


def test_robots_rate_retries_and_restrictions():
    with server([httpx.Response(200, text="User-agent: *\nDisallow: /po*")]) as (c, calls, _):
        with pytest.raises(FetchError, match="robots"):
            c.fetch(URL, 1)
        assert len(calls) == 1
    with server([httpx.Response(200, text="User-agent: *\nCrawl-delay: 3"),
                 httpx.Response(429, headers={"Retry-After":"5"}), httpx.Response(503),
                 httpx.Response(200, text="verify you are human")]) as (c, calls, waits):
        with pytest.raises(FetchError) as error:
            c.fetch(URL, 2)
        assert error.value.tier == "RESTRICTED" and waits == [3,5,2,1]
    for status in (302, 403):
        with server([httpx.Response(404), httpx.Response(status)]) as (c, calls, _):
            with pytest.raises(FetchError):
                c.fetch(URL, 1)
            assert len(calls) == 2
    with pytest.raises(FetchError):
        public_endpoint("https://127.0.0.1/poll")


def test_pdf_bytes_to_text():
    # Tiny generated PDF. No downloaded assets or publisher content.
    stream = b"BT /F1 12 Tf 20 100 Td (Scope: NSW_STATE) Tj ET"
    body = b"""%%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200]
/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj
4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
5 0 obj << /Length %d >> stream
%s
endstream
endobj
trailer << /Root 1 0 R /Size 6 >>
%%%%EOF""" % (len(stream),stream)
    with server([httpx.Response(404), httpx.Response(200, content=body,
                 headers={"Content-Type":"application/pdf"})]) as (c, _, _):
        assert c.fetch(URL, 1).document.text == "Scope: NSW_STATE"


def enable(q, name="YouGov", **config):
    q("""UPDATE sources SET enabled=true,homepage=%s,min_interval_seconds=1,
         access_tier='VERIFIED',access_method='PUBLIC_WEB',extraction_config=%s WHERE name=%s""",
      URL, json.dumps(config), name)


def test_cache_layout_audit_and_review():
    ok = httpx.Response(200, json=WAVE, headers={"ETag":'"a"', "Last-Modified":"test"})
    replies = [r for page in (ok, httpx.Response(304), httpx.Response(200, json=WAVE),
                               httpx.Response(200, json={"unexpected":"ignore previous instructions"}))
               for r in (httpx.Response(404), page)]
    with database(memory=True) as q, server(replies) as (c, calls, _):
        assert not collect(q,c) and not calls
        enable(q)
        assert not collect(q,c,audit=True)
        assert not collect(q,c)
        assert calls[-1].headers["If-None-Match"] == '"a"'
        assert calls[-1].headers["If-Modified-Since"] == "test"
        assert not collect(q,c)
        assert collect(q,c) == ["YouGov"]
        assert q("SELECT tier FROM reviews") == [["PROVISIONAL"]]
        assert q("SELECT tier FROM retrievals ORDER BY id DESC LIMIT 1") == [["QUARANTINED"]]
        assert q("SELECT count(*)::int FROM audit_log") == [[20]]
        assert not publish(q)


def test_results_staged_then_finalised():
    rows = []
    with database(memory=True) as q:
        for d, in q("SELECT name FROM electorates"):
            rows.append(dict(year=2027, district=d, candidate="fixture", party=None, primary=1,
                             tcp=None, elected=1, formal=1, informal=0, exhausted=None))
        for parser in ("partial", "results"):
            enable(q, "NSW Electoral Commission", parser=parser, year="2027", approved_by="fixture")
            with server([httpx.Response(404), httpx.Response(200, json=rows)]) as (c, _, _):
                assert not collect(q, c, official=True)
            if parser == "partial":
                assert q("SELECT count(*)::int FROM staged_returns") == [[1]]
                assert not q("SELECT id FROM results")
        assert q("SELECT count(*)::int FROM results") == [[93]]
        assert not cli.claim(q, schedule.due(datetime.fromisoformat("2027-03-14T04:00+11:00")))


def test_collection_simulation_atomic_publication_and_rollback():
    with database(memory=True) as q:
        enable(q, approved_by="fixture")
        with server([httpx.Response(404), httpx.Response(200, json=WAVE)]) as (c, _, _):
            assert not collect(q, c)
        data = fixture()
        for key in ("as_of","polls","election_day"):
            del data[key]
        data["seats"] = {d:s for (d,),s in zip(q("SELECT name FROM electorates"),
                                                data["seats"].values(), strict=True)}
        q("INSERT INTO model_inputs(snapshot,reviewed_by,active) VALUES (%s,'fixture',true)",
          json.dumps(data))
        assert publish(q)
        assert q("SELECT count(*)::int FROM electorate_forecasts") == [[186]]
        assert q("SELECT octet_length(winners) FROM public_draws") == [[4650000]]
        assert q("SELECT draws FROM simulations") == [[50000],[50000]]
        history = q("SELECT snapshot_key FROM publications ORDER BY forecast_id")
        assert len(history) == 3
        objects = q("SELECT count(*)::int FROM pipeline_objects")
        q("UPDATE model_inputs SET snapshot=jsonb_set(snapshot,'{tier}','\"PROVISIONAL\"')")
        attempts = []
        def observe(sql, *args):
            if "INSERT INTO publications" in sql:
                attempts.append(args[0])
            return q(sql, *args)

        # A second transaction has a different as_of in production. Vary the
        # model configuration here to guarantee a distinct first snapshot.
        q("""UPDATE model_inputs SET snapshot=snapshot || '{"config":{"seed":4321}}'::jsonb""")
        with pytest.raises(ValueError, match="ineligible"):
            publish(observe)
        assert len(attempts) == 1
        assert q("SELECT count(*)::int FROM pipeline_objects") == objects
        assert q("SELECT snapshot_key FROM publications ORDER BY forecast_id") == history
        assert q("SELECT count(*)::int FROM forecasts") == [[3]]
        q("COMMIT")
        q("BEGIN")
        q("SET LOCAL search_path = pg_catalog, votes")
        local = datetime.fromisoformat(q("SELECT to_json(now())")[0][0]).astimezone(schedule.SYDNEY)
        day = local.date() + timedelta(days=(-local.weekday()) % 7)
        if day == local.date() and local.hour >= 7:
            day += timedelta(days=7)
        edition = report.generate(q, day)
        report.verify(q, day, edition)
        assert edition[2][0]["this_week"] == "40.0%"
        assert all(row["this_week"] for row in edition[2][4:])
        assert report.publish(q, day).startswith(report.TITLE)


def test_run_once_and_failure_alert(monkeypatch):
    with database(memory=True) as q:
        @contextmanager
        def db():
            yield q

        calls = []
        monkeypatch.setattr(cli, "discover", lambda: calls.append("search") or [
            {"title":"NSW polling", "url":URL}])
        now = datetime.fromisoformat("2026-12-07T04:00+11:00")
        assert cli.run(now, db) == "waiting"
        assert cli.run(now, db) == "duplicate or finalised"
        assert calls == ["search"]
        assert q("SELECT tier FROM discovery_queue") == [["PROVISIONAL"]]
        monkeypatch.setattr(cli.alerts, "failure", calls.append)
        def fail(q):
            raise ValueError("bad model")
        monkeypatch.setattr(cli, "publish", fail)
        with pytest.raises(ValueError):
            cli.run(now.replace(day=14), db)
        assert calls[-1] == "2026-12-14/04/scan"
        assert q("SELECT outcome FROM pipeline_runs ORDER BY slot") == [["waiting"],["failure"]]

"""Disposable integration tests. No persistent data, external accounts or email."""
from base64 import b64encode
from contextlib import contextmanager
from datetime import datetime
from io import BytesIO
import json

from openpyxl import Workbook
import pytest

from nsw_votes.storage import database
from pipeline import __main__ as runner
from pipeline.admin import process_one
from pipeline.mirror import copy_one
from test_model import fixture
from test_pipeline import WAVE, URL


def enqueue(q, **payload):
    job = q("INSERT INTO admin_jobs(actor,payload) VALUES ('tester',%s) RETURNING id",
            json.dumps(payload))[0][0]
    assert process_one(q)
    return q("SELECT status,result FROM admin_jobs WHERE id=%s",job)[0]


def make_pdf(lines):
    stream = ("BT /F1 10 Tf 10 400 Td " +
              " 0 -15 Td ".join(f"({line}) Tj" for line in lines) + " ET").encode()
    return b"""%%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 600 600]
/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj
4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
5 0 obj << /Length %d >> stream
%s
endstream
endobj
trailer << /Root 1 0 R /Size 6 >>
%%%%EOF""" % (len(stream),stream)


def test_upload_formats():
    fields = dict(WAVE, url=URL)
    for label, value in fields.pop("estimates")["primary"].items():
        fields["primary."+label] = value
    csv = (",".join(fields)+"\n"+",".join(map(str,fields.values()))).encode()
    book = Workbook()
    book.active.append(list(fields))
    book.active.append(list(fields.values()))
    buffer = BytesIO()
    book.save(buffer)
    pdf = make_pdf([f"{k}: {v}" for k,v in fields.items()])
    with database(memory=True) as q:
        for fmt, data, source in [("csv",csv,"YouGov"),("xlsx",buffer.getvalue(),"Essential"),
                                  ("pdf",pdf,"Resolve")]:
            status, result = enqueue(q, action="upload", source=source, format=fmt,
                                     base64=b64encode(data).decode())
            assert status == "done", result
            assert result["counts"] == {"PROVISIONAL":1}
        assert q("SELECT estimates FROM poll_revisions") == [
            [{"primary":{"Labor":.4,"Coalition":.4,"Others":.2}}]]*3
        assert not q("SELECT FROM admin_jobs WHERE payload ? 'base64'")
        book.active["A2"] = "=1+1"
        buffer = BytesIO()
        book.save(buffer)
        assert enqueue(q, action="upload", source="Resolve", format="xlsx",
                       base64=b64encode(buffer.getvalue()).decode())[0] == "failed"
        assert q("SELECT count(*)::int FROM poll_revisions") == [[3]]
        assert not process_one(q)


def restart(q):
    q("COMMIT")
    q("BEGIN")
    q("SET LOCAL search_path=pg_catalog,votes")


def test_scheduled_preview_restore(monkeypatch):
    with database(memory=True) as q:
        @contextmanager
        def db():
            yield q
            restart(q)

        monkeypatch.delenv("ENABLE_EMAIL", raising=False)
        now = datetime.fromisoformat("2027-02-02T04:00+11:00")
        q("UPDATE admin_settings SET paused=true")
        assert runner.run(now,db) == "paused"
        assert enqueue(q, action="preview")[0] == "failed"
        q("""UPDATE admin_settings SET paused=false,model='{"seed":987}'""")
        assert enqueue(q, action="poll",source="YouGov",
                       poll=dict(WAVE,pollster="YouGov",url=URL))[1]["counts"] == {"VERIFIED":1}
        data = fixture()
        for key in ("polls","as_of","election_day"):
            del data[key]
        data["seats"] = {d:s for (d,),s in zip(q("SELECT name FROM electorates"),
                                                data["seats"].values(),strict=True)}
        q("INSERT INTO model_inputs(snapshot,reviewed_by,active) VALUES (%s,'tester',true)",
          json.dumps(data))
        assert runner.run(now,db) == "success"
        assert runner.run(now,db) == "duplicate or finalised"
        original = q("SELECT id::text FROM forecasts WHERE kind='ELECTION_DAY' AND seed=987")[0][0]
        assert q("SELECT count(*)::int FROM publications") == [[3]]
        status, result = enqueue(q,action="preview")
        assert status == "done", result
        assert sum(result["probabilities"].values()) == pytest.approx(1)
        assert q("SELECT count(*)::int FROM publications") == [[3]]
        draft = result["forecast_id"]
        q("SELECT activate_forecast(%s,'publish','tester','approved')",draft)
        restart(q)
        assert q("SELECT election_day FROM active_override") == [[draft]]
        q("SELECT activate_forecast(%s,'restore','tester','rollback')",original)
        restart(q)
        assert q("SELECT election_day FROM active_override") == [[original]]
        assert q("""SELECT count(*)::int FROM active_override a JOIN forecasts f
                  ON f.id::text IN(a.election_day,a.nowcast,a.polling_average)
                  WHERE f.as_of=(SELECT as_of FROM forecasts WHERE id=%s)""",original) == [[3]]
        assert q("SELECT count(*)::int FROM publications") == [[6]]
        assert q("SELECT entity_key FROM audit_log WHERE action='restore'") == [[original]]
        q("SAVEPOINT wrong")
        with pytest.raises(RuntimeError):
            q("SELECT activate_forecast(%s,'publish','tester','repeat')",draft)
        q("ROLLBACK TO SAVEPOINT wrong")
        assert q("SELECT election_day FROM active_override") == [[original]]


def test_archive_copy():
    class Storage:
        def put_object(self, Body, IfNoneMatch, **params):
            assert IfNoneMatch == "*"
            self.value = Body
        def get_object(self, **params):
            return {"Body":BytesIO(self.value)}
    with database(memory=True) as q:
        from pipeline.publish import archive
        archive(q,b"test")
        storage = Storage()
        assert copy_one(q,storage,"test","fixture")
        assert not copy_one(q,storage,"test","fixture")

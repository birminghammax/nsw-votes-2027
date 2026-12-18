"""Private admin queue. Each job and its audit record commit atomically."""
from base64 import b64decode
from collections import Counter
import csv
from datetime import datetime
from io import BytesIO, StringIO
import json
import logging
from zipfile import ZipFile

from openpyxl import load_workbook

from nsw_votes.ingest import load
from nsw_votes.storage import database
from scrapers.base import Document, fingerprint
from scrapers.firms import Firm
from scrapers.http import decode
from .publish import publish

LIMIT = 2 * 1024 * 1024


def spreadsheet(raw):
    with ZipFile(BytesIO(raw)) as package:
        entries = package.infolist()
        if len(entries) > 128 or sum(x.file_size for x in entries) > 16 * LIMIT:
            raise ValueError("oversize workbook")
        if any(x.filename.lower().endswith((".bin", ".vba")) for x in entries):
            raise ValueError("embedded object")
    book = load_workbook(BytesIO(raw), read_only=True, keep_links=False)
    try:
        if len(book.sheetnames) != 1:
            raise ValueError("expected one sheet")
        output = StringIO()
        writer = csv.writer(output)
        sheet = book.worksheets[0]
        if (sheet.max_row or 0) > 501 or (sheet.max_column or 0) > 100:
            raise ValueError("oversize worksheet")
        for i, row in enumerate(sheet.rows):
            if i > 500 or len(row) > 100 or any(c.data_type in ("f","e") for c in row):
                raise ValueError("unsafe worksheet")
            writer.writerow([c.value.date().isoformat() if isinstance(c.value, datetime)
                             else c.value for c in row])
            if output.tell() > LIMIT:
                raise ValueError("oversize worksheet")
        return output.getvalue().encode()
    finally:
        book.close()


def ingest(q, job, actor):
    name = job["source"]
    config, = q("SELECT extraction_config FROM sources WHERE name=%s AND category='pollster'",
                name)[0]
    manual = job["action"] == "poll"
    if manual:
        records = [job["poll"]]
        raw = json.dumps(records, allow_nan=False).encode()
    else:
        raw = b64decode(job["base64"], validate=True)
        if not raw or len(raw) > LIMIT:
            raise ValueError("invalid size")
        mime = {"csv":"text/csv", "xlsx":"text/csv", "pdf":"application/pdf"}[job["format"]]
        body = spreadsheet(raw) if job["format"] == "xlsx" else raw
        text = decode(body, mime)
        records = Firm(name, {"field_map":config.get("field_map", {})}).extract(
            Document("", body, mime, text))
    if not 1 <= len(records) <= 500:
        raise ValueError("expected 1 to 500 disclosures")
    counts = Counter()
    for record in records:
        if record.get("pollster") != name or "kind" in record:
            raise ValueError("invalid source")
        if not record.get("url"):
            record.pop("url", None)
        tier, _ = load(q, "poll", json.dumps(record, allow_nan=False).encode(), name,
                       reviewer=actor if manual else None)
        counts[tier] += 1
    return {"counts":dict(counts), "digest":fingerprint(raw)}


def process_one(q):
    rows = q("""SELECT id,actor,payload FROM admin_jobs WHERE status='queued'
                ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED""")
    if not rows:
        return False
    jid, actor, payload = rows[0]
    action = payload["action"]
    status = "done"
    q("SAVEPOINT admin_action")
    try:
        if action == "preview":
            result = publish(q, preview_job=jid)
            if not result:
                raise ValueError("no eligible snapshot")
        else:
            result = ingest(q, payload, actor)
    except Exception as exc:
        q("ROLLBACK TO SAVEPOINT admin_action")
        status = "failed"
        logging.warning("Job %s failed (%s)", jid, type(exc).__name__)
        result = {"error": ("Check active reviewed snapshot and eligible statewide polls."
                            if action == "preview" else
                            "Check source, disclosure fields, file type and size."),
                  "category":type(exc).__name__}
    q("RELEASE SAVEPOINT admin_action")
    # Do not retain submitted files or duplicate personal data in the queue.
    q("""UPDATE admin_jobs SET status=%s,finished_at=clock_timestamp(),result=%s,
         payload=payload-'base64'-'poll' WHERE id=%s""", status, json.dumps(result), jid)
    q("""INSERT INTO audit_log(actor,action,entity,entity_key,details)
         VALUES (%s,%s,'admin_job',%s,%s)""", actor, action, str(jid),
      json.dumps({"status":status, **result}))
    return True


if __name__ == "__main__":
    for _ in range(10):
        with database(postgres=True) as query:
            if not process_one(query):
                break

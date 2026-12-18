"""Run only the current Sydney slot, with an at-most-once durable claim."""
from datetime import datetime, timezone
from functools import partial
import logging
import os

import httpx

from nsw_votes.storage import database
from scrapers.discovery import discover
from scrapers.http import Collector
from . import alerts, report, schedule
from .collection import collect, queue
from .publish import publish

postgres = partial(database, postgres=True)


def claim(q, slot):
    if slot.kind == "results" and q("""
        SELECT count(DISTINCT c.id) FROM contests c JOIN results r ON r.contest_id=c.id
        WHERE c.election='2027' AND c.house='ASSEMBLY' AND r.finalised
        HAVING count(DISTINCT c.id)=93"""):
        return False
    return bool(q("""INSERT INTO pipeline_runs(slot) VALUES (%s)
                     ON CONFLICT DO NOTHING RETURNING slot""", slot.key))


def finish(q, slot, outcome):
    q("UPDATE pipeline_runs SET finished_at=clock_timestamp(),outcome=%s WHERE slot=%s",
      outcome, slot.key)


def execute(slot, db=postgres):
    if slot.kind == "report":
        with db() as q:
            text = report.publish(q, slot.day)
        if text:
            alerts.digest(slot.key, text)
        return "success" if text else "waiting"

    with httpx.Client(timeout=15, trust_env=False) as client, db() as q:
        failed = collect(q, Collector(client), official=slot.kind == "results", audit=slot.audit)
    if slot.discovery:
        leads = discover()
        with db() as q:
            for lead in leads:
                queue(q, lead)
    if failed:
        raise RuntimeError("source checks failed")
    if slot.kind == "scan":
        with db() as q:
            published = publish(q)
        if not published:
            return "waiting"
        with db() as q:
            alerts.threshold(q, slot.key)
    return "success"


def run(now, db=postgres):
    slot = schedule.due(now)
    if not slot:
        return "outside schedule"
    claimed = False
    try:
        with db() as q:
            allowed = claim(q, slot)
        if not allowed:
            return "duplicate or finalised"
        claimed = True
        outcome = execute(slot, db)
        with db() as q:
            finish(q, slot, outcome)
        return outcome
    except Exception as exc:
        logging.error("Pipeline failed for %s (%s)", slot.key, type(exc).__name__)
        alerts.failure(slot.key)
        if claimed:
            with db() as q:
                finish(q, slot, "failure")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if not os.getenv("DATABASE_URL"):
        raise SystemExit("No DATABASE_URL configured. No action taken.")
    try:
        logging.info("%s", run(datetime.now(timezone.utc)))
    except Exception:
        raise SystemExit(1) from None

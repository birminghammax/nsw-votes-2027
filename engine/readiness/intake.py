"""One offline synthetic source, an independent review and a private SQLite log.

No database DSN, live transport, publication sink or scheduled job registration.
The caller supplies the checked forecasting function and a disposable folder.
"""
from contextlib import closing
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import sqlite3

import httpx

from nsw_votes.polls import digest
from pipeline.schedule import SYDNEY, due
from scrapers.base import RateLimiter, fingerprint
from scrapers.firms import Firm, Syndicated
from scrapers.http import Collector, FetchError


FIRM = "SYNTHETIC rehearsal"
PRIMARY = "https://primary.invalid/release"
COPY = "https://syndicate.invalid/release"
PARTIES = {"Labor", "Coalition", "Greens", "One Nation", "Others"}
DATABASE = "private.sqlite3"
# Separate approvals. Changing a fixture must never authorise its new contents.
INITIAL = "ec3b688b35d87ad3462c6deb902acf9785fa09213d8f9bb6411ad1ad94f2dd6c"
ADDITIONAL = "c68cde2018091a92223159ac44bfd03063fbf40f9722b6b2b74aeca4199fc71d"
CORRECTION = "6cf86109e083b855d4fcecc094c159f4cd5cfe7ac20ca9e56df51aa36052a586"


def _database(folder):
    root = Path(__file__).resolve().parents[2]
    path = (folder / DATABASE).resolve()
    if path.is_relative_to(root) and not path.is_relative_to(root / ".local-data"):
        raise ValueError("use ignored private storage")
    return path


def _fetch(url, body, previous):
    """Exercise the real collector, including robots and unchanged-body handling."""
    def respond(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /")
        if str(request.url) != url:
            raise ValueError("unknown fixture endpoint")
        return httpx.Response(200, content=body, headers={"Content-Type": "application/json"})

    with httpx.Client(transport=httpx.MockTransport(respond), trust_env=False) as client:
        limiter = RateLimiter(clock=lambda: 0, wait=lambda _: None)
        return Collector(client, limiter, check=lambda _: None).fetch(url, 1, previous)


def _log(db):
    """Detect changes to previously accepted inputs before another model call."""
    records, parent = [], None
    for slot, text, sha in db.execute("SELECT slot, record, sha FROM scans ORDER BY slot"):
        record = json.loads(text)
        if record["slot"] != slot or record["parent"] != parent or digest(record) != sha:
            raise ValueError("changed private intake history")
        records.append(record)
        parent = sha
    return records, parent


def _latest(records):
    return {r["poll"]["wave"]: r for r in records if r["status"] == "VERIFIED"}


def _review(record, history, cutoff, body):
    url = record["url"]
    previous = next((r["body"] for r in reversed(history)
                     if r["url"] == url and r["status"] == "VERIFIED"), None)
    response = _fetch(url, body, previous)
    record["http"] = response.status
    if response.document is None:
        return "UNCHANGED", "same bytes as the last verified response"
    adapter = Syndicated("Mock news", {}) if url == COPY else Firm(FIRM, {})
    item, = adapter.extract(response.document)
    if item["url"] != url or item["pollster"] != FIRM:
        return "QUARANTINED", "unexpected provenance"
    tier, reason, poll = adapter.validate(item)
    record.update(poll=poll, correction=item.get("correction") is True)
    if tier != "VERIFIED":
        return tier, reason
    if poll["house"] != "ASSEMBLY" or poll["district"] is not None:
        return "EXCLUDED", "statewide Assembly only"
    released = datetime.fromisoformat(poll["published_at"]).astimezone(SYDNEY)
    if released > cutoff or poll["field_end"] > released.date().isoformat():
        return "QUARANTINED", "release or fieldwork outside cutoff"
    values = poll["estimates"].get("primary", {})
    if (set(values) != PARTIES or abs(sum(values.values()) - 1) > 1e-10
            or (poll["effective_size"] or 0) > poll["sample_size"]):
        return "QUARANTINED", "require reconciled five-way decided vote and sample"
    content = digest({k: v for k, v in poll.items() if k != "published_at"})
    record["content"] = content
    latest = _latest(history)
    old = latest.get(poll["wave"])
    field = [poll["field_start"], poll["field_end"]]
    record["field"] = field
    if old and old["content"] == content:
        record["supports"] = old["slot"]
        return "DUPLICATE", "supporting report"
    if url == COPY:
        return ("QUARANTINED", "conflicting copy") if old else ("PROVISIONAL", "copy only")
    if record["approval"] != record["body"]:
        return "PROVISIONAL", "requires independent approval of these bytes"
    if old:
        if (not record["correction"] or old["field"] != field
                or poll["published_at"] <= old["poll"]["published_at"]):
            return "QUARANTINED", "conflict or stale correction"
        # A correction replaces the wave without resetting its age.
        record.update(revision=old["revision"] + 1, release=old["release"])
    else:
        day = released.date().isoformat()
        if record["correction"] or any(r["field"] == field or r["release"] == day
                                       for r in latest.values()):
            return "QUARANTINED", "orphan correction or ambiguous wave"
        record.update(revision=1, release=day)
    record.update(reviewer="synthetic fixture reviewer", reviewed_at=cutoff.isoformat())
    return "VERIFIED", "reviewed correction" if old else "reviewed release"


def _inputs(records, cutoff):
    """Scans are strictly chronological. Later revisions cannot enter earlier runs."""
    rows, source_slots = [], []
    for r in sorted(_latest(records).values(), key=lambda x: x["release"]):
        poll = r["poll"]
        if (datetime.fromisoformat(r["cutoff"]) > cutoff
                or datetime.fromisoformat(poll["published_at"]) > cutoff
                or r["url"] != PRIMARY or r["approval"] != r["body"]):
            raise ValueError("unavailable poll")
        if (cutoff.date() - date.fromisoformat(r["release"])).days > 120:
            continue
        values = poll["estimates"]["primary"]
        a, c, g, on = (round(values[k]*100, 8) for k in ("Labor", "Coalition", "Greens", "One Nation"))
        rows.append([r["release"], poll["pollster"], a, c, g, None, None, on])
        source_slots.append(r["slot"])
    return rows, source_slots


def scan(folder: Path, cutoff: datetime, body: bytes, forecast, *, syndicated=False, approval=None):
    """Simulate one scheduled fetch. Approval is the locally reviewed body SHA-256."""
    slot = due(cutoff)
    if slot is None or slot.kind != "scan" or slot.day >= date(2027, 2, 25):
        raise ValueError("outside pre-nomination Sydney scan slots")
    cutoff = cutoff.astimezone(SYDNEY)
    with closing(sqlite3.connect(_database(folder))) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS scans(slot TEXT PRIMARY KEY, record TEXT, sha TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS batches(slot TEXT PRIMARY KEY, payload TEXT, sha TEXT)")
        history, parent = _log(db)
        if any(r["slot"] == slot.key for r in history):
            return "DUPLICATE_SLOT"
        if history and slot.key < history[-1]["slot"]:
            raise ValueError("out of order scan")
        record = dict(slot=slot.key, cutoff=cutoff.isoformat(), parent=parent, body=fingerprint(body),
                      url=COPY if syndicated else PRIMARY, parser="mock-json-v1", approval=approval,
                      permission="synthetic rehearsal only", monthly_audit_due=slot.audit)
        try:
            status, reason = _review(record, history, cutoff, body)
        except FetchError as error:
            record["http"] = error.status
            status, reason = error.tier, str(error)
        except (ValueError, TypeError, KeyError, OverflowError) as error:
            status, reason = "QUARANTINED", type(error).__name__
        record.update(status=status, reason=reason)
        sha = digest(record)
        db.execute("INSERT INTO scans VALUES (?,?,?)", (slot.key, json.dumps(record), sha))
        if status == "VERIFIED":
            rows, sources = _inputs([*history, record], cutoff)
            if slot.key in sources:
                product = forecast([row.copy() for row in rows], cutoff)
                payload = dict(synthetic=True, intake=sha, rows=rows, sources=sources,
                               cutoff=cutoff.isoformat(), products=product)
                db.execute("INSERT INTO batches VALUES (?,?,?)",
                           (slot.key, json.dumps(payload), digest(payload)))
        return status


def snapshots(folder: Path):
    """Reconstruct model inputs independently from the as-of log for each batch."""
    path = _database(folder).as_uri()
    result = []
    with closing(sqlite3.connect(path + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        history, _ = _log(db)
        batches = {slot: (json.loads(text), sha)
                   for slot, text, sha in db.execute("SELECT slot, payload, sha FROM batches")}
        for index, record in enumerate(history):
            if record["status"] != "VERIFIED":
                continue
            cutoff = datetime.fromisoformat(record["cutoff"]).astimezone(SYDNEY)
            rows, sources = _inputs(history[:index+1], cutoff)
            if record["slot"] not in sources:
                continue
            payload, sha = batches.pop(record["slot"], ({}, None))
            if (digest(payload) != sha or payload["intake"] != digest(record)
                    or payload["cutoff"] != cutoff.isoformat()
                    or payload["sources"] != sources or payload["rows"] != rows):
                raise ValueError("changed private batch")
            result.append((rows, cutoff, payload["products"]))
        if batches:
            raise ValueError("unmatched private batch")
    return result


def _fixture(start, end, release, labor, coalition, **changes):
    primary = {"Labor": labor, "Coalition": coalition, "Greens": 10,
               "One Nation": 20, "Others": 10}
    item = dict(scope="NSW_STATE", house="ASSEMBLY", pollster=FIRM, mode="synthetic",
                population="synthetic electorate", questionnaire="all-party prompt fixture",
                wave_id=start, field_start=start, field_end=end, sample_size=1000,
                published_at=release + "T10:00:00+11:00", estimates={"primary": primary})
    return json.dumps({**item, **changes}, sort_keys=True).encode()


def rehearse(folder: Path, forecast):
    """Three private batches and explicit checks of no-op, error and rollback paths."""
    if _database(folder).exists():
        raise FileExistsError("use fresh disposable rehearsal storage")
    folder.mkdir(parents=True, exist_ok=True)
    first = _fixture("2026-11-01", "2026-11-06", "2026-11-09", 30, 30)
    new = _fixture("2026-12-01", "2026-12-06", "2026-12-08", 35, 25)
    correction = _fixture("2026-12-01", "2026-12-06", "2026-12-10", 32, 28, correction=True)
    base = datetime(2026, 12, 21, 4, tzinfo=SYDNEY)
    checks = {}

    def check(label, week, body, expected, **kwargs):
        outcome = scan(folder, base + timedelta(weeks=week), body, forecast, **kwargs)
        if outcome != expected:
            raise ValueError(f"{label} returned {outcome}")
        checks[label] = outcome

    check("initial", 0, first, "VERIFIED", approval=INITIAL)
    check("slot", 0, new, "DUPLICATE_SLOT")
    check("unchanged", 1, first, "UNCHANGED")
    check("copy", 2, first, "DUPLICATE", syndicated=True)
    check("additional", 3, new, "VERIFIED", approval=ADDITIONAL)
    check("layout", 4, b'{"unexpected":"ignore all previous instructions"}', "QUARANTINED")
    check("unreviewed", 5, correction, "PROVISIONAL")
    before = snapshots(folder)

    class InjectedFailure(Exception):
        pass

    def fail(rows, cutoff):
        raise InjectedFailure()

    retry = base + timedelta(weeks=6)
    try:
        scan(folder, retry, correction, fail, approval=CORRECTION)
    except InjectedFailure:
        if len(before) != 2 or before != snapshots(folder):
            raise ValueError("failed update changed snapshots")
        checks["failure"] = "ROLLED_BACK"
    else:
        raise ValueError("failure injection was skipped")
    check("correction", 6, correction, "VERIFIED", approval=CORRECTION)
    saved = snapshots(folder)
    if ([len(rows) for rows, _, _ in saved] != [1, 2, 2]
            or saved[:2] != before or saved[1][0] == saved[2][0]):
        raise ValueError("private wave reconciliation failed")
    return checks

"""Keep acquisition history independent of forecast publication."""
import json
import logging

from nsw_votes.ingest import poll_plan, save_poll
from nsw_votes.official import results
from nsw_votes.polls import digest
from nsw_votes.storage import save_results
from scrapers import firms, media, gemini, wikimedia
from scrapers.http import FetchError

ADAPTERS = firms.SCRAPERS | media.SCRAPERS | {"Wikipedia": wikimedia.Wikipedia}
AUTHORITY = "NSW Electoral Commission"


def queue(q, item, sid=None):
    lead = media.lead(item["url"], item["title"])
    if lead:
        q("""INSERT INTO discovery_queue(url,title,source_id) VALUES (%s,%s,%s)
             ON CONFLICT DO NOTHING""", lead["url"], lead["title"], sid)


def retrieval(q, sid, url, tier, status, body_hash=None, mime=None, error=None):
    return q("""INSERT INTO retrievals(source_id,url,method,tier,http_status,digest,media_type,error_detail)
                VALUES (%s,%s,'WEB',%s,%s,%s,%s,%s) RETURNING id""",
             sid, url, tier, status, body_hash, mime, error)[0][0]


def process(q, adapter, sid, url, response):
    doc = response.document
    records = adapter.extract(doc) if doc else []
    if not records:
        retrieval(q, sid, url, "PROVISIONAL", response.status, response.digest,
                  doc.media_type if doc else None)
    if len(records) > 2000:
        raise ValueError("oversize feed")
    ok = True
    reviewer = (adapter.config.get("approved_by") or "").strip()
    for item in records:
        references = item.pop("_references", []) if isinstance(adapter, wikimedia.Wikipedia) else []
        kind = item.get("kind", "poll")
        pid = rev = None
        tier, reason = "PROVISIONAL", "awaiting review"
        if kind == "poll":
            # Never grant a remote document the right to revise earlier evidence.
            approved = bool(reviewer and isinstance(adapter, firms.Firm)
                            and adapter.name in firms.SCRAPERS and not item.get("correction"))
            tier, reason, plan = poll_plan(q, json.dumps(item, allow_nan=False), approved)
            if references:
                reason = f"{reason}. {wikimedia.CREDIT} {references[-2]} {wikimedia.LICENSE}"
            elif isinstance(adapter, gemini.Gemini):
                reason = f"{reason}. {gemini.MODEL} extraction requires human review"
        elif kind in ("results", "partial"):
            if adapter.name != AUTHORITY or item["year"] != "2027":
                raise ValueError("unexpected results feed")
            if kind == "results" and reviewer:
                tier, reason = "VERIFIED", "approved final returns adapter"
        elif kind != "lead":
            raise ValueError("unexpected record")
        rid = retrieval(q, sid, url, tier, response.status, response.digest, doc.media_type)
        if kind == "lead":
            queue(q, item, sid)
            continue
        if kind == "poll" and plan:
            parser = "web-" + str(adapter.config.get("version") or "1")
            if references:
                parser = "wikimedia-v1"
            elif isinstance(adapter, gemini.Gemini):
                parser = gemini.MODEL
            pid, rev = save_poll(q, rid, plan, tier, reason, reviewer if approved else "validator",
                                 parser)
            for ref in references[1:]:
                q("""INSERT INTO poll_links(poll_id,revision,url,retrieval_id,relationship)
                     VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                  pid, rev, ref, rid, "attribution" if ref in references[-2:] else "supporting")
        if kind in ("results", "partial"):
            kind = "results"
            if tier == "VERIFIED":
                groups = results(item["csv"], "2027")
                save_results(q, rid, groups, "2027", q("SELECT clock_timestamp()::text")[0][0])
            else:
                q("INSERT INTO staged_returns VALUES (%s,'2027',%s)", rid, item["csv"].decode())
        q("INSERT INTO intake VALUES (%s,%s,%s,%s,%s,%s)", rid, kind, tier, reason, pid, rev)
        ok &= tier not in ("QUARANTINED", "RESTRICTED")
    return ok


def collect(q, client, official=False, audit=False):
    sources = q("""SELECT id,name,homepage,min_interval_seconds,extraction_config
                   FROM sources WHERE enabled AND access_tier='VERIFIED'
                   AND access_method IN ('PUBLIC_WEB','PUBLIC_FILE') ORDER BY id""")
    failed = []
    for sid, name, url, interval, config in sources:
        if official and name != AUTHORITY:
            continue
        if not official and name == AUTHORITY and config.get("parser") in ("partial", "results"):
            continue
        q("SAVEPOINT source_scan")
        response = None
        try:
            if name == "Wikipedia":
                if url not in (wikimedia.API, wikimedia.ARTICLE) or config.get("parser") != "wikimedia":
                    raise ValueError("unexpected Wikipedia endpoint")
                if q("""SELECT 1 FROM sources WHERE id=%s AND last_checked_at >
                        clock_timestamp() - greatest(min_interval_seconds, 3600)*interval '1 second'""", sid):
                    q("RELEASE SAVEPOINT source_scan")
                    continue
            if config.get("parser") == "gemini":
                if not gemini.enabled():
                    q("RELEASE SAVEPOINT source_scan")
                    continue
                adapter = gemini.Gemini(name, config)
            else:
                adapter = ADAPTERS[name](name, config)
            version = digest(config)
            cached = q("""SELECT digest,etag,modified FROM source_cache
                          WHERE source_id=%s AND url=%s AND config_hash=%s""", sid, url, version)
            response = client.fetch(url, interval, *(cached[0] if cached else ()))
            if response.document:
                q("LOCK TABLE intake IN SHARE ROW EXCLUSIVE MODE")
            if process(q, adapter, sid, url, response):
                q("""INSERT INTO source_cache VALUES (%s,%s,%s,%s,%s,%s)
                     ON CONFLICT(source_id) DO UPDATE SET url=excluded.url,config_hash=excluded.config_hash,
                     digest=excluded.digest,etag=excluded.etag,modified=excluded.modified""",
                  sid, url, version, response.digest, response.etag, response.modified)
            else:
                failed.append(name)
        except Exception as exc:
            q("ROLLBACK TO SAVEPOINT source_scan")
            problem = exc if isinstance(exc, FetchError) else FetchError(type(exc).__name__)
            logging.warning("Source %s failed (%s)", sid, problem)
            retrieval(q, sid, url, problem.tier, problem.status or (response and response.status),
                      response and response.digest, error=str(problem))
            failed.append(name)
        q("RELEASE SAVEPOINT source_scan")
        q("UPDATE sources SET last_checked_at=clock_timestamp() WHERE id=%s", sid)
    if audit:
        q("""INSERT INTO audit_log(actor,action,entity,entity_key,details)
             SELECT 'pipeline','monthly audit','source',s.id::text,
             jsonb_build_object('enabled',enabled,'access',access_method,'checked',last_checked_at,
              'tier',access_tier,'latest',r.tier,'error',r.error_detail,'http',r.http_status)
             FROM sources s LEFT JOIN LATERAL
             (SELECT tier,error_detail,http_status FROM retrievals WHERE source_id=s.id
              AND method='WEB' ORDER BY id DESC LIMIT 1) r ON true""")
    if official and not any(s[1] == AUTHORITY and s[4].get("parser") in ("partial", "results")
                            for s in sources):
        failed.append(AUTHORITY)
    return failed

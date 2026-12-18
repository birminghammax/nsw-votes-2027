"""Import an authorised local file. No HTTP requests or published outputs."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from . import official
from .polls import assess, digest, timestamp
from .storage import database, save_boundaries, save_census, save_results


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def poll_plan(q, raw, reviewed):
    try:
        data = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError):
        return "QUARANTINED", "invalid JSON layout", None
    tier, reason, p = assess(data)
    if not p:
        return tier, reason, None
    pollster = q("SELECT id FROM sources WHERE lower(name)=lower(%s) AND category='pollster'", p["pollster"])
    if len(pollster) != 1:
        return "QUARANTINED", "unregistered pollster", None
    if p["district"] and not q("SELECT 1 FROM electorates WHERE boundary_code='NSW-2021' AND name=%s",
                               p["district"]):
        return "QUARANTINED", "unknown district", None
    if tier == "VERIFIED" and not reviewed:
        tier, reason = "PROVISIONAL", "awaiting authorised review"
    firm = pollster[0][0]
    # Outlets can publish at different times. Supplying a previously missing
    # publication timestamp, however, changes the evidence available for backtests.
    evidence = {k: v for k, v in p.items() if k not in {"wave", "published_at", "pollster"}}
    evidence["dated"] = p["published_at"] is not None
    content = digest(evidence)
    waves = q("""SELECT id FROM polls WHERE pollster=%s AND wave_key=%s AND house=%s""",
              firm, p["wave"], p["house"])
    pid = waves[0][0] if waves else None
    revision = 1
    if pid is None and data.get("correction"):
        return "QUARANTINED", "correction has no matching original", None
    if pid is None and p["field_start"] and p["field_end"]:
        possible = q("""SELECT 1 FROM polls a JOIN poll_revisions b ON a.id=b.poll_id
                        WHERE pollster=%s AND house=%s AND district IS NOT DISTINCT FROM %s
                        AND field_start=%s AND field_end=%s AND population IS NOT DISTINCT FROM %s
                        AND questions->>'questionnaire' IS NOT DISTINCT FROM %s LIMIT 1""",
                     firm, p["house"], p["district"], p["field_start"], p["field_end"],
                     p["population"], p["questionnaire"])
        if possible:
            return "QUARANTINED", "ambiguous wave identity", None
    duplicate = False
    if pid is not None:
        history = q("SELECT revision,content_hash FROM poll_revisions WHERE poll_id=%s ORDER BY revision DESC", pid)
        for n, existing in history:
            if existing == content:
                revision, duplicate = n, True
                reason = "supporting report"
                break
        else:
            if not (data.get("correction") and reviewed and tier == "VERIFIED"):
                return "QUARANTINED", "conflicting reports require a reviewed correction", None
            revision = history[0][0] + 1
            reason = "reviewed correction"
    return tier, reason, (firm, pid, revision, duplicate, content, p, data.get("url"))


def save_poll(q, rid, plan, tier, reason, reviewer, parser="manual-v1"):
    firm, pid, revision, duplicate, content, p, url = plan
    if pid is None:
        pid = q("""INSERT INTO polls(pollster,wave_key,jurisdiction,house,boundary_code,district)
                   VALUES (%s,%s,'NSW_STATE',%s,%s,%s) RETURNING id""",
                firm, p["wave"], p["house"], "NSW-2021" if p["district"] else None, p["district"])[0][0]
    if not duplicate:
        q("""INSERT INTO poll_revisions(poll_id,revision,published_at,field_start,field_end,sample_size,
             effective_size,sponsor,mode,population,weighting,undecided_method,preference_method,
             overlap_group,questions,estimates,parser_version,change_reason,primary_retrieval,content_hash)
             VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
          pid, revision, p["published_at"], p["field_start"], p["field_end"], p["sample_size"],
          p["effective_size"], p["sponsor"], p["mode"], p["population"], p["weighting"],
          p["undecided_method"], p["preference_method"], p["overlap_group"],
          json.dumps({"questionnaire": p["questionnaire"], "partial": p["partial"]}),
          json.dumps(p["estimates"]), parser, reason, rid, content)
    if not duplicate or (tier == "VERIFIED" and q(
        """SELECT tier FROM reviews WHERE poll_id=%s AND revision=%s ORDER BY id DESC LIMIT 1""",
        pid, revision)[0][0] == "PROVISIONAL"):
        q("INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES (%s,%s,%s,%s,%s)",
          pid, revision, tier, reviewer, reason)
    if url:
        q("""INSERT INTO poll_links(poll_id,revision,url,retrieval_id,relationship)
             VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
          pid, revision, url, rid, "supporting" if duplicate else "primary")
    return pid, revision


def load(q, kind, raw, source, *, year=None, available=None, reviewer=None):
    q("LOCK TABLE intake IN SHARE ROW EXCLUSIVE MODE")
    registered = q("SELECT id,access_tier,access_method FROM sources WHERE name=%s", source)
    official.require(registered, "source is not registered")
    sid, status, method = registered[0]
    key = sha256(raw).hexdigest()
    plan = None
    url = None
    if method == "BLOCKED" or status in {"RESTRICTED", "QUARANTINED", "EXCLUDED"}:
        tier, reason = ("RESTRICTED" if method == "BLOCKED" else status), "source access decision"
    elif kind == "poll":
        tier, reason, plan = poll_plan(q, raw, bool(reviewer))
        url = plan[-1] if plan else None
    else:
        official.require(reviewer, "official uploads require named review")
        official.require(source == ("ABS" if kind == "census" else "NSW Electoral Commission"),
                         "incorrect authority")
        if kind == "results":
            url = official.RESULTS[year]
            plan = official.results(raw, year)
        elif kind == "boundaries":
            url = official.MAPS
            names = {r[0] for r in q("SELECT name FROM electorates WHERE boundary_code='NSW-2021'")}
            plan = official.boundaries(raw, names)
        elif kind == "census":
            url = official.ABS
            plan = official.census(raw)
        else:
            raise ValueError("unknown dataset")
        if kind != "boundaries":
            # Without an earlier verified release date, use first observed availability.
            available = timestamp(available) if available else datetime.now(timezone.utc).isoformat()
        if q("""SELECT 1 FROM retrievals r JOIN intake i ON i.retrieval_id=r.id
                WHERE r.source_id=%s AND digest=%s AND kind=%s AND i.tier='VERIFIED'""", sid, key, kind):
            return "VERIFIED", "already imported"
        tier, reason = "VERIFIED", "reviewed manual import"
    rid = q("""INSERT INTO retrievals(source_id,url,method,digest,tier)
               VALUES (%s,%s,'UPLOAD',%s,%s) RETURNING id""", sid, url, key, tier)[0][0]
    pid = revision = None
    actor = reviewer or "validator"
    if plan is not None:
        if kind == "poll":
            pid, revision = save_poll(q, rid, plan, tier, reason, actor)
        elif kind == "results":
            save_results(q, rid, plan, year, available)
        elif kind == "census":
            save_census(q, rid, plan, available)
        else:
            save_boundaries(q, rid, plan)
    q("INSERT INTO intake VALUES (%s,%s,%s,%s,%s,%s)", rid, kind, tier, reason, pid, revision)
    q("INSERT INTO audit_log(actor,action,entity,entity_key,details) VALUES (%s,'import',%s,%s,%s)",
      actor, kind, str(rid), json.dumps({"tier": tier, "reason": reason}))
    return tier, reason


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["poll", "results", "boundaries", "census", "register"])
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--source")
    parser.add_argument("--year", choices=official.RESULTS)
    parser.add_argument("--available-at")
    parser.add_argument("--reviewer", type=str.strip)
    parser.add_argument("--postgres", action="store_true", help="use DATABASE_URL instead of local PGlite")
    args = parser.parse_args()
    with database(postgres=args.postgres) as q:
        if args.kind == "register":
            for row in q("SELECT name,access_tier,access_method FROM sources ORDER BY name"):
                print(*row)
            return
        if not args.file or (args.kind == "results" and not args.year) or (args.kind == "poll" and not args.source):
            parser.error("supply a file, --year for results and --source for polls")
        raw = args.file.read_bytes()
        if "tests" in args.file.resolve().parts or raw[:16].startswith(b"SYNTHETIC"):
            parser.error("test fixtures are forbidden")
        source = args.source or ("ABS" if args.kind == "census" else "NSW Electoral Commission")
        outcome = load(q, args.kind, raw, source, year=args.year,
                       available=args.available_at, reviewer=args.reviewer)
    print(*outcome)
    if outcome[0] != "VERIFIED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()

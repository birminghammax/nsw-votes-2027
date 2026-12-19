"""Private, JSON-serialisable intake. The caller owns durable storage and publication."""
from copy import deepcopy
from datetime import date, datetime
import re

import httpx

from nsw_votes.polls import digest
from scrapers.http import Collector, FetchError

from .feeds import (AUGUST, DEMOS_CREDIT, FIRMS, GROUPS, RSS, SYDNEY, TRACKER, TRACKER_CREDIT,
                    check, citation, day, demos_poll, ledger, releases, stamp, tracker_poll)

# Original report dates remain the weighting clock. Earlier source dates, where
# known, are distinct. Unresolved fieldwork dates stay null in the reviewed seed.
_SEED = {
    ("DemosAU", "2026-08-30"): ("2026-08-19", "2026-08-26", "2026-08-30", AUGUST),
    ("DemosAU", "2026-11-16"): ("2026-11-04", "2026-11-11", "2026-11-16",
        "https://demosau.com/news/minns-labor-retains-edge-despite-softening-primary/"),
    ("Newspoll", "2026-12-07"): ("2026-11-30", "2026-12-03", "2026-12-06",
        "https://www.theaustralian.com.au/nation/politics/newspoll-one-nation-hits-record-high-"
        "in-nsw-as-chris-minns-labor-face-reelection-fight/news-story/3f1da209f35761af71f5c30a9ca6ed4e"),
    ("Resolve", "2026-12-15"): (None, None, "2026-12-10",
        "https://www.brisbanetimes.com.au/politics/nsw/coalition-one-nation-tied-on-"
        "preferences-in-three-horse-race-with-nsw-labor-20261210-p61l38.html"),
    ("Morgan", "2026-12-15"): ("2026-12-08", None, "2026-12-11",
        "https://www.roymorgan.com/findings/10421-new-south-wales-state-voting-intention-december-2026"),
}


def seed(reviewed_2027_rows):
    """Import the private benchmark intact, including superseded historical observations."""
    data = dict(schema=1, waves=[], observations=[], review=[], heads={}, checks=[],
                checked_at=None, attempted_at=None, successful=False, changed=False,
                accepted=0, failed_sources=0, quarantined=0)
    keys = set()
    for row in reviewed_2027_rows:
        reported, firm, a, c, g, tpp, n, on = row
        check((firm, day(reported)) not in keys, "duplicate seed")
        keys.add((firm, reported))
        start, end, published, url = _SEED.get((firm, reported), (None, None, reported, None))
        data["waves"].append(dict(
            wave=f"{firm}/{reported}", revision=1, source="benchmark", row=list(row),
            firm=firm, published=published, reported=reported, url=url, start=start, end=end,
            credit=DEMOS_CREDIT if firm == "DemosAU" else None, retrieved_at=None,
        ))
    return data


def _active(state, now, *, include_withdrawn=False):
    stamp(now)
    today = now.astimezone(SYDNEY).date()
    check(state["schema"] == 1, "unknown collection state")
    latest = {}
    for wave in state["waves"]:
        if wave["retrieved_at"] and datetime.fromisoformat(wave["retrieved_at"]) > now:
            continue
        latest[wave["wave"]] = wave
    return sorted((w for w in latest.values() if (include_withdrawn or not w.get("withdrawn"))
                   and 0 <= (today - date.fromisoformat(w["reported"])).days <= 120),
                  key=lambda w: w["reported"])


def rows(state, aware_datetime):
    """Pass 4b rows in original units and original order within each report day."""
    return [w["row"].copy() for w in _active(state, aware_datetime)]


def sources(state, aware_datetime):
    """Public citations. Never interpolate arbitrary outlet names, text or URLs."""
    result = []
    for w in _active(state, aware_datetime):
        check(w["firm"] in FIRMS.values() and w["credit"] in (None, DEMOS_CREDIT, TRACKER_CREDIT),
              "unknown attribution")
        result.append(dict(pollster=w["firm"], published=day(w["published"]), reported=day(w["reported"]),
                           url=citation(w["url"]) if w["url"] else None, credit=w["credit"]))
    return result


def _fields(p):
    return p["start"], p["end"]


def poll_inputs(state, aware_datetime):
    """Public aggregate facts only, aligned one-for-one with sources()."""
    facts = []
    for wave in _active(state, aware_datetime):
        _, _, labor, coalition, greens, _, sample, on = wave["row"]
        residual = 100 - labor - coalition - greens - on
        facts.append(dict(start=wave["start"], end=wave["end"], sample=sample,
                          percentages=[labor, coalition, greens, on, residual]))
    return facts


def _match(a, b):
    """Same-firm overlapping fieldwork or report date may indicate a shared sample."""
    if a["firm"] != b["firm"]:
        return False
    if a["published"] == b["published"] or a.get("reported") == b["published"]:
        return True
    if all(_fields(a)) and all(_fields(b)):
        return a["start"] <= b["end"] and b["start"] <= a["end"]
    if b["start"] and b["start"] > a["published"] or a["start"] and a["start"] > b["published"]:
        return False
    # A small number of frozen records have no exact fieldwork. Do not add
    # another sample from this firm without enough information to separate it.
    return abs((date.fromisoformat(a["published"]) - date.fromisoformat(b["published"])).days) <= 10


def _model_row(p, reported):
    a, c, g, on, _ = (p["primary"][k] for k in GROUPS)
    return [reported, p["firm"], a, c, g, p["tpp"], p["sample"], on]


def _conflict(a, b):
    return (bool(a.get("withdrawn")) != bool(b.get("withdrawn"))
            or a["sample"] != b["sample"] or a["primary"] != b["primary"]
            or (a["tpp"] is not None and b["tpp"] is not None and a["tpp"] != b["tpp"]))


def _withdrawal(state, item, generated, now):
    """Only explicit exclusions on prior authoritative records can withdraw a wave.

    A missing row, truncated response, or vanished RSS item is never a retraction.
    """
    origin = item.get("id")
    linked = next((o["wave"] for o in reversed(state["observations"])
                   if o["source"] == TRACKER and o["origin"] == origin), None)
    for w in _active(state, now, include_withdrawn=True):
        if w["source"] == TRACKER and w["origin"] == origin:
            check(FIRMS[item["pollster"]] == w["firm"] and item["population"] == "nsw-electors"
                  and _fields(w) == (item["fieldwork_start"], item["fieldwork_end"])
                  and isinstance(item.get("exclusion_reason"), str) and item["exclusion_reason"].strip(),
                  "unconfirmed exclusion")
            return dict(w, generated=generated, withdrawn=True)
        # An outlet copy cannot retract a benchmark, direct release or other
        # tracker record. Flag the disagreement while the wave is still active.
        check(w["wave"] != linked or w.get("withdrawn"), "exclusion on linked report")
    return None


def _merge(state, p, now, prior_head):
    observations = state["observations"]
    matches = [v for v in observations
               if (v["source"], v["origin"]) == (p["source"], p["origin"])]
    previous = matches[-1] if matches else None
    if previous:
        check(previous["firm"] == p["firm"] and _fields(previous) == _fields(p),
              "changed survey identity")
    current = [w for w in _active(state, now, include_withdrawn=True) if _match(w, p)]
    check(len(current) <= 1, "multiple possible waves")
    old = current[0] if current else None
    check(not previous or (old and previous["wave"] == old["wave"]), "unmatched prior survey")
    reported = old["reported"] if old else p["published"]
    row = _model_row(p, reported)
    key = old["wave"] if old else f'{p["firm"]}/{reported}'
    action = "new"
    if old:
        before = old["row"]
        same = (before[2:5] == row[2:5] and before[6:] == row[6:]
                and (before[5] == row[5] or None in (before[5], row[5])))
        if same and bool(old.get("withdrawn")) == bool(p.get("withdrawn")):
            action = "duplicates"
        else:
            # A later edition of the *same* trusted record may correct a survey.
            # A conflicting outlet, reused ID or earlier feed cannot replace it.
            retry = p.get("withdrawn") and any(
                issue["source"] == p["source"] and issue["record"] == p["origin"]
                and issue["body_sha256"] == p["body_sha256"]
                and issue["reason"] == "withdrawal leaves no polling evidence"
                for issue in state["review"])
            check(previous and previous["generated"] < p["generated"]
                  and (retry or not prior_head or prior_head < p["generated"])
                  and not p["uncertain"] and (old["source"] == "benchmark" or
                  (old["source"], old["origin"]) == (p["source"], p["origin"])),
                  "conflicting or unconfirmed revision")
            action = "revised"
    else:
        check(not p["uncertain"], "uncertain fieldwork")
    if action != "duplicates":
        # Respect the public aggregate contract. If the final eligible wave is
        # withdrawn there is no forecast to fit. Keep the old snapshot and flag
        # the problem, then reconsider on the next scan with replacement evidence.
        count = len(_active(state, now))
        if p.get("withdrawn"):
            check(count > 1, "withdrawal leaves no polling evidence")
        elif not old or old.get("withdrawn"):
            check(count < 150, "source count exceeds public schema")
        state["waves"].append(dict(
            p, wave=key, revision=old["revision"] + 1 if old else 1, row=row,
            retrieved_at=now.isoformat(), reported=reported,
        ))
    # Keep complementary outlet metadata (e.g. 2PP, inferred or disputed dates)
    # and revision evidence privately, without treating it as another interview.
    identity = digest({k: v for k, v in p.items() if k not in
                       ("generated", "body_sha256", "wave", "revision", "row", "retrieved_at", "reported")})
    if not previous or previous["identity"] != identity:
        observations.append(dict(p, identity=identity, wave=key, retrieved_at=now.isoformat()))
    return action


def _reason(error):
    # Exception details from untrusted HTML/JSON can contain text or URLs.
    if isinstance(error, FetchError):
        return f"{error.tier} HTTP {error.status or 'unavailable'}"
    if type(error) is ValueError and re.fullmatch(r"[A-Za-z0-9 /-]{1,80}", str(error)):
        return str(error)
    return type(error).__name__


def _review(state, stats, error, identifier):
    stats["quarantined"] += 1
    issue = dict(source=stats["source"], record=identifier, reason=_reason(error),
                 body_sha256=stats.get("sha256"))
    if not any(all(entry.get(k) == v for k, v in issue.items()) for entry in state["review"]):
        state["review"].append(dict(issue, seen=state["attempted_at"]))


def _read(state, stats, now, fetch):
    source = stats["source"]
    response = fetch(source)
    stats["sha256"] = response.digest
    generated, items = (ledger if source == TRACKER else releases)(response.document, now)
    head = state["heads"].get(source)
    check(not head or generated >= head, "source date moved backwards")
    stats["generated"] = generated
    entries = []
    for index, item in enumerate(items):
        try:
            if source == RSS:
                p = demos_poll(item, generated, now, fetch)
            elif item["eligible_for_average"] is False:
                p = _withdrawal(state, item, generated, now)
            else:
                p = tracker_poll(item, generated, now)
            if p:
                entries.append(dict(p, body_sha256=response.digest))
        except Exception as error:
            _review(state, stats, error, str(index))
            if isinstance(error, (FetchError, OSError, httpx.HTTPError)):
                stats.update(status="failed", reason=_reason(error))
    if stats["quarantined"] == len(items):
        stats.update(status="failed", reason="all records unreadable")
    stats["matched"] = len(entries)
    if stats["status"] == "ok":
        state["heads"][source] = generated
    return entries


def _scan(previous, now, collector):
    check(not previous["attempted_at"] or datetime.fromisoformat(previous["attempted_at"]) <= now,
          "out of order scan")
    state = deepcopy(previous)
    state.update(checks=[], attempted_at=now.isoformat())
    entries = []
    for source in (RSS, TRACKER):
        stats = dict(source=source, status="ok", reason=None, new=0, revised=0,
                     duplicates=0, quarantined=0, matched=0)
        state["checks"].append(stats)
        try:
            polls = _read(state, stats, now, lambda url: collector.fetch(url, 1))
        except Exception as error:
            stats.update(status="failed", reason=_reason(error))
            if not isinstance(error, (FetchError, OSError, httpx.HTTPError)):
                _review(state, stats, error, "document")
            continue
        entries.extend((p, stats) for p in polls)

    # A replacement can make a simultaneous withdrawal of the last survey safe.
    for p, stats in sorted(entries, key=lambda entry: bool(entry[0].get("withdrawn"))):
        try:
            # Reject both sides of an ambiguous first report, irrespective of
            # row order. A syndicated release with identical values is harmless.
            check(not any(p is not q and (_match(p, q) or (p["source"], p["origin"]) ==
                           (q["source"], q["origin"])) and (_conflict(p, q) or _fields(p) != _fields(q))
                          for q, _ in entries), "conflicting simultaneous reports")
            action = _merge(state, p, now, previous["heads"].get(p["source"]))
            stats[action] += 1
        except ValueError as error:
            _review(state, stats, error, p["origin"])

    state["failed_sources"] = sum(s["status"] == "failed" for s in state["checks"])
    state["successful"] = state["failed_sources"] < len(state["checks"])
    if state["successful"]:
        state["checked_at"] = now.isoformat()
    state["changed"] = rows(previous, now) != rows(state, now)
    state["accepted"] = sum(s["new"] + s["revised"] for s in state["checks"])
    state["quarantined"] = sum(s["quarantined"] for s in state["checks"])
    return state


def collect(previous_state, aware_datetime, *, collector=None):
    """Return a new private state. Do not age the published forecast on quiet scans."""
    stamp(aware_datetime)
    now = aware_datetime.astimezone(SYDNEY)
    if collector is not None:
        return _scan(previous_state, now, collector)
    with httpx.Client(timeout=15, trust_env=False) as client:
        return _scan(previous_state, now, Collector(client))

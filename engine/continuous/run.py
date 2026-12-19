"""Recover unfinished work, checkpoint collection, then release only verified data."""
from datetime import datetime, timedelta
from hashlib import sha256
import os

from auto_model import forecast, polling_average
from auto_poll import collect, poll_inputs, rows, sources
from pipeline.schedule import SYDNEY
from .bootstrap import mean
from .calendar import CLOSE, window
from .transport import encode, fingerprint


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def confirm(archive, old, release, expected_hash, expected_inputs):
    try:
        require(release["hash"] == expected_hash, "unexpected publication digest")
        require(release.get("pollInputs") == expected_inputs, "unexpected poll metadata")
        archive.verify_retry(release)
    except Exception:
        archive.request("/rollback", {"id": release["id"]})
        require(archive.current() == old, "rollback pointer mismatch")
        archive.verify_retry(old)
        print("::error::Previous forecast restored and verified")
        raise
    archive.request("/confirm", {"id": release["id"]})
    require(archive.current() == release, "confirmation mismatch")


def finish(archive, state, release):
    work = state["waiting"]
    state["retry_partial"] = bool(release["partial"] and not work.get("retry"))
    if "receipt" in work:
        state.setdefault("receipts", {})[release["hash"]] = dict(
            checked=release["checked"], updated=release["updated"], **work)
    state.update(slot=state["waiting"]["slot"], waiting=None, published=release["hash"])
    archive.save(state)
    print("Verified live", release["version"], release["hash"], "checked", release["checked"])


def publish(archive, state, old, inputs, solve, clock):
    work = state["waiting"]
    polls = state["polls"]
    checked = polls["checked_at"]
    expected = work.get("hash", state["published"])
    if old["checked"] == checked and old["hash"] == expected:
        # The previous runner exited after promotion but before saving its receipt.
        archive.verify_retry(old)
        finish(archive, state, old)
        return
    require(old["hash"] == state["published"], "unexpected data service revision")
    update = dict(checked=checked, partial=bool(polls["failed_sources"] or polls["quarantined"]))
    if polls["changed"]:
        at = datetime.fromisoformat(checked).astimezone(SYDNEY)
        cohort = rows(polls, at)
        cutoff = at.date().isoformat()
        study, receipt = solve(inputs, cohort, cutoff)
        raw = encode(study)
        expected = sha256(raw).hexdigest()
        require(receipt["aggregate"] == expected and receipt["evidence"] == fingerprint(cohort)
                and receipt["average"] == polling_average(cohort, cutoff)
                and study["cutoff"] == cutoff, "unreconciled run")
        require(expected != old["hash"], "changed evidence produced old study")
        print("Validated", len(cohort), "surveys,", len(study["settings"]), "settings,",
              len(study["districts"]), "districts,", study["draws"], "draws per setting")
        update.update(updated=clock().isoformat(), sources=sources(polls, at),
                      pollInputs=poll_inputs(polls, at),
                      average=mean(receipt["average"]), aggregate=raw.decode())
        work.update(hash=expected, receipt=receipt, commit=os.getenv("GITHUB_SHA"))
        archive.save(state)
    require(clock() < CLOSE, "polling closed before promotion")
    release = archive.publish(old, update)
    confirm(archive, old, release, expected, update.get("pollInputs", old.get("pollInputs")))
    finish(archive, state, release)


def run(archive, inputs, *, manual=False, scan=collect, solve=forecast,
        clock=lambda: datetime.now(SYDNEY)):
    """Verify production and signal whether this slot needs a partial-source retry."""
    now = clock()
    due, upcoming = window(now)
    print("Sydney", now.isoformat(), "next collection", upcoming and upcoming.isoformat())
    state, pending = archive.load()
    require(state is not None, "uninitialised intake")
    old = archive.current()
    if pending:
        # Only one runner is active. Return an interrupted promotion to its last
        # verified pointer first, then recover the exact checkpoint below.
        archive.request("/rollback", {"id": pending})
        old = archive.current()
        archive.verify_retry(old)
    if now >= CLOSE:
        print("Election polling closed")
        return False
    slot = due.isoformat() if due else None
    work = state["waiting"]
    # A later slot can repair a bad checkpoint with newer evidence. Never drop
    # the accepted revision when the failed run is resumed or superseded.
    refresh = work and slot and (work["slot"] or "") < slot and old["checked"] != state["polls"]["checked_at"]
    if work and not refresh:
        print("Recovering checkpoint", state["waiting"]["slot"])
        publish(archive, state, old, inputs, solve, clock)
        old = archive.current()
        manual = False
    require(old["hash"] == state["published"], "unexpected live release")
    retry = bool(due and not manual and state.get("retry_partial") and state["slot"] == slot
                 and now - datetime.fromisoformat(old["checked"]) >= timedelta(minutes=15))
    if not manual and not retry and (not due or (state["slot"] and state["slot"] >= slot)):
        archive.verify_retry(old)
        print("Live health check passed. No collection due.", old["version"])
        return bool(due and state.get("retry_partial"))
    dirty = bool(state.get("dirty") or refresh and state["polls"]["changed"])
    polls = scan(state["polls"], now)
    polls["changed"] = polls["changed"] or dirty
    state["polls"] = polls
    for check in polls["checks"]:
        print(check["source"], check["status"], "new", check["new"], "revised", check["revised"],
              "duplicates", check["duplicates"], "isolated", check["quarantined"])
    if polls["failed_sources"] or polls["quarantined"]:
        print("::warning::Some sources or releases require attention. Private diagnostics retained.")
    state["dirty"] = polls["changed"] and not polls["successful"]
    # Consume the retry even when both sources are unavailable. A failed first
    # attempt, in contrast, leaves the slot open for normal catch-up.
    if retry:
        state["retry_partial"] = False
    state["waiting"] = None
    if polls["successful"]:
        state["waiting"] = {"slot": slot, "retry": retry}
    # Checkpoint separately. Neither a forecasting failure nor a deployment
    # failure can lose a correction or count it twice on the next invocation.
    archive.save(state)
    require(polls["successful"], "all sources failed, check not advanced")
    publish(archive, state, old, inputs, solve, clock)
    return bool(due and state.get("retry_partial"))

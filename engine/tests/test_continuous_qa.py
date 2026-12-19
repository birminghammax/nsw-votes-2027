"""Independent failure injection. No live sources, accounts, secrets or publication."""
from base64 import b64encode
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json

import httpx
import pytest
from cryptography.exceptions import InvalidTag

import auto_model
from auto_poll import rows, seed
from continuous.calendar import CLOSE, FIRST, slots, window
from continuous.replay import check_poll_metadata
from continuous.run import run
from continuous.transport import Archive, encode, fingerprint
import path_a
from pipeline.schedule import SYDNEY
from test_auto_model import fixture
from test_auto_poll import ledger, poll, run as read_fixtures


START = datetime(2026, 12, 21, 4, tzinfo=SYDNEY)
WEEK = timedelta(days=7)


def test_campaign_calendar_and_catchup_from_utc():
    assert window(START - timedelta(seconds=1)) == (None, START)
    assert START.astimezone(timezone.utc).isoformat() == "2026-12-20T17:00:00+00:00"
    assert window(datetime.fromisoformat("2026-12-23T10:32:00Z")) == (START, START + WEEK)
    schedule = [t for i in range((CLOSE.date() - FIRST).days + 1)
                for t in slots(FIRST + timedelta(days=i))]
    assert len(schedule) == len(set(schedule)) == 6 + 28 + 13 * 4
    from pathlib import Path
    public = Path(__file__).resolve().parents[2] / "frontend/continuous/calendar.json"
    assert json.loads(public.read_bytes()) == dict(close=CLOSE.isoformat(),
                                                  slots=[t.isoformat() for t in schedule])
    assert all(t.weekday() == 0 and t.hour == 4 for t in schedule[:6])
    assert [t.day for t in schedule[6:34]] == list(range(1, 29))
    assert all(t.hour == 4 for t in schedule[6:34])
    assert [t.hour for t in schedule[34:82]] == [4, 10, 16, 22] * 12
    assert max(schedule) < CLOSE and window(CLOSE) == (None, None)
    for t in schedule:
        assert window(t.astimezone(timezone.utc))[0] == t
        assert window(t - timedelta(seconds=1))[1] == t
    with pytest.raises(ValueError, match="timezone"):
        window(START.replace(tzinfo=None))


class InMemory:
    """A failed runner loses all local variables. Only committed copies survive."""

    def __init__(self):
        self.head = dict(id="fixture", hash="a" * 64, checked=None,
                         version="fixture", updated="2026-12-18")
        self.state = dict(polls=seed([]), published=self.head["hash"], slot=None, waiting=None)
        self.pending = self.fail = None
        self.updates, self.requests, self.verified = [], [], []

    def load(self):
        return deepcopy(self.state), self.pending

    def save(self, state):
        assert self.pending is None
        self.state = json.loads(json.dumps(state, allow_nan=False))

    def current(self):
        return deepcopy(self.head)

    def publish(self, old, update):
        assert self.current() == old and self.pending is None
        if self.fail == "write":
            raise OSError("write unavailable")
        self.updates.append(deepcopy(update))
        self.before, self.pending = old, str(len(self.updates))
        self.head = dict(old, id=self.pending, checked=update["checked"], partial=update["partial"])
        if "aggregate" in update:
            study = json.loads(update["aggregate"])
            self.head.update(hash=fingerprint(study), version=study["version"], updated=update["updated"],
                             pollInputs=deepcopy(update["pollInputs"]))
            if self.fail == "lost-metadata":
                self.head.pop("pollInputs")
        if self.fail == "lost-response":
            raise OSError("lost response")
        if self.fail == "wrong-hash":
            self.head["hash"] = "0" * 64
        return self.current()

    def request(self, path, body):
        assert self.pending and body == {"id": self.pending}
        self.requests.append(path)
        self.pending = None
        if path == "/rollback":
            self.head = self.before
        else:
            assert path == "/confirm"
            if self.fail == "lost-confirm":
                raise OSError("lost confirmation")

    def verify_retry(self, release):
        assert release == self.current()
        if self.fail == "stale-page" and self.pending:
            raise ValueError("stale page")
        self.verified.append(release["id"])


def intake(*items, offline=False):
    def scan(state, now):
        if offline:
            return read_fixtures(None, state=state, feed=None, now=now)
        return read_fixtures(ledger(*items, generated=(now - timedelta(hours=1)).isoformat()),
                             state=state, now=now)
    return scan


def unexpected(*args):
    pytest.fail("unexpected scan or simulation")


def fast_model(inputs, cohort, day):
    """A small stub for crash testing. Uses the real Path A polling average."""
    assert inputs is None
    study = dict(cutoff=day, version="test-" + fingerprint(cohort)[:16], districts=[],
                 settings={}, draws=0)
    receipt = dict(average=auto_model.polling_average(cohort, day), aggregate=fingerprint(study),
                   evidence=fingerprint(cohort))
    return study, receipt


def test_delayed_execution_quiet_week_and_partial_failure(monkeypatch):
    db = InMemory()
    delayed = START + timedelta(hours=31)
    run(db, None, clock=lambda: START - timedelta(minutes=5), scan=unexpected, solve=unexpected)
    assert db.state["slot"] is None and not db.updates
    split = dict(alp=31, lnp=25, grn=12, onp=21, others=11)
    first = poll(primaries=split)
    second = poll("redbridge", primaries=split)
    copy = dict(first, id="second-outlet")
    invalid = poll("essential", sample_size=None)
    # Exercise two real HTTP adapters with in-memory responses. Only one source
    # succeeds. All accepted observations enter one model invocation.
    def partial(state, when):
        return read_fixtures(ledger(first, copy, second, invalid), state=state, feed=None, now=when)

    # Tiny, entirely invented district inputs exercise the real OPV model. A
    # production bundle always enforces 50,000 draws and a pinned input digest.
    for module in (auto_model, auto_model.exp, path_a):
        monkeypatch.setattr(module, "N", 500)
    monkeypatch.setattr(auto_model, "_inputs", lambda _: fixture())
    run(db, None, clock=lambda: delayed, scan=partial)
    assert db.state["slot"] == START.isoformat() and db.current()["partial"]
    assert db.state["polls"]["quarantined"] == 1
    assert len(db.updates) == 1 and len(rows(db.state["polls"], delayed)) == 2
    published = db.updates[0]
    assert published["average"] == pytest.approx([.31, .25, .12, .21, .11])
    assert [s["pollster"] for s in published["sources"]] == ["Resolve", "RedBridge"]
    assert published["pollInputs"] == [
        dict(start="2026-12-01", end="2026-12-06", sample=1300, percentages=[31, 25, 12, 21, 11]),
    ] * 2
    study = json.loads(published["aggregate"])
    receipt = db.state["receipts"][db.current()["hash"]]["receipt"]
    assert receipt["evidence"] == fingerprint(rows(db.state["polls"], delayed))
    assert all(err <= 1e-10 for err in receipt["reconciliation"].values())
    assert len(study["districts"]) == 93 and len(study["settings"]) == 72
    assert all(sum(m["outcomes"]) == 500 and sum(m["seats"]) == pytest.approx(93)
               for m in study["matrices"])
    assert not any(k in published for k in ("receipt", "observations", "polls", "waves"))
    run(db, None, clock=lambda: delayed + timedelta(minutes=1), scan=unexpected, solve=unexpected)
    assert len(db.updates) == 1
    old = db.current()
    run(db, None, clock=lambda: START + WEEK, scan=intake(first, second), solve=unexpected)
    assert db.current()["checked"] != old["checked"] and not db.current()["partial"]
    assert set(db.updates[-1]) == {"checked", "partial"}
    assert all(db.current()[k] == old[k] for k in ("hash", "version", "updated", "pollInputs"))
    run(db, None, clock=lambda: CLOSE, manual=True, scan=unexpected, solve=unexpected)
    assert len(db.updates) == 2


def test_collection_outage_then_correction_does_not_duplicate():
    db = InMemory()
    run(db, None, clock=lambda: START, scan=intake(poll()), solve=fast_model)
    old = db.current()
    later = START + WEEK
    with pytest.raises(ValueError, match="all sources"):
        run(db, None, clock=lambda: later, scan=intake(offline=True), solve=unexpected)
    assert db.current() == old and db.state["slot"] == START.isoformat()
    fixed = poll(primaries=dict(alp=38, lnp=36, onp=6, grn=10, others=10))
    retry = later + timedelta(minutes=10)
    run(db, None, clock=lambda: retry, scan=intake(fixed), solve=fast_model)
    assert db.current()["hash"] != old["hash"] and db.state["slot"] == later.isoformat()
    state = db.state["polls"]
    assert [w["revision"] for w in state["waves"]] == [1, 2]
    assert len(rows(state, retry)) == 1 and rows(state, retry)[0][2] == 38
    assert rows(state, START)[0][2] == 39


def test_new_slot_repairs_failed_forecast_even_after_a_total_outage():
    db = InMemory()
    prior = db.current()

    def stop(*args):
        raise ValueError("simulator failed")

    with pytest.raises(ValueError, match="simulator failed"):
        run(db, None, clock=lambda: START, scan=intake(poll()), solve=stop)
    with pytest.raises(ValueError, match="all sources"):
        run(db, None, clock=lambda: START + WEEK, scan=intake(offline=True), solve=unexpected)
    assert db.current() == prior
    # The first poll still needs simulation, despite no further evidence.
    retry = START + WEEK + timedelta(hours=1)
    run(db, None, clock=lambda: retry, scan=intake(poll()), solve=fast_model)
    assert db.state["slot"] == (START + WEEK).isoformat()
    assert db.current()["hash"] != prior["hash"]
    assert len(db.state["polls"]["waves"]) == len(db.updates) == 1


def test_polling_closes_while_simulating():
    db = InMemory()
    prior = db.current()
    clock = iter([CLOSE - timedelta(minutes=1), CLOSE, CLOSE])
    with pytest.raises(ValueError, match="polling closed"):
        run(db, None, clock=lambda: next(clock), scan=intake(poll()), solve=fast_model)
    run(db, None, clock=lambda: CLOSE, manual=True, scan=unexpected, solve=unexpected)
    assert db.current() == prior and not db.updates


@pytest.mark.parametrize("error", ["model", "receipt", "write", "lost-response", "stale-page",
                                    "wrong-hash", "lost-metadata", "lost-confirm"])
def test_failed_run_recovers_the_checkpoint_without_refetch(error):
    db = InMemory()
    db.fail = error
    old = db.current()

    def broken(*args):
        if error == "model":
            raise ValueError("interrupted simulation")
        study, receipt = fast_model(*args)
        if error == "receipt":
            receipt["average"]["mean"][0] += .1
        return study, receipt

    with pytest.raises((ValueError, OSError)):
        run(db, None, clock=lambda: START, scan=intake(poll()), solve=broken)
    assert db.state["waiting"] and not db.state["slot"]
    if error not in ("lost-confirm", "lost-response"):
        assert db.current() == old
    if error in ("stale-page", "wrong-hash", "lost-metadata"):
        assert db.requests == ["/rollback"] and db.verified[-1] == old["id"]
    db.fail = None
    retry = START + timedelta(minutes=5)
    run(db, None, clock=lambda: retry, scan=unexpected,
        solve=unexpected if error == "lost-confirm" else fast_model)
    assert db.state["waiting"] is None and db.state["slot"] == START.isoformat()
    assert len(db.state["polls"]["waves"]) == db.requests.count("/confirm") == 1
    assert db.current()["hash"] == db.state["published"] != old["hash"]
    assert db.current()["checked"] == START.isoformat()
    if error == "lost-response":
        assert db.requests == ["/rollback", "/confirm"]


def test_private_storage_is_authenticated_and_revision_bound():
    store = dict(revision=0, encrypted=None, pending=None)
    archive = Archive(b64encode(bytes(range(32))), service="https://fixture.invalid")

    def request(req):
        assert "X-Signature" in req.headers
        if req.url.path == "/private":
            return httpx.Response(200, json=store)
        assert req.url.path == "/store" and b"private-needle" not in req.content
        body = json.loads(req.content)
        store.update(revision=body["revision"] + 1, encrypted=body["encrypted"])
        return httpx.Response(200, json={"revision": store["revision"]})

    with httpx.Client(transport=httpx.MockTransport(request)) as client:
        archive.client.close()
        archive.client = client
        assert archive.load() == (None, None)
        archive.save({"input": "private-needle"})
        assert archive.load() == ({"input": "private-needle"}, None)
        store["revision"] += 1
        with pytest.raises(InvalidTag):
            archive.load()


@pytest.mark.parametrize("problem", [None, "metadata", "digest", "date", "missing-disclaimer",
                                     "/scenarios", "/sources", "/methodology", "/history", "/polls",
                                     "/distribution", "/database", "/scorecard"])
def test_live_readback_rejects_mixed_publication(problem):
    study = {"version": "fixture-v1"}
    release = dict(hash=fingerprint(study), version=study["version"], checked=START.isoformat())
    archive = Archive(b64encode(bytes(range(32))), site="https://fixture.invalid")

    def request(req):
        assert req.url.host == "fixture.invalid" and req.method == "GET"
        assert "X-Signature" not in req.headers
        path = req.url.path
        if path == "/forecast.json":
            return httpx.Response(200, json={} if problem == "metadata" else release)
        if path == "/snapshots/" + release["hash"] + ".json":
            return httpx.Response(200, content=encode(study) + (b" " if problem == "digest" else b""))
        digest = "a" * 64 if problem == path else release["hash"]
        date = "" if problem == "date" else release["checked"]
        notice = "" if problem == "missing-disclaimer" else "Work in progress."
        return httpx.Response(200, text=f'<main data-forecast="{digest}" data-checked="{date}">'
                                        f'{notice} Scenario Explorer fixture-v1</main>')

    with httpx.Client(transport=httpx.MockTransport(request)) as client:
        archive.client.close()
        archive.client = client
        if problem:
            with pytest.raises(ValueError):
                archive.verify(release)
        else:
            archive.verify(release)


def test_one_partial_retry_does_not_redate_the_forecast():
    db = InMemory()
    def partial(state, when):
        return read_fixtures(ledger(poll()), state=state, feed=None, now=when)

    assert run(db, None, clock=lambda: START, scan=partial, solve=fast_model)
    first = db.current()
    assert first["partial"]
    assert run(db, None, clock=lambda: START + timedelta(minutes=1), scan=unexpected, solve=unexpected)
    assert not run(db, None, clock=lambda: START + timedelta(minutes=15), scan=partial, solve=unexpected)
    assert not run(db, None, clock=lambda: START + timedelta(minutes=37), scan=unexpected, solve=unexpected)
    assert db.current()["checked"] != first["checked"]
    assert db.current()["updated"] == first["updated"]
    run(db, None, clock=lambda: START + timedelta(days=1), scan=unexpected, solve=unexpected)
    assert len(db.updates) == 2


def test_failed_partial_retry_is_bounded_and_next_slot_remains_open():
    db = InMemory()
    def partial(state, when):
        return read_fixtures(ledger(poll()), state=state, feed=None, now=when)

    run(db, None, manual=True, clock=lambda: START - timedelta(days=1), scan=partial, solve=fast_model)
    assert not run(db, None, clock=lambda: START - timedelta(hours=1), scan=unexpected, solve=unexpected)
    run(db, None, clock=lambda: START, scan=partial, solve=unexpected)
    first = db.current()
    assert first["partial"] and db.state["retry_partial"]
    with pytest.raises(ValueError, match="all sources"):
        run(db, None, clock=lambda: START + timedelta(minutes=37), scan=intake(offline=True), solve=unexpected)
    assert db.current() == first and not db.state["retry_partial"]
    run(db, None, clock=lambda: START + timedelta(days=1), scan=unexpected, solve=unexpected)
    run(db, None, clock=lambda: START + WEEK, scan=intake(poll()), solve=unexpected)
    assert not db.current()["partial"] and db.state["slot"] == (START + WEEK).isoformat()


def test_quarantine_signals_an_incomplete_check_even_if_both_feeds_respond():
    db = InMemory()
    run(db, None, clock=lambda: START, scan=intake(poll(), poll("essential", sample_size=None)),
        solve=fast_model)
    assert db.current()["partial"] and db.state["retry_partial"]
    run(db, None, clock=lambda: START + timedelta(minutes=16), scan=intake(poll()), solve=unexpected)
    assert not db.current()["partial"] and not db.state["retry_partial"]


def test_full_campaign_serialises_primary_backup_and_catchup():
    db = InMemory()
    campaign = [t for day in range((CLOSE.date() - FIRST).days + 1)
                for t in slots(FIRST + timedelta(days=day))]
    revisions = {0, 3, 12, 34, 77, 85}
    data = poll()
    for i, slot in enumerate(campaign):
        old = db.current()
        if i in revisions:
            data = poll(primaries=dict(alp=39-i/10, lnp=35+i/10, onp=6, grn=10, others=10))

        def check(minutes, scan=unexpected, solve=unexpected):
            run(db, None, clock=lambda: slot + timedelta(minutes=minutes), scan=scan, solve=solve)

        check(-15)
        if i % 7 == 3:
            with pytest.raises(ValueError, match="all sources"):
                check(0, intake(offline=True))
            assert db.current() == old
        check(2, intake(data), fast_model if i in revisions else unexpected)
        assert db.state["slot"] == slot.isoformat()
        assert (db.current()["hash"] != old["hash"]) == (i in revisions)
        assert (db.current()["updated"] != old["updated"]) == (i in revisions)
        check(4)
        check(37)
        assert len(db.updates) == i + 1 and not db.pending
    run(db, None, clock=lambda: CLOSE, scan=unexpected, solve=unexpected, manual=True)
    assert len(db.updates) == 86 and len(db.state["receipts"]) == len(revisions)


def test_metadata_replay_checks_public_rows_including_same_day_ties():
    sources = [dict(pollster=name, published="2026-12-20", reported="2026-12-21")
               for name in ("Resolve", "RedBridge")]
    inputs = [dict(start=None, end=None, sample=n, percentages=[21, 23, 17, 25, 14])
              for n in (1010, 1040)]
    live = dict(version="fixture", hash="a" * 64, cutoff="2026-12-21", sources=sources)
    surveys = [dict(**s, sample=f["sample"], start="2026-12-14", end=None, weight=.5,
                    percentages={"Labor": 21, "Coalition": 23, "Greens": 17, "One Nation": 25, "All others": 14})
               for s, f in zip(sources, inputs, strict=True)]
    evidence = dict(schema="nsw-votes.evidence.v1", version="fixture", cutoff=live["cutoff"],
                    snapshot=dict(sha256=live["hash"]), polling=dict(surveys=surveys))
    check_poll_metadata(live, evidence, inputs, [.5, .5])
    live["pollInputs"] = inputs
    with pytest.raises(ValueError, match="fieldwork"):
        check_poll_metadata(live, evidence, inputs, [.5, .5])
    for row in surveys:
        row["start"] = None
    check_poll_metadata(live, evidence, inputs, [.5, .5])
    with pytest.raises(ValueError, match="weight"):
        check_poll_metadata(live, evidence, inputs, [.4, .6])
    surveys.reverse()
    with pytest.raises(ValueError, match="source"):
        check_poll_metadata(live, evidence, inputs, [.5, .5])
    surveys.reverse()
    surveys[1]["percentages"]["Greens"] = 16
    with pytest.raises(ValueError, match="share"):
        check_poll_metadata(live, evidence, inputs, [.5, .5])


def test_replay_allows_only_rounding_in_continuous_fields():
    from continuous.replay import compare
    left = dict(schema=1, seed=4713, draws=50000, cutoff="2026-12-19", geometry="g",
                blocs=[], districts=[], matrices=[dict(seats=[93])], pairs=[[1]],
                settings={"example":dict(matrix=0, primary=[.1, .9], recipient=None)})
    right = deepcopy(left)
    right["settings"]["example"]["primary"][1] -= 1e-15
    assert compare(left, right) < 1e-12
    right["pairs"][0][0] += 1
    with pytest.raises(ValueError, match="pairs"):
        compare(left, right)

"""Offline tests use invented results through an isolated, no-network HTTP transport."""
from copy import deepcopy
from datetime import datetime, timedelta
import json
from urllib.parse import urlsplit

import httpx
import pytest

from auto_poll import collect, poll_inputs, rows, seed, sources
from auto_poll.feeds import RSS, TRACKER, SYDNEY, TRACKER_CREDIT
from scrapers.base import RateLimiter
from scrapers.http import Collector

NOW = datetime(2026, 12, 19, 4, tzinfo=SYDNEY)
CHART = "https://demosau.com/wp-content/uploads/DemosAU/nsw-poll-nov-2026.html"
METHODS = "https://demosau.com/wp-content/uploads/2026/11/DemosAU_NSW_Poll_Methodology_Statement.pdf"
NEWS = "https://demosau.com/news/fixture/"
REPORT = "https://www.smh.com.au/politics/nsw/fixture"


def test_public_survey_facts_are_aligned_and_exclude_intake_metadata():
    data = seed([
        ["2026-12-15", "Morgan", 29, 22.5, 14.5, 50, 2118, 23],
        ["2026-01-01", "Morgan", 30, 31, 10, None, None, 12],
        ["2026-08-30", "DemosAU", 32, 25, 13, None, 1028, 23],
    ])
    assert [s["pollster"] for s in sources(data, NOW)] == ["DemosAU", "Morgan"]
    assert poll_inputs(data, NOW) == [
        dict(start="2026-08-19", end="2026-08-26", sample=1028, percentages=[32, 25, 13, 23, 7]),
        dict(start="2026-12-08", end=None, sample=2118, percentages=[29, 22.5, 14.5, 23, 11]),
    ]


def poll(firm="resolve", **changes):
    result = dict(id=firm + "-fixture", pollster=firm, commissioner="synthetic",
                  commissioner_type="media", fieldwork_start="2026-12-01", fieldwork_end="2026-12-06",
                  sample_size=1300, population="nsw-electors", eligible_for_average=True,
                  primaries=dict(alp=39, lnp=35, onp=6, grn=10, others=10), mode="online",
                  undecided_handling="allocated", sources=[dict(url=REPORT, published="2026-12-13")])
    return {**result, **changes}


def ledger(*polls, generated="2026-12-18T00:00:00Z"):
    return json.dumps(dict(generated=generated, polls=polls,
                           jurisdiction="nsw", population="nsw-electors"))


def rss(contents="Unrelated state news"):
    return (
        '<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
        '<link>https://demosau.com</link><lastBuildDate>Wed, 18 Nov 2026 00:00:00 +0000</lastBuildDate>'
        f'<item><link>{NEWS}</link><pubDate>Tue, 17 Nov 2026 13:15:00 +0000</pubDate>'
        f'<content:encoded><![CDATA[{contents}]]></content:encoded></item></channel></rss>'
    )


def release(chart=CHART):
    return rss('DemosAU / PremierNational conducted online with 1,300 NSW voters aged 18. '
               f'<a href="{chart}">Chart</a><a href="{METHODS}">Methods</a>')


def chart():
    votes = {"Labor": 39, "Coalition": 35, "Greens": 10, "One Nation": 6, "Other": 10}
    options = [dict(question="vi", pos=i, option=p, role="p") for i, p in enumerate(votes, 1)]
    options.append(dict(question="vi", pos=6, role="dkx", option="Don't know"))
    data = dict(
        survey=[dict(sample_size=1300, effective_sample_size=650,
                     fieldwork_start="2026-11-01", fieldwork_end="2026-11-06")],
        groups=[dict(group="total", dimension="total", label="NSW")],
        questions=[dict(question="vi", kind="vote", title="State voting intention")],
        options=options, results=dict(vi=dict(total=[*votes.values(), 8])),
        vote_meta=[dict(question="vi", dk=8)],
        vote=[dict(party=p, pv=v) for p, v in votes.items()],
        tpp=[dict(party="Coalition", tpp=48), dict(party="Labor", tpp=52)],
        tpp_groups=[dict(group="total", labor=52, lnp=48)],
    )
    return ('<h1>NSW State Poll November 2026</h1><script type="application/json" id="poll-data">'
            + json.dumps(data) + '</script>')


def run(data, *, feed=rss(), state=None, now=NOW, deny=None):
    calls = []

    def respond(request):
        url = str(request.url)
        calls.append(url)
        if request.url.path == "/robots.txt":
            rule = "Disallow: /" if request.url.host == deny else "Allow: /"
            return httpx.Response(200, text="User-agent: *\n" + rule)
        if url == TRACKER:
            body, mime = data, "application/json"
        elif url == RSS:
            body, mime = feed, "application/rss+xml"
        elif url == CHART:
            body, mime = chart(), "text/html"
        else:
            pytest.fail("unexpected request")
        if body is None:
            return httpx.Response(503)
        return httpx.Response(200, text=body, headers={"Content-Type": mime})

    with httpx.Client(transport=httpx.MockTransport(respond), trust_env=False) as client:
        limiter = RateLimiter(clock=lambda: 0, wait=lambda _: None)
        http = Collector(client, limiter, check=lambda _: None)
        answer = collect(state or seed([]), now, collector=http)
    assert all(urlsplit(url).hostname != deny or url.endswith("robots.txt") for url in calls)
    replay = json.loads(json.dumps(answer, allow_nan=False))
    assert replay == answer
    return replay


def test_simultaneous_reports_and_replays():
    p = poll(tpp=dict(alp=52, lnp=48))
    copy = dict(p, id="copy", sources=[dict(url=REPORT, published="2026-12-14")])
    data = ledger(p, copy, poll("redbridge"), poll("essential", eligible_for_average=False))
    first = run(data, feed=release())
    assert first["accepted"] == 3 and first["changed"] and first["successful"]
    assert first["quarantined"] == first["failed_sources"] == 0
    assert first["checks"][1]["duplicates"] == 1
    assert rows(first, NOW) == [
        ["2026-11-18", "DemosAU", 39, 35, 10, 52, 1300, 6],
        ["2026-12-13", "Resolve", 39, 35, 10, 52, 1300, 6],
        ["2026-12-13", "RedBridge", 39, 35, 10, None, 1300, 6],
    ]
    assert first["waves"][0]["undecided_pct"] == 8 and first["waves"][0]["methods"] == METHODS
    public = sources(first, NOW)
    assert public[1] == dict(published="2026-12-13", reported="2026-12-13", pollster="Resolve",
                             url=REPORT, credit=TRACKER_CREDIT)
    later = run(data, feed=release(), state=first, now=NOW + timedelta(days=7))
    assert not later["changed"] and later["accepted"] == 0
    assert later["checked_at"] != first["checked_at"]
    assert later["waves"] == first["waves"] and later["observations"] == first["observations"]


def test_revised_edition_replaces_survey_preserving_weight_and_rollback_history():
    original = poll()
    first = run(ledger(original))
    archive = deepcopy(first)
    revised = poll(primaries=dict(alp=38, lnp=36, onp=6, grn=10, others=10),
                   sources=[dict(url=REPORT, published="2026-12-20")])
    later = NOW + timedelta(days=7)
    second = run(ledger(revised, generated="2026-12-21T13:00:00Z"), state=first, now=later)
    assert first == archive
    assert second["accepted"] == second["checks"][1]["revised"] == 1
    assert second["waves"][-1]["revision"] == 2 and second["changed"]
    assert rows(second, NOW) == rows(first, NOW)
    assert rows(second, later) == [["2026-12-13", "Resolve", 38, 36, 10, None, 1300, 6]]
    assert sources(second, later)[0]["published"] == "2026-12-20"
    stale = run(ledger(original), state=second, now=later)
    assert stale["failed_sources"] == 1 and not stale["changed"]
    assert rows(stale, later) == rows(second, later)
    assert not rows(second, later + timedelta(days=120))
    with pytest.raises(ValueError, match="order"):
        run(ledger(original), state=second)


def test_duplicate_in_reviewed_seed_with_different_outlet_report_day():
    baseline = [["2026-12-15", "Resolve", 39, 35, 10, None, 1300, 6],
                ["2026-12-15", "Morgan", 39, 35, 10, None, 1300, 6]]
    result = run(ledger(poll(), poll("roy-morgan")), state=seed(baseline))
    assert len(result["observations"]) == 2
    assert not result["changed"] and rows(result, NOW) == baseline
    assert [s["reported"] for s in sources(result, NOW)] == ["2026-12-15", "2026-12-15"]


def test_null_question_notes_do_not_drop_a_poll_or_infer_a_pair():
    first = run(ledger(poll(question_notes=None),
                       poll("newspoll", question_notes=None, tpp=dict(alp=51, lnp=49)),
                       poll("redbridge", question_notes="2PP Labor 54–46 over Coalition")))
    assert first["accepted"] == 3 and not first["quarantined"]
    assert [r[5] for r in rows(first, NOW)] == [None, 51, 54]
    again = run(ledger(poll()), state=first)
    assert not again["changed"] and again["observations"] == first["observations"]


def test_linked_exclusion_flags_benchmark_and_direct_release_without_removing_either():
    baseline = seed([["2026-12-15", "Resolve", 39, 35, 10, None, 1300, 6]])
    direct = poll("demosau", fieldwork_start="2026-11-01", fieldwork_end="2026-11-06",
                  sources=[dict(url=REPORT, published="2026-11-18")])
    first = run(ledger(poll(), direct), feed=release(), state=baseline)
    assert first["checks"][1]["duplicates"] == 2
    # A previously unknown excluded tracker record still needs no intervention.
    excluded = ledger(*(dict(p, eligible_for_average=False, exclusion_reason="Withdrawn by firm")
                        for p in (poll(), direct, poll("essential"))),
                      generated="2026-12-18T01:00:00Z")
    second = run(excluded, state=first)
    assert not second["changed"] and second["waves"] == first["waves"]
    assert second["quarantined"] == 2
    assert [r["reason"] for r in second["review"]] == ["exclusion on linked report"] * 2
    repeated = run(excluded, state=second, now=NOW + timedelta(hours=1))
    assert repeated["review"] == second["review"] and repeated["waves"] == first["waves"]


def test_missing_row_is_not_retraction_and_explicit_newer_exclusion_is_reversible():
    p, q = poll(), poll("essential")
    first = run(ledger(p, q))
    missing = run(ledger(q), state=first)
    assert not missing["changed"] and len(rows(missing, NOW)) == 2
    withdrawn = dict(p, eligible_for_average=False, exclusion_reason="Withdrawn by firm")
    second = run(ledger(withdrawn, q, generated="2026-12-18T01:00:00Z"), state=first)
    assert second["accepted"] == 1 and second["changed"]
    assert [w[1] for w in rows(second, NOW)] == ["Essential"]
    assert second["waves"][-1]["withdrawn"]
    same = run(ledger(withdrawn, q, generated="2026-12-18T01:00:00Z"), state=second)
    assert not same["changed"] and same["observations"] == second["observations"]
    third = run(ledger(p, q, generated="2026-12-18T02:00:00Z"), state=second)
    assert third["accepted"] == 1 and rows(third, NOW) == rows(first, NOW)
    assert third["waves"][-1]["revision"] == 3


def test_repeated_exclusion_and_syndicated_copy_cannot_revive_a_withdrawn_wave():
    original, alias, other = poll(), poll(id="copy"), poll("essential")
    first = run(ledger(original, alias, other))
    withdrawn = dict(original, eligible_for_average=False, exclusion_reason="Withdrawn by firm")
    second = run(ledger(withdrawn, other, generated="2026-12-18T01:00:00Z"), state=first)
    assert [w[1] for w in rows(second, NOW)] == ["Essential"]
    again = run(ledger(withdrawn, other, generated="2026-12-18T02:00:00Z"), state=second)
    assert not again["accepted"] and again["observations"] == second["observations"]
    copy = run(ledger(alias, other, generated="2026-12-18T03:00:00Z"), state=again)
    assert copy["quarantined"] == 1 and not copy["accepted"]
    assert copy["waves"] == second["waves"] and not copy["changed"]


def test_alias_cannot_correct_a_survey_or_reuse_a_generation_timestamp():
    p, alias = poll(), poll(id="duplicate")
    prior = run(ledger(p, alias))
    attempted = run(ledger(dict(alias, sample_size=1201), generated="2026-12-18T01:00:00Z"), state=prior)
    assert attempted["quarantined"] == 1 and not attempted["changed"]
    replay = run(ledger(dict(p, sample_size=1201)), state=prior)
    assert replay["quarantined"] == 1 and not replay["changed"]


def test_last_withdrawn_wave_is_reconsidered_with_replacement_evidence():
    first = run(ledger(poll()))
    withdrawn = poll(eligible_for_average=False, exclusion_reason="Withdrawn by firm")
    second = run(ledger(withdrawn, generated="2026-12-18T01:00:00Z"), state=first)
    assert second["quarantined"] == 1 and not second["changed"]
    third = run(ledger(withdrawn, poll("essential"), generated="2026-12-18T02:00:00Z"), state=second)
    assert third["accepted"] == 2 and [w[1] for w in rows(third, NOW)] == ["Essential"]
    other = run(ledger(withdrawn, generated="2026-12-18T01:00:00Z"), state=second, feed=release())
    assert other["accepted"] == 2 and [w[1] for w in rows(other, NOW)] == ["DemosAU"]


@pytest.mark.parametrize("bad", [
    dict(house="COUNCIL"), dict(scope="NSW_FEDERAL"), dict(district="Sydney"),
    dict(sample_size=True), dict(commissioner_type="excluded_advocacy"),
    dict(primaries={"alp": 39, "lnp": 35}), dict(mode=None),
    dict(fieldwork_start="2026-12-07"), dict(sources=[dict(url=REPORT)]),
    dict(primaries=dict(alp=39, lnp=35, onp=6, grn=10, others=1)),
    dict(fieldwork_end="2026-12-29"), dict(tpp=dict(alp=50, onp=50)),
    dict(sources=[dict(url="http://localhost/secret", published="2026-12-13")]),
    dict(question_notes="The field dates were inferred from another poll."),
    dict(question_notes=[]),
    dict(sources=[dict(url=REPORT, published="2026-12-25")]),
])
def test_malformed_rows_isolated(bad):
    result = run(ledger(poll("redbridge", **bad), poll()))
    assert result["accepted"] == result["quarantined"] == len(result["review"]) == 1
    assert rows(result, NOW)[0][1] == "Resolve"


def test_conflicts_do_not_depend_on_order_or_mutate_previous_wave():
    p = poll()
    q = poll(id="syndicated", sample_size=1200)
    for first, second in ((p, q), (q, p)):
        conflict = run(ledger(first, second))
        assert not conflict["waves"] and conflict["quarantined"] == 2
    prior = run(ledger(p))
    conflict = run(ledger(q), state=prior)
    assert conflict["quarantined"] == 1 and not conflict["changed"]
    assert rows(conflict, NOW) == rows(prior, NOW)


def test_outages_robots_recovery_and_no_unsafe_requests():
    first = run(ledger(poll()), deny="demosau.com")
    assert first["accepted"] == first["failed_sources"] == 1
    later = NOW + timedelta(days=1)
    failed = run(None, feed=None, state=first, now=later)
    assert failed["failed_sources"] == 2 and not failed["successful"]
    assert failed["checked_at"] == first["checked_at"] and failed["waves"] == first["waves"]
    recovered = run(ledger(poll()), state=failed, feed=release(), now=later)
    assert recovered["failed_sources"] == 0 and recovered["successful"] and recovered["changed"]
    malicious = run(ledger(poll()), feed=release("https://demosau.com.evil.invalid/steal"))
    assert malicious["quarantined"] == malicious["accepted"] == 1
    malformed = run('{"polls":[],"polls":[]}', feed="<broken />")
    assert malformed["failed_sources"] == 2 and not malformed["checked_at"]


def test_no_times_without_offsets_or_free_text_in_source_display():
    with pytest.raises(ValueError, match="timezone"):
        collect(seed([]), NOW.replace(tzinfo=None))
    state = run(ledger(poll(sources=[dict(url="https://unlisted.invalid/p", published="2026-12-13")])))
    assert sources(state, NOW)[0]["url"] == TRACKER
    state["waves"][0]["credit"] = "<script>alert(1)</script>"
    with pytest.raises(ValueError, match="attribution"):
        sources(state, NOW)
    very_long = REPORT + "a" * 600
    state = run(ledger(poll(sources=[dict(url=very_long, published="2026-12-13")])))
    assert sources(state, NOW)[0]["url"] == TRACKER
    assert state["observations"][0]["citations"] == [["2026-12-13", very_long]]

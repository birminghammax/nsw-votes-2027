"""Synthetic chart fragments only. No remote calls or persistent data."""
import json

import pytest

from nsw_votes.ingest import load
from nsw_votes.storage import database
from scrapers.base import Document, LayoutError
from scrapers.firms import SCRAPERS


URL = "https://demosau.com/wp-content/uploads/DemosAU/nsw-poll-mar-2024.html"
ADAPTER = SCRAPERS["DemosAU"]("DemosAU", {"parser": "demosau-nsw-v1"})


@pytest.fixture
def chart():
    votes = {"Labor": 40, "Coalition": 35, "Other": 10, "Greens": 10, "One Nation": 5}
    options = [dict(question="vi", pos=i, option=p, role="p")
               for i, p in enumerate(votes, 1)]
    options.append(dict(question="vi", pos=6, option="Don't know", role="dkx"))
    return dict(
        survey=[dict(sample_size=900, effective_sample_size=500,
                     fieldwork_start="2024-03-01", fieldwork_end="2024-03-04")],
        groups=[dict(group="total", label="NSW", dimension="total")],
        questions=[dict(question="upper"), dict(question="vi", kind="vote",
                                                 title="State voting intention")],
        results=dict(upper=dict(total=[99, 1]), vi=dict(total=[*votes.values(), 8], male=[1, 99])),
        options=list(reversed(options)), vote_meta=[dict(question="vi", dk=8)],
        vote=[dict(party=p, pv=v) for p, v in votes.items()],
        tpp=[dict(party="Coalition", tpp=48), dict(party="Labor", tpp=52)],
        tpp_groups=[dict(group="male", labor=5, lnp=95), dict(group="total", labor=52, lnp=48)],
    )


def extract(data, url=URL):
    text = ('<h1>NSW State Poll March 2024</h1><script type="application/json" id="poll-data">'
            + json.dumps(data) + '</script>')
    row, = ADAPTER.extract(Document(url, text.encode(), "text/html", text))
    return row


def test_decided_denominator_and_duplicate_intake(chart):
    row = extract(chart)
    tier, _, poll = ADAPTER.validate(row)
    assert tier == "PROVISIONAL" and poll["published_at"] is None
    assert poll["house"] == "ASSEMBLY" and poll["district"] is None
    assert poll["estimates"] == {
        "primary": {"Labor": .4, "Coalition": .35, "Others": .1, "Greens": .1, "One Nation": .05},
        "2pp": {"Labor": .52, "Coalition": .48}, "undecided": {"Undecided": .08}}
    with database(memory=True) as query:
        for _ in range(2):
            assert load(query, "poll", json.dumps(row).encode(), "DemosAU")[0] == tier
        assert query("SELECT count(*)::int FROM poll_revisions") == [[1]]
        row["sample_size"] += 1
        assert load(query, "poll", json.dumps(row).encode(), "DemosAU")[0] == "QUARANTINED"


@pytest.mark.parametrize("change", [
    lambda d: d["results"].pop("vi"),
    lambda d: d["groups"][0].update(label="Victoria"),
    lambda d: d["questions"][1].update(title="Legislative Council"),
    lambda d: d["options"][0].update(pos=1),
    lambda d: d["vote"][0].update(pv=39),
    lambda d: d["vote_meta"][0].update(dk=0),
    lambda d: d["tpp_groups"][1].update(labor=51),
    lambda d: d["survey"][0].update(fieldwork_end="2024-04-01"),
    lambda d: d["survey"][0].update(effective_sample_size=901),
    lambda d: d["results"]["vi"]["total"].__setitem__(0, None),
    lambda d: d["results"]["vi"]["total"].__setitem__(1, "—"),
])
def test_reject_ambiguous_or_inconsistent_data(chart, change):
    change(chart)
    with pytest.raises(LayoutError):
        extract(chart)


def test_reject_wrong_origin_or_duplicate_json(chart):
    with pytest.raises(LayoutError):
        extract(chart, URL.replace("demosau.com", "example.invalid"))
    text = '<h1>NSW State Poll March 2024</h1><script type="application/json" id="poll-data">'
    text += '{"survey":[],' + json.dumps(chart)[1:] + '</script>'
    with pytest.raises(LayoutError):
        ADAPTER.extract(Document(URL, text.encode(), "text/html", text))

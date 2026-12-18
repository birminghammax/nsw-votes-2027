"""Bounded, read-only adapters. Only fixed endpoints or DemosAU chart paths are fetched."""
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import json
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from defusedxml import ElementTree

from nsw_votes.ingest import unique_keys
from nsw_votes.polls import normalise
from scrapers.demosau import read_chart

SYDNEY = ZoneInfo("Australia/Sydney")
TRACKER = "https://electiontracker.au/data/nsw2027/polls.json"
RSS = "https://demosau.com/feed/"
TRACKER_CREDIT = "Adapted from Australian Election Tracker (OZE), electiontracker.au, CC BY 4.0"
DEMOS_CREDIT = "DemosAU / PremierNational"
FIRMS = {
    "demosau": "DemosAU", "redbridge": "RedBridge", "redbridge-group": "RedBridge",
    "resolve": "Resolve", "resolve-strategic": "Resolve", "newspoll": "Newspoll",
    "freshwater": "Freshwater Strategy", "freshwater-strategy": "Freshwater Strategy",
    "essential": "Essential", "essential-research": "Essential", "roy-morgan": "Morgan",
    "morgan": "Morgan", "yougov": "YouGov", "focaldata": "Focaldata",
}
# This list controls *publication* of links only. Never follow an outlet URL.
OUTLETS = {
    "www.smh.com.au", "www.brisbanetimes.com.au", "www.theaustralian.com.au",
    "www.roymorgan.com", "www.pollbludger.net", "www.abc.net.au", "www.theguardian.com",
    "antonygreen.com.au", "resolvestrategic.com", "demosau.com", "redbridgegroup.com.au",
    "www.afr.com", "freshwaterstrategy.com", "essentialreport.com.au", "yougov.com",
    "electiontracker.au",
}
GROUPS = ("alp", "lnp", "grn", "onp", "others")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def stamp(time):
    check(time.utcoffset() is not None, "missing timezone")
    return time.astimezone(timezone.utc).isoformat()


def day(value):
    check(date.fromisoformat(value).isoformat() == value, "invalid date")
    return value


def _link(url):
    parts = urlsplit(url)
    check(len(url) <= 2048 and re.fullmatch(r"https://[a-z0-9.-]+/[a-zA-Z0-9._/~%+-]*", url)
          and ".." not in parts.path and parts.hostname, "invalid citation")
    return url


def citation(url):
    # The public release schema limits links to 600 characters. Preserve the
    # original private citation and link to the ledger for long or unknown hosts.
    host = urlsplit(_link(url)).hostname
    return url if host in OUTLETS and len(url) <= 600 else TRACKER


def validate(p, now):
    edition = datetime.fromisoformat(p["generated"]).astimezone(SYDNEY).date()
    check(day(p["start"]) <= day(p["end"]) <= day(p["published"])
          <= edition.isoformat() <= now.date().isoformat(),
          "invalid fieldwork or publication dates")
    check(type(p["sample"]) is int and 0 < p["sample"] <= 2_147_483_647, "invalid sample")
    check(p["firm"] in FIRMS.values() and p["mode"] and p["commissioner"]
          and p["undecided"] and citation(p["url"]) == p["url"], "invalid disclosure")
    v = p["primary"]
    check(set(v) == set(GROUPS) and all(type(x) in (int, float) for x in v.values())
          and abs(sum(v.values()) - 100) < 1e-8
          and 1 < sum(v[g] for g in GROUPS[:-1]) <= 100, "require five decided-voter totals")
    normalise({"primary": v}, False)
    if p["tpp"] is not None:
        check(type(p["tpp"]) in (int, float) and 0 <= p["tpp"] <= 100, "invalid 2PP")
    return p


def ledger(doc, now):
    check(doc.media_type == "application/json", "expected ledger JSON")
    root = json.loads(doc.text, object_pairs_hook=unique_keys)
    check(root["jurisdiction"] == "nsw" and root["population"] == "nsw-electors"
          and isinstance(root["polls"], list) and 0 < len(root["polls"]) <= 1000,
          "unexpected NSW ledger")
    generated = stamp(datetime.fromisoformat(root["generated"]))
    check(generated <= stamp(now), "future ledger")
    return generated, root["polls"]


def _tpp(item, notes):
    """Keep only the traditional Labor/Coalition split, never a 2CP versus One Nation."""
    pair = item.get("tpp") or item.get("2pp")
    if pair is not None:
        check(set(pair) == {"alp", "lnp"} and all(type(x) in (int, float) for x in pair.values())
              and abs(sum(pair.values()) - 100) < 1e-8, "ambiguous pair")
        return pair["alp"]
    match = re.search(r"\b2PP (?:ALP|Labor) (\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)"
                      r"(?: over (?:L-NP|Coalition)| on 2023 flows)\b", notes, re.I)
    if match and abs(sum(map(float, match.groups())) - 100) < 1e-8:
        return float(match[1])
    return None


def tracker_poll(item, generated, now):
    if item["eligible_for_average"] is False:
        return None
    check(item["eligible_for_average"] is True and not item.get("exclusion_reason")
          and not item.get("eligibility_exception") and item["commissioner_type"] in ("self", "media")
          and item["population"] == "nsw-electors" and item.get("jurisdiction", "nsw") == "nsw"
          and item.get("house", "ASSEMBLY") == "ASSEMBLY" and not item.get("district")
          and item.get("scope", "NSW_STATE") == "NSW_STATE", "not statewide Assembly evidence")
    check(re.fullmatch("[a-z0-9-]{1,100}", item["id"])
          and re.fullmatch("[a-z0-9-]{1,100}", item["commissioner"]), "invalid ledger identity")
    refs = item["sources"]
    check(isinstance(refs, list) and 0 < len(refs) <= 50, "missing citations")
    end = day(item["fieldwork_end"])
    firm = FIRMS[item["pollster"]]
    dated = [[day(ref["published"]), _link(ref["url"])] for ref in refs if ref.get("published")]
    if not dated and (now.date() - date.fromisoformat(end)).days > 150:
        return None
    # The August release omits its publication date in the ledger. Its date was
    # independently verified in the original survey review, by this exact URL.
    if (not dated and firm == "DemosAU" and end == "2026-08-26"
            and any(r["url"] == AUGUST for r in refs)):
        dated = [["2026-08-30", AUGUST]]
    check(dated, "missing publication date")
    published, url = min(dated, key=lambda ref: ref[0])
    if (now.date() - date.fromisoformat(published)).days > 120:
        return None
    check(item["mode"] in ("online", "sms", "phone", "mixed", "ivr", "cati", "online-cati")
          and item["undecided_handling"] in ("excluded", "allocated", "leaners"),
          "unknown methodology")
    notes = item.get("question_notes")
    if notes is None:
        notes = ""
    check(isinstance(notes, str), "invalid question notes")
    uncertain = bool(re.search(r"\b(inferred|approximate|not stated|dates? uncertain|"
                               r"one later line says|conflicting dates?)\b", notes, re.I))
    check(not re.search(r"\b(federal (?:VI|voting intention)|Legislative Council (?:VI|voting intention)"
                        r"|by-election)\b", notes, re.I), "conflicting contest")
    return validate(dict(
        source=TRACKER, origin=item["id"], firm=firm, commissioner=item["commissioner"],
        published=published, mode=item["mode"], start=item["fieldwork_start"], end=end,
        sample=item["sample_size"], primary=item["primaries"], tpp=_tpp(item, notes),
        undecided=item["undecided_handling"], url=citation(url), citations=dated,
        generated=generated, uncertain=uncertain, credit=TRACKER_CREDIT,
    ), now)


AUGUST = ("https://demosau.com/news/labor-steady-as-coalition-wins-back-voters-"
          "from-one-nation-in-new-nsw-state-poll/")
CHART = re.compile(r"https://demosau\.com/wp-content/uploads/DemosAU/nsw-poll-[a-z]+-\d{4}\.html")


def releases(doc, now):
    check(doc.media_type in ("application/rss+xml", "text/xml", "application/xml"),
          "expected DemosAU RSS")
    feed = ElementTree.fromstring(doc.body)
    items = feed.findall("channel/item")
    check(feed.findtext("channel/link") in ("https://demosau.com", "https://demosau.com/")
          and 0 < len(items) <= 50, "unexpected DemosAU feed")
    version = stamp(parsedate_to_datetime(feed.findtext("channel/lastBuildDate")))
    check(version <= stamp(now), "future RSS")
    return version, items


def demos_poll(item, generated, now, fetch):
    raw = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded")
    check(raw, "missing release body")
    article = BeautifulSoup(raw, "html.parser")
    links = {a["href"] for a in article.select("a[href]")}
    charts = [u for u in links if CHART.fullmatch(u)]
    body = " ".join(" ".join(article.stripped_strings).split())
    if not charts:
        check(not re.search(r"\bNSW (?:state poll|state election|voters aged)\b", body, re.I),
              "unrecognised NSW release")
        return None
    chart, = charts
    url = item.findtext("link")
    check(re.fullmatch(r"https://demosau\.com/news/[a-z0-9-]+/", url), "invalid release URL")
    published_at = parsedate_to_datetime(item.findtext("pubDate"))
    check(stamp(published_at) <= stamp(now), "unreleased poll")
    methods, = [u for u in links if re.fullmatch(
        r"https://demosau\.com/wp-content/uploads/\d{4}/\d{2}/DemosAU_NSW_[\w-]*Methodology[\w-]*\.pdf",
        u, re.I)]
    data = fetch(chart)
    poll = read_chart(data.document)
    n = poll["sample_size"]
    check(re.search(rf"\b(?:{n}|{n:,}) NSW voters\b", body)
          and re.search(r"\bconducted online\b", body, re.I)
          and "PremierNational" in body, "release and chart disagree or methodology changed")
    estimates = poll["estimates"]
    groups = ("Labor", "Coalition", "Greens", "One Nation", "Others")
    return validate(dict(
        source=RSS, origin=chart, firm="DemosAU", commissioner="PremierNational",
        published=published_at.astimezone(SYDNEY).date().isoformat(), published_at=stamp(published_at),
        mode="online", start=poll["field_start"], end=poll["field_end"], sample=n,
        effective=poll["effective_size"], primary=dict(zip(GROUPS, (estimates["primary"][k] for k in groups))),
        tpp=estimates["2pp"]["Labor"], undecided="excluded from party totals",
        undecided_pct=estimates["undecided"]["Undecided"], url=url, methods=methods,
        chart_sha256=data.digest, generated=generated, uncertain=False, credit=DEMOS_CREDIT,
    ), now)

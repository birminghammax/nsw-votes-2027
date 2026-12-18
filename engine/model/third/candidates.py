"""Public NSW Assembly announcements checked on 18 December 2026, not final ballots."""
from datetime import date
from ..counts import require

CHECKED = date(2026, 12, 18)
ON = "https://nsw.onenation.org.au/"
NAT = "https://www.nswnationals.org.au/"
# One affiliation, source and district/name pairs per entry. Exclude MLCs and
# sitting members who are listed solely as MPs.
SOURCES = [
    ("One Nation", ON+"candidates", {"Cessnock": "Mike Newman"}),
    ("One Nation", ON+"press/nsw-one-nation-announces-first-legislative-assembly-candidates",
     {"Penrith": "Chris Buckley", "Camden": "Garry Dollin"}),
    ("One Nation", ON+"press/ian-north-for-bathurst-and-peter-rothwell-for-dubbo",
     {"Bathurst": "Ian North", "Dubbo": "Peter Rothwell"}),
    ("Nationals", NAT+"state-team/", {"Monaro": "Mareeta Grundy", "Ballina": "Michelle Bailey",
        "Barwon": "Lucie Wightman", "Lismore": "Dylan Butcher"}),
    ("Nationals", NAT+"marg-applebee-for-orange/", {"Orange": "Marg Applebee"}),
    ("Nationals", NAT+"mark-watson-for-port-stephens/", {"Port Stephens": "Mark Watson"}),
    ("Liberal", "https://your.nswliberal.org.au/news/mick-willing-will-champion-camden%E2%80%99s-needs",
     {"Camden": "Mick Willing"}),
    ("Liberal", "https://nswliberal.org.au/paul-ell", {"South Coast": "Paul Ell"}),
    ("Independents", "https://www.orangecitylife.com.au/news/donato-marks-decade-as-orange-mp-will-run-again-in-2027-lsb9iabd",
     {"Orange": "Phil Donato"}),
    ("Independents", "https://thegrazier.com.au/helen-dalton-i-will-be-standing-for-re-election-in-2027/",
     {"Murray": "Helen Dalton"}),
    ("Labor", "https://www.nswlabor.org.au/state_mps", {
        "Balmain": "Philippa Scott", "Miranda": "Simon Earle", "Holsworthy": "Zeli Munjiza",
        "Oatley": "Elaina Anzellotti", "Ryde": "Lyndal Howison", "Ballina": "Janet Swain",
        "Willoughby": "Michael Quinnell", "Epping": "Tanya Raffoul", "Hawkesbury": "Adam Hall",
        "Drummoyne": "Julia Little", "Lane Cove": "Jade Tyrrell", "Badgerys Creek": "Garion Thain",
        "Terrigal": "Lisa Wicks", "Wyong": "Tracey Ellen", "Prospect": "Liz Scully",
        "Castle Hill": "Dilvan Bircan", "Tweed": "Rebecca Keys", "Winston Hills": "Pat Gooley"}),
    ("Greens", "https://greens.org.au/nsw/candidates/state", {
        "Ballina": "Mandy Nolan", "Summer Hill": "Izabella Antoniou", "Lismore": "Luke Robinson",
        "Auburn": "Hunter Thomson", "Blacktown": "Dalys Jacobsen", "Camden": "Steve Bruce",
        "Campbelltown": "Jayden Rivera", "Canterbury": "Conroy Blood", "Castle Hill": "Aidan Tobin",
        "Cessnock": "Ethan Floyd", "Cronulla": "Emily Barnes", "East Hills": "Natalie Hanna",
        "Gosford": "Rhiannon Schembri", "Goulburn": "Sally Easlea", "Granville": "Takoda Mossman",
        "Heathcote": "Nick McLaren", "Heffron": "James Raggatt", "Keira": "Kit Docker",
        "Kellyville": "Ben Speechly", "Kiama": "Tonia Gray", "Kogarah": "Yomna Touni",
        "The Entrance": "Simon Cooper", "Liverpool": "Avery Howard", "Maitland": "Paul Johns",
        "Manly": "Kristyn Glanville", "Miranda": "Rohen Snowball", "Newcastle": "Lucy Miller",
        "Oatley": "Irfan Hai", "Parramatta": "Liz Tilly", "Port Stephens": "Karen van Lonkhuyzen",
        "Prospect": "Sujan Selven", "Rockdale": "Dushy De Silva", "South Coast": "Kim Stephenson",
        "Strathfield": "Jocelyn Brewer", "Sydney": "Nick Ward", "Tamworth": "Alice Milson",
        "Terrigal": "Rose Noble", "Tweed": "Sharon Friel", "Vaucluse": "Ludovico Fabiano",
        "Wagga Wagga": "Sam Ryot", "Wallsend": "Alex Ford", "Winston Hills": "Palaniappan Subramanian",
        "Wollongong": "Malika Reese"}),
]


def apply(data, field, sources=None):
    require(data["day"][:4] == "2027" and date.fromisoformat(data["cutoff"]) >= CHECKED,
            "announcements unavailable at cutoff")
    seen, records = set(), []
    for party, url, entries in SOURCES if sources is None else sources:
        for district, name in entries.items():
            require(url.startswith("https://") and name.strip() and name not in seen
                    and district in data["seats"], "invalid announcement")
            cs = data["seats"][district]["candidates"]
            # Assume one Coalition slot in Port Stephens. Both Coalition labels
            # have identical transfer groups, so no flow change is needed.
            if (district, party) == ("Port Stephens", "Nationals"):
                slot, = [c for c in cs if c["party"] in ("Liberal", "Nationals")]
                slot["party"] = "Nationals"
            if party == "Independents":
                old = {"Orange": "DONATO Philip", "Murray": "DALTON Helen"}[district]
                slot = cs[list(field[district]).index(old)]
            else:
                slot, = [c for c in cs if c["party"] == party]
            require(slot["party"] == party and " slot" in slot["id"], "invalid party slot")
            slot["id"] = name
            seen.add(name)
            records.append(dict(district=district, party=party, name=name, url=url,
                                checked=str(CHECKED), house="Assembly",
                                status="reported" if party == "Independents" else "party_announced"))
    return records

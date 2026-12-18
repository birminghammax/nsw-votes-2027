"""Manual handover guard. No downloader, scheduler, real ballot or automatic cutover."""
from datetime import datetime
from hashlib import sha256
import json
from zoneinfo import ZoneInfo

from audit_pass4 import release_score
from model.counts import require, ROOT
from pass4.evidence import write_once
from pass4b import nominated_field

SYDNEY = ZoneInfo("Australia/Sydney")
REVIEWS = ROOT/"path-a/handover"
EARLIEST = datetime(2027, 2, 25, 10, tzinfo=SYDNEY)
ENTRY = "2e41f8c254c0c2a6512270d030b29dab2874f2ced413c31ff2e1f4965d0fad79"


def pairs(items):
    require(len(items) == len(dict(items)), "duplicate ballot key")
    return dict(items)


def reviewed(raw, approval, as_of, districts):
    """Independent manual source/affiliation review is required before this check."""
    release = datetime.fromisoformat(approval["released"])
    require(release.utcoffset() is not None and as_of.utcoffset() is not None and
            EARLIEST <= release <= as_of and as_of.astimezone(SYDNEY).date().isoformat() < "2027-03-13",
            "release window")
    require(approval["verified"] is True and approval["reviewer"].strip()
            and approval["source"].startswith("https://elections.nsw.gov.au/")
            and sha256(raw).hexdigest() == approval["field"], "unverified field")
    ballot = json.loads(raw, object_pairs_hook=pairs)
    require(len(ballot) == 93 and set(ballot) == set(districts), "districts")
    for candidates in ballot.values():
        require(isinstance(candidates, dict) and len(candidates) >= 2 and
                all(isinstance(s, str) and s.strip() == s and s
                    for row in candidates.items() for s in row), "invalid candidate")
    return ballot, release.astimezone(SYDNEY).date(), as_of.astimezone(SYDNEY).date()


def handover(folder, raw, approval, as_of, *, adopt=False):
    """Use a new private folder containing a byte-identical copy of the original seal."""
    require(folder.resolve().parent == REVIEWS.resolve(), "separate review folder required")
    seal = (folder/"pre-nomination.json").read_bytes()
    require(sha256(seal).hexdigest() == ENTRY, "entry seal")
    field, day, cutoff = reviewed(raw, approval, as_of, json.loads(seal)["rates"])
    receipt = folder/"reviewed-field.json"
    if not adopt:
        # Include ballot ordering, which the legacy sorted dictionary hash ignores.
        write_once(receipt, approval)
        return release_score(folder, field, day, cutoff, ENTRY)
    require(json.loads(receipt.read_bytes()) == approval, "different review")
    return nominated_field(folder, field, day, cutoff, ENTRY)

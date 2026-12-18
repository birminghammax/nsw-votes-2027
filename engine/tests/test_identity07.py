from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import pytest

from readiness.identity07 import MATCHES


def test_earlier_contests_include_losers_but_exclude_ambiguous_matches():
    assert Counter(k for k, _ in MATCHES.values()) == {"incumbent": 6, "challenger": 12}
    assert all(date.fromisoformat(day) < date(2011, 3, 25) for _, day in MATCHES.values())
    assert MATCHES["Port Macquarie", "BESSELING Peter"] == ("incumbent", "2008-10-18")
    assert MATCHES["Macquarie Fields", "FRASER Nola"] == ("challenger", "2007-03-24")
    assert MATCHES["Ryde", "TAGG Vic"] == ("challenger", "2007-03-24")
    assert ("Goulburn", "PARKER Robert") not in MATCHES
    assert ("Oxley", "AUSSIE-STONE Marcus") not in MATCHES


def test_identity_only_ballot_alignment():
    path = Path(__file__).resolve().parents[2] / ".local-data/opv-review/ballot2011.json"
    if not path.is_file():
        pytest.skip("Private 2011 identity snapshot unavailable")
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == "2991e189a9a882a3ca2a005185eb14ad310c3ad418b89baa40cda3b27112eb4d"
    names = {(district, person) for district, field in json.loads(raw).items()
             for person, label in field.items() if label in {"IND", ""}}
    assert MATCHES.keys() <= names
    assert len(names) == 103 and len(names - MATCHES.keys()) == 85

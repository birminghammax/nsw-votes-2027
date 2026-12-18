"""Validate an authorised poll transcription. Inputs use percentage points."""
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
import re
from urllib.parse import urlsplit


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def clean(value):
    if value is None:
        return None
    if not isinstance(value, str) or "\0" in value:
        raise ValueError("invalid text")
    return " ".join(value.split()) or None


def timestamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed > datetime.now(timezone.utc):
        raise ValueError("expected a past timestamp with UTC offset")
    return parsed.astimezone(timezone.utc).isoformat()


def link(url):
    parts = urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username
            or any(c.isspace() or ord(c) < 32 for c in url)):
        raise ValueError("invalid citation")
    return url


PARTIES = {
    "alp": "Labor", "labor": "Labor", "australian labor party": "Labor",
    "lib": "Liberal", "liberal": "Liberal", "nat": "Nationals", "nationals": "Nationals",
    "lnp": "Coalition", "lib/nat": "Coalition", "coalition": "Coalition",
    "grn": "Greens", "greens": "Greens", "the greens": "Greens",
    "onp": "One Nation", "phon": "One Nation", "one nation": "One Nation",
    "ind": "Independents", "independents": "Independents", "others": "Others",
    "other": "Others", "undecided": "Undecided",
}
METRICS = {"primary", "2pp", "2cp", "3pp", "preferred_premier", "approval",
           "disapproval", "net_approval", "undecided", "exhaustion"}
TEXT = ("sponsor", "mode", "population", "weighting", "undecided_method",
        "preference_method", "overlap_group", "questionnaire")
FIELDS = set(TEXT) | {"scope", "pollster", "house", "district", "wave_id", "url",
                      "estimates", "sample_size", "effective_size", "field_start",
                      "field_end", "published_at", "restricted", "correction", "partial"}


def normalise(series, partial):
    if not isinstance(series, dict) or not series:
        raise ValueError("no estimates or changed layout")
    result = {}
    for key, responses in series.items():
        metric = key.lower().strip().replace(" ", "_")
        if metric not in METRICS or metric in result or not isinstance(responses, dict) or not responses:
            raise ValueError("unrecognised or repeated question")
        values = {}
        for label, raw in responses.items():
            label = clean(label)
            if not label:
                raise ValueError("missing label")
            if metric in {"primary", "2pp", "3pp"}:
                label = PARTIES.get(label.casefold(), label)
            if label in values:
                raise ValueError("duplicated response")
            if raw is None:
                values[label] = None
                continue
            literal = str(raw).strip().removesuffix("%").strip()
            if not re.fullmatch(r"-?\d{1,3}(?:\.\d{1,8})?", literal):
                raise ValueError("invalid percentage")
            number = Decimal(literal)
            if not (-100 if metric == "net_approval" else 0) <= number <= 100:
                raise ValueError("percentage out of range")
            values[label] = number
        if metric == "primary" and "Coalition" in values and {"Liberal", "Nationals"} & values.keys():
            raise ValueError("overlapping Coalition totals")
        if metric in {"primary", "2pp", "3pp", "2cp"}:
            if metric == "2pp" and set(values) != {"Labor", "Coalition"}:
                raise ValueError("non-classic pairs require 2cp")
            if metric in {"2cp", "3pp"} and len(values) != int(metric[0]):
                raise ValueError("wrong finalist count")
            total = sum(x for x in values.values() if x is not None)
            tolerance = 1 if metric == "primary" else Decimal("0.1")
            if total > 100 + tolerance or (
                None not in values.values() and not partial and total < 100 - tolerance
            ):
                raise ValueError(f"{metric} does not reconcile")
            if metric == "primary" and len(values) < 2 and not partial:
                raise ValueError("incomplete primary")
        result[metric] = {k: None if x is None else float(x / 100) for k, x in values.items()}
    return result


def assess(data):
    """Return tier, reason and normalised evidence. No inference from headlines."""
    try:
        if not isinstance(data, dict):
            raise ValueError("unexpected layout")
        scope = clean(data.get("scope"))
        if scope and scope.upper() != "NSW_STATE":
            if scope.upper() not in {"FEDERAL", "AU_FEDERAL", "NSW_FEDERAL", "NSW_LOCAL",
                                     "VIC_STATE", "QLD_STATE", "SA_STATE", "WA_STATE",
                                     "TAS_STATE", "ACT_STATE", "NT_STATE"}:
                raise ValueError("unrecognised jurisdiction")
            return "EXCLUDED", "outside NSW state polling", None
        if data.get("restricted") is True:
            return "RESTRICTED", "restricted access", None
        if not scope or set(data) - FIELDS:
            raise ValueError("missing scope or changed layout")
        for key in ("partial", "restricted", "correction"):
            if type(data.get(key, False)) is not bool:
                raise ValueError("invalid flag")
        p = {key: clean(data.get(key)) for key in TEXT}
        p["pollster"] = clean(data["pollster"])
        p["district"] = clean(data.get("district"))
        p["house"] = clean(data["house"]).upper()
        if not p["pollster"] or p["house"] not in {"ASSEMBLY", "COUNCIL"} or (
            p["district"] and p["house"] == "COUNCIL"
        ):
            raise ValueError("invalid contest")
        p["partial"] = data.get("partial", False)
        p["estimates"] = normalise(data["estimates"], p["partial"])
        for key in ("field_start", "field_end"):
            p[key] = date.fromisoformat(data[key]).isoformat() if data.get(key) is not None else None
        if p["field_start"] and p["field_end"] and p["field_start"] > p["field_end"]:
            raise ValueError("reversed fieldwork")
        if any(p[k] and p[k] > date.today().isoformat() for k in ("field_start", "field_end")):
            raise ValueError("future fieldwork")
        published = data.get("published_at")
        p["published_at"] = timestamp(published) if published is not None else None
        if published and p["field_end"] and p["field_end"] > datetime.fromisoformat(published).date().isoformat():
            raise ValueError("publication before fieldwork ended")
        for key in ("sample_size", "effective_size"):
            n = data.get(key)
            if n is not None and (type(n) not in (int, float) or not 0 < n <= 2147483647
                                  or (key == "sample_size" and type(n) is not int)):
                raise ValueError("invalid sample")
            p[key] = n
        if data.get("url") is not None:
            link(data["url"])
        identity = [p[k] for k in ("field_start", "field_end", "sample_size", "population", "questionnaire")]
        wave = clean(data.get("wave_id"))
        if not wave and not all(identity):
            return "PROVISIONAL", "insufficient wave identity", None
        identity = [x.casefold() if isinstance(x, str) else x for x in identity]
        p["wave"] = digest([p["district"], wave or identity])
        if (not all(identity) or not p["mode"] or not published or not data.get("url")
                or p["partial"] or any(None in v.values() for v in p["estimates"].values())):
            return "PROVISIONAL", "incomplete disclosure", p
        return "VERIFIED", "validated disclosure", p
    except (AttributeError, KeyError, ValueError, TypeError, OverflowError) as error:
        return "QUARANTINED", str(error)[:160], None

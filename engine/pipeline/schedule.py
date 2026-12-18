"""Sydney wall-clock eligibility, independent of runner timezone."""
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

SYDNEY = ZoneInfo("Australia/Sydney")
ELECTION = date(2027, 3, 13)


@dataclass(frozen=True)
class Slot:
    key: str
    day: date
    kind: str
    audit: bool = False
    discovery: bool = False


def due(now: datetime, finalised=False) -> Slot | None:
    """Accept delayed starts within the nominated hour. One key per local slot."""
    if now.utcoffset() is None:
        raise ValueError("timezone required")
    local = now.astimezone(SYDNEY)
    day, hour = local.date(), local.hour
    monday = day.weekday() == 0
    if day >= ELECTION:
        if finalised or (day > ELECTION and hour != 4):
            return None
        kind = "results"
    elif monday and hour == 7:
        kind = "report"
    elif ((hour == 4 and (monday or day >= date(2027, 2, 1)))
          or (day >= date(2027, 3, 1) and hour in (10, 16, 22))):
        kind = "scan"
    else:
        return None
    weekly = monday and hour == 4
    return Slot(f"{day}/{hour:02}/{kind}", day, kind,
                weekly and day.day <= 7, weekly and kind == "scan")

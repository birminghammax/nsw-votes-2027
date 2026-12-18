"""The latest due Sydney slot remains claimable, even after a delayed or missed cron."""
from datetime import date, datetime, time, timedelta

from pipeline.schedule import SYDNEY, ELECTION

FIRST = date(2026, 12, 21)
CLOSE = datetime.combine(ELECTION, time(18), SYDNEY)


def slots(day):
    if day < FIRST or day > ELECTION:
        return []
    if day == ELECTION:
        hours = (4, 8, 12, 16)  # Four final checks before polls close.
    elif day >= date(2027, 3, 1):
        hours = (4, 10, 16, 22)
    elif day >= date(2027, 2, 1) or day.weekday() == 0:
        hours = (4,)
    else:
        return []
    return [datetime.combine(day, time(h), SYDNEY) for h in hours]


def window(now):
    if now.utcoffset() is None:
        raise ValueError("timezone required")
    day = now.astimezone(SYDNEY).date()
    nearby = [t for i in range(-7, 8) for t in slots(day + timedelta(days=i))]
    past = max((t for t in nearby if t <= now), default=None)
    future = min((t for t in nearby if t > now), default=None)
    return (past if now < CLOSE else None), future

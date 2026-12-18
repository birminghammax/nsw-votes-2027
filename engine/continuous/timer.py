"""Plan one bounded GitHub environment wait, independent of cron delivery.

Only the public calendar is used. Never read the model or publisher secrets.
"""
from bisect import bisect_right
from datetime import datetime, timezone
import json
from math import ceil
import os
from pathlib import Path
from typing import NamedTuple


class Wake(NamedTuple):
    timer: str
    earliest: int
    following: str
    collect: bool


def waits():
    # Weekly, daily, six-hourly and final four-hourly intervals. Shorter
    # variants absorb accumulated queue delays without polling GitHub.
    return sorted({1, 15, 60, 120, 720, 4320, *(period - lag for period in (240, 360, 1440, 10080)
                        for lag in (0, 5, 30))})


def plan(index, slots, now):
    if index == "probe":
        return Wake("nsw-poll-1m", int(now.timestamp()) + 55, "", True)
    if index == "retry":
        return Wake("nsw-poll-15m", int(now.timestamp()) + 900, "", True)
    if index == "resume":
        # Recovery is requested after a production check. Only arm future work.
        index = str(bisect_right(slots, now))
        if int(index) == len(slots):
            return None
    i = int(index)
    if str(i) != index or not 0 <= i < len(slots):
        raise ValueError("invalid calendar index")
    target = slots[i]
    if i and now < slots[i - 1]:
        raise ValueError("reserve must be armed during the preceding interval")
    if now >= target:
        # The previous wake was delayed across one or more slots. Ask for a
        # single due-only catch-up and continue at the first future slot.
        future = bisect_right(slots, now)
        return Wake("nsw-poll-1m", int(now.timestamp()) + 55,
                    str(future) if future < len(slots) else "", True)
    remaining = ceil((target - now).total_seconds() / 60)
    timers = waits()
    minutes = next((m for m in timers if m >= remaining), None)
    if minutes is None or minutes > remaining + 15:
        # A late restart can land between the available timer lengths. Stage a
        # shorter wait, then recompute the remainder against the original slot.
        minutes = max(m for m in timers if m < remaining)
        return Wake(f"nsw-poll-{minutes}m", int(now.timestamp()) + minutes * 60 - 5,
                    index, False)
    return Wake(f"nsw-poll-{minutes}m", int(target.timestamp()),
                str(i + 1) if i + 1 < len(slots) else "", True)


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[2] / "frontend/continuous/calendar.json"
    calendar = json.loads(path.read_text(encoding="utf8"))
    slots = list(map(datetime.fromisoformat, calendar["slots"]))
    now = datetime.now(timezone.utc)
    if now >= datetime.fromisoformat(calendar["close"]):
        print("Reserve is closed")
        raise SystemExit(0)
    wake = plan(os.environ["SLOT"], slots, now)
    if wake is None:
        print("No remaining collection")
        raise SystemExit(0)
    print("Reserve", os.environ["SLOT"], wake.timer, "earliest", datetime.fromtimestamp(wake.earliest, timezone.utc))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"timer={wake.timer}", f"earliest={wake.earliest}", f"following={wake.following}",
              f"collect={int(wake.collect)}", sep="\n", file=output)

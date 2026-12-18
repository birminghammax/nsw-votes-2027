"""Plan one bounded GitHub environment wait, independent of cron delivery.

Only the public calendar is used. Never read the model or publisher secrets.
"""
from datetime import datetime, timezone
import json
from math import ceil
import os
from pathlib import Path


def waits():
    # Weekly, daily, six-hourly and final four-hourly intervals. Shorter
    # variants absorb accumulated queue delays without polling GitHub.
    return sorted({1, *(period - lag for period in (240, 360, 1440, 10080)
                        for lag in (0, 5, 30))})


def plan(index, slots, now):
    if index == "probe":
        return "nsw-poll-1m", int(now.timestamp()) + 55, ""
    i = int(index)
    if str(i) != index or not 0 <= i < len(slots):
        raise ValueError("invalid calendar index")
    target = slots[i]
    if now >= target or (i and now < slots[i - 1]):
        raise ValueError("reserve must be armed during the preceding interval")
    remaining = ceil((target - now).total_seconds() / 60)
    if not i:
        # A one-time wait calculated at commissioning.
        name = "nsw-poll-first"
    else:
        minutes = next(m for m in waits() if m >= remaining)
        name = f"nsw-poll-{minutes}m"
    return name, int(target.timestamp()), str(i + 1) if i + 1 < len(slots) else ""


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[2] / "frontend/continuous/calendar.json"
    calendar = json.loads(path.read_text(encoding="utf8"))
    slots = list(map(datetime.fromisoformat, calendar["slots"]))
    name, earliest, following = plan(os.environ["SLOT"], slots, datetime.now(timezone.utc))
    print("Reserve", os.environ["SLOT"], name, "earliest", datetime.fromtimestamp(earliest, timezone.utc))
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"timer={name}", f"earliest={earliest}", f"following={following}", sep="\n", file=output)

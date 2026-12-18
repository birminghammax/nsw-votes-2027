"""Read-only commissioning check. No signing key, survey data or publication access."""
from base64 import b64decode
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time
import urllib.request

from .audit import BRANCH, api, get

CALENDAR = json.loads((Path(__file__).resolve().parents[2] / "frontend/continuous/calendar.json").read_text())
FIRST, NEXT = map(datetime.fromisoformat, CALENDAR["slots"][:2])
HEALTH = "https://nsw-votes-releases.maxfbirmingham.workers.dev/health.json"
RUNS = "actions/workflows/pipeline.yml/runs?branch=main&per_page=30"
FIELDS = ("version", "hash", "cutoff", "checked", "updated", "partial")


class Pending(Exception):
    """A specific public condition is still outstanding."""


def require(condition, message):
    if not condition:
        raise Pending(message)


def health():
    req = urllib.request.Request(HEALTH, headers={"User-Agent": "NSWVotesAudit/1.0"})
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)


def verify(now, *, baseline=False):
    report = health()
    require(report["status"] == "ok" and report["due"] is None, "Waiting for healthy confirmed data")
    data = json.loads(get("/forecast.json"))
    require(data["partial"] is False, "Source check incomplete")
    require(all(data[k] == report[k] for k in ("version", "checked", "updated")),
            "Release service and site disagree")
    checked = datetime.fromisoformat(data["checked"])
    require(checked <= now + timedelta(minutes=2), "Unexpected future check time")
    if not baseline:
        require(FIRST <= checked < NEXT, "Monday collection still outstanding")
        require(report["next"] == NEXT.isoformat(), "Incorrect next slot")
    digest = data["hash"]
    require(re.fullmatch("[a-f0-9]{64}", digest), "Invalid digest")
    version = data["version"]
    require(re.fullmatch(r"\d{8}-[0-9a-f]{16}", version), "Invalid version")
    payload = get("/snapshots/" + digest + ".json")
    require(sha256(payload).hexdigest() == digest, "Public snapshot digest mismatch")
    study = json.loads(payload)
    require(study["version"] == version and study["cutoff"] == data["cutoff"] and
            len(study["settings"]) == 72 and len(study["districts"]) == 93
            and study["draws"] == 50000, "Forecast contents incomplete")
    for path in ("/", "/scenarios"):
        page = get(path).decode("utf8")
        require(f'data-forecast="{digest}"' in page, "Page version mismatch")
        if path == "/":
            require(f'data-checked="{data["checked"]}"' in page and version in page,
                    "Home page check time mismatch")

    head = api("git/ref/heads/" + BRANCH)
    require(head, "Missing receipt branch")
    commit = head["object"]["sha"]
    record = json.loads(b64decode(api("contents/verified.json?ref=" + commit)["content"]))
    require(all(type(record[k]) is type(data[k]) and record[k] == data[k] for k in FIELDS),
            "Waiting for matching public receipt")
    run_id = record["run"]
    require(type(run_id) is int, "Invalid receipt run")
    run = api("actions/runs/" + str(run_id))
    require(run["head_branch"] == "main" and run["path"] == ".github/workflows/pipeline.yml"
            and run["head_sha"] == record["commit"] and run["conclusion"] == "success",
            "Waiting for successful production run")
    require(run["event"] in ("schedule", "workflow_dispatch"), "Unexpected trigger")
    return (f"Verified {version} with {len(data['sources'])} surveys. Checked {checked.isoformat()}. "
            f"Forecast updated {data['updated']}. SHA-256 {digest}. "
            f"Receipt {commit} from {run['event']} run {run_id}.")


def report(message, *, recover=False):
    print(message)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as out:
        print(message, file=out)
    if recover:
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("recover=yes", file=out)


def monitor(phase, *, clock=lambda: datetime.now(timezone.utc), sleep=time.sleep):
    baseline = phase == "baseline"
    if phase not in ("baseline", "observe", "confirm"):
        raise ValueError("Unknown monitoring phase")
    if not baseline and not FIRST - timedelta(minutes=10) <= clock() < NEXT:
        raise ValueError("Outside the commissioning window")
    # An independent check can start just before 04:00. An early timer cannot
    # trigger an early poll. Give running production work priority.
    end = clock() + timedelta(minutes={"baseline": 2, "observe": 25, "confirm": 75}[phase])
    while clock() < end:
        now = clock()
        if not baseline and now < FIRST:
            sleep(min(30, (FIRST-now).total_seconds()))
            continue
        try:
            result = verify(now, baseline=baseline)
        except Pending as issue:
            print(now.isoformat(), str(issue))
        except (OSError, ValueError, TypeError, KeyError) as issue:
            print(now.isoformat(), "Readback unavailable", type(issue).__name__)
        else:
            report(result)
            return
        if phase == "observe" and now >= FIRST + timedelta(minutes=10):
            try:
                active = any(run["status"] != "completed" for run in api(RUNS)["workflow_runs"])
            except (OSError, ValueError, TypeError, KeyError):
                active = True
            if not active:
                report("Public verification incomplete. Requesting one due-only recovery.", recover=True)
                return
        sleep(15 if baseline else 45)
    if phase == "observe":
        # The separate dispatch checks for active jobs again before starting.
        report("Continuing to monitor the first collection.", recover=True)
        return
    raise SystemExit("No complete, confirmed publication within the monitoring window")


if __name__ == "__main__":
    monitor(os.environ["PHASE"])

from datetime import datetime
import pytest
from pipeline.schedule import due, SYDNEY


def local(value, **kwargs):
    return due(datetime.fromisoformat(value).replace(tzinfo=SYDNEY), **kwargs)


def test_monday_dst_and_first_monday():
    for utc in ("2026-06-07T18:27+00:00", "2026-10-04T17:05+00:00"):
        slot = due(datetime.fromisoformat(utc))
        assert slot.kind == "scan" and slot.discovery
        assert slot.audit == (utc[5:7] == "10")
    assert local("2026-10-05T04:59").key == "2026-10-05/04/scan"
    assert due(datetime.fromisoformat("2026-10-04T20:00+00:00")).kind == "report"
    assert local("2026-10-06T04:00") is None
    with pytest.raises(ValueError):
        due(datetime(2026, 10, 5, 4))


def test_ramp_and_results():
    assert local("2027-02-07T04:00").kind == "scan"
    assert local("2027-02-07T10:00") is None
    slots = [local(f"2027-03-01T{h:02}:00") for h in range(24)]
    assert [h for h, s in enumerate(slots) if s] == [4, 7, 10, 16, 22]
    assert sum(s.discovery for s in slots if s) == 1
    assert local("2027-03-12T22:00").kind == "scan"
    assert local("2027-03-13T23:00").kind == "results"
    assert local("2027-03-14T22:00") is None
    assert local("2027-04-05T04:00").audit
    assert local("2027-04-05T04:00", finalised=True) is None


def test_workflow_guards():
    from pathlib import Path

    workflow = (Path(__file__).resolve().parents[2] / ".github/workflows/pipeline.yml").read_text(encoding="utf-8")
    assert workflow.count("timezone: Australia/Sydney") == workflow.count("- cron:") - 1
    assert "- cron: '11,23,41 19 18 12 *'" in workflow
    for cron in ("0 4 * 1,12 1", "0 4 * 2 *", "0 4,10,16,22 1-12 3 *", "0 4,8,12,16 13 3 *",
                 "45 3 * 1-3,12 *", "37 4 * 1-3,12 *", "37 10,16,22 1-12 3 *", "37 8,12,16 13 3 *"):
        assert f"- cron: '{cron}'" in workflow
    assert "group: nsw-path-a-2027" in workflow
    assert "cancel-in-progress: false" in workflow
    assert "github.ref == 'refs/heads/main'" in workflow
    assert "python -u -m continuous" in workflow
    assert "python -m pipeline" not in workflow and "DATABASE_URL" not in workflow
    assert "secrets.PATH_A_INPUTS" in workflow and "secrets.PATH_A_KEY" in workflow
    assert "contents: write" not in workflow.split("\n  receipt:\n")[0]
    assert "DUE_ONLY: ${{ inputs.due_only || inputs.follow_up }}" in workflow
    retry = workflow.split("\n  retry:\n")[1].split("\n  reserve:\n")[0]
    assert "inputs.due_only && !inputs.follow_up && !inputs.verify_only" in retry
    assert "needs.forecast.result == 'failure'" in retry and "needs.forecast.outputs.retry == 'yes'" in retry
    assert "slot=retry" in retry and "secrets." not in retry and "actions/checkout" not in retry


def test_reserve_covers_every_slot_without_drifting_or_recursing_after_close():
    from datetime import timedelta
    import json
    from pathlib import Path
    from continuous.timer import plan, waits
    root = Path(__file__).resolve().parents[2]
    schedule = json.loads((root / "frontend/continuous/calendar.json").read_text())["slots"]
    slots = list(map(datetime.fromisoformat, schedule))
    start = slots[0] - timedelta(days=2)
    assert plan("0", slots, start) == ("nsw-poll-1440m", int(start.timestamp()) + 86395, "0", False)
    assert plan("probe", slots, start) == ("nsw-poll-1m", int(start.timestamp()) + 55, "", True)
    assert plan("retry", slots, start) == ("nsw-poll-15m", int(start.timestamp()) + 900, "", True)
    now = slots[0] + timedelta(minutes=3)
    for i, target in enumerate(slots[1:], 1):
        name, earliest, following, collect = plan(str(i), slots, now)
        assert collect
        delay = int(name.removeprefix("nsw-poll-").removesuffix("m"))
        assert delay in waits()
        assert earliest == int(target.timestamp())
        now += timedelta(minutes=delay, seconds=22)
        assert target <= now <= target + timedelta(minutes=6)
        assert following == (str(i + 1) if i < 85 else "")
    for arg in ("86", "01", "-1", "1.5", "1", "abc"):
        with pytest.raises(ValueError):
            plan(arg, slots, start)
    assert plan("0", slots, now).following == ""
    assert plan("resume", slots, now) is None
    workflow = (root / ".github/workflows/reserve.yml").read_text(encoding="utf8")
    assert "secrets." not in workflow and "contents: write" not in workflow
    assert "gh workflow run pipeline.yml --ref main -f due_only=true" in workflow
    assert 'elif [[ "$COLLECT" == 1 ]]' in workflow
    assert 'if [[ "$SLOT" == retry ]]' in workflow and "-f follow_up=true" in workflow
    pipeline = (root / ".github/workflows/pipeline.yml").read_text(encoding="utf8")
    repair = pipeline.split("\n  reserve:\n")[1].split("\n  receipt:\n")[0]
    assert "actions: write" in repair and "secrets." not in repair and "actions/checkout" not in repair
    assert 'test(" (probe|retry)$")' in repair and "slot=resume" in repair


def test_reserve_recovers_stale_jobs_and_stages_short_waits_without_collecting_early():
    from datetime import timedelta, timezone
    import json
    from pathlib import Path
    from continuous.timer import plan
    calendar = Path(__file__).resolve().parents[2] / "frontend/continuous/calendar.json"
    slots = list(map(datetime.fromisoformat, json.loads(calendar.read_text())["slots"]))
    # Even a multi-slot delay requires just one due-only catch-up.
    late = slots[36] + timedelta(minutes=7)
    assert plan("34", slots, late) == ("nsw-poll-1m", int(late.timestamp()) + 55, "37", True)
    assert plan("85", slots, slots[-1]).following == ""
    for i in (1, 7, 34, 35, 82, 83, 85):
        for lag in (1, 10, 31, 76, 175, 420, 840, 3000, 8703):
            now = (slots[i-1] + timedelta(minutes=lag)).astimezone(timezone.utc)
            if now >= slots[i]:
                continue
            wake = plan("resume", slots, now)
            assert wake == plan(str(i), slots, now)
            for _ in range(15):
                minutes = int(wake.timer.removeprefix("nsw-poll-").removesuffix("m"))
                now += timedelta(minutes=minutes, seconds=30)
                assert now.timestamp() >= wake.earliest
                if wake.collect:
                    break
                assert wake.following == str(i)
                wake = plan(wake.following, slots, now)
            assert wake.collect and slots[i] <= now <= slots[i] + timedelta(minutes=17)
            assert wake.following == (str(i+1) if i < 85 else "")

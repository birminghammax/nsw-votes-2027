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

    workflow = (Path(__file__).resolve().parents[2] / ".github/workflows/pipeline.yml").read_text()
    assert workflow.count("timezone: Australia/Sydney") == workflow.count("- cron:") == 4
    assert "group: nsw-assembly-pipeline" in workflow
    assert "cancel-in-progress: false" in workflow
    assert "vars.ENABLE_PIPELINE == 'true'" in workflow
    assert "ENABLE_LLM_EXTRACTION: 'false'" in workflow
    assert "python -m pipeline" in workflow

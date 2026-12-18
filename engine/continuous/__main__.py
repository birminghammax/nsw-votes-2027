"""GitHub entry point. No file-based override, demo data or custom target."""
from base64 import b64decode
from pathlib import Path
import os
from tempfile import TemporaryDirectory
from datetime import datetime

from auto_model import _inputs
from .calendar import SYDNEY, CLOSE, window
from .replay import replay
from .run import run
from .transport import Archive


def main():
    archive = Archive(os.environ.pop("PATH_A_KEY"))
    with TemporaryDirectory() as folder:
        bundle = Path(folder) / "inputs-v1.json.gz"
        bundle.write_bytes(b64decode(os.environ.pop("PATH_A_INPUTS"), validate=True))
        _inputs(bundle)
        dispatched = os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch"
        if dispatched and os.getenv("VERIFY_ONLY") == "true":
            replay(archive, bundle)
            return
        reserve = dispatched and os.getenv("DUE_ONLY") == "true"
        manual = dispatched and not reserve
        retry = run(archive, bundle, manual=manual)
        # A monitor outage must never roll back a confirmed forecast.
        print("Collection monitor", archive.verify_monitor())
        now = datetime.now(SYDNEY)
        if now < CLOSE and os.getenv("GITHUB_OUTPUT"):
            live = archive.current()
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
                print("### Production verified", file=summary)
                print(live["version"], "·", len(live["sources"]), "surveys · checked", live["checked"], file=summary)
                print("\nSHA-256", live["hash"], file=summary)
            with open(os.environ["GITHUB_OUTPUT"], "a") as output:
                if window(now)[1] is not None:
                    print("ensure_reserve=yes", file=output)
                if reserve and retry:
                    print("retry=yes", file=output)
                if manual or now.weekday() == 0 and (reserve or os.getenv("SCHEDULE", "").startswith("0 4")):
                    print("receipt=yes", file=output)


if __name__ == "__main__":
    main()

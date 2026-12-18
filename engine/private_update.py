"""Run only from the repository root with python -B engine/private_update.py."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

from pass4 import review
from readiness import intake, update
from readiness.lock import OUT, verify


def isolation(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "subprocess.Popen"}:
        raise PermissionError("private rehearsal is offline")
    if event == "sqlite3.connect":
        target = args[0]
        if str(target).startswith("file:"):
            target = Path.from_uri(str(target).split("?")[0])
        if not Path(target).resolve().is_relative_to((OUT / "updates").resolve()):
            raise PermissionError("private SQLite only")
    if event == "open" and isinstance(args[0], str) and args[1] and set(args[1]) & set("wax+"):
        if not Path(args[0]).resolve().is_relative_to((OUT / "updates").resolve()):
            raise PermissionError("private output only")


def main():
    parser = argparse.ArgumentParser(description="Synthetic offline scheduled scan and replay")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--replay", metavar="RUN")
    action.add_argument("--scan", metavar="RUN", help="append a synthetic release to a rehearsal")
    parser.add_argument("--file", type=Path, help="synthetic JSON under .local-data/readiness/inbox")
    parser.add_argument("--cutoff", type=datetime.fromisoformat)
    parser.add_argument("--approval", help="independently reviewed SHA-256 of the fixture")
    args = parser.parse_args()
    if args.scan and not (args.file and args.cutoff):
        parser.error("--scan requires --file and --cutoff")
    if not args.scan and (args.file or args.cutoff or args.approval):
        parser.error("release arguments require --scan")
    sys.addaudithook(review.guard)
    sys.addaudithook(isolation)
    update.check_sources()
    root = OUT / "updates"
    name = args.replay or args.scan or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = root / name
    if not name.isalnum() or folder.resolve().parent != root.resolve():
        parser.error("expected a private run identifier")
    print("Private synthetic evidence", folder, flush=True)
    if args.scan:
        path = args.file.resolve()
        if path.parent != (OUT / "inbox").resolve() or path.suffix != ".json":
            parser.error("expected a synthetic JSON fixture in the private inbox")
        previous = intake.snapshots(folder)
        if not previous or any(v["manifest"]["hashes"] != update.check_sources()
                               for _, _, v in previous):
            parser.error("incompatible or empty rehearsal")
        print(intake.scan(folder, args.cutoff, path.read_bytes(), update.forecast,
                          approval=args.approval))
    elif args.replay:
        update.validate(folder)
    else:
        update.demonstrate(folder)
    verify()


if __name__ == "__main__":
    main()

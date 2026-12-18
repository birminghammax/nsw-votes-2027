"""Separate public readback. No access to signing material or the private archive."""
from base64 import b64decode
from hashlib import sha256
import json
import os
import re
import urllib.error
import urllib.request

SITE = "https://nsw-votes-2027.maxfbirmingham.workers.dev"
API = "https://api.github.com/repos/birminghammax/nsw-votes-2027/"
BRANCH = "codex/forecast-receipts"


def get(url):
    request = urllib.request.Request(SITE + url, headers={
        "User-Agent": "NSWVotesAudit/1.0 (+https://github.com/birminghammax/nsw-votes-2027)",
        "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def api(path, body=None):
    request = urllib.request.Request(API+path, method="GET" if body is None else "POST",
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Content-Type": "application/json", "Accept": "application/vnd.github+json"},
        data=None if body is None else json.dumps(body).encode())
    if path.startswith("git/refs/") and body:
        request.method = "PATCH"
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 404 and path.startswith("git/ref/") and body is None:
            return None
        raise


def audit():
    data = json.loads(get("/forecast.json"))
    digest = data["hash"]
    if not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("digest")
    payload = get("/snapshots/" + digest + ".json")
    if sha256(payload).hexdigest() != digest or json.loads(payload)["version"] != data["version"]:
        raise ValueError("snapshot mismatch")
    record = {k:data[k] for k in ("version", "hash", "cutoff", "checked", "updated", "partial")}
    head = api("git/ref/heads/" + BRANCH)
    parent = head["object"]["sha"] if head else None
    if parent:
        # A backup or health check can verify an already recorded collection.
        # Read the exact parent used below, so a moving branch cannot mix runs.
        file = api("contents/verified.json?ref=" + parent)
        if file.get("encoding") != "base64":
            raise ValueError("unsupported receipt encoding")
        prior = json.loads(b64decode(file["content"]))
        if type(prior.get("run")) is int and all(
                k in prior and type(prior[k]) is type(v) and prior[k] == v
                for k, v in record.items()):
            # A job can have saved a receipt even though another job in that
            # run failed. Let a later successful verification repair that link.
            previous = api("actions/runs/" + str(prior["run"]))
            if previous["conclusion"] == "success" and previous["head_sha"] == prior.get("commit"):
                print("Already recorded production digest", digest, "on", BRANCH, parent)
                return
    record["run"] = int(os.environ["GITHUB_RUN_ID"])
    record["commit"] = os.environ["GITHUB_SHA"]
    tree = api("git/trees", dict(tree=[dict(path="verified.json", type="blob", mode="100644",
                                            content=json.dumps(record, indent=2)+"\n")]))
    commit = api("git/commits", dict(message="Verify Path A " + digest[:12], tree=tree["sha"],
                                     parents=[parent] if parent else []))
    if head:
        api("git/refs/heads/" + BRANCH, dict(sha=commit["sha"], force=False))
    else:
        api("git/refs", dict(ref="refs/heads/" + BRANCH, sha=commit["sha"]))
    print("Recorded production digest", digest, "on", BRANCH, commit["sha"])


if __name__ == "__main__":
    audit()

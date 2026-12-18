"""The runner only holds a data signing key. Private records are encrypted before transit."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
import os
import time
import zlib

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import httpx

SERVICE = "https://nsw-votes-releases.maxfbirmingham.workers.dev"
SITE = "https://nsw-votes-2027.maxfbirmingham.workers.dev"


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(obj):
    return sha256(encode(obj)).hexdigest()


class Archive:
    def __init__(self, secret, *, service=SERVICE, site=SITE):
        self.service = service
        self.site = site
        key = b64decode(secret, validate=True)
        self.signer = Ed25519PrivateKey.from_private_bytes(key)
        private = HKDF(algorithm=SHA256(), length=32, salt=None,
                       info=b"nsw-votes-2027/intake").derive(key)
        self.cipher = AESGCM(private)
        self.client = httpx.Client(timeout=35, follow_redirects=False, trust_env=False)

    def request(self, path, data=None, *, optional=False):
        method = "GET" if data is None else "POST"
        stamp = str(int(time.time()))
        body = b"" if data is None else encode(data)
        signed = "\n".join(("nsw-votes-2027", stamp, method, path, sha256(body).hexdigest()))
        signature = b64encode(self.signer.sign(signed.encode())).decode()
        response = self.client.request(method, self.service + path, content=body,
                                       headers={"Content-Type": "application/json",
                                                "X-Time": stamp, "X-Signature": signature})
        if optional and response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()

    def load(self):
        raw = self.request("/private")
        self.revision = raw["revision"]
        if not self.revision:
            return None, raw["pending"]
        data = b64decode(raw["encrypted"], validate=True)
        plain = self.cipher.decrypt(data[:12], data[12:], str(self.revision).encode())
        return json.loads(zlib.decompress(plain)), raw["pending"]

    def save(self, state):
        nonce = os.urandom(12)
        raw = self.cipher.encrypt(nonce, zlib.compress(encode(state)), str(self.revision + 1).encode())
        data = dict(revision=self.revision, encrypted=b64encode(nonce + raw).decode())
        self.revision = self.request("/store", data)["revision"]

    def current(self):
        return self.request("/forecast.json", optional=True)

    def publish(self, old, update):
        return self.request("/publish", dict(expected=old and old["id"], revision=self.revision, **update))

    def _monitor_status(self, *, allow_rearm):
        for pause in (0, 3, 10):
            time.sleep(pause)
            try:
                response = self.client.get(self.service + "/health.json", timeout=10)
                if response.status_code != 503:
                    response.raise_for_status()
                report = response.json()
                status = report.get("status") if isinstance(report, dict) else None
                if response.status_code == 200 and status in ("ok", "partial", "due", "closed"):
                    return status
                if response.status_code == 503 and status in ("monitor delayed", "overdue", "unavailable"):
                    if status == "monitor delayed" and allow_rearm:
                        return status
                    raise ValueError("Collection monitor reported " + status)
                raise ValueError("Invalid collection monitor response")
            except (httpx.HTTPError, ValueError):
                if pause == 10:
                    raise

    def verify_monitor(self):
        """Only re-arm a lost alarm. A missed collection stays visible to the scheduler."""
        status = self._monitor_status(allow_rearm=True)
        if status != "monitor delayed":
            return status
        print("::warning::Collection monitor delayed. Requesting a new alarm.")
        try:
            self.request("/monitor", {"revision": self.revision})
        except (httpx.HTTPError, ValueError):
            # A lost reply can follow a successful write. Verify the heartbeat independently.
            print("::warning::Could not confirm the alarm request. Checking the heartbeat.")
        time.sleep(2)  # The service schedules the alarm one second after the request.
        return self._monitor_status(allow_rearm=False)

    def verify(self, release, *, pages=True):
        """Read through the production origin. Verify the bytes used by the explorer."""
        origin = self.site if pages else self.service
        def get(path):
            return self.client.get(origin + path, headers={"Cache-Control": "no-cache"}).raise_for_status()
        if get("/forecast.json").json() != release:
            raise ValueError("live metadata mismatch")
        payload = get("/snapshots/" + release["hash"] + ".json").content
        if sha256(payload).hexdigest() != release["hash"] or json.loads(payload)["version"] != release["version"]:
            raise ValueError("live aggregate mismatch")
        if not pages:
            return
        for path in ("/", "/scenarios", "/sources", "/methodology", "/history", "/polls",
                     "/database", "/distribution", "/scorecard"):
            html = get(path).text
            if ('data-forecast="' + release["hash"] + '"' not in html or
                    "Work in progress." not in html or
                    path == "/" and ('data-checked="' + (release["checked"] or "") + '"' not in html
                                     or release["version"] not in html) or
                    path == "/scenarios" and "Scenario Explorer" not in html):
                raise ValueError("unexpected live page " + path)

    def verify_retry(self, release, *, pages=True):
        for pause in (0, 3, 10):
            time.sleep(pause)
            try:
                return self.verify(release, pages=pages)
            except (httpx.HTTPError, ValueError):
                if pause == 10:
                    raise

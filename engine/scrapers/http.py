"""Bounded, anonymous requests to reviewed endpoints only. Never follow redirects."""
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from io import BytesIO
from ipaddress import ip_address
import re
import socket
from urllib.parse import urlsplit

import httpx
from protego import Protego

from .base import Document, LayoutError, RateLimiter, fingerprint

AGENT = "NSWVotesBot"
WIKI_AGENT = f"{AGENT}/1.0 (https://github.com/birminghammax) httpx/{httpx.__version__}"
LIMIT = 8_000_000


class FetchError(Exception):
    def __init__(self, message, status=None, tier="QUARANTINED"):
        super().__init__(message)
        self.status, self.tier = status, tier


def public_endpoint(url):
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.port not in (443, None) or "\\" in url or parts.fragment):
        raise FetchError("review HTTPS endpoint")
    addresses = socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ip_address(a[4][0]).is_global for a in addresses):
        raise FetchError("non-public address")


def retry_delay(value):
    if not value:
        return 0
    if value.isdecimal():
        return int(value)
    until = parsedate_to_datetime(value)
    return (until - datetime.now(timezone.utc)).total_seconds()


@dataclass
class Fetch:
    status: int
    digest: str
    etag: str | None
    modified: str | None
    document: Document | None = None


def decode(body, mime):
    if mime == "application/pdf":
        import pdfplumber
        try:
            with pdfplumber.open(BytesIO(body)) as pdf:
                if len(pdf.pages) > 100:
                    raise LayoutError("PDF page limit")
                return "\n".join(page.extract_text() for page in pdf.pages)
        except Exception as exc:
            raise LayoutError("unreadable PDF") from exc
    return body.decode("utf-8-sig")


class Collector:
    def __init__(self, client, limiter=None, check=public_endpoint):
        self.client = client
        self.limiter = limiter or RateLimiter()
        self.check = check

    def request(self, url, interval, headers):
        wiki = urlsplit(url).hostname == "en.wikipedia.org"
        for attempt in range(3):
            self.limiter.acquire(url, interval)
            self.check(url)
            self.client.cookies.clear()
            delay = 2 ** attempt
            try:
                with self.client.stream("GET", url, follow_redirects=False,
                                        headers={"User-Agent": WIKI_AGENT if wiki else AGENT, **headers}) as response:
                    status = response.status_code
                    if wiki and (status == 429 or status >= 500):
                        raise FetchError("Wikipedia unavailable, defer to later collection", status)
                    if status not in (408, 429, 500, 502, 503, 504):
                        body = bytearray()
                        if status == 200:
                            for chunk in response.iter_bytes(chunk_size=65536):
                                body.extend(chunk)
                                if len(body) > LIMIT:
                                    raise FetchError("document too large", status)
                        return status, response.headers, bytes(body)
                    delay = max(delay, retry_delay(response.headers.get("Retry-After")))
            except httpx.TransportError:
                status = None
            if delay > 60 or attempt == 2:
                raise FetchError("temporary fetch failure", status)
            self.limiter.wait(delay)

    def fetch(self, url, interval, digest=None, etag=None, modified=None):
        robots = urlsplit(url)._replace(path="/robots.txt", query="", fragment="").geturl()
        status, headers, body = self.request(robots, interval, {})
        if status == 200:
            text = body.decode("utf-8-sig")
            if ("<html" in text.lower() or len(body) > 512000
                    or headers.get("content-type", "").startswith("text/html")):
                raise FetchError("invalid robots response", status, "RESTRICTED")
            policy = Protego.parse(text)
            if not policy.can_fetch(url, AGENT):
                raise FetchError("robots exclusion", status, "RESTRICTED")
            rate = policy.request_rate(AGENT)
            if rate and (rate.start_time or rate.end_time or not rate.requests):
                raise FetchError("review robots request window", status, "RESTRICTED")
            interval = max(interval, policy.crawl_delay(AGENT) or 0,
                           rate.seconds / rate.requests if rate else 0)
            host = urlsplit(url).hostname
            self.limiter.deadlines[host] = self.limiter.clock() + interval
        elif status not in (404, 410):
            raise FetchError("robots unavailable", status, "RESTRICTED")
        conditions = {}
        if etag:
            conditions["If-None-Match"] = etag
        if modified:
            conditions["If-Modified-Since"] = modified
        status, headers, body = self.request(url, interval, conditions)
        if status == 304 and digest and conditions:
            return Fetch(status, digest, etag, modified)
        if status in (401, 402, 403, 407, 451) or 300 <= status < 400:
            raise FetchError("requires access review", status, "RESTRICTED")
        if status != 200 or not body:
            raise FetchError("missing document", status)
        mime = headers.get("Content-Type", "").split(";")[0].strip().lower()
        if re.search(rb"captcha|subscribe to (?:continue|read)|sign in to (?:continue|read)"
                     rb"|verify you are human|type=['\"]password", body, re.I):
            raise FetchError("access challenge", status, "RESTRICTED")
        result = Fetch(status, fingerprint(body), headers.get("etag"), headers.get("last-modified"))
        if result.digest != digest:
            result.document = Document(url, body, mime, decode(body, mime))
        return result

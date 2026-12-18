"""Shared adapter contract. Extraction returns untrusted percentage-point records."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from hashlib import sha256
from time import monotonic, sleep
from urllib.parse import urlsplit

from nsw_votes.polls import assess


def fingerprint(body: bytes) -> str:
    return sha256(body).hexdigest()


class RateLimiter:
    """Serial requests share a per-host deadline, including robots and retries."""
    def __init__(self, clock=monotonic, wait=sleep):
        self.clock, self.wait = clock, wait
        self.deadlines = {}

    def acquire(self, url, seconds):
        host = urlsplit(url).hostname
        delay = self.deadlines.get(host, 0) - self.clock()
        if delay > 0:
            self.wait(delay)
        self.deadlines[host] = self.clock() + max(1, seconds)


class LayoutError(ValueError):
    """Expected fields or layout missing. Quarantine this retrieval."""


@dataclass(frozen=True)
class Document:
    url: str
    body: bytes
    media_type: str  # MIME without parameters
    text: str  # decoded UTF-8, or extracted PDF text


class Scraper(ABC):
    def __init__(self, name: str, config: dict):
        self.name, self.config = name, config

    @abstractmethod
    def extract(self, document: Document) -> list[dict]:
        """Return raw poll mappings, or {kind: lead, url, title} for review.
        Official results may return {kind: results, csv: bytes, year: str}.
        Raise LayoutError for unknown layouts. Never fetch links here.
        """

    def validate(self, record):
        return assess(record)

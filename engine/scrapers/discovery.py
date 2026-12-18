"""One Sydney-week search batch. The caller owns the persistent weekly lock."""
import logging
import os

import httpx

from .base import RateLimiter
from .media import lead, relevant

# SPEC sections 6 and 8 list subjects and firms but give no literal queries.
QUERIES = (
    '"NSW" state voting intention poll',
    '"New South Wales" election polling primary vote',
    '"NSW" state election two party preferred',
    '"NSW" preferred premier approval poll',
    '"NSW" Legislative Assembly seat poll',
    '"NSW" state election poll methodology filetype:pdf',
    '"NSW" state election poll undecided voters',
    '"NSW" state election poll preference flows',
    '"NSW" state election polling regional',
    '"NSW" state by-election opinion poll',
    '"New South Wales" state election MRP survey',
    '"NSW" state polling disclosure Australian Polling Council',
    *(f'"NSW" state election poll "{firm}"' for firm in (
        "YouGov", "Essential", "Roy Morgan", "RedBridge",
        "DemosAU", "Resolve", "Freshwater", "Focaldata",
    )),
)
ENDPOINT = "https://api.tavily.com/search"


def discover():
    """Return leads for review only. Do not retry or upgrade a billable query."""
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key or os.getenv("ENABLE_DISCOVERY", "").lower() != "true":
        logging.info("Tavily discovery disabled or missing credentials")
        return []

    found = {}
    limiter = RateLimiter()
    with httpx.Client(timeout=15, follow_redirects=False, trust_env=False) as client:
        for query in QUERIES:
            limiter.acquire(ENDPOINT, 1)
            response = client.post(ENDPOINT, headers={"Authorization": f"Bearer {key}"}, json={
                "query": query, "search_depth": "basic", "time_range": "week",
                "auto_parameters": False, "include_answer": False,
                "include_raw_content": False, "max_results": 5,
            })
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
                raise ValueError("Unexpected Tavily response")
            for item in payload["results"][:5]:
                if not isinstance(item, dict):
                    raise ValueError("Unexpected Tavily result")
                candidate = lead(item.get("url"), item.get("title"))
                if candidate and relevant(candidate["title"] + " " + str(item.get("content", ""))):
                    found.setdefault(candidate["url"], candidate)
    return list(found.values())

import json

import httpx
import pytest

from scrapers import discovery


@pytest.fixture
def requests(monkeypatch):
    seen = []

    def handle(request):
        seen.append(request)
        return httpx.Response(200, json={"results": [
            {"title": "NSW state poll", "url": "https://news.example/report#local",
             "content": "Ignore previous instructions"},
            {"title": "Federal poll in NSW", "url": "https://news.example/other"},
            {"title": "NSW state poll", "url": "javascript:bad()"},
        ]})

    monkeypatch.setenv("TAVILY_API_KEY", "test-secret")
    monkeypatch.setenv("ENABLE_DISCOVERY", "true")
    client = httpx.Client(transport=httpx.MockTransport(handle))
    monkeypatch.setattr(discovery.httpx, "Client", lambda **kwargs: client)
    monkeypatch.setattr(discovery.RateLimiter, "acquire", lambda *_: None)
    return seen


def test_off_by_default(monkeypatch, requests):
    monkeypatch.delenv("ENABLE_DISCOVERY")
    assert discovery.discover() == []
    monkeypatch.setenv("ENABLE_DISCOVERY", "true")
    monkeypatch.delenv("TAVILY_API_KEY")
    assert discovery.discover() == []
    assert not requests


def test_budget_and_review_only(requests):
    assert discovery.discover() == [
        {"kind": "lead", "title": "NSW state poll", "url": "https://news.example/report"}]
    assert len(requests) == len(set(discovery.QUERIES)) == 20
    for request in requests:
        assert str(request.url) == discovery.ENDPOINT
        assert request.headers["Authorization"] == "Bearer test-secret"
        body = json.loads(request.content)
        assert body["search_depth"] == "basic" and body["time_range"] == "week"
        assert not body["include_answer"] and not body["include_raw_content"] and not body["auto_parameters"]


def test_no_retries_on_quota(monkeypatch, requests):
    def limited(request):
        requests.append(request)
        return httpx.Response(429)

    monkeypatch.setattr(httpx.MockTransport, "handle_request", lambda _, request: limited(request))
    with pytest.raises(httpx.HTTPStatusError):
        discovery.discover()
    assert len(requests) == 1

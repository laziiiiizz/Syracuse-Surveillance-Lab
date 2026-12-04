import io
import json
import urllib.error

import pytest

from surveillance_lab import live
from surveillance_lab.opensky import KSYR_BOX


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_request_asks_for_the_box_and_returns_the_payload(monkeypatch):
    seen = {}

    def fake_urlopen(url, timeout):
        seen["url"] = url
        return FakeResponse(json.dumps({"time": 1795200000, "states": []}).encode())

    monkeypatch.setattr(live.urllib.request, "urlopen", fake_urlopen)
    assert live.fetch_states(KSYR_BOX) == ({"time": 1795200000, "states": []}, 0)
    assert seen["url"] == live.STATES_URL + "?lamin=42.6&lamax=43.6&lomin=-76.6&lomax=-75.6"


def test_rate_limit_returns_the_wait_the_server_asks_for(monkeypatch):
    def limited(url, timeout):
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", {"X-Rate-Limit-Retry-After-Seconds": "37"}, None)

    monkeypatch.setattr(live.urllib.request, "urlopen", limited)
    assert live.fetch_states(KSYR_BOX) == (None, 37)


def test_other_http_errors_are_raised(monkeypatch):
    def broken(url, timeout):
        raise urllib.error.HTTPError(url, 503, "Service Unavailable", {}, None)

    monkeypatch.setattr(live.urllib.request, "urlopen", broken)
    with pytest.raises(urllib.error.HTTPError):
        live.fetch_states(KSYR_BOX)

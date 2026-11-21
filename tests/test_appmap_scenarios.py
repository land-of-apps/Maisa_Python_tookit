"""Scenario tests for the KPU client, written for the AppMap runtime analysis.

They run the SDK against tests/fake_maisa.py, an in-process HTTP server, with
a made-up API key; no Maisa account or service is used. Each test asserts what
a caller should see, so a failing test is a finding in
appmap-analysis/REPORT.md.

test_client_starts_with_the_newest_httpx_it_allows passes with the locked
dependencies (httpx 0.25.2) and fails in a fresh install, where pip picks
httpx 0.28.x; see the report.
"""
import pytest

import maisa
from maisa import Maisa
from tests.fake_maisa import FakeMaisa

API_KEY = "test-key-not-a-real-secret"


@pytest.fixture
def service():
    with FakeMaisa() as fake:
        yield fake


@pytest.fixture
def elsewhere():
    with FakeMaisa() as fake:
        yield fake


def _client(fake, **kw):
    return Maisa(api_key=API_KEY, base_url=fake.url, **kw)


# --- What works -------------------------------------------------------------

def test_run_returns_the_kpu_result(service):
    response = _client(service).kpu.run(query="What is six times seven?")
    assert response.result == "42"
    assert response.intents[0].solved is True


def test_api_key_is_sent_to_maisa(service):
    _client(service).kpu.run(query="hello")
    assert service.requests[0]["api_key"] == API_KEY


def test_fast_run_is_sent_once(service):
    _client(service).kpu.run(query="hello")
    assert len(service.requests) == 1


def test_explain_steps_is_sent_as_a_query_parameter(service):
    _client(service).kpu.run(query="hello", explain_steps=True)
    assert "explain_steps=true" in service.requests[0]["path"]


def test_client_needs_an_api_key(monkeypatch):
    monkeypatch.delenv("MAISA_API_KEY", raising=False)
    with pytest.raises(maisa.MaisaError):
        Maisa(base_url="http://127.0.0.1:1")


def test_client_starts_with_the_newest_httpx_it_allows(service):
    """Finding 4 (fresh install only). pyproject.toml allows httpx < 1; the
    client should start with whichever version pip installs."""
    client = _client(service)
    assert client.kpu.run(query="hello").result == "42"


# --- Findings: these fail on this revision ----------------------------------

def test_slow_kpu_run_is_sent_only_once(service):
    """Finding 1. A KPU run does work (and counts toward usage) each time it is
    received. A slow run should not be sent again without a way for the server
    to tell the copies are one request."""
    service.set(delay=2)
    with pytest.raises(maisa.APITimeoutError):
        _client(service, timeout=1).kpu.run(query="a long task")
    keys = {r["idempotency_key"] for r in service.requests}
    assert len(service.requests) == 1 or (None not in keys and len(keys) == 1), \
        f"{len(service.requests)} identical runs sent, idempotency keys: {keys}"


def test_api_key_stays_with_maisa_after_a_redirect(service, elsewhere):
    """Finding 2. If a reply redirects to another host, the API key should not
    go with the request."""
    service.set(redirect_to=elsewhere.url)
    try:
        _client(service).kpu.run(query="confidential question")
    except Exception:
        pass
    assert [r["api_key"] for r in elsewhere.requests if r["api_key"]] == []


def test_error_shaped_success_reply_is_not_a_result(service):
    """Finding 3. A 200 reply that carries an error and no result should raise,
    not come back as a KpuRunResponse."""
    service.set(error_shaped=True)
    try:
        response = _client(service).kpu.run(query="hello")
    except Exception:
        return  # raising is the correct answer
    pytest.fail(f"the error reply came back as a result: result={response.result!r}")

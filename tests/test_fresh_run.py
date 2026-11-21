"""Fresh-run scenario tests: error replies, the async client and logging, which
the appmap-analysis branch did not drive. They run against the mock Maisa API
in tests/fake_maisa.py with a made-up key; a failing test is a finding
candidate in appmap-analysis/FRESH-RUN.md.
"""
import logging

import pytest

import maisa
from maisa import AsyncMaisa, Maisa
from tests.fake_maisa import FakeMaisa

API_KEY = "test-key-not-a-real-secret"


@pytest.fixture
def service():
    with FakeMaisa() as mock:
        yield mock


def test_bad_request_is_not_retried(service):
    service.set(status=400)
    with pytest.raises(maisa.BadRequestError):
        Maisa(api_key=API_KEY, base_url=service.url).kpu.run(query="hello")
    assert len(service.requests) == 1


def test_rate_limit_is_retried_after_the_wait(service):
    service.set(status=429, fail_times=1, retry_after=0)
    result = Maisa(api_key=API_KEY, base_url=service.url).kpu.run(query="hello")
    assert result.result == "42" and len(service.requests) == 2


def test_debug_logs_do_not_contain_the_api_key(service, caplog):
    caplog.set_level(logging.DEBUG)
    Maisa(api_key=API_KEY, base_url=service.url).kpu.run(query="hello")
    assert API_KEY not in caplog.text


def test_server_error_on_a_kpu_run_is_not_resent_blindly(service):
    """Finding candidate. A 500 can arrive after the KPU has done the work; a
    resend should be recognisable as the same request (idempotency key)."""
    service.set(status=500)
    with pytest.raises(maisa.InternalServerError):
        Maisa(api_key=API_KEY, base_url=service.url).kpu.run(query="a task")
    keys = {r["idempotency_key"] for r in service.requests}
    assert len(service.requests) == 1 or (None not in keys and len(keys) == 1), \
        f"{len(service.requests)} identical runs sent, idempotency keys: {keys}"


async def test_async_slow_run_is_sent_only_once(service):
    """Finding candidate. The async client should behave like the sync one."""
    service.set(delay=2)
    with pytest.raises(maisa.APITimeoutError):
        await AsyncMaisa(api_key=API_KEY, base_url=service.url, timeout=1).kpu.run(query="a long task")
    keys = {r["idempotency_key"] for r in service.requests}
    assert len(service.requests) == 1 or (None not in keys and len(keys) == 1), \
        f"{len(service.requests)} identical runs sent, idempotency keys: {keys}"

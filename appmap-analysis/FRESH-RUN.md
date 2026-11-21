# Fresh run compared with the rebuilt analysis — Maisa Python SDK

**Branch:** `appmap-fresh-run`, started from the project's code (`76e0208`) · **Date:** 2026-11-21

The rebuilt analysis (`appmap-analysis` branch) covered the synchronous KPU call. This fresh run
started over from the project's code and drove what it did not: error replies (400, 429, 500), the
async client (`AsyncMaisa`), and the SDK's debug logging. Five tests in `tests/test_fresh_run.py`
run against the mock Maisa API (`tests/fake_maisa.py`, now with an error-status switch) with a
made-up key, recorded with AppMap in the locked environment (httpx 0.25.2).

**Recording config.** `maisa`, the mock API and the fresh-run tests. The retry path runs through
private helpers (`_retry_request`, `_should_retry`, `_calculate_retry_timeout`, `_build_headers`),
all recorded by default; no config change was needed.

## Result

| Test | Result | Relation to the rebuilt findings |
| --- | --- | --- |
| A 400 reply is not retried | ✅ pass | — |
| A 429 reply is retried after the wait, then succeeds | ✅ pass | — |
| Debug logs do not contain the API key | ✅ pass | — |
| A 500 on a KPU run is not resent blindly | ❌ fail | **Same cause as #2** (KPU runs resent with no idempotency key), triggered by a server error instead of a timeout |
| The async client sends a slow run only once | ❌ fail | **Same cause as #2**, in `AsyncMaisa` |

## What the recordings show

| Recording | `_build_headers` | `_retry_request` | `_should_retry` | Requests the mock received |
| --- | --- | --- | --- | --- |
| 500 on a KPU run | 3 | 2 | 2 (both true for 500) | 3 identical, `idempotency_key: None` |
| Async slow run | 3 | 2 | 0 (timeouts skip it) | 3 identical, `idempotency_key: None` |

## Summary

No new finding. The fresh run showed that the resend behind finding #2 is wider than timeouts:
any 5xx reply to `kpu.run` makes the client send the same run again, twice, and the async client
does the same. The fix named in `REPORT.md` (an idempotency header, or no automatic retry for
`kpu.run`) covers both. Error handling for 400 and 429 and the logging of the key are sound.

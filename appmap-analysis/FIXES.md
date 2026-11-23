# Fixes for the AppMap findings — Maisa Python SDK

**Branch:** `appmap-fix` (built on `appmap-analysis` and `appmap-fresh-run`) · **Date:** 2026-11-21

Each finding in `REPORT.md` and `FRESH-RUN.md` has a fix on this branch. The finding's failing test
now passes, and the AppMap recording of that test was made again to show the new flow. To accept
a fix, merge the commit that makes it (or the whole branch); to decline one, leave it out.

Tests: the scenario and fresh-run tests pass with the locked install (httpx 0.25.2) and with a
fresh install (httpx 0.28.1). The rest of the existing suite passes (251); `tests/api_resources`
still needs the project's mock server on port 4010, as before. The scenario tests use the mock API
in `tests/fake_maisa.py`; no Maisa account or live service is used.

| # | Finding | Fix | Where | Test that now passes |
| --- | --- | --- | --- | --- |
| 1 | A fresh install (httpx 0.28) cannot create a client | Pass a proxy to httpx only when one is set, as `proxies` before 0.28 and `proxy` from 0.28 (`_proxy_kwargs`) | `src/maisa/_base_client.py` | `test_client_starts_with_the_newest_httpx_it_allows` (fresh install) |
| 2 | A slow KPU run is sent three times with nothing marking the copies | `_idempotency_header = "Idempotency-Key"`; the key is kept on the request options so each retry sends the same one | `src/maisa/_base_client.py` | `test_slow_kpu_run_is_sent_only_once`, `test_server_error_on_a_kpu_run_is_not_resent_blindly`, `test_async_slow_run_is_sent_only_once` |
| 3 | On a redirect to another host, the API key and the query go with it | `follow_redirects=False` for the sync and async clients | `src/maisa/_base_client.py` | `test_api_key_stays_with_maisa_after_a_redirect` |
| 4 | A 200 reply with an error and no result comes back as a result | `kpu.run` raises `KpuRunError` when `result` or `intents` is missing | `src/maisa/resources/kpu.py`, `_exceptions.py` | `test_error_shaped_success_reply_is_not_a_result` |

## Risk analysis

| Fix | What could go wrong | How likely | Mitigation |
| --- | --- | --- | --- |
| 1 | With httpx 0.28, a caller that passes a proxy *mapping* now gets a `TypeError` with a clear message (httpx 0.28 accepts one proxy URL) | Low | The message says to pass `http_client=` with `mounts=`; a single proxy URL works |
| 2 | Retries are still sent; they are recognisable only if Maisa's API honours `Idempotency-Key`. A server that rejects unknown headers would fail every POST | Low (servers ignore unknown headers) | Confirm with Maisa that the API deduplicates on the key; until then the behaviour is no worse than today |
| 3 | A deployment whose base URL redirects (for example http → https, or a trailing-slash redirect) now gets an error instead of the response | Low to medium | Use the final URL as `base_url`; the error names the 3xx status |
| 4 | A caller that handled an error-shaped reply itself now gets an exception | Low | `KpuRunError` carries the reply's error text |

## Before and after, as AppMap recorded it

Each fix's before graph, code change and after graph are side by side in
[`before-after/BEFORE-AFTER.md`](before-after/BEFORE-AFTER.md).

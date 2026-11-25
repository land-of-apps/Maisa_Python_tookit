# Confidential report: Maisa Python SDK (one security issue, three reliability issues)

**To:** Maisa security / engineering team (contact to be confirmed)
**From:** Elizabeth Lawler, Founder, AppMap (AppLand Inc.)
**Date:** DRAFT, 25 November 2026
**Status:** Private. Not published.

## What we are asking

We found one security issue and three reliability issues in your public Python SDK (`maisaai/python-sdk`). We are reporting the security issue privately so you can fix it first. We will follow your disclosure policy. If you don't have one, we propose 90 days. One of the reliability issues, #1 below, stops every new install from working, so you may want to fix it first. Each issue comes with a proposed fix and the test that proves it.

## What we tested, and how

- **Version:** `76e0208` (11 Mar 2024). On 25 November 2026 this was still the latest public commit.
- We ran the public code on our own computers only, against a **mock** Maisa API with a made-up key. No Maisa account or service was used.
- AppMap recorded each test run: every function call with its arguments and return values. Each finding rests on **a test that fails on the current code and passes with the fix**, plus the **recording**. We re-ran all the tests on 25 November 2026, both with a fresh install (httpx 0.28.1) and with the versions pinned in your `requirements-dev.lock` (httpx 0.25.2). Every finding still reproduces.

## Summary

Severities are our suggestion.

| # | Suggested severity | Type | What could happen |
| --- | --- | --- | --- |
| 3 | Medium | **Security** | If a request is redirected to another host, the customer's API key **and their query text** go with it |
| 1 | Medium | Reliability | A fresh `pip install` cannot create a client at all |
| 2 | Medium | Reliability | A slow KPU run is sent three times, with nothing marking the copies as one request |
| 4 | Low | Reliability (only if the API sends such replies) | A 200 reply that carries an error comes back as if it were a result |

## The security finding

### 3 · Medium · The API key follows a redirect to another host

**Where:** `src/maisa/_base_client.py` line 807 (sync client) and line 1341 (async client), `follow_redirects=True`

**What an attacker would get.** The customer's Maisa API key and the text of the query they sent. They would need to make a Maisa API request answer with a redirect. That could be a proxy between the customer and Maisa, a misconfigured base URL, or a compromised or spoofed endpoint. With the key, they can call Maisa as that customer.

**What happens.** The SDK sends its key in a custom `X-API-Key` header. httpx removes the standard `Authorization` header when a redirect leaves the original host, but it keeps custom headers. The test answers the first request with `307 Location: <second host>`. The second host's log shows the same `POST /v1/kpu/run` arriving with `X-API-Key` and the body `{"query": "confidential question"}`. The recording shows the header being built with the key.

**How to reproduce.** Test `test_api_key_stays_with_maisa_after_a_redirect`. With a fresh install, this test can't run until #1 is fixed. With the lockfile versions it fails, which shows the issue.

**Why a static scan missed it.** Semgrep (`p/python`, `p/security-audit`, `p/secrets`) and Bandit reported nothing about it. `follow_redirects=True` is a normal setting, and it is safe with the standard `Authorization` header because httpx protects that one. The leak depends on a difference that only shows at run time: httpx protects one header name and not the one this SDK uses.

**Suggested fix.** `follow_redirects=False` for the sync and async clients. Alternatively, follow a redirect only when the host stays the same.

**Risk of the fix.** Low to medium. A deployment whose base URL redirects, for example http → https or a trailing-slash redirect, now gets an error naming the 3xx status instead of the response. Use the final URL as `base_url`.

## Reliability findings

### 1 · Medium · A fresh install cannot create a client

**What happens.** `pyproject.toml` accepts any httpx below 1.0, so `pip install` picks httpx 0.28.1 today. That release removed the `proxies` argument, and the SDK still passes it. `Maisa(api_key=…)` raises `TypeError: Client.__init__() got an unexpected keyword argument 'proxies'` for anyone who installs into a new environment. Your own lockfile pins 0.25.2, which is why your tests still pass.

**Suggested fix.** Pass a proxy to httpx only when one is set: as `proxies` before 0.28, and as `proxy` from 0.28 on. Or pin `httpx<0.28` until then. Keep a CI job that installs without the lockfile.

**Risk of the fix.** Low. With httpx 0.28, a caller that passes a proxy mapping now gets a `TypeError` with a clear message, because httpx 0.28 accepts only one proxy URL.

**Test:** `test_client_starts_with_the_newest_httpx_it_allows`.

### 2 · Medium · A slow KPU run is sent three times

**What happens.** When a request times out, or the server answers 500, the client retries, by default twice. A KPU run is not a read: running it three times may do the work three times and bill it three times, unless your server already recognizes the copies by some other means. Our mock doesn't, so please tell us if yours does. The SDK has a slot for an idempotency key (a header that lets the server recognize a retry as the same request), but it is not set, so the server sees three unrelated requests (`idempotency_key: None` on all three, recorded).

**Suggested fix.** Set `_idempotency_header = "Idempotency-Key"` and keep the key on the request options, so every retry sends the same key.

**Risk of the fix.** Low. Retries are still sent. They are only recognizable as one request if your API honors `Idempotency-Key`. Until it does, the behavior is no worse than today.

**Tests:** `test_slow_kpu_run_is_sent_only_once`, `test_server_error_on_a_kpu_run_is_not_resent_blindly`, `test_async_slow_run_is_sent_only_once`.

### 4 · Low · An error in a 200 reply comes back as a result (question for you: does your API ever send this?)

**What happens.** With strict validation off (the default), `{"error": "KPU execution failed", "result": null}` becomes a normal `KpuRunResponse` with `result=None`, although the type says `result` is always a string. The caller has to know to check for it.

**What we don't know.** The reply shape here comes from our mock. `KpuRunResponse` has no `error` field, so we can't tell whether your API ever answers 200 with an error. If it never does, this is only a hardening suggestion and you can ignore it.

**Suggested fix.** `kpu.run` raises `KpuRunError` when `result` or `intents` is missing.

**Risk of the fix.** Low. A caller that handled such replies itself now gets an exception that carries the reply's error text.

**Test:** `test_error_shaped_success_reply_is_not_a_result`.

## What we did not test

Your hosted API, file uploads beyond the existing tests, and streaming. Passing tests show these findings are closed, not that the SDK is secure.

## What we can send you

The test files, one patch per fix, the AppMap recordings before and after each fix, and a short video. All of it is in a private repository. We can give your team access or send it as a file.

Elizabeth Lawler
Founder, AppMap · elizabeth@appmap.io

# AppMap Runtime Analysis — Maisa Python SDK (KPU client)

**Scope:** `maisa` at `76e0208` · **Date:** 2026-11-21 ·
**Branch:** `appmap-analysis` (recording config, scenario tests, this report)

**Method:** runtime analysis. Nine scenario tests in `tests/test_appmap_scenarios.py` were
recorded with AppMap (appmap-python 4.0.0, CLI 3.206.0), run inside a Docker container, twice:
with the project's locked dependencies (httpx 0.25.2, pydantic 2.4.2) and in a fresh install
(httpx 0.28.1, pydantic 2.14.4, which is what `pip install` picks today).

> ⚠️ **How this analysis works.** AppMap records every function call, argument and return value
> while tests run. The existing tests replace the network with `respx` or a mock API server, so
> they never exercise timeouts, redirects or unusual replies. Nine scenario tests were written for
> this analysis against `tests/fake_maisa.py`, an in-process HTTP server that can answer slowly,
> redirect to another host, or send an error in a 200 reply. A made-up API key was used; no Maisa
> account or service was touched. Every test asserts what a caller should see, so a failing test is
> a finding. Produced with the beta `appmap-analyze` skill.

## What the code does

The SDK is the Python client for Maisa's API. `client.kpu.run(query=…)` sends a task to the KPU,
Maisa's reasoning engine, and returns its result as a `KpuRunResponse`. The client adds the API
key to every request as an `X-API-Key` header, retries requests that time out, and turns the JSON
reply into typed objects.

## Summary

| Severity | Findings | Action required |
| --- | --- | --- |
| 🔴 High | 0 | — |
| 🟡 Medium | 3 (#1, #2, #3) | Make the client start on current httpx; stop resending KPU runs blindly; keep the key on Maisa's host |
| 🟢 Low | 1 (#4) | Treat an error-shaped 200 reply as an error |

In the locked environment 6 of 9 scenario tests pass and 3 fail (#2, #3, #4). In a fresh install,
#1 stops the client from starting at all.

## Findings

### 1 · 🟡 MEDIUM — A fresh install cannot create a client

**File:** [src/maisa/_base_client.py:804](../src/maisa/_base_client.py#L804) ·
**Evidence:** failing test `test_client_starts_with_the_newest_httpx_it_allows` (fresh install);
recorded exception ([evidence](evidence/fresh-install/test_client_starts_with_the_newest_httpx_it_allows.appmap.json), event 8)

**Background.** `pyproject.toml` accepts any httpx below 1.0, so `pip install` today picks httpx
0.28.1. That release removed the `proxies` argument, and the SDK still passes it when it builds
its HTTP client.

```
$ node analyze.mjs tree tmp/appmap-fresh/pytest/test_client_starts_with_the_newest_httpx_it_allows.appmap.json --params --depth 3
test_appmap_scenarios._client(fake=<tests.fake_maisa.FakeMaisa object at 0…, kw={})  !! TypeError: Client.__init__() got an unexpected keyword argument 'proxies'   <thread 1>
  FakeMaisa#url (get)() -> http://127.0.0.1:41689
  _utils.is_given(obj=NOT_GIVEN) -> False
  BaseClient#_enforce_trailing_slash(url=URL('http://127.0.0.1:41689')) -> URL('http://127.0.0.1:41689')
…
```

**What is off.** `Maisa(api_key=…)` raises `TypeError` for anyone who installs the SDK into a new
environment. In the fresh-install run, six of the nine scenario tests fail on this one line
(`plain-run-fresh-install.txt`).

**Fix.** Stop passing `proxies` to `httpx.Client` (pass a transport or `mounts` instead), or cap
the dependency at `httpx<0.28` until then. Keep a CI job that installs without the lock file. The
regression test is `test_client_starts_with_the_newest_httpx_it_allows`, run in that job.

### 2 · 🟡 MEDIUM — A slow KPU run is sent three times, with nothing marking the copies as one request

**File:** [src/maisa/_base_client.py:930](../src/maisa/_base_client.py#L930) ·
**Evidence:** failing test `test_slow_kpu_run_is_sent_only_once`; recorded request log and headers
([evidence](evidence/test_slow_kpu_run_is_sent_only_once.appmap.json), events 254, 305, 366, 406)

**Background.** When a request times out, the client retries it, by default twice. A KPU run is a
POST that does work, and counts toward usage, each time Maisa receives it. The client can add an
idempotency key (a header that lets the server recognise a retry as the same request), but this
SDK sets none (`_idempotency_header = None`).

```
kpu.run("a long task")        timeout=1s, the service answers after 2s
  _request ── POST /v1/kpu/run ──▶ times out
  _retry_request ── POST /v1/kpu/run ──▶ times out
    _retry_request ── POST /v1/kpu/run ──▶ times out
  !! APITimeoutError                      service received 3 identical runs (recorded)
```

```
$ node analyze.mjs tree tmp/appmap-locked/pytest/test_slow_kpu_run_is_sent_only_once.appmap.json --params --focus request --depth 3
…
SyncAPIClient#request(cast_to=<class 'maisa.types.kpu_run_response.Kp…, options=FinalRequestOptions(method='post', url=…, remaining_retries=None, stream=False, stream_cls=None)  !! APITimeoutError: Request timed out.  [5.90s]   <thread 1>
  SyncAPIClient#_request(cast_to=<class 'maisa.types.kpu_run_response.Kp…, options=FinalRequestOptions(method='post', url=…, remaining_retries=None, stream=False, stream_cls=None)  !! APITimeoutError: Request timed out.  [5.90s]
…
    BaseClient#_remaining_retries(remaining_retries=None, options=FinalRequestOptions(method='post', url=…) -> 2
…
    SyncAPIClient#_retry_request(options=FinalRequestOptions(method='post', url=…, cast_to=<class 'maisa.types.kpu_run_response.Kp…, remaining_retries=2, response_headers=None, stream=False, stream_cls=None)  !! APITimeoutError: Request timed out.  [4.90s]
…
```

`_build_headers` is recorded three times (events 254, 305, 366), each without an idempotency
header. The mock service's recorded request log (event 406) holds three identical entries:
`{'path': '/v1/kpu/run', …, 'idempotency_key': None, 'body': '{"query": "a long task"}'}`.

**What is right.** Retrying on timeout is a sensible default for reads, and the retry count can be
set per client.

**What is off.** One slow task, from the caller's side a single failed call, makes the KPU run it
three times, three times the work and usage, and any side effects of the task happen three times.

**Fix.** Set `_idempotency_header = "Idempotency-Key"` (if Maisa's API honours it) so retries are
recognisable, or do not retry `kpu.run` on timeout by default. The regression test is
`test_slow_kpu_run_is_sent_only_once`.

### 3 · 🟡 MEDIUM — On a redirect to another host, the API key and the query go with it

**File:** [src/maisa/_base_client.py:807](../src/maisa/_base_client.py#L807) ·
**Evidence:** failing test `test_api_key_stays_with_maisa_after_a_redirect`; recorded headers and
request log ([evidence](evidence/test_api_key_stays_with_maisa_after_a_redirect.appmap.json), events 256, 371)

**Background.** The client follows redirects (`follow_redirects=True`). httpx removes the standard
`Authorization` header when a redirect leaves the original host, but this SDK sends its key in a
custom `X-API-Key` header, which httpx keeps.

```
kpu.run("confidential question")
  _build_headers → {… 'x-api-key': 'test-key-not-a-real-secret' …}       (event 256)
  POST 127.0.0.1:46451/v1/kpu/run ──▶ 307 Location: 127.0.0.1:34449/…
  POST 127.0.0.1:34449/v1/kpu/run   X-API-Key and body sent again        (event 371)
```

Recorded request log of the second host (event 371): `[{'path': '/v1/kpu/run', 'api_key':
'test-key-not-a-real-secret', 'idempotency_key': None, 'body': '{"query": "confidential
question"}'}]`. The redirect itself happens inside httpx, which is not recorded; the mock
servers' logs are the evidence for where the request went.

**What is off.** A proxy, a misconfigured base URL, or a compromised endpoint that answers with a
redirect receives the customer's Maisa key and their query text.

**Fix.** Do not follow redirects for API calls (`follow_redirects=False`), or follow them only
when the host is unchanged. The regression test is `test_api_key_stays_with_maisa_after_a_redirect`.

### 🟢 Low

- **4** · An error in a 200 reply comes back as a result —
  [_base_client.py:561](../src/maisa/_base_client.py#L561) — with strict validation off (the
  default), `{"error": …, "result": null}` is turned into
  `KpuRunResponse(intents=None, result=None, downloadable_files=None, error='KPU execution failed')`
  (recorded return value, event 239,
  [evidence](evidence/test_error_shaped_success_reply_is_not_a_result.appmap.json)), although
  `result` and `intents` are required fields. Raise when a reply carries `error` or misses
  required fields; regression test `test_error_shaped_success_reply_is_not_a_result`.

## Checks performed

| Check | Result | Note |
| --- | --- | --- |
| Install from scratch | 🟡 → #1 | client fails to start with httpx 0.28.1 |
| Retries of requests that do work | 🟡 → #2 | three identical POSTs, no idempotency header |
| Where the API key is sent | 🟡 → #3 | followed a redirect to a second host |
| Replies that carry an error | 🟢 → #4 | parsed as a result |
| Normal KPU run, key on the right host, query parameters | ✅ | 5 passing scenario tests |
| Recorder side effects | ✅ none | the same tests fail with and without the recorder |
| Noise check | ✅ | all recorded calls are the SDK's own code or the analysis tests |

## What the recordings showed

| # | Evidence | Found by the recording, or confirmed by it |
| --- | --- | --- |
| 1 | recorded exception, failing test | confirmed: the `TypeError` and the line that raises it |
| 2 | count, recorded headers and request log, failing test | found: three identical runs and no idempotency header |
| 3 | recorded headers and request log, failing test | found: the key and the query reached the second host |
| 4 | recorded return value, failing test | found: the error reply typed as a `KpuRunResponse` |

All four rest on recorded evidence and a failing test; three were found by the recordings, one
confirmed.

<details>
<summary><b>Analysis detail</b> — tests, environments, tooling</summary>

### Tests written for this analysis

`tests/test_appmap_scenarios.py`: nine tests. `tests/fake_maisa.py`: the mock API.

### Environments

- **Locked:** httpx 0.25.2 and pydantic 2.4.2 from `requirements-dev.lock`; current versions of
  `time-machine` and `dirty-equals`, whose locked versions do not build on Python 3.12. Output in
  `plain-run.txt`.
- **Fresh install:** `pip install -e .` with no lock file; output in
  `plain-run-fresh-install.txt`.

### Existing tests

The 212 tests in `tests/api_resources` need the project's mock API server on `127.0.0.1:4010`
(`scripts/mock`), which was not run here; they fail on connection errors in `plain-run.txt` and are
not part of this analysis. The rest of the existing suite passes.

### About the tooling

httpx does not go through `http.client`, so outgoing requests do not appear as HTTP events in the
recordings. The SDK's own request functions (`_build_request`, `_build_headers`, `_retry_request`,
`_process_response`) are recorded with their values, and the mock servers' request logs are
recorded as return values.

</details>

## How this analysis was invoked

- **Request:** rebuild the AppMap analysis of the Maisa Python SDK for the Forgepoint review.
- **Run:** `APPMAP=true APPMAP_DISPLAY_PARAMS=true python -m pytest tests/test_appmap_scenarios.py`
  in `python:3.12-slim` with the project mounted at `/src`, in each environment.

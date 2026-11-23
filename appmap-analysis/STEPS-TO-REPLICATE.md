# Steps to replicate: Maisa Python toolkit

One section per finding in `REPORT.md`. Each gives the test that shows it, the command that runs and records just that test, the saved recording, and what to look for. Do steps 1 and 2 of `setup/SETUP.md` first (build the image, install the project). Run every command from the project folder.

The tests assert what a caller should see, so on the published code (`main`) a finding's test **fails**. On `appmap-fix` it passes; `fix-evidence/` holds that recording. Recordings land in `tmp/appmap/`.

Record every test at once:

```sh
./appmap-analysis/setup/run-python.sh . ". /venv/bin/activate && APPMAP=true APPMAP_DISPLAY_PARAMS=true python -m pytest tests/test_appmap_scenarios.py"
```

## 1 · Medium · A fresh install cannot create a client

From the report: **File:** [src/maisa/_base_client.py:804](../src/maisa/_base_client.py#L804) · **Evidence:** failing test `test_client_starts_with_the_newest_httpx_it_allows` (fresh install); recorded exception ([evidence](evidence/fresh-install/test_client_starts_with_the_newest_httpx_it_allows.appmap.json), event 8)

- **Test:** `test_client_starts_with_the_newest_httpx_it_allows` in `tests/test_appmap_scenarios.py`
- **Run and record just this test:**

  ```sh
  ./appmap-analysis/setup/run-python.sh . ". /venv/bin/activate && APPMAP=true APPMAP_DISPLAY_PARAMS=true python -m pytest tests/test_appmap_scenarios.py::test_client_starts_with_the_newest_httpx_it_allows"
  ```
- **Saved recording:** `evidence/fresh-install/test_client_starts_with_the_newest_httpx_it_allows.appmap.json`
- **After the fix:** check out `appmap-fix` and run the same command; the test passes. `FIXES.md` names the matching recording in `fix-evidence/`.
- **What to look for:** the report section above names the events and recorded values; open the recording in the AppMap extension, or print its calls with the appmap-analyze skill's `analyze.mjs tree <recording> --params`.

## 2 · Medium · A slow KPU run is sent three times, with nothing marking the copies as one request

From the report: **File:** [src/maisa/_base_client.py:930](../src/maisa/_base_client.py#L930) · **Evidence:** failing test `test_slow_kpu_run_is_sent_only_once`; recorded request log and headers ([evidence](evidence/test_slow_kpu_run_is_sent_only_once.appmap.json), events 254, 305, 366, 406)

- **Test:** `test_slow_kpu_run_is_sent_only_once` in `tests/test_appmap_scenarios.py`
- **Run and record just this test:**

  ```sh
  ./appmap-analysis/setup/run-python.sh . ". /venv/bin/activate && APPMAP=true APPMAP_DISPLAY_PARAMS=true python -m pytest tests/test_appmap_scenarios.py::test_slow_kpu_run_is_sent_only_once"
  ```
- **Saved recording:** `evidence/test_slow_kpu_run_is_sent_only_once.appmap.json`
- **After the fix:** check out `appmap-fix` and run the same command; the test passes. `FIXES.md` names the matching recording in `fix-evidence/`.
- **What to look for:** the report section above names the events and recorded values; open the recording in the AppMap extension, or print its calls with the appmap-analyze skill's `analyze.mjs tree <recording> --params`.

## 3 · Medium · On a redirect to another host, the API key and the query go with it

From the report: **File:** [src/maisa/_base_client.py:807](../src/maisa/_base_client.py#L807) · **Evidence:** failing test `test_api_key_stays_with_maisa_after_a_redirect`; recorded headers and request log ([evidence](evidence/test_api_key_stays_with_maisa_after_a_redirect.appmap.json), events 256, 371)

- **Test:** `test_api_key_stays_with_maisa_after_a_redirect` in `tests/test_appmap_scenarios.py`
- **Run and record just this test:**

  ```sh
  ./appmap-analysis/setup/run-python.sh . ". /venv/bin/activate && APPMAP=true APPMAP_DISPLAY_PARAMS=true python -m pytest tests/test_appmap_scenarios.py::test_api_key_stays_with_maisa_after_a_redirect"
  ```
- **Saved recording:** `evidence/test_api_key_stays_with_maisa_after_a_redirect.appmap.json`
- **After the fix:** check out `appmap-fix` and run the same command; the test passes. `FIXES.md` names the matching recording in `fix-evidence/`.
- **What to look for:** the report section above names the events and recorded values; open the recording in the AppMap extension, or print its calls with the appmap-analyze skill's `analyze.mjs tree <recording> --params`.

## 4 · Low · An error in a 200 reply comes back as a result —

From the report: An error in a 200 reply comes back as a result — [_base_client.py:561](../src/maisa/_base_client.py#L561) — with strict validation off (the default), `{"error": …, "result": null}` is turned into `KpuRunResponse(intents=None, result=None, downloadable_files=None, error='KPU execution failed')` (recorded return value, event 239, [evidence](evidence/test_error_shaped_success_reply_is_not_a_result.appmap.json)), although `result` and `intents` are required fields. Raise when a reply carries `error` or misses required fields; regression test `test_error_shaped_success_reply_is_not_a_result`. ## Checks performed | Check | Result | Note | | --- | --- | --- | | Install from scratch | 🟡 → #1 | client fails to start with httpx 0.28.1 | | Retries of requests that do work | 🟡 → #2 | three identical POSTs, no idempotency header | | Where the API key is sent | 🟡 → #3 | followed a redirect to a second

- **Test:** `test_error_shaped_success_reply_is_not_a_result` in `tests/test_appmap_scenarios.py`
- **Run and record just this test:**

  ```sh
  ./appmap-analysis/setup/run-python.sh . ". /venv/bin/activate && APPMAP=true APPMAP_DISPLAY_PARAMS=true python -m pytest tests/test_appmap_scenarios.py::test_error_shaped_success_reply_is_not_a_result"
  ```
- **Saved recording:** `evidence/test_error_shaped_success_reply_is_not_a_result.appmap.json`
- **After the fix:** check out `appmap-fix` and run the same command; the test passes. `FIXES.md` names the matching recording in `fix-evidence/`.
- **What to look for:** the report section above names the events and recorded values; open the recording in the AppMap extension, or print its calls with the appmap-analyze skill's `analyze.mjs tree <recording> --params`.

## Browse the recordings

The AppMap command-line tool has a small web interface for looking through recordings: a
dashboard, the endpoints, the hotspots (where time went), and each recording's call tree.
First build each folder's index (once, and again after adding recordings); without it `query ui` stops with "query DB not found". From the project folder:

```sh
npx @appland/appmap@latest index --appmap-dir appmap-analysis/evidence && npx @appland/appmap@latest query ui --appmap-dir appmap-analysis/evidence
npx @appland/appmap@latest index --appmap-dir appmap-analysis/fix-evidence && npx @appland/appmap@latest query ui --appmap-dir appmap-analysis/fix-evidence
npx @appland/appmap@latest index --appmap-dir appmap-analysis/fresh-evidence && npx @appland/appmap@latest query ui --appmap-dir appmap-analysis/fresh-evidence
npx @appland/appmap@latest index --appmap-dir appmap-analysis/traces && npx @appland/appmap@latest query ui --appmap-dir appmap-analysis/traces
npx @appland/appmap@latest index --appmap-dir tmp/appmap && npx @appland/appmap@latest query ui --appmap-dir tmp/appmap    # anything you recorded yourself
```

`evidence/` holds the recordings behind the findings, `fix-evidence/` the same scenarios after
the fix, `fresh-evidence/` a second run, and `traces/` every recording from the last runs.

It opens in your browser. Add `--port 4000` for a fixed address, or `--no-open` when an agent
starts it for someone else. It runs only on the computer that starts it (localhost), so the
person looking has to be on that computer. To share with someone elsewhere, use the videos or
the diagram pages. From the command line, or for an agent: `appmap query tree <recording>`,
`appmap query hotspots`, and `appmap query mcp` (the same queries as tools for an AI agent). To give Claude Code those tools for an indexed folder:
`claude mcp add appmap-query -- npx -y @appland/appmap@latest query mcp --appmap-dir <folder>`.

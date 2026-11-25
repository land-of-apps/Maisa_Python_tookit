# Runtime review: Maisa Python SDK

@dividedmind: for your review. Code tested: `76e0208`, still upstream's latest on 25 Nov 2026.

## How to read this review

**Rafał: please review this before anything goes to the company.** Each report has four sections:

1. **Runtime check.** Was each finding found or confirmed by running the code? And would it still show with the AppMap recorder switched off?
2. **Coverage.** The defect classes that runtime tools look for, and whether this analysis covered each one:
   - **IAST** (inside the app while tests run)
   - **RASP** (inside the app in production, blocking attacks)
   - **DAST** (from outside, over HTTP)
   - runtime reliability
3. **Exploitability confidence** for each issue.
4. **Questions for you.** These include the untested candidates.

**Coverage key:** **Found** = a finding came out of this class. **Clean** = a passing scenario test covers it. **Not tested** = applies to this project but was not tried (a gap). **N/A** = doesn't apply to this kind of project.

**Exploitability confidence** is how sure we are that an attacker could use the defect in a real deployment. It is separate from whether the defect is real: every finding listed here was reproduced on 25 Nov 2026.
- **High:** default setup, a clear attacker path, and the behavior doesn't depend on our mocks.
- **Medium:** real, but needs a precondition we did not verify, such as attacker position, a non-default mode or how the real tool behaves.
- **Low:** depends on behavior our mock invented, or on an attacker who would already have bigger options.

The draft disclosure for the company is next to this file: `DISCLOSURE-DRAFT.md`. Nothing has been sent.


## 1. Runtime check

| # | Finding | Runtime evidence | Found or confirmed | Without recorder | Rerun 25 Nov |
| --- | --- | --- | --- | --- | --- |
| 3 | API key and query follow a cross-host redirect | recorded headers, second mock's request log | found | yes | fails on main (lockfile httpx 0.25.2), passes on fix |
| 1 | Fresh install can't create a client (httpx 0.28) | recorded `TypeError` | found | yes | same |
| 2 | Slow or 500 KPU run sent three times, with no idempotency key | mock request log (3 identical POSTs) | found | yes | same (3 tests) |
| 4 | Error-shaped 200 parsed as a result | recorded return value | found | yes | same. **The reply shape was invented by our mock**: `KpuRunResponse` has no `error` field |

## 2. Coverage

This is a client SDK (Stainless-generated).

| Class | Technique | Status |
| --- | --- | --- |
| Secrets sent to the wrong host | IAST | **Found** (#3). Key on the right host: **Clean** |
| Secrets in debug logs | IAST | **Clean** (`test_debug_logs_do_not_contain_the_api_key` passes on lockfile versions) |
| TLS verification | IAST | Not tested |
| Retries and duplicate side effects | Reliability | **Found** (#2). 400 not retried, 429 waits for `Retry-After`: **Clean** |
| Error propagation | Reliability | **Found** (#4, depends on the mock) |
| Fresh-install compatibility | Reliability | **Found** (#1) |
| Injection, path, command | IAST, RASP | N/A |
| Authentication, authorization, CORS | DAST | N/A (client library) |

## 3. Exploitability confidence

| # | Suggested severity | Confidence | Why |
| --- | --- | --- | --- |
| 3 | Medium | **Low** | Needs a Maisa request to be redirected to a host the attacker controls: a misconfigured proxy or base URL, or a compromised endpoint. We don't know that Maisa's API ever redirects. The defect itself is solid: httpx keeps custom headers |
| 1 | not security | n/a, **certain to hit users** | Every new install fails. The most urgent fix for Maisa, though not a security issue |
| 2 | not security | n/a | Double work and billing, unless Maisa's server already spots duplicates. Unknown |
| 4 | not security | **Low** (that it happens at all) | Rests on a reply shape our mock invented. It's a question for Maisa |

## 4. Questions for you

1. Is the httpx-0.28 install break enough to lead the Maisa email with, as the "help" before the security issue?
2. Can #4 be dropped, or kept only as a question?

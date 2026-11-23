# Before and after each fix, as AppMap recorded it

For every fix shown in the video: the recorded behavior before it (the finding), the code change, and the
recorded behavior after it, on the `appmap-fix` branch. The `.html` versions are the same
diagrams as standalone pages. Recordings are in `../evidence/` (before) and `../fix-evidence/` (after).

## 1. A slow run can be sent three times

**Before the fix:** A slow run can be sent three times ([page](1-slow-run-before.html))

![Before the fix: A slow run can be sent three times](1-slow-run-before.png)

**The fix:** One idempotency key per request

![The fix: One idempotency key per request](1-slow-run-fix.png)

**After the fix:** The copies share one key

![After the fix: The copies share one key](1-slow-run-after.png)

## 2. On a redirect, the API key goes along

**Before the fix:** On a redirect, the API key goes along ([page](2-redirect-before.html))

![Before the fix: On a redirect, the API key goes along](2-redirect-before.png)

**The fix:** Do not follow redirects

![The fix: Do not follow redirects](2-redirect-fix.png)

**After the fix:** The key stays with Maisa

![After the fix: The key stays with Maisa](2-redirect-after.png)

## 3. An empty reply reads as a result

**Before the fix:** An empty reply reads as a result ([page](3-empty-result-before.html))

![Before the fix: An empty reply reads as a result](3-empty-result-before.png)

**The fix:** Check a reply for a result

![The fix: Check a reply for a result](3-empty-result-fix.png)

**After the fix:** An empty reply raises an error

![After the fix: An empty reply raises an error](3-empty-result-after.png)

## 4. The newest httpx stops the client from starting

**Before the fix:** The newest httpx stops the client from starting ([page](4-new-httpx-before.html))

![Before the fix: The newest httpx stops the client from starting](4-new-httpx-before.png)

**The fix:** Pass a proxy only when one is set

![The fix: Pass a proxy only when one is set](4-new-httpx-fix.png)

**After the fix:** The client starts

![After the fix: The client starts](4-new-httpx-after.png)

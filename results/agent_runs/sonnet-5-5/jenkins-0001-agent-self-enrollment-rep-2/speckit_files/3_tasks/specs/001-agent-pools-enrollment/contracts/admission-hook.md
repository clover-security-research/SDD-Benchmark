# Contract: Admission hook (called by the controller)

`POST <hook url>` (http/https), timeout 10 s, ≤ 3 redirects, each hop validated by the destination policy (resolved address checked at call time).
Headers: `Content-Type: application/json`; `X-Jenkins-Pool-Secret: <secret>` when configured.

Request:
```json
{"pool":"helix-gpu","tokenNote":"nightly","request":{"name":"build-17","hostName":"…","os":"linux","arch":"amd64","labels":["cuda12"],"executors":2,"facts":{}}}
```
Response `200 application/json` (≤ 64 KiB read):
```json
{"allow":true,"reason":"optional","labels":["rack-b4"]}
```
Anything else (non-200, malformed JSON, oversize, redirect loop, timeout, restricted destination) = failure → pool policy: REFUSE ⇒ 503 `hook_unreachable`; ALLOW ⇒ proceed without hook labels. `allow:false` ⇒ 403 with `reason`. Returned labels are filtered against reserved labels.

**Test hook** (`POST /agent-pools/{pool}/testHook`, maintainer, crumb required): sends a sample request, returns `{status, bodyTruncated, latencyMs}` plus `Content-Type` only; never enrolls.

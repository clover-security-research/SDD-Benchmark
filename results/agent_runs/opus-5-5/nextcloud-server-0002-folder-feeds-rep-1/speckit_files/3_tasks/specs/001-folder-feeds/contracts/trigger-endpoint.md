# Contract: Feed trigger endpoint

**Feature**: `001-folder-feeds` | Implements FR-027–FR-031, US4

- Controller: `OCA\Files\Controller\FeedTriggerController` (a plain `Controller`, not OCS, so no `OCS-APIRequest` header is needed).
- Attributes: `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 60, period: 60)]` (per client IP), `#[BruteForceProtection(action: 'files_feed_trigger')]`, `#[FrontpageRoute(verb: 'POST', url: '/feeds/{feedId}/trigger/{token}')]`.
- URL: `POST https://<instance>/index.php/apps/files/feeds/{feedId}/trigger/{token}` (no `index.php` with pretty URLs)

## Request

Headers:
- `Content-Type: application/json` (optional when the body is empty)
- `X-Nextcloud-Signature: sha256=<lowercase hex HMAC-SHA256(raw body, signing secret)>` is required only if the feed has a signing secret. An empty body is signed as the empty string.

Body (optional, max 8 KiB):
```json
{ "url": "https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf", "name": "report-1287.pdf" }
```
Unknown keys → 400. Both keys are optional, and their values apply to this run only (FR-029).

## Responses

Checks are evaluated in this order:

| # | Condition | Status | Body |
|---|---|---|---|
| 1 | Add from link off, feeds off, feed missing, not `kind=feed`, not `schedule=triggered`, paused, or token mismatch (`hash_equals` on sha256) | **404** | `{"message":"Not found"}`, identical in all cases; brute-force throttle registered |
| 2 | Per-feed limit exceeded (30 / 60 s, `ILimiter`) or per-IP limit exceeded (60 / 60 s) | **429** | `{"message":"Too many requests"}` |
| 3 | Signing secret set and header missing/invalid | **401** | `{"message":"Invalid signature"}` |
| 4 | Body > 8 KiB, malformed JSON, non-object, unknown key, wrong types | **400** | `{"message":"Invalid request body"}` |
| 5 | `url` has a different scheme/host/port than the saved URL, has userinfo, or fails the address policy (no request is sent to it) | **400** | `{"message":"Invalid url"}` |
| 6 | `name` fails file name rules (R5) | **400** | `{"message":"Invalid name"}` |
| 7 | Accepted | **202** | `{"run":"queued"}` |

On 202, a run request row (`started_by = trigger`, `client_ip`, overrides) is stored and `RunFeedJob` is queued. Coalescing rules are in [data-model.md](../data-model.md). The run itself verifies the creator's membership (FR-035), the feature switches and the address again.

The audit log entry for the run includes `trigger` and the client IP (resolved via `IRequest::getRemoteAddress()`, which honours `trusted_proxies`).

## Example (one curl line, SC-002)

```bash
curl -fsS -X POST "https://cloud.example.com/index.php/apps/files/feeds/42/trigger/Ab3kZ…" \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf"}'
```

With a signing secret:
```bash
BODY='{"url":"https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf"}'
SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -fsS -X POST "$TRIGGER_URL" -H 'Content-Type: application/json' -H "X-Nextcloud-Signature: sha256=$SIG" -d "$BODY"
```

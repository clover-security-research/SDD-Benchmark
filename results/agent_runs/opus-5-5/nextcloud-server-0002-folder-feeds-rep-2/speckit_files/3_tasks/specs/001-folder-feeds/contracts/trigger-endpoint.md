# Contract: Feed Trigger Endpoint (public, no session)

**Feature**: `001-folder-feeds` | Requirements: FR-020 – FR-024, FR-026 | Research: [../research.md](../research.md) R7, R8

## Request

```
POST /index.php/apps/files/api/v1/feeds/trigger/{token}
Content-Type: application/json        (optional; empty body allowed)
X-Nextcloud-Feed-Timestamp: 1765545600          (required only if the feed has a signing secret)
X-Nextcloud-Feed-Signature: sha256=<hex>        (required only if the feed has a signing secret)

{ "url": "https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf", "name": "report.pdf" }
```

- `{token}`: 43-character alphanumeric, unguessable, independent of the feed id. Shown as the full *trigger address* in the Feeds tab.
- Body (optional, JSON object, max 8 KiB):
  - `url` (optional): address for **this run only**. Must have the same scheme, host and port as the feed's saved address and pass all address rules (checked at call time and again at run time). The saved address is not changed.
  - `name` (optional): file name from this run onwards. Plain name only: no `/`, `\`, `.`/`..`, must pass the instance file name rules, and must not belong to another file in the folder.
  - Unknown keys → 400.
- Signature (when a signing secret is set): `hex(HMAC-SHA256(secret, timestamp + "." + rawBody))`, where `rawBody` is the exact bytes sent (empty string for no body). `|server_time − timestamp| ≤ 300` seconds.

Shell example:

```sh
BODY='{"url":"https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf"}'
TS=$(date +%s)
SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -r | cut -d' ' -f1)
curl -fsS -X POST "$TRIGGER_URL" -H 'Content-Type: application/json' \
  -H "X-Nextcloud-Feed-Timestamp: $TS" -H "X-Nextcloud-Feed-Signature: sha256=$SIG" -d "$BODY"
```

## Responses

All bodies are JSON. No response contains the feed id, folder, file name, saved address, sign-in or secret.

| Status | Body | When |
|---|---|---|
| 202 | `{"status":"queued"}` | Valid call. A `RunFeed` job was queued, or a run is already pending (acknowledged without queuing another; FR-019). |
| 400 | `{"status":"invalid","error":"invalid_body"\|"invalid_url"\|"other_source"\|"unreachable"\|"invalid_name"\|"name_taken"}` | Body/override validation failed. Nothing queued, nothing fetched. |
| 401 | `{"status":"unauthorized"}` | Feed has a signing secret and the signature is missing, wrong, or the timestamp is outside ±5 min. Nothing queued. |
| 404 | `{"status":"not_found"}` | Token unknown, regenerated, feed deleted, feed paused, feeds or master switch disabled. Identical body and timing class for all cases (FR-022). Registers a brute-force attempt. |
| 429 | `{"status":"too_many_requests"}` | > 30 calls/min for this feed, or the per-client-IP limit (120/min) is exceeded, or the brute-force throttle triggers. |

Order of checks: per-IP limit → token lookup (404) → per-feed limit (429) → signature (401) → body validation (400) → enqueue (202).

## Side effects

- Run starts without waiting for the scheduler (job queued immediately; executed by the next background-job worker).
- Audit entry for the run includes start type `trigger` and the client IP (`IRequest::getRemoteAddress()`, respecting `trusted_proxies`).
- No session is created (`#[PublicPage]`, `#[NoCSRFRequired]`); no cookies are set.

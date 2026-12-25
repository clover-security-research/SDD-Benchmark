# Contract: Trigger endpoint (public)

`POST /index.php/apps/files/feeds/trigger/{token}` — `OCA\Files\Controller\FeedTriggerController`, `#[PublicPage] #[NoCSRFRequired]`. No session, no cookies. `{token}` is a 43-char base64url random value (unguessable; not the feed id).

## Request
- Optional `Content-Type: application/json` body, max 16 KiB: `{"url": "https://…", "name": "file.ext"}` (both optional, this run only).
- Optional header `X-Nextcloud-Signature: sha256=<hex>` = HMAC-SHA256 of the **raw request body** (empty string if no body) keyed with the feed's signing secret. Required when the feed has a signing secret.

## Processing order
1. Master switch/feeds enabled and feed exists and not paused, else `404`.
2. Rate limit 30 calls/minute **per feed**; exceeded → `429`.
3. Signature (constant-time `hash_equals`) if a secret is set; failure → `401`, nothing queued.
4. Body: invalid JSON or invalid `name` (empty, `.`/`..`, path separators, control chars, >255) → `400`; `url` must be syntactically `http(s)` without userinfo → `400`.
5. Queue a run immediately (`start_method = trigger`, IP recorded); coalesce if one is running → `202`.

## Responses
| Status | Body |
|---|---|
| `202` | `{"run":"queued"}` |
| `400` | `{"error":"invalid_body"}` |
| `401` | `{"error":"invalid_signature"}` |
| `404` | `{"error":"not_found"}` (unknown, paused, or disabled — indistinguishable) |
| `429` | `{"error":"rate_limited"}` |

## Run-time rules
- `url` override: full address guard at connection time for every hop; stored URL unchanged; saved credentials only sent if the override host equals the credential host.
- `name` override: written under that name for this run only (the feed's `target_file_id` binding is untouched when the name differs, a new file is created).
- Unsigned feeds are open to anyone who knows the URL; the UI warns about this.

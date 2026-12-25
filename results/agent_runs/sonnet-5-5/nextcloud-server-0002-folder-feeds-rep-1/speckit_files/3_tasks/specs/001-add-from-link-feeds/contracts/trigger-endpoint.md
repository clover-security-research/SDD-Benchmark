# Contract: Public trigger endpoint

`POST /index.php/apps/files/api/v1/feeds/trigger/{token}` — no session; `#[PublicPage]`, `#[NoCSRFRequired]`.

- Body (optional JSON, ≤ 8 KB): `{"url": "https://...", "name": "file.ext"}`; applied to that run only.
- Header `X-Nextcloud-Signature: sha256=<hex HMAC-SHA256 of raw body>`; required when the feed has a signing secret; compared with `hash_equals`.

| Status | When |
|---|---|
| 202 `{"status":"queued"}` | Accepted; a run is queued (or already queued/running — still 202, no second run) |
| 400 | Malformed JSON, non-http(s) `url`, invalid `name`, `url` failing address rules or (unsigned) on a different origin |
| 401 | Signing secret set and signature missing/wrong (constant-time) |
| 404 | Unknown token **or** paused feed (identical body) |
| 429 | More than 30 calls per minute for that feed |

Order: rate limit → lookup (404) → signature (401) → body validation (400) → queue. The master/feeds switch off also yields 404. Supplied `url`/`name` are passed in the job argument only. Audit entry records the caller IP.

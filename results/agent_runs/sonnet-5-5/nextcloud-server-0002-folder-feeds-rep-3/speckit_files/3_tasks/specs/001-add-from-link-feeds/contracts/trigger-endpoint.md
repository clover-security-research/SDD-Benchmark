# Contract: Feed trigger endpoint (FR-018..021, FR-030, FR-031)

`POST /index.php/apps/files/api/v1/feeds/{id}/trigger/{token}` — controller `FeedTriggerController` (`#[PublicPage]`, `#[NoCSRFRequired]`). The `triggerUrl` shown in the Feeds tab is this URL (absolute).

**Request**
- Headers: `Content-Type: application/json` (optional body); `X-Nextcloud-Signature: sha256=<hex>` when the feed has a signing secret (HMAC-SHA256 of the raw body, empty string if no body).
- Body (optional JSON object): `{ "url": "https://…", "name": "file.pdf" }`. Both apply to this run only. Unknown keys ignored. `url` passes the full address rules before any request; `name` must be a plain valid file name.

**Responses**

| Status | Body | When |
|---|---|---|
| 202 | `{ "run": "queued" }` | Valid request; run queued |
| 400 | `{ "error": "invalid_body" }` | Non-object JSON, bad `name`/`url` type or shape |
| 401 | `{ "error": "invalid_signature" }` | Signing secret set and signature missing/wrong (constant-time compare); no run |
| 404 | empty | Unknown id, wrong token, paused feed, feature disabled — indistinguishable |
| 429 | standard | >30 calls/min for this feed, or brute-force throttling |

**Behaviour**
- Run uses the creator's budget, size limit, address rules and access re-check; a failing check records the failure on the feed, never executes the download.
- Caller IP is recorded in the audit entry (`trigger:<ip>`).
- Example (no signing code needed): `curl -X POST "$TRIGGER_URL"`.

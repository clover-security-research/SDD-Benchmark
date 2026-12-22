# Contract: HR Connector Public API

These endpoints are called by HR systems. They are **not** OCS endpoints and use no login: `#[PublicPage] #[NoCSRFRequired]`, with an anonymous rate limit (120 requests/min per IP). Only the signature authenticates the caller (FR-028, research R-15).

Base: `/index.php/apps/offboarding/api/v1/hr/{connectorPublicId}`

## Signing

| Header | Value |
|---|---|
| `X-Offboarding-Timestamp` | Unix time in seconds (integer) |
| `X-Offboarding-Signature` | `sha256=` + lowercase hex `HMAC-SHA256(secret, canonical)` |
| `Content-Type` | `application/json` (events) |

Canonical string:

- **Event**: `"{timestamp}.{rawBody}"`. `rawBody` is the exact bytes received.
- **Poll**: `"{timestamp}.GET {path}"`. `path` is the request path without the host and query, for example `/index.php/apps/offboarding/api/v1/hr/AbC…/events/evt-123`.

The server compares with `hash_equals` (constant time). The timestamp must satisfy `|now − timestamp| ≤ 300` seconds. Body limit: 64 KB (`413` above that, never processed).

Example (shell):

```sh
ts=$(date +%s); body='{"event_id":"evt-1","type":"leaver.created","employee":{"email":"ben@example.com"},"last_working_day":"2027-02-15","successor":{"email":"ana@example.com"}}'
sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -X POST "$BASE/events" -H "Content-Type: application/json" \
  -H "X-Offboarding-Timestamp: $ts" -H "X-Offboarding-Signature: sha256=$sig" --data "$body"
```

## POST /events

Default payload (generic preset; other products map their fields through `field_mapping` JSON pointers):

```json
{
  "event_id": "string, unique per connector, ≤255",
  "type": "leaver.created | leaver.updated | leaver.cancelled",
  "employee": { "email": "string" },
  "last_working_day": "YYYY-MM-DD",
  "successor": { "email": "string" },
  "cutoff_time": "HH:MM (optional)",
  "message": "string (optional)",
  "callback_url": "https://… (optional)"
}
```

### Response matrix

| Connector state | Signature / timestamp | Result | HTTP | Body |
|---|---|---|---|---|
| deleted or unknown ID | any | nothing stored | `404` | `{"status":"not_found"}` |
| paused | any | nothing processed. Rejection logged without the body | `423` | `{"status":"paused"}` |
| setup | missing or invalid (incl. skew) | stored as `unverified` sample. **No** matching, plan change or callback | `202` | `{"status":"unverified"}` |
| live | missing or invalid (incl. skew) | stored as `rejected` with a reason | `401` | `{"status":"invalid_signature"}` |
| setup or live | valid, `event_id` already accepted | not processed again | `200` | `{"status":"duplicate","plan_id":123}` |
| setup or live | valid, new, matched | processed like a manual action. setup → live | `202` | `{"status":"processed","event_id":"…","plan_id":123}` |
| setup or live | valid, no or multiple account matches | stored `unmatched`, no plan change. setup → live | `202` | `{"status":"unmatched","event_id":"…"}` |
| setup or live | valid, leaver is an instance admin | stored `needs_review`, no plan change | `202` | `{"status":"needs_review","event_id":"…"}` |
| setup or live | valid, schema invalid (unknown type, bad date) | stored `rejected` | `400` | `{"status":"invalid_payload","error":"…"}` |
| setup or live | valid, plan conflict (`executing`/`failed` for `created`/`updated`, cutoff started for `cancelled`) | stored `processed` with reason `conflict` | `409` | `{"status":"conflict","plan_id":123}` |

Semantics per type (the actor is the connector; FR-033):

- `leaver.created` / `leaver.updated`: the same as `POST /plans` (creates, or updates the leaver's open `scheduled`/`in_handover` plan, including manual ones, notifying the original creator; spec edge case).
- `leaver.cancelled`: cancels the leaver's open plan. If there is none, the event is `processed` with reason `no_open_plan`.

## GET /events/{eventId} (poll)

Signed with the poll canonical string. This is required in **every** state, including setup (FR-036).

| Condition | HTTP | Body |
|---|---|---|
| connector unknown or deleted | `404` | |
| paused | `423` | |
| invalid signature or skew | `401` | |
| event unknown for this connector (or only unverified) | `404` | |
| ok | `200` | `{"event_id","plan_id","status","step","message","last_callback":{"at":1700000000,"http_status":200,"body_excerpt":"≤2048 bytes"}}` |

## Callbacks (Nextcloud → HR)

Sent on every status change of a connector plan (FR-034).

```http
POST {effective callback url}
Content-Type: application/json
X-Offboarding-Timestamp: 1700000000
X-Offboarding-Signature: sha256=<hex HMAC over "{ts}.{body}" with the connector secret>
X-Offboarding-Delivery: <hr_event row id>

{"event_id":"evt-1","plan_id":123,"status":"failed","step":"transfer_files","message":"The successor has never logged in"}
```

- `status` ∈ plan statuses. `step` is the current or failed step or `null`. `message` is a human-readable reason with no secrets or personal-folder names.
- Destination policy (FR-035): use the event's `callback_url` only if its origin (scheme, host, port) equals the origin of `default_callback_url` or one in `callback_allowlist`. Otherwise use the default and log `callback_url_mismatch`. If there is no destination, nothing is sent.
- `https` only unless `allow_http`. Local or private addresses are blocked unless `allow_local` (enforced on every hop by the HTTP client's DNS pinning).
- Redirects: at most 3, followed only when the target origin equals the original allowed destination's origin. Anything else counts as a failed attempt.
- Success = any 2xx. Retry at +1, +5, +15, +60 minutes, then hourly, until 24 hours after the first attempt.
- Timeout 10 s. The first 2048 bytes of the response body are stored.

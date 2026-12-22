# Contract: HR Connector Public API

These are the endpoints called by external HR systems. They are unauthenticated at the Nextcloud level and authenticated by an HMAC signature (FR-038–FR-049). They are plain JSON, not OCS. Each controller method has `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 60, period: 60)]` and `#[BruteForceProtection(action: 'offboarding_hr')]`. Signature failures and unknown connector IDs register a brute-force attempt.

`{connectorId}` is the 32-character non-guessable `public_id`.

## Signing

```text
secret     = connector secret (shown once on create/rotate)
ts         = current Unix time in seconds, decimal string
event sig  = hex( HMAC-SHA256( secret, ts + "." + rawBody ) )
poll sig   = hex( HMAC-SHA256( secret, ts + "." + "GET " + canonicalPath ) )
canonicalPath = "/apps/offboarding/hr/v1/connectors/{connectorId}/events/{eventId}"   (eventId URL-encoded exactly as in the request)

Headers:
  X-Nextcloud-HR-Timestamp: <ts>
  X-Nextcloud-HR-Signature: sha256=<lowercase hex>
```

The server rejects a request when `|server_now − ts| > 300` (reason `timestamp_out_of_range`). It compares signatures with `hash_equals`. The body that is signed is the exact raw bytes that were received.

Example (shell):

```sh
ts=$(date +%s)
sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/^.* //')
curl -X POST "$BASE/index.php/apps/offboarding/hr/v1/connectors/$CID/events" \
  -H 'Content-Type: application/json' \
  -H "X-Nextcloud-HR-Timestamp: $ts" -H "X-Nextcloud-HR-Signature: sha256=$sig" \
  --data-binary "$body"
```

## POST `/index.php/apps/offboarding/hr/v1/connectors/{connectorId}/events`

Body (canonical field names, *after* the connector's field mapping):

```json
{
  "event_id": "hr-12345",
  "type": "leaver.created",
  "employee_email": "ben.ortiz@example.com",
  "last_working_day": "2027-02-15",
  "successor_email": "carla.diaz@example.com",
  "callback_url": "https://hr.example.com/hooks/nextcloud"
}
```

- `type` ∈ `leaver.created`, `leaver.updated`, `leaver.cancelled`.
- `leaver.cancelled` needs only `event_id`, `type` and `employee_email`.
- `callback_url` is optional.
- The body is limited to 64 KB (`413` above that).

| Connector state | Signature | Result |
|---|---|---|
| unknown or deleted | any | `404 {}` (same as a route that does not exist) |
| paused | any | `423 {"error":"connector_paused"}`. Nothing is stored |
| setup | missing or invalid | `202 {"status":"sample"}`. Stored as `sample` with payload. No plan change and no callback |
| setup | valid | The state becomes `live`, then processing continues as live |
| live | missing, invalid or stale | `401 {"error":"invalid_signature" \| "timestamp_out_of_range"}`. Log entry `rejected` without payload |
| live | valid, duplicate `event_id` | `200 {"status":"duplicate","plan_id":<id or null>}`. No change |
| live | valid, new | Processed; see below |

Processing results for a valid new event:

| Outcome | HTTP | Body |
|---|---|---|
| plan created or updated or cancelled | `202` | `{"status":"processed","plan_id":123}` |
| invalid payload (missing field, bad date, unknown type) | `400` | `{"error":"invalid_payload","field":"last_working_day"}`. Logged as `rejected` with payload |
| leaver or successor unmatched, ambiguous or protected; successor disabled | `202` | `{"status":"unmatched","reason":"no_match" \| "ambiguous" \| "protected_account" \| "successor_disabled"}` |
| update or cancel after cutoff started | `202` | `{"status":"processed","plan_id":123,"refused":"cutoff_started"}`. A callback with the current status is queued (Edge Cases) |
| `leaver.updated`/`leaver.cancelled` with no open plan for the leaver | `202` | `{"status":"unmatched","reason":"no_open_plan"}` |

## GET `/index.php/apps/offboarding/hr/v1/connectors/{connectorId}/events/{eventId}`

A signed poll (poll signature) is required in **every** state, including setup. Responses:

- `401` when the signature is missing or invalid.
- `404` when the connector or event is unknown, or the event is a sample.
- `200`:

```json
{
  "event_id": "hr-12345",
  "plan_id": 123,
  "status": "in_handover",
  "step": null,
  "message": "",
  "last_callback": {"at": 1802345678, "http_status": 204}
}
```

The callback response body is never returned here (FR-049).

## Outgoing callback (Nextcloud → HR)

`POST <callback url>` with `Content-Type: application/json`, signed with the same headers (event-signature scheme over the body), redirects not followed, 10 s timeout.

```json
{"event_id": "hr-12345", "plan_id": 123, "status": "failed", "step": 3, "message": "transfer_failed"}
```

- `status` is the plan status. `step` is the current step number or `null`.
- `message` is a fixed machine code, never free text with file names or user content (FR-046). The codes are `""`, `cutoff_started`, `successor_unavailable`, `successor_not_ready`, `step_failed`, `cancelled`, `completed`.
- A `2xx` response counts as delivered. Anything else, including `3xx`, network errors and timeouts, is retried at +1, +5, +15, +60 minutes, then hourly, until 24 hours after the first attempt.

Target selection: the event's `callback_url` if its host is in `allowed_hosts`, otherwise `default_callback_url`, otherwise no callback. Private or loopback addresses are reachable only if `allow_local` is set on the connector (`nextcloud.allow_local_address`). The scheme must be `https`, unless `allow_local` is set.

## Field-mapping presets

The mapping is `{canonicalField: "/json/pointer"}` and is applied to the raw payload before validation. The `generic` preset is the identity mapping. Product presets (`personio`, `bamboohr`, `hibob`) are starting points the admin edits after looking at a sample in the delivery log. They are not claims about those vendors' exact payloads.

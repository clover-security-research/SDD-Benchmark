# Contract: HR connector API

**Audience**: HR system integrators (design partners) and their developers.
**Spec**: FR-034 to FR-050. **Research**: R-10, R-12.

This is partner-facing. Changes need the design-partner review noted in the spec (FR-041). Everything here is reachable over HTTPS only.

## 1. Submit an event

```
POST https://<nextcloud>/index.php/apps/offboarding/hr/{connectorId}/events
Content-Type: application/json
X-Nextcloud-HR-Timestamp: <unix seconds, UTC>
X-Nextcloud-HR-Signature: sha256=<lowercase hex>
```

- `{connectorId}` is the opaque ID shown in the admin Offboarding section, next to the event URL. It is not guessable (Assumptions).
- The signature and timestamp headers are required for connectors in **Live** state. They are optional for connectors in **Setup** (FR-042).
- Connectors in **Paused** state reject every event with `503` (FR-046).

### Signature (FR-041)

```
signature = HMAC-SHA256(key = connector_secret,
                        message = X-Nextcloud-HR-Timestamp + "." + raw_request_body)
header    = "sha256=" + hex(signature)
```

- `raw_request_body` is the exact bytes sent, before any JSON parsing.
- The timestamp must be within five minutes of the server time, in either direction. Otherwise the event is rejected with `401`.
- Live connectors reject a missing, malformed or non-matching signature with `401`, and nothing is stored as processed.

Example (shell, for partner testing):

```bash
ts=$(date +%s)
body='{"event_id":"evt-1","type":"leaver.created","employee_email":"leaver@example.com","last_working_day":"2027-01-15","successor_email":"successor@example.com"}'
sig=$(printf '%s.%s' "$ts" "$body" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
curl -sS -X POST "https://<nextcloud>/index.php/apps/offboarding/hr/$CONNECTOR_ID/events" \
  -H 'Content-Type: application/json' \
  -H "X-Nextcloud-HR-Timestamp: $ts" \
  -H "X-Nextcloud-HR-Signature: sha256=$sig" \
  --data-binary "$body"
```

### Body

| Field | Type | Required | Notes |
|---|---|---|---|
| `event_id` | string, max 128 | yes | Unique per connector. Repeats are acknowledged and ignored (FR-036) |
| `type` | string | yes | `leaver.created`, `leaver.updated` or `leaver.cancelled` (FR-035) |
| `employee_email` | string | yes | Matched case-insensitively against exactly one account (FR-037) |
| `last_working_day` | string, `YYYY-MM-DD` | yes for `created` and `updated` | Ignored for `cancelled` |
| `successor_email` | string | yes for `created` and `updated` | Matched the same way as `employee_email` |
| `callback_url` | string | no | Absolute `http` or `https` URL. Honoured only for signed events (FR-048) |

### Responses

| Status | Meaning |
|---|---|
| `202` with `{"plan_id": <int>}` | A new event was processed. The plan ID is included (FR-038) |
| `202` without `plan_id` | The event was stored as `unmatched`, or as `not_applicable` (for example after cutoff started, FR-039) |
| `200` | The `event_id` was already processed. Nothing changed (FR-036) |
| `400` | Body is not valid JSON, or a required field is missing or malformed |
| `401` | Live connector: signature missing, invalid, or timestamp outside the five-minute window. Setup connectors never return `401` for signatures; their events are processed and flagged unverified (FR-042) |
| `404` | Unknown connector ID |
| `503` | Connector is paused (FR-046). Partner should retry later |

Notes:
- A `leaver.updated` or `leaver.cancelled` with no open plan returns `202` with no plan ID and is stored as `not_applicable` with a reason (FR-039).
- The first event with a valid signature moves a Setup connector to Live (FR-044). The response is unchanged.

## 2. Read status (FR-050)

```
GET https://<nextcloud>/index.php/apps/offboarding/hr/{connectorId}/events/{eventId}
X-Nextcloud-HR-Timestamp: <unix seconds, UTC>
X-Nextcloud-HR-Signature: sha256=<hex of HMAC over the timestamp and an empty body>
```

Authentication matches submission. For `GET`, the body is empty, so the message is the timestamp followed by `.` and nothing.

Response `200`:

```json
{
  "event_id": "evt-1",
  "plan_id": 42,
  "status": "scheduled",
  "step": null,
  "message": "",
  "last_callback": {
    "at": 1737000000,
    "http_status": 500,
    "body": "first 2048 bytes of the response"
  }
}
```

- `status` is one of the plan states in data-model.md. `step` is the cutoff step name or `null`.
- `last_callback` is `null` if no callback was attempted yet.
- An unmatched or not-applicable event returns `plan_id: null`, `status: "unmatched"` or `"not_applicable"`, and a `reason` field.

## 3. Status callbacks (FR-047 to FR-049)

On each status change of a plan created by the connector, Nextcloud sends:

```
POST <callback_url>
Content-Type: application/json
```

```json
{
  "event_id": "evt-1",
  "plan_id": 42,
  "status": "executing",
  "step": "transfer_files",
  "message": ""
}
```

- Destination: the `callback_url` from the event if the event was signed, otherwise the connector's default callback URL.
- A response other than `2xx`, or no response, is retried at 1, 5 and 15 minutes, then hourly, for 24 hours from the first attempt.
- Redirects are followed. Local addresses are allowed (FR-048).
- The callback body contains IDs, status, step and message only. It never contains personal folder names or contents (FR-019).
- Partners that cannot receive callbacks can use the status endpoint (section 2).

## 4. Versioning

The current contract has no version segment in the path. Any breaking change (for example a different signature scheme) needs a new connector preset rather than a change to this one. This is a proposal; the design review decides it.

# Contract: HR interface

External contract for HR systems (FR-049 to FR-062). Base: `/ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}`.

Answers use the usual OCS envelope. Send `Accept: application/json`; the HTTP status equals the OCS status. No Nextcloud
account, cookie or `OCS-APIRequest` header is needed.

## Signature

| Header | Value |
|---|---|
| `X-Nextcloud-HR-Timestamp` | Unix time in seconds; at most 300 seconds from server time |
| `X-Nextcloud-HR-Signature` | `sha256=` + lowercase hex HMAC-SHA256, keyed with the connector secret |

Signed content:

```text
POST:  <timestamp> "." <raw request body>
GET:   <timestamp> ".GET." /ocs/v2.php/apps/offboarding/api/v1/hr/<connectorId>/events/<eventId>
```

The path always starts at `/ocs/v2.php`, without host, subfolder or query, with the event id URL-encoded as sent.

Test vector: with secret `test-secret`, signing `1700000000.{"event_id":"e1"}` gives
`18a2df74eba88d0ed4b4033fc9f3860558e826c9e5d1b77dc702b5da0d0cefe6`.

## Submit an event

`POST /events`, `Content-Type: application/json`, at most 64 KB.

| Field | Required | Rules |
|---|---|---|
| `event_id` | always | 1–128 characters from `A-Z a-z 0-9 . _ : -` |
| `type` | always | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| `employee_email` | always | exact match, ignoring case |
| `last_working_day` | created; optional for updated | `YYYY-MM-DD` |
| `successor_email` | created; optional for updated | exact match, ignoring case |
| `callback_url` | no | used only if approved for the connector |

These are the field names **after** the connector's mapping. Unknown fields are ignored.

| Status | Body `data` | When |
|---|---|---|
| `202` | `{"event_id", "result", "plan_id"?}` | accepted; `result` is `applied`, `unmatched`, `held` or `ignored` |
| `202` | `{"result": "sample"}` | stored as a mapping sample during capture |
| `200` | `{"event_id", "plan_id"?}` | already processed |
| `400` | `{"error": "malformed", "field"?}` | signed correctly, content invalid |
| `401` | `{"error": "unauthorized"}` | any signature, timestamp or connector problem, including unknown or deleted |
| `403` | `{"error": "paused"}` | signed correctly, connector paused |
| `413` / `429` | `{"error": …}` | too large / too many requests |

`unmatched` and `held` do not say which address failed or why; administrators see it in the log.

### Effect

| Type | No open plan | Open plan, cutoff not started | Cutoff started |
|---|---|---|---|
| created | create plan | update plan | `ignored` |
| updated | `ignored` | update plan | `ignored` |
| cancelled | `ignored` | cancel, only if this connector created or updated it; else `ignored` | `ignored` |

### Order of checks

1. Body size and request rate.
2. Connector lookup, timestamp, signature. In Setup with capture running, anything that fails here becomes a sample and processing **stops**.
3. Paused?
4. Setup → Live.
5. Mapping and validation.
6. Claim event id; duplicate → `200`.
7. Match accounts. No match → `unmatched`, id released.
8. Leaver with administration rights → `held`.
9. Apply through the same plan service as manual plans.

## Poll an event

`GET /events/{eventId}` is always signed, also in Setup. An unknown event, or one of another connector, gives `404`.

```json
{
  "event_id": "hr-2027-0042", "plan_id": 17, "status": "failed", "step": "transfer_files",
  "message": "The files could not be transferred.",
  "last_attempt": {"at": "2027-02-15T17:05:12+00:00", "response_status": 503, "response_excerpt": "…"}
}
```

`plan_id`, `status`, `step` and `last_attempt` are `null` if there are none.

## Callback

`POST` to the event's `callback_url` if approved, else to the connector's default. Sent on every status change of a plan,
for the latest event of the connector linked to it, and for `unmatched` and `ignored` results.

```json
{"event_id": "hr-2027-0042", "plan_id": 17, "status": "completed", "step": "report", "message": "Handover completed."}
```

- For `unmatched` and `ignored`, `status` holds that result; `plan_id` and `step` are `null`.
- Signed with the same headers and secret, using the `POST` rule.
- Any `2xx` counts as delivered. At most 3 redirects, each to an approved destination, keeping method and body.
- Retried after 1, 5, 15 and 60 minutes, then hourly, until 24 hours have passed.
- Messages never contain file names or information about Personal folders.

## Test event

*Send test event* in the administration section sends a generated, signed payload through size, signature, mapping and
validation checks and, if a default address is set, one callback with `status: "test"`. It is logged as `test`. It
matches no accounts, changes no plan, claims no event id and leaves the connector in Setup.

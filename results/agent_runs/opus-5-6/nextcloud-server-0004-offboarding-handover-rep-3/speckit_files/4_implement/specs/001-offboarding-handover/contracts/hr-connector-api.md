# Contract: HR connector

For HR vendors and integrators. Requirements: FR-050 to FR-066 and FR-076.

## Send an event

`POST /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events`

```http
Content-Type: application/json
OCS-APIRequest: true
X-Nextcloud-HR-Timestamp: 1798300800
X-Nextcloud-HR-Signature: sha256=<hex>

{
  "event_id": "7f3c-1",
  "type": "leaver.created",
  "employee_email": "ben@example.org",
  "last_working_day": "2027-01-29",
  "successor_email": "ana@example.org",
  "callback_url": "https://hr.example.org/nextcloud"
}
```

| Field | Required for | Rules |
|---|---|---|
| `event_id` | All | 1–128 printable characters, unique per connector |
| `type` | All | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| `employee_email` | All | Or an account name, if mapped |
| `last_working_day` | `created` | `YYYY-MM-DD`; today or earlier starts cutoff immediately |
| `successor_email` | `created` | Or an account name, if mapped |
| `callback_url` | Never | Must match an approved destination |

In `leaver.updated`, missing fields stay unchanged. The field mapping of the connector may translate other names, including nested ones.

## Signature

`HMAC-SHA256(secret, content)` as lower-case hex, where content is these parts joined by a single line feed (`\n`):

1. value of `X-Nextcloud-HR-Timestamp` (Unix seconds)
2. method in upper case
3. path from `/ocs/v2.php/`, without host, installation subfolder or query string
4. exact request body; empty for `GET`

```text
1798300800
POST
/ocs/v2.php/apps/offboarding/api/v1/hr/Xk3.../events
{"event_id":"7f3c-1", ...}
```

The timestamp must be within 300 seconds of the server time. `format` is the only query parameter allowed.

## Responses

| Status | Data | Meaning |
|---|---|---|
| `202` | `{ "event_id", "plan_id"? }` | Accepted. `plan_id` only if already known |
| `202` | `{ "status": "sample" }` | Setup only: request without a signature stored as a sample |
| `200` | `{ "event_id", "status": "duplicate", "plan_id"? }` | Already received; no effect |
| `400` | `{ "code" }` | Correctly signed but invalid. The event ID is not used up |
| `401` | empty | Unknown, paused or deleted connector; missing, wrong or old signature |
| `413` | empty | Body over 64 KB |
| `429` | empty | Too many requests |

All `401` responses are identical. In Setup, a request *with* a wrong signature is refused, not stored.

## Processing

| Event | Open plan for the leaver | Result |
|---|---|---|
| `created` | None | Plan created |
| `created` | Manual, before cutoff | Updated and taken over |
| `created` | Same connector | Updated |
| `created` | Other connector | `needs_attention` |
| `updated`, `cancelled` | Created or taken over by this connector | Applied |
| `updated`, `cancelled` | None, or not this connector's | `processed` with a reason; no change |
| Any | Cutoff already started | `processed` with `cutoff_started`; no change |

Held as `needs_attention`: address not confirmed, leaver in `admin`, same person twice, successor disabled. `unmatched`: no account, or several.

## Read the status

`GET /ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}/events/{eventId}`, always signed.

```json
{
  "event_id": "7f3c-1",
  "event_status": "processed",
  "plan_id": "p_8c1e",
  "status": "executing",
  "step": "transfer_files",
  "message": "Files are being transferred.",
  "last_callback": { "time": 1798301100, "status": 500, "response": "..." }
}
```

An unknown event ID returns `404`, only after the signature was accepted. `response` holds at most 2 KB and must be treated as plain text.

## Callback

`POST` to the event's `callback_url` or the connector's default, on each status change.

```json
{ "event_id": "7f3c-1", "plan_id": "p_8c1e", "status": "completed", "step": null, "message": "Handover completed." }
```

Signed with the same headers. The content is `timestamp`, `POST`, **the full callback URL** and the body, joined as above. Using the full URL prevents a callback from being replayed as an event.

- Any `2xx` counts as delivered. Otherwise retried after 1, 5, 15 and 60 minutes, then hourly, until 24 hours after the first attempt.
- Only approved destinations are contacted. Up to three redirects are followed, each checked and signed again for its new URL.
- Callbacks for one plan arrive in order.

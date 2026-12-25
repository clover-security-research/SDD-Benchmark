# Contract: Room webhook events

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: [R9](../research.md)

Outbound contract. Receivers are external systems (for example on-premises deal CRMs). Changing this format is a breaking change for integrators.

## Request

- Method: `POST` to the room's configured URL (`http` or `https`).
- Headers:
  - `Content-Type: application/json`
  - `User-Agent: Nextcloud Data Rooms` (generic, no instance identifiers)
  - `X-DataRooms-Event: <event name>`
  - `X-DataRooms-Delivery: <delivery id>` (same id across retries)
  - `X-DataRooms-Signature: sha256=<lowercase hex>` when a secret is set
- Signature: HMAC-SHA256 over the raw request body, keyed with the room's shared secret. Receivers must compute the signature over the bytes received, before parsing.
- Redirects are not followed. Timeout: 10 seconds.
- Success: any `2xx` response. Any other status, or no response, is a failure and is retried.

## Retries

- Up to three retries after the first failure, at 5, 15 and 30 minutes (FR-034). Retries reuse the same `X-DataRooms-Delivery` value.
- After the final failure, room admins are notified and the delivery shows `failed` in the webhook panel.

## Event body

All events share this envelope:

```json
{
  "event": "document.viewed",
  "time": "2026-12-24T10:15:30Z",
  "room": { "id": 12, "name": "Project Example" },
  "group": { "id": 3, "name": "Bidder A" },
  "visitor": { "email": "lead@bidder.example" },
  "document": { "indexNumber": "4.2.7", "path": "/4/2/7-Term sheet.pdf" },
  "data": {}
}
```

- `document` is present only for events that concern a document (FR-033).
- `data` carries event-specific fields below. It is an empty object when none apply.

### Events

| Event | When | `document` | `data` |
|---|---|---|---|
| `visitor.signed_in` | A visitor exchanges a valid code for a session | no | `{}` |
| `nda.accepted` | A visitor accepts the current NDA version | no | `{"ndaVersion": <int>}` |
| `document.viewed` | A visitor's viewing of a document ends or the heartbeat window closes | yes | `{"pageFrom": <int>, "pageTo": <int>, "durationSeconds": <int>}` |
| `document.downloaded` | A visitor downloads a document | yes | `{"format": "pdf" \| "original"}` |
| `room.closed` | The room is closed, by deadline or manually | no | `{"reason": "deadline" \| "manual"}` |
| `room.test` | Sent only by "Send test event" (FR-035) | no | `{"sample": true}` |

`room.test` is not part of the five subscribed events (FR-033) and is never retried.

## Example: signed delivery

```text
POST /hooks/dataroom HTTP/1.1
Content-Type: application/json
X-DataRooms-Event: document.downloaded
X-DataRooms-Delivery: 9f1c2a7e-5d3b-4c2a-9a0e-1b7f0c2d3e4f
X-DataRooms-Signature: sha256=3f2a...e9

{"event":"document.downloaded","time":"2026-12-24T10:20:00Z", ...}
```

Receivers verify with:

```text
expected = HMAC_SHA256(secret, raw_body)   # hex, lowercase
valid    = constant_time_equal("sha256=" + expected, header)
```

## Privacy

- The visitor email is sent because FR-033 requires it. Receivers must treat it as personal data.
- The shared secret, sign-in codes and session data are never included in any event or log line.

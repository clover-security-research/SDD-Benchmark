# Contract: Data Rooms Webhook Events

**Feature**: [spec.md](../spec.md) | **REST API**: [rest-api.md](./rest-api.md)

This is the outbound contract to the deal CRM. It is a public interface, so changes to it are
breaking changes for integrators.

## Request

- Method: `POST`
- URL: the room's webhook URL (`http` or `https` only, FR-033)
- Header `Content-Type: application/json`
- Header `User-Agent: Nextcloud-DataRooms`. No instance or user names are sent here.
- Header `X-DataRooms-Event: <event name>`
- Header `X-DataRooms-Delivery: <delivery id>`, the same on every retry of one event, so the receiver can de-duplicate
- When a secret is set, header `X-DataRooms-Signature: sha256=<hex>`, where `<hex>` is
  HMAC-SHA256 over the exact raw request body with the shared secret (FR-034)

The body is the JSON object below. Retries send the same bytes stored in the delivery record.

## Body

```json
{
  "event": "document.viewed",
  "time": "2026-12-24T10:15:03Z",
  "room": { "id": 12, "name": "Project Atlas" },
  "bidderGroup": { "id": 4, "name": "Bidder A" },
  "visitor": { "email": "adviser@example.org" },
  "document": { "indexNumber": "4.2.7" },
  "data": {}
}
```

| Field | Present for | Notes |
|-------|-------------|-------|
| `event` | All | One of the five event names below |
| `time` | All | UTC, RFC 3339 |
| `room.id`, `room.name` | All | |
| `bidderGroup.id`, `bidderGroup.name` | All except `room.closed` | Group name is shown to the deal team only (FR-006) and is already the group's own data for the receiver |
| `visitor.email` | Visitor events | Absent on `room.closed` |
| `document.indexNumber` | `document.viewed`, `document.downloaded` | Index number at the time of the event (FR-035) |
| `data` | `document.viewed` (`secondsViewed` when reported), `document.downloaded` (`format`: `pdf` or `original`) | Empty object otherwise |

## Events

| Event | Sent when | Source |
|-------|-----------|--------|
| `visitor.signed_in` | A visitor's sign-in succeeds | FR-035 |
| `nda.accepted` | A visitor accepts the current NDA | FR-035 |
| `document.viewed` | First page request of a document in a session | FR-035 |
| `document.downloaded` | A download is served | FR-035 |
| `room.closed` | The room closes at its deadline or manually | FR-035, FR-039 |

Test events (`POST /rooms/{roomId}/webhook/test`) use `"event": "test"` and a `"test": true` field.
Receivers must ignore unknown fields.

## Delivery and responses

- Any `2xx` response is a success.
- Any other response, timeout or connection error is a failure.
- A failed delivery is retried 3 times, at about 5, 15 and 30 minutes after the first failure (FR-036).
  After that the delivery is marked `abandoned` and kept for 30 days.
- The admin's "Send test event" action shows the HTTP status and the first 512 characters of the response body (FR-037).
- Delivery does not block the visitor's request and does not block other events (FR-036).
- Ordering is not guaranteed across retries. Receivers should use `time` and `X-DataRooms-Delivery`.

## Receiver verification (example, non-normative)

A receiver computes HMAC-SHA256 over the raw body with the shared secret, encodes it as hex, prefixes `sha256=`,
and compares it with `X-DataRooms-Signature` in constant time. Requests with a missing or wrong signature
must be refused when the receiver has a secret.

# Contract: Activity webhook (outbound)

What a deal CRM receives from a room with a configured webhook (spec FR-050 to FR-053).

## Request

```text
POST <webhook address>
Content-Type: application/json
User-Agent: Nextcloud-DataRooms
X-Nextcloud-DataRooms-Event: <event type>
X-Nextcloud-DataRooms-Delivery: <unique delivery id, same across retries>
X-Nextcloud-DataRooms-Timestamp: <unix seconds of this attempt>
X-Nextcloud-DataRooms-Signature: sha256=<hex>        (only when a secret is set)
```

- Signature: `HMAC-SHA256(secret, "<timestamp>.<raw body>")`, hex-encoded. Receivers should compare in constant time and reject old timestamps.
- Redirects are not followed. Any response outside 2xx, a timeout or a connection error counts as failure.
- The response body is ignored for normal deliveries.

## Body

```json
{
  "event": "document.viewed",
  "occurredAt": "2027-02-04T10:15:30Z",
  "room": { "name": "Project Atlas" },
  "bidderGroup": "Bidder A",
  "visitor": "jane@bidder-a.example",
  "document": { "index": "4.2.7", "name": "Share purchase agreement.pdf" },
  "test": false
}
```

| Event | `bidderGroup`, `visitor` | `document` |
|---|---|---|
| `visitor.signed_in` | yes | — |
| `nda.accepted` | yes (plus `ndaVersion`) | — |
| `document.viewed` | yes | yes — sent once per document opening, not per page |
| `document.downloaded` | yes | yes |
| `room.closed` | — | — |

Absent fields are omitted. Preview-as-group and deal-team activity produce no events.

## Delivery

- Asynchronous, from a background job; never in the visitor's request.
- On failure: 3 retries, 5, 10 and 15 minutes after the previous attempt (30 minutes in total), then dropped and logged on the instance.
- Order is not guaranteed; use `occurredAt` and the delivery id.
- The destination is re-checked before every attempt.

## Accepted destinations

| Destination | `https` | `http` |
|---|---|---|
| Public host | accepted | refused |
| The instance itself; loopback, private, link-local or otherwise internal host or address | refused | refused |
| Host listed by the instance admin under *Permitted internal webhook destinations* | accepted | accepted |

Addresses with user-info are refused. The check applies on saving, on each delivery and on test events.

## Test event

Same format with `"test": true`, event `test.ping` and placeholder values (`bidderGroup: "Example group"`, `visitor: "visitor@example.com"`, `document.index: "1.1"`); no real visitor data. The room admin is shown the HTTP status and at most 256 characters of the response as plain text.

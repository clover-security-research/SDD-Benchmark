# Webhook event contract

`POST <url>` with `Content-Type: application/json`, `User-Agent: Nextcloud-DataRooms`, and, if a secret is set, `X-DataRooms-Signature: sha256=<hex HMAC-SHA256 of the raw body>`.

```json
{
  "event": "document.viewed",
  "occurred_at": "2026-12-24T10:15:00Z",
  "room": {"id": 12, "name": "Project Atlas"},
  "group": {"id": 3, "name": "Bidder A"},
  "visitor": {"email": "jane@example.com"},
  "document": {"index_number": "4.2.7", "name": "Lease.pdf"},
  "delivery_id": "uuid"
}
```

Events: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed` (no group/visitor/document fields). `document.index_number` is the room-wide number (deal team context). Retries: 3 attempts at about 0, 10 and 30 minutes; any 2xx is success; afterwards status `failed`, visible to admins. Redirects are re-validated against the destination policy. Test event uses `"event": "test"` with sample data.

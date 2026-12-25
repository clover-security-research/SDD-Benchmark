# Contract: Activity webhook (outbound)

`POST <configured url>`, `Content-Type: application/json`, header `X-DataRoom-Event: <type>`, and when a secret is set `X-DataRoom-Signature: sha256=<hex HMAC-SHA256 of raw body>`. Timeout 10 s; 2xx = success; otherwise retried 3 times (about 1, 10, 30 min). Destination validated on save, test and delivery (research R8).

Events: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed`, plus `test` for *Send test event*.

```json
{
  "event": "document.viewed",
  "occurredAt": "2026-12-24T10:15:00Z",
  "room": {"id": "<uuid>", "name": "Project Alpha"},
  "group": {"name": "Bidder A"},
  "visitor": {"email": "person@example.org"},
  "document": {"index": "4.2.7", "name": "Contract.pdf"},
  "pages": 12,
  "seconds": 340
}
```

`group`/`visitor`/`document` are omitted where not applicable (`room.closed`). The test-event result shown to the admin contains HTTP status plus at most ~200 characters of response excerpt.

# Contract: Outbound webhook

`POST <room webhook URL>`, `Content-Type: application/json`, `User-Agent: Nextcloud-DataRoom`.

Headers: `X-DataRoom-Event: <type>`, `X-DataRoom-Delivery: <uuid>`, and if a secret is configured `X-DataRoom-Signature: sha256=<hex HMAC-SHA256(secret, raw body)>`.

Events: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed`.

```json
{
  "event": "document.viewed",
  "room": {"id": "<room token>", "name": "Project X"},
  "group": {"name": "Northwind"},
  "visitor": {"email": "jane@example.com"},
  "document": {"index": "4.2.7"},
  "time": "2026-12-24T10:15:00Z"
}
```

`document` is omitted for events without a document. Delivery: asynchronous; non-2xx or network failure retried at +1, +10, +30 minutes, then dropped and marked failed (visible to room admins). Destinations are SSRF-checked (private/loopback/link-local refused unless allowed by the instance admin) at save, test and delivery time, including redirects.

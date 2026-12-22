# Contract: Activity webhook

One webhook per room, configured by room admins ([deal-team-ocs-api.md](./deal-team-ocs-api.md#webhook)).

## Request

```http
POST {webhook_url}
Content-Type: application/json
User-Agent: Nextcloud-DataRooms
X-DataRooms-Event: document.viewed
X-DataRooms-Delivery: 7f3c9a2e5b1d4c8e9a0b2c4d6e8f0a1b
X-DataRooms-Timestamp: 1797076800
X-DataRooms-Signature: sha256=<hex>      (only when a secret is set)
```

Signature: `hex(HMAC-SHA256(secret, X-DataRooms-Timestamp + "." + rawBody))`. Receivers should reject timestamps older than 5 minutes for replay protection.

## Body

```json
{
  "event": "document.viewed",
  "deliveryId": "7f3c9a2e5b1d4c8e9a0b2c4d6e8f0a1b",
  "occurredAt": "2026-12-12T14:03:11+00:00",
  "room": { "id": "<room token>", "name": "Project Alder" },
  "bidderGroup": { "id": "<group token>", "name": "Northwind Capital" },
  "visitor": { "email": "jana@northwind.example" },
  "document": { "indexNumber": "2.3", "path": "2 Financials/2.3 Audited accounts 2025.pdf" },
  "data": {}
}
```

| `event` | `bidderGroup` / `visitor` | `document` | `data` |
|---|---|---|---|
| `visitor.signed_in` | set | null | `{}` |
| `nda.accepted` | set | null | `{ "ndaVersion": 2 }` |
| `document.viewed` | set | set | `{}` (sent when the view starts; page detail stays in Activity) |
| `document.downloaded` | set | set | `{ "watermarked": true }` |
| `room.closed` | null | null | `{ "reason": "deadline" \| "manual" }` |
| `test` | sample values | sample values | `{ "test": true }` |

Deal-team activity and *Preview as bidder group* never produce events.

## Delivery policy

- Asynchronous via `dr_deliveries` + `WebhookDeliveryJob` (every 60 s).
- Success: any 2xx. Otherwise retry at +5, +10, +15 minutes (3 retries, 30 min total), then drop and log a warning (room id, event type, status — never URL credentials, secret or body).
- Timeout 10 s; at most 3 redirects; every hop (incl. redirects) checked against the instance outbound policy: loopback, link-local, private, unique-local and other reserved ranges are refused unless `allow_local_remote_servers` (instance) or the app setting `webhooks_allow_internal` is enabled. Room admins cannot change this.
- Test event: synchronous, same policy; returns HTTP status and the first 1024 bytes of the response body as text.

# Contract: Room activity webhook

One webhook per room (FR-042), configured by room admins (see
[deal-team-api.md](./deal-team-api.md#integrations)).

## Delivery

- `POST <webhook_url>` with `Content-Type: application/json`, `User-Agent: Nextcloud-DataRooms`.
- Headers when a secret is set:
  - `X-DataRooms-Timestamp: <unix seconds>`
  - `X-DataRooms-Signature: sha256=<hex(HMAC-SHA256(secret, timestamp + "." + rawBody))>`
- Success: any `2xx`. Redirects (`3xx`) are **not followed** and count as failure.
- Timeout 10 s. Failure → retry at +5, +10, +15 min (3 retries, ≈30 min). After the last failure the
  event is dropped and the room's `webhook_status` becomes `failed` (shown on *Integrations*).
- Destination policy: core `IClientService` local-address rules apply; local/private hosts only if
  `allow_local_remote_servers` is true or the host is in the Data rooms admin allow-list (FR-043).
- Asynchronous (`WebhookDeliveryJob`); visitor requests never wait on delivery.

## Payload

```json
{
  "id": "evt_01JH5…",
  "event": "document.viewed",
  "occurredAt": "2026-12-12T15:42:10Z",
  "room": { "id": 12, "name": "Project Falcon" },
  "bidderGroup": { "name": "Northwind Capital" },
  "visitor": { "email": "jana@northwind.example" },
  "document": { "indexNumber": "2.3", "name": "2.3 Audited accounts 2025.pdf" },
  "data": { "page": 4, "durationMs": 31000 }
}
```

| `event` | `bidderGroup` / `visitor` | `document` | `data` |
|---|---|---|---|
| `visitor.signed_in` | set | null | `{}` |
| `nda.accepted` | set | null | `{ "ndaVersion": 2 }` |
| `document.viewed` | set | set | `{}` |
| `document.downloaded` | set | set | `{ "watermarked": true }` |
| `room.closed` | null | null | `{ "reason": "deadline" \| "manual" }` |

`id` is `evt_` + `dr_events.id` (stable across retries, usable for idempotency).

## Test event

`event: "test"`, all other objects null. Response to the room admin:
`{status, excerpt (≤1024 chars, control characters stripped, plain text), error}`; `error` is one of
`"Could not connect"`, `"Timeout"`, `"Destination not allowed"` — no internal network detail (FR-044).

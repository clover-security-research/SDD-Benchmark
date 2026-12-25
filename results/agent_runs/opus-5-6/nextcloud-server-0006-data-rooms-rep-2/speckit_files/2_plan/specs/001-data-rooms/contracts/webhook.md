# Contract: Room activity webhook

Destination rules and pinning: [research.md](../research.md) R14.

## Request

`POST` to the configured address, `Content-Type: application/json`, timeout 10 seconds, no redirects.

| Header | Value |
|---|---|
| `X-Nextcloud-DataRoom-Event-Id` | UUID, unchanged on retries |
| `X-Nextcloud-DataRoom-Timestamp` | Unix time of this attempt |
| `X-Nextcloud-DataRoom-Signature` | `v1=<hex>`, only if a secret is set |

`hex = HMAC-SHA256(secret, timestamp + "." + event id + "." + raw body)`

Receivers should compare in constant time, refuse timestamps older than 5 minutes, and ignore event ids already seen.

## Body

```json
{
  "id": "0b0f6f5e-6d0f-4a57-9a43-6f3c2f1f7a10",
  "event": "document_viewed",
  "test": false,
  "time": "2026-12-25T14:03:11Z",
  "room": "Project Falcon",
  "group": "Northwind",
  "email": "jana@example.com",
  "index_number": "4.2.7"
}
```

| Event | `group`, `email` | `index_number` |
|---|---|---|
| `visitor_signed_in` | yes | no |
| `nda_accepted` | yes | no |
| `document_viewed` | yes | yes, as seen by that visitor |
| `document_downloaded` | yes | yes, as seen by that visitor |
| `room_closed` | no | no |

Fields that do not apply are absent. The sign-in event is sent once the visitor's group is known. `document_viewed` is sent at most once per session and document within 30 minutes.

**Field mapping**: `id`, `event`, `test`, `time`, `room`, `group`, `email` and `index_number` can each be renamed or left out, except `id` and `event`, which can only be renamed. The signature covers the mapped body.

**Test event**: same format with `"test": true`, `"room": "Sample room"`, `"group": "Sample group"`, `"email": "visitor@example.com"`, `"index_number": "1.2.3"`.

## Delivery

`2xx` is success. Anything else, including `3xx`, is a failure. Retries 5, 15 and 30 minutes after the first attempt, then the delivery is marked failed. The destination is checked again before every attempt. Changing or removing the webhook cancels pending deliveries. Closing a room does not.

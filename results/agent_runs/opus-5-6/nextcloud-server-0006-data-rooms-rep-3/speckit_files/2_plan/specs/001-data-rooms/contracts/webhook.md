# Contract: Room webhook

`POST` to the configured address, `Content-Type: application/json; charset=utf-8`. Redirects are not followed. Any 2xx answer within 5 seconds counts as delivered.

## Headers

| Header | Value |
|--------|-------|
| `X-Nextcloud-Datarooms-Event` | Event type |
| `X-Nextcloud-Datarooms-Delivery` | Unique ID, the same for retries; use it to discard duplicates |
| `X-Nextcloud-Datarooms-Timestamp` | Unix seconds of this attempt |
| `X-Nextcloud-Datarooms-Signature` | Only with a secret: `sha256=` + hex HMAC-SHA256 of `<timestamp>.<raw body>` |

Receivers should compare in constant time and refuse timestamps older than 5 minutes.

## Body

```json
{
  "event": "document.viewed",
  "occurredAt": "2027-02-04T09:31:07Z",
  "test": false,
  "room": { "id": "k3v…", "name": "Project Falcon" },
  "group": { "name": "Northwind" },
  "visitor": { "email": "jana@northwind.example" },
  "document": { "number": "4.2.7", "name": "Lease Hamburg.pdf" }
}
```

| Event | `group`, `visitor` | `document` |
|-------|--------------------|------------|
| `visitor.signed_in`, `nda.accepted` | yes | no |
| `document.viewed`, `document.downloaded` | yes | yes |
| `room.closed` | no | no |

Fields that do not apply are absent. New fields may be added; existing ones do not change meaning. Page views are not sent. A test event has `"test": true` and made-up data.

## Delivery

First attempt right after the event, then retries 2, 10 and 30 minutes after the first attempt (next background run). After the third failed retry the delivery is marked failed and shown to room admins. Order is not guaranteed. The address is checked anew for each attempt; if an approval was withdrawn, no connection is made.

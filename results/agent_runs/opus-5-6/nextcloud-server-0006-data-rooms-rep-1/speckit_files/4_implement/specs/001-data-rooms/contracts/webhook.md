# Contract: Activity Webhook

What a room's CRM receives. Design decisions: [research R18 and R19](../research.md).

## Request

`POST` to the configured address, `Content-Type: application/json`, time limit 10 seconds.

| Header | Value |
|---|---|
| `X-Nextcloud-DataRooms-Event` | Event type |
| `X-Nextcloud-DataRooms-Delivery` | Event id; the same for retries, so the receiver can drop duplicates |
| `X-Nextcloud-DataRooms-Timestamp` | Unix time of this attempt |
| `X-Nextcloud-DataRooms-Signature` | `sha256=` + hex HMAC-SHA256 of `{timestamp}.{body}` with the secret; absent without a secret |

Receivers should compare the signature in constant time and reject old timestamps.

## Body

```json
{
  "id": "k3J9…",
  "type": "document.viewed",
  "occurredAt": "2027-02-10T09:31:07Z",
  "room": { "id": "a8Xq…", "name": "Project Falcon" },
  "group": { "id": "p0Zc…", "name": "Northwind" },
  "visitor": { "email": "jana@northwind.example" },
  "document": { "number": "4.2.7", "name": "Audited accounts 2025.pdf" }
}
```

| Type | `group`, `visitor` | `document` |
|---|---|---|
| `visitor.signed_in` | yes | – |
| `nda.accepted` | yes, plus `nda.version` | – |
| `document.viewed` | yes | yes; once per view, not per page |
| `document.downloaded` | yes | yes |
| `room.closed` | – | – ; `reason` as in the data model |
| `test` | sample values, never real visitors | sample values |

New fields and types may be added; receivers must ignore what they do not know.

## Outcome

- Success is any 2xx status.
- Otherwise, or without an answer, there are three retries: 2, 10 and 30 minutes after the first attempt. Then the event is listed as failed for room admins.
- Up to 3 redirects are followed with the same method and body. Every target is checked again.
- Targets on the server or its internal network are refused unless the instance admin has approved the host. A refusal counts as a failed attempt with the error `approval_required`.
- Order is not guaranteed; use `occurredAt`.

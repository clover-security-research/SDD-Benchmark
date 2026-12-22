# Contract: Activity webhook

**Feature**: `001-data-rooms` | Related: FR-057–FR-059, [research.md](../research.md) R-14

## Delivery

- `POST <room webhook URL>`, `Content-Type: application/json`, timeout 10 s, redirects **not** followed (a 3xx counts as failure).
- Destination rules (save, test, every delivery): `http`/`https` only, no userinfo; local, loopback, link-local and private destinations refused (core HTTP client local-address check and DNS pinning) unless the URL's exact origin is listed in `webhook_allowed_private_origins`.
- Success = HTTP 2xx. Otherwise retried at +5, +10, +15 minutes (3 retries over 30 minutes), then dropped; the event stays in room Activity. Room stores last status and time.

## Headers

| Header | Value |
|---|---|
| `X-Datarooms-Event` | event type |
| `X-Datarooms-Delivery` | random delivery id (stable across retries) |
| `X-Datarooms-Timestamp` | Unix time of this attempt |
| `X-Datarooms-Signature` | `sha256=` + hex HMAC-SHA256(secret, `<timestamp>.<raw body>`); present only when a secret is set |
| `User-Agent` | Nextcloud default |

Receivers should verify the signature with a constant-time comparison and reject timestamps older than 5 minutes.

## Body

```json
{
  "type": "document.viewed",
  "id": "d7Hq2…",
  "occurredAt": "2027-01-12T14:03:22Z",
  "room": { "id": "k3J9…", "name": "Project Falcon" },
  "bidderGroup": { "id": "a8Fz…", "name": "Northwind Capital" },
  "visitor": { "id": "p7Lq…", "email": "jana@northwind.example" },
  "document": { "id": "Qm2x…", "name": "2.3 Audited accounts 2025.pdf", "indexNumber": "2.3", "groupIndexNumber": "2.3" },
  "test": false
}
```

| `type` | `bidderGroup` / `visitor` | `document` |
|---|---|---|
| `visitor.signed_in` | set | null |
| `nda.accepted` | set (+ `"ndaVersion"` at top level) | null |
| `document.viewed` | set | set |
| `document.downloaded` | set | set |
| `room.closed` | null | null |

*Send test event* posts `{"type":"test", "test": true, "room": {...}, ...}` with null actor/document and returns only `{success, statusCode}` to the UI.

## JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["type", "id", "occurredAt", "room", "test"],
  "properties": {
    "type": { "enum": ["visitor.signed_in", "nda.accepted", "document.viewed", "document.downloaded", "room.closed", "test"] },
    "id": { "type": "string" },
    "occurredAt": { "type": "string", "format": "date-time" },
    "room": { "type": "object", "required": ["id", "name"], "properties": { "id": { "type": "string" }, "name": { "type": "string" } } },
    "bidderGroup": { "type": ["object", "null"], "properties": { "id": { "type": "string" }, "name": { "type": "string" } } },
    "visitor": { "type": ["object", "null"], "properties": { "id": { "type": "string" }, "email": { "type": "string" } } },
    "document": { "type": ["object", "null"], "properties": { "id": { "type": "string" }, "name": { "type": "string" }, "indexNumber": { "type": "string" }, "groupIndexNumber": { "type": "string" } } },
    "ndaVersion": { "type": "integer" },
    "test": { "type": "boolean" }
  }
}
```

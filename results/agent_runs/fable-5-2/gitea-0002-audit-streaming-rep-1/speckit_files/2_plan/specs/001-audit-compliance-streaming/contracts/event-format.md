# Contract: Event format

One event has the same identifier and the same content in every output: API query, export, HTTPS stream and syslog stream.

## JSON object

```json
{
  "id": "0193f0a2-7c1e-7b3a-9d51-2f6f0c1a4e77",
  "seq": 40122,
  "time": "2026-12-24T10:15:30Z",
  "action": "repository:visibility:update",
  "actor": {
    "kind": "token",
    "id": 12,
    "name": "mina",
    "credential": "access-token:9",
    "service_account": false
  },
  "impersonator": { "id": 1, "name": "root" },
  "scope": { "type": "repository", "id": 44, "name": "acme/site" },
  "owner": { "id": 7, "name": "acme" },
  "target": { "type": "repository", "id": 44, "name": "acme/site" },
  "origin": "api",
  "ip_address": "203.0.113.7",
  "message": "Changed visibility of repository acme/site from private to public.",
  "context": { "old_visibility": "private", "new_visibility": "public" },
  "integrity": "9f2c…e1"
}
```

| Field | Notes |
|---|---|
| `id` | Unique and stable; receivers de-duplicate on it. |
| `seq` | Position in the instance's single event order. Absent until the event is sealed; streams and exports of sealed events always carry it. |
| `actor.kind` | `user`, `token`, `runner`, `deploy_key`, `system`. |
| `actor.credential` | Which credential or runner was used, by identifier. Never its value. |
| `impersonator` | Present only when an admin acted as the actor. |
| `owner` | Organization or user owning the scope at the time of the event; absent for instance-level events. |
| `ip_address` | Empty for command-line and system events. |
| `context` | Only the keys defined for the action. Values are redacted; long values end with `…[truncated]`. |
| `integrity` | The event's chain value. Equal in every copy of the event; compare it with the instance to detect a rewritten store. |

Guarantees:

- Keys are fixed by the server; no value supplied by a user becomes a key.
- All values are JSON-encoded, so line breaks, quotes and control characters appear only as escapes. One event is always exactly one line.
- Redaction is applied before encoding. Values of fields whose name matches the sensitive-field list, and recognizable credentials anywhere in a value, appear as `***`.
- Names are those at the time of the event.

## NDJSON (export and HTTPS stream)

- `Content-Type: application/x-ndjson; charset=utf-8`, one JSON object per line, `\n` terminated.
- HTTPS stream: `POST` to the destination address, up to 100 events or 1 MiB per request, ascending `seq`. Headers: `Authorization: <scheme> <credential>` when configured, `User-Agent: Gitea`. Any 2xx status acknowledges the whole batch; anything else, including a redirect, is a failure and the same batch is sent again later. Delivery is at-least-once.

## Syslog (RFC 5424 over TLS, RFC 5425 framing)

```text
<octet count> <110>1 2026-12-24T10:15:30Z git.example.com gitea - audit - {"id":"0193f0a2-…","seq":40122,…}
```

- Facility 13 (log audit), severity 6 (informational), `APP-NAME` `gitea`, `MSGID` `audit`, no structured data.
- `HOSTNAME` is the instance's host name reduced to printable ASCII.
- `MSG` is the JSON object above, UTF-8.
- One event is one message. Framing is by octet count, so message content cannot start another message.

## Gap notice

Sent to a destination before the next batch when events it had not yet received were removed by retention cleanup:

```json
{ "type": "gap", "time": "2026-12-24T10:20:00Z", "count": 1280, "first_seq": 38001, "last_seq": 39410 }
```

Ordinary events have no `type` field. The same gap is recorded as an audit event.

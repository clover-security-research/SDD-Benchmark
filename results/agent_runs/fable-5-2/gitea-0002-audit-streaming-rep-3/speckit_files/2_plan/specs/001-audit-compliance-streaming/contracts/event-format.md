# Contract: Audit Event Formats

Applies to query export, the events API, HTTPS streaming and syslog streaming. Field names are stable (FR-052); new fields may be added, existing ones are not renamed or removed.

## Event object

```json
{
  "id": "0b9f6c1e-6d1b-4f6e-9a55-0c9e3f0d7a11",
  "time": "2026-12-25T10:15:30Z",
  "action": "repository:webhook:add",
  "actor": {"type": "user", "id": 12, "name": "ravi"},
  "actor_credential": "access-token:44",
  "credential_type": "access_token",
  "service_account": false,
  "impersonator": {"type": "user", "id": 1, "name": "sofia"},
  "scope": {"type": "repository", "id": 7, "name": "acme/api"},
  "owner": {"id": 3},
  "target": {"type": "webhook", "id": 91, "name": "https://hooks.example.com/ci"},
  "origin": "api",
  "ip_address": "203.0.113.9",
  "message": "Added webhook https://hooks.example.com/ci to repository acme/api.",
  "metadata": {"events": ["push"], "secret": "***"},
  "integrity": {
    "seq": 48213,
    "prev_hash": "9f2c…",
    "hash": "5ab1…"
  }
}
```

| Field | Type | Notes |
|-------|------|-------|
| `id` | string | unique, stable; use it to de-duplicate redelivered events |
| `time` | RFC 3339 UTC, second precision | |
| `action` | string | from the published catalogue |
| `actor` | `{type, id, name}` | `type` is `user` or `system`; `id` omitted for unauthenticated or system actors; `name` as it was at the time |
| `actor_credential` | string, optional | existing field, unchanged |
| `credential_type` | string | `session`, `access_token`, `oauth_grant`, `job_token`, `deploy_key`, `none` (unauthenticated), `system` |
| `service_account` | bool | actor was flagged as a service account |
| `impersonator` | `{type, id, name}`, optional | admin acting as the actor |
| `scope` | `{type, id, name}` | `system`, `user`, `organization` or `repository` |
| `owner` | `{id}`, optional | organization or user owning the scope when recorded |
| `target` | `{type, id, name}` | object acted on; equals the scope when nothing more specific applies |
| `origin` | string | `ui`, `api`, `cli`, `system` |
| `ip_address` | string | empty for CLI and system events |
| `message` | string | human-readable summary, at most 255 characters |
| `metadata` | object, optional | per-action context; changed settings appear as `old_<name>` / `new_<name>` |
| `integrity` | object, optional | present for events recorded in compliance mode once sealed; absent for older events |

Existing fields (`action`, `actor`, `actor_credential`, `impersonator`, `scope`, `message`, `metadata`, `time`, `ip_address`, `origin`) keep their current names and meaning. With compliance mode off the object is exactly what it is today.

### Redaction markers

- A redacted value is the string `***`. For a URL only the credential part is replaced: `https://user:***@host/path`.
- Fields that hold secrets never carry a value; the event shows `"<field>": "set"`, `"changed"` or `"cleared"`.

### Truncation

- A string value longer than 4096 bytes ends with `…[truncated]`.
- A context larger than 65536 bytes carries `"truncated": true` and only the keys that fit.

## Integrity value

```text
hash = lowercase_hex( SHA-256( canonical ) )

canonical = UTF-8 JSON array, no insignificant whitespace, in this order:
[ 1,                      // format version
  seq, prev_hash,
  id, unix_time, action,
  actor.id, actor.name, actor_credential, service_account,
  impersonator.id, impersonator.name,
  scope.type, scope.id, scope.name, owner.id,
  target.type, target.id, target.name,
  origin, ip_address, message,
  metadata_text ]         // the metadata object exactly as serialized in the export, as a JSON string; "" when absent
```

- `seq` increases by one per event in recording order; `prev_hash` is the `hash` of the event at `seq - 1` (64 zeros for the first event).
- In exports and streams `metadata` is emitted byte-for-byte as stored (keys sorted, no reformatting), so a holder of a copy can recompute `hash` and compare `seq`/`hash` pairs against the instance.
- Sequences removed by a recorded retention cleanup are missing; the `system:audit:cleanup` events describe what was removed.

## NDJSON (export, events API with `Accept: application/x-ndjson`, HTTPS streaming)

- `Content-Type: application/x-ndjson; charset=utf-8`.
- Exactly one event object per line, terminated by `\n`. Line feeds, carriage returns and all other control characters inside values are JSON-escaped, so a value can never start a new record.
- Export order: oldest first. Stream order: `integrity.seq` ascending per destination.

### HTTPS delivery request

```text
POST <destination address>
Content-Type: application/x-ndjson; charset=utf-8
Authorization: Bearer <credential>        (only when a credential is configured)
User-Agent: Gitea-Audit-Stream
X-Gitea-Audit-Events: <number of lines>
X-Gitea-Audit-First-Seq: <seq>
X-Gitea-Audit-Last-Seq: <seq>

<event>\n<event>\n…
```

- A batch holds at most 500 events and about 1 MiB.
- Any 2xx response accepts the batch. Every other outcome — including 3xx, which is never followed — fails it; the same batch is retried later. Response bodies are ignored.
- Delivery is at-least-once.

## Syslog (RFC 5424 over TLS, RFC 5425 framing)

```text
<frame>   = <octet count of message> SP <message>
<message> = <110>1 <time> <hostname> gitea - audit - <event object as JSON>
```

| Part | Value |
|------|-------|
| PRI | `110` (facility 13 log audit, severity 6 informational) |
| VERSION | `1` |
| TIMESTAMP | the event `time` |
| HOSTNAME | the instance domain |
| APP-NAME | `gitea` |
| PROCID | `-` |
| MSGID | `audit` |
| STRUCTURED-DATA | `-` |
| MSG | the event object, identical to its NDJSON line without the trailing line feed |

- One message per event. Octet-counted framing and JSON escaping mean no value can break a message or forge another.
- TLS 1.2 or later with certificate verification; no plain-text fallback.
- No credential is sent in syslog messages.

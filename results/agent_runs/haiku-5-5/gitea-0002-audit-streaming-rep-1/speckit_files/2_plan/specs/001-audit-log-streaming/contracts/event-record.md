# Contract: Audit Event Record

**Feature**: `001-audit-log-streaming` | **Date**: 2026-12-24

The same JSON object is used for the query API, the NDJSON export, and the HTTPS stream (FR-022). One object per line, UTF-8, no envelope. Builds on the existing `eventJSON` shape in `models/audit/audit_event.go`.

## Fields

| Field | Type | Always | Description |
|---|---|---|---|
| `id` | integer | yes | Unique event identifier; receivers deduplicate on it (FR-021) |
| `sequence` | integer | compliance mode | Commit-ordered number |
| `action` | string | yes | Catalog action, for example `user:password` |
| `actor` | object | yes | `{type, id, name}`; `type` is `user` |
| `actor_credential` | string | when used | Identity of the credential, for example `access-token:12`. Never a secret (FR-004) |
| `impersonator` | object | when impersonating | The admin acting as the actor (FR-005) |
| `scope` | object | yes | `{type, id, name}`; `type` is `system`, `user`, `organization` or `repository` |
| `organization_id` | integer | when owned | Owning organization for scoping (FR-012) |
| `message` | string | yes | Rendered from the action template, 255 characters at most, after redaction |
| `metadata` | object | when present | Allowlisted fields for the event type, redacted (FR-008, FR-009) |
| `time` | string (RFC 3339) | yes | Time of the event |
| `ip_address` | string | yes | Empty for background tasks |
| `origin` | string | yes | `ui`, `api`, `cli` or `system` |
| `prev_hash` | string (hex) | chain enabled | Hash of the previous hashed event (FR-032) |
| `hash` | string (hex) | chain enabled | SHA-256 over the stored columns |

## Redaction marker

A redacted value is the string `***` (FR-008). The field keeps its name, so a reader can see that a value existed.

```json
{"id":4812,"sequence":4812,"action":"user:password","actor":{"type":"user","id":7,"name":"sofia"},"scope":{"type":"user","id":7,"name":"sofia"},"message":"Changed password of user sofia.","metadata":{"password":"***"},"time":"2026-12-24T10:15:03Z","ip_address":"203.0.113.10","origin":"ui","prev_hash":"…","hash":"…"}
```

## Hash input

`hash` is SHA-256 over these stored values, in this order, separated by a single `0x1F` byte: `prev_hash`, `sequence`, `action`, `actor_id`, `actor_name`, `actor_credential`, `impersonator_id`, `impersonator_name`, `scope_type`, `scope_id`, `scope_name`, `organization_id`, `origin`, `message`, `metadata` (the stored string), `ip_address`, `timestamp_unix`. Recomputed from the stored row by verification (FR-033). The hash covers stored text, not re-encoded JSON, so verification does not depend on JSON formatting.

## Compatibility

- The export remains backward compatible: `id` and the compliance fields are added, and no existing field is removed or renamed.
- Consumers must ignore unknown fields.
- `metadata` keys are specific to each action and may be added over time, but no key is removed without a major release note.

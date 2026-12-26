# Contract: Event Format

One JSON object per line. Used by exports, HTTPS delivery and, as the message part, syslog. Existing fields are unchanged; when compliance mode is off, only they appear.

```json
{"id":"0b0f5f0e-6c0e-4b57-9a53-0d9f1f6f5a11","action":"repository:visibility:update","actor":{"type":"user","id":7,"name":"mina"},"actor_type":"user","actor_credential":"access-token:42","scope":{"type":"repository","id":12,"name":"acme/api"},"target":{"type":"repository","id":12,"name":"acme/api"},"organization":{"type":"organization","id":3,"name":"acme"},"message":"Changed visibility of repository acme/api to public.","metadata":{"visibility":"public","changes":{"visibility":{"old":"private","new":"public"}}},"time":"2026-12-25T10:15:00Z","ip_address":"203.0.113.9","origin":"api","sequence":1042,"mac":"9f2c…"}
```

| Field | New | Notes |
|---|---|---|
| `id` | yes | Stable. Use it to remove duplicates. |
| `action` | | See the event inventory. Names are never reused with another meaning. |
| `actor` | | `id` is negative for built-in system accounts and absent for unknown actors. |
| `actor_type` | yes | `user`, `service_account`, `actions`, `deploy_key`, `system`, `unknown` |
| `actor_credential` | | Kind and ID of the credential used, never its value. |
| `impersonator` | | The admin acting as `actor`. |
| `scope` | | The entity the event belongs to. |
| `target` | yes | The entity acted on. Equal to `scope` unless more specific. |
| `organization` | yes | Owning organization at the time. Absent if none. |
| `related_organization` | yes | The other organization in a completed transfer. |
| `message` | | For people. Do not parse it. |
| `metadata` | | Redacted parameters. |
| `metadata.changes` | yes | Old and new values by field name. |
| `metadata._shortened` | yes | `true` if values were cut to fit. |
| `time`, `ip_address`, `origin` | | |
| `sequence`, `mac` | yes | Chain position and value. Only in instance-level outputs. |
| `predates_integrity` | yes | `true` for events recorded before protection applied. |

Consumers must ignore unknown fields. Fields may be added; existing ones do not change meaning.

**Redaction**: masked values are the string `***`, whatever the original type. Webhook addresses are reduced to scheme and host.

**Encoding**: line breaks and control characters in values are always JSON escapes, so one event is always one line.

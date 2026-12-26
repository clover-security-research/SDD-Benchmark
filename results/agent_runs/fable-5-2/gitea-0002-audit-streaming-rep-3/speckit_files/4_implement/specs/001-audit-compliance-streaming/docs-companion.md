# Documentation Companion: Audit Log & Compliance Streaming

Prepared for the documentation repository named in `docs/development.md` (T085). Not part of this repository's user docs.

## Configuration cheat sheet — `[audit]`

- `COMPLIANCE_MODE`: **false**: Enables redaction, the tamper-evident hash chain, streaming, the retention policy and legal holds. Requires `RECORD_OUTPUT = database`. A change takes effect, and is recorded, at the next start.
- `COMPLIANCE_MIN_RETENTION_DAYS`: **90**: Lowest retention period, in days, that can be set in the admin panel or API while compliance mode is on.

While compliance mode is on, `RETENTION_DAYS` and `[cron.delete_old_audit_events] OLDER_THAN` are ignored; the retention policy in the admin panel decides. Stream destinations obey `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST`.

## Audit event format

Exports, the API with `Accept: application/x-ndjson` and stream destinations all use the same JSON object, one event per line.

| Field | Meaning |
|-------|---------|
| `id` | Unique event id (UUID) |
| `time` | When the action happened, RFC 3339 in UTC |
| `action` | Action name, see the catalogue below |
| `actor` | Who acted: `type`, `id`, `name` |
| `actor_credential` | Name of the token, grant or key used, never its value |
| `credential_type` | `session`, `access_token`, `oauth_grant`, `job_token`, `deploy_key`, `system` or `none` |
| `service_account` | Whether the actor is flagged as a service account |
| `impersonator` | The site admin acting as `actor`, when impersonating |
| `scope` | Where it happened: `system`, `user`, `organization` or `repository` with `id` and `name` |
| `owner` | `id` of the organization or user the scope belongs to |
| `target` | What was acted on: `type`, `id`, `name` |
| `origin` | `ui`, `api`, `cli` or `system` |
| `ip_address` | Address the request came from |
| `message` | Human-readable summary |
| `metadata` | Action-specific context; changed settings appear as `old_<name>` / `new_<name>` |
| `integrity` | `seq`, `prev_hash`, `hash`: position and SHA-256 hashes of the event in the chain |

Secrets are never stored: values of sensitive fields and recognizable credentials appear as `***`. Long values end in `…[truncated]`, and oversized context carries `"truncated": true`.

### HTTPS destinations

Batches are sent as `POST` with `Content-Type: application/x-ndjson`, in `integrity.seq` order. The headers `X-Gitea-Audit-Events`, `X-Gitea-Audit-First-Seq` and `X-Gitea-Audit-Last-Seq` describe the batch. A configured credential is sent as `Authorization: Bearer <credential>`. Any `2xx` answer acknowledges the batch; redirects are not followed.

### Syslog destinations

One RFC 5424 message per event over TLS (`syslog+tls://host:port`, RFC 5425 framing), with the JSON object above as the message.

## Action catalogue

`gitea admin audit actions` prints every action with its message template; add `--json` for a machine-readable list. Site admins find the same list under Site Administration → Audit Compliance → Audit Actions.

## Verification

`gitea admin audit verify [--json]` recomputes the chain and exits with `0` when the log is intact and `1` when it is not. Each run is recorded.

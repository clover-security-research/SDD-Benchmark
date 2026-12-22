# Data Model: Audit Log & Compliance Streaming

All tables use XORM models under `models/audit/`. One migration (`modelmigration/v29/v370.go`, registered as migration 370) adds the new columns and tables. Indexes created by the migration are also declared on the models, because `SyncAllTables` drops undeclared indexes (`docs/guidelines-backend.md`).

## AuditEvent (`audit_event`): extended

Existing columns stay unchanged: `id`, `action`, `actor_id`, `actor_name`, `actor_credential`, `impersonator_id`, `impersonator_name`, `scope_id`, `scope_type`, `scope_name`, `origin`, `message`, `metadata`, `ip_address`, `timestamp_unix`.

| New column | Type | Index | Meaning |
|---|---|---|---|
| `actor_kind` | `VARCHAR` NOT NULL DEFAULT `'user'` | INDEX | `user`, `service_account`, `access_token`, `oauth2`, `actions`, `deploy_key`, `cli`, `system` (research R11) |
| `owner_id` | `BIGINT` NOT NULL DEFAULT 0 | `INDEX(owner_seq)` with `seq` | Org or user that owned the target **when recorded**. 0 is the instance (R4). |
| `seq` | `BIGINT` NULL | `UNIQUE`; part of `INDEX(owner_seq)`, `INDEX(actor_seq)` | Chain position, `NULL` until sealed (R2) |
| `prev_hash` | `VARCHAR(64)` NULL | | hex SHA-256 of the previous link |
| `chain_hash` | `VARCHAR(64)` NULL | | hex SHA-256 of `prev_hash ‖ canonical(event)` |

These rules hold for the new columns:

- **Append-only**: the application never updates an event except to set `seq`, `prev_hash` and `chain_hash`, once (`WHERE seq IS NULL`). Purge is the only delete (FR-031).
- **Redaction and truncation** are applied before insert to `metadata`, `message`, `scope_name`, `actor_name`, `actor_credential` and `impersonator_name` (R5). `message` keeps its 255-rune limit.
- **Event ID** is `id`, unchanged from storage through query, export and stream (FR-005). JSON export gains `id`, `seq`, `prev_hash`, `chain_hash`, `actor.kind`, `actor.service_account` and `owner_id`. These are additive, so existing parsers keep working.
- **Canonical hash input** is a JSON array in this order: `[seq, id, action, actor_id, actor_name, actor_kind, actor_credential, impersonator_id, impersonator_name, scope_type, scope_id, scope_name, owner_id, origin, message, metadata, ip_address, timestamp_unix]`.

**Migration backfill**:

- `actor_kind` is derived from the stored credential prefix, with `user` as the default.
- `owner_id = scope_id` where `scope_type IN ('organization','user')`.
- Repository-scoped legacy rows keep `owner_id = 0` (R4).
- `seq` stays `NULL`. Legacy rows are sealed on first compliance enable, behind a gap marker.

## AuditChainHead (`audit_chain_head`): new, single row (`id = 1`)

| Column | Type | Meaning |
|---|---|---|
| `id` | `BIGINT` PK | always 1 |
| `seq` | `BIGINT` | last sealed seq (0 = empty chain) |
| `hash` | `VARCHAR(64)` | `chain_hash` at `seq`; the genesis value is 64 × `0` |
| `last_checkpoint_seq` | `BIGINT` | for the 1 h / 10,000-event checkpoint rule |
| `last_checkpoint_unix` | `BIGINT` | |
| `compliance_enabled` | `BOOL` | last applied `[audit] COMPLIANCE`, for enable/disable detection (R1) |
| `compliance_changed_unix` | `BIGINT` | used for the gap marker |

**Transitions**: the head advances only through `UPDATE … WHERE id = 1 AND seq = <expected>`. A failed update means another sealer won, so this one reloads and continues.

## StreamDestination (`audit_stream_destination`): new

| Column | Type | Rules |
|---|---|---|
| `id` | `BIGINT` PK autoincr | |
| `owner_id` | `BIGINT` INDEX | 0 = instance destination, else the org ID. One active destination per org, enforced in the service. |
| `name` | `VARCHAR(255)` | Display label, required |
| `type` | `VARCHAR(16)` | `https` or `syslog` |
| `url` | `TEXT` | `https://…` or `syslog+tls://host[:port]`. Must not contain userinfo; credentials go in the encrypted field. |
| `auth_header_name` | `VARCHAR(255)` | HTTPS only. Default `Authorization`. |
| `auth_encrypted` | `TEXT` | `secret.EncryptSecret(setting.SecretKey, …)`. Holds the bearer or header value for HTTPS, or the PEM client key and certificate for syslog. Write-only. |
| `ca_cert_pem` | `TEXT` | Optional, site admins only (instance destinations) |
| `enabled` | `BOOL` | |
| `cursor_seq` | `BIGINT` | Last `seq` scanned and acknowledged (R8) |
| `last_success_unix` | `BIGINT` | Health |
| `last_error_unix` | `BIGINT` | Health |
| `last_error` | `VARCHAR(255)` | Sanitized category text (R9). Never response bodies. |
| `failing_since_unix` | `BIGINT` | 0 when healthy. A notice is sent once when this is more than 1 h ago. |
| `failing_notified` | `BOOL` | Reset on the next success |
| `created_unix`, `updated_unix` | `BIGINT` | |
| `removed_unix` | `BIGINT` INDEX | 0 = active. A soft-removed row still blocks purge until `removed_unix + grace` (FR-027), then a cleanup task hard-deletes it. |

Validation:

- The scheme must be TLS (FR-020, A-12).
- The host is pre-screened with the applicable egress policy's `CheckHostIPs` on save and on test (R9). Every dial is re-checked at connect time.
- An org destination needs `org.IsOrganization()` and a caller who is an org owner.
- `cursor_seq` starts at the current chain head when the destination is created. History isn't backfilled automatically, so the destination starts with new events.

State: `enabled` → (delivery failure) `failing_since` set → (success) cleared. Setting `removed_unix` is terminal.

Health shown to readers is computed:

- `backlog = head.seq - cursor_seq` (an upper bound for org destinations)
- `lag = now - timestamp of first undelivered event`

## LegalHold (`audit_legal_hold`): new

| Column | Type | Rules |
|---|---|---|
| `id` | `BIGINT` PK | |
| `kind` | `VARCHAR(16)` | `organization`, `user` or `time_range` |
| `target_id` | `BIGINT` INDEX | Org or user ID. 0 for `time_range`. |
| `target_name` | `VARCHAR(255)` | Name as of the hold's creation |
| `from_unix`, `to_unix` | `BIGINT` | Required for `time_range` (`from <= to`). Otherwise optional bounds. |
| `reason` | `TEXT` | Required and non-empty (FR-026) |
| `created_by_id`, `created_unix` | `BIGINT` | |
| `lift_requested_by_id`, `lift_requested_unix` | `BIGINT` | 0 until lifted |
| `lift_effective_unix` | `BIGINT` | `lift_requested_unix + grace`. The hold stops protecting events after this. |

State is derived: **active** (`lift_requested_unix = 0`), **lift pending** (`now < lift_effective_unix`), **lifted**.

A lift can't be undone. To restore protection, create a new hold, which takes effect immediately. A hold protects:

- **org**: events with `owner_id = target_id`, plus events whose `scope` is that org
- **user**: events where `actor_id`, `impersonator_id` or (`scope_type = user` and `scope_id`) = `target_id`
- **time_range**: `timestamp_unix ∈ [from, to]`

## RetentionPolicy: `system_setting` key `audit.retention` (JSON, via `config.Option`)

```text
{ "days": int, "pending_days": int, "pending_effective_unix": int64 }
```

Behavior:

- **Default**: `days = 365` when compliance mode is on (A-08). The value applied for purging is `effective(now)`, described in R7.
- **Validation**: `days` is 0 (keep forever) or at least `[audit] COMPLIANCE_MIN_RETENTION_DAYS`.
- **Lowering**: the new value goes to `pending_*` with `effective = now + grace`. Any earlier pending value is replaced, and its grace period restarts.
- **Raising**: applies immediately and clears any pending value.
- **Compliance off**: the existing `[audit] RETENTION_DAYS` stays in charge (FR-035).

## SensitiveFieldList: built-in constant + `system_setting` key `audit.sensitive_fields` (JSON string array)

- The built-in entries are a Go constant in `services/audit/redact.go`, so they can't be removed. The admin list is additive only.
- On save, entries are normalized: lowercased, trimmed and deduplicated. Entries already in the built-in list are dropped, and removing a built-in entry is rejected with a validation error (US6-AS2).
- The cached effective list is invalidated by the setting's revision (`config` package dynamic cache).

## ChainCheckpoint: an AuditEvent with action `system:audit:checkpoint`

Its metadata is `{ "checkpoint_seq": int64, "checkpoint_hash": "hex" }`. Purge events (`system:audit:purge`) carry:

- `purged_count`
- `purged_from`, `purged_to` (time range)
- `purged_seq_from`, `purged_seq_to`
- `checkpoint_seq`, `checkpoint_hash`

## Service Account Flag: existing `user.type = UserTypeBot`

No schema change. `actor_kind = service_account` is derived from it at record time (R11).

## Relationships

```text
audit_chain_head 1 ── seals ──▶ * audit_event (seq order)
audit_event.owner_id ──▶ user.id (org or user, denormalized; not FK, survives deletion)
audit_stream_destination.owner_id ──▶ user.id (org) | 0 (instance)
audit_stream_destination.cursor_seq ──▶ audit_event.seq
audit_legal_hold.target_id ──▶ user.id (org or user) | 0
```

When an org is deleted, its events keep `owner_id` and stay readable by site admins. Its destination is soft-removed, through `services/org.DeleteOrganization` calling `audit_service.RemoveOrgDestination`, and recorded.

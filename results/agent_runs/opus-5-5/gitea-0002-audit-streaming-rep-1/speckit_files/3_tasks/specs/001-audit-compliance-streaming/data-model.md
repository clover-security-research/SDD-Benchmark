# Data Model: Audit Log & Compliance Streaming

All tables live in `models/audit` and are registered with `db.RegisterModel`. A single migration in `modelmigration/v29` adds the new columns and tables. It is the next free number after 369. The design is explained in [research.md](research.md).

## audit_event (extended)

Existing columns stay unchanged. New columns:

| Column | Type | Notes |
|---|---|---|
| `owner_id` | int64, INDEX | The org or user owning the scope **at record time**: the user/org for user and org scope, `repo.OwnerID` for repository scope, 0 for system. Org queries and org holds match on it (R5). The migration backfills it. |
| `target_user_id` | int64, INDEX | The user acted upon, when it is not the scope (team or collaborator member, for example). 0 if none. |
| `actor_is_service_account` | bool | `true` when the actor's type was `bot` at record time (R1). |
| `chain_seq` | int64, INDEX | 0 = unsealed or pre-compliance. Otherwise unique and gap-free at sealing time (R3). |
| `prev_hash` | VARCHAR(64) | Hex SHA-256 of the previous sealed event. The genesis anchor hash for seq 1. |
| `chain_hash` | VARCHAR(64) | Hex SHA-256 of `canonical(event) ‖ seq ‖ prev_hash`. |

Rules:

- `metadata` holds only redacted, truncated content (R8). `message` is rendered from the redacted metadata.
- Rows are never updated after sealing. The sealer is the only writer of the chain columns, and it sets them once. No code path updates other columns.
- Rows are deleted only by the retention purge (FR-026).
- The derived actor type comes from the `actor_credential` prefix: `user` (empty), `access-token`, `oauth2-grant`, `deploy-key`, `gitea-actions` (runner/task). No column is needed.

State: `inserted (seq=0)` → `sealed (seq>0)` → `purged (deleted, covered by an anchor)`.

## audit_chain_anchor (new)

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `kind` | VARCHAR(16) | `genesis` or `purge` |
| `from_seq` | int64 | First seq covered (genesis: 0) |
| `to_seq` | int64, INDEX | Last seq covered (genesis: 0) |
| `hash` | VARCHAR(64) | `chain_hash` of `to_seq` (genesis: SHA-256 of `"gitea-audit-genesis" ‖ instance AppURL ‖ created_unix`) |
| `event_id` | int64 | The `audit:retention:purge` or `audit:compliance:enable` event that documents it |
| `created_unix` | timestamp | |

Validation: purge ranges never overlap, and every `[from_seq, to_seq]` lies within the sealed range. Each purged contiguous run creates exactly one row (R4).

## audit_state (new, single row `id = 1`)

| Column | Type | Notes |
|---|---|---|
| `compliance_enabled` | bool | Last mode seen at startup (R10) |
| `genesis_event_id` | int64 | Events with `id ≤` this value are pre-compliance and never sealed |
| `head_seq` | int64 | Last sealed seq |
| `head_hash` | VARCHAR(64) | Last sealed hash |
| `retention_days` | int64 | Compliance mode: default 365 when first enabled, ≥ 90, 0 = forever |
| `pending_retention_days` | int64 | -1 = none |
| `pending_retention_effective_unix` | timestamp | now + 7 days at request time |
| `pending_retention_requested_by` | int64 | |
| `org_streaming_enabled` | bool | Default false (FR-035) |
| `extra_sensitive_fields` | TEXT JSON (`[]string`) | Append-only, lowercased, deduplicated (FR-015) |
| `last_verify_unix` | timestamp | |
| `last_verify_result` | VARCHAR(16) | `ok`, `altered`, `gap`, `broken_link` or empty |
| `last_verify_seq` | int64 | First failing seq, or the head that was verified |
| `health_probe_unix` | timestamp | Written by the fail-closed health probe (R2) |

Validation:

- `retention_days == 0 || retention_days >= 90` in compliance mode.
- A shortening (new value > 0 and (current == 0 or new < current)) becomes pending. Any other change applies immediately.
- `extra_sensitive_fields` entries: 1–64 chars, `[a-z0-9_.-]`. Entries can be added and never removed.

## audit_legal_hold (new)

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `subject_type` | VARCHAR(16) | `organization`, `user` or `time_range` |
| `subject_id` | int64, INDEX | Org or user ID (stable identifier, FR-032). 0 for `time_range`. |
| `subject_name` | VARCHAR(255) | Name at creation, for display only |
| `range_from_unix`, `range_to_unix` | timestamp | Only for `time_range`. `from < to`. |
| `reason` | TEXT | Required, at most 1000 characters |
| `created_by_id` | int64 | |
| `created_unix` | timestamp | |
| `status` | VARCHAR(16) | `active`, `pending_lift` or `lifted` |
| `lift_requested_by_id` | int64 | |
| `lift_effective_unix` | timestamp | now + 7 days at lift request |
| `lifted_unix` | timestamp | |

State transitions: `active` → (lift request) → `pending_lift` → (7 days elapsed, applied by cron) → `lifted`. `pending_lift` → (cancel) → `active`. Both `active` and `pending_lift` protect events. `lifted` is terminal. The row is kept for history.

## audit_stream_destination (new)

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `owner_id` | int64, INDEX | 0 = site destination, otherwise an org ID |
| `name` | VARCHAR(255) | Unique per owner |
| `type` | VARCHAR(16) | `https` or `syslog` |
| `endpoint` | TEXT | `https://host[:port]/path` or `syslog+tls://host[:port]` (default port 6514). No userinfo is allowed. |
| `auth_header` | VARCHAR(255) | HTTPS only. Default `Authorization`. |
| `auth_secret_encrypted` | TEXT | `secret.EncryptSecret(SECRET_KEY, value)`. Never returned (FR-043). |
| `enabled` | bool | |
| `delivered_seq` | int64 | Cursor. Set to the current `head_seq` at creation, so a new destination starts from now. |
| `health_status` | VARCHAR(16) | `healthy`, `failing` or `paused` (org streaming disabled or destination disabled) |
| `failing_since_unix` | timestamp | 0 when healthy |
| `last_error_category` | VARCHAR(16) | `dns`, `connect`, `tls`, `timeout`, `policy`, `redirect`, `http_4xx` or `http_5xx` |
| `last_success_unix`, `last_attempt_unix` | timestamp | |
| `created_by_id` | int64 | |
| `created_unix`, `updated_unix` | timestamp | |

Derived: `backlog = head_seq - delivered_seq`, counting only matching events for org destinations, computed by `COUNT` with a cap.

Validation (save time, R16): the scheme, no userinfo, `egress.NewSecurityPolicy("audit-stream").CheckHostIPs(url)`, and the org destination rules (org streaming must be enabled; only owners of that org can manage it).

State: `enabled ⇄ disabled`. `healthy ⇄ failing` is driven by delivery and probes. Destinations become `paused` while disabled or while org streaming is off.

## In-memory and config (`modules/setting/audit.go`)

| Key | Default | Notes |
|---|---|---|
| `[audit] COMPLIANCE` | `false` | Requires `RECORD_OUTPUT = database`. Otherwise startup fails. |
| `[audit] STREAM_MAX_BACKLOG` | `1000000` | Events per destination |
| `[audit] RETENTION_DAYS` | `30` | Ignored in compliance mode, with a warning if set (R9) |

Process state: `services/audit` keeps an atomic health flag for fail-closed (R2) and a sealer wake-up channel.

## Relationships

- `audit_event.owner_id` / `target_user_id` / `actor_id` reference `user.id` by value only (no FK). This survives renames and deletions.
- `audit_chain_anchor.event_id` → `audit_event.id` (the documenting event)
- `audit_legal_hold.subject_id` → `user.id` (user or org) by value
- `audit_stream_destination.owner_id` → `user.id` (org) by value. Org deletion deletes its destinations, which is recorded.

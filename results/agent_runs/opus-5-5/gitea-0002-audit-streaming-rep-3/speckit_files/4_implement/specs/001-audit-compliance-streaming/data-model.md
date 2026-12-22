# Data Model: Audit Log & Compliance Streaming

All tables live in `models/audit`. One migration, `modelmigration/v29/v370.go` ("Add audit compliance tables and columns"), adds the new columns to `audit_event` with `SyncWithOptions(IgnoreDrop…)` and creates the new tables. Column names follow XORM's GonicMapper.

## 1. `audit_event` (extended): Audit Event

| Field | Type | Notes |
|---|---|---|
| `id` | int64 PK autoincr | **Unique event ID** for dedup (R13). Existing column. |
| `seq` | int64, INDEX, default 0 | Chain sequence. 0 = not yet chained. Assigned only by the chainer, so it is gap-free and strictly increasing. |
| `prev_hash` | VARCHAR(64) | Hex SHA-256 of event `seq-1`. Empty for `seq=1`. |
| `hash` | VARCHAR(64) | `SHA-256(canonical ‖ seq ‖ prev_hash)` (R2). |
| `action` | Action | Existing. |
| `actor_id`, `actor_name` | int64, string | Existing. |
| `actor_type` | VARCHAR(20), INDEX | `user`, `access_token`, `oauth2_grant`, `deploy_key`, `actions_task`, `system`. Derived server-side (R12). |
| `actor_credential` | string | Existing. A credential **reference** (`access-token:<id>`), never a value. |
| `actor_is_service_account` | bool, INDEX | Label only (FR-082). |
| `impersonator_id`, `impersonator_name` | int64, string | Existing. |
| `scope_type`, `scope_id`, `scope_name` | | Existing. Stable ID plus name at event time. |
| `scope_owner_id` | int64, INDEX | Repository owner at event time, 0 otherwise (R10). |
| `scope_former_owner_id` | int64, INDEX | Previous owner, set only on `repository:transfer:finish`. |
| `target_type`, `target_id`, `target_name` | string, int64, string. INDEX(target) on (type, id) | Defaults to the scope (R11). |
| `origin` | Origin | Existing. |
| `message` | VARCHAR(255) | Existing. Rendered from **redacted** metadata. |
| `metadata` | LONGTEXT JSON | Context (changed fields, old and new values, parameters). Redacted, then truncated (R9). |
| `ip_address` | string | Existing. From `httplib.RemoteHost` after trusted-proxy rewriting. |
| `timestamp_unix` | TimeStamp, INDEX | Existing. Server time. |

**Indexes added**: `seq`, `actor_type`, `actor_is_service_account`, `scope_owner_id`, `scope_former_owner_id`, `INDEX(target)` on (`target_type`, `target_id`). Every index must also be declared on the model, because `SyncAllTables` drops undeclared indexes.

**Canonical hashed content**: a fixed Go struct holding every column except `seq`, `prev_hash` and `hash`, marshalled with `modules/json`. Field order is fixed and metadata map keys are sorted by `encoding/json`. `seq` and `prev_hash` are appended as `\x00<seq>\x00<prev_hash>`.

**Validation and rules**

- Actor, impersonator, IP, timestamp, origin, actor type and service-account marker are set only in `services/audit.buildEvent` from the context (FR-011). `RecordParams` has no fields for IP or timestamp.
- Rows are never updated except by the chainer, which only writes `seq`, `prev_hash` and `hash` where `seq = 0`, and never deleted except by retention purge (FR-061).
- `metadata` passes through `redact` before `message` rendering, hashing and insert (FR-025).

**State**: `unchained (seq=0)` → `chained (seq>0)` → (optional) `purged` (row deleted and covered by a purge event range).

## 2. `audit_chain_state`: chain head (one row, id=1)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 PK | Always 1. |
| `last_seq` | int64 | Head sequence. |
| `last_hash` | VARCHAR(64) | Head hash. |
| `updated_unix` | TimeStamp | |

The chainer advances it with `UPDATE … SET last_seq=?, last_hash=? WHERE id=1 AND last_seq=?`. If 0 rows are affected, another chainer won, so it retries.

## 3. Chain Checkpoint (no own table)

A checkpoint is an `audit_event` with action `system:audit:checkpoint` and metadata `{"seq": N, "hash": "<hex>"}` describing the head **before** the checkpoint itself. Created by the cron task `audit_chain_checkpoint` and after each purge.

## 4. `audit_destination`: Stream Destination

| Field | Type | Notes |
|---|---|---|
| `id` | int64 PK | |
| `owner_id` | int64, INDEX | 0 = instance destination, otherwise the organization ID. |
| `name` | VARCHAR(255) | Display name. |
| `transport` | VARCHAR(20) | `https` or `syslog_tls`. |
| `url` | TEXT | `https://host[:port]/path` or `syslog+tls://host:port`. Must not contain userinfo. |
| `auth_type` | VARCHAR(20) | `none`, `bearer`, `header`, `client_cert`. |
| `auth_header_name` | VARCHAR(255) | For `header` (for example `Authorization`). Not secret. |
| `auth_secret_encrypted` | TEXT | Encrypted with `secret.EncryptSecret(setting.SecretKey, …)`: the token or header value, or for `client_cert` the PEM key. **Write-only.** |
| `client_cert_pem` | TEXT | Public certificate for `client_cert`. |
| `ca_bundle_pem` | TEXT | Instance destinations only. Always empty for org destinations. |
| `is_enabled` | bool | |
| `delivered_seq` | int64 | Last delivered chain sequence (R5). |
| `health_status` | VARCHAR(20) | `unknown`, `healthy`, `unreachable`, `tls_error`, `rejected`, `timeout`. |
| `failing_since_unix` | TimeStamp | 0 when healthy. |
| `last_success_unix` | TimeStamp | |
| `last_error` | VARCHAR(255) | Sanitized. **Shown to site admins only** (R8). |
| `created_unix`, `updated_unix` | TimeStamp | `created` / `updated`. |

**Validation**

- `url` scheme must match `transport` (`https`, `syslog+tls`). `http`, `syslog`, `udp` and `tcp` are refused (FR-042).
- `egress.NewAuditStreamPolicy().CheckHostIPs(url)` must pass on save (FR-046). It is checked again on every dial.
- Org destinations: at most one per org (unique check in the service layer). Creating one requires `audit_setting.org_destinations_enabled`. `ca_bundle_pem` is refused.
- On edit, an empty credential field means "keep the existing value". There is an explicit "clear" action.

**Derived (not stored)**: `backlog = chain head seq - delivered_seq`, computed when displayed.

**State**: `enabled/healthy ⇄ enabled/failing(category)` (by delivery or probe result). `enabled → disabled` (admin, or site-wide disablement of org destinations). Backlog over the cap → stream-gap event and cursor jump.

## 5. `audit_setting`: Retention Policy and dynamic settings (one row, id=1)

| Field | Type | Notes |
|---|---|---|
| `id` | int64 PK | Always 1. |
| `retention_days` | int64 | Default 365. At least 90 via UI and API (FR-070). |
| `previous_retention_days` | int64 | Value before the last shortening. |
| `retention_grace_until_unix` | TimeStamp | `change_time + 7d` when retention was shortened, otherwise 0 (FR-072). |
| `sensitive_fields` | TEXT JSON `[]string` | Admin-added entries only. The baseline is in code (FR-023). |
| `org_destinations_enabled` | bool | Default true (FR-041). |
| `config_snapshot` | TEXT JSON | Audit-relevant app.ini values seen at last start (FR-016). |
| `updated_unix` | TimeStamp | |

**Validation**

- Sensitive-field entries are lowercased and trimmed, 1–64 characters `[a-z0-9_.-]`, must not be in the baseline, and must not name a core attribute (FR-024).
- Retention changes record `system:audit:retention` with `{old, new, grace_until}`.

**Effective retention** = `max(retention_days, previous_retention_days)` while `now < retention_grace_until_unix`, otherwise `retention_days`.

## 6. `audit_hold`: Legal Hold

| Field | Type | Notes |
|---|---|---|
| `id` | int64 PK | |
| `org_id` | int64 | 0 = no org criterion. |
| `user_id` | int64 | 0 = no user criterion. |
| `from_unix`, `to_unix` | TimeStamp | 0 = open bound. Both 0 = no time criterion. |
| `reason` | TEXT | Required. |
| `placed_by_id` | int64 | |
| `placed_unix` | TimeStamp | `created` |
| `lifted_by_id` | int64 | |
| `lifted_unix` | TimeStamp | 0 = active. |
| `place_event_id`, `lift_event_id` | int64 | IDs of the hold's own audit events, which are never purged while the hold covers events (FR-074). |

**Validation**: At least one criterion is required. `from ≤ to` when both are set. The org and user must exist when the hold is placed.

**Active for purge** when `lifted_unix = 0 OR now < lifted_unix + 7d` (FR-072).

**Coverage** (all set criteria AND-ed):

- org → org slice condition (R10)
- user → `actor_id=U OR impersonator_id=U OR (target_type='user' AND target_id=U)`
- time → `timestamp_unix BETWEEN from AND to`

**State**: `active` → `lifted (grace)` → `expired` (row kept for history).

## 7. `audit_service_account`: Service Account Flag

| Field | Type | Notes |
|---|---|---|
| `user_id` | int64 PK | |
| `flagged_by_id` | int64 | Must differ from `user_id` (FR-082). |
| `created_unix` | TimeStamp | |

Clearing the flag deletes the row. Both directions record `system:audit:serviceaccount` with `{user, flagged: old→new}`. The lookup is cached in memory (a small LRU with 60 s TTL) and invalidated on change.

## 8. Sensitive-Field List (logical)

`BaselineSensitiveFields` (code constant: `password, passwd, token, secret, private_key, key, credential, authorization, cookie, otp, passcode`) ∪ `audit_setting.sensitive_fields`. Matching rules are in research R9.

## 9. New audit actions (registered in `models/audit/action.go`)

| Action | Scope | Metadata |
|---|---|---|
| `system:audit:config` | system | `{changes: {key: {old, new}}}` (FR-016) |
| `system:audit:checkpoint` | system | `{seq, hash}` |
| `system:audit:purge` | system | `{ranges: [{from, to, last_hash}], count}` |
| `system:audit:verify` | system | `{result, first_broken_seq?, reason?, checkpoint?}` |
| `system:audit:streamgap` | system (instance) or org (org destination) | `{destination, from_seq, to_seq}` |
| `system:audit:retention` | system | `{old, new, grace_until}` |
| `system:audit:hold:place` / `:lift` | system | `{hold_id, org?, user?, from?, to?, reason, grace_until?}` |
| `system:audit:sensitivefields` | system | `{old: [], new: []}` |
| `system:audit:serviceaccount` | system, target user | `{old, new}` |
| `system:audit:orgdestinations` | system | `{old, new}` |
| `system:audit:destination:add` / `:update` / `:remove` | system | `{destination, transport, url, enabled, changes}` (credentials as `***`) |
| `organization:audit:destination:add` / `:update` / `:remove` | org | same |
| `system:audit:read` / `:export` | system | `{filters, count}` |
| `organization:audit:read` / `:export` | org | `{filters, count}` |
| `repository:visibility:update` (exists, extended) | repo | adds `old_visibility` next to the current `visibility` (US1 #1) |

Each existing and new action gains a `Privileged bool` attribute in `define`, which selects fail-closed recording (R1). The catalog (`AllActions()`) is the "documented catalog" of FR-012.

## Relationships

```text
audit_event *──1 audit_chain_state (head)          by seq
audit_event ──  audit_destination.delivered_seq    (cursor, per destination)
audit_destination.owner_id ──▶ user(org).id        (0 = instance)
audit_hold.org_id / user_id ──▶ user.id            (stable IDs, never names)
audit_hold.place_event_id / lift_event_id ──▶ audit_event.id
audit_service_account.user_id ──▶ user.id
audit_event.scope_owner_id / scope_former_owner_id ──▶ user(org).id at event time
```

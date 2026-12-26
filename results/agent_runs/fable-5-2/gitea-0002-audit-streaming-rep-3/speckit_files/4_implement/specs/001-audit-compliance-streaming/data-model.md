# Data Model: Audit Log & Compliance Streaming

**Feature**: `001-audit-compliance-streaming` | **Date**: 2026-12-25

All models live in `models/audit` unless noted. Schema changes are delivered by one migration, `modelmigration/v29/v370.go`, using `SyncWithOptions(IgnoreDrop…)` for the partial changes to `audit_event` and `user`. Indexes are declared on the model structs so `SyncAllTables` keeps them.

## 1. Audit Event — `audit_event` (extended)

Existing columns are unchanged. New columns are empty/zero for events recorded with compliance mode off.

| Field | Type | New | Notes |
|-------|------|-----|-------|
| `id` | int64 pk autoincr | | storage key, not exposed as the event identifier |
| `uuid` | varchar(36), unique | ✔ | stable event identifier (FR-003); the migration back-fills existing rows |
| `action` | varchar, index | | registered action name |
| `actor_id`, `actor_name` | int64 index, varchar | | name as it was at the time; 0 / empty for unauthenticated |
| `actor_credential` | varchar | | `access-token:<id>`, `oauth2-grant:<id>`, `gitea-actions:<task id>`, `deploy-key:<id>`; empty = session or system |
| `actor_service_account` | bool, index | ✔ | copy of the actor's flag at record time |
| `impersonator_id`, `impersonator_name` | int64 index, varchar | | admin acting as the actor |
| `scope_type`, `scope_id`, `scope_name` | varchar, int64, varchar; index `(scope_id, scope_type)` | | `system` / `user` / `organization` / `repository` |
| `owner_id` | int64, index `(owner_id, timestamp_unix)` | ✔ | organization or user owning the scope at record time; 0 for system |
| `target_type`, `target_id`, `target_name` | varchar, int64, varchar | ✔ | the object acted on when it is more specific than the scope (team, webhook, key, destination, hold …); otherwise equal to the scope |
| `origin` | varchar, index | | `ui` / `api` / `cli` / `system` |
| `message` | varchar(255) | | rendered from redacted context |
| `metadata` | longtext JSON | | the context object; redacted, truncated, keys sorted |
| `ip_address` | varchar | | |
| `timestamp_unix` | int64, index | | |
| `chain_seq` | int64, index | ✔ | position in the chain; 0 = unsealed |
| `chain_prev_hash` | char(64) | ✔ | hash of the event at `chain_seq - 1` |
| `chain_hash` | char(64) | ✔ | integrity value |

**Rules**

- Insert only. No update except the sealer writing the three `chain_*` columns once (`WHERE chain_seq = 0`). No delete except the retention cleanup. No model function, route or command edits or individually deletes an event (FR-008).
- `owner_id` is never recomputed (transfers and renames do not move events).
- `actor_service_account` is a label only; nothing skips recording because of it (FR-006).
- Redaction (research R10) and truncation (R11) run before insert.

**State**: `unsealed` (`chain_seq = 0`) → `sealed` (`chain_seq > 0`) → removed by cleanup. Events from before compliance mode stay unsealed and are outside chain coverage.

**Query options** (`EventSearchOptions`, extended): mandatory `Slice` (`All` or `OwnerID`); optional action / action prefix, actor id, target type + name or id, scope type + id, origin, `Since`, `Before`, service-account mode (`include` / `exclude` / `only`), sort, `AfterID` for keyset export.

## 2. Chain State — `audit_chain_state`

Single row (`id = 1`).

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk | always 1 |
| `head_seq` | int64 | last sealed sequence |
| `head_hash` | char(64) | hash of the event at `head_seq` |
| `coverage_start_seq` | int64 | first sequence sealed after compliance mode was first enabled |
| `updated_unix` | timestamp | |

Updated only by the sealer with `WHERE head_seq = <value read>` inside the sealing transaction.

## 3. Chain Gap — `audit_chain_gap`

One row per run of sequences removed by the retention cleanup.

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk autoincr | |
| `from_seq` | int64, unique | first removed sequence |
| `to_seq` | int64 | last removed sequence, `>= from_seq` |

**Rules**: rows never overlap; adjacent rows are merged in the cleanup transaction. Written only by the cleanup. Its digest (SHA-256 over `from_seq:to_seq\n` lines in `from_seq` order) is recorded in every cleanup event.

## 4. Cleanup Record — an audit event

Action `system:audit:cleanup`, system actor, system scope. Context:

| Key | Meaning |
|-----|---------|
| `removed_count` | events removed by this run |
| `removed_from`, `removed_until` | time range of the removed events |
| `cutoff` | retention cutoff applied |
| `retention_days` | effective period used |
| `max_removed_seq` | highest sequence removed so far |
| `gaps_digest`, `gaps_count` | digest and number of rows of `audit_chain_gap` after this run |
| `held_count` | expired events kept because of holds |

Written only when a run removes at least one event.

## 5. Stream Destination — `audit_stream_destination`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk autoincr | |
| `owner_id` | int64, index | 0 = site destination, otherwise the organization |
| `type` | varchar | `https` or `syslog` |
| `address` | text | `https://host[:port]/path` or `syslog+tls://host[:port]`; no userinfo |
| `credential_encrypted` | text | AES via `modules/secret`; write-only, HTTPS only |
| `is_enabled` | bool | |
| `cursor_seq` | int64 | last sequence delivered (or skipped as not in the slice) |
| `retire_at_seq` | int64, index | 0 = active; otherwise deliver through this sequence, then delete the row |
| `status` | varchar | `pending` / `healthy` / `unhealthy` / `disabled` |
| `failure_category` | varchar | fixed set, see contracts/rest-api.md |
| `consecutive_failures` | int | drives backoff and the unhealthy notice |
| `last_success_unix`, `last_attempt_unix`, `next_attempt_unix` | timestamp | |
| `lost_count` | int64 | events removed by retention before delivery |
| `created_unix`, `updated_unix` | timestamp | |

**Rules**

- At most one row with `retire_at_seq = 0` per `owner_id`, enforced in the service inside a transaction.
- `type`/`address` validation and the egress policy check run on every save (research R13).
- The credential is set or cleared, never read back; an empty credential on update keeps the stored one, an explicit clear flag removes it.
- Backlog shown to admins = number of sealed events in the slice with `chain_seq > cursor_seq`.
- No column stores anything received from the remote host.

**State**: `pending` → `healthy` ⇄ `unhealthy`; `disabled` while `is_enabled = false`; a changed or deleted destination becomes a retiring row and disappears after draining.

## 6. Legal Hold — `audit_legal_hold`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int64 pk autoincr | |
| `org_id`, `org_name` | int64 index, varchar | optional criterion; name as entered |
| `user_id`, `user_name` | int64 index, varchar | optional criterion; matches as actor, impersonator or target |
| `from_unix`, `to_unix` | timestamp | optional criterion; either bound may be open |
| `reason` | text, required | |
| `created_by_id`, `created_by_name`, `created_unix` | | |
| `lifted_by_id`, `lifted_by_name`, `lift_reason`, `lifted_unix` | | `lifted_unix = 0` means active |

**Rules**: at least one of organization, user, time range; `from <= to`; reason required on place and on lift; rows are never deleted and cannot be edited after creation except by lifting.

## 7. Retention Policy — `app_state` key `audit-retention-policy`

```text
days            int      current period, default 365
pending         optional
  days          int      shorter period waiting to take effect
  requested_by  id, name
  requested_at  time
  effective_at  time     requested_at + 7 days
```

**Rules**: `days` and `pending.days` are never below `[audit] COMPLIANCE_MIN_RETENTION_DAYS`; a longer value applies immediately and clears `pending`; a shorter value only sets `pending`; the cleanup promotes `pending` once `effective_at` has passed; the effective period is `max(days, minimum)`.

## 8. Sensitive-Field List — `app_state` key `audit-sensitive-fields`

Site-admin additions only (list of strings, normalized on save, duplicates and baseline entries dropped). The built-in baseline is a constant in code and is always applied. Changes apply to events recorded afterwards.

## 9. Other `app_state` keys

| Key | Content |
|-----|---------|
| `audit-compliance-mode` | last value of the switch seen at startup |
| `audit-last-verification` | status (`running` / `intact` / `broken`), started/finished, started by, covered range, first break |

## 10. Service Account Flag — `user.is_service_account`

New boolean column on `user` (`models/user`), default false. Only meaningful for individual and bot accounts; set only by site admins.

## New actions (added to `models/audit/action.go`)

| Action | Recorded when |
|--------|---------------|
| `system:audit:compliance:enable` / `:disable` | switch value changed since last start |
| `system:audit:export`, `organization:audit:export` | an export is started (scope, filters) |
| `system:audit:stream:add` / `:update` / `:enable` / `:disable` / `:remove` | site destination changes |
| `organization:audit:stream:add` / `:update` / `:enable` / `:disable` / `:remove` | organization destination changes (also when removed with its organization) |
| `system:audit:stream:lost`, `organization:audit:stream:lost` | undelivered events removed by retention or discarded |
| `system:audit:retention:update` / `:pending` / `:cancel` | retention lengthened / reduction scheduled / reduction cancelled |
| `system:audit:hold:add` / `:lift` | hold placed / lifted (scope, reason) |
| `system:audit:sensitivefields:update` | additions changed (added and removed entries) |
| `system:audit:cleanup` | cleanup removed events |
| `system:audit:verify` | verification finished (result, range, first break) |
| `user:serviceaccount:update` | flag set or cleared |

Plus the actions found missing by the catalogue inventory (research R15).

## Relationships

```text
user ──< audit_event (actor_id, impersonator_id; snapshots, no FK)
organization ──< audit_event (owner_id)
organization ──0..1 audit_stream_destination (owner_id, active row)
audit_chain_state 1 ── head of ── audit_event (chain_seq)
audit_chain_gap  ── describes removed ── audit_event ranges
audit_legal_hold ── exempts ── audit_event (by org / user / time)
```

No foreign keys: events must survive the deletion of the users, organizations and repositories they refer to.

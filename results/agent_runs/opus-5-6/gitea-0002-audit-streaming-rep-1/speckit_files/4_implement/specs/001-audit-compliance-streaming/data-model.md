# Data Model: Audit Log & Compliance Streaming

All tables are registered with XORM and work on SQLite, PostgreSQL, MySQL and MSSQL. Times are Unix seconds. One migration adds the columns and tables, using `SyncWithOptions` with `IgnoreDropIndices` for existing tables.

## Audit Event (`audit_event`, extended)

Existing columns are unchanged. In compliance mode, events are immutable; the only deletion is the purge.

| New column | Type | Notes |
|---|---|---|
| `event_uuid` | VARCHAR(36), index | Public identifier and duplicate key. Empty on older events, which are output as `legacy-<id>` |
| `actor_kind` | VARCHAR(20) | `user`, `service_account`, `token`, `runner`, `system`, `unknown` |
| `target_type`, `target_id`, `target_name` | VARCHAR(30), BIGINT, VARCHAR(255); index on type and ID | What was acted on, such as a member or webhook. Equals the scope when there is nothing more specific |
| `owner_org_id` | BIGINT, index with `timestamp_unix` | Owning organization at the time; 0 if none |
| `previous_owner_org_id` | BIGINT, index with `timestamp_unix` | Set only by transfers |
| `chain_seq` | BIGINT, index | 0 when the event is not linked |
| `chain_mac` | VARCHAR(64) | Hexadecimal HMAC |

- `metadata` holds permitted fields. A changed setting is stored as `{"visibility": {"old": "private", "new": "public"}}`, and a sensitive one as `{"changed": true}`.
- Strings are redacted, then truncated to their column size with a trailing `…[truncated]`. Metadata values are limited to 1,024 characters.
- `chain_seq` is not a unique index because unlinked events share 0. The head row lock prevents duplicates, and verification reports any.

**Life cycle**: buffered → committed with sequence and MAC → purged. Or, for deferred actions: spooled → committed.

## Chain State (`audit_chain_state`, one row)

| Column | Notes |
|---|---|
| `id` | Always 1 |
| `seq`, `mac` | Current head |
| `key_fingerprint` | Truncated HMAC of a fixed string; identifies the key without revealing it |
| `first_enabled_unix` | Existence of the row means compliance mode was enabled at some time |
| `compliance_active` | State at the last start, used to detect changes |

Each start in compliance mode records `audit:compliance:state`, which includes the highest ID of any unlinked event. An unlinked event with a higher ID that was not recorded while the mode was off is reported as inserted.

## Retention Policy (`audit_policy`, one row)

| Column | Notes |
|---|---|
| `id`, `revision` | `revision` is incremented to lock the row |
| `retention_days` | In force; 0 means forever |
| `pending_days`, `pending_effective_unix`, `pending_reason`, `pending_actor_id` | Set while a reduction waits |

**Rules**: at least `[audit] MIN_RETENTION_DAYS`; "forever" is the longest value; a reduction needs a reason.

```text
in force ──increase──▶ in force
in force ──decrease──▶ pending (7 days) ──time──▶ in force
                          ├─ cancelled by any site admin ──▶ in force (old value)
                          └─ replaced by another decrease ──▶ pending (7 days again)
```

## Legal Hold (`audit_hold`)

| Column | Notes |
|---|---|
| `id`, `reason` | Reason required, at most 1,000 characters |
| `org_id`, `org_name`, `user_id`, `user_name` | 0 and empty when unused; names as recorded at creation |
| `from_unix`, `until_unix` | 0 when open; `from` must be before `until` |
| `creator_id`, `creator_name`, `created_unix` | |
| `lift_reason`, `lift_actor_id`, `lift_effective_unix` | Set when a lift is requested |

At least one of organization, user or time range is required. Criteria within one hold are combined with AND.

- **Organization** matches `owner_org_id`, `previous_owner_org_id`, or organization scope.
- **User** matches actor, impersonator, user scope or user target. On older events it also matches the `member` and `collaborator` names in metadata.

**States**: `active` → `lifting` (7 days, still protects, can be cancelled) → `lifted` (kept as history).

## Purge Range (`audit_purge_range`)

| Column | Notes |
|---|---|
| `id`, `purge_event_uuid` | The purge event that covers this range |
| `first_seq`, `last_seq`, `last_mac` | Contiguous range and the MAC of its last event |
| `mac` | HMAC over the row |

Older, unlinked events are counted in the purge event but have no range. `audit:retention:purge` and `audit:integrity:acknowledge` events are never purged. Neither are the latest `audit:compliance:state` event and those recorded when compliance mode was turned on or off, or while it was off: they tell which unlinked events are legitimate.

## Stream Destination (`audit_destination`)

| Column | Notes |
|---|---|
| `id`, `name` | |
| `owner_org_id` | 0 for the site; index |
| `type` | `https` or `syslog` |
| `address` | HTTPS URL, or `host:port`. No user information or fragment |
| `credential_encrypted` | Never returned or recorded |
| `paused`, `paused_by_site` | An organization owner cannot resume when `paused_by_site` is set |
| `cursor_seq` | Last event confirmed; updated only if unchanged since it was read |
| `health` | `unknown`, `healthy`, `unhealthy` |
| `failure_count`, `next_attempt_unix` | Retry state |
| `last_success_unix`, `last_error_unix`, `last_error_kind`, `last_error_status` | Category and HTTP status only |
| `last_probe_unix`, `last_checkpoint_unix` | |
| `undelivered_from_seq`, `undelivered_to_seq` | Events purged before delivery |

**Rules**: at most 10 site destinations and 5 per organization. Changing the address requires the credential again and clears the old one. Deleting an organization removes its destinations, with a final notice each.

**Health**: `unhealthy` after 3 consecutive failures, `healthy` after one success. Only these changes are recorded and notified.

**Waiting events** are counted when the page is viewed, not stored.

## Final Notice (`audit_final_notice`)

One last event to a destination that was paused, removed or redirected.

| Column | Notes |
|---|---|
| `id`, `event_uuid` | |
| `type`, `address`, `credential_encrypted` | Copied from the old destination |
| `owner_org_id` | Decides how the event is presented |
| `failure_count`, `next_attempt_unix`, `expires_unix` | Expires after 1 hour, or on delivery |

## Sensitive Field (`audit_sensitive_field`)

`id`, `name` (as entered), `normalized_name` (unique), `creator_id`, `created_unix`.

Core names are constants in code: `password`, `passwd`, `passphrase`, `token`, `access_token`, `refresh_token`, `secret`, `client_secret`, `private_key`, `api_key`, `authorization`, `cookie`, `credential`. They cannot be removed. Site additions can be, which is recorded.

`actor_credential` is a reference such as `access-token:12`, not a credential, and has its own column, so it is not matched by name.

## User (`user`, extended)

`is_service_account` BOOL NOT NULL DEFAULT false. Has no effect on permissions or sign-in.

## Files under `APP_DATA_PATH/audit`

| File | Content |
|---|---|
| `spool/<time>-<uuid>.json` | One redacted event with its MAC, mode 0600 |
| `anchor.json` | Latest checkpoint |

## Relationships

```text
audit_event  n ── 0..1  organization   (owner, previous owner; IDs without foreign keys)
audit_event (purge)  1 ── n  audit_purge_range
organization  1 ── 0..5  audit_destination
audit_final_notice  n ── 1  audit_event   (by UUID)
```

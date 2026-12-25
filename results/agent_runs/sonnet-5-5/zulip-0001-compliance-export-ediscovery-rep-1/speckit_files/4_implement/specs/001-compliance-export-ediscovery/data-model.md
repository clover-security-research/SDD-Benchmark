# Data Model: Compliance Export & eDiscovery

All tables live in `zerver/models/compliance.py`; every table has `realm` and is
queried only with `realm=` set from the authenticated operator.

## Realm (existing) — change
- `can_manage_compliance_group`: FK `UserGroup`, default = empty system group; only
  owners may change it (FR-001).

## ComplianceHold
| Field | Notes |
|---|---|
| id, realm | |
| matter_id | text, indexed; not unique (several holds per matter allowed) |
| created_by | FK UserProfile, SET_NULL; `created_by_email` snapshot |
| date_created, date_released (null) | Active ⇔ `date_released IS NULL` |
| released_by | FK, SET_NULL |

## HoldCustodian
`hold` FK, `user` FK UserProfile (PROTECT while hold is active, enforced in
`do_delete_user*`, FR-011), unique `(hold, user)`. Index on `user` for the archive
query. A user's content is preserved iff any active hold has them as custodian
(FR-010).

## ComplianceDestination
`realm`, `kind` (webhook | s3), `url_or_endpoint`, `region`, `bucket`, `key_prefix`,
`encrypted_credentials` (Fernet blob; null for webhook), `created_by`. Credentials
are write-only: no serializer outputs them.

## ComplianceExportJob
| Field | Notes |
|---|---|
| id, realm, created_by (+email snapshot), matter_id (optional) | |
| realm_export | 1:1 `RealmExport` (type `EXPORT_COMPLIANCE`); status, dates, path, sha256, size |
| scope_custodian_ids | JSON list; non-empty, same realm (FR-018) |
| scope_date_start / scope_date_end | nullable; start ≤ end |
| scope_channel_ids | JSON list; empty ⇒ all participated channels + DMs |
| destination | FK ComplianceDestination, null |
| schedule_interval_days | null ⇒ one-off |
| last_exported_message_id | watermark, advanced only on success (FR-026) |
| completeness_report | JSON: counts, `missing_items` list |
| state | REQUESTED, STARTED, SUCCEEDED, INCOMPLETE, FAILED, DELIVERY_PENDING, DELIVERED, DELIVERY_FAILED, DELETED, EXPIRED |
| date_expires | created + retention window |

State rules: `SUCCEEDED` only if `missing_items` is empty and all chunks finished;
otherwise `INCOMPLETE`/`FAILED` with reason. Terminal: DELETED, EXPIRED,
DELIVERY_FAILED, FAILED. Delete removes the bundle; audit rows are untouched.

## ComplianceDelivery
`job` FK, `attempt_count`, `next_attempt_at`, `last_error` (scrubbed), `state`
(PENDING, DELIVERED, FAILED). Retries back off exponentially, max 5.

## ComplianceToken
`realm`, `user`, `label`, `token_hash`, `date_created`, `date_expires`, `revoked_at`,
`last_used_at`. Valid iff not revoked, not expired, user active and still in the
operator group.

## ComplianceAuditEntry (immutable)
`id`, `realm_id` (integer), `event_type` (hold_placed, hold_released, export_created,
export_delivered, export_failed, export_downloaded, export_deleted, export_expired,
token_minted, token_used, token_revoked, access_denied, deletion_blocked),
`actor_user_id` + `actor_email`, `via_token` bool, `routine` bool, `matter_id`,
`scope` JSON, `destination` JSON (credential-free), `object_id`, `event_time`.
Postgres trigger forbids UPDATE/DELETE/TRUNCATE; no FKs so deletions of jobs, holds,
tokens, or users never cascade (FR-035).

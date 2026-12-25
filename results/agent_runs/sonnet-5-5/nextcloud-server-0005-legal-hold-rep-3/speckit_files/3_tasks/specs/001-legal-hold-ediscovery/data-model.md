# Data Model: Legal Hold and eDiscovery

All tables use the `legal_hold_` prefix and are created by migrations in `apps/legal_hold/lib/Migration/`. Timestamps are Unix integers (UTC). Entities extend `OCP\AppFramework\Db\Entity`.

## legal_hold_case — Case
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| name | string(255) | required |
| matter_number | string(255) | required |
| description | text | |
| owner_uid | string(64) | owner account |
| status | string(16) | `open` \| `closed` |
| default_hold_type | string(16) | `notified` \| `silent` |
| notice_text | text | case team's notice text, defaults to admin template |
| created_at / closed_at | bigint | closed_at null while open |

Transitions: `open → closed` (owner/admin; releases all custodians). Delete allowed only from `closed`. Closed is read-only except downloading unexpired exports and viewing case and log.

## legal_hold_member — Case member
`id`, `case_id` (FK), `user_id`, `added_at`. Unique `(case_id, user_id)`. Owner is not stored here; resolved from `owner_uid`. Handover: new owner must be an eDiscovery manager; the former owner gets a member row.

## legal_hold_custodian — Custodian
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| case_id | FK | |
| user_id | string(64) | any account incl. disabled |
| hold_type | string(16) | `notified` \| `silent` |
| added_at | bigint | hold start for this case only |
| released_at | bigint null | set on removal/close |
| notice_sent_at, last_reminder_at, acknowledged_at | bigint null | notified only |

Unique `(case_id, user_id)` (adding twice refused). Index on `user_id` for held lookups.

## legal_hold_held — Held account (derived, maintained transactionally)
`user_id` PK, `held_since`, `holder_count`. Row exists iff at least one open case has an unreleased custodian row for the account. Maintained in the same transaction as custodian add/remove/close (research R3). `holder_count` decrements on release; row removed at zero and `released_at` recorded for the cleanup job.

## legal_hold_preserved — Preserved copy
`id`, `user_id`, `file_id`, `storage_path` (app data path), `original_path`, `size`, `sha256`, `preserved_at`, `reason` (`delete` \| `overwrite` \| `trash_expiry` \| `version_expiry` \| `trash_purge`), `orphaned` (bool). Index `(user_id, file_id)`. Removed by `PreservationCleanupJob` when the account has no `legal_hold_held` row. Preserved-at is never changed.

## legal_hold_search / legal_hold_result — Search and result set
- search: `id`, `case_id`, `created_by`, `scope` (JSON: `all` or user IDs), `sources` (JSON), `filters` (JSON), `status` (`queued|running|done|failed`), `progress_done`, `progress_total`, `created_at`, `finished_at`.
- result: `id`, `search_id` (FK, cascade delete), `custodian_uid`, `source`, `item_ref`, `properties` (JSON snapshot).
- search custodian status: `search_id`, `custodian_uid`, `incomplete` (bool), `reason`.
Result rows of a custodian are deleted when the custodian is removed (FR-019).

## Item reference (value object)
`<source>:<custodian user ID>:<item ID>`; not stored by itself; see [contracts/item-reference.md](contracts/item-reference.md). Validation: exactly three components, known source, custodian currently active in the case.

## legal_hold_tag — Review tag
`id`, `case_id`, `item_ref`, `tag` (string(64)), `created_by`, `created_at`. Unique `(case_id, item_ref, tag)`. Default tags `Responsive`, `Privileged`, `Not responsive`; custom tags are per case.

## legal_hold_export — Export
`id`, `case_id`, `created_by`, `source_type` (`result_set` \| `references`), `search_id` null, `tag_filter` null, `references` (stored text, ≤ 50,000 lines), `status` (`queued|running|ready|failed|expired`), `unresolved` (JSON: `[{line, reference, reason}]`), `file_path`, `size`, `created_at`, `expires_at`.

## legal_hold_destination — Destination
`id`, `case_id`, `name`, `type` (`webdav|s3|relativity`), `endpoint`, `credentials` (ICrypto ciphertext), `onprem_requested`, `onprem_approved`, `approved_by`, `approved_host`.

## legal_hold_delivery — Delivery
`id`, `export_id`, `destination_id`, `status` (`queued|running|delivered|retrying|failed`), `attempts`, `next_attempt_at`, `deadline_at` (created + 24h), `last_http_status`, `last_response` (≤ 4096 bytes).

## legal_hold_log — Case log entry (append-only)
`id`, `case_id`, `created_at`, `actor_uid`, `action` (one per FR-043 item), `item_ref` null, `details` (JSON; never contains credentials). The mapper exposes insert and select only.

## Settings (app config keys)
`default_hold_type`, `notice_template`, `reminder_unacknowledged_days` (14), `reminder_acknowledged_days` (90), `export_retention_days` (30).

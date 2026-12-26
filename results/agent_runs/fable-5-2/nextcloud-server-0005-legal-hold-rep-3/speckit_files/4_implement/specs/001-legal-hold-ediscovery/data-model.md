# Data Model: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-26

Tables are created by migrations in `apps/legal_hold/lib/Migration/` and accessed through `QBMapper` entities in `apps/legal_hold/lib/Db/`. Names are given without the instance's table prefix and stay within Nextcloud's limits (table ≤ 27, column ≤ 30, index ≤ 30 characters). All timestamps are Unix seconds in `bigint` columns. `user_id` columns are `varchar(64)`.

Decisions referred to as R*n* are in [research.md](research.md).

## Overview

```text
legal_hold_cases ─┬─ legal_hold_members
                  ├─ legal_hold_custodians ──(user_id)── legal_hold_preserved   (per account, not per case)
                  ├─ legal_hold_searches ─┬─ legal_hold_search_cust
                  │                       └─ legal_hold_results
                  ├─ legal_hold_tags ───── legal_hold_item_tags
                  ├─ legal_hold_exports ── legal_hold_deliveries ── legal_hold_destinations
                  ├─ legal_hold_destinations
                  └─ legal_hold_log
```

Deleting a case deletes every row that carries its `case_id`, and its app data folder. `legal_hold_preserved` belongs to accounts, not cases, and is only emptied by the purge job.

---

## Case: `legal_hold_cases`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `name` | varchar(255) | required, trimmed, 1 to 255 characters |
| `matter_number` | varchar(64) | required |
| `description` | text | optional, up to 4,000 characters |
| `notice_text` | text | optional case-specific notice text, plain text |
| `owner_id` | varchar(64) | |
| `status` | smallint | 0 = open, 1 = closed |
| `default_hold_type` | smallint | 0 = notified, 1 = silent; defaults to app config `default_hold_type` |
| `created_at` | bigint | |
| `closed_at` | bigint, nullable | set exactly when `status` becomes closed |

Indexes: `owner_id`; `status`.

**State**: `open → closed → (deleted)`. No transition back to open (FR-063). Only closed cases can be deleted (FR-066).

**Rules**: `owner_id` never appears in `legal_hold_members` or as an active custodian of the same case (FR-011). On handover the previous owner gets a member row in the same transaction (FR-009). Owner rights apply only while the owner is enabled and still an eDiscovery manager or administrator (FR-010); this is evaluated at request time, not stored.

## Case member: `legal_hold_members`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `user_id` | varchar(64) | any account, including guests |
| `added_by` | varchar(64) | |
| `added_at` | bigint | |

Indexes: unique (`case_id`, `user_id`); `user_id` (case list of a user).

**Rules**: a member must not be an active custodian of the same case (FR-011). Removal deletes the row; access ends with the next request because roles are read per request (FR-007). A member whose account is disabled or deleted has no access; the row is shown as inactive.

## Custodian: `legal_hold_custodians`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | also the ID in the notice URL |
| `case_id` | bigint | |
| `user_id` | varchar(64) | |
| `hold_type` | smallint | 0 = notified, 1 = silent |
| `added_by` | varchar(64) | |
| `added_at` | bigint | start of this hold |
| `released_at` | bigint, nullable | set when removed from the case or the case is closed |
| `notice_sent_at` | bigint, nullable | first notice |
| `last_notice_at` | bigint, nullable | last notice or reminder |
| `notice_email_state` | smallint, nullable | 0 = sent, 1 = no address, 2 = failed (to retry) |
| `acknowledged_at` | bigint, nullable | |
| `was_notified` | boolean | stays true after a change from notified to silent (FR-034) |

Indexes: (`user_id`, `released_at`) for the held lookup; (`case_id`, `released_at`); (`hold_type`, `last_notice_at`) for reminders.

**Rules**:

- At most one row with `released_at IS NULL` per (`case_id`, `user_id`), enforced in the service inside a transaction. Adding the same account again after removal creates a new row.
- Active rows exist only in open cases: closing a case sets `released_at` on all of them in the same transaction as the status change.
- Only an account that exists on the instance can be added; disabled accounts are allowed (FR-012).
- Not allowed while the account is owner or member of the same case (FR-011), or while server-side encryption is enabled (R3.5).

**Notice state** (notified holds): `pending → sent → acknowledged`, with reminders updating `last_notice_at`. Changing to silent clears nothing but stops reminders and withdraws the notification; changing to notified sends at once.

## Held account (derived, no table)

An account is held exactly while `legal_hold_custodians` has a row for it with `released_at IS NULL` (FR-015). `HoldRegistry::isHeld()` is that query (R3.2). There is deliberately no separate "held accounts" table that a release from one case could remove.

## Preserved copy: `legal_hold_preserved`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `user_id` | varchar(64) | account whose home storage holds the copy |
| `original_file_id` | bigint, nullable | file ID of the live file the content belonged to; equals `preserved_file_id` when the file itself was moved |
| `preserved_file_id` | bigint | file cache ID of the copy inside `files_legalhold/` |
| `parent_id` | bigint, nullable | row of the preserved folder this file came with |
| `is_folder` | boolean | a folder moved as a whole |
| `path` | varchar(4000) | path at the time of preservation, relative to the account's home storage (for example `files/Reports/q3.xlsx`) |
| `reason` | smallint | 0 = delete, 1 = overwrite, 2 = trash purge, 3 = expiry |
| `size` | bigint | |
| `sha256` | varchar(64), nullable | filled by `IndexPreservedJob` (R3.4) |
| `preserved_at` | bigint | |

Indexes: (`user_id`, `original_file_id`); `preserved_file_id`; (`is_folder`, `sha256`) for the job that finds unhashed rows.

**Rules**: rows are inserted by the wrapper and the index job only, never updated except to set `sha256`, and deleted only by the purge job for accounts that are not held (FR-023, FR-025). The reason is derived from where the content was when it would have been lost: under `files/` = delete or overwrite; under `files_trashbin/` = trash purge; under `files_versions/` = expiry (or trash purge when the version belonged to a trashed file).

## Search: `legal_hold_searches`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | the result set's ID |
| `case_id` | bigint | |
| `name` | varchar(255) | |
| `scope_all` | boolean | all custodians of the case |
| `scope_users` | text (JSON list) | selected user IDs when `scope_all` is false |
| `sources` | text (JSON list) | provider IDs: `files`, `calendar`, `contacts` |
| `filter` | text (JSON) | validated filter tree (see [contracts/rest-api.md](contracts/rest-api.md#filter)) |
| `status` | smallint | 0 = queued, 1 = running, 2 = complete, 3 = cancelled, 4 = failed |
| `generation` | int | current result generation; re-run writes `generation + 1` |
| `progress` | text (JSON) | resume position of the job |
| `created_by`, `created_at`, `started_at`, `finished_at` | | |

Index: (`case_id`, `created_at`).

**Rules**: selected users must be active custodians of the case when the search is created; at run time the job searches only accounts that are active custodians of the case at that moment (FR-038). Sources must be registered providers. Filter limits: depth ≤ 5, ≤ 50 comparisons, only `searchable` properties with values of the declared type.

## Per-custodian completeness: `legal_hold_search_cust`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `search_id` | bigint | |
| `generation` | int | |
| `user_id` | varchar(64) | |
| `source` | varchar(32) | |
| `state` | smallint | 0 = pending, 1 = complete, 2 = incomplete |
| `reason` | varchar(1000), nullable | why incomplete (unavailable, truncated, error) |
| `item_count` | int | |

Unique: (`search_id`, `generation`, `user_id`, `source`).

## Result row: `legal_hold_results`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `search_id` | bigint | |
| `case_id` | bigint | duplicated for authorisation-scoped queries and deletion |
| `generation` | int | |
| `user_id` | varchar(64) | custodian |
| `source` | varchar(32) | |
| `item_ref` | varchar(700) | see [contracts/item-reference.md](contracts/item-reference.md) |
| `title` | varchar(4000) | |
| `properties` | text (JSON) | the provider's listed properties at search time, with any metadata errors |
| `preserved` | boolean | false when the item lies outside the custodian's home storage (FR-041) |

Indexes: (`search_id`, `generation`, `user_id`, `id`) for grouped paging; (`case_id`, `user_id`) for removal of a custodian (FR-065).

**Rules**: rows are a snapshot and are never used to authorise access to an item (FR-045). Deleting the result set deletes its rows and nothing else.

## Review tag definition: `legal_hold_tags`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `name` | varchar(64) | |
| `builtin` | boolean | *Responsive*, *Privileged*, *Not responsive*, created with the case |

Unique: (`case_id`, `name`).

## Review tag assignment: `legal_hold_item_tags`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `tag_id` | bigint | |
| `item_ref` | varchar(700) | |
| `user_id` | varchar(64) | custodian named in the reference, for FR-065 |
| `set_by`, `set_at` | | |

Unique: (`case_id`, `tag_id`, `item_ref`). Index: (`case_id`, `item_ref`); (`case_id`, `user_id`).

**Rules**: every read and write is filtered by `case_id`, so tags of one case never appear in another (FR-048). Setting a tag requires a successful `ItemAccess::resolve()`.

## Export: `legal_hold_exports`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `name` | varchar(255) | |
| `source_type` | smallint | 0 = result set, 1 = reference list |
| `search_id` | bigint, nullable | for result-set exports |
| `tag_filter` | text (JSON list), nullable | tag IDs |
| `requested_count` | int | ≤ 50,000 for reference lists |
| `item_count` | int | exported |
| `skipped_count` | int | |
| `size` | bigint | |
| `status` | smallint | 0 = queued, 1 = building, 2 = ready, 3 = failed, 4 = cancelled, 5 = expired |
| `failure_reason` | varchar(1000), nullable | |
| `created_by`, `created_at`, `finished_at`, `expires_at` | | `expires_at` = `finished_at` + retention at build time |

Index: (`case_id`, `created_at`); (`status`, `expires_at`).

App data (not in the database): `exports/<caseId>/<exportId>.refs` (requested references), `<exportId>.zip` (archive, only when ready), `<exportId>.report.json` (skipped references with reason).

**State**: `queued → building → ready → expired`, or `→ failed`, or `→ cancelled` when the case closes during the build. Partial archives are deleted on failure and cancellation. Ready exports of a closed case stay downloadable until they expire (FR-064).

## Destination: `legal_hold_destinations`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `type` | smallint | 0 = WebDAV, 1 = S3-compatible, 2 = Relativity |
| `name` | varchar(255) | |
| `endpoint` | varchar(2000) | URL without credentials |
| `options` | text (JSON) | non-secret settings: bucket, region, path style, key prefix |
| `credentials` | text, nullable | encrypted with `ICrypto`; null after the case is closed |
| `on_premises` | boolean | only accepted while the host is on the approved list |
| `created_by`, `created_at`, `updated_at` | | |

Index: `case_id`.

**Rules**: `credentials` is write-only: no entity serialisation, API response or log contains it. An update that changes `endpoint` or `type` must include credentials (FR-057). The endpoint guard (R11) runs on save, test and delivery.

## Approved on-premises host (app config, no table)

`legal_hold` / `onprem_hosts`: JSON list of `host` or `host:port`, lower-cased, exact match. Written only by instance administrators; every change is audited (FR-059, FR-069).

## Delivery: `legal_hold_deliveries`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `export_id` | bigint | |
| `destination_id` | bigint | |
| `status` | smallint | 0 = queued, 1 = in progress, 2 = delivered, 3 = retrying, 4 = failed, 5 = cancelled |
| `attempts` | int | |
| `first_attempt_at`, `last_attempt_at`, `next_attempt_at` | bigint, nullable | |
| `last_status_code` | int, nullable | |
| `last_response` | text, nullable | at most 4 KB, secrets replaced, plain text |
| `started_by`, `created_at` | | |

Index: (`export_id`); (`case_id`, `status`).

**State**: `queued → in progress → delivered`, or `→ retrying → in progress …` until 24 hours after `first_attempt_at`, then `failed`; `cancelled` when the case is closed. A failed delivery can be started again, which creates a new row.

## Case log entry: `legal_hold_log`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `actor_id` | varchar(64), nullable | null for system actions (jobs) |
| `action` | varchar(64) | one of the action names of FR-067, for example `custodian_added`, `item_opened`, `item_refused` |
| `subject_type` | varchar(32) | `case`, `member`, `custodian`, `search`, `item`, `tag`, `export`, `destination`, `delivery` |
| `subject` | varchar(700) | user ID, item reference, or object ID and name |
| `details` | text (JSON), nullable | never contains credentials or response bodies |
| `created_at` | bigint | |

Index: (`case_id`, `id`).

**Rules**: insert-only. The only deletion is with the closed case (FR-068).

## App configuration (`IAppConfig`, app `legal_hold`)

| Key | Default | Who may change |
|---|---|---|
| `default_hold_type` | `notified` | administrators and the delegated group |
| `notice_template` | built-in text | administrators and the delegated group |
| `reminder_unacknowledged_days` | 14 | administrators and the delegated group |
| `reminder_acknowledged_days` | 90 | administrators and the delegated group |
| `export_retention_days` | 30 | administrators and the delegated group |
| `onprem_hosts` | `[]` | instance administrators only |

Values apply to cases, notices and exports created after the change (US9 scenario 3).

## Files outside the database

| Location | Content | Reachable by |
|---|---|---|
| `<home of account>/files_legalhold/` | preserved copies, laid out as `<yyyy>/<mm>/<row id>/<original name>` | the item viewer and export job, after `ItemAccess` |
| app data `legal_hold/exports/<caseId>/` | archives, request lists, reports | the export download endpoint, after `CaseAccess` |

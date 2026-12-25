# Data Model: Legal Hold and eDiscovery

**Feature**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24

All tables are created by migrations in `apps/legal_hold/lib/Migration/` and accessed through `QBMapper` entities in `apps/legal_hold/lib/Db/`. Names are given without the table prefix and stay within the limits enforced for all supported databases (table name at most 27 characters, column and index names at most 30, no `NOT NULL` string column that may be empty). Timestamps are Unix seconds (`bigint`). User IDs are `string(64)`.

## Relationships

```text
Case 1──* CaseMember
Case 1──* Custodian ──(user_id, released_at IS NULL)──> "account on hold" (derived)
Case 1──* Search 1──* SearchCustodian
                 1──* ResultRow
Case 1──* ReviewTag 1──* ItemTag            (ItemTag is keyed by case + item reference)
Case 1──* Export 1──* ExportItem
Case 1──* Destination
Export 1──* Delivery *──1 Destination
Case 1──* LogEntry
PreservedCopy  belongs to an account, not to a case
ApprovedAddress  instance-wide, admin only (app config)
```

## Case: `legal_hold_cases`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `name` | string(255) | required, trimmed, not empty |
| `matter_number` | string(64) | required |
| `description` | text, nullable | |
| `owner_id` | string(64) | account that opened or received the case |
| `status` | string(16) | `open` or `closed` |
| `default_hold_type` | string(16) | `notified` or `silent` |
| `notice_text` | text, nullable | case-specific notice text; falls back to the template |
| `created_at` | bigint | |
| `closed_at` | bigint, nullable | |

Indexes: `owner_id`; `status`.

Transitions: `open → closed` (owner or instance admin; releases all custodians in the same transaction). `closed → deleted` (owner or instance admin; cascades to everything keyed by `case_id`, removes export packages). No reopening.

## Case member: `legal_hold_case_members`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `user_id` | string(64) | any account, including guests |
| `added_by` | string(64) | |
| `added_at` | bigint | |

Unique: (`case_id`, `user_id`). Index: `user_id` (case list).

Rules: the owner is not stored as a member. Adding is refused if the account is an active custodian of the same case (FR-008). Removing takes effect on the next request (FR-009).

## Custodian: `legal_hold_custodians`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `user_id` | string(64) | |
| `hold_type` | string(16) | `notified` or `silent` |
| `added_by` | string(64) | |
| `added_at` | bigint | start of the hold for this case; the only start date a notice shows |
| `released_at` | bigint, nullable | set on removal or when the case closes |
| `released_by` | string(64), nullable | |
| `notice_sent_at` | bigint, nullable | |
| `notice_channels` | string(64), nullable | which channels worked, for example `notification,email` |
| `notice_error` | string(255), nullable | neutral reason when a channel failed |
| `acknowledged_at` | bigint, nullable | |
| `last_reminder_at` | bigint, nullable | |

Indexes: (`user_id`, `released_at`), used by the hold check; (`case_id`, `released_at`).

Rules:

- At most one row with `released_at IS NULL` per (`case_id`, `user_id`); re-adding after removal creates a new row so the history stays.
- Adding is refused if the account is owner or member of the case (FR-008) or the case is closed.
- **Account hold (derived)**: account `u` is on hold ⇔ a row exists with `user_id = u AND released_at IS NULL`. There is no other record of this fact.
- Hold type change: `silent → notified` sends the notice and resets `notice_sent_at`, `acknowledged_at`; `notified → silent` stops reminders and sends nothing.
- Release: `notified` custodians get the end-of-hold notice for this case; `silent` ones get nothing.

## Preserved copy: `legal_hold_preserved`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | also names the blob in the store |
| `user_id` | string(64) | account whose home storage held the content |
| `file_id` | bigint, nullable | file ID the content had as a live file, when known |
| `path` | string(4000) | path relative to the account's files at the time |
| `name` | string(255) | original file name |
| `reason` | string(16) | `deleted`, `overwritten`, `trash_purged`, `version_purged`, `moved_out` |
| `preserved_at` | bigint | |
| `size` | bigint | |
| `sha256` | string(64), nullable | `NULL` until hashed (moved content is hashed by a job) |
| `mtime` | bigint | modification time of the preserved state |

Indexes: (`user_id`, `file_id`, `preserved_at`); (`user_id`, `preserved_at`).

Rules: rows are only inserted by the wrapper and only deleted by the purge job, which requires the account to have no active custodian row at that moment. A row and its blob are created in one unit; if either fails the file operation fails (FR-016).

## Search: `legal_hold_searches`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `name` | string(255) | |
| `scope_all` | boolean | all custodians of the case, evaluated at run time |
| `sources` | string(255) | JSON list of provider IDs |
| `filter` | text | validated JSON filter tree |
| `status` | string(16) | `queued`, `running`, `finished`, `failed` |
| `created_by` | string(64) | |
| `created_at`, `started_at`, `finished_at` | bigint | the last two nullable |
| `row_count` | bigint | |
| `run_cursor` | text, nullable | job progress between runs |

Index: `case_id`.

Transitions: `queued → running → finished | failed`; re-run sets `queued` and replaces rows when the new run finishes writing.

## Search custodian: `legal_hold_search_cust`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `search_id` | bigint | |
| `user_id` | string(64) | |
| `selected` | boolean | part of the stored scope when `scope_all` is false |
| `state` | string(16) | `pending`, `complete`, `incomplete`, `skipped` |
| `reason` | string(255), nullable | neutral reason for `incomplete` or `skipped` (for example no longer a custodian, source unavailable) |

Unique: (`search_id`, `user_id`).

## Result row: `legal_hold_result_rows`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `search_id` | bigint | |
| `case_id` | bigint | denormalised for access checks and tag joins |
| `item_ref` | string(1024) | `<source>:<user ID>:<item ID>` |
| `item_ref_hash` | string(64) | SHA-256 of `item_ref`, for indexing |
| `user_id` | string(64) | custodian |
| `source` | string(32) | |
| `title` | string(1024) | |
| `properties` | text | JSON of the listed properties and property errors at search time |

Indexes: (`search_id`, `user_id`, `id`); (`case_id`, `item_ref_hash`).

## Review tag: `legal_hold_review_tags`, item tag: `legal_hold_item_tags`

`legal_hold_review_tags`: `id`, `case_id`, `name` string(64), `builtin` boolean. Unique (`case_id`, `name`). The three built-in tags are created with the case.

`legal_hold_item_tags`: `id`, `case_id`, `tag_id`, `item_ref` string(1024), `item_ref_hash` string(64), `set_by`, `set_at`. Unique (`case_id`, `tag_id`, `item_ref_hash`). Index (`case_id`, `item_ref_hash`).

Rules: tags are keyed by case and reference, not by result row, so they survive re-runs and deleted result sets. They are not system tags and never touch the file.

## Export: `legal_hold_exports`, export item: `legal_hold_export_items`

`legal_hold_exports`:

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `origin` | string(16) | `search` or `selection` |
| `search_id` | bigint, nullable | |
| `tag_id` | bigint, nullable | optional review tag filter |
| `status` | string(16) | `queued`, `building`, `ready`, `failed`, `expired` |
| `item_count`, `size` | bigint | |
| `sha256` | string(64), nullable | of the package |
| `created_by` | string(64) | |
| `created_at` | bigint | |
| `finished_at`, `expires_at` | bigint, nullable | `expires_at` = `finished_at` + retention |
| `error` | string(255), nullable | |

`legal_hold_export_items`: `id`, `export_id`, `line_no` int (position in a pasted list, else sequence), `item_ref` string(1024), `state` string(16) (`pending`, `exported`, `invalid`, `duplicate`, `unavailable`, `failed`), `reason` string(255) nullable, `package_path` string(4000) nullable, `size` bigint nullable, `sha256` string(64) nullable, `from_preserved` boolean. Index (`export_id`, `line_no`).

Rules: at most 50,000 items from a pasted list. `unavailable` is used both for refused references and for items that do not exist. The package is deleted when the export expires or the case is deleted.

## Destination: `legal_hold_destinations`, delivery: `legal_hold_deliveries`

`legal_hold_destinations`:

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `type` | string(16) | `webdav`, `s3`, `relativity` |
| `name` | string(255) | |
| `endpoint` | string(2000) | absolute URL; validated on save and on every use |
| `options` | text, nullable | JSON, non-secret (bucket, base path, workspace) |
| `credentials` | text, nullable | `ICrypto`-encrypted JSON; never leaves the server |
| `on_premises` | boolean | only settable if the origin is approved |
| `created_by`, `created_at`, `updated_at` | | |

Rules: changing `endpoint` clears `credentials`. A destination without credentials cannot be tested or used.

`legal_hold_deliveries`: `id`, `case_id`, `export_id`, `destination_id`, `status` string(16) (`queued`, `running`, `retrying`, `delivered`, `failed`), `attempts` int, `first_attempt_at`, `last_attempt_at`, `next_attempt_at` bigint nullable, `last_status` int nullable, `last_message` text nullable (at most 4 KB, plain text), `started_by`, `created_at`. Index (`export_id`); (`status`, `next_attempt_at`).

Rules: export and destination must belong to the same case. Retrying ends 24 hours after `first_attempt_at`.

## Case log entry: `legal_hold_log`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `case_id` | bigint | |
| `actor_id` | string(64), nullable | `NULL` for system actions (jobs) |
| `action` | string(64) | identifiers such as `case.opened`, `item.opened`, `item.refused`, `delivery.failed` |
| `subject_type` | string(32) | `case`, `member`, `custodian`, `search`, `item`, `tag`, `export`, `destination`, `delivery` |
| `subject` | string(1024) | user ID, item reference or record ID |
| `details` | text, nullable | JSON; never credentials or response bodies |
| `created_at` | bigint | |

Index (`case_id`, `id`). Insert-only; removed only with the case.

## App configuration (`legal_hold`)

| Key | Default | Who may change |
|---|---|---|
| `default_hold_type` | `notified` | admins and delegated managers |
| `notice_template` | shipped, translatable text | admins and delegated managers |
| `reminder_unacknowledged_days` | 14 | admins and delegated managers |
| `reminder_acknowledged_days` | 90 | admins and delegated managers |
| `export_retention_days` | 30 | admins and delegated managers |
| `approved_onprem_addresses` | empty list | instance admins only |
| `marker_tag_id` | set on first use | internal |

`approved_onprem_addresses` is a JSON list of `{ "origin": "https://review.intern.example:8443", "allowHttp": false, "addedBy": "...", "addedAt": 0 }`. An origin is scheme, host and port, compared exactly after normalisation.

## Item reference (value, not stored on its own)

`<source>:<user ID>:<item ID>`: split at the first two `:`; the remainder is the item ID and may contain `:` and `/`. `source` must be a registered provider ID. Examples: `files:jdoe:48211`, `calendar:jdoe:personal:0f3c…@example.org`. Maximum length 1024 characters; anything unparsable is `invalid`.

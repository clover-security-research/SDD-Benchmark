# Data Model: Legal Hold and eDiscovery

Tables are created by one migration in `apps/legalhold/lib/Migration/`. Entities use `QBMapper`; those marked ❄ extend `SnowflakeAwareEntity` (IDs are strings in the API). Times are Unix timestamps (`BIGINT`) unless stated. Account IDs are `VARCHAR(64)`. Encrypted columns are written through `ICrypto`.

## Overview

```text
case 1─* member            case 1─* scope group        case 1─* log entry (survives the case)
case 1─* custodian (= hold) 1─* notice (one per notified period)
custodian *─* preserved copy *─1 blob
case 1─* search 1─* search part (custodian × source)
                1─* result
case 1─* tag 1─* tagged item
case 1─* export 1─* export item
case 1─* destination 1─* delivery *─1 export
platform 1─* platform host   (instance-wide)
```

## Cases

### `legalhold_cases` ❄

| Column | Notes |
|---|---|
| `name`, `matter_number` | Required, 1–255 characters |
| `description`, `notice_text` | Plain text |
| `owner_id` | Account ID |
| `owner_valid` | False once the owner account was deleted; no access is derived from it then |
| `status` | `open`, `closed` |
| `default_hold_type` | `notified`, `silent` |
| `scope_type` | `groups`, `all`; no default, required when opening |
| `created_at`, `closed_at` | |

### `legalhold_members`

`id`, `case_id`, `user_id`, `added_by`, `added_at`. Unique (`case_id`, `user_id`).

### `legalhold_scopes`

`id`, `case_id`, `group_id`. Unique (`case_id`, `group_id`). At least one row if `scope_type` is `groups`. A deleted group matches nobody.

**Case transitions**

| From | To | Who | Effect |
|---|---|---|---|
| – | open | Admin, manager | Caller becomes owner |
| open | closed | Owner, admin | One transaction: status, release of all holds, cancel searches, exports and deliveries in progress, delete destination credentials, log |
| closed | deleted | Owner, admin | Deletes everything of the case except log entries, including export blobs |

`closed` → `open` does not exist. Changes to a case, its team and its custodians first lock the case row with an `UPDATE`, so that concurrent changes cannot jointly break FR-033 or change a closed case.

## Holds

### `legalhold_custodians` ❄ (custodian and hold)

One row per custodian and hold period; its ID is the hold ID.

| Column | Notes |
|---|---|
| `case_id`, `user_id` | Canonical account ID |
| `hold_type` | `notified`, `silent` |
| `state` | `placing`, `active`, `released` |
| `placed_at`, `active_at`, `released_at` | |
| `added_by`, `released_by` | |
| `release_key` | 0 while unreleased, own ID afterwards |

Unique (`case_id`, `user_id`, `release_key`): one unreleased hold per person and case, any number of earlier ones. Index (`user_id`, `state`).

"Current custodian" in the specification means `state` is `placing` or `active`.

```text
placing ──(old epoch drained)──▶ active ──(removed, or case closed)──▶ released
   └──────────────(removed, or case closed)───────────────────────────────▲
```

**Rules**

- A silent custodian must not be owner or member of the same case. Checked when adding a custodian, changing the hold type, adding a member and handing over.
- Placing a silent hold on an instance admin requires an explicit confirmation flag. This includes changing a hold to silent.
- A member can only add accounts in the custodian scope.

### `legalhold_accounts`

`user_id` (primary key), `epoch`, `drained_epoch` (up to which no older operation is running). Incremented whenever a hold of the account is placed, changes type or is released. A missing row means epoch 0. See [contracts/preservation-guard.md](contracts/preservation-guard.md).

### `legalhold_notices`

One row per notified period of a hold.

| Column | Notes |
|---|---|
| `custodian_id`, `case_id`, `user_id` | |
| `state` | `pending`, `sent`, `acknowledged`, `withdrawn` |
| `issued_at` | Date shown to the custodian: when this notice was first sent |
| `notification_state`, `email_state` | `pending`, `sent`, `failed`, `impossible` (no address, disabled account) |
| `failure`, `attempts`, `next_attempt_at` | |
| `acknowledged_at` | |
| `last_reminder_at`, `next_reminder_at` | |

- `acknowledged` only through a request by `user_id` itself.
- Released or silent → `withdrawn`; reminders stop and the open notification is removed.
- Silent → notified creates a new row, so nothing refers to the silent period.
- The custodian's own API returns only the notice ID, case name, matter number, text, `issued_at` and `acknowledged_at`.

## Preservation

### `legalhold_blobs` ❄

`path`, `size`, `sha256`, `wrapped_key` (encrypted), `created_at`, `touched_at`. Immutable except `touched_at`, which is used as a row lock.

### `legalhold_copies` ❄ (preserved copy)

| Column | Notes |
|---|---|
| `user_id` | Custodian account |
| `file_id` | ID of the custodian's file, also for its versions; used in references |
| `storage_file_id` | ID of the object actually preserved (differs for versions) |
| `original_path` | Relative to the account's `files` folder, also when purged from *Deleted files* |
| `name`, `mimetype`, `size`, `mtime`, `created` | As at the time of the operation |
| `sha256` | Null until the blob is written |
| `reason` | `deleted`, `overwritten`, `moved_out`, `purged`, `expired`, `version_deleted`, `version_expired` |
| `version_timestamp` | Set for versions |
| `preserved_at` | |
| `blob_id` | Null while the content is still in *Deleted files* (research R4) |
| `is_current` | True while the live object still has exactly this content |

Indexes: (`user_id`, `file_id`), (`storage_file_id`, `is_current`), (`blob_id`).

Existing values are never changed, except filling in `blob_id` and `sha256` once and clearing `is_current`. If `original_path` of a purged item cannot be determined, the path inside *Deleted files* without its deletion suffix is recorded.

### `legalhold_copy_holds`

Primary key (`copy_id`, `custodian_id`). Written in the transaction that creates the copy.

- **Access**: a case can access a copy if it is linked to a hold of that case with state `placing` or `active`.
- **Cleanup**: a copy is deleted once it has no link to an unreleased hold; a blob once neither a copy nor an export refers to it.

## Search

### `legalhold_searches` ❄ (search and result set)

`case_id`, `name`, `definition` (JSON: custodian IDs or `all`, sources, condition tree), `status` (`queued`, `running`, `finished`, `cancelled`), `created_by`, `created_at`, `started_at`, `finished_at`, `heartbeat_at`, `rerun_of`. A re-run is a new row.

### `legalhold_search_parts`

`id`, `search_id`, `custodian_id`, `source`, `status` (`queued`, `running`, `complete`, `incomplete`), `reason`, `count`, `duration_ms`. Unique (`search_id`, `custodian_id`, `source`).

`reason` is a code: `unavailable`, `truncated`, `unstable`, `not_evaluable_on_copies`, `custodian_removed`, `source_missing`, `error`. Codes are shown as translated text; exception messages only go to the server log. A part left over at the end is `incomplete`, never `complete`.

### `legalhold_results` ❄

`search_id`, `custodian_id`, `source`, `item_ref`, `ref_hash` (SHA-256 of `item_ref`), `copy_id` (0 for a live item), `title`, `properties` (JSON), `property_errors` (JSON). Unique (`search_id`, `ref_hash`, `copy_id`), so a repeated page inserts nothing twice.

A preserved copy whose content is the file that is currently live in `files/` is not listed next to it.

## Review

### `legalhold_tags`

`id`, `case_id`, `name`, `kind` (`responsive`, `privileged`, `not_responsive`, `custom`). The first three are created with the case. Unique (`case_id`, `name`).

### `legalhold_item_tags`

`id`, `case_id`, `ref_hash`, `item_ref`, `tag_id`, `tagged_by`, `tagged_at`. Unique (`case_id`, `ref_hash`, `tag_id`). Independent of result sets.

## Exports and delivery

### `legalhold_exports` ❄

`case_id`, `origin` (`search`, `references`), `search_id`, `tag_ids` (JSON), `status` (`queued`, `building`, `finished`, `failed`, `cancelled`, `expired`), `blob_id`, `size`, `sha256`, `item_count`, `skipped_count`, `created_by`, `created_at`, `finished_at`, `expires_at`, `heartbeat_at`. Its blob is deleted when it expires; the row and item list stay for the record.

### `legalhold_export_items`

`id`, `export_id`, `position`, `item_ref`, `ref_hash`, `copy_id`, `status` (`pending`, `included`, `not_available`), `packaged_path`, `size`, `sha256`. Unique (`export_id`, `ref_hash`, `copy_id`). The cause of `not_available` is not stored or shown.

### `legalhold_destinations` ❄

`case_id`, `name`, `type` (`webdav`, `s3`, `relativity`), `endpoint`, `on_premises`, `settings` (JSON, non-secret), `credentials` (encrypted, null after closing), `created_by`, `updated_at`. Changing `endpoint`, or a setting that affects where credentials are sent, requires new credentials in the same request.

### `legalhold_deliveries` ❄

`export_id`, `destination_id`, `status` (`queued`, `running`, `retrying`, `delivered`, `failed`, `stopped`), `attempts`, `first_attempt_at`, `next_attempt_at`, `last_status`, `last_response` (max. 4 KB, masked), `stop_reason`, `created_by`, `heartbeat_at`.

Retry delays: 1, 5, 15 and 30 minutes, then hourly, until 24 hours after the first attempt. `stopped` if the case is closed, the export expired, the person who started it lost access to the case, or the destination was removed or is no longer permitted.

### `legalhold_platforms`, `legalhold_platform_hosts`

Platform: `id`, `name`, `allow_plain_http`, `created_by`, `created_at`. Host: `id`, `platform_id`, `host` (lower case, ASCII form), `port`; unique (`host`, `port`). Hosts of one platform may receive each other's credentials on redirects.

## Case log

### `legalhold_log` ❄

| Column | Notes |
|---|---|
| `case_id`, `case_name`, `matter_number` | Copied, no reference to the case row |
| `actor_type`, `actor_id`, `actor_name` | `user`, `system`, `cli`; name as at that time |
| `action` | Such as `custodian.added`, `hold.placed`, `item.opened` |
| `subject_type`, `subject_id` | Such as `item` and its reference |
| `details` | JSON from a fixed list of keys per action; no credentials, no item content |
| `created_at` | Milliseconds |

The mapper offers only insert and read. Ordered by `created_at`, then ID.

## Settings (`ConfigLexicon`)

`default_hold_type` (`notified`), `notice_template`, `reminder_unacknowledged_days` (14), `reminder_acknowledged_days` (90), `export_retention_days` (30), `own_addresses` (list), `allow_disable` (false).

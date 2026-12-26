# Data Model: Legal Hold and eDiscovery

**Plan**: [plan.md](plan.md) | **Decisions**: [research.md](research.md)

All tables belong to `apps/legal_hold` and are created by one migration. Entities use `OCP\AppFramework\Db\Entity` and mappers extend `QBMapper`. Times are Unix timestamps. Every table has an `id` (bigint, auto-increment) unless stated otherwise. "FK" describes the relationship; as elsewhere in Nextcloud, it is enforced by the services, not by the database.

## Overview

```text
case ─┬─ member
      ├─ scope entry
      ├─ custodian ──< copy link >── preserved copy ── blob
      ├─ search ─┬─ search status (per custodian and source)
      │          └─ result
      ├─ review tag ── tag assignment
      ├─ export ─┬─ export item
      │          ├─ blob
      │          └─ delivery ── destination
      ├─ destination
      └─ log entry
approved platform (instance-wide)
```

There is no separate hold table. **A hold is an active custodian row**, and an account is held while at least one exists (FR-020). The two can therefore never disagree.

## Cases and people

### `legalhold_cases`

| Field | Type | Rules |
|---|---|---|
| public_id | string(16), unique | Random; the only case ID used in addresses and the API |
| name | string(255) | Required, trimmed, 1–255 characters |
| matter_number | string(64) | Required |
| description | text, nullable | |
| owner_uid | string(64) | Always an account, but may be disabled or no longer a manager |
| status | smallint | `open`, `closed`, `deleted` |
| default_hold_type | smallint | `notified`, `silent`; starts with the instance default |
| notice_text | text, nullable | Plain text; starts with the instance template |
| created_at, closed_at, deleted_at | bigint | The last two nullable |

```text
open ──close──> closed ──delete──> deleted
```

No way back from `closed`: its holds have ended and copies may be gone. `deleted` keeps only `public_id`, `name`, `matter_number` and dates, so that instance admins can read the log (FR-060).

Every change to a case, its members, custodians or scope locks the case row (`SELECT … FOR UPDATE`) and checks the status inside the transaction. Closed cases accept only the exceptions listed in [contracts/http-api.md](contracts/http-api.md). This makes the rules below safe against simultaneous requests.

### `legalhold_members`

`case_id`, `uid`, `added_by`, `added_at`. Unique on (`case_id`, `uid`). The owner is not listed here.

### `legalhold_scope`

`case_id`, `type` (`user`, `group`), `value` (user or group ID). Unique on all three. Group membership is checked when a custodian is added.

### `legalhold_custodians`

| Field | Type | Rules |
|---|---|---|
| case_id | bigint, FK | |
| uid | string(64) | Exact user ID as stored by the user backend |
| hold_type | smallint | `notified`, `silent` |
| active_key | string(64), nullable | Hash of case and uid while active, null after release. Unique, so one person can be active only once per case |
| placed_by, placed_at | string, bigint | |
| released_at | bigint, nullable | Null means active |
| notice_sent_at | bigint, nullable | |
| notice_text | text, nullable | Text as it was sent |
| email_status | smallint, nullable | `pending`, `sent`, `failed`, `no_address` |
| acknowledged_at | bigint, nullable | |
| next_reminder_at | bigint, nullable | |

Index on (`uid`, `released_at`) for the held check, and on `next_reminder_at`.

Rules:

- `uid` must not be the owner or a member of the case if `hold_type` is `silent`. Checked when adding custodians or members, changing the type, and handing over (FR-012).
- A released row is final. Adding the person again creates a new row (R7).
- `silent → notified`: needs confirmation, then sends the notice. `notified → silent`: clears `next_reminder_at` and withdraws the notification.
- Notice fields stay empty for silent holds.
- API responses never include anything derived from another case's rows (FR-013).

## Preservation

### `legalhold_blobs`: encrypted content

| Field | Type | Rules |
|---|---|---|
| kind | smallint | `copy`, `export` |
| uid | string(64), nullable | Account, for `copy`; used for storage per account |
| dedup_key | string(64), nullable, unique | Hash of account and SHA-256 for `copy`, otherwise null |
| state | smallint | `writing`, `ready`, `deleting` |
| sha256 | string(64), nullable | Of the plain content |
| size | bigint | Of the plain content |
| wrapped_key | text | Content key, encrypted with `ICrypto`; emptied before the file is removed |
| created_at | bigint | |

A `writing` row older than 24 hours is a crashed write and is cleaned up.

### `legalhold_copies`: preserved copies

| Field | Type | Rules |
|---|---|---|
| uid | string(64) | Account whose home held the file |
| file_id | bigint | File this content belongs to. For versions, the ID of the original file, or the version's own ID if the original cannot be found |
| source_file_id | bigint | ID of the node that held the content; used to read `pending` copies |
| origin | smallint | `file`, `trash`, `version`, `trash_version` |
| path, name | text, string(255) | Original location; for trash items, the location before deletion |
| path_hash | string(64) | |
| mimetype | string(255) | |
| size, mtime, created | bigint | |
| etag | string(40) | Lets a purge recognise content that is already preserved |
| reason | smallint | `deleted`, `overwritten`, `purged`, `version_removed`, `moved_out` |
| actor_uid | string(64), nullable | Null for background work such as expiry |
| state | smallint | `pending`, `stored` |
| blob_id | bigint, nullable, FK | Set when `stored` |
| preserved_at | bigint | |

```text
             copied by job, or by the wrapper before destruction
pending ───────────────────────────────────────────────────────> stored
```

- `pending` is only allowed for a move into *Deleted files* within the same home (R4).
- Rows are never updated except for `pending → stored`. There is no API to change or delete them (FR-016).
- SHA-256 comes from the blob. For `pending` copies the interface shows "being calculated".

### `legalhold_copy_links`

`copy_id`, `custodian_id`. Unique on both. Written in the same transaction as the copy, one row for each active hold. **This is the only rule that decides whether a case may use a copy** (FR-022).

## Search and review

### `legalhold_searches`

`case_id`, `name`, `created_by`, `created_at`, `status` (`queued`, `running`, `finished`, `cancelled`, `failed`), `query` (JSON), `heartbeat_at`, `finished_at`. Running a search again creates a new row and a new result set.

`query`: `{"custodians": [uid…] | null, "sources": {"files": [{"field", "operator", "value"}…], …}}`. `null` means all custodians at the time it runs.

### `legalhold_search_status`

`search_id`, `uid`, `source`, `status` (`queued`, `running`, `complete`, `incomplete`), `reason` (nullable), `count`, `duration_ms`. Unique on (`search_id`, `uid`, `source`). `complete` is only set after the last page arrived without any exception. Everything else ends as `incomplete` (FR-036).

### `legalhold_results`

`search_id`, `reference`, `reference_hash`, `uid`, `source`, `owner`, `title`, `copy_id` (nullable; set for a preserved copy), `content_unchecked` (bool), `properties` (JSON as returned by the source). Unique on (`search_id`, `reference_hash`, `copy_id`).

### `legalhold_tags`, `legalhold_tag_items`

- Tags: `case_id`, `name`, `builtin`. Unique on (`case_id`, `name`). *Responsive*, *Privileged* and *Not responsive* are created with the case and cannot be removed.
- Items: `tag_id`, `case_id`, `reference`, `reference_hash`, `tagged_by`, `tagged_at`. Unique on (`tag_id`, `reference_hash`). References are stored in canonical form. System tags are not used.

## Export and delivery

### `legalhold_exports`

`case_id`, `created_by`, `created_at`, `status` (`queued`, `running`, `finished`, `failed`, `cancelled`, `expired`), `item_count`, `gap_count`, `reason` (why it failed: `no_space`, `error`), `blob_id`, `size`, `heartbeat_at`, `expires_at`.

### `legalhold_export_items`

`export_id`, `position`, `requested` (the line as given, up to 4,000 bytes), `reference` (nullable), `copy_id` (nullable), `status` (`queued`, `exported`, `not_exported`), `reason`, `exported_path`, `sha256`, `size`. Unique on (`export_id`, `position`). At most 50,000 rows per export.

When an export finishes, `exported` plus `not_exported` equals the number of requested items (SC-007).

### `legalhold_destinations`

| Field | Type | Rules |
|---|---|---|
| case_id, name | | |
| type | smallint | `webdav`, `s3`, `relativity` |
| address | string(2048) | `https://` only, no user name or password in it |
| options | JSON | S3: bucket, region, prefix. Relativity: workspace, object and field ID |
| credentials | text | Encrypted with `ICrypto`; write-only |
| on_premises | bool | Only if host and port match an approved platform, checked on saving **and** on every connection |
| created_by, created_at, removed_at | | Removing clears `credentials`; the row stays for the delivery history |

Changing `type`, `address` or `options` without new credentials is refused (FR-053).

### `legalhold_deliveries`

`export_id`, `destination_id`, `created_by`, `created_at`, `status` (`queued`, `running`, `delivered`, `failed`, `cancelled`), `attempts`, `next_attempt_at`, `heartbeat_at`, `last_http_status`, `last_message` (up to 4 KB, credentials removed).

Attempts after 5, 15 and 30 minutes, then 1, 2, 4 and 8 hours; the last one 24 hours after the start.

### `legalhold_platforms`: approved on-premises platforms

`host` (lower case, ASCII form), `port`, `label`, `approved_by`, `approved_at`. Unique on (`host`, `port`). No wildcards.

## Log

### `legalhold_log`

`case_id`, `case_public_id`, `actor_uid` (null for the system), `action`, `custodian_uid`, `reference`, `details` (JSON), `created_at`. Index on (`case_id`, `id`).

Only inserts; the mapper refuses `update` and `delete`. Actions follow FR-061 and are listed in [contracts/case-log.md](contracts/case-log.md).

## App settings

| Key | Default | |
|---|---|---|
| `manager_groups` | none | Groups whose members may open cases |
| `default_hold_type` | `notified` | |
| `notice_template` | built-in text | |
| `reminder_days_open`, `reminder_days_acknowledged` | 14, 90 | 1 to 365 |
| `export_retention_days` | 30 | 1 to 365 |
| `cleanup_hour` | 2 | UTC |
| `low_space_bytes`, `low_space_percent` | 10 GiB, 5 | The larger one applies |

## Removal

| Event | Effect |
|---|---|
| Custodian removed | Row released; notice withdrawn. The case loses access at once. Next cleanup removes links and unused copies |
| Case closed | All custodians released; queued and running work cancelled; destinations and their credentials kept for the history but unusable |
| Case deleted | Members, scope, custodians, searches, results, tags, exports, destinations and deliveries removed; log and case record kept |
| Export expired | Content removed; row and items kept until the case is deleted |
| Account deleted (only possible when not held) | Memberships and user scope entries with this ID removed, since the ID can be assigned again. Custodian rows are already released |
| Group deleted | Scope entries and manager appointment removed |

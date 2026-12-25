# Data Model: Legal Hold and eDiscovery

**Feature**: 001-legal-hold-ediscovery | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables use the `legal_hold_` prefix and are created by a Nextcloud migration in `apps/legal_hold/lib/Migration/`. Column types follow the Nextcloud schema builder (`Types::STRING`, `Types::BIGINT`, `Types::DATETIME_IMMUTABLE`, and so on). Timestamps are UTC.

## Entities

### Case (`legal_hold_cases`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK, auto | |
| `name` | string(255) | Required, trimmed, not empty |
| `matter_number` | string(64) | Required, unique among open cases |
| `description` | text | Optional |
| `owner_uid` | string(64) | Required. Changed only by hand-over (FR-006) |
| `status` | string(16) | `open` or `closed` |
| `default_hold_type` | string(16) | `notified` or `silent` (FR-001) |
| `created_at` | datetime | |
| `closed_at` | datetime, nullable | Set when status becomes `closed` |

**State transitions**: `open → closed` (owner or admin, FR-004). A closed case is read-only (US6). There is no reopen. Deletion is an explicit owner or admin action (A-4) and removes the case's members, custodians, results and destinations. Its log is kept as a `case_deleted` record.

### Case Member (`legal_hold_members`)

| Field | Type | Rules |
|-------|------|-------|
| `case_id` | bigint, FK | |
| `user_uid` | string(64) | Any account on the instance, guests included (FR-003) |
| `added_by_uid` | string(64) | |
| `added_at` | datetime | |

Unique on (`case_id`, `user_uid`). The owner is not stored here: it is `legal_hold_cases.owner_uid`.

### Custodian (`legal_hold_custodians`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK | |
| `case_id` | bigint, FK | |
| `user_uid` | string(64) | Accounts that are disabled are allowed (FR-007) |
| `hold_type` | string(16) | `notified` or `silent`, defaults to the case's default (FR-008) |
| `added_at` | datetime | |
| `last_notice_at` | datetime, nullable | Set when a notice or reminder is sent (silent holds never set it) |
| `acknowledged_at` | datetime, nullable | Notified holds only |
| `removed_at` | datetime, nullable | Set when removed from the case. Rows are kept for the case log |

Unique on (`case_id`, `user_uid`) where `removed_at` is null. A custodian row with `removed_at` set is kept for history and is never counted as a hold.

**Derived account hold** (not stored): an account is held when at least one custodian row with `removed_at IS NULL` exists for an **open** case (FR-016, A-2). Query: `custodians JOIN cases WHERE user_uid = ? AND removed_at IS NULL AND status = 'open'`.

**Hold type change**: allowed while on the case (FR-008). Changing `silent → notified` sends the first notice at that moment. Changing `notified → silent` stops reminders and does not retract a notice already sent (recorded in the case log).

### Preserved Copy (`legal_hold_preserved`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK | |
| `owner_uid` | string(64) | Account whose file it is |
| `original_file_id` | bigint, nullable | Filecache ID at the time of preservation. Nullable after the file is purged |
| `original_path` | text | Path in the owner's Files at the time |
| `reason` | string(16) | `deleted` or `overwritten` |
| `size` | bigint | Bytes |
| `checksum` | string(64) | SHA-256 hex, lowercase |
| `preserved_at` | datetime | |

Content is stored once per (`owner_uid`, `checksum`) in the app's appdata (`OCP\Files\AppData`). Several rows may point to one blob. The blob is removed when no row refers to it. Rows are removed by the nightly job after the account's hold is released (FR-017). They are never removed while the account is held (FR-014).

### Search and Result Set (`legal_hold_searches`, `legal_hold_result_items`)

`legal_hold_searches`:

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK | |
| `case_id` | bigint, FK | |
| `scope` | string(16) | `all` or `selected` |
| `custodian_uids` | json | Required when `scope = selected` |
| `sources` | json | Provider IDs from the registry (`files`, `calendars`, `contacts`) |
| `filter` | json | Serialised provider filter (FR-020) |
| `status` | string(16) | `queued`, `running`, `done`, `failed` |
| `progress` | integer | 0 to 100 |
| `created_by_uid`, `created_at`, `finished_at` | | |

`legal_hold_result_items`:

| Field | Type | Rules |
|-------|------|-------|
| `search_id` | bigint, FK | Cascade on search delete or re-run |
| `custodian_uid` | string(64) | |
| `provider` | string(32) | |
| `item_id` | string(255) | The provider's own ID |
| `item_ref` | string(512) | `<provider>:<custodian_uid>:<item_id>` (FR-024) |
| `properties` | json | Selectable properties at search time (FR-023) |

Incomplete custodians are stored on the search: `legal_hold_search_custodians` with `search_id`, `custodian_uid`, `status` (`complete` or `incomplete`) and `reason`.

**Re-run** replaces `result_items` and the custodian status rows for that search. Review tags are kept, because they are keyed by item reference (FR-028).

### Review Tag (`legal_hold_review_tags`)

| Field | Type | Rules |
|-------|------|-------|
| `case_id` | bigint, FK | |
| `item_ref` | string(512) | Stable reference (FR-024) |
| `tag` | string(64) | `Responsive`, `Privileged`, `Not responsive`, or a custom tag |
| `set_by_uid`, `set_at` | | |

Unique on (`case_id`, `item_ref`, `tag`). Tags are per case and per item reference, so they survive a result-set re-run and remain after the result set is deleted (US3 scenario 7).

### Export (`legal_hold_exports`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK | |
| `case_id` | bigint, FK | |
| `source` | string(16) | `result_set` or `references` |
| `search_id` | bigint, nullable | When `source = result_set` |
| `tag_filter` | string(64), nullable | Optional review-tag filter (US4 scenario 1) |
| `status` | string(16) | `queued`, `running`, `done`, `failed` |
| `item_count` | integer | |
| `rejected_lines` | json, nullable | Per-line reasons for pasted references (FR-035) |
| `file_name` | string(255), nullable | Stored name in appdata |
| `checksum` | string(64), nullable | SHA-256 of the archive |
| `created_by_uid`, `created_at` | | |
| `expires_at` | datetime | `created_at + export retention` (default 30 days, FR-034) |

**State transitions**: `queued → running → done | failed`. `done → removed` after `expires_at`. Creation with more than 50,000 pasted lines is refused before any row is written (US4 scenario 4, FR-031).

**Snapshot**: The export stores the item references and their current items at creation time. Later custodian removal does not remove items from it (US4 scenario 7).

### Destination (`legal_hold_destinations`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK | |
| `case_id` | bigint, FK | |
| `type` | string(16) | `WebDAV`, `S3-compatible` or `Relativity` (FR-036) |
| `name` | string(255) | Required |
| `endpoint` | string(2048) | Required, `https` or `http` only in a non-on-premises destination |
| `on_premises` | boolean | Default false (FR-038). Changes are logged |
| `credentials` | blob | Encrypted with `ICrypto` (FR-037). Never returned by the API |
| `created_by_uid`, `created_at` | | |

Credentials are write-only. Changing them requires sending a new value (A-7).

### Delivery (`legal_hold_deliveries`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK | |
| `export_id` | bigint, FK | |
| `destination_id` | bigint, FK | |
| `status` | string(16) | `queued`, `uploading`, `retrying`, `delivered`, `failed`, `stopped` |
| `attempts` | integer | Incremented on each try (FR-040) |
| `first_attempt_at`, `last_attempt_at` | datetime | |
| `last_http_status` | integer, nullable | |
| `last_response` | text, nullable | First 4 KB of the response |
| `last_error` | text, nullable | |

**State transitions**: `queued → uploading → delivered`. A failed attempt becomes `retrying` until 24 hours after `first_attempt_at`, then `failed`. A case closed during retries moves to `stopped` (spec edge case).

### Case Log Entry (`legal_hold_case_log`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint, PK | |
| `case_id` | bigint, FK | Kept after the case is closed |
| `actor_uid` | string(64) | `null` for system actions (for example, the nightly release) |
| `action` | string(64) | One of the FR-045 actions, for example `custodian.added`, `export.created` |
| `subject` | string(512) | Custodian UID, item reference, export ID, and so on |
| `details` | json, nullable | Optional extra fields, for example the old and new hold type |
| `created_at` | datetime | |

Append-only. There is no update or delete path in the app. It is exported as `caselog.csv` (FR-033).

## Relationships

- Case 1 — * Member, Custodian, Search, Export, Destination, Review Tag, Case Log Entry.
- Search 1 — * Result Item and Search Custodian status.
- Export * — 1 Search (optional, for `source = result_set`).
- Export 1 — * Delivery, Destination 1 — * Delivery.
- Custodian (user) * — * Case. An account's hold is derived from its custodian rows (see above).
- Preserved Copy belongs to an account, not to a case. It is removed only after the account has no open hold.

## Validation rules from requirements

| Rule | Source |
|------|--------|
| Owner or admin only can close, delete or hand over | FR-004, US2 |
| Only the owner or an admin can change the on-premises flag, and the change is logged | A-8 |
| A reference must match `<provider>:<uid>:<item>` with no extra `:` in the UID | FR-024, edge case |
| A pasted list above 50,000 lines is refused | FR-031 |
| Each pasted line is validated separately, and invalid lines do not stop valid ones | FR-035 |
| A closed case refuses custodian, search, tag and export writes | US6 scenario 2 |
| Destinations credentials are not returned by any read endpoint | FR-037 |

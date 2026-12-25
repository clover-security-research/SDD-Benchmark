# Data Model: Legal Hold and eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables are owned by the `legal_hold` app and created by migrations in `apps/legal_hold/lib/Migration/`. Column names are indicative; the mappers in `lib/Db/` are the final source. Every `case_id` is a foreign key to `legal_hold_cases` with cascade rules noted per table. Account references use the Nextcloud user ID (`uid`) and never the display name or email (spec edge case on renamed custodians).

## Entities

### Case (`legal_hold_cases`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `name` | string(255) | Required, non-empty after trimming |
| `matter_number` | string(128) | Required; shown as "Matter number" |
| `description` | text | Optional |
| `owner_uid` | string(64) | Required; the opener of the case (FR-002) |
| `status` | enum (`open`, `closed`) | Starts `open` (US2 scenario 1) |
| `default_hold_type` | enum (`notified`, `silent`) | Required; defaults to the admin setting |
| `created_at` | datetime | |
| `closed_at` | datetime, nullable | Set when closed; required when status is `closed` |

Relationships: owns members, custodians, result sets, review tags, exports, destinations, deliveries and case log entries. Deleting a case removes all of them, but preserved copies that are still held by another open case are kept (FR-017).

State transitions:

```text
open   --close (owner or admin)-->        closed   (read-only; holds released; log kept)
closed --delete (owner or admin)-->        removed
open   --hand over (owner)-->              open     (owner_uid changes to another eDiscovery manager)
```

Note: the spec Assumptions keep closed cases until an owner or admin deletes them, so deletion is allowed only from `closed`. An `open` case must be closed first, so the close step, which releases holds, is the only route out of `open`. This is a decision, recorded here for review.

### Case member (`legal_hold_members`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `case_id` | FK | |
| `uid` | string(64) | Any instance account, including guests (FR-003) |
| `role` | enum (`owner`, `member`) | Exactly one `owner` per case, held by the `owner_uid` |
| `added_by` | string(64) | |
| `added_at` | datetime | |

Unique: (`case_id`, `uid`). Members can do everything except manage members, close, delete or hand over (FR-004). Removing a member does not change holds (holds belong to custodians, not members).

### Custodian (`legal_hold_custodians`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `case_id` | FK | |
| `uid` | string(64) | Account on the instance; disabled accounts allowed (FR-008) |
| `hold_type` | enum (`notified`, `silent`) | Defaults to the case default; changeable while on the case (FR-009) |
| `added_by` | string(64) | |
| `added_at` | datetime | |
| `removed_at` | datetime, nullable | Set on removal; the row is kept for the case log |

Unique: (`case_id`, `uid`) while `removed_at` is null. Changing the hold type writes a case log entry and, for a change to `notified`, sends the notice (spec US1, FR-010).

### Account hold state (`legal_hold_holds`)

| Field | Type | Rules |
|-------|------|-------|
| `uid` | string(64) PK | One row per held account (spec Key Entities) |
| `held_since` | datetime | Set when the first case holds the account |
| `open_case_count` | int | Number of open cases with a current custodian row for this account; the hold exists while this is above 0 |

Transitions: `not held → held` when `open_case_count` goes from 0 to 1 (places the hold, tags as needed). `held → not held` when it returns to 0 (releases the hold, FR-017). Changes happen in the same transaction as the custodian change, which is also when the case log entry is written. Cached for listeners (research D-4).

### Notice and acknowledgement (`legal_hold_notices`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `case_id` | FK | |
| `custodian_id` | FK to `legal_hold_custodians` | |
| `sent_at` | datetime | Set when the notice is sent |
| `acknowledged_at` | datetime, nullable | |
| `last_reminder_at` | datetime, nullable | Used for the 14-day and 90-day schedule (FR-011) |
| `notice_text` | text | Snapshot of the text sent, so the notice can be proven |

Only exists for `notified` custodians. A silent custodian never has a row here (FR-012, SC-005). Creating the row is the only place a notice is recorded; a test asserts that a silent custodian produces none.

### Preserved copy (`legal_hold_preserved`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `uid` | string(64) | The held account whose data was preserved |
| `file_id` | bigint | The file ID at the time of preservation |
| `path` | string(4096) | Path at the time of preservation |
| `sha256` | string(64) | Checksum of the preserved content; the blob name in `IAppData` |
| `size` | bigint | Bytes |
| `reason` | enum (`deleted`, `overwritten`) | |
| `preserved_at` | datetime | |
| `ref_count` | int | Number of case or account references that need this copy; removed by cleanup at 0 after release |
| `failed_reason` | string, nullable | Set when the copy could not be written (quota, I/O) and the failure was logged (edge case) |

Rules: a copy is only created while the account is held (FR-013, FR-014). Changes made before the hold, and expired trash or versions, are not recovered (spec Assumptions). Content is stored once per SHA-256 in `IAppData`; release removes the row when `ref_count` reaches 0 and the blob when no row references it. The file that carries the copy gets the restricted system tag (FR-018).

### Search and result set (`legal_hold_searches`, `legal_hold_result_sets`)

Search definition (`legal_hold_searches`):

| Field | Type | Rules |
|-------|------|-------|
| `id`, `case_id` | | |
| `scope` | enum (`all`, `selected`) | `selected` names custodian `uid`s, which must be on the case (US3 scenario 5) |
| `scope_uids` | json | Used when `scope` is `selected` |
| `sources` | json | Subset of installed account-scoped providers: `files`, `calendars`, `contacts` (FR-019) |
| `filters` | json | Per-source filter built from its searchable properties, such as modified date range and text |
| `created_by`, `created_at` | | |

Result set (`legal_hold_result_sets`):

| Field | Type | Rules |
|-------|------|-------|
| `id`, `case_id`, `search_id` | | |
| `status` | enum (`queued`, `running`, `complete`, `cancelled`, `failed`) | Set to `cancelled` when the case closes while running (edge case) |
| `started_at`, `completed_at` | datetime | |
| `run_count` | int | Incremented on re-run (US3 scenario 4) |

Re-running replaces result rows with current matches; deleting removes only the search, result set and its rows, never items, holds, tags or exports (FR-023).

Result incompleteness (`legal_hold_result_custodians`): one row per (result set, custodian, source) with `status` (`complete`, `incomplete`), `reason` (`unavailable`, `truncated`, or a short message) and `checked_at` (FR-021).

### Result item (`legal_hold_result_items`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `result_set_id` | FK | Cascade on result set delete |
| `item_ref` | string(512) | `<source>:<uid>:<item ID>` (FR-024) |
| `uid` | string(64) | Custodian |
| `source` | enum (`files`, `calendars`, `contacts`) | |
| `item_id` | string(128) | Source item ID (file ID for Files) |
| `properties` | json | Selectable properties at search time (FR-022) |
| `deleted_at_search` | bool | True when found only in the preserved store |

Unique: (`result_set_id`, `item_ref`). The reference is stable and is the key used for review tags and exports.

### Review tag (`legal_hold_tags`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `case_id` | FK | |
| `item_ref` | string(512) | Scoped to the case (US4 scenario 6) |
| `tag` | string(128) | One of `Responsive`, `Privileged`, `Not responsive`, or a custom tag created by the case team (FR-028) |
| `set_by`, `set_at` | | The latest row wins; every change is also written to the case log |

Current tag for an item is the latest row for (`case_id`, `item_ref`). Conflicting edits at the same moment are resolved by last write (spec edge case).

Custom tags are stored in a case tag list (`legal_hold_case_tags`: `case_id`, `name`, `created_by`) so the case team can share them.

### Export (`legal_hold_exports`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `case_id` | FK | |
| `source_type` | enum (`result_set`, `references`) | |
| `source_ref` | bigint or null | `result_set_id` when from a result set |
| `tag_filter` | string, nullable | Optional review tag filter (FR-030) |
| `reference_list` | text, nullable | Stored list from the paste, after validation; max 50,000 lines (FR-031) |
| `not_found_refs` | json | References that did not resolve, listed in the export (FR-031) |
| `status` | enum (`queued`, `running`, `complete`, `failed`, `cancelled`, `expired`) | |
| `blob_name` | string | Path in `IAppData` |
| `archive_sha256`, `archive_size` | string, bigint | |
| `item_count` | int | |
| `created_by`, `created_at` | | |
| `expires_at` | datetime | `created_at` + 30 days (FR-032) |
| `downloaded_at` | datetime, nullable | |

Rules: a reference list above 50,000 entries is refused before the export is created (US5 scenario 3). Duplicate references are exported once and blank lines are ignored (edge case). An export with no items still produces a valid ZIP with an empty load file and the case log (edge case). An export after `expires_at` is not downloadable and shows `expired` with the expiry time to admins (US5 scenario 5).

### Destination (`legal_hold_destinations`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `case_id` | FK | |
| `type` | enum (`webdav`, `s3`, `relativity`) | FR-035 |
| `name` | string(255) | Required |
| `endpoint` | string(2048) | Required; https or http per admin setting |
| `on_premises` | bool | Default false; setting allowed for members by default (spec Assumptions) |
| `credentials_encrypted` | blob | Encrypted with `ICrypto` (FR-036); never returned by the API |
| `created_by`, `created_at` | | |

Rules: credentials are write-only after save. An endpoint resolving to an internal address is refused unless `on_premises` is true (FR-038). Redirects are checked per hop (FR-040).

### Delivery (`legal_hold_deliveries`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `export_id`, `destination_id` | FK | |
| `status` | enum (`pending`, `retrying`, `delivered`, `failed`) | `failed` after 24 hours (FR-041) |
| `attempts` | int | |
| `first_failed_at` | datetime, nullable | The 24-hour window starts here |
| `next_attempt_at` | datetime, nullable | Used by `DeliveryRetryJob` |
| `last_http_status` | int, nullable | |
| `last_response` | text, max 4 KB | Only the first 4 KB of the platform response (spec US6 test connection, applied to deliveries too) |
| `delivered_at` | datetime, nullable | |

Rules: status and last response are shown on the export (FR-041). The schedule is backoff for 24 hours, then stop.

### Case log entry (`legal_hold_case_log`)

| Field | Type | Rules |
|-------|------|-------|
| `id` | bigint PK | |
| `case_id` | FK | Cascade only when the case is deleted, after export of its log is no longer needed |
| `occurred_at` | datetime | Time of the action |
| `actor_uid` | string(64) | Acting account (a guest is its own account, spec Assumptions) |
| `action` | string(64) | One of the actions listed in FR-042 |
| `subject_type`, `subject_id` | string | Custodian, item reference, export, destination, notice, delivery, etc. |
| `details` | json, nullable | Small structured extras such as old and new hold type |

Append-only: the app exposes no update or delete for entries. Admin audit receives the subset in FR-043 through the existing logger (research D-14).

## Relationships

```text
Case 1 ─── * Member
Case 1 ─── * Custodian ─── 0..1 Notice (notified only)
Custodian * ─── 1 Account hold state (per uid, shared across cases)
Case 1 ─── * Search 1 ─── 0..1 ResultSet 1 ─── * ResultCustodian
ResultSet 1 ─── * ResultItem ─── (item_ref) ─── * Tag (scoped to Case)
Case 1 ─── * Export ─── * Delivery ─── 1 Destination
Preserved copy ─── (uid, file_id) ─── files of a held account
```

## Validation rules from requirements

- **Case opening**: only instance admins and members of the delegated legal section can open cases (FR-002); the opener becomes owner.
- **Access**: every read or write on a case, custodian, result, item, export, destination or log goes through `CaseAccessService` (FR-007).
- **Custodian search**: custodian picker matches display name, email and user ID, and includes disabled accounts (FR-008).
- **Hold type**: `notified` or `silent` only (FR-009).
- **Scope**: `selected` scope names only custodians on the case (US3 scenario 5).
- **Reference lists**: at most 50,000 non-blank entries (FR-031).
- **Destinations**: internal endpoints refused unless `on_premises` (FR-038).
- **Retention**: exports expire after 30 days (FR-032); delivery retries stop after 24 hours (FR-041).

## Expiry and release timing

| Event | Action |
|-------|--------|
| First custodian row for an account in an open case | `legal_hold_holds` row created; held state set; expiry paused for the account |
| Last open case holding the account is closed or the custodian is removed from it | Hold released; restricted tag removed from files; expiry resumes on next run |
| Nightly cleanup | Removes preserved copies with `ref_count` 0 for released accounts (FR-017, SC-004) |
| Export older than 30 days | Status set to `expired`; file removed by `ExpireExportsJob` |
| Case closed while search or export runs | Running work is stopped and marked `cancelled`; logged |

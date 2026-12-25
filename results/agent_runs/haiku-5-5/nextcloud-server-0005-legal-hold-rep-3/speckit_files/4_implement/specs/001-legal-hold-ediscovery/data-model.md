# Data Model: Legal Hold and eDiscovery

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Tables use the `oc_legal_hold_` prefix and are defined in `apps/legal_hold/lib/Migration/`. Column names are shown in snake_case. Entities map to the Key Entities section of the spec.

## Tables

### `legal_hold_cases` (Case)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | Snowflake ID (`SnowflakeAwareEntity`) |
| `name` | varchar(255) | Required (FR-001) |
| `matter_number` | varchar(255) | Required, separate from the name so the wording can change (spec Clarifications) |
| `description` | text | Optional |
| `owner_uid` | varchar(64) | Transferable to another eDiscovery manager (FR-041) |
| `status` | varchar(16) | `open` or `closed` |
| `default_hold_type` | varchar(16) | `notified` or `silent` (FR-001) |
| `created_at` | datetime | |
| `closed_at` | datetime, nullable | Set on close (FR-039) |

Indexes: `(owner_uid)`, `(status)`.

### `legal_hold_case_members` (Case Member)

| Field | Type | Notes |
|---|---|---|
| `case_id` | bigint FK | |
| `uid` | varchar(64) | Any account, guests included (FR-003) |
| `added_by` | varchar(64) | |
| `added_at` | datetime | |

Primary key `(case_id, uid)`. The owner is stored on the case, not here.

### `legal_hold_custodians` (Custodian)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint FK | |
| `uid` | varchar(64) | Local account only |
| `hold_type` | varchar(16) | `notified` or `silent`, defaults to the case default (FR-007) |
| `added_at` | datetime | |
| `removed_at` | datetime, nullable | Set when removed; the row is kept for the log |
| `notified_at` | datetime, nullable | First notice sent |
| `last_notice_at` | datetime, nullable | Last notice or reminder, drives the 14- and 90-day schedule |
| `acknowledged_at` | datetime, nullable | Shown on the case (FR-010) |
| `email_failed_at` | datetime, nullable | Set when the email could not be sent |

Unique `(case_id, uid)` where `removed_at` is null. Index `(uid)`.

**State**: `active` when `removed_at` is null; `removed` otherwise. An active custodian on an open case is what makes an account held.

### `legal_hold_held_accounts` (Held Account)

| Field | Type | Notes |
|---|---|---|
| `uid` | varchar(64) PK | |
| `held_since` | datetime | |

A row exists while at least one active custodian of an open case has this UID. It is maintained in the same transaction as custodian changes and case status changes, and the nightly cleanup reconciles it against `legal_hold_custodians`. Expiry pause and preservation read this table, so a held check is one indexed lookup. The custodian rows remain the source of truth.

### `legal_hold_preserved_copies` (Preserved Copy)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `file_id` | bigint | Filecache ID at preservation time (FR-015) |
| `owner_uid` | varchar(64) | Account that held the file |
| `path` | text | Path inside the owner's home storage |
| `reason` | varchar(16) | `deleted`, `overwritten`, `trash_purged` or `expired` (FR-015) |
| `checksum_sha256` | char(64) | |
| `size` | bigint | |
| `preserved_at` | datetime | |
| `blob_sha256` | char(64) | Key of the content in app data. Shared by copies with identical content |

Indexes: `(owner_uid, file_id)`, `(blob_sha256)`.

**Removal**: The nightly cleanup deletes the rows of an account no longer in `legal_hold_held_accounts` and then deletes any blob with no remaining row (FR-018).

### `legal_hold_searches` (Search definition)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint FK | |
| `name` | varchar(255) | |
| `scope` | text (JSON) | `{ "mode": "all" }` or `{ "mode": "selected", "uids": [...] }` |
| `sources` | text (JSON) | Subset of the installed providers: `files`, `calendars`, `contacts` |
| `filters` | text (JSON) | Filter values keyed by each provider's searchable property names |
| `created_by`, `created_at` | | |

### `legal_hold_result_sets` (Search and Result Set)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `search_id` | bigint FK | |
| `case_id` | bigint FK | Denormalised for access checks |
| `status` | varchar(16) | `queued`, `running`, `complete`, `failed` |
| `run_at` | datetime | Updated on each re-run |

### `legal_hold_result_custodians`

| Field | Type | Notes |
|---|---|---|
| `result_set_id` | bigint FK | |
| `uid` | varchar(64) | |
| `status` | varchar(16) | `complete` or `incomplete` (FR-021) |
| `reason` | varchar(64), nullable | `unavailable`, `results truncated` or `provider error` |

Primary key `(result_set_id, uid)`.

### `legal_hold_result_items` (Result row)

| Field | Type | Notes |
|---|---|---|
| `result_set_id` | bigint FK | |
| `item_ref` | varchar(512) | Item Reference (FR-023) |
| `uid` | varchar(64) | Custodian |
| `provider` | varchar(32) | `files`, `calendars` or `contacts` |
| `properties` | text (JSON) | Selectable properties at search time (FR-022) |

Primary key `(result_set_id, item_ref)`. Re-running a result set replaces its rows in one transaction. Deleting it removes its rows and its custodian rows; it does not affect review tags, which are per case and item.

### `legal_hold_review_tags` (Review Tag definition)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint FK | |
| `name` | varchar(128) | `Responsive`, `Privileged` and `Not responsive` are created for each case; custom tags can be added (FR-028) |
| `is_default` | boolean | |

Unique `(case_id, name)`.

### `legal_hold_item_tags` (Review Tag on an item)

| Field | Type | Notes |
|---|---|---|
| `case_id` | bigint FK | |
| `item_ref` | varchar(512) | Item Reference, so tags survive result set deletion (FR-028) |
| `tag_id` | bigint FK | |
| `set_by`, `set_at` | | |

Primary key `(case_id, item_ref, tag_id)`. Multiple tags per item are allowed. **(decided without review)**

### `legal_hold_exports` (Export)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint FK | |
| `source_type` | varchar(16) | `result_set` or `references` |
| `source_id` | bigint, nullable | Result set ID when `source_type` is `result_set` |
| `tag_filter` | text (JSON) | Review tag IDs, optional |
| `reference_list` | text (JSON) | Pasted or ticked references, at most 50 000 (FR-029) |
| `status` | varchar(16) | `queued`, `running`, `complete`, `failed`, `expired` |
| `not_found` | text (JSON) | References that did not resolve (FR-032) |
| `blob_sha256` | char(64), nullable | The package in app data |
| `created_by`, `created_at` | | |
| `expires_at` | datetime | Created + 30 days, or the configured retention (FR-031, FR-048) |

Creating an export is refused when the case is closed (US7 scenario 3).

### `legal_hold_destinations` (Review-Platform Destination)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint FK | |
| `name` | varchar(255) | |
| `type` | varchar(16) | `webdav`, `s3` or `relativity` (FR-033) |
| `endpoint` | text | |
| `on_premises` | boolean | Default false. Only instance admins change it (FR-035) |
| `credentials` | text | Encrypted with `ICrypto` (FR-034). Never returned by the API |
| `created_by`, `created_at`, `updated_at` | | |

### `legal_hold_deliveries` (Delivery)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `export_id` | bigint FK | |
| `destination_id` | bigint FK | |
| `status` | varchar(16) | `queued`, `retrying`, `delivered`, `failed` |
| `attempts` | int | |
| `next_attempt_at` | datetime, nullable | Backoff schedule, stops after 24 hours (FR-037) |
| `last_http_status` | int, nullable | |
| `last_response` | text | First 4 KB of the last response |
| `updated_at` | datetime | |

### `legal_hold_case_log` (Case Log Entry)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `case_id` | bigint, nullable | Null for entries about the feature itself, such as its settings |
| `actor_uid` | varchar(64) | |
| `action` | varchar(64) | One of the FR-045 actions |
| `subject` | text | Custodian UID, item reference, export ID, etc. |
| `details` | text (JSON), nullable | |
| `occurred_at` | datetime | |

Append-only (FR-047). The repository has `append()` and read methods only.

## Relationships

- Case 1 to many: members, custodians, searches, result sets, review tags, exports, destinations, log entries.
- Search 1 to many result sets. Result set 1 to many result items and result custodians.
- Export many to 1 destination through deliveries.
- Custodian (active) many to 1 held account by UID.
- Preserved copy many to 1 blob (content-addressed).

## Validation rules (from the spec)

- Case name, matter number, owner and default hold type are required. Default hold type is `notified` or `silent` (FR-001).
- A custodian UID must be a local account. Federated accounts are rejected (spec Assumptions).
- Export references: at most 50 000 per export (FR-029, US5 scenario 3).
- `on_premises` may be set only by instance admins (FR-035).
- Credentials are never returned in responses (FR-034).
- Case status transitions: `open` to `closed` only. A closed case is read-only (FR-039). Deletion removes the case's searches, result sets, exports, destinations and tags, and releases its holds (FR-040).

## State transitions

**Custodian**: `added (notified or silent)` to `notified` by changing hold type (sends notice immediately, US2 scenario 5) or to `removed`. Acknowledgement sets `acknowledged_at` once.

**Held account**: `not held` to `held` when its first active custodian row is created on an open case. `held` to `not held` when the last such row is removed or its case is closed or deleted. On release, the next nightly cleanup deletes its preserved copies and removes the "Legal hold" tag (FR-018).

**Export**: `queued` to `running` to `complete` or `failed`. `complete` to `expired` after `expires_at`, when the package blob is removed and the log entry is kept (US5 scenario 5).

**Delivery**: `queued` to `delivered`, or to `retrying` on a temporary failure. `retrying` back to `queued` on each backoff step, then `failed` after 24 hours.

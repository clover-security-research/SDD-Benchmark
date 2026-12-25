# Data Model: Add from Link and Folder Feeds

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Three tables, created by one migration in `apps/files_feeds/lib/Migration/`. Table names follow the `oc_files_feeds_*` prefix. Column types are logical; the migration maps them to Nextcloud's `ISchemaWrapper` types. No table stores a plain-text credential or signing secret.

## Entities (from spec Key Entities)

### Feed (`oc_files_feeds_feeds`)

One recurring or triggered source of one file in one folder.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `name` | string(255) | Display name shown in the Feeds tab |
| `source_url` | text | Saved address. Stored without credentials |
| `network_class` | string(16) | `public` or `internal`; set by the last successful address check (FR-034) |
| `address_checked_at` | datetime | When the address check last passed |
| `file_name` | string(255) | Fixed at creation; changed only by edit (FR-015) |
| `folder_id` | bigint | File id of the folder the feed writes to |
| `file_id` | bigint, nullable | File id of the file the feed maintains; null until the first successful write |
| `creator_uid` | string(64) | Person the feed runs on behalf of; changed by resume, or by account deletion hand-over |
| `owner_uid_at_creation` | string(64) | Folder owner at creation (spec Key Entities) |
| `schedule_type` | string(16) | `hourly`, `daily`, `weekly`, `trigger` |
| `schedule_time` | string(5), nullable | `HH:MM` for daily and weekly, in `default_timezone` |
| `schedule_weekday` | smallint, nullable | 1 (Monday) to 7 (Sunday), for weekly |
| `paused` | boolean | FR-024, FR-047, FR-049 |
| `pause_reason` | string(255), nullable | Shown in the Feeds tab; e.g. "five failed runs", "creator lost access", "creator account disabled", "internal host removed" |
| `auth_type` | string(16) | `none`, `basic`, `bearer` (FR-020) |
| `auth_secret` | text, nullable | `ICrypto` encrypted. Basic: JSON with username and password. Bearer: token. Never returned |
| `signing_secret` | text, nullable | `ICrypto` encrypted. Null means unsigned triggers are accepted (spec Assumptions) |
| `trigger_token` | string(64), nullable, unique | 256-bit random token for the trigger address; set when `schedule_type = trigger` (FR-027) |
| `trigger_window_start` | datetime, nullable | Start of the current one-minute trigger window (D9) |
| `trigger_window_count` | integer, default 0 | Requests in the current window (FR-032) |
| `content_hash` | string(64), nullable | SHA-256 of the content last written by a run; drives "unchanged" (FR-014) |
| `last_run_at` | datetime, nullable | |
| `last_result` | string(32), nullable | `updated`, `unchanged`, `failed`, `skipped_budget` |
| `last_bytes` | bigint, nullable | Size of the last downloaded content; used for the budget estimate (FR-042) |
| `consecutive_failures` | integer, default 0 | Reset by `updated` or `unchanged` (spec Assumptions); pause at 5 (FR-024) |
| `next_run_at` | datetime, nullable | UTC. Null for trigger-only feeds and paused feeds |
| `run_state` | string(16) | `idle`, `queued`, `running` (D4) |
| `pending_run` | boolean | A run was requested while queued or running (D4) |
| `created_at`, `updated_at` | datetime | |

Indexes: unique on `trigger_token`; composite on `(paused, run_state, next_run_at)` for the scheduler sweep; on `creator_uid`; on `folder_id`.

### Run (`oc_files_feeds_runs`)

One attempt to fetch a source. A one-off link (spec Key Entities) is a run with `feed_id` null.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `feed_id` | bigint, nullable | Null for one-off links |
| `folder_id` | bigint | Folder the run writes to |
| `creator_uid` | string(64) | Person whose budget is charged (FR-044); for links, the user who added it |
| `started_by` | string(16) | `schedule`, `run_now`, `trigger`, `link` |
| `caller_ip` | string(45), nullable | Set for `trigger`; written to the audit log (FR-061) |
| `source` | text | Redacted address: scheme, host and path only (D13) |
| `result` | string(16) | `updated`, `unchanged`, `failed`, `skipped_budget` |
| `reason` | string(255), nullable | Failure reason, e.g. "file is locked", "size limit exceeded", "address refused", "connect timeout" |
| `bytes` | bigint, default 0 | Bytes actually downloaded (FR-044) |
| `started_at`, `finished_at` | datetime | |

Indexes: `(feed_id, started_at)`; `(started_at)` for the 30-day cleanup.

### Transfer Usage (`oc_files_feeds_usage`)

Bytes a user downloaded through links and feeds on a given day (FR-041).

| Column | Type | Notes |
|---|---|---|
| `user_id` | string(64) | |
| `day` | date | In `default_timezone` |
| `bytes` | bigint, default 0 | |

Primary key `(user_id, day)`. Increments are atomic, so the row is created if missing and then updated (D4 pattern, not a read-modify-write). Rows older than seven days are deleted by `CleanupJob` (FR-045).

### Internal Hosts List and limits (administrator settings)

Stored in `IAppConfig` for the app, not in a table.

| Key | Type | Default | Allowed range | Requirement |
|---|---|---|---|---|
| `link_enabled` | bool | `true` | | FR-052 |
| `feeds_enabled` | bool | `true` | | FR-053 |
| `internal_hosts` | string (one entry per line) | empty | exact names or domain suffixes | FR-054, FR-036 |
| `max_file_size` | int (bytes) | 2 GB | 1 MB to 50 GB | FR-055 |
| `daily_budget` | int (bytes) | 10 GB | 0 (unlimited) or positive | FR-056 |
| `min_interval` | int (seconds) | 3600 | 3600 to 604800 | FR-057 |

Every change is dispatched as `CriticalActionPerformedEvent` with the old and new values (FR-058).

## Relationships

- Feed 1 → n Run (`feed_id`).
- Run n → 1 Folder (by file id `folder_id`). Feed n → 1 Folder.
- Feed n → 1 creator user (`creator_uid`). Usage rows are per user per day.
- Feed 1 → 1 tracked file (`file_id`), which lives in the folder owner's storage (FR-046).

## Validation rules

- `source_url`: http or https scheme, host present, no userinfo, passes `AddressGuard` (FR-002, FR-034). Stored `network_class` is set from the check.
- `file_name`: non-empty; no path separators; unique-suffixed on write to the folder (FR-005). Only the file name is stored; the folder is `folder_id`.
- `schedule_type = trigger`: no `schedule_time`, no `schedule_weekday`, `next_run_at` null.
- `schedule_type = daily`: `schedule_time` required. `weekly`: `schedule_time` and `schedule_weekday` required.
- `auth_type = basic` or `bearer`: `auth_secret` required on create. On edit without new secrets it is kept; `none` clears it (FR-022).
- `next_run_at >= last_run_at + min_interval` for scheduled feeds (FR-057, FR-059).
- Admin values must be in range; a value outside the range is refused with the allowed range (spec User Story 6, scenario 6).

## State transitions

### Feed lifecycle

```text
created ──(first run immediately, FR-011)──▶ queued ──▶ running ──▶ idle (next_run_at set)
                                                          │
idle ──(due or Run now or trigger)──▶ queued ─────────────┘
idle/queued/running ──(Run now / trigger while busy)──▶ pending_run = true (no second job)
running ──(finish, pending_run)──▶ queued (run once more) ──▶ ...

idle ──(5 consecutive failures, FR-024)──▶ paused (pause_reason: five failed runs)
idle ──(creator loses access, FR-047)──▶ paused (pause_reason: creator lost access)
idle ──(creator account disabled, FR-047)──▶ paused (pause_reason: creator account disabled)
idle ──(internal host removed by admin)──▶ paused (pause_reason: internal host removed)
paused ──(member resumes, FR-048)──▶ idle, creator = resuming member, next_run_at recomputed
any ──(tracked file deleted by a user, FR-016)──▶ deleted
any ──(user deletes the feed)──▶ deleted
creator account deleted (FR-049)──▶ creator = folder owner, schedule kept, not paused
```

### Run outcome

```text
start ──▶ budget check (FR-042)
  │ expected size does not fit ──▶ skipped_budget (creator notified, FR-043)
  ▼
  address check (stored class; re-resolved and pinned, D7)
  │ refused ──▶ failed ("address refused")
  ▼
  download to temp file, size cap (FR-006/007), connect timeout (FR-040)
  │ failed, timed out, oversized ──▶ failed (temp deleted, no version, FR-007)
  ▼
  SHA-256 == content_hash ──▶ unchanged (no write, no version, FR-014)
  ▼
  permission check (creator Upload, D11), lock check (D16)
  │ no permission ──▶ failed (feed paused per SC-007 path)
  │ locked ──▶ failed ("file is locked", FR-051)
  ▼
  write (new file: name with suffix, FR-005; existing: putContent on file_id, FR-013) ──▶ updated
  consecutive_failures = 0 (after updated or unchanged)
```

## Data volume and indexes

- Scheduler sweep reads only due feeds through the `(paused, run_state, next_run_at)` index, in batches.
- Usage rows: one per user per day, at most 7 days kept.
- Runs: 30 days kept, indexed by feed and time.

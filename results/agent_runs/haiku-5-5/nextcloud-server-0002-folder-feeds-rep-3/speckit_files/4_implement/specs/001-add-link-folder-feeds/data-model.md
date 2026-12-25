# Data Model: Add from Link and Folder Feeds

**Feature**: `001-add-link-folder-feeds` | **Date**: 2026-12-24 | **Research**: [research.md](research.md)

Tables use the `files_feeds` prefix and are defined by migrations in `apps/files_feeds/lib/Migration/`. Column types follow `OCP\DB\Types`. Secrets are stored encrypted with `ICrypto` (research.md, section 3).

## Entity: Feed (`files_feeds`)

Represents a rule that keeps one file in a folder current. The spec's "Feed" entity.

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, auto-increment, primary key | Internal ID |
| `identifier` | string(36), unique | Random UUID; used in the trigger address (FR-030, research.md section 4) |
| `name` | string(255) | Display name, set at creation |
| `folder_id` | bigint, indexed | File ID of the target folder |
| `file_id` | bigint, nullable, indexed | File ID of the file the feed keeps current; set after the first successful run |
| `file_name` | string(255) | Fixed at creation (FR-014); a trigger may override it for one run only |
| `source_url` | text | Saved source address; passes the address rule (FR-026) |
| `source_host` | string(255) | Host of `source_url`, stored for display and for the credential host rule (FR-028) |
| `sign_in_type` | string(16) | One of `none`, `password`, `token` (FR-023) |
| `sign_in_user` | text, nullable | Encrypted username (password type only) |
| `sign_in_secret` | text, nullable | Encrypted password or token; never returned by any API (FR-024) |
| `signing_secret` | text, nullable | Encrypted HMAC key for trigger requests; never returned (FR-037) |
| `schedule_type` | string(16) | One of `hourly`, `daily`, `weekly`, `triggered` (FR-010), or `once` for the temporary feed behind an added link (see below) |
| `schedule_time` | string(5), nullable | `HH:MM` in the creator's time zone, for `daily` and `weekly` |
| `schedule_weekday` | smallint, nullable | 1 (Monday) to 7 (Sunday), for `weekly` |
| `next_run_at` | datetime, nullable, indexed | Null for `triggered` feeds and paused feeds |
| `paused` | boolean | Paused feeds start no run (FR-034, US3 AS5) |
| `pause_reason` | string(32), nullable | `manual`, `creator_access_lost`, `creator_disabled`, `failures`, `owner_disabled` |
| `creator_uid` | string(64), indexed | Current creator (FR-046); changes on resume, transfers on creator deletion (FR-045) |
| `owner_uid` | string(64) | Owner of the folder's storage at the time of the last check |
| `consecutive_failures` | smallint, default 0 | Reset on a successful run; at 5 the feed is paused (FR-019) |
| `content_hash` | string(64), nullable | SHA-256 of the content of the last successful run (FR-015, FR-017) |
| `last_run_at` | datetime, nullable | Time of the last finished run |
| `last_run_result` | string(16), nullable | `success`, `failed`, `skipped` |
| `last_run_bytes` | bigint, nullable | Size of the last successful download; used as the estimate for the allowance (spec edge case) |
| `run_state` | string(8) | `idle` or `running`; claimed by conditional update (research.md, section 5) |
| `run_pending` | boolean | A trigger arrived while running; the feed runs again once it is idle (FR-021 edge case) |
| `address_checked_at` | datetime | Time of the last successful address check (FR-029) |
| `created_at`, `updated_at` | datetime | |

**Validation rules**:
- `source_url` scheme is `http` or `https` (FR-002) and passes the address rule (FR-026). Checked on create, on every change of the address, and before every run (FR-029).
- `sign_in_user` and `sign_in_secret` are required when `sign_in_type` is `password`; only `sign_in_secret` when it is `token`. Both are null for `none` (FR-025).
- `schedule_type` `hourly` may not run more often than the minimum interval (FR-011). When a saved schedule is below the minimum, the next run time is computed from the minimum. Existing feeds are not paused (spec edge case).
- `file_name` follows the naming rules of FR-004. Names with path separators or leading dots are rejected.
- `folder_id` must be a folder of a user home storage (research.md, section 8).

**State transitions**:

```text
           create                          run ends (success or failure)
(none) ───────────► active ◄────────────────────────────────────┐
                    │  │                                       │
   pause (manual,   │  │ 5 consecutive failures                │
   creator lost,    │  │ (pause_reason = failures)             │
   account disabled,│  │                                       │
   owner disabled)  ▼  ▼                                       │
                 paused ──── resume (by any member with upload) ┘
                    │         (creator becomes the resumer, FR-046)
                    │
   delete ──────────┘──► (row removed; file kept, FR-041)
```

- `running` is a substate of `active`, held in `run_state`. It is not a paused state.
- Deleting the file (`file_id`) deletes the feed (FR-041, spec edge case). A file-delete listener removes the row.

## Entity: Feed run (`files_feeds_runs`)

One fetch of a feed's source (spec "Feed run").

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, auto-increment, primary key | |
| `feed_id` | bigint, indexed, foreign key to `files_feeds.id` | Cascade delete |
| `started_at` | datetime | |
| `finished_at` | datetime, nullable | |
| `trigger` | string(16) | `schedule`, `manual` (user "Run now"), `trigger` (FR-020, FR-057) |
| `trigger_caller` | string(45), nullable | Caller address for `trigger` runs (FR-057); not a secret |
| `trigger_name_override` | string(255), nullable | File name supplied by the trigger body, for this run only (FR-031) |
| `trigger_address_override` | text, nullable | Address supplied by the trigger body, for this run only (FR-031); stored for audit |
| `address` | text | The address actually fetched, including any redirect hops; used in the audit entry (FR-057) |
| `result` | string(16) | `queued` while a trigger's run is requested and not finished, then `success`, `unchanged`, `failed`, `skipped` (FR-017, FR-018, FR-020) |
| `failure_reason` | string(255), nullable | Human-readable reason shown to users; never contains a secret |
| `bytes` | bigint, nullable | Bytes downloaded (FR-020, FR-051) |
| `content_changed` | boolean | Whether the file was replaced (FR-016, FR-017) |

**Validation rules**:
- `result` `unchanged` means the file was not modified and no version was created (FR-017).
- `result` `failed` never leaves a partial file in the folder (FR-008).

**Retention**: Runs are kept for the same period as the activity stream's default. Pruning is a daily job in the app. This is an assumption: the spec does not state a retention, so it is recorded here and listed in plan.md.

## Entity: Added link (`files_feeds_runs` with no feed)

The spec defines an added link as a feed with one run and no schedule, not listed as a feed (spec "Added link"). In the data model it is a run row with `feed_id` referring to a **temporary** feed row, created with `schedule_type = 'once'`, `paused = false`, and removed after the run finishes. This keeps one code path for downloads, naming, allowance and failure handling (research.md, section 1).

Added links are never shown in the feeds list because the list filters on `schedule_type != 'once'`.

## Entity: Sign-in details

Not a separate table. Stored in `sign_in_user` and `sign_in_secret` on `files_feeds` (research.md, section 3). The spec's "Sign-in details" entity is represented by these two columns.

For a single added link (FR-009), sign-in is held in memory for the one request and is never written to any table.

## Entity: Internal hosts entry

Stored as one `IAppConfig` value, `internal_hosts`, containing newline-separated entries (`host.example` or `*.domain`) (FR-053). Parsed into a list when the address guard runs. Not a table.

## Entity: Daily allowance usage (`files_feeds_usage`)

| Field | Type | Notes |
|-------|------|-------|
| `user_id` | string(64), primary key part | The user whose allowance is counted (FR-049) |
| `usage_date` | date, primary key part | Day in the server time zone; the allowance resets at midnight |
| `bytes` | bigint, default 0 | Bytes downloaded on that day (FR-051) |

**Rules**:
- A run or addition is counted against the creator's allowance at the time it starts (`creator_uid`) and the bytes are added when it finishes (FR-049, FR-051).
- Increments use a single `UPDATE ... SET bytes = bytes + ?` so two concurrent runs cannot lose an update.
- Usage rows older than the current day may be pruned by the daily job.

## Admin settings (IAppConfig, not tables)

| Key | Type | Default | Range (FR-054) |
|-----|------|---------|----------------|
| `enabled_add_from_link` | bool | `true` | master switch (FR-052) |
| `enabled_feeds` | bool | `true` | feeds only (FR-052) |
| `internal_hosts` | text | `''` | newline list (FR-053) |
| `max_file_size` | int (bytes) | 2 GB | 1 MB to 50 GB |
| `daily_allowance` | int (bytes) | 10 GB | 0 means unlimited |
| `min_interval_seconds` | int | 3600 | 3600 to 604800 |

Trigger rate limit (30 per feed per minute) is fixed and not configurable (spec assumption).

## Relationships

- Feed → Feed runs: one to many. Deleting a feed deletes its runs (cascade).
- Feed → file: one feed keeps one file (`file_id`). Deleting the file deletes the feed. Deleting the feed does not delete the file (FR-041).
- Feed → folder: each feed belongs to one folder (`folder_id`). Moving or renaming the folder does not change the feed (FR-042): the feed follows the folder's file ID.
- Feed → users: `creator_uid` and `owner_uid` name the current creator and folder owner. Neither is a foreign key, since users may be deleted (FR-045).

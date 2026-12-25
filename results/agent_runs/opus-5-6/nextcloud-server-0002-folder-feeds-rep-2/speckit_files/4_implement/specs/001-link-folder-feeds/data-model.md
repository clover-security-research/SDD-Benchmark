# Data Model: Add from Link and Folder Feeds

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All tables belong to the `files` app. Times are Unix timestamps in UTC. "Encrypted" means `ICrypto`; such columns are never returned by the API or logged.

## Relationships

```text
Feed 1 ──── 0..1 active Run          Feed 1 ──── 0..1 pending request (columns in the feed row)
Feed 1 ──── 0..n Run (7 days)        Link 1 ──── 0..1 Run
User 1 ──── 0..3 Slot                User 1 ──── 0..7 Daily usage
Feed n ──── 1 Folder (file ID)       Feed 0..1 ─ 1 File (file ID)
```

## `files_feeds`: Feed

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, auto-increment | Public feed number |
| `folder_id` | bigint | Index |
| `file_id` | bigint, nullable | Unique. Null until the first successful run |
| `owner_id` | string 64 | Cached folder owner, refreshed at each run and access check. Index |
| `creator_id` | string 64 | Whose access and budget apply. Index |
| `name` | string 255 | Display name; defaults to the file name |
| `file_name` | string 250 | Saved file name |
| `url` | text | Normalised, without user info. At most 4000 characters |
| `auth_type` | string 16 | `none`, `basic`, `bearer` |
| `credentials` | text, nullable | Encrypted. Bound to the origin of `url` |
| `schedule_type` | string 16 | `hourly`, `daily`, `weekly`, `trigger` |
| `schedule_minute` | smallint, nullable | Minute of the day, 0–1439, for daily and weekly |
| `schedule_weekday` | smallint, nullable | 1 (Monday) – 7, for weekly |
| `timezone` | string 64 | Creator's zone when the schedule was saved |
| `next_run_at` | bigint, nullable | Null for triggered or paused feeds. Index |
| `last_scheduled_at` | bigint, nullable | Basis for the minimum interval |
| `state` | string 16 | `active`, `paused` |
| `pause_reason` | string 32, nullable | See below |
| `failure_count` | smallint | Consecutive failures |
| `content_hash` | string 64, nullable | SHA-256 of the last fetched content |
| `last_run_at`, `last_result`, `last_reason`, `last_size` | nullable | Shown in the tab; survive the run history |
| `trigger_secret` | text, nullable | Encrypted. Only for `trigger` |
| `signing_secret` | text, nullable | Encrypted, write-only |
| `active_run_id` | bigint, nullable | Set while a run is in progress |
| `pending_at` | bigint, nullable | Set while a request waits. Index |
| `pending_cause`, `pending_actor`, `pending_ip` | nullable | Who or what asked |
| `pending_url`, `pending_name` | nullable | Values from a trigger, for one run only |
| `created_at`, `updated_at` | bigint | |

### Validation

- `url`: `http` or `https`, no user info, passes the address check (FR-001, FR-006).
- `name`, `file_name`: `IFilenameValidator` for `file_name`; no path separators (FR-029).
- Folder: home storage of its owner, not end-to-end encrypted, not in the trash bin (FR-033).
- Origin change: credentials are discarded, and the request must state the new sign-in, including "none" (FR-017).
- Any change of `url` also clears `pending_url`, so that an edited feed uses its new settings.
- Changing to `trigger` creates `trigger_secret`; changing away removes both secrets.

### States

```text
                 resume (any member)
        ┌──────────────────────────────────┐
        ▼                                  │
     active ──────────────────────────► paused
        manual          any member paused it
        failures        5th consecutive failure
        creator_access  creator lost access, was disabled or deleted
        file_moved      file moved out of the folder
        unsupported     folder moved to a Team folder or external storage

  any state ── member deletes feed / file or folder deleted ──► row removed, file kept if it exists
```

- Resuming resets `failure_count`, computes `next_run_at` and requests a run if a scheduled time was missed.
- Resuming from `creator_access` makes the resuming member the creator. For other reasons the creator's access is checked first; if it is gone, the same takeover applies. Otherwise the creator is unchanged (FR-038).
- Resuming from `file_moved` starts a new file: `file_id` and `content_hash` are cleared, and the moved file is no longer maintained.
- Resuming from `unsupported` is refused while the folder is still unsupported.
- Pausing clears `next_run_at` and the pending request. A download in progress stops at its next heartbeat and is discarded.

## `files_links`: One-off link

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, auto-increment | |
| `user_id` | string 64 | Index |
| `folder_id` | bigint | |
| `file_name` | string 250, nullable | |
| `url` | text, nullable | |
| `auth_type`, `credentials` | as above, nullable | |
| `state` | string 16 | `queued`, `running`, `done`, `failed` |
| `reason` | string 32, nullable | Failure reason |
| `run_id`, `file_id` | bigint, nullable | |
| `created_at`, `finished_at` | bigint | |

`queued → running → done | failed`. In the same statement that ends a link, `file_name`, `url`, `auth_type` and `credentials` are set to null (FR-005). The remaining row only lets the open Files page show the result, and is removed after one hour.

## `files_link_runs`: Run

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, auto-increment | |
| `kind` | string 8 | `link`, `feed` |
| `feed_id` | bigint, nullable | Index |
| `user_id` | string 64 | Whose budget is used |
| `cause` | string 16 | `link`, `created`, `schedule`, `manual`, `trigger` |
| `actor` | string 64, nullable | User for `manual`, `created`, `link` |
| `state` | string 16 | `running`, `writing`, `finished` |
| `result` | string 16, nullable | `updated`, `unchanged`, `failed`, `skipped`, `cancelled` |
| `reason` | string 32, nullable | See below |
| `usage_day` | string 10 | Server day on which the run started |
| `expected_size` | bigint, nullable | Announced size, for progress |
| `received`, `reserved` | bigint | Bytes; updated with each heartbeat |
| `heartbeat_at` | bigint | Index with `state` |
| `started_at`, `finished_at` | bigint | Index on `finished_at` for clean-up after 7 days |

The table holds no address. The audit log receives the redacted address directly.

**Before writing**, the run changes `running → writing` with a conditional update. If that affects no row, the run was declared dead or cancelled and its content is discarded.

### Results and their effects

| Result | Budget | `failure_count` | Notification |
|---|---|---|---|
| `updated`, `unchanged` | charged | reset to 0 | links only: success |
| `failed` | charged | +1; pause at 5 | first failure of a series; pausing |
| `skipped` (budget) | only bytes received | unchanged | at most one per day |
| `cancelled` (paused, deleted, feature off, access lost) | only bytes received | unchanged | as for the pause; links: failure with reason |

A feed run stopped *while downloading* because the budget ran out is also `skipped`.

### Reasons

`address_refused`, `connection`, `http_status`, `redirects`, `too_large`, `budget`, `stalled`, `timeout`, `quota`, `locked`, `blocked`, `name_invalid`, `temp_space`, `access_lost`, `feature_off`, `interrupted`, `internal`.

## `files_link_slots`: Simultaneous downloads

| Column | Type | Notes |
|---|---|---|
| `user_id` | string 64 | Primary key together with `slot` |
| `slot` | smallint | 1–3 |
| `run_id` | bigint | |

## `files_link_usage`: Daily usage

| Column | Type | Notes |
|---|---|---|
| `user_id` | string 64 | Primary key together with `day` |
| `day` | string 10 | `YYYY-MM-DD`, server time zone |
| `used` | bigint | Bytes downloaded |
| `reserved` | bigint | Bytes reserved by running downloads |
| `skip_notified` | boolean, nullable | Set by a conditional update, for one notification per day |

Invariant with a budget above 0: a reservation succeeds only if `used + reserved + n <= budget`. With a budget of 0 usage is recorded but not limited. Rows are deleted after 7 days and with the account.

## `files_link_stats`: Telemetry counters

`day` (string 10) and `metric` (string 32) as primary key, `value` (bigint). Metrics: `large_uploads`, `large_reuploads`. Only filled when `survey_client` is enabled. Kept for 30 days. Contains no user, file or address.

## App configuration (`ConfigLexicon`)

| Key | Type | Default | Allowed |
|---|---|---|---|
| `links_enabled` | bool | `true` | |
| `feeds_enabled` | bool | `true` | Only effective with `links_enabled` |
| `links_internal_hosts` | array | `[]` | See research R3 |
| `links_max_size` | int (bytes) | 2 GB | 1 MB – 50 GB |
| `links_daily_budget` | int (bytes) | 10 GB | 0 = unlimited |
| `feeds_min_interval` | int (seconds) | 3600 | 3600 – 604800 |

GB and MB are binary units, as `Util::humanFileSize()` displays them. `occ config:app:set` bypasses the settings API, so `LinkSettings` limits numbers to the allowed range and ignores invalid host entries when reading.

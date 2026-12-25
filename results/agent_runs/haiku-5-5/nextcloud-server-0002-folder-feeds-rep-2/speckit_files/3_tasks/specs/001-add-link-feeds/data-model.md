# Data Model: Add from Link and Folder Feeds

**Feature**: `001-add-link-feeds` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables use the `files_feeds_` prefix and are created by one migration in `apps/files_feeds/lib/Migration/`. Column names are logical; the exact types follow the `IDBConnection` / `ISchemaWrapper` conventions used by `apps/files_reminders`.

## Entity: Feed (`files_feeds_feeds`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, PK, auto | Used in the trigger address (spec assumption). |
| `folder_id` | bigint, indexed | File ID of the folder the feed belongs to. Renames and moves do not change it (FR-043). |
| `file_id` | bigint, unique, indexed | File ID of the file the feed keeps. Stable across replacements (FR-014). |
| `name` | string(255) | Display name; also the file name (FR-016). |
| `source_url` | text | `http` or `https` only (FR-001). |
| `source_host` | string(255) | Derived from `source_url`; shown in the Feeds tab (FR-019). |
| `creator_uid` | string(64), indexed | Recorded creator (FR-041). Changed on resume (FR-041). |
| `schedule_type` | enum: `hourly`, `daily`, `weekly`, `trigger` | FR-008. |
| `schedule_time` | string(5) nullable | `HH:MM`, for `daily` and `weekly`; instance time zone (FR-009). |
| `schedule_weekday` | smallint nullable | 1–7, for `weekly`. |
| `next_run_at` | integer nullable | Unix time. Null for `trigger` and for paused feeds. |
| `paused` | boolean | FR-048. |
| `paused_reason` | string(255) nullable | Shown with the pause notification; never contains secrets. |
| `auth_type` | enum: `none`, `basic`, `bearer` | FR-030. |
| `auth_user` | string(255) nullable | Username for Basic. Not secret, but shown only as "saved" (FR-031 keeps it out of responses). |
| `auth_secret` | text nullable | Password or token, encrypted with `ICrypto` (research §5). Never returned. |
| `auth_host` | string(255) nullable | Host the saved sign-in is bound to (FR-032). |
| `signing_secret` | text nullable | Encrypted with `ICrypto`. Never returned (FR-031). |
| `last_run_at` | integer nullable | |
| `last_result` | enum: `updated`, `unchanged`, `failed`, `skipped_budget` nullable | |
| `last_size` | bigint nullable | Bytes of the last run (FR-019). |
| `last_error` | string(500) nullable | Failure reason (FR-017). |
| `last_success_hash` | string(64) nullable | SHA-256 of the content from the last successful run; used for the unchanged check (FR-015). |
| `consecutive_failures` | integer, default 0 | Pauses at 5 (FR-018). |
| `run_state` | enum: `idle`, `running` | Compare-and-set target (FR-020). |
| `run_queued` | boolean, default false | At most one pending follow-up (FR-020). |
| `created_at`, `updated_at` | integer | |

**Relationships**: one Feed → one kept file (`file_id`) → many Feed Runs.

**Validation rules**
- `source_url` must parse, use `http`/`https`, and pass the address rules (FR-001, FR-034–FR-035). Re-checked at each run (FR-037).
- `schedule_type = hourly` or a scheduled type must respect the administrator's minimum interval (FR-010). The `trigger` type has no `next_run_at`.
- `auth_type = none` clears `auth_user`, `auth_secret` and `auth_host` (FR-032).
- If `source_url`'s host differs from `auth_host` on edit, saved sign-in is not reused; the editor must enter it again (FR-032, Story 5.5).
- `name` is sanitised: path separators and characters not allowed in file names are replaced (spec Edge Cases).

**State transitions**

```text
          create (runs now)                       pause (manual / 5 failures /
  ──────────────────────────────►  active  ─────  creator lost access / account disabled)
                                    │   ▲                        │
              schedule / trigger /  │   │ resume (creator := resumer)
              Run now (queued)      ▼   │                        ▼
                                running ──┘ ─────────────────► paused
                                    │
                         delete feed (file kept) or file deleted (feed deleted)
```

- `active` → `running` on a run (compare-and-set on `run_state`).
- `running` → `running` (+ `run_queued`) when another trigger arrives: at most one follow-up.
- Any state → `paused` on the events in FR-018, FR-046.
- `paused` → `active` only by resume; a paused feed does not run on schedule or trigger (FR-048).

## Entity: Feed Run (`files_feeds_runs`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | bigint, PK, auto | |
| `feed_id` | bigint nullable, indexed | Null for Add from link operations (they are not feeds; spec Key Entities). |
| `folder_id` | bigint, indexed | Target folder. |
| `file_name` | string(255) | Name used for this run (trigger `name` may change it, FR-023). |
| `start_method` | enum: `schedule`, `run_now`, `trigger`, `add` | |
| `started_by_uid` | string(64) nullable | Set for `run_now` and `add`. |
| `caller_ip` | string(45) nullable | Set for `trigger` (FR-056). |
| `source_host` | string(255) | Recorded without the path or query string. |
| `result` | enum: `updated`, `unchanged`, `failed`, `skipped_budget` | FR-015, FR-017, FR-049. |
| `bytes` | bigint, default 0 | Bytes actually downloaded (FR-050). |
| `reason` | string(500) nullable | Failure or skip reason. Never contains credentials. |
| `started_at`, `finished_at` | integer | |

**Validation rules**
- A `skipped_budget` run does not increment `consecutive_failures` (FR-049).
- `reason` is passed through a redaction step that removes the `Authorization` value and any `auth_secret` before storage.

**Retention**: runs are kept for 90 days in this table; the audit log keeps the permanent record (FR-056). Cleanup runs in the dispatcher job.

## Entity: Daily Transfer Usage (`files_feeds_usage`)

| Field | Type | Notes |
|-------|------|-------|
| `user_id` | string(64) | Person charged (creator of the feed or the user who started the add; FR-050). |
| `day` | date | UTC calendar day (spec Assumptions). |
| `bytes` | bigint, default 0 | Atomic `bytes = bytes + ?`. |
| `budget_notified` | boolean, default false | At most one "budget reached" notification per person per day. |

**Primary key**: (`user_id`, `day`). **Retention**: rows older than two days are deleted.

**Rule**: a run or add starts only if `bytes + expected_size <= budget` (or budget is 0). Expected size is the announced size, else `last_size`, else 0 (FR-049).

## Entity: Internal Host Entry (app config, not a table)

- Stored as an app config value `internal_hosts`: a newline-separated list.
- Each entry is either an exact host name (`build.local`) or a `*.`-prefixed domain suffix (`*.lab.example`) (FR-035).
- A host matches an entry when it equals the entry or ends with `.` plus the suffix.

## Administration settings (app config)

| Key | Type | Default | Constraint |
|-----|------|---------|------------|
| `allow_add_from_link` | bool | `true` | Turning it off also disables feeds (FR-052). |
| `allow_feeds` | bool | `true` | |
| `internal_hosts` | text | empty | See above. |
| `max_file_size_mb` | int | `2048` | 1 to 51200 (1 MB to 50 GB; FR-051). |
| `daily_budget_gb` | int | `10` | 0 means unlimited (FR-049). |
| `min_interval_minutes` | int | `60` | 60 to 10080 (FR-010). |

Changes apply to runs that start after the change (FR-053).

# Data Model: Add from Link and Folder Feeds

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by one migration in `apps/files/lib/Migration/`. Table names are given without the instance prefix. Timestamps are Unix seconds (UTC). "Encrypted" means stored through `OCP\Security\ICrypto`.

## Feed — `files_feeds`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `folder_id` | bigint, indexed | File id of the folder. The only source of truth for access checks. |
| `file_id` | bigint, nullable, indexed | File id of the one file the feed keeps current; `NULL` until the first run created it. |
| `display_name` | string(255) | |
| `source_url` | text | Full address including query. Never logged; shown only to folder members. |
| `file_name` | string(250) | Current name of the feed's file. |
| `schedule_type` | string(16) | `hourly`, `daily`, `weekly`, `trigger` |
| `schedule_minutes` | int, nullable | Minutes after midnight, for `daily`/`weekly` |
| `schedule_weekday` | smallint, nullable | 0 (Monday) – 6, for `weekly` |
| `schedule_timezone` | string(64) | IANA zone of the member who set the schedule, else instance default |
| `next_run_at` | bigint, nullable, indexed | `NULL` for `trigger` and paused feeds |
| `responsible_uid` | string(64), indexed | "Set up by" |
| `auth_kind` | string(8) | `none`, `basic`, `token` |
| `auth_user` | string(255), nullable | User name for `basic` (not secret, but never returned) |
| `auth_secret` | text, nullable | Encrypted password or token |
| `auth_origin` | string(512), nullable | `scheme://host:port` the sign-in was saved for |
| `auth_insecure_ok` | boolean | Member confirmed sign-in over `http` for an internal host |
| `signing_secret` | text, nullable | Encrypted |
| `trigger_hash` | string(64), nullable, unique | SHA-256 of the trigger URL secret |
| `trigger_secret` | text, nullable | Encrypted trigger URL secret (to display the URL) |
| `trigger_window_start` | bigint | Start of the current rate-limit minute |
| `trigger_window_count` | int | Calls counted in that minute |
| `paused` | boolean, indexed | |
| `pause_reason` | string(16), nullable | `manual`, `failures`, `person_left` |
| `failure_count` | int | Consecutive failed runs |
| `running_run_id` | bigint, nullable | Claim held by the run currently executing |
| `last_run_at` | bigint, nullable | |
| `last_result` | string(16), nullable | See *Run result* |
| `last_failure` | string(32), nullable | See *Failure category* |
| `last_size` | bigint, nullable | Bytes stored by the last run |
| `content_hash` | string(64), nullable | SHA-256 of the content last written |
| `etag`, `last_modified` | string(255), nullable | Validators of the last fetch |
| `validators_url_hash` | string(64), nullable | Address the validators belong to |
| `created_at`, `updated_at` | bigint | |

**Rules**

- `display_name` 1–255 characters. `source_url` is `http`/`https`, has no user-info, is at most 2048 characters and passes `AddressGuard` on create and on every address edit (FR-002, FR-039, FR-040).
- `file_name` satisfies the instance's file-name rules and contains no path elements (FR-003).
- `schedule_type` ≠ `trigger` ⇒ effective interval ≥ admin minimum; `trigger` ⇒ `trigger_hash` and `trigger_secret` set (FR-028).
- `auth_kind = none` ⇔ `auth_secret`, `auth_user`, `auth_origin` are `NULL`. `auth_origin` always equals the origin of `source_url` (FR-014).
- `source_url` scheme `http` with `auth_kind ≠ none` ⇒ host matched by internal hosts list and `auth_insecure_ok` (FR-016).
- A feed exists only in a folder that passes the eligibility rule in research R6 (FR-020).
- `file_id`, once set, refers to a file whose parent is `folder_id`; the feed is deleted when that stops being true (FR-011, FR-045).
- Editing `source_url` sets `responsible_uid` to the editor and clears validators (User Story 3).

**State transitions**

```text
            create
              │
              ▼
          ┌────────┐  pause (member)            ┌──────────────────┐
          │ active │ ─────────────────────────▶ │ paused: manual   │
          │        │  5 consecutive failures    ├──────────────────┤
          │        │ ─────────────────────────▶ │ paused: failures │
          │        │  responsible person lost   ├──────────────────┤
          │        │  access / disabled / gone  │ paused:          │
          │        │ ─────────────────────────▶ │   person_left    │
          └────────┘ ◀───────────────────────── └──────────────────┘
              │        resume (member becomes responsible,
              │                failure_count = 0)
              ▼
   deleted: by a member · file deleted or moved out of folder · folder deleted
```

A successful or unchanged run resets `failure_count`; `skipped_budget` leaves it as is (FR-017).

## Run — `files_feed_runs`

One row per requested run of a feed. Kept for 7 days after finishing.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `feed_id` | bigint, indexed | Rows are removed with the feed |
| `reason` | string(12) | `first`, `schedule`, `manual`, `trigger` |
| `charged_uid` | string(64) | Person the transfer is charged to (FR-037) |
| `actor_uid` | string(64), nullable | Member who pressed *Run now* |
| `caller_address` | string(64), nullable | Network address of a trigger caller |
| `override_url` | text, nullable | Per-run address from a trigger |
| `override_name` | string(250), nullable | Per-run file name from a trigger |
| `status` | string(10), indexed | `queued`, `running`, `finished` |
| `result` | string(16), nullable | *Run result* |
| `failure` | string(32), nullable | *Failure category* |
| `size` | bigint, nullable | Bytes received |
| `reserved` | bigint | Budget currently reserved for this run |
| `created_at`, `started_at`, `finished_at`, `heartbeat_at` | bigint, nullable | |

`queued → running → finished`. A `running` row without heartbeat for 15 minutes is finished as `failed` / `interrupted` and its reservation returned.

**Run result**: `updated`, `unchanged`, `failed`, `skipped_budget`.

**Failure category** (fixed set; the only reasons ever shown or logged, FR-043):
`invalid_address`, `address_not_allowed`, `unreachable`, `tls_error`, `stalled`, `too_many_redirects`, `sign_in_required`, `not_found`, `source_error`, `unsupported_response`, `too_large`, `no_access`, `quota_exceeded`, `file_locked`, `write_blocked`, `invalid_name`, `name_conflict`, `feature_disabled`, `interrupted`, `internal_error`.

## One-off link — `files_feed_links`

Exists from the moment the user presses **Add** until the download succeeds or fails; then the row, including any sign-in, is deleted (FR-007).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `user_id` | string(64), indexed | Requester; the only account that can see the row |
| `folder_id` | bigint, indexed | |
| `source_url` | text | |
| `file_name` | string(250), nullable | User override; `NULL` = decide from the source |
| `auth_kind`, `auth_user`, `auth_secret`, `auth_origin`, `auth_insecure_ok` | as on Feed | |
| `status` | string(10) | `queued`, `running` |
| `bytes_received`, `bytes_total` | bigint, nullable | Progress for the placeholder |
| `reserved` | bigint | Budget currently reserved |
| `created_at`, `heartbeat_at` | bigint | |

Stale rows (no heartbeat for 15 minutes while `running`) are failed and removed by the scheduler job.

## Daily transfer usage — `files_feed_usage`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `user_id` | string(64) | unique together with `day` |
| `day` | string(10) | `YYYY-MM-DD` in the instance's default time zone |
| `bytes` | bigint | Transferred plus currently reserved |
| `notified` | boolean | "Budget reached" already sent today |

Rows older than 7 days are deleted. Invariant: `bytes ≤ budget` whenever the budget is not `0`, enforced by the conditional update described in research R8.

## Feature settings — app config of `files`

Declared in `OCA\Files\ConfigLexicon`; changed only through the admin settings endpoint, which validates and audits.

| Key | Type | Default | Range / format |
|---|---|---|---|
| `feeds_allow_link` | bool | `true` | Master switch for links and feeds |
| `feeds_allow_feeds` | bool | `true` | |
| `feeds_internal_hosts` | array of strings | `[]` | `host`, `*.suffix`, optional `:port` |
| `feeds_max_file_size` | int (bytes) | 2 GB | 1 MB – 50 GB |
| `feeds_daily_budget` | int (bytes) | 10 GB | `0` = unlimited |
| `feeds_min_interval` | int (seconds) | 3600 | 3600 – 604800 |
| `feeds_max_parallel` | int | 2 | 1 – 10; not in the admin UI |

## Derived, not stored

- **Folder member**: result of `FeedAccess` for an account and a folder at the moment of the question (research R6).
- **Source host** shown in the Feeds tab: host of `source_url`.
- **Trigger URL**: built from the instance URL and the decrypted trigger secret, for folder members only.
- **Site (origin)** of an address: scheme, lower-cased host, effective port.

## Relationships

```text
Folder (file cache) 1 ──── * Feed 1 ──── * Run
                                │
                                └── 0..1 File (file cache)
Account 1 ──── * Feed            (responsible_uid)
Account 1 ──── * One-off link    (user_id)
Account 1 ──── * Daily usage     (user_id, day)
```

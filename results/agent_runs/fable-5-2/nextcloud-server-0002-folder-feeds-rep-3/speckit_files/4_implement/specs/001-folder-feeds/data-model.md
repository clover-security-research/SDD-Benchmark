# Data Model: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-26 | **Research**: [research.md](./research.md)

Four new tables, created by one migration in `apps/files/lib/Migration/` (the app version in `apps/files/appinfo/info.xml` is raised so the migration runs). Entities follow the attribute-based style already used in `apps/files/lib/Db/TransferOwnership.php` (`OCP\AppFramework\ORM`). Table names are given without the instance prefix. All timestamps are Unix seconds (UTC). "Encrypted" means `OCP\Security\ICrypto::encrypt()`.

Columns marked **secret** never leave the server: they are not part of any API response, Activity entry, notification, audit entry or log line.

## Table `files_feeds` — Feed

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK, auto-increment | no | |
| `name` | string(255) | no | Display name; 1–255 characters |
| `folder_id` | bigint | no | File id of the feed's folder; survives rename/move |
| `owner_uid` | string(64) | no | Folder owner at creation; used to resolve the folder and for clean-up |
| `creator_uid` | string(64) | no | Member the feed currently runs for (budget, Activity) |
| `source_url` | text | no | `http(s)` URL without userinfo; shown to folder members only |
| `source_origin` | string(512) | no | `scheme://host:port` of `source_url`, normalised |
| `file_name` | string(255) | no | Current name of the feed's file |
| `file_id` | bigint | yes | Node the feed created; `null` until the first successful run |
| `auth_type` | string(16) | no | `none`, `basic`, `token` |
| `auth_secret` | text | yes | **secret**, encrypted JSON (`{user,password}` or `{token}`) |
| `auth_origin` | string(512) | yes | Origin `auth_secret` was entered for; must equal `source_origin` |
| `schedule_type` | string(16) | no | `hourly`, `daily`, `weekly`, `trigger` |
| `schedule_time` | smallint | yes | Minutes after midnight (daily, weekly) |
| `schedule_weekday` | smallint | yes | 1 (Monday) – 7 (weekly) |
| `schedule_timezone` | string(64) | yes | IANA zone of the member who last set the schedule |
| `next_run_at` | bigint | yes | `null` for `trigger` feeds and while paused |
| `trigger_token_hash` | string(64) | yes | SHA-256 hex of the trigger token; only for `trigger` feeds |
| `trigger_token` | text | yes | **secret**, encrypted token, shown to members as part of the trigger URL only |
| `signing_secret` | text | yes | **secret**, encrypted; API reports only whether it is set |
| `trigger_window_start` | bigint | no, default 0 | Start of the current one-minute rate window |
| `trigger_window_count` | int | no, default 0 | Trigger calls in the current window |
| `paused_reason` | string(32) | yes | `null` = active; `manual`, `failures`, `creator_access_lost`, `unsupported_location` |
| `failure_count` | smallint | no, default 0 | Consecutive failed runs |
| `running_since` | bigint | yes | Claim of the running job; `null` = idle |
| `generation` | int | no, default 0 | Incremented by every edit, pause, resume; a run whose generation is outdated discards its result |
| `last_run_at` | bigint | yes | Start of the last finished run |
| `last_run_result` | string(16) | yes | `updated`, `unchanged`, `failed`, `skipped` |
| `last_run_reason` | string(32) | yes | Reason category (see below) for `failed`/`skipped` |
| `last_run_size` | bigint | yes | Bytes received in the last run |
| `content_hash` | string(64) | yes | SHA-256 of the content of the last successful run |
| `source_etag` | string(255) | yes | Validators of the saved address for conditional requests; cleared when `source_url` changes |
| `source_last_modified` | string(64) | yes | as above |
| `created_at` | bigint | no | |

**Indexes**: unique `trigger_token_hash`; `folder_id`; `file_id`; `owner_uid`; `creator_uid`; (`next_run_at`, `paused_reason`).

**Validation rules**

- `source_url` passes the URL rules and the address policy at creation, at every edit and before every request (FR-002, FR-023).
- `file_name` is a single valid file name (FR-004); changing it by edit or trigger renames the feed's own file and is refused when another node has that name (FR-012).
- `auth_secret` present ⇒ `auth_origin = source_origin`. An edit that changes `source_origin` must carry new sign-in details or `auth_type = none`; otherwise it is rejected and nothing is saved (FR-018).
- `schedule_type` must not be more frequent than the admin's minimum interval (FR-009).
- The folder must be a supported location (FR-021) and the acting user a folder member (FR-015) for every write to this table that originates from a request.
- `trigger_token*` are set exactly when `schedule_type = trigger`; changing the schedule type to or from `trigger` creates or removes them.

**State transitions**

```text
                 create (first run queued)
                         │
                         ▼
        ┌────────────► active ◄───────────────┐
        │                │                    │
        │ resume         │ pause by member → manual
        │ (member;       │ 5th consecutive failure → failures
        │  takeover if   │ creator lost access / account disabled or deleted → creator_access_lost
        │  creator_      │ folder no longer supported → unsupported_location
        │  access_lost)  ▼                    │
        └──────────── paused ─────────────────┘

  active or paused ──► deleted   (member deletes; feed file deleted or moved out;
                                  folder deleted; owner account deleted)
```

- Resume clears `paused_reason` and `failure_count`, recomputes `next_run_at`, and — when the reason was `creator_access_lost` — sets `creator_uid` to the resuming member (FR-045). Resume from `unsupported_location` is refused while the folder is still unsupported.
- A successful run (`updated` or `unchanged`) resets `failure_count`; `skipped` (budget) leaves it unchanged (FR-019).
- Deleting a feed removes the row and its pending run requests; secrets go with the row (FR-046).

## Table `files_feed_runs` — pending run requests

Rows exist only while a run is waiting or in progress; history is in the audit log and in the `last_run_*` columns.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | |
| `feed_id` | bigint | no | |
| `started_by` | string(16) | no | `first`, `schedule`, `manual`, `trigger` |
| `actor` | string(64) | yes | User id for `manual`; caller network address for `trigger` |
| `url_override` | text | yes | Per-run address (trigger only), same origin as the feed |
| `file_name_override` | string(255) | yes | Per-run file name (trigger only) |
| `dedupe_key` | string(64) | no | SHA-256 of feed id, `url_override`, `file_name_override`; `schedule`/`manual`/`first` requests share the key of an empty trigger |
| `generation` | int | no | Feed generation when the request was queued |
| `created_at` | bigint | no | |

**Indexes**: unique (`feed_id`, `dedupe_key`); (`feed_id`, `id`).

A second identical request while one is waiting hits the unique index and is merged (still answered "queued"). A request is removed when its run starts.

## Table `files_link_fetches` — One-off link

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | |
| `user_id` | string(64) | no | Person who added the link |
| `folder_id` | bigint | no | Target folder |
| `source_url` | text | no | |
| `file_name` | string(255) | no | Requested name; the final name may get a ` (2)` suffix |
| `auth_type` | string(16) | no | `none`, `basic`, `token` |
| `auth_secret` | text | yes | **secret**, encrypted; bound to the origin of `source_url` |
| `status` | string(16) | no | `queued`, `running` |
| `bytes_received` | bigint | no, default 0 | Progress |
| `bytes_expected` | bigint | yes | Announced size, if any |
| `created_at` | bigint | no | |

**Indexes**: (`user_id`, `folder_id`); `created_at`.

The row is deleted when the job ends, whatever the outcome (FR-008); the outcome is delivered by notification, Activity and audit entry. Rows older than the maximum run duration plus a margin are removed by the maintenance job.

## Table `files_feed_usage` — Daily transfer usage

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, PK | no | |
| `user_id` | string(64) | no | |
| `day` | string(10) | no | `YYYY-MM-DD` in server time, taken at the start of the run |
| `bytes_used` | bigint | no, default 0 | Bytes received plus bytes currently reserved by running downloads |
| `notified` | boolean | no, default false | "Budget reached" notification sent for this day |

**Indexes**: unique (`user_id`, `day`); `day`.

Updated only with atomic conditional statements (research R6). Rows older than 7 days are deleted by the maintenance job; a user's rows are deleted with the account.

## Admin settings (app config, app id `files`)

Declared in `apps/files/lib/ConfigLexicon.php`.

| Key | Type | Default | Allowed |
|---|---|---|---|
| `link_fetch_enabled` | bool | `true` | Master switch for links and feeds |
| `link_fetch_feeds_enabled` | bool | `true` | Feeds; effective only when the master switch is on |
| `link_fetch_internal_hosts` | array of strings | `[]` | Host names, IP literals, or `*.` + suffix of ≥ 2 labels; ≤ 200 entries |
| `link_fetch_max_size` | int (bytes) | 2 GiB | 1 MiB – 50 GiB |
| `link_fetch_daily_budget` | int (bytes) | 10 GiB | 0 = unlimited, else ≥ 1 MiB |
| `link_fetch_min_interval` | int (seconds) | 3600 | 3600 – 604800 |

Values are read at the moment of use (every check, run and trigger call), never copied onto feeds (FR-037).

## Derived, not stored

- **Folder member**: owner, or user whose view of the folder is creatable — computed per request (research R9).
- **Run result / reason categories**: `unreachable` (address refused, connection or source error), `auth_refused`, `not_found`, `too_large`, `budget_reached`, `timed_out`, `storage` (quota, lock, access control, permission gone), `name_conflict`. These are the only failure texts shown to people (FR-029).
- **Trigger URL**: built from the decrypted `trigger_token` when a folder member requests the feed.
- **Source host**: host part of `source_url`, used in Activity and for non-secret displays.

## Mapping to the spec's entities

| Spec entity | Storage |
|---|---|
| Feed | `files_feeds` |
| One-off link | `files_link_fetches` |
| Run | `files_feed_runs` while pending; outcome in `files_feeds.last_run_*`, audit log |
| Daily transfer usage | `files_feed_usage` |
| Folder member | derived |
| Admin settings | app config |

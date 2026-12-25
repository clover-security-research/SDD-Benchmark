# Data Model: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-25

Three tables created by one migration in `apps/files_feeds/lib/Migration/`, each with an `Entity` and a `QBMapper` in `apps/files_feeds/lib/Db/`. Table names are given without the instance prefix. Times are Unix timestamps (UTC). Rationale for the choices is in [research.md](./research.md).

## Feed — table `files_feeds`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | Feed number. Never used as a credential. |
| `folder_id` | bigint | no | File id of the folder the feed belongs to. The only link to the folder (no path is stored). |
| `file_id` | bigint | yes | File id of the file the feed maintains. `NULL` until the first successful run. The feed writes to this id only. |
| `file_name` | string(250) | no | Plain file name. Wanted name before the first run; afterwards mirrors the file's current name. |
| `display_name` | string(255) | no | Shown in the tab, Activity and notifications. |
| `url` | text | no | Saved source address. No user info. Shown to folder members. |
| `schedule_type` | string(16) | no | `hourly`, `daily`, `weekly`, `trigger`. |
| `schedule_time` | smallint | yes | Minutes after midnight (0–1439) for `daily`/`weekly`. |
| `schedule_weekday` | smallint | yes | 1 (Monday) – 7 (Sunday) for `weekly`. |
| `timezone` | string(64) | no | IANA zone of the creator when the schedule was set. |
| `auth_type` | string(16) | no | `none`, `basic`, `token`. |
| `auth_data` | text | yes | `ICrypto`-encrypted JSON (`{user,password}` or `{token}`). Never returned. |
| `signing_secret` | text | yes | `ICrypto`-encrypted. Never returned. |
| `trigger_token_hash` | string(64) | yes | SHA-256 (hex) of the trigger token; unique. Only for `trigger` feeds. |
| `trigger_token` | text | yes | `ICrypto`-encrypted token, used to show the trigger URL to members. |
| `trigger_window_start` | bigint | no, default 0 | Start minute of the current trigger rate window. |
| `trigger_window_count` | int | no, default 0 | Accepted or rejected calls with a valid token in that window. |
| `creator_uid` | string(64) | no | The person the feed runs for. |
| `last_editor_uid` | string(64) | no | Who last changed it. |
| `paused` | boolean | no, default false | |
| `pause_reason` | string(32) | yes | `manual`, `failures`, `creator_access`, `unsupported_location`. |
| `failure_count` | int | no, default 0 | Consecutive failed runs. |
| `content_hash` | string(64) | yes | SHA-256 of the content stored by the last successful run. |
| `last_run_at` | bigint | yes | |
| `last_run_outcome` | string(16) | yes | `updated`, `unchanged`, `failed`, `skipped_budget`. |
| `last_run_reason` | string(64) | yes | Reason code for `failed` (see Run). |
| `last_run_size` | bigint | yes | Bytes received by the last run. |
| `last_scheduled_at` | bigint | yes | When the last scheduled run was queued; base for the minimum interval. |
| `next_run_at` | bigint | yes | `NULL` for `trigger` feeds and while paused. |
| `running_run_id` | bigint | yes | Claim held by the worker processing this feed. |
| `running_since` | bigint | yes | For stale-claim recovery. |
| `created_at`, `updated_at` | bigint | no | |

**Indexes**: PK(`id`); `folder_id`; `file_id`; unique(`trigger_token_hash`); (`paused`, `next_run_at`); `creator_uid`.

**Validation** (in `FeedService`, on create and update):

- Caller is a folder member of `folder_id` (FR-020); folder supports feeds (FR-009); both switches on (FR-035).
- `display_name`: 1–255 characters after trimming.
- `url`: passes `AddressGuard` at that moment (FR-002, FR-031 – FR-033).
- `file_name`: a single path segment accepted by `IFilenameValidator` (FR-003).
- `schedule_type` is one of the four; `hourly` only while the admin minimum interval is one hour; `schedule_time`/`schedule_weekday` present exactly when the type needs them (FR-008, US5-7).
- `auth_type` `basic` needs user and password, `token` needs a token; on update with a changed site, new credentials or `none` are mandatory (FR-023).
- A trigger token exists exactly when `schedule_type` is `trigger`; changing the type to `trigger` generates one, changing away removes it.

**State**

```text
              create
                │
                ▼
   ┌────────► active ──────────────────────────────┐
   │            │  pause (member)        → paused/manual
   │ resume     │  5 failed runs in a row → paused/failures
   │ (member)   │  creator lost access or account
   │            │                        → paused/creator_access
   │            │  folder now unsupported → paused/unsupported_location
   │            ▼
   └───────── paused
```

- `resume` from `creator_access` sets `creator_uid` to the resuming member; from any other reason the creator is unchanged (FR-039). `resume` clears `failure_count` and recomputes `next_run_at`. `resume` is refused while the folder does not support feeds.
- No transition changes `creator_uid` without a member's action (FR-040).
- Deleted when: a member deletes it; its file is deleted or moved out of the folder; its folder no longer exists (FR-018).

## Run — table `files_feeds_runs`

Queue and short history of downloads. A one-off link is a run without a feed.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | |
| `feed_id` | bigint | yes | `NULL` for a one-off link. |
| `folder_id` | bigint | no | Target folder (for a feed run: copy of the feed's folder at queue time, for statistics only). |
| `kind` | string(16) | no | `link`, `first`, `schedule`, `manual`, `trigger`. |
| `status` | string(16) | no | `queued`, `running`, `finished`. |
| `charged_uid` | string(64) | no | Whose daily budget is used: the adding user (`link`), the pressing member (`manual`), otherwise the feed's creator as of the start of the run. |
| `started_by` | string(64) | yes | User id for `link`/`first`/`manual`; caller network address for `trigger`. |
| `url` | text | yes | `ICrypto`-encrypted. The address of a one-off link, or a trigger's per-run address. Cleared when the run finishes. |
| `auth_data` | text | yes | `ICrypto`-encrypted sign-in details of a one-off link. Cleared when the run finishes. |
| `file_name` | string(250) | yes | Wanted name (link) or per-run name (trigger). |
| `bytes_total` | bigint | yes | Announced size, if any (progress display). |
| `bytes_received` | bigint | no, default 0 | Updated at most every 5 s while running. |
| `outcome` | string(16) | yes | `created`, `updated`, `unchanged`, `failed`, `skipped_budget`, `dropped`. |
| `reason` | string(64) | yes | Reason code, see below. |
| `result_file_id` | bigint | yes | File written by a `link` run. |
| `created_at`, `started_at`, `finished_at` | bigint | created: no | |

**Indexes**: PK(`id`); (`feed_id`, `status`, `id`); (`charged_uid`, `folder_id`, `status`); `finished_at`.

**Reason codes** (mapped to translated texts in the client and the notifier; never free text from the source): `unreachable`, `too_large`, `budget`, `stalled`, `timeout`, `redirects`, `http_not_found`, `http_auth`, `http_error`, `connection`, `no_permission`, `quota`, `locked`, `name_conflict`, `invalid_name`, `creator_access`, `unsupported_location`, `internal`.

**State**: `queued` → `running` → `finished`. A queued run is removed without running when its feed is deleted. A queued run whose pre-run gate fails finishes as `dropped` (paused, switched off, folder in trash) or pauses the feed (creator access, unsupported location). When a run finishes, `url` and `auth_data` are cleared, and for `trigger` runs also `started_by` once the audit entry is written. The remaining row is kept 30 days for statistics.

**Rules**

- Runs with the same `feed_id` are executed one at a time in `id` order (FR-015); the feed's `running_run_id` is the claim.
- At most one `queued` run per feed and (`kind`, `url`, `file_name`) combination; at most 20 queued runs per feed.
- `failed` increments the feed's `failure_count`; `created`/`updated`/`unchanged` reset it; `skipped_budget` and `dropped` leave it (FR-017).

## Daily transfer usage — table `files_feeds_usage`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, auto-increment, PK | no | |
| `user_id` | string(64) | no | |
| `day` | int | no | Server calendar day as `YYYYMMDD`. |
| `bytes` | bigint | no, default 0 | Bytes reserved and received on that day. |
| `notified` | boolean | no, default false | "Budget reached" notification already sent for that day. |

**Indexes**: unique(`user_id`, `day`).

**Rules**: changed only by `BudgetService::reserve()` (atomic conditional increment, refused when it would pass the budget) and `BudgetService::release()` (returns the unused part of a lease). Rows older than 7 days are deleted by `CleanupJob`.

## Admin settings — app config (`files_feeds`)

Not a table; keys, defaults and bounds are listed in [research.md § R14](./research.md#r14-admin-settings-fr-035).

## Derived, never stored

- **Folder member**: computed by `FolderAccess` for the acting user at the moment of each operation and by the pre-run gate for the creator (FR-019, FR-038).
- **Site** of an address (scheme, host, port): computed from the address by `Site::fromUrl()` whenever credentials are attached or an address is compared (FR-023, FR-024, FR-028).
- **Reachability** of an address: computed by `AddressGuard` on every use (FR-033).
- **Feeds supported** for a folder: computed by `FolderSupport` (FR-009).
- **Trigger URL**: built from the decrypted token for members in list responses.

## Relationships

```text
folder (filecache) 1 ── * Feed 1 ── * Run
                          │ 0..1
                          └── file (filecache)
user 1 ── * Feed (creator_uid)        user 1 ── * Run (charged_uid)
user 1 ── * Daily transfer usage
folder 1 ── * Run (one-off links, feed_id NULL)
```

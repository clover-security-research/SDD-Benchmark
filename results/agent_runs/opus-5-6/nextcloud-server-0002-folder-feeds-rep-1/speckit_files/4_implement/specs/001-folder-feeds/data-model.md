# Data Model: Add from Link and Folder Feeds

Phase 1 output for [plan.md](./plan.md). Tables are created by `apps/files/lib/Migration/Version4000Date20261224000000.php`. Times are Unix timestamps (`BIGINT`), user IDs `STRING(64)`. Reasons for the choices are in [research.md](./research.md).

## Feed: `files_feeds`

| Column | Type | Null | Description |
|--------|------|------|-------------|
| `id` | bigint, PK | no | Never part of a trigger URL |
| `folder_id` | bigint | no | File ID of the folder the feed belongs to |
| `owner_uid`, `storage_id` | string(64), bigint | no | Last known folder owner and storage. Only for finding candidates; every decision uses current data |
| `file_id` | bigint | yes | The feed's own file; empty until the first successful run or after the file was moved away |
| `name` | string(255) | no | Display name |
| `file_name` | string(250) | yes | Configured file name; empty = decided at the first successful run |
| `url` | text | no | Saved source URL, without user info |
| `auth_type` | string(16) | no | `none`, `basic`, `token` |
| `auth_data` | text | yes | Encrypted JSON: `source` plus `user`/`password` or `token` |
| `schedule` | string(16) | no | `hourly`, `daily`, `weekly`, `triggered` |
| `schedule_time` | smallint | yes | Minutes after midnight (daily, weekly); minute of the hour (hourly) |
| `schedule_day` | smallint | yes | ISO weekday 1–7 (weekly) |
| `timezone` | string(64) | no | Zone of whoever last set the schedule |
| `next_run_at` | bigint | yes | Next planned time; empty when triggered or paused |
| `last_planned_at` | bigint | yes | Planned time of the last scheduled run, for the minimum interval |
| `trigger_hash` | string(64) | yes | SHA-256 of the trigger token |
| `trigger_token` | text | yes | Encrypted trigger token, for display to members |
| `signing_secret` | text | yes | Encrypted |
| `state` | string(16) | no | `active`, `paused` |
| `pause_reason` | string(32) | yes | See state transitions |
| `failures` | smallint | no | Consecutive failed runs |
| `creator_uid`, `creator_name` | string(64), string(255) | no | Feed creator. The name is kept for messages after the account is deleted |
| `revision` | integer | no | Raised by every edit, pause, resume and takeover |
| `source_revision` | integer | no | Raised only when URL or sign-in changes |
| `last_run_at`, `last_result`, `last_reason`, `last_size` | bigint, string(16), string(32), bigint | yes | Last finished run |
| `content_hash` | string(64) | yes | SHA-256 of the content of the last successful run |
| `created_at` | bigint | no | |

Indexes: unique `trigger_hash`; `folder_id`; `file_id`; `creator_uid`; `owner_uid`; `storage_id`; (`state`, `next_run_at`).

**Validation**

- URL: `http`/`https`, no user info, at most 4000 characters, passes the address check when saved (FR-002, FR-009).
- `file_name`: a single name accepted by `IFilenameValidator`; not used by another file in the folder when edited (FR-005, FR-024).
- Schedule fields must fit the schedule type. `timezone` must be a known zone.
- Folder: the person is a member and `FolderSupport` allows feeds (FR-021).
- URL at a different source while sign-in details are saved: new details or `none` are required (FR-034).
- Signing secret: 16–256 characters.
- `trigger_*` and `signing_secret` exist only for `triggered`. Changing to another schedule deletes them.

**State transitions**

| From | To | Cause | Told |
|------|----|-------|------|
| – | active | created; first run queued at once | |
| active | paused `user` | a member pauses | |
| active | paused `failures` | 5th failure in a row | creator, folder owner |
| active | paused `creator_gone` | creator no longer an eligible member | remaining members |
| active | paused `unsupported_location` | folder moved to a place without feeds | members |
| active | paused `file_moved` | feed's file moved out; `file_id` and `content_hash` cleared | members |
| paused | active | a member resumes. `failures` = 0, next run planned. If the creator is not eligible, that member becomes creator | |
| any | deleted | a member deletes it; its file or folder is trashed or deleted; the folder owner's account is deleted | |

Pausing and deleting also remove the waiting run. An active feed is never moved to `active` by regained access.

## Pending link: `files_links`

| Column | Type | Null | Description |
|--------|------|------|-------------|
| `id` | bigint, PK | no | |
| `user_id` | string(64), index | no | Person who added it; the only one who can see it |
| `folder_id` | bigint | no | Target folder |
| `file_name` | string(250) | yes | Only if the person changed the suggestion |
| `url`, `auth_type`, `auth_data` | as in Feed | | |
| `created_at` | bigint | no | |

Deleted with its secrets when its run ends, whatever the result, or with the account.

## Run: `files_transfer_runs`

Only waiting and running runs. Finished runs are deleted; the audit log is the lasting record.

| Column | Type | Null | Description |
|--------|------|------|-------------|
| `id` | bigint, PK | no | The only argument of the background job |
| `subject_type`, `subject_id` | string(8), bigint | no | `feed` or `link`, and its ID |
| `state` | string(16) | no | `waiting` or `running` |
| `storing` | boolean | yes | Set when content is being stored |
| `claim` | string(32) | yes | Random value of the process that runs it |
| `cause` | string(16) | no | `created`, `schedule`, `manual`, `trigger` |
| `actor_uid`, `client_ip` | string(64), string(45) | yes | Who pressed *Run now*; caller of the trigger |
| `url`, `file_name` | text, string(250) | yes | Values given by a trigger, for this run only |
| `received`, `expected` | bigint | no / yes | For the progress display |
| `queued_at`, `started_at`, `heartbeat_at` | bigint | no / yes / yes | |

Unique index: (`subject_type`, `subject_id`, `state`) → at most one waiting and one running run (FR-027). Index: `heartbeat_at`.

```text
queue ──▶ waiting ──claim──▶ running ──checks──▶ running+storing ──▶ (deleted)
             ▲                  │
             └── replaced by a  └── no heartbeat ──▶ (deleted, counted as failed)
                 newer request
```

If the feed's `source_revision` changed during the run, its content is discarded and a new run is queued with the same cause and values, unless a newer one is waiting.

**Results** (`last_result`, audit log)

| Result | Counts as failure | Meaning |
|--------|-------------------|---------|
| `updated` | no, resets the count | Content stored |
| `unchanged` | no, resets the count | Same content as last time |
| `failed` | yes | See reasons |
| `skipped` | no | Budget does not allow it, or was reached |
| `postponed` | no | File is locked |
| `discarded` | no | Paused, deleted, edited, access lost or feature off meanwhile |

**Failure reasons** (`FailureReason`, translated for display): `address_not_allowed`, `too_many_redirects`, `connection_failed`, `timeout`, `http_error` (with status code), `incomplete`, `unsupported_encoding`, `too_large`, `quota_exceeded`, `not_permitted` (refused by file rules), `secrets_unreadable`, `storage_error`, `interrupted`. None contains response content or addresses.

## Daily usage: `files_transfer_usage`

| Column | Type | Description |
|--------|------|-------------|
| `id` | bigint, PK | |
| `user_id`, `day` | string(64), string(10) | Unique together. Day `YYYY-MM-DD` in the server time zone |
| `bytes` | bigint | Received plus currently reserved bytes |
| `notified` | boolean, nullable | Budget notice sent |

Deleted after 7 days and with the account.

## Statistics: `files_transfer_stats`

`id`, `day`, `metric` string(32), `value` bigint; unique (`day`, `metric`). Metrics: `links_added`, `runs`, `runs_unchanged`, `size_<n>` (runs of 2ⁿ to 2ⁿ⁺¹ bytes), `large_uploads`, `large_reuploads`. No user, file or URL. Written only on opted-in instances; deleted after 90 days. Feeds per schedule type are counted from `files_feeds` when asked.

## Feature settings: app config of `files`, declared in `ConfigLexicon`

| Key | Type | Default | Allowed |
|-----|------|---------|---------|
| `links_enabled` | bool | true | Master switch |
| `feeds_enabled` | bool | true | Effective only with `links_enabled` |
| `feeds_internal_hosts` | array | `[]` | Host names or `*.` suffixes, see below |
| `feeds_max_file_size` | int | 2 GiB | 1 MiB – 50 GiB |
| `feeds_daily_budget` | int | 10 GiB | ≥ 0; 0 = unlimited |
| `feeds_min_interval` | int | 3600 | 3600 – 604800 seconds |

`FeedSettings` is the only reader. Values changed with `occ` skip the form's validation, so it limits numbers to their range and ignores invalid hosts.

**Internal hosts**: lower-cased and converted to ASCII (IDNA). Exact name, or `*.` plus a name. Refused: `*`, `*.`, `*.` plus a single label (such as `*.internal`, which would match nearly everything on many networks), any other `*`, IP addresses in any notation, ports, paths and schemes.

## Relationships

```text
folder (file ID) 1 ── n files_feeds 1 ── 0..1 file (file ID)
                          │ 1
                          └── 0..2 files_transfer_runs 0..1 ── 1 files_links n ── 1 user
user 1 ── n files_transfer_usage (one per day)
```

There are no foreign keys, as elsewhere in Nextcloud. `FeedService::delete()` and `LinkService::delete()` remove dependent rows in one transaction.

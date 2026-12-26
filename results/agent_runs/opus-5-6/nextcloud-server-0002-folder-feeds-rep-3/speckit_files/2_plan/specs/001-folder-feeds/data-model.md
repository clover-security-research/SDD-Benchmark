# Data Model: Add from Link and Folder Feeds

Tables are created by one migration in `apps/files_feeds/lib/Migration`. Entities extend `OCP\AppFramework\Db\Entity`, mappers extend `QBMapper`. Times are Unix seconds (`bigint`). Boolean columns are nullable, as Oracle support requires. No query joins `filecache`, which may be sharded.

## `files_feeds` — Feed

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | Never enough to reach a feed on its own |
| `folder_id` | bigint | Index |
| `owner_uid` | string(64) | Last known folder owner; refreshed on every locate. Index |
| `creator_uid` | string(64) | Budget and access. Index |
| `name` | string(255) | Display name |
| `url` | text | Saved address, no embedded credentials |
| `file_name` | string(250) | The feed's own file name |
| `file_id` | bigint, null | Null until the first successful run, and after resuming from `file_moved` |
| `content_hash` | string(64), null | SHA-256 of the last successful content |
| `auth_type` | string(8) | `none`, `basic`, `token` |
| `auth_origin` | string(512), null | Origin the details belong to |
| `auth_secret` | text, null | Encrypted; contains the origin too |
| `schedule_type` | string(16) | `hourly`, `daily`, `weekly`, `triggered` |
| `schedule_minute` | int, null | Minute of the hour (hourly) or of the day (daily, weekly) |
| `schedule_weekday` | int, null | 1 (Monday) to 7 |
| `timezone` | string(64) | Zone of whoever last set the schedule |
| `next_run_at` | bigint, null | Null for triggered and paused feeds. Index |
| `last_due_at` | bigint, null | Previous slot, for the minimum interval |
| `trigger_hash` | string(64), null | SHA-256 of the token. Unique |
| `trigger_token` | text, null | Encrypted |
| `signing_secret` | text, null | Encrypted |
| `trigger_minute`, `trigger_count` | bigint, int | Per-feed rate limit |
| `paused_reason` | string(32), null | Null means active |
| `paused_at` | bigint, null | |
| `paused_detail` | string(255), null | For example the former creator's display name |
| `failure_count` | int | Consecutive failures |
| `last_run_at`, `last_result`, `last_reason`, `last_size` | | Shown in the Feeds tab |
| `last_access_check_at` | bigint | For the 10-minute sweep |
| `created_at`, `updated_at` | bigint | |

**Rules**

- `name`: 1–255 characters. `file_name`: valid under `IFilenameValidator`, one path component.
- `url`: `http` or `https`, has a host, no user info, at most 4,000 characters.
- `schedule_minute` 0–59 or 0–1439; `schedule_weekday` only for weekly; `timezone` must be known to PHP.
- `trigger_hash` and `trigger_token` are set only for `triggered` feeds, and cleared when the schedule changes. The signing secret is cleared with them.
- An edit that changes the origin must supply new sign-in details or `none`.
- At creation and when the name is edited, `file_name` must be free in the folder and not used by another feed of the folder.

### States

```text
            5 failures / access lost / file or folder moved / member pauses
  active ────────────────────────────────────────────────────────────────▶ paused
     ▲                                                                       │
     └───────────────────────── member resumes ──────────────────────────────┘
  either ── member deletes, file deleted, folder deleted, owner deleted ──▶ (row removed)
```

| `paused_reason` | Set when | On resume |
|---|---|---|
| `manual` | A member pauses | Creator unchanged, unless they no longer have access |
| `failures` | 5 failures in a row | Failure count reset |
| `access_lost` | Creator fails the access check | Resuming member becomes creator; offer a new trigger URL |
| `file_moved` | File left the folder | `file_id` and `content_hash` cleared, so the next run creates a file |
| `folder_unsupported` | Folder moved to unsupported storage | Refused while the folder is unsupported |

Pausing ends waiting runs as `skipped`. Resuming computes the next slot from now. On every resume the current creator's access is checked, whatever the pause reason was.

## `files_feeds_runs` — Run and one-off link

A one-off link is a run without a feed. It carries its own address and sign-in details until it ends.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | The only argument of `ExecuteRunJob` |
| `feed_id` | bigint, null | Null for a link. Index with `state` |
| `folder_id` | bigint | Index |
| `user_id` | string(64) | Person charged. Set again from the feed when claimed |
| `start_reason` | string(16) | `link`, `created`, `schedule`, `user`, `trigger` |
| `started_by` | string(64), null | Member, for `link`, `created` and `user` |
| `client_ip` | string(45), null | For `trigger` |
| `url`, `file_name` | text, string(250), null | For this run only; required for links |
| `auth_type`, `auth_secret` | | Links only |
| `signature_hash` | string(64), null | Unique; rejects repeated signatures |
| `state` | string(16) | `waiting`, `running`, `finished` |
| `claim_token` | string(32), null | Proves the worker still owns the run |
| `running_feed_id` | bigint, null | Unique; set only while running |
| `user_slot` | string(66), null | Unique; set only while running |
| `heartbeat_at` | bigint, null | |
| `expected_bytes`, `received_bytes` | bigint | Progress and accounting |
| `result` | string(16), null | `updated`, `unchanged`, `failed`, `skipped` |
| `reason` | string(32), null | Code below; never free text from the source |
| `content_size` | bigint, null | |
| `created_at`, `started_at`, `finished_at` | bigint | Index on `finished_at` |

`url`, `auth_secret` and `file_name` are cleared as soon as a run finishes. Finished rows are kept for 7 days for statistics and repeat protection, then deleted.

```text
waiting ──claim──▶ running ──▶ finished (updated | unchanged | failed | skipped)
   └── feature off, feed paused, creator without access ──▶ finished (skipped)
```

**Reason codes**: `address_not_allowed`, `unreachable`, `timeout`, `stalled`, `certificate`, `sign_in_refused`, `not_found`, `source_error`, `too_many_redirects`, `incomplete`, `too_large`, `budget`, `name_conflict`, `invalid_name`, `locked`, `quota`, `write_refused`, `access_lost`, `paused`, `feature_off`, `interrupted`, `internal`.

- Only `failed` raises `failure_count`. `updated` and `unchanged` reset it. `skipped` leaves it as it is.
- `access_lost` pauses the feed immediately and is not counted as a failure.
- A scheduled run skipped with `feature_off` stays due, so one catch-up run follows when the feature is back on.

## `files_feeds_usage` — Daily transfer record

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `user_id` | string(64) | Unique together with `day` |
| `day` | int | `YYYYMMDD` in the server's time zone |
| `bytes` | bigint | Received plus reserved |
| `notified` | boolean, null | Budget notification sent that day |

Rows are deleted after 7 days or with the account.

## `files_feeds_uploads` — Re-upload markers

`id`, `marker` (string(64), unique keyed hash of folder ID and name), `uploaded_at`. Written only while telemetry is on; deleted after 48 hours. Totals are kept in app config.

## Settings (app config, `files_feeds`)

| Key | Type | Default | Allowed |
|---|---|---|---|
| `links_enabled` | bool | `true` | Off also turns feeds off |
| `feeds_enabled` | bool | `true` | |
| `internal_hosts` | array | `[]` | Host name, or `*.` plus a suffix; lower case, no port, scheme or IP address. `*`, `*.` and `*.*` are rejected |
| `max_file_size` | int | 2 GiB | 1 MiB to 50 GiB |
| `daily_budget` | int | 10 GiB | 0 (unlimited) or more |
| `min_interval` | int | 3600 | 3600 to 604800 seconds |

`*.example.internal` matches `a.example.internal` and `a.b.example.internal`, but not `example.internal`.

## Clean-up on deletion

| Event | Effect |
|---|---|
| Account deleted | Its owned folders' feeds, its links and its usage rows are deleted. Feeds it created elsewhere are paused |
| Feed deleted | Waiting runs and all secrets are deleted; a running download is discarded before writing. The file stays |
| Folder or feed file deleted | Feed deleted as above; not restored from trash |

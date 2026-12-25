# Data Model: Add from Link and Folder Feeds

## Table `files_feeds` (entity `OCA\Files\Db\Feed`)

| Column | Type | Notes |
|---|---|---|
| id | bigint PK autoinc | |
| kind | string(8) | `feed` or `oneoff` (one-off links deleted after the run) |
| folder_id | bigint | file id of target folder, indexed; path resolved at run time (moves OK) |
| folder_owner | string(64) | storage owner; run writes into this user's storage |
| creator_id | string(64) | indexed; budget charged to this user |
| display_name | string(255) | |
| url | text | no userinfo; query allowed, never logged |
| origin | string(300) | scheme://host:port, used for credential scoping |
| classification | string(8) | `public` / `internal`, re-checked every run |
| file_name | string(255) | sanitised, fixed at creation |
| file_id | bigint null | file maintained by the feed; unique per feed |
| auth_type | string(8) | `none`/`basic`/`token` |
| auth_data | text null | `ICrypto`-encrypted JSON, never returned by API |
| credential_origin | string(300) null | origin the credentials were saved for |
| signing_secret | text null | `ICrypto`-encrypted |
| trigger_token | string(64) null | unique index; only for `triggered` feeds |
| schedule_type | string(10) | hourly/daily/weekly/triggered |
| schedule_time | string(5) null | `HH:MM` |
| schedule_weekday | smallint null | 1–7 |
| paused | bool | default false |
| pause_reason | string(32) null | failures, creator_lost, manual |
| consecutive_failures | smallint | 0–5 |
| next_run | bigint null | indexed; unix time |
| running_since | bigint null | claim marker for no-overlap |
| last_run_at / last_result / last_hash / last_size | bigint / string / string(64) / bigint | result is category or `ok`/`unchanged` |
| created_at / updated_at | bigint | |

Indexes: `(folder_id)`, `(creator_id)`, `(next_run, paused)`, unique `(trigger_token)`, unique `(file_id)` where not null.

State transitions: `active → running → active` (success/unchanged); `running → active` with failures+1; failures = 5 → `paused(failures)`; creator loss → `paused(creator_lost)`; `paused → active` on resume (failures=0, creator=resumer); file deleted or folder deleted → record deleted; master/feeds switch off → record retained, not run.

Validation: URL scheme http/https, no userinfo, address rules; name sanitised via `IFilenameValidator` + strip separators/control/dot-prefix, ≤255; schedule fields consistent with type; interval ≥ admin min.

## Table `files_feed_usage` (entity `FeedUsage`)

| Column | Type | Notes |
|---|---|---|
| user_id | string(64) | |
| day | string(10) | UTC `YYYY-MM-DD` |
| bytes | bigint | |

Primary key `(user_id, day)`. Rows older than 7 days removed daily.

## App config (`ConfigLexicon`)

`feeds_add_from_link_enabled` (bool, true), `feeds_enabled` (bool, true), `feeds_internal_hosts` (array of string), `feeds_max_file_size` (int, 1 MB–50 GB, default 2 GB), `feeds_daily_budget` (int bytes, default 10 GB, 0 unlimited), `feeds_min_interval` (int seconds, 3600–604800, default 3600).

## Non-persistent types
- `FeedFailureReason` enum (see research R14).
- `FeedStartCause`: schedule, run_now(user), trigger(ip), oneoff.
- Events: `FeedCreatedEvent`, `FeedUpdatedEvent(changedFields)`, `FeedDeletedEvent`, `FeedPausedEvent`, `FeedResumedEvent`, `FeedRunEvent(feed, sanitisedUrl, bytes, result, cause)`.

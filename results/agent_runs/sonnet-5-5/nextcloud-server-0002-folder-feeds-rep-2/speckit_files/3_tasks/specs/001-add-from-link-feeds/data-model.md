# Data Model

Entities use the attribute ORM (`OCP\AppFramework\ORM\Attribute\{Entity,Column,Id}`, `Repository` mappers) like `OCA\Files\Db\OpenLocalEditor`. One migration creates the tables. Timestamps are Unix seconds (`bigint`).

## Feed (`files_feeds`)

| Column | Type | Notes |
|---|---|---|
| id | bigint PK auto | |
| folder_id | bigint, index | target folder file id (survives move/rename) |
| owner_uid | string(64) | folder owner at last evaluation |
| creator_uid | string(64), index | person whose budget/permissions apply |
| name | string(255) | display name of the feed |
| url | text | no userinfo; validated `http(s)` |
| network_class | string(16) | `public` \| `internal` (advisory, UI only; re-evaluated on connect) |
| file_name | string(255) | fixed target name, sanitized single segment |
| target_file_id | bigint null | set after first successful run |
| credential_type | string(16) | `none` \| `basic` \| `token` |
| credential_host | string(255) null | host the secret is bound to |
| credential_secret | text null | `ICrypto` ciphertext, never serialised to API |
| signing_secret | text null | `ICrypto` ciphertext; trigger feeds |
| trigger_token | string(64) null, unique | random; only for `trigger` schedule |
| schedule_type | string(16) | `once` \| `hourly` \| `daily` \| `weekly` \| `trigger` |
| schedule_minute / schedule_hour / schedule_weekday | smallint null | daily: hour+minute; weekly: weekday(0–6)+hour+minute |
| next_run | bigint null, index | null for `trigger`/`once`/paused |
| paused | bool | |
| pause_reason | string(32) null | `manual` \| `failures` \| `creator_lost_access` \| `admin` |
| consecutive_failures | smallint | reset on success |
| running_since | bigint null | run claim; stale after 6 h |
| pending_run | bool | one coalesced follow-up run |
| last_run_at | bigint null | |
| last_status | string(32) null | `updated` \| `unchanged` \| `created` \| `failed:<code>` \| `skipped:<code>` |
| last_size | bigint null | |
| last_hash | string(64) null | SHA-256 hex of last fetched content |
| created_at / updated_at | bigint | |

Indexes: `(next_run, paused)`, `(folder_id)`, `(creator_uid)`, unique `(trigger_token)`.

**Validation**: scheme `http|https` only; no userinfo; address guard passes (advisory at write, enforced at connect); `file_name` ≠ empty/`.`/`..`, no `/` `\` NUL/control chars, ≤255; interval ≥ admin minimum (hourly counts as 1 h); target folder is a folder the actor can upload to and not on Team folder/external mount; `trigger` schedule only if feeds allowed; credentials bound to the URL's host.

**State transitions**:

```
create ──► active ──(5 consecutive failures)──► paused[failures] ──resume──► active (failures=0, creator=resumer)
              │ ──(creator lost access / disabled)──► paused[creator_lost_access] ──resume──► active
              │ ──(manual pause)──► paused[manual] ──resume──► active
              │ ──(file deleted / delete)──► removed
once: create ──► run ──► removed (success or failure)
```

## FeedRun (`files_feed_runs`)

Retained 30 days (telemetry, support); audit log carries the authoritative record.

| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| feed_id | bigint, index | not an FK (feed may be deleted first) |
| started_at / finished_at | bigint | |
| start_method | string(16) | `schedule` \| `run_now` \| `trigger` \| `create` |
| started_by | string(64) null | uid for `run_now`; client IP for `trigger` |
| status | string(32) | as `last_status` |
| bytes | bigint | bytes actually downloaded |

## FeedUsage (`files_feed_usage`)

| Column | Type | Notes |
|---|---|---|
| user_id | string(64) | |
| day | int | `YYYYMMDD` (UTC) |
| bytes | bigint | actual bytes downloaded |

Primary key `(user_id, day)`. Rows older than 7 days purged by the scheduler.

## Admin settings (app config `files`, lexicon entries)

| Key | Type | Default | Range |
|---|---|---|---|
| `add_from_link_enabled` | bool | true | master switch |
| `feeds_enabled` | bool | true | |
| `feeds_internal_hosts` | array<string> | `[]` | exact host or `*.suffix`; lowercased, no scheme/port/path |
| `feeds_max_file_size` | int bytes | 2 GB | 1 MB–50 GB |
| `feeds_daily_budget` | int bytes | 10 GB | 0 = unlimited |
| `feeds_min_interval` | int seconds | 3600 | 3600–604800 |

Lowering limits or removing hosts applies on the next run (settings read at run time).

## Relationships
- Feed → folder (`folder_id`), file (`target_file_id`), users (`creator_uid`, `owner_uid`).
- FeedRun → Feed (logical). FeedUsage → user.
- Share/permission state is read from the file/share system at action and run time; it is never copied into feed rows.

# Data Model: Add from Link and Folder Feeds

Tables are created by `apps/files/lib/Migration/Version4000Date20261224120000.php` and mapped with the repo's attribute ORM (`OCP\AppFramework\ORM`), like `OCA\Files\Db\TransferOwnership`.

## Feed — table `files_feeds` (`OCA\Files\Db\Feed`)

| Field (column) | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | Public feed number |
| `trigger_token` | string(512) | `ICrypto`-encrypted 32-char token (FR-030); regenerable |
| `name` | string(255) | Display name (defaults to file name) |
| `url` | text | Saved source URL; no embedded credentials allowed (userinfo rejected) |
| `address_class` | string(16) | `public` / `internal`; informational only, re-evaluated each run |
| `file_name` | string(255) | Target file name (validated plain name) |
| `folder_id` | bigint, idx | File id of the folder (survives move/rename, FR-016) |
| `file_id` | bigint, null, idx | File id once written; deleting the file deletes the feed |
| `owner_id` | string(64), idx | Folder owner; storage/quota context (FR-028) |
| `creator_id` | string(64), idx | Person the feed runs for (budget, access check) |
| `auth_type` | string(16) | `none` / `basic` / `bearer` |
| `auth_origin` | string(300), null | `scheme://host:port` the credentials are bound to |
| `auth_secret` | text, null | `ICrypto`-encrypted JSON credentials; never serialized to clients |
| `signing_secret` | text, null | `ICrypto`-encrypted optional trigger secret; clients see only a boolean |
| `schedule_type` | string(16) | `once` (one-off link), `hourly`, `daily`, `weekly`, `trigger` |
| `schedule_hour`, `schedule_minute` | smallint, null | Daily/weekly time (server default time zone) |
| `schedule_weekday` | smallint, null | 1–7, weekly only |
| `next_run` | bigint, null, idx | Unix time; null for triggered/paused/once-after-run |
| `paused` | bool | Paused by user or lifecycle |
| `pause_reason` | string(32), null | `user`, `failures`, `creator_access`, `account_disabled`, `admin_disabled` |
| `failure_count` | smallint | Consecutive failures; reset on success; ≥5 pauses (FR-014) |
| `status` | string(16) | `idle`, `queued`, `running` |
| `progress_bytes`, `expected_bytes` | bigint, null | For the placeholder progress |
| `last_run_at` | bigint, null | |
| `last_result` | string(16), null | `updated`, `unchanged`, `failed`, `skipped` |
| `last_error` | string(255), null | User-safe reason; sanitized |
| `last_size` | bigint, null | Bytes |
| `last_hash` | string(64), null | SHA-256 of last content |
| `created_at`, `updated_at` | bigint | |

**Relationships**: `folder_id`/`file_id` reference `filecache`; `owner_id`/`creator_id` reference users (no DB FK, per Nextcloud convention). Index `(paused, schedule_type, next_run)` for the dispatcher; index `(folder_id)` for the Feeds tab; index `(file_id)` for deletion cleanup.

**Validation rules**
- `url`: scheme `http`/`https` only; no userinfo; parses to a host; passes `AddressGuard`.
- `file_name`: non-empty, ≤255, no `/`, `\`, NUL/control chars, not `.`/`..`; passes the server filename validator.
- `schedule_*`: type-specific fields required; hourly/daily/weekly effective interval ≥ admin minimum.
- Edit that changes origin of `url` ⇒ `auth_type=none`, `auth_origin`/`auth_secret` cleared (FR-013).
- Create/update require Upload **and** Update permission (FR-017); one-off links need Upload only.

**State transitions**

```text
create ──► queued ──► running ──► idle (updated | unchanged)
                          │
                          ├─ fail (failure_count+1) ──► idle
                          │        └─ count = 5 ──► paused(failures) + notify creator & owner
                          ├─ skipped (budget) ──► idle + notify creator
                          └─ creator lost access ──► paused(creator_access) + notify members
paused ──resume by member (creator := member, failure_count := 0)──► queued
once:  create ──► run ──► row deleted after the run (success or failure)
file deleted ──► feed deleted      creator account deleted ──► creator := owner (or feed deleted if owner deleted)
```

## One-off link
A `Feed` with `schedule_type = once`; removed after its run (retention assumption). Its progress/status is what the UI placeholder reads.

## Daily usage record — table `files_feed_usage` (`OCA\Files\Db\FeedUsage`)

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `user_id` | string(64) | Person charged (creator / link adder) |
| `day` | integer (YYYYMMDD, UTC) | |
| `bytes` | bigint | Reserved + actual bytes |

Unique index `(user_id, day)`. Reservation is one conditional `UPDATE` (see research R9). Rows older than 7 days removed by `CleanupFeedUsageJob`.

## Run (not persisted)
Value object passed to `FeedRunner`: `feedId`, `startedBy` (`schedule` | `user:<uid>` | `trigger:<ip>`), optional `overrideUrl`, `overrideName`. Result is written to the Feed's last-run fields and emitted as `FeedRunFinishedEvent` (audit log is the history).

## Settings (app config, `files` app, via `ConfigLexicon`)

| Key | Type | Default | Range |
|---|---|---|---|
| `feeds_allow_link` | bool | true | — |
| `feeds_allow_feeds` | bool | true | — |
| `feeds_internal_hosts` | array of string | [] | each entry host or `*.suffix` |
| `feeds_max_file_size` | int bytes | 2 GiB | 1 MiB – 50 GiB |
| `feeds_daily_budget` | int bytes | 10 GiB | 0 (unlimited) or ≥ 1 |
| `feeds_min_interval` | int seconds | 3600 | 3600 – 604800 |

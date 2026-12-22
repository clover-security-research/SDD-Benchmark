# Data Model: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by one migration in the Files app (`apps/files/lib/Migration/Version4000Date20261212000000.php`) and accessed through `OCP\AppFramework\Db\Entity` + `QBMapper` classes in `apps/files/lib/Db/`. Table names exclude the instance prefix (`oc_`). Timestamps are Unix seconds (`BIGINT`). Columns marked **secret** hold `ICrypto::encrypt()` ciphertext and are never serialised into API responses, Activity, audit entries or logs.

---

## 1. Feed — table `files_feeds` (entity `OCA\Files\Db\Feed`, mapper `FeedMapper`)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, autoincrement, PK | no | Internal id; never part of the trigger address. |
| `folder_id` | bigint | no | File id of the target folder. Stays valid across moves/renames (FR-032). Indexed. |
| `owner_id` | string(64) | no | Folder owner (storage owner). Notified on 5 failures. |
| `creator_id` | string(64) | no | Responsible person; runs are authorised as this user; budget is charged to this user. Indexed. |
| `name` | string(255) | no | Display name (defaults to the file name). |
| `source_url` | text | no | Saved source address, `http`/`https` only, no embedded user-info. |
| `file_id` | bigint | yes | File maintained by the feed; `null` until the first successful write. Indexed (unique where not null). |
| `file_name` | string(255) | no | Desired file name (FR-004, FR-012). After the first write it mirrors the current name of `file_id`. |
| `auth_type` | string(16) | no | `none` \| `basic` \| `token`. |
| `auth_secret` | text | yes | **secret** – JSON `{"user","password"}` or `{"token"}` encrypted. `null` when `auth_type = none`. |
| `signing_secret` | text | yes | **secret** – optional HMAC secret (FR-023). |
| `trigger_token_hash` | string(64) | yes | `sha256` hex of the trigger token; unique index; lookup key for the trigger endpoint. Set only while `schedule_type = triggered`; generated when a feed becomes triggered, cleared when it stops being triggered. |
| `trigger_token` | text | yes | **secret** – encrypted token so members can copy the address again (FR-020, FR-037). |
| `schedule_type` | string(16) | no | `hourly` \| `daily` \| `weekly` \| `triggered`. |
| `schedule_minute` | smallint | no | 0–59. Hourly: minute of creation. |
| `schedule_hour` | smallint | yes | 0–23 for `daily`/`weekly`. |
| `schedule_weekday` | smallint | yes | 1 (Mon) – 7 (Sun), ISO-8601, for `weekly`. |
| `timezone` | string(64) | no | Creator's time zone at the time they became creator (`core/timezone`, else instance default). |
| `next_run_at` | bigint | yes | Next due time; `null` for `triggered` and paused feeds. Indexed together with `paused`. |
| `paused` | bool | no | Default `false`. |
| `pause_reason` | string(32) | yes | See *Pause reasons*. |
| `fail_count` | smallint | no | Consecutive failures; reset by `updated`/`unchanged` results and by resume. |
| `run_state` | string(16) | no | `idle` \| `running`. |
| `run_heartbeat` | bigint | yes | Last progress time of the current run (stale after 10 min). |
| `run_pending` | bool | no | A `RunFeed` job is queued (at most one, FR-019 edge case). |
| `last_run_at` | bigint | yes | |
| `last_result` | string(32) | yes | See *Run results*. |
| `last_error` | string(255) | yes | Human-readable, translated at render time from the result code; never contains secrets or full URLs with query. |
| `last_size` | bigint | yes | Bytes of the last successful download (used as expected size for the budget check). |
| `last_content_hash` | string(64) | yes | SHA-256 of the last successful content (FR-010). |
| `created_at` | bigint | no | |
| `updated_at` | bigint | no | |

**Indexes**: `files_feeds_folder` (`folder_id`), `files_feeds_creator` (`creator_id`), `files_feeds_file` (`file_id`), `files_feeds_due` (`paused`, `next_run_at`), unique `files_feeds_token` (`trigger_token_hash`).

### Validation rules

- `source_url`: absolute URL, scheme `http`/`https`, host present, no user-info, length ≤ 4000; must pass `AddressGuard` at save time (FR-003) – and again at every run (FR-026).
- `file_name`: `IFilenameValidator::validateFilename()` must pass; no `/` or `\`; not `.`/`..`.
- `schedule_*`: the interval implied by `schedule_type` (hourly = 3600 s, daily = 86400 s, weekly = 604800 s) must be ≥ `feeds_min_interval`; `triggered` is always allowed (FR-008).
- `auth_type = basic` requires non-empty user and password; `token` requires a non-empty token.
- Folder: creator must have create + update permission on it, not team folder, not external storage, not federated, no per-user-key encryption (FR-028, FR-033).

### Edit rules (FR-015, FR-017)

| Change by member M (≠ creator) | Sign-in | Creator afterwards |
|---|---|---|
| Path changed, same (scheme, host, port), sign-in fields empty | kept | **M** |
| Source (scheme/host/port) changed, no new sign-in given | **request refused** (`auth_required`) unless M chooses `none` or enters new details | **M** |
| New sign-in entered / `none` chosen | replaced / cleared | **M** |
| File name changed | kept | **M** |
| Display name, schedule changed | kept | unchanged |
| Signing secret set/replaced/removed | kept | unchanged |

When the creator changes, `timezone` is refreshed from the new creator and `next_run_at` recomputed.

### State transitions

```text
                 create (first run queued)
                         │
                         ▼
   ┌──────────────► ACTIVE ◄──────────────────────────┐
   │   resume by M      │   (run_state idle ⇄ running) │
   │ (M becomes creator,│                              │
   │  fail_count = 0)   │ pause by member              │
   │                    │ 5th consecutive failure      │
   │                    │ creator lost access / disabled / deleted
   │                    │ folder trashed / file moved out
   │                    ▼                              │
   └────────────────  PAUSED  ─────────────────────────┘
                         │
      delete by member / feed file deleted / folder permanently deleted
                         ▼
                      DELETED (row removed)
```

- The master switch (`link_import_enabled`) or `feeds_enabled` being off does **not** change state; the scheduler and trigger endpoint simply skip feeds while off (spec Assumptions), and `next_run_at` keeps advancing so feeds don't burst when switched back on.
- `PAUSED` feeds never run and their trigger address answers 404 (FR-022).

### Pause reasons

`manual`, `failures`, `creator_lost_access`, `folder_trashed`, `file_moved_out`.

### Run results (`last_result`)

`updated`, `unchanged`, `failed:<code>` with `<code>` ∈ `unreachable` (address rules / DNS / connect), `too_many_redirects`, `http_error` (4xx/5xx), `auth_rejected` (401/403), `too_large`, `no_space`, `file_locked`, `forbidden` (access control / permissions on write), `name_conflict`, `invalid_name`, `internal`; `skipped:budget`, `paused:lost_access`.

`updated` and `unchanged` reset `fail_count`; `failed:*` increments it; `skipped:budget` and `paused:*` leave it unchanged.

---

## 2. One-off link download — table `files_link_imports` (entity `LinkImport`, mapper `LinkImportMapper`)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | Returned to the requester to poll progress. |
| `user_id` | string(64) | no | Requesting user; budget is charged to them; only they can read the row. |
| `folder_id` | bigint | no | Target folder. |
| `source_url` | text | no | Same validation as a feed. |
| `file_name` | string(255) | no | Requested/suggested name; final "keep both" name decided at write time. |
| `auth_type` | string(16) | no | `none` \| `basic` \| `token`. |
| `auth_secret` | text | yes | **secret**. |
| `status` | string(16) | no | `queued` → `running` → (`done` \| `failed`). |
| `bytes_total` | bigint | yes | Announced size, if any. |
| `bytes_done` | bigint | no | Updated at most every 2 s / 1 MiB. |
| `result_file_id` | bigint | yes | Set on success so the UI can replace the placeholder. |
| `error_code` | string(32) | yes | Same codes as feed run failures. |
| `created_at` | bigint | no | |
| `updated_at` | bigint | no | Rows in `done`/`failed` are deleted after the UI fetched the final state or after 1 h, whichever first; `queued`/`running` rows older than 24 h are failed and removed by housekeeping. |

Never listed in the Feeds tab. Secrets are wiped (`auth_secret = null`) as soon as the download ends.

---

## 3. Daily transfer usage — table `files_feed_usage` (entity `FeedUsage`, mapper `FeedUsageMapper`)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `user_id` | string(64) | no | Person charged (feed creator or link requester). |
| `day` | integer | no | `YYYYMMDD` in UTC. |
| `bytes` | bigint | no | Bytes reserved/transferred that day. |

Unique index `files_feed_usage_ud` (`user_id`, `day`). Reservation is a conditional atomic `UPDATE` (see research R4). Rows with `day` older than 7 days are deleted by the scheduler (FR-035).

---

## 4. Feed run (not persisted as a table)

A run is represented by the `RunFeed` job argument and its outcome:

| Field | Source |
|---|---|
| `feedId` | job argument |
| `start` | `schedule` \| `manual` \| `trigger` \| `create` |
| `actor` | user id for `manual`/`create` |
| `ip` | client IP for `trigger` |
| `url` / `name` | optional per-run overrides from a trigger call (already validated at call time and re-validated at run time) |
| `bytes`, `result` | determined by the runner |

The outcome is written to the feed's `last_*` fields, an Activity event (only for `updated`), a notification (failures, pauses, budget) and one audit entry per run (FR-039).

---

## 5. Feed settings (app config, `files` app; declared in `ConfigLexicon`)

| Key | Type | Default | Range / rule |
|---|---|---|---|
| `link_import_enabled` | bool | `true` | Master switch for both features. |
| `feeds_enabled` | bool | `true` | Effective only when the master switch is on. |
| `feeds_internal_hosts` | array<string> | `[]` | Each entry: host name or `*.` + host name; lower-cased, IDN to ASCII, trailing dot removed; no IPs/CIDR/ports/wildcards elsewhere. |
| `link_import_max_size` | int (bytes) | 2 147 483 648 | 1 048 576 – 53 687 091 200 |
| `link_import_daily_budget` | int (bytes) | 10 737 418 240 | ≥ 0; 0 = unlimited |
| `feeds_min_interval` | int (seconds) | 3600 | 3600 – 604800 |

---

## Relationships

```text
Folder (filecache, folder_id) 1 ── * Feed * ── 1 User (creator_id)
Feed 0..1 ── 1 File (filecache, file_id)
User 1 ── * FeedUsage (per day)
User 1 ── * LinkImport ── 1 Folder
```

No foreign keys to `filecache`/`users` (Nextcloud convention); consistency is maintained by the lifecycle listener and scheduler housekeeping.

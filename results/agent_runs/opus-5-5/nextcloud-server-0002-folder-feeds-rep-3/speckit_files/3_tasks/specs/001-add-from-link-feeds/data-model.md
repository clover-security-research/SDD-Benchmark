# Data Model: Add from Link and Folder Feeds

**Feature**: `001-add-from-link-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Persistence uses the Nextcloud database abstraction (`OCP\AppFramework\Db\Entity` / `QBMapper`), created by a
Files app migration `apps/files/lib/Migration/Version4000Date20261212000000.php` (app version bump in
`apps/files/appinfo/info.xml`). Table names are prefixed `oc_` at runtime and kept ≤ 27 characters
(Oracle limit enforced by the migration checker).

---

## 1. Feed — table `files_feeds`

One row per folder feed **and** per pending one-off link (`kind` distinguishes them; one-off rows are deleted
after their run, see §1.5). Sharing the table lets the fetch/runner/notification code operate on one entity.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint, autoincrement, PK | no | |
| `kind` | string(16) | no | `feed` \| `link` |
| `name` | string(255) | no | Display name (feeds); for links = target file name |
| `folder_id` | bigint | no | File ID of the target folder (follows moves/renames) |
| `owner_uid` | string(64) | no | Folder owner (storage owner) at creation; used for cleanup and notifications |
| `creator_uid` | string(64) | **yes** | Current creator (runs on their behalf, budget charged); `NULL` after account deletion |
| `creator_display_name` | string(255) | no | Snapshot for messages when `creator_uid` is `NULL` |
| `url` | text | no | Normalised URL (R4); never contains userinfo |
| `url_origin` | string(300) | no | `scheme://host:port` of `url` |
| `network` | string(16) | no | `public` \| `internal` — result of last address check (informational only, never trusted for enforcement) |
| `file_name` | string(255) | no | Configured file name |
| `file_id` | bigint | yes | File ID of the feed's file once written; `NULL` until first write / after it left the folder |
| `auth_type` | string(16) | no | `none` \| `basic` \| `token` |
| `credentials` | text | yes | `ICrypto`-encrypted JSON `{user,password}` or `{token}` |
| `credentials_origin` | string(300) | yes | Origin the credentials are bound to |
| `signing_secret` | text | yes | `ICrypto`-encrypted (feeds only) |
| `trigger_token` | text | yes | `ICrypto`-encrypted token (schedule `trigger` only) |
| `trigger_token_hash` | string(64) | yes | SHA-256 hex of token, **unique index** |
| `schedule_type` | string(16) | yes | `hourly` \| `daily` \| `weekly` \| `trigger`; `NULL` for links |
| `schedule_time` | smallint | yes | Minutes after midnight (daily/weekly) |
| `schedule_weekday` | smallint | yes | 1–7 ISO weekday (weekly) |
| `next_run_at` | bigint | yes | Unix ts; `NULL` for trigger/paused/links |
| `paused` | smallint (bool) | no | default 0 |
| `pause_reason` | string(32) | yes | `user` \| `failures` \| `access_lost` \| `creator_deleted` \| `creator_disabled` |
| `failure_count` | smallint | no | Consecutive failures, default 0 |
| `run_state` | string(16) | no | `idle` \| `queued` \| `running`, default `idle` |
| `run_started_at` | bigint | yes | For stale-run recovery |
| `run_pending` | smallint (bool) | no | Coalesced follow-up request flag, default 0 |
| `pending_origin` | text | yes | JSON of the latest coalesced request (origin, actor/IP, override url/name) |
| `last_run_at` | bigint | yes | |
| `last_run_status` | string(32) | yes | see Run result enum (§3) |
| `last_run_error` | string(32) | yes | Failure reason code (§3) |
| `last_run_http_status` | smallint | yes | |
| `last_run_bytes` | bigint | yes | |
| `last_content_hash` | string(64) | yes | SHA-256 hex of last **successful** content |
| `created_at` | bigint | no | |
| `updated_at` | bigint | no | |

**Indexes**: `(folder_id)`, `(creator_uid)`, `(owner_uid)`, `(file_id)`, `(paused, schedule_type, next_run_at)`
for the scheduler, unique `(trigger_token_hash)`.

### 1.1 Validation rules

| Field | Rule | Source |
|---|---|---|
| `url` | `http`/`https`; host present; no userinfo; ≤ 2048 chars; IDN → ASCII; passes address check at save | FR-001, FR-030, edge cases |
| `file_name` | `IFilenameValidator::validateFilename()` after sanitising suggestions; no `/`, `\`, `..`; not hidden/forbidden | FR-003, FR-014 |
| `name` (display) | 1–255 chars, trimmed | FR-010 |
| `schedule_type` | must be ≥ admin `feeds_min_interval` (`hourly`=3600, `daily`=86400, `weekly`=604800; `trigger` always allowed) | FR-011 |
| `schedule_time` | 0–1439 | FR-010 |
| `schedule_weekday` | 1–7 | FR-010 |
| `auth_type` + credentials | `basic` requires user (password may be empty); `token` requires non-empty token; ≤ 4096 bytes each | FR-016 |
| `signing_secret` | 16–256 chars when set | FR-025 |
| folder | creator has `PERMISSION_CREATE`; storage is a local home storage (not external, group folder, federated); not via public link session | FR-015, FR-020 |

### 1.2 Credential retention on edit (FR-017)

```
input.auth_type == 'none'                       → credentials := NULL, credentials_origin := NULL
input has new credentials                       → credentials := encrypt(new), credentials_origin := origin(input.url)
input.credentials empty AND origin(input.url) == credentials_origin → keep
input.credentials empty AND origin changed      → credentials := NULL, auth_type := 'none',
                                                  response flag credentialsDiscarded = true
```

### 1.3 State transitions

```
                 create (first run queued)
                         │
                         ▼
   ┌──────────────► ACTIVE ───────── pause (user) ─────────► PAUSED(user)
   │                  │  ▲                                        │
   │   5th consecutive│  │ success resets failure_count           │
   │       failure    ▼  │                                        │
   │               PAUSED(failures)                               │
   │                  │                                           │
   │   creator lost access / disabled / deleted ──► PAUSED(access_lost|creator_disabled|creator_deleted)
   │                  │                                           │
   └──── resume (by member M: creator_uid := M, failure_count := 0, next_run_at recomputed) ◄───┘

 ACTIVE/PAUSED ── feed file deleted / folder deleted / folder owner deleted / delete action ──► (row deleted)
```

Run state (orthogonal, per feed): `idle → queued → running → idle`; a run request while `queued|running`
sets `run_pending = 1`; on finish with `run_pending = 1` → `queued` (once) and `run_pending = 0`.
Transitions use conditional `UPDATE … WHERE id = ? AND run_state = ?` (compare-and-set) — FR-021.

Feature switches (FR-050, US7-1/2): when `feeds_link_enabled` = false, or `feeds_enabled` = false for
`kind = feed`, the scheduler selects nothing and the runner exits early **without** changing `paused`
("paused-in-place"); re-enabling resumes them automatically.

### 1.4 API representation (FR-056)

Never includes `credentials`, `signing_secret`, `trigger_token_hash`, `pending_origin`, `last_content_hash`.
Includes `authType`, `hasCredentials`, `hasSigningSecret`, and `triggerUrl` (decrypted, members only). See
[contracts/ocs-api.md](./contracts/ocs-api.md#feed-object).

### 1.5 One-off link (`kind = link`)

Same columns; `schedule_*`, `trigger_*`, `signing_secret`, `next_run_at`, `file_id` unused. Created by
*Add from link*, run once by `LinkDownload` job, then the row is **deleted** together with its credentials
(FR-007) whether the run succeeded or failed. The frontend polls the row's status while it exists; after
completion the outcome is delivered by notification and the status endpoint returns the final state for
10 minutes via a short-lived cache entry (`ICacheFactory`, key `files_feeds_link_<id>`), so a polling client
can still observe it.

---

## 2. Daily transfer usage — table `files_feeds_usage`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint autoincrement PK | no | |
| `user_id` | string(64) | no | |
| `day` | string(10) | no | `YYYY-MM-DD` in instance default time zone |
| `bytes_used` | bigint | no | default 0 |
| `bytes_reserved` | bigint | no | default 0 |

Unique `(user_id, day)`. Rows older than 7 days deleted by `FeedHousekeeping` (spec "Budget day boundary").

**Rules** (FR-051, US7-3/4, SC-008):
- Reserve: `r = content_length ?? min(max_file_size, budget - used - reserved)`; conditional update
  `bytes_used + bytes_reserved + r <= budget`; on failure → run `skipped` / `budget_reached`.
- During download: abort when `received > r` (unknown size) or `received > content_length` (lying source) or
  `received > max_file_size`.
- Settle: `bytes_reserved -= r; bytes_used += received` (also on abort/failure).
- `budget = 0` → unlimited; reservation skipped, usage still recorded for statistics.

---

## 3. Run (not persisted as its own table)

Runs are represented by the `last_run_*` columns of the feed, by audit log entries and activity/notifications.
A per-run value object `OCA\Files\Service\Feed\RunRequest` / `RunResult` is used in code.

**RunRequest**: `feedId`, `origin` (`create` \| `schedule` \| `user` \| `trigger`), `actorUid` (for `user`),
`clientIp` (for `trigger`), `overrideUrl?`, `overrideName?`, `signatureValid` (bool).

**RunResult**:

| Field | Values |
|---|---|
| `status` | `updated` \| `created` \| `unchanged` \| `failed` \| `skipped` |
| `error` (when failed/skipped) | `address_not_allowed`, `http_status`, `too_large`, `budget_reached`, `timeout`, `connection`, `too_many_redirects`, `quota`, `file_in_use`, `permission`, `access_control`, `invalid_name`, `name_conflict`, `access_lost`, `internal` |
| `httpStatus` | int? |
| `bytes` | int (received) |
| `effectiveUrl` | redacted for audit (query values → `***`, userinfo removed) |
| `fileId` | int? |

`failed` increments `failure_count` (5 → pause, FR-018). `skipped` (budget, feature off) and `access_lost`
(pauses directly) do not count toward the failure streak. `updated|created|unchanged` reset it.

---

## 4. Admin settings (app config, `apps/files/lib/ConfigLexicon.php`)

| Key | Type | Default | Range / rule |
|---|---|---|---|
| `feeds_link_enabled` | bool | `true` | master switch |
| `feeds_enabled` | bool | `true` | effective only if master on |
| `feeds_internal_hosts` | array<string> | `[]` | each `host` or `*.domain`; lowercase, IDN→ASCII; no IP literals with wildcards; no bare `*`; ≤ 100 entries |
| `feeds_max_file_size` | int (bytes) | 2147483648 | 1 MiB … 50 GiB |
| `feeds_daily_budget` | int (bytes) | 10737418240 | ≥ 0; 0 = unlimited |
| `feeds_min_interval` | int (seconds) | 3600 | one of 3600, 86400, 604800 (maps to schedule types) |
| `feeds_stats_*` | int | 0 | anonymous aggregate counters (FR-057) |

---

## 5. Relationships

```
Folder (filecache fileid) 1 ──── * Feed (folder_id)
User (creator)           1 ──── * Feed (creator_uid)         [nullable after deletion]
User (owner)             1 ──── * Feed (owner_uid)           [cascade delete on owner deletion]
Feed                     1 ──── 0..1 File (file_id)          [feed deleted when file deleted]
User                     1 ──── * TransferUsage (user_id)    [7-day retention]
```

No foreign keys (Nextcloud convention); integrity maintained by listeners (R11) and `FeedHousekeeping`
(orphaned `folder_id` → delete feed, spec "Folder no longer exists").

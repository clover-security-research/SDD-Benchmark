# Data Model: Add from Link and Folder Feeds

**Feature**: `001-folder-feeds` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Persistence: three new tables, created by one migration in `apps/files/lib/Migration/` (`Version36000Date20261212000000`, `SimpleMigrationStep`). Entities extend `OCP\AppFramework\Db\Entity`, and mappers extend `QBMapper`. Admin settings are app config values (see [contracts/admin-settings.md](./contracts/admin-settings.md)).

Timestamps are Unix seconds (`BIGINT`). Text lengths respect Oracle limits (≤ 4000 for `STRING`; longer values use `TEXT`).

---

## Feed — table `files_feeds`

Holds both persistent feeds (`kind = 'feed'`) and one-off Add from link downloads (`kind = 'oneoff'`). The two share one run pipeline (R6). One-offs are never listed in the Feeds tab and are deleted after their run.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT autoincrement | no | PK |
| `kind` | STRING(16) | no | `feed` \| `oneoff` |
| `display_name` | STRING(255) | no | Feed name; for one-offs the file name |
| `folder_id` | BIGINT | no | File ID of target folder (stable across move/rename) |
| `folder_owner_uid` | STRING(64) | no | Refreshed on every run from `$folder->getOwner()` |
| `creator_uid` | STRING(64) | no | User the feed runs as; changes on takeover |
| `url` | TEXT | no | Saved source URL (no userinfo) |
| `network_class` | STRING(16) | no | `public` \| `internal`, from the last address check |
| `file_name` | STRING(255) | no | Target file name (validated, FR-014/FR-020) |
| `file_id` | BIGINT | yes | Feed's file once written |
| `auth_type` | STRING(16) | no | `none` \| `basic` \| `bearer` |
| `auth_secret` | TEXT | yes | `ICrypto::encrypt(json{username,password}` or `json{token})` |
| `signing_secret` | TEXT | yes | Encrypted HMAC secret |
| `trigger_token` | TEXT | yes | Encrypted token (displayed to members) |
| `trigger_token_hash` | STRING(64) | yes | `sha256(token)`, compared with `hash_equals` |
| `schedule_type` | STRING(16) | no | `hourly` \| `daily` \| `weekly` \| `triggered` \| `once` (one-offs) |
| `schedule_time` | STRING(5) | yes | `HH:MM` for daily/weekly; minute offset `:MM` stored as `00:MM` for hourly |
| `schedule_weekday` | SMALLINT | yes | ISO 1 (Mon) – 7 (Sun) for weekly |
| `next_run_at` | BIGINT | yes | Null for triggered/once/paused |
| `paused` | BOOLEAN | no | default false |
| `paused_reason` | STRING(32) | yes | `user` \| `failures` \| `creator_lost_access` \| `creator_deleted` \| `folder_missing` |
| `failure_count` | INT | no | Consecutive failures; reset on success or resume |
| `last_run_at` | BIGINT | yes | |
| `last_result` | STRING(32) | yes | see *Run result codes* |
| `last_size` | BIGINT | yes | Bytes of the last successful download |
| `last_fingerprint` | STRING(64) | yes | SHA-256 hex of last successful content |
| `progress_bytes` | BIGINT | yes | Live progress for running one-offs (updated ≥ every 1 MiB / 1 s) |
| `progress_total` | BIGINT | yes | Announced size, if any |
| `run_token` | STRING(32) | yes | Per-feed run claim (R6) |
| `run_started_at` | BIGINT | yes | Claim timestamp; stale after 6 h |
| `created_at` | BIGINT | no | |
| `updated_at` | BIGINT | no | |

**Indexes**: `files_feeds_folder (folder_id, kind)`, `files_feeds_creator (creator_uid)`, `files_feeds_file (file_id)`, `files_feeds_due (paused, next_run_at)`, `files_feeds_owner (folder_owner_uid)`.

### Validation rules

- `url`: `http`/`https` only, no userinfo, ≤ 2048 chars, passes `AddressPolicy` at create/edit and at every run/hop (FR-006–FR-008).
- `display_name`: 1–255 chars after trimming.
- `file_name`: rules in research R5. Unique per folder is **not** enforced (two feeds may target the same name; the second write updates in place only when it is that feed's own `file_id`; otherwise `getNonExistingName`).
- `schedule_*`: must be consistent with `schedule_type`. The period must be ≥ the admin's `feeds_min_interval` (except `triggered`) (FR-017).
- `auth_type = basic` requires a non-empty username. `bearer` requires a non-empty token.
- Creation of `kind = feed` requires: feeds enabled, the actor has feed rights, the folder is not Team/external (FR-004).
- `signing_secret`: 16–256 chars when set.

### Credential retention on edit (FR-023, US3 AS2/AS3)

| Edit input | Origin (scheme/host/port) unchanged | Origin changed |
|---|---|---|
| auth fields omitted | keep saved | **clear** (`auth_type=none`), response `credentials_cleared: true` |
| `auth_type: none` | clear | clear |
| new credentials | replace | replace |

`signing_secret`: omitted → keep; `""` → remove; value → replace. It is independent of the URL.

### State transitions (kind = feed)

```text
                create (runs immediately)
                        │
                        ▼
   ┌──────────────► ACTIVE ──── run success ──► ACTIVE (failure_count = 0)
   │                 │  │
   │ resume          │  └─ run failure ──► ACTIVE (failure_count++)
   │ (reset count;   │                       │
   │  takeover if    │                       └─ failure_count == 5 ──► PAUSED(failures)
   │  reason is      │
   │  creator_*)     ├─ user pause ──────────────────────────────────► PAUSED(user)
   │                 ├─ creator check fails (event or pre-run) ──────► PAUSED(creator_lost_access)
   │                 ├─ creator deleted ─────────────────────────────► PAUSED(creator_deleted)
   │                 └─ folder not resolvable at run ────────────────► PAUSED(folder_missing)
   │                                                                      │
   └──────────────────────────────────────────────────────────────────────┘

   any state ── member deletes feed ──► (deleted; file kept)
   any state ── feed's file deleted ──► (deleted)
```

Failures that do **not** increment `failure_count`: `budget_reached` (skipped run, notified instead) and `feature_disabled` (dropped run).

### One-off lifecycle

`queued → running → (success | failed)`. When the run ends, `last_result`, `last_run_at` and `file_id` are set and the notification is sent. The row is kept for 1 h so the dialog/placeholder can poll the final status, and `FeedCleanupJob` then deletes it. One-offs are never paused, never scheduled and never listed.

---

## Run request — table `files_feed_runs`

A pending or running request to run a feed. The row is deleted when the run finishes. Run history lives in the audit log (FR-039), and the latest outcome is on the Feed row.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT autoincrement | no | PK |
| `feed_id` | BIGINT | no | FK (logical) → `files_feeds.id`, deleted with feed |
| `started_by` | STRING(16) | no | `create` \| `schedule` \| `manual` \| `trigger` |
| `actor_uid` | STRING(64) | yes | User for `create`/`manual` |
| `client_ip` | STRING(45) | yes | Caller IP for `trigger` |
| `override_url` | TEXT | yes | Trigger `url` for this run only (already origin- and address-checked at enqueue, and checked again at run) |
| `override_name` | STRING(255) | yes | Trigger `name` for this run only |
| `requested_at` | BIGINT | no | |

**Index**: `files_feed_runs_feed (feed_id, requested_at)`.

**Coalescing**: no new row if a row for the feed with `override_url IS NULL AND override_name IS NULL` and the same `started_by` already exists. There is a cap of 10 pending rows per feed.

### Run result codes (`files_feeds.last_result`, notifications, audit)

`updated`, `unchanged`, `created`, `failed_address`, `failed_http_status`, `failed_connect`, `failed_too_large`, `failed_redirects`, `failed_name`, `failed_locked`, `failed_quota`, `failed_permission`, `failed_folder_missing`, `budget_reached`, `creator_lost_access`, `feature_disabled`.

---

## Daily usage — table `files_feed_usage`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT autoincrement | no | PK |
| `user_id` | STRING(64) | no | Person charged (feed creator / link adder) |
| `day` | INT | no | `Ymd` in instance default time zone |
| `bytes` | BIGINT | no | default 0 |

**Unique**: `files_feed_usage_uday (user_id, day)`.
**Rules**: Atomic per-chunk reservation (`bytes + n <= budget`), see research R7. Rows with `day < today − 7` are deleted daily (FR-034). Rows are deleted for a user on `UserDeletedEvent`.

---

## Feed settings (app config, not a table)

See [contracts/admin-settings.md](./contracts/admin-settings.md). There are six `ConfigLexicon` entries: two switches, the internal hosts list, max file size, daily budget and minimum interval.

---

## Relationships

```text
User (creator_uid) 1 ── * Feed * ── 1 Folder (folder_id → filecache.fileid)
Feed 1 ── 0..1 File (file_id → filecache.fileid)
Feed 1 ── * Run request
User (user_id) 1 ── * Daily usage (≤ 8 rows each)
```

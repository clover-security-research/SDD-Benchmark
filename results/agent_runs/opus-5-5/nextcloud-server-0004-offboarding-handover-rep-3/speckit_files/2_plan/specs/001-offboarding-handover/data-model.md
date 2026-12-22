# Data Model: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All tables are created by one migration `apps/offboarding/lib/Migration/Version1000Date2026121200000.php` and accessed through `QBMapper` entities in `apps/offboarding/lib/Db/`. Table names are at most 27 characters with the `oc_` prefix excluded (Oracle limit), and index names are unique and short. Times are stored as Unix timestamps (`BIGINT`) unless noted.

## Entity overview

```text
offboarding_plan 1───* offboarding_plan_step
        │ 1───* offboarding_personal 1───* offboarding_personal_trace
        │ 1───* offboarding_note
        │ 1───* offboarding_preview_share
        │ *───1 offboarding_connector (source, nullable)
        │ 1───* offboarding_hr_event (plan_id, nullable)
offboarding_connector 1───* offboarding_hr_event
```

---

## offboarding_plan (Offboarding plan)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT autoincrement | no | PK |
| `leaver_uid` | STRING(64) | no | index `offb_plan_leaver` |
| `open_leaver_uid` | STRING(64) | yes | equals `leaver_uid` while status is open, else NULL. **Unique** `offb_plan_open_uniq` (FR-002, research R-17) |
| `successor_uid` | STRING(64) | no | index `offb_plan_succ` (mount lookup) |
| `last_working_day` | DATE (string `Y-m-d`) | no | |
| `cutoff_time` | STRING(5) | no | `HH:MM`, instance time zone |
| `cutoff_at` | BIGINT | no | UTC; index `offb_plan_due (status, cutoff_at)` |
| `status` | STRING(16) | no | `scheduled` \| `in_handover` \| `executing` \| `completed` \| `cancelled` \| `failed` |
| `source` | STRING(16) | no | `manual` \| `connector` |
| `connector_id` | BIGINT | yes | FK → connector when `source = connector` |
| `creator_type` | STRING(16) | no | `user` \| `connector` |
| `creator_id` | STRING(64) | no | user ID or connector ID |
| `creator_role` | STRING(24) | no | `admin` \| `offboarding_admin` \| `delegated_admin` \| `team_lead` \| `connector`. Highest role at creation. Scopes FR-024 |
| `message` | TEXT | yes | optional message to the leaver, max 2000 characters |
| `current_step` | STRING(32) | yes | step key while executing or failed |
| `failure_message` | TEXT | yes | |
| `run_token` | STRING(32) | yes | set when a run claims the plan (single-run guard) |
| `reminder_sent_at` | BIGINT | yes | FR-017 |
| `preview_opened_at` | BIGINT | yes | metric (FR-042) |
| `report_json` | TEXT (JSON) | yes | final or partial report |
| `created_at`, `updated_at` | BIGINT | no | |
| `completed_at` | BIGINT | yes | |

**Validation rules**

- `leaver_uid` ≠ `successor_uid`. The successor exists and is enabled (FR-005). The leaver exists.
- Actor ≠ leaver (FR-006).
- `cutoff_time` matches `^([01]\d|2[0-3]):[0-5]\d$`.
- If `last_working_day` ≤ today (instance time zone), `cutoff_at` = now (FR-003). Otherwise local `last_working_day cutoff_time` → UTC.
- `message` is plain text. Rendered escaped everywhere.
- Changes to successor, date, time or cancellation only in `scheduled`/`in_handover`. Successor change also allowed in `failed` (research R-23).

**State transitions**

```text
             save                notifications queued
  (none) ───────────► scheduled ─────────────────────► in_handover
                         │  │                              │  │
                 cancel  │  └──── cutoff due (claim) ──┐   │  │ cancel
                         ▼                             ▼   ▼  ▼
                     cancelled ◄───────────────────  executing   cancelled
                                                     │      │
                                          all steps  │      │ step error
                                                done ▼      ▼
                                              completed   failed ──retry (claim)──► executing
                                                            │
                                                            └─ leaver deleted: stays failed
```

- Open statuses: `scheduled`, `in_handover`, `executing`, `failed`. Terminal: `completed`, `cancelled`.
- Entering a terminal status sets `open_leaver_uid = NULL`.
- Each status change of a connector plan schedules a callback (FR-034) and dispatches the matching event (FR-041).

## offboarding_plan_step (per-step outcome)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT | no | PK |
| `plan_id` | BIGINT | no | unique `(plan_id, step)` |
| `step` | STRING(32) | no | `disable`, `delete_personal`, `transfer_files`, `transfer_shares`, `incoming_shares`, `role_handover`, `out_of_office`, `report` (fixed order) |
| `status` | STRING(16) | no | `pending` \| `running` \| `done` \| `failed` \| `skipped` |
| `attempts` | INT | no | incremented on each start |
| `started_at`, `finished_at` | BIGINT | yes | |
| `message` | TEXT | yes | error or info. No personal-folder names, no secrets |
| `result_json` | TEXT | yes | counts and sizes for the report (for example `{files: 1234, bytes: …}`, groups handed over and not handed over with reasons) |

Rule: the runner skips rows in `done`. A `failed` row is re-run on retry (FR-020).

## offboarding_personal (Personal marking)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT | no | PK |
| `plan_id` | BIGINT | no | index |
| `file_id` | BIGINT | no | folder identity. Unique `(plan_id, file_id)` |
| `size` | BIGINT | no | cached when marked or listed. Total is computed over outermost folders only |
| `marked_at` | BIGINT | no | |

Validation: only the leaver, plan status `scheduled`/`in_handover`, node is a folder in the leaver's home mount (not a share, group/team folder or external storage) (FR-015). Marking deletes notes on that folder and its descendants and removes conflicting preview shares (research R-6). Names and paths are **never** returned to anyone but the leaver (FR-016).

## offboarding_personal_trace (traces for the filter and purge)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT | no | PK |
| `personal_id` | BIGINT | no | FK → personal. Index |
| `kind` | STRING(8) | no | `path` (a path the folder had, relative to `files/`) \| `fileid` (node deleted from inside the folder) |
| `value` | STRING(4000) | no | path or file ID |
| `created_at` | BIGINT | no | |

Written by listeners on `NodeRenamedEvent` and `BeforeNodeDeletedEvent` for the leaver's home while a plan is open (research R-5). Read by `PersonalFilterStorage`, `TrashFilter` and `DeletePersonalStep`. Deleted together with the plan's personal rows after cutoff.

## offboarding_note (Handover note)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT | no | PK |
| `plan_id` | BIGINT | no | |
| `file_id` | BIGINT | no | unique `(plan_id, file_id)` |
| `note` | TEXT | no | plain text, max 10,000 characters |
| `created_at`, `updated_at` | BIGINT | no | |

Validation: only the leaver writes, before cutoff starts. The folder is owned by the leaver in their home and is not personal or inside a personal folder (FR-018). Only the leaver and the current successor read it (FR-013). After cutoff, notes remain readable to the successor on the transferred folders (same file IDs).

## offboarding_preview_share

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT | no | PK |
| `plan_id` | BIGINT | no | index |
| `share_id` | STRING(64) | no | full share ID (`provider:id`). Unique |
| `file_id` | BIGINT | no | shared node |
| `created_at` | BIGINT | no | |

Rules: the row is created when the successor creates an allowed share from the preview (user or group only). On cancel or successor change, every share in this table for the plan is deleted (FR-012, FR-021). After cutoff the rows are kept for the report and the shares remain.

## offboarding_connector (HR connector)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT | no | PK |
| `public_id` | STRING(32) | no | random, used in URLs. Unique |
| `name` | STRING(255) | no | |
| `product` | STRING(64) | no | preset key (for example `personio`, `bamboohr`, `generic`) used for mapping presets and the *From HR (<product>)* label |
| `field_mapping` | TEXT (JSON) | no | `{event_id, type, employee_email, last_working_day, successor_email, callback_url}` → JSON pointer |
| `secret` | TEXT | no | `ICrypto::encrypt`-ed. Never returned after creation or rotation |
| `state` | STRING(8) | no | `setup` \| `live` \| `paused` |
| `default_callback_url` | STRING(2000) | yes | |
| `callback_allowlist` | TEXT (JSON) | no | list of origins `scheme://host[:port]` |
| `allow_local` | BOOL | no | default false (FR-035) |
| `allow_http` | BOOL | no | default false (FR-035) |
| `created_by` | STRING(64) | no | |
| `created_at`, `updated_at` | BIGINT | no | |
| `deleted_at` | BIGINT | yes | soft delete. Rows with `deleted_at` reject everything |

**State transitions**: `setup ──first valid signature──► live`. `live|setup ──pause──► paused ──resume──► (previous: live if it was ever live, else setup)`. Rotate keeps the state. Delete sets `deleted_at`. Each transition is audited (FR-040).

Validation: `default_callback_url` and allowlist entries must parse as absolute URLs with scheme `https` (or `http` if `allow_http`), no userinfo, and no fragment.

## offboarding_hr_event (HR event / delivery log)

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT | no | PK |
| `connector_id` | BIGINT | no | index `(connector_id, id)` for log paging and pruning |
| `event_id` | STRING(255) | yes | from the payload. Unique `(connector_id, event_id_hash)` for **verified** events only |
| `event_id_hash` | STRING(64) | yes | sha256 of `event_id`, set only when the signature was valid (unverified samples never block real IDs) |
| `type` | STRING(32) | yes | `leaver.created` \| `leaver.updated` \| `leaver.cancelled` |
| `payload` | TEXT | no | raw body, truncated to 64 KB |
| `signature_valid` | BOOL | no | |
| `status` | STRING(16) | no | `received` \| `unverified` \| `processed` \| `unmatched` \| `needs_review` \| `duplicate` \| `rejected` |
| `status_reason` | STRING(255) | yes | for example `timestamp_skew`, `no_leaver_match`, `multiple_successor_matches`, `callback_url_mismatch` |
| `matched_leaver_uid`, `matched_successor_uid` | STRING(64) | yes | shown in the delivery log only (admins) |
| `plan_id` | BIGINT | yes | |
| `callback_url` | STRING(2000) | yes | effective destination after the policy |
| `callback_payload` | TEXT (JSON) | yes | last payload `{event_id, plan_id, status, step, message}` |
| `callback_first_at`, `callback_next_at`, `callback_last_at` | BIGINT | yes | index on `callback_next_at` |
| `callback_attempts` | INT | no | default 0 |
| `callback_last_status` | INT | yes | HTTP status, or 0 for a network error |
| `callback_last_excerpt` | STRING(2048) | yes | first 2 KB of the response body |
| `received_at` | BIGINT | no | |

Rules:

- Retention: after each insert, events beyond the newest 500 for the connector are deleted (FR-037).
- Callback schedule: first attempt immediately, then +1, +5, +15, +60 minutes, then every 60 minutes until `callback_first_at + 24 h`. A 2xx response clears `callback_next_at`. A new status change replaces the payload and restarts the schedule.
- Status `rejected` is stored for Live connectors receiving invalid events (useful for clock-skew diagnosis), without the body if the signature failed and the body is over 4 KB.

## App configuration (IAppConfig, lexicon `ConfigLexicon`)

| Key | Type | Default | FR |
|---|---|---|---|
| `team_leads_can_start` | bool | `true` | FR-038 |
| `default_cutoff_time` | string `HH:MM` | `18:00` | FR-001, FR-038 |
| `ooo_template` | string | `{name} has left {organisation}. Please contact {successor}.` (translated default) | FR-019.7, FR-038 |

Offboarding admins are the groups authorised for `OCA\Offboarding\Settings\Admin` in the existing delegation table (`oc_authorized_groups`). No extra storage is needed.

## Derived / non-persistent

- **Handover report**: assembled from `offboarding_plan_step.result_json` into `offboarding_plan.report_json`. Fields: files moved (count, bytes), shares re-created (by type), incoming shares moved and sharers notified, groups and group-admin assignments handed over, groups not handed over with a reason (`privileged`, `not_administered_by_creator`, `backend_readonly`), personal folders deleted (count, bytes), steps retried (step, attempts).
- **Personal summary for non-leavers**: `{count, totalSize}` only.

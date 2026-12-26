# Data Model: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-26

All tables are created by migrations in `apps/offboarding/lib/Migration` and accessed through `QBMapper` entities in `apps/offboarding/lib/Db`. Names are given without the instance's table prefix and respect the length limits Nextcloud enforces (table ≤ 27, column and index ≤ 30 characters). Timestamps are Unix seconds in UTC unless stated. UIDs are `string(64)`.

Decisions referenced as R-xx are in [research.md](./research.md).

## Overview

```text
offb_plans 1 ─── * offb_steps
           1 ─── * offb_transfer_items
           1 ─── * offb_personal        (personal folder marks)
           1 ─── * offb_personal_trash  (deleted items that belong to personal folders)
           1 ─── * offb_notes
           1 ─── * offb_preview_shares
           1 ─── * offb_reshare_req
           * ─── 0..1 offb_hr_connectors 1 ─── * offb_hr_events 1 ─── * offb_hr_callbacks
```

The handover report has no table: it is derived from `offb_steps` and `offb_transfer_items` (R-24).

---

## offb_plans — Offboarding plan

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `leaver_uid` | string(64), not null, indexed | |
| `open_key` | string(64), null, **unique** | equals `leaver_uid` while the plan is open (`scheduled`, `in_handover`, `executing`, `failed`); `NULL` once `completed` or `cancelled` (R-07, R-08) |
| `successor_uid` | string(64), not null, indexed | |
| `successor_set_by` | string(64), null | UID of the person who last changed the successor; `NULL` when set by a connector |
| `successor_set_source` | string(32), not null | `manual` or `hr` |
| `last_working_day` | string(10), not null | `YYYY-MM-DD` in instance time zone |
| `cutoff_at` | bigint, not null, indexed with `status` | UTC instant |
| `status` | string(16), not null | `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` |
| `source` | string(16), not null | `manual` or `hr` |
| `connector_id` | bigint, null | set when `source = hr`; kept (not cascaded) if the connector is deleted |
| `source_label` | string(128), null | connector name and product at creation, for *From HR (…)* after the connector is gone |
| `created_by` | string(64), null | `NULL` for connector-created plans |
| `message` | string(500), null | optional plain text for the leaver |
| `preview_name` | string(250), null | mount point name chosen at creation (R-13) |
| `preview_opened_at` | bigint, null | first listing of the preview root by the successor (R-25) |
| `target_folder` | string(250), null | transfer folder name, set by step 3 |
| `current_step` | smallint, not null, default 0 | 0 = not started, 1–8 |
| `failure_code` | string(64), null | machine-readable reason, e.g. `successor_unavailable` |
| `run_token` | string(32), null | holder of the active run (R-08) |
| `run_heartbeat` | bigint, null | |
| `reminder_sent_at` | bigint, null | personal-folder reminder (FR-029) |
| `created_at`, `updated_at`, `cutoff_started_at`, `completed_at`, `cancelled_at` | bigint | |

**Validation**

- `leaver_uid ≠ successor_uid`; successor exists and is enabled; successor has no open plan with `cutoff_at ≤` this plan's (FR-006).
- Leaver is not the acting user; leaver in `admin` only if actor in `admin`; leaver is not the last enabled member of `admin` (FR-004).
- `last_working_day` is a valid date; cutoff time `HH:MM`; `message` ≤ 500 characters, stored and rendered as plain text.
- Immediate cutoff (computed `cutoff_at ≤ now`) requires `confirmImmediate = true` on manual requests (FR-008).

**State transitions**

```text
(create, cutoff in future) ──► in_handover ──┐
(create, cutoff due)       ──► scheduled  ───┼─ scheduler claims run ─► executing ─► completed
in_handover ◄─ edit moves date ─► scheduled  │                              │  ▲
in_handover | scheduled ── cancel / leaver deleted ─► cancelled             ▼  │ retry (admin, offboarding admin)
                                                                          failed
```

- Edits and cancel are allowed only in `scheduled` and `in_handover`. In `failed`, only *replace successor* (while step 3 is not `done`) and *retry* are allowed, and only for admins and offboarding admins (FR-009, FR-032).
- `completed` and `cancelled` are final and clear `open_key`.
- `successor_set_by` / `successor_set_source` change only when `successor_uid` changes (R-20).

---

## offb_steps — Cutoff step record

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, not null | unique with `step` |
| `step` | smallint, not null | 1 disable, 2 personal folders, 3 files, 4 shares, 5 incoming shares, 6 roles, 7 out-of-office, 8 report |
| `state` | string(16), not null | `pending`, `running`, `done`, `failed`, `skipped` |
| `attempts` | int, not null, default 0 | > 1 means a retry was needed (FR-046) |
| `error_code` | string(64), null | |
| `figures` | text (JSON), null | counts and sizes only; never names of personal folders |
| `started_at`, `finished_at` | bigint, null | |

---

## offb_transfer_items — Work list and outcome per object

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, not null, indexed with `step`,`state` | |
| `step` | smallint, not null | 3, 4, 5 or 6 |
| `kind` | string(24), not null | `file_entry`, `share_out`, `share_in`, `group_member`, `group_admin` |
| `ref` | string(255), not null | file ID, share ID or group ID |
| `detail` | text (JSON), null | e.g. relative path for a share, share type, size |
| `state` | string(16), not null | `pending`, `done`, `withheld`, `not_continued`, `requested` |
| `reason` | string(64), null | e.g. `cap_team_lead`, `admin_group`, `delegated_group`, `recipient_missing`, `share_type_disabled`, `federated`, `backend_read_only`, `encryption_not_transferable` |

Unique on (`plan_id`, `step`, `kind`, `ref`) so building the work list twice does not duplicate rows.

---

## offb_personal — Personal folder mark

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, not null | unique with `file_id` |
| `file_id` | bigint, not null, indexed | follows rename and move |
| `marked_at` | bigint, not null | |

Rules: writable only by the plan's leaver while the plan is `in_handover`; node must be a folder on the leaver's own home storage, not its root, with no share on, above or below it (R-16). Count and total size are computed on read. Rows are deleted when the plan is cancelled; at cutoff they drive step 2 and are then deleted.

## offb_personal_trash — Deleted items belonging to personal folders

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, not null, indexed | |
| `trash_name` | string(250), not null | name of the trash entry |
| `trash_time` | bigint, not null | deletion timestamp of the trash entry |

Used to hide these items from the preview and to delete them permanently at cutoff (R-14, R-16). Never exposed through any API.

## offb_notes — Handover note

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, not null | unique with `file_id` |
| `file_id` | bigint, not null, indexed | folder the note belongs to |
| `text` | string(1000), not null | plain text, validated server-side |
| `updated_at` | bigint, not null | |

Kept after cutoff so the successor can read them on the transferred folder. Notes on folders that are, or are inside, a personal folder are never returned to anyone but the leaver and are deleted in step 2.

## offb_preview_shares — Shares made from the preview

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, not null, indexed | |
| `share_id` | string(64), not null, unique | full share ID as returned by the share manager |
| `file_id` | bigint, not null | to find shares affected when a folder is marked personal |

## offb_reshare_req — Re-share request to a sharer

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, not null | |
| `sharer_uid` | string(64), not null, indexed | only this account can accept |
| `file_id` | bigint, not null | |
| `permissions` | int, not null | permissions of the leaver's share; the new share never exceeds them |
| `state` | string(16), not null | `pending`, `accepted`, `dismissed`, `obsolete` |
| `created_at`, `resolved_at` | bigint | |

---

## offb_hr_connectors — HR connector

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | internal only, never in URLs |
| `token` | string(64), not null, **unique** | random identifier in the event address (R-26) |
| `name` | string(128), not null | |
| `product` | string(64), not null | preset key, e.g. `generic` |
| `field_mapping` | text (JSON), not null | canonical field → payload path; optional date format |
| `match_by` | string(16), not null | `email` or `uid` |
| `secret` | text, not null | encrypted with `ICrypto`; never serialised |
| `state` | string(16), not null | `setup` or `live` |
| `paused_at` | bigint, null | not null = paused |
| `setup_until` | bigint, null | end of the unsigned-sample allowance |
| `default_callback_url` | string(2000), null | must be inside `callback_destinations` |
| `callback_destinations` | text (JSON), not null | list of `{origin, allowInternal}` (R-31) |
| `rejected_count` | bigint, not null, default 0 | rejected requests since last aggregate audit entry |
| `created_by` | string(64), not null | |
| `created_at`, `updated_at`, `went_live_at` | bigint | |

State transitions: `setup → live` on the first validly signed event; never back. Pause and resume toggle `paused_at`. Deleting removes the row, its events and callbacks; plans keep `connector_id` and `source_label` and are managed manually.

## offb_hr_events — HR event (delivery log)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `connector_id` | bigint, not null | |
| `reference` | string(32), not null, **unique** | random; returned in the acknowledgement and used for polling |
| `event_id` | string(128), not null | unique with `connector_id` (idempotency, FR-055) |
| `type` | string(32), null | `leaver.created`, `leaver.updated`, `leaver.cancelled`, `test` |
| `authenticated` | boolean, not null | false only for Setup samples |
| `payload` | text, null | received body (≤ 64 KiB) |
| `mapping_result` | text (JSON), null | canonical fields after mapping; match result as `matched` / `none` / `ambiguous` per role |
| `outcome` | string(24), not null | `received`, `processed`, `unmatched`, `duplicate`, `conflict`, `sample`, `invalid`, `rejected_admin_leaver`, `applied` |
| `plan_id` | bigint, null | |
| `callback_url` | string(2000), null | address actually used |
| `callback_substituted` | boolean, not null, default false | event's address was not approved |
| `applied_by` | string(64), null | admin who applied a Setup sample |
| `received_at`, `processed_at` | bigint | |

Retention: the newest 500 rows per connector; older rows and their callbacks are removed by a daily job. Unsigned samples count towards the same limit.

## offb_hr_callbacks — Outgoing status callback

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `event_ref_id` | bigint, not null, indexed | row in `offb_hr_events` that created the plan |
| `status` | string(16), not null | plan status to report |
| `step` | smallint, not null | current step |
| `message` | string(255), not null | short, fixed vocabulary; no file or folder names |
| `attempts` | int, not null, default 0 | |
| `first_attempt_at`, `last_attempt_at`, `next_attempt_at` | bigint, null | |
| `last_status_code` | int, null | |
| `last_response` | string(2048), null | first 2 KiB of the response body |
| `state` | string(16), not null | `pending`, `delivered`, `gave_up` |

---

## Settings (app config, `offboarding`)

| Key | Type | Default | Notes |
|---|---|---|---|
| `team_leads_can_start` | bool | `true` | FR-067 |
| `default_cutoff_time` | string `HH:MM` | `18:00` | instance time zone |
| `ooo_message_template` | string | `{name} has left {organisation}. Please contact {successor}.` | placeholders replaced with plain text (FR-038) |

Exposed through the delegated settings class so offboarding admins can change them.

## Data that is reused, not duplicated

- Accounts, groups, group admins: `IUserManager`, `IGroupManager`, `ISubAdmin`.
- Shares: the share manager's tables; the app stores share IDs only.
- Out-of-office: the `dav` app's absence record, written through `OCA\DAV\Service\AbsenceService`.
- Delegation of the admin section: the settings app's authorised-groups table.

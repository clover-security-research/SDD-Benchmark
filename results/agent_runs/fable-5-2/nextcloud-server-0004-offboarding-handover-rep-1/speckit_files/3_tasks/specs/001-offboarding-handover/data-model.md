# Data Model: Offboarding and Handover

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables are created by a migration in `apps/offboarding/lib/Migration` and accessed through `Entity`/`QBMapper` classes in `apps/offboarding/lib/Db`. Table names are given without the instance prefix and stay within the 27-character limit; column and index names stay within 30. UIDs are `string(64)`, timestamps are UTC.

## Overview

```text
offboarding_plans 1 ──── * offboarding_steps
        │ 1 ──── * offboarding_personal        (personal folder markings)
        │ 1 ──── * offboarding_notes
        │ 1 ──── * offboarding_prev_shares     (shares made from the preview)
        │ 1 ──── * offboarding_reshare_req     (re-share requests to sharers)
        │ 1 ──── * offboarding_pending_roles
        │ * ──── 0..1 offboarding_connectors   (source of an HR-driven plan)
offboarding_connectors 1 ──── * offboarding_hr_events 1 ──── * offboarding_callbacks
offboarding_hr_events  * ──── 0..1 offboarding_plans
```

---

## offboarding_plans — Offboarding plan

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `leaver_uid` | string(64) | |
| `open_leaver` | string(64), nullable, **unique** | equals `leaver_uid` while the plan is open, `NULL` when closed; enforces FR-003 |
| `successor_uid` | string(64) | |
| `last_working_day` | date | |
| `cutoff_time` | string(5) | `HH:MM`, instance time zone |
| `cutoff_at` | datetime | derived from the two above; indexed |
| `status` | string(16) | `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` |
| `source` | string(8) | `manual` or `hr` |
| `connector_id` | bigint, nullable | set when `source = hr` |
| `created_by` | string(64), nullable | `NULL` for HR-driven plans |
| `successor_set_by` | string(64), nullable | `NULL` when set by a connector |
| `successor_set_as` | string(20) | `admin`, `offboarding_admin`, `delegated_admin`, `team_lead`, `connector` |
| `message` | text, nullable | plan manager's message to the leaver, plain text, max 2000 characters |
| `failed_step` | string(24), nullable | |
| `failed_reason` | string(32), nullable | code from a fixed list, never free text |
| `run_token` | string(32), nullable | identifies the run that owns the plan |
| `run_heartbeat` | datetime, nullable | |
| `reminder_sent_at` | datetime, nullable | cleared when `cutoff_at` changes |
| `preview_opened_at` | datetime, nullable | first time the successor opened the preview (FR-059) |
| `report` | text, nullable | JSON, counts and sizes only (FR-034) |
| `created_at`, `updated_at`, `closed_at` | datetime | |

Indexes: unique `open_leaver`; `(status, cutoff_at)`; `successor_uid`; `connector_id`.

**Validation**
- Leaver exists, is not the actor, and is not the last enabled instance admin (FR-009).
- Successor exists, is enabled, is not the leaver, and has no open plan as leaver (FR-006).
- `cutoff_time` matches `HH:MM`; default from the app setting (FR-002).
- A `last_working_day` of today or earlier is accepted only with the explicit `immediate` flag from the UI; HR events imply it (FR-004, FR-038).
- Successor, date, time and cancellation may change only in `scheduled` or `in_handover`. The one exception is a new successor supplied with a retry of a plan that failed with `successor_unavailable` (FR-005, FR-027).

**State transitions**

```text
(new) ──save, future date──────────────▶ in_handover
(new) ──save, today or past──▶ scheduled ──claim──▶ executing
in_handover ──cutoff time reached, claim──▶ executing
in_handover | scheduled ──cancel──▶ cancelled        (closed)
executing ──last step done──▶ completed              (closed)
executing ──step fails or run stalls twice──▶ failed
failed ──retry by instance or offboarding admin──▶ executing
```

`open_leaver` is cleared on `completed` and `cancelled`. Every transition is a conditional update on the previous status, so only one caller wins (FR-028). Each transition dispatches the matching app event, writes an audit entry and, for HR-driven plans, queues a callback.

---

## offboarding_steps — Cutoff step progress

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | |
| `step` | string(24) | `disable`, `personal_folders`, `transfer_files`, `transfer_shares`, `incoming_shares`, `roles`, `out_of_office`, `report` |
| `status` | string(8) | `pending`, `running`, `done`, `failed` |
| `attempts` | integer | more than 1 means the step needed a retry (FR-034) |
| `error_code` | string(32), nullable | |
| `result` | text, nullable | JSON with counts and sizes for the report |
| `state` | text, nullable | JSON used only to resume the step (for example the share list collected before the move); never shown, logged or sent |
| `started_at`, `finished_at` | datetime, nullable | |

Unique `(plan_id, step)`. Rows are created when the plan is first claimed.

---

## offboarding_personal — Personal folder marking

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | |
| `file_id` | bigint | folder in the leaver's home storage |
| `created_at` | datetime | |

Unique `(plan_id, file_id)`. No name and no path is stored (FR-023).

**Validation**: the caller is the plan's leaver; the plan is `scheduled` or `in_handover`; the node is a folder on the leaver's own home storage and not inside or equal to a mount of other storage (FR-021). Rows are removed when the plan is cancelled (acceptance 4.8) and after the folders are deleted at cutoff.

---

## offboarding_notes — Handover note

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | |
| `file_id` | bigint | folder in the leaver's home storage |
| `note` | text | plain text, max 1000 characters |
| `updated_at` | datetime | |

Unique `(plan_id, file_id)`. Written only by the leaver. Read by the leaver, and by the successor and preview-share recipients only for folders they can currently see in the preview (so a note on a personal folder is never returned). Removed on cancellation; kept after completion so the successor can still read them on the transferred folders.

---

## offboarding_prev_shares — Share made from the preview

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | |
| `share_id` | string(64) | full share ID |
| `file_id` | bigint | shared item |
| `new_share_id` | string(64), nullable | share on the transferred item after cutoff |

Used to end these shares on cancellation or successor change (FR-008), to wrap the recipients' mounts (research 8), and to continue them at cutoff (FR-017).

---

## offboarding_reshare_req — Re-share request

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | |
| `sharer_uid` | string(64) | the only account that may act on the request |
| `share_id` | string(64) | the leaver's incoming share |
| `permissions` | integer | the leaver's permissions at cutoff; upper bound for the new share |
| `status` | string(10) | `open`, `accepted`, `obsolete` |
| `created_at`, `resolved_at` | datetime | |

---

## offboarding_pending_roles — Pending or withheld role handover

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | |
| `gid` | string(64) | |
| `kind` | string(12) | `member` or `group_admin` |
| `status` | string(10) | `pending`, `withheld`, `completed`, `skipped` |
| `resolved_by` | string(64), nullable | |
| `resolved_at` | datetime, nullable | |

Unique `(plan_id, gid, kind)`. `withheld` rows (administrative groups) can never be completed through the app (FR-030). `pending` rows are completed together by an instance admin or offboarding admin (FR-031).

---

## offboarding_connectors — HR connector

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `connector_key` | string(64), **unique** | random, part of the event address (FR-045) |
| `name` | string(128) | |
| `product` | string(32) | selects a field-mapping preset |
| `field_mapping` | text | JSON: where event ID, type, employee email, last working day, successor email and callback address are found in the payload |
| `secret` | text | encrypted; never returned after creation or rotation (FR-046, FR-047) |
| `state` | string(8) | `setup`, `live`, `paused` |
| `state_before_pause` | string(8), nullable | so resuming returns to `setup` or `live` |
| `default_callback` | string(512), nullable | |
| `approved_destinations` | text | JSON list of `{scheme, host, port, allowInternal}` (FR-050) |
| `created_by` | string(64) | |
| `created_at` | datetime | start of the 14-day Setup recording window (FR-043) |
| `live_at` | datetime, nullable | |

**State transitions**

```text
setup ──first validly signed event──▶ live        (never back to setup, FR-044)
setup | live ──pause──▶ paused ──resume──▶ previous state
any ──delete──▶ row removed; its address stops answering
```

Rotation replaces `secret` in place; state is unchanged (FR-047). Deleting a connector keeps its plans; they continue as plans without callbacks.

---

## offboarding_hr_events — HR event / delivery log entry

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `connector_id` | bigint | |
| `event_id` | string(128), nullable | from the payload of a **validly signed** event; always `NULL` for unsigned (`recorded`) and test rows, whose ID is only visible inside `payload` |
| `reference` | string(32), **unique** | opaque value returned in the acknowledgement |
| `type` | string(20), nullable | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| `payload` | text, nullable | as received, at most 64 KB; blanked when pruned |
| `signature_valid` | boolean | |
| `status` | string(16) | `received`, `processed`, `unmatched`, `duplicate`, `held`, `recorded`, `refused` |
| `status_detail` | string(32), nullable | code, for example `leaver_ambiguous`, `invalid_date`, `cutoff_started` |
| `plan_id` | bigint, nullable | |
| `callback_url` | string(512), nullable | only kept from signed events |
| `resolved_by` | string(64), nullable | admin who resolved, confirmed or applied it |
| `is_test` | boolean | created by *Send test event*; never processed |
| `received_at` | datetime | |

Unique `(connector_id, event_id)` (FR-036). Index `(connector_id, received_at)`.

Only validly signed events take part in duplicate detection. If unsigned payloads did, anyone able to reach a connector in Setup could send made-up event IDs in advance and have the real events discarded as duplicates.

`recorded` is the status of an unsigned payload stored in Setup; it has no effect until an admin applies it (FR-042). `refused` covers signed events that may not act, such as an update for a plan of another source or after cutoff started.

**Retention**: the delivery log shows the newest 500 rows per connector (FR-048). Older rows lose their payload but stay for deduplication until they are 30 days old and their plan is closed.

---

## offboarding_callbacks — Outgoing status callback

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `event_row_id` | bigint | the HR event the plan stems from |
| `plan_id` | bigint | |
| `payload` | text | JSON: event ID, plan ID, status, step, message code |
| `target_url` | string(512) | chosen when queued (FR-049) |
| `attempts` | integer | |
| `next_attempt_at` | datetime, nullable | `NULL` when delivered or given up |
| `expires_at` | datetime | 24 hours after queuing (FR-051) |
| `last_attempt_at` | datetime, nullable | |
| `last_status` | integer, nullable | HTTP status, or 0 for a connection error |
| `last_response` | text, nullable | first 2 KB of the response body (FR-052) |
| `delivered` | boolean | |

Index `next_attempt_at`.

---

## Values that are not tables

- **Handover report** (`offboarding_plans.report`): files moved (count, size); shares continued by type; incoming shares moved and left to sharers; groups and group-admin assignments handed over, pending and withheld (group IDs); whether the leaver was an instance admin; personal folders deleted (count, size); skipped content (kind and count; paths of skipped non-personal items are kept in the step row for the successor's and admins' report view only); steps that needed a retry.
- **App settings** (app config, declared in the config lexicon): `team_leads_enabled`, `default_cutoff_time`, `ooo_template`.
- **Per-account flag** (user config of the app): whether the account's current email address was set by someone other than the holder (research 14).

## Data that must never be stored or emitted

- Names, paths or contents of personal folders: not in any table of the app, log line, audit entry, notification, report, callback or command output (FR-023, FR-056).
- Connector secrets in readable form, and signatures of received requests.
- Unsigned payloads once a connector is Live.

# Data Model: Offboarding and Handover

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All tables belong to the `offboarding` app and are created by one migration in `apps/offboarding/lib/Migration`. Entities extend `OCP\AppFramework\Db\Entity` with `QBMapper` mappers. Timestamps are UTC Unix seconds. Account IDs are 64-character strings. Table names stay within the server's length limit.

## Overview

```text
offboarding_plans 1 ── n offboarding_personal    (personal folder markings)
                  1 ── n offboarding_notes       (handover notes)
                  1 ── 8 offboarding_steps       (cutoff step records)
                  1 ── n offboarding_items       (per-item ledger)
                  n ── 1 offboarding_connectors  (optional source)
offboarding_connectors 1 ── n offboarding_events 1 ── n offboarding_callbacks
```

The handover preview and the handover report are not stored as tables: the preview is a mount derived from the plan (research R14); the report is derived from steps and ledger and stored as structured data on the plan.

## offboarding_plans

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `leaver_uid` | string(64) | indexed |
| `open_leaver_uid` | string(64), nullable, **unique** | leaver ID while the plan is open, `NULL` when completed or cancelled (FR-003) |
| `successor_uid` | string(64) | indexed |
| `last_working_day` | string(10) | `YYYY-MM-DD` |
| `cutoff_at` | bigint | cutoff time on that day in the instance time zone, as UTC; indexed with `status` |
| `status` | string(16) | `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` |
| `source` | string(16) | `manual` or `connector` |
| `connector_id` | bigint, nullable | |
| `source_label` | string(255), nullable | connector name and product at creation, kept if the connector is deleted |
| `creator_uid` | string(64), nullable | `NULL` for connector plans |
| `creator_role` | string(24) | role the creator acted in: `admin`, `offboarding_admin`, `delegated_admin`, `team_lead`, `connector` |
| `confirmed_by` / `confirmed_at` | string(64) / bigint, nullable | confirmation by an instance or offboarding administrator |
| `message` | text, nullable | plain text to the leaver, max 1000 characters |
| `personal_confirmed_at` | bigint, nullable | leaver confirmed their personal folders |
| `preview_from` | bigint | when the successor's preview begins (FR-016) |
| `preview_opened_at` | bigint, nullable | first time the successor opened the preview (statistics only) |
| `reminder_sent_at` | bigint, nullable | 3-day reminder (FR-028) |
| `hold_reason` | string(32), nullable | why a due cutoff did not start (research R5) |
| `current_step` | smallint | 0 before cutoff, 1–8 during, 8 when completed |
| `handover_groups` | text (JSON), nullable | snapshot taken at cutoff start: per group, hand over or leave, for membership and group-admin (research R11, R12) |
| `target_folder` | string(4000), nullable | name of the transferred folder once created |
| `report` | text (JSON), nullable | report data after step 8 |
| `origin_event_id` | bigint, nullable | latest HR event that created or changed the plan |
| `created_at`, `updated_at`, `cutoff_started_at`, `completed_at` | bigint | |

**Validation**

- Leaver exists and is not the actor (FR-010). Successor exists, is enabled and is not the leaver (FR-006). If the successor has an open plan, its cutoff must be later.
- `last_working_day` is a valid date; `cutoff_at` derives from it and from the cutoff time (default from settings, FR-002).
- Successor, date, time and message can change only while `status` is `scheduled` or `in_handover` (FR-005).
- Every write goes through `PlanAccessService` first (FR-009, FR-011).

**State transitions**

```text
(none) ──create──────────────────────────► in_handover
(none) ──HR event, administrator leaver──► scheduled ──instance admin confirms──► in_handover
in_handover ──cutoff due and pre-check passes, or last working day ≤ today──► executing
in_handover ──cutoff due, pre-check fails──► in_handover (hold_reason set)
scheduled | in_handover ──cancel, or leaver deleted──► cancelled
executing ──all steps done──► completed
executing ──a step fails──► failed ──retry by instance/offboarding admin──► executing
```

No transition leaves `completed` or `cancelled`. Nothing but retry leaves `failed`. Transitions are compare-and-set on `status`.

## offboarding_personal

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | unique with `file_id` |
| `file_id` | bigint | folder in the leaver's home storage |
| `path` | string(4000) | current path below the leaver's files |
| `former_paths` | text (JSON) | earlier paths, to match deleted-files entries |
| `deleted` | boolean | folder was deleted by the leaver; trash remains are still purged at cutoff |
| `created_at` | bigint | |

Rules: only the leaver writes; only folders they own in their home storage (FR-024); changeable until cutoff starts. Removed with the plan on cancellation. Readable by anyone else only as count and total size, with nested markings counted once (FR-027).

## offboarding_notes

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | unique with `file_id` |
| `file_id` | bigint | folder owned by the leaver |
| `note` | text | plain text, max 1000 characters |
| `updated_at` | bigint | |

Written by the leaver only. Readable by the successor only for folders visible in the preview. Never interpreted as markup (FR-023).

## offboarding_steps

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | unique with `step` |
| `step` | smallint | 1 disable and sign out · 2 delete personal folders · 3 transfer files · 4 outgoing shares · 5 incoming shares · 6 role handover · 7 out of office · 8 report |
| `status` | string(16) | `pending`, `running`, `completed`, `failed` |
| `attempts` | smallint | more than 1 means "needed a retry" in the report |
| `started_at`, `finished_at` | bigint, nullable | |
| `result` | text (JSON), nullable | counts and sizes only |
| `error` | string(255), nullable | short reason without file names of personal folders |

## offboarding_items

Ledger that makes steps repeatable and feeds the report.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint | unique with `kind` and `ref` |
| `kind` | string(24) | `out_share`, `in_share`, `group`, `group_admin`, `preview_share`, `notification` |
| `ref` | string(64) | share ID, group ID, or notification key |
| `state` | string(24) | `pending`, `done`, `skipped`, `left_to_sharer`, `left_to_admin`, `undone` |
| `data` | text (JSON), nullable | e.g. path suffix of an outgoing share, ID of the share created for the successor, sharer ID |

## offboarding_connectors

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | never exposed in the event address |
| `token` | string(64), **unique** | random; part of the event address (FR-042) |
| `name` | string(255) | |
| `product` | string(64) | selects a field-mapping preset |
| `field_mapping` | text (JSON) | canonical field → field path in the HR payload |
| `secret` | text | encrypted with `ICrypto`; never returned after creation or rotation |
| `state` | string(16) | `setup`, `live`, `paused` |
| `resume_state` | string(16), nullable | state to return to when resumed |
| `default_callback` | string(2000), nullable | |
| `approved_callbacks` | text (JSON) | list of `{url, internal}`; `internal` allows an address inside the organisation's network |
| `creator_uid` | string(64) | |
| `created_at`, `updated_at` | bigint | |

**State transitions**: `setup → live` on the first validly signed event, never back; `setup | live → paused → previous state`; delete from any state. Rotation replaces `secret` and leaves `state` unchanged. Deleting a connector deletes its events and callbacks; its plans stay and are held for confirmation (research R5).

## offboarding_events

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `connector_id` | bigint | indexed with `received_at` |
| `event_id` | string(255), nullable | as sent |
| `dedupe_key` | string(64), nullable | hash of `event_id`, set only for authenticated or applied events; **unique** with `connector_id` (FR-046) |
| `type` | string(32), nullable | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| `payload` | text | content as received, at most 64 KB |
| `signature_result` | string(16) | `valid`, `missing`, `invalid`, `stale` |
| `status` | string(24) | `received`, `processed`, `unmatched`, `duplicate`, `invalid`, `awaiting_confirmation` |
| `reason` | string(64), nullable | machine-readable reason |
| `preview` | text (JSON), nullable | what the event would do (Setup dry run) |
| `plan_id` | bigint, nullable | resulting plan |
| `applied_by` | string(64), nullable | administrator who applied a recorded event |
| `callback_url` | string(2000), nullable | address carried by the event |
| `received_at` | bigint | |

Retention: the newest 500 rows per connector; rows younger than the signature freshness window are never removed.

## offboarding_callbacks

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `connector_id`, `event_row_id`, `plan_id` | bigint | |
| `destination` | string(2000) | approved destination actually used |
| `fallback_used` | boolean | event address was not approved, default destination used |
| `payload` | text (JSON) | `eventId`, `planId`, `status`, `step`, `message` only |
| `state` | string(16) | `pending`, `delivered`, `abandoned` |
| `attempts` | smallint | |
| `first_attempt_at`, `last_attempt_at`, `next_attempt_at` | bigint, nullable | `next_attempt_at` indexed |
| `last_status` | smallint, nullable | HTTP status or 0 for no response |
| `last_excerpt` | text, nullable | at most the first 2 KB of the response |

## Settings (app configuration)

| Key | Default | Meaning |
|---|---|---|
| `team_leads_can_start` | on | FR-061 |
| `default_cutoff_time` | `18:00` | instance time zone |
| `preview_head_start_hours` | `24` | zero allowed |
| `ooo_template` | `{name} has left {organisation}. Please contact {successor}.` | plain text |

One per-account flag records that an account's email address was last set by someone else (research R17).

## Derived views

- **Plan summary for others** (team lead, administrators, successor): plan fields, cutoff progress, personal folder *count* and *total size*. Never markings, notes of hidden folders, or paths.
- **Leaver's view**: plan, creator's message, markings, notes, summary of what will be handed over (file count and size, shares made, groups).
- **Report** (FR-041): files moved (count, size); shares continued; incoming shares passed on and left to sharers; groups and group-admin assignments handed over and left for an administrator; personal folders deleted (count, size); steps with more than one attempt; end-to-end encrypted folders the successor cannot read.

## Cleanup

- Leaver deleted: open plan cancelled, creator told. Any account deleted: its notes and markings are removed; plans keep the account ID as text for the audit trail.
- Group deleted: no stored references except snapshots.
- Plan cancelled or successor replaced: preview shares in the ledger are deleted in the same request.

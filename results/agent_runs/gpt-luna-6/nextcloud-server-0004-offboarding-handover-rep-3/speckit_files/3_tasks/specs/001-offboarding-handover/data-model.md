# Data Model: Offboarding and Handover

This model is owned by the `offboarding` app. File metadata and shares remain owned by Nextcloud Files and Sharing services. No personal folder path or name is included in data returned to viewers other than the leaver.

## Offboarding Plan

Represents one leaver's open or completed departure workflow.

| Field | Type | Rules |
|---|---|---|
| id | integer/UUID | Primary key |
| leaver_uid | string | Required existing user ID; indexed |
| successor_uid | string | Required enabled user, distinct from leaver |
| creator_uid | string | Required initiating user or system actor |
| source | enum | manual or HR connector source |
| connector_id | nullable foreign key | Set for HR-originated plans |
| last_working_day | date | Required; instance timezone applies |
| cutoff_at | timestamp | Required; default cutoff setting applies; past/today dates start immediately |
| status | enum | scheduled, in_handover, executing, completed, cancelled, failed |
| open_key | nullable string | Leaver ID while status is open; unique index enforces at most one open plan per leaver |
| created_at, updated_at | timestamp | Required |
| cutoff_started_at, completed_at | nullable timestamp | Lifecycle timestamps |
| failure_code, failure_message | nullable string/text | Safe, actionable administrator-facing failure summary; never include personal paths or secrets |

Relationships: one plan has many personal folder designations, handover notes, cutoff steps, notifications, reports, and zero or more HR events. Open states are scheduled, in_handover, executing, and failed; terminal states are completed and cancelled. A failed plan remains the unique open plan until an administrator retries or resolves it.

Validation: successor is enabled and not the leaver when a plan is saved; an update/cancellation is rejected once cutoff starts; updates for an existing leaver target the existing open plan; caller authorization is checked before reading or mutating plan details.

## Personal Folder Designation

Stores the leaver's private selection of a personal folder.

| Field | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| plan_id | foreign key | Required |
| file_id | integer/string | Stable Files node identifier resolved through Files APIs |
| created_at | timestamp | Required |

A unique constraint on `(plan_id, file_id)` prevents duplicate designation. Only folder nodes in the leaver's home storage can be designated. A designation includes the folder's descendants at query and cutoff time. Multiple overlapping parent/child designations are logically collapsed for counts, size, archive, preview filtering, and deletion. Counts and sizes are calculated through authorized Files metadata APIs; they are not persisted as names or path snapshots.

## Handover Note

Stores leaver-written context for a folder.

| Field | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| plan_id | foreign key | Required |
| file_id | integer/string | Folder in the leaver's home storage |
| body | text | Required, length-limited, escaped on display |
| created_at, updated_at | timestamp | Required |

A unique constraint on `(plan_id, file_id)` allows one editable note per folder. Only the leaver can create or change notes before cutoff; the named successor can read them during an open handover.

## Cutoff Step and Item Result

Records ordered workflow progress and idempotency boundaries.

| Field | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| plan_id | foreign key | Required |
| step_key | enum/string | Stable ordered operation key |
| sequence | integer | Unique within plan |
| status | enum | pending, running, completed, failed |
| attempt_count | integer | Non-negative |
| idempotency_key | string | Unique per plan/step; stable across retries |
| started_at, completed_at | nullable timestamp | Lifecycle timestamps |
| safe_result | nullable JSON/text | Counts, sizes, IDs required for reconciliation; exclude secrets and personal names/paths from general viewers |
| failure_code, failure_message | nullable string/text | Safe error detail visible to administrators |

Long-running steps maintain per-item result rows keyed by `(step_id, item_type, item_id)`, with state and a safe outcome. Mark each step complete only after all of its items reconcile. A failure blocks later steps. Retrying starts at the failed step and must reconcile any item whose external side effect completed before its result write.

Initial ordered steps cover: validate successor and capabilities; inventory/exclude personal items; disable account and revoke credentials/sessions; request remote wipe; permanently delete personal items and versions; transfer non-personal files; transfer supported outgoing and incoming shares; update group and group-admin assignments; set out-of-office; generate and deliver report; finalize plan and callbacks. Implementers may refine step granularity while retaining ordering and auditability.

## HR Connector

Represents an administrator-managed HR integration.

| Field | Type | Rules |
|---|---|---|
| id | integer/UUID | Primary key and route identifier |
| name | string | Required, unique per instance |
| product | string | Required descriptive HR product |
| field_mapping | JSON | Validated mapping for supported event fields |
| default_callback_url | nullable URL | HTTPS and configured callback host policy required |
| encrypted_secret | string | Encrypted at rest; plaintext shown once on create/rotation |
| state | enum | setup, live, paused, deleted |
| created_by, created_at, updated_at | actor/timestamps | Required |

Paused and deleted connectors reject new events. Secret rotation replaces the current key without changing live state. Connector settings and credential changes are audited.

## HR Event and Callback Attempt

An HR event records a uniquely identified request and its processing result.

| Field | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| connector_id | foreign key | Required |
| event_id | string | Required; unique with connector_id |
| event_type | enum | create, update, cancel |
| received_at | timestamp | Required |
| payload | JSON | Stored with access limited to authorized connector administrators; redact secrets and avoid exposing in logs |
| matched_leaver_uid, matched_successor_uid | nullable user IDs | Set only for unique primary-email matches |
| plan_id | nullable foreign key | Set when the event changes a plan |
| processing_status | enum | accepted, unmatched, duplicate, rejected, applied, failed |
| processing_message | nullable string | Safe operator-facing outcome |
| callback_url | nullable URL | Per-event callback takes precedence after host policy validation |

A callback attempt records attempt number, scheduled and attempted times, HTTP status, delivery state, and at most 2 KiB of response excerpt. Attempts stop after 24 hours with increasing delay. The connector API exposes only its latest 500 events and their latest callback outcome.

## Handover Report

Stores the report DTO/result associated with completed cutoff.

| Field | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| plan_id | foreign key | Unique; one final report per plan |
| generated_at | timestamp | Required |
| summary | JSON | File counts/sizes, share outcomes, group changes, personal folder count/size, manual admin action, retries |
| pdf_storage_id | nullable string | Reference to securely stored PDF or regenerate-on-demand marker |

The report is visible to the plan creator and successor and is delivered in-app and by email. It contains personal folder counts and sizes only, never their names or contents.

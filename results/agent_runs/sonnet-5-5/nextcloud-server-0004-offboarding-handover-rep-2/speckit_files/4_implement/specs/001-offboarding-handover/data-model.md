# Data Model: Offboarding and Handover

All tables are prefixed `offboarding_` and created by migration `Version1000Date20261224000000`.

## offboarding_plans (Plan)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| leaver_uid | string(64) | indexed; unique among open plans (enforced in code under transaction + `open_key` column = leaver_uid while open, NULL when closed, unique index) |
| successor_uid | string(64) | enabled account ≠ leaver |
| last_working_day | string(10), `YYYY-MM-DD` | stored as text to stay timezone-neutral |
| cutoff_at | bigint (UTC ts) | default 18:00 instance TZ on last working day; indexed |
| status | string(16) | scheduled, in_handover, executing, completed, cancelled, failed |
| source | string(16) | manual, hr |
| connector_id | bigint nullable | FK connectors |
| creator_uid | string(64) nullable | null for HR; creator no longer existing is handled at report time |
| message | text nullable | creator message to leaver |
| current_step | string(32) nullable | |
| failure_reason | text nullable | |
| held | bool | true while awaiting admin confirmation (FR-040) |
| group_scope | json nullable | groups the creator administers, snapshotted at cutoff |
| attention | string(32) nullable | set when the plan needs a human (e.g. `successor_disabled`) |
| reminded | bool | the 3-day reminder was sent |
| created_at / updated_at / completed_at | bigint | |

**State transitions**: `scheduled`(held) → `in_handover` (confirm) ; `in_handover` → `executing` (cutoff due; CAS) → `completed` | `failed`; `failed` → `executing` (retry); `scheduled|in_handover` → `cancelled`. Past/current last working day: created directly as `executing`-eligible (cutoff_at = now). `executing`/`completed`/`cancelled` are not editable.

**Validation**: successor enabled, ≠ leaver, no open plan as leaver for successor, leaver not successor in another open plan (FR-005, Assumptions); creator authorised (FR-006).

## offboarding_markers (Personal marker)
id, plan_id, file_id (bigint, indexed), created_at. Unique (plan_id, file_id). Exposes only COUNT and SUM(size) outside the leaver.

## offboarding_notes (Handover note)
id, plan_id, file_id, text (text), updated_at. Unique (plan_id, file_id). Writable only by leaver.

## offboarding_steps (Step record)
id, plan_id, step (string), status (pending/done/failed), message, attempts, result (json; counts/sizes only), started_at, finished_at. Unique (plan_id, step).

## offboarding_connectors (HR connector)
id, name, product (preset key), field_mapping (json), default_callback (string nullable), allowed_hosts (json), secret (encrypted text), address_token (string, unique), state (setup/live/paused), setup_expires_at, created_by, created_at.
**State transitions**: setup → live (first valid signed event); setup → paused (7-day expiry, or admin); live ↔ paused; rotate secret keeps state; delete cascades events, preserves plans (connector_id nulled, label retained in `source`).

## offboarding_events (HR event)
id, connector_id (indexed), event_id (string, unique per connector), type, payload (text raw body), signature_valid (bool), status (received/processed/unmatched/duplicate), plan_id nullable, callback_url nullable, callback_payload (json), last_attempt_at, last_attempt_status, last_attempt_response (≤2 KB), next_attempt_at, attempts, duplicates (int), created_at. Pruned to latest 500 per connector. Duplicates are acknowledged without storing a new row (counter on the original, status shown as duplicate in the log).

## offboarding_reports (Handover report)
id, plan_id unique, content (json: files moved count/size, shares re-created, incoming shares handled, groups handed/not handed, admin assignments, personal count/size, retried steps, immediate-termination note), recipients (json), created_at. Contains no personal folder names.

## App config keys
`team_leads_can_start` (yes), `default_cutoff_time` (18:00), `ooo_template`.

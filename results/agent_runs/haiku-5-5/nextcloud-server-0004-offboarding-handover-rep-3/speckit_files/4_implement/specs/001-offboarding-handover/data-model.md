# Data Model: Offboarding and Handover

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables use the `offboarding_` prefix and are created by one migration (`Version1000Date20261224000000`). Column names are snake_case. Entities follow the `OCP\AppFramework\Db\Entity` and `QBMapper` pattern used by `apps/files/lib/Db/TransferOwnership.php`. Timestamps are Unix seconds in UTC unless noted.

## Entities and tables

### Offboarding plan (`offboarding_plans`)

Spec entity: *Offboarding plan*.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `leaver_uid` | string(64), not null | User ID of the leaver |
| `successor_uid` | string(64), not null | Enabled account, not the leaver (FR-007) |
| `last_working_day` | date, not null | Local date in the instance time zone |
| `cutoff_at` | bigint, not null | Unix time, UTC. Defaults to 18:00 on the last working day in the instance time zone (FR-002) |
| `status` | string(16), not null | One of the six values in the state machine below |
| `open_leaver` | string(64), nullable, **unique** | Set to `leaver_uid` while the plan is open, `NULL` otherwise. Enforces one open plan per leaver (FR-004) |
| `source` | string(64), not null | `manual`, or the connector ID for HR plans |
| `creator_uid` | string(64), nullable | Set for manual plans |
| `creator_connector_id` | string(32), nullable | Set for HR plans. Connector ID is opaque (Assumptions) |
| `message` | text, nullable | Optional message from the person who saved the plan, sent to the leaver (FR-008) |
| `unverified` | boolean, not null, default false | True for plans created from unsigned Setup-mode events. Blocks cutoff until confirmed (FR-043) |
| `current_step` | string(32), nullable | Step being run or last completed |
| `failed_step` | string(32), nullable | Set when `status = failed` |
| `failure_reason` | text, nullable | Reason for the failed step |
| `report` | text (JSON), nullable | Handover report counts and lists, written at the end of the report step (FR-033) |
| `created_at`, `updated_at` | bigint, not null | |
| `cutoff_started_at`, `completed_at` | bigint, nullable | |
| `reminder_sent_at` | bigint, nullable | Set when the three-day personal archive reminder is sent (FR-020). The reminder is sent once |

Indexes: unique on `open_leaver`; index on `(status, cutoff_at)` for the cutoff runner; index on `successor_uid` for the preview mount.

### Plan step record (`offboarding_plan_steps`)

Records each cutoff step's outcome (FR-021, FR-031). One row per plan and step.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `plan_id` | bigint, FK to plans, not null | |
| `step` | string(32), not null | `disable`, `delete_personal`, `transfer_files`, `transfer_shares`, `incoming_shares`, `roles`, `out_of_office`, `report` |
| `state` | string(16), not null | `done`, `failed`, `skipped` (a skipped step is one with nothing to do, for example no personal folders) |
| `attempts` | int, not null, default 0 | Incremented on each run of the step |
| `reason` | text, nullable | Failure reason or the list of dropped items for the report |
| `counts` | text (JSON), nullable | Counts and sizes the step reported on its last run, keyed by `StepCount` values (FR-033) |
| `started_at`, `finished_at` | bigint, nullable | |

Unique on `(plan_id, step)`. The full history of attempts goes to the admin audit log (FR-031).

### Personal folder mark (`offboarding_personal_folders`)

Spec entity: *Personal folder mark*.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `plan_id` | bigint, FK, not null | |
| `file_id` | bigint, not null | Stable across renames in the leaver's Files |
| `marked_at` | bigint, not null | |

Unique on `(plan_id, file_id)`. Names and contents never leave the leaver's own API responses (FR-019). Folder names are read from the filecache at request time, not stored here.

### Handover note (`offboarding_notes`)

Spec entity: *Handover note*.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `plan_id` | bigint, FK, not null | |
| `file_id` | bigint, not null | Folder the note is attached to |
| `text` | text, not null | Plain text, at most 1,000 characters (validated in `NoteService`) |
| `updated_at` | bigint, not null | |

Unique on `(plan_id, file_id)`. Notes on transferred folders are kept after cutoff; notes on personal folders are deleted with them (Assumptions).

### HR connector (`offboarding_connectors`)

Spec entity: *HR connector*.

| Column | Type | Notes |
|---|---|---|
| `id` | string(32), PK | Opaque random value from `ISecureRandom`, used in event URLs (R-10) |
| `name` | string(255), not null | |
| `preset` | string(64), not null | HR product preset (FR-045) |
| `field_mapping` | text (JSON), not null | Maps partner field names to the fields in the event body |
| `state` | string(16), not null | `setup`, `live`, `paused` (FR-042 to FR-046) |
| `default_callback_url` | text, nullable | Used when an event supplies none (FR-047) |
| `secret_encrypted` | text, not null | Encrypted with `ICrypto`. Shown once, at creation or rotation (FR-045) |
| `created_by` | string(64), not null | |
| `created_at`, `updated_at` | bigint, not null | |

### HR event (`offboarding_hr_events`)

Spec entity: *HR event*.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `connector_id` | string(32), FK, not null | |
| `event_id` | string(128), not null | Partner's event ID |
| `type` | string(32), not null | `leaver.created`, `leaver.updated`, `leaver.cancelled` (FR-035) |
| `raw_payload` | text, not null | Body as received, for the delivery log and debugging |
| `signature_valid` | boolean, not null | False for Setup-mode unsigned events |
| `status` | string(16), not null | `processed`, `unmatched`, or `not_applicable` (stored with a reason: no open plan, or after cutoff started) |
| `reason` | text, nullable | Why the event was unmatched or not applicable |
| `plan_id` | bigint, nullable | Resulting plan |
| `callback_url` | text, nullable | Honoured only if `signature_valid` (FR-048) |
| `duplicate_count` | int, not null, default 0 | Repeat deliveries of the same `event_id`; they are acknowledged and do not create rows (FR-036) |
| `last_callback_at` | bigint, nullable | |
| `last_callback_status` | int, nullable | HTTP status of the last callback attempt (FR-050) |
| `last_callback_body` | string(2048), nullable | First 2 KB of the response body (FR-050) |
| `created_at` | bigint, not null | |

Unique on `(connector_id, event_id)`. A duplicate delivery increments `duplicate_count` on the existing row instead of inserting a second one, because the unique key would reject it. This is how the delivery log shows `duplicate`, and it is recorded here as a decision.

### Callback delivery (`offboarding_callbacks`)

Outbox for status callbacks (FR-047 to FR-049). Rows are kept for 24 hours after the first attempt, and the delivered rows are pruned daily.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | |
| `hr_event_id` | bigint, FK, not null | |
| `plan_id` | bigint, FK, not null | |
| `url` | text, not null | Absolute http or https URL |
| `payload` | text (JSON), not null | `{event_id, plan_id, status, step, message}` |
| `state` | string(16), not null | `pending`, `delivered`, `abandoned` |
| `attempts` | int, not null, default 0 | |
| `first_attempt_at` | bigint, nullable | Start of the 24-hour window |
| `next_attempt_at` | bigint, not null | |

Index on `(state, next_attempt_at)`.

## Relationships

- A plan has many plan step records, personal folder marks and notes. Deleting a plan deletes these. A cancelled plan deletes its marks and notes (Edge Cases). Step records are kept for audit.
- A connector has many HR events. A plan created from an event references the event's connector through `creator_connector_id`. Deleting a connector does not cancel its plans (FR-046).
- An HR event has at most one plan. Each status change can create callback rows.

## Plan state machine

| From | To | Trigger |
|---|---|---|
| (none) | `scheduled` | Plan saved (manual or HR event). If `last_working_day <= today`, `cutoff_at` is set to now (FR-005) |
| `scheduled` | `in_handover` | Start of the last working day (job) |
| `scheduled`, `in_handover` | `executing` | Cutoff job claims the plan with a conditional update. Refused if `unverified` |
| `executing` | `completed` | Report step done |
| `executing` | `failed` | A step failed. `failed_step` and `failure_reason` are set (FR-022) |
| `failed` | `executing` | Admin retry from `failed_step` (FR-052) |
| `scheduled`, `in_handover` | `cancelled` | Cancel by an authorised person before cutoff (FR-006) |

Rules:
- `successor_uid`, `last_working_day` and `cutoff_at` can change only in `scheduled` and `in_handover`, and only by an authorised person (FR-006). Changes in other states are refused.
- `unverified` plans can be saved but not claimed by the runner. An instance admin or offboarding admin confirms the plan to clear the flag (FR-043).
- Open plans, for the `open_leaver` uniqueness rule, are `scheduled`, `in_handover`, `executing` and `failed`. `completed` and `cancelled` plans have `open_leaver = NULL`.
- Every transition writes an admin audit entry and a plan activity entry (FR-031, FR-053), and each status change of an HR-created plan enqueues a callback (FR-047).

## Validation rules

| Rule | Source | Enforced in |
|---|---|---|
| Leaver and successor are different users | FR-007 | `PlanService` |
| Successor exists and is enabled | FR-007, Edge Cases | `PlanService` on save, and at each cutoff step that needs the successor |
| Leaver exists. A disabled leaver is accepted, and the disable step is a no-op | Decision: a plan may be saved for an already disabled account so that files and roles still move | `PlanService` |
| Actor may start, edit or cancel this leaver's plan | FR-009, permissions table | `PlanPermissionService`, before the change |
| Team leads may start plans only if the setting is on | FR-010 | `PlanPermissionService` |
| Successor and date change refused after cutoff starts | FR-006, Story 1 scenario 5 | `PlanService` |
| `last_working_day` is a valid date. `cutoff_at` is ignored for plans due today or earlier | FR-005 | `PlanService` |
| Note text at most 1,000 characters | Decision (not specified) | `NoteService` |
| HR event `type` is one of three values | FR-035 | `HrEventService` |
| HR event `event_id` is unique per connector | FR-036 | Unique index and `HrEventService` |
| Leaver and successor email each match exactly one account, case-insensitively | FR-037 | `HrEventService` |
| Callback URL is an absolute http or https URL and honoured only if the event was signed | FR-048 | `CallbackService` |
| Timestamp within five minutes of server time; HMAC matches | FR-041 | `SignatureVerifier` |
| Connector is `live` or `setup` for events; `paused` returns `503` | FR-046 | `HrEventController` |

## Notes on personal data

- The leaver's personal folder names are never stored outside the leaver's own requests. Plan activity, reports, admin views, callbacks and telemetry carry counts and sizes only (FR-019, FR-033, FR-055).
- Callback payloads contain IDs, status, step and message only (FR-047).
- The connector secret is encrypted at rest (`secret_encrypted`) and is never returned after creation or rotation (FR-045).

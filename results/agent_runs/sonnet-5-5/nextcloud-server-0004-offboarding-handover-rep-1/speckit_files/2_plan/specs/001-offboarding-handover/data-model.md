# Data Model: Offboarding and Handover

All tables use the `offboarding_` prefix and are created in one migration. Timestamps are Unix epoch seconds (BIGINT). User ids are the same type as in `oc_users`.

## offboarding_plans (Plan)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT PK auto | |
| leaver_uid | string(64) | indexed |
| successor_uid | string(64) | |
| creator_uid | string(64) null | null when created by a connector |
| connector_id | BIGINT null | set for HR plans (source) |
| last_working_day | string(10) | `YYYY-MM-DD` |
| cutoff_at | BIGINT | instant fixed at save time (R14) |
| message | text null | optional message to the leaver |
| status | string(16) | `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` |
| attention | string(32) null | `successor_unavailable`, `leaver_missing`, `successor_is_leaver` and similar flags |
| step_index | SMALLINT | 0 to 8, next step to run |
| step_state | text null | JSON progress for resumable steps (for example file transfer cursor) |
| failed_step | SMALLINT null | |
| failure_reason | text null | |
| open_key | string(64) null, UNIQUE | equals `leaver_uid` while open, null otherwise. Gives FR-002 and the concurrency edge case |
| report | text null | JSON of the handover report |
| created_at, updated_at, cutoff_started_at, completed_at | BIGINT | |

**Status transitions**: `scheduled` (saved, handover not yet visible, transient) to `in_handover` to `executing` to `completed` or `failed`. `failed` returns to `executing` on retry. `scheduled`/`in_handover` to `cancelled`. After `executing` starts, edit and cancel are refused (FR-005). A plan whose cutoff time already passed on save goes directly to `executing`.

**Validation**: successor enabled and different from the leaver (FR-006); leaver is not the last enabled admin and, for connector plans, not in `admin` (FR-007, FR-042); date format valid; edits only while status is `scheduled` or `in_handover`.

## offboarding_personal_marks (Personal mark)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT PK | |
| plan_id | BIGINT | indexed |
| file_id | BIGINT | file cache id of the folder |
| path | string(4000) | owner-relative path at marking time, only used by the server |
| size | BIGINT | refreshed on read, used for the total |
| created_at | BIGINT | |

Unique `(plan_id, file_id)`. **Validation** (FR-019): the node is a folder owned by the leaver, is not the home root, and is not a mount of another storage or a group folder. API responses expose only `count` and `total_size` to everyone except the leaver.

## offboarding_notes (Handover note)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT PK | |
| plan_id | BIGINT | |
| file_id | BIGINT | |
| body | text | |
| updated_at | BIGINT | |

Unique `(plan_id, file_id)`. Notes whose folder is inside a personal mark are filtered out for the successor (FR-024).

## offboarding_connectors (HR connector)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT PK | used in the event address |
| name | string(128) | |
| preset | string(32) | HR product preset |
| field_mapping | text | JSON |
| secret | text | encrypted with `ICrypto`, never logged (FR-049) |
| state | string(8) | `setup`, `live`, `paused` |
| default_callback_url | string(2000) null | |
| allowed_hosts | text | JSON list, defaults to the callback host (FR-051) |
| created_at, updated_at | BIGINT | |

**State transitions**: `setup` to `live` on the first valid signature. `live` to `paused` and back by admin. Secret rotation keeps the state. Deletion removes the row and cancels pending callbacks.

## offboarding_hr_events (HR event)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT PK | |
| connector_id | BIGINT | |
| event_id | string(128) | UNIQUE with connector_id |
| type | string(24) | |
| payload | text | raw JSON |
| signature_valid | boolean | |
| status | string(12) | `received`, `processed`, `unmatched`, `duplicate` |
| reason | string(255) null | for example `protected account`, `ambiguous email` |
| plan_id | BIGINT null | |
| callback_url | string(2000) null | |
| received_at | BIGINT | |

Pruned to the latest 500 per connector (FR-054). Duplicates are logged as an extra status update on the existing row and are not stored as new rows, because of the unique key.

## offboarding_callbacks (Callback attempt)
| Field | Type | Notes |
|---|---|---|
| id | BIGINT PK | |
| hr_event_row_id | BIGINT | |
| payload | text | `{event_id, plan_id, status, step, message}` |
| attempts | SMALLINT | |
| first_failure_at | BIGINT null | |
| next_attempt_at | BIGINT null | null when delivered, expired or cancelled |
| last_attempt_at | BIGINT null | |
| last_http_status | SMALLINT null | |
| last_body_excerpt | string(2048) null | |
| state | string(12) | `pending`, `delivered`, `expired`, `refused`, `cancelled`, `held` |

## App configuration (IAppConfig)
`team_lead_offboarding` (bool, default true), `default_cutoff_time` (`HH:MM`, default `18:00`), `out_of_office_template`.

## Relationships
Plan 1..n Personal marks, Notes. Connector 1..n HR events. HR event 0..1 Plan, 1..n Callbacks. Plan references users by uid, with no foreign key to `oc_users`.

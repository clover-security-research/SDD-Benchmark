# Data Model: Offboarding and Handover

**Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables belong to `apps/offboarding` and are created by its migrations. Conventions: `id` is an auto-increment bigint primary key; times are UTC Unix timestamps (bigint); booleans are nullable for Oracle; UIDs and group IDs are strings of 64. JSON is stored as text.

## Plans and cutoff

### offboarding_plans

| Field | Type | Rules |
|-------|------|-------|
| public_id | string(32), unique | Random; used in URLs, API and callbacks |
| leaver_uid | string(64), index | Must exist when created; never changes |
| open_key | string(64), nullable, **unique** | Leaver UID while open, `NULL` otherwise (FR-010) |
| successor_uid | string(64), index | Enabled, not the leaver (FR-014) |
| successor_set_by_type | string(16) | `user` or `connector` |
| successor_set_by | string(64) | UID or connector ID; decides role handover (FR-044) |
| last_working_day | string(10) | `YYYY-MM-DD` |
| cutoff_time | string(5) | `HH:MM`, default 18:00 |
| cutoff_at | bigint, index | Computed in the instance's `default_timezone` |
| status | string(16), index | See [Plan status](#plan-status) |
| revision | integer | Raised on every change; optimistic lock |
| source | string(16) | `manual` or `hr` |
| connector_id | bigint, nullable | Controlling connector; kept after its deletion |
| created_by | string(64), nullable | Creator UID; for HR plans the connector's creator |
| message | text, nullable | Plain text to the leaver, at most 1000 characters |
| created_at | bigint | Also the start of visible deletions (FR-019) |
| review_ends_at | bigint | See [Review window](#review-window) |
| review_confirmed_at | bigint, nullable | Set by the leaver only |
| preview_name | string(250) | Unique in the successor's root |
| preview_opened_at | bigint, nullable | First successor visit, for telemetry |
| marks_revision | integer | Raised on mark changes; part of preview ETags |
| reminder_sent_at | bigint, nullable | FR-031 |
| target_folder | string(250), nullable | Fixed before the first file moves |
| personal_count, personal_size | integer, bigint | Final figures written at step 3 |
| run_token, heartbeat_at | string(32), bigint, nullable | Current run (research R9) |
| end_reason | string(64), nullable | Code such as `leaver_deleted`; never free text |
| finished_at | bigint, nullable | |

#### Plan status

```text
             review confirmed or window over
 scheduled ────────────────────────────────▶ in_handover
   │   │                                        │   │
   │   └──────── cancel ──▶ cancelled ◀── cancel┘   │
   │                                                │
   └────── cutoff due ──▶ executing ◀── cutoff due ─┘
                           │     ▲
              all steps ok │     │ retry
                           ▼     │
                       completed failed
```

- Open: `scheduled`, `in_handover`, `executing`, `failed`.
- Successor, date and time can change in `scheduled` and `in_handover`. In `failed`, only the successor can change, only by instance or offboarding admins, and only before any file moved.
- `failed` cannot be cancelled. If the leaver's account is deleted, any open plan becomes `cancelled` with `leaver_deleted`.
- Changing the successor revokes all grants, renames the preview and notifies both people. Review state is kept.

#### Review window

`review_ends_at = created_at + min(window, (cutoff_at - created_at) / 2)`, window default two days. Recomputed when the cutoff changes. There is no window for immediate cutoff or a disabled leaver. Preview content is open when `review_confirmed_at` is set or `review_ends_at` has passed, regardless of the stored status.

### offboarding_steps

Unique on `(plan_id, step)`.

| Field | Type | Rules |
|-------|------|-------|
| plan_id | bigint | |
| step | string(32) | `secure_account`, `check_readiness`, `delete_personal`, `transfer_files`, `transfer_shares`, `notify_sharers`, `hand_over_roles`, `set_out_of_office`, `deliver_report`, in this order |
| status | string(16) | `pending`, `running`, `done`, `failed` |
| attempts | integer | More than one appears as retried in the report |
| error_code | string(64), nullable | Translated for display; contains no file names |
| started_at, finished_at | bigint, nullable | |

### offboarding_items

Ledger for resuming and reporting. Unique on `(plan_id, kind, reference)`.

| Field | Type | Rules |
|-------|------|-------|
| plan_id | bigint | |
| kind | string(16) | `file`, `versions`, `share`, `grant`, `group`, `group_admin`, `mount`, `report` |
| reference | string(255) | File ID, share ID, group ID, mount ID or report recipient |
| outcome | string(16) | `pending`, `done`, `failed`, `withheld`, `skipped`, `granted` |
| reason | string(64), nullable | Code |
| size | bigint, nullable | For moved files |
| decided_by | string(64), nullable | Who granted a withheld group |

Personal items never enter this table. File and version names are resolved from IDs when a permitted person views the report.

### offboarding_sharer_items

Items shared with the leaver personally (FR-040). Unique on `share_id`.

| Field | Type | Rules |
|-------|------|-------|
| plan_id | bigint | |
| sharer_uid | string(64), index | |
| share_id, file_id | bigint | |
| permissions | integer | Leaver's permissions at cutoff; the upper limit |
| status | string(16) | `open`, `reshared`, `dismissed` |

### offboarding_reports

One per plan.

| Field | Type | Rules |
|-------|------|-------|
| plan_id | bigint, unique | |
| summary | text (JSON) | Counts and sizes of FR-046; never names of withheld groups or personal folders |
| leaver_could_review | boolean | |
| created_at | bigint | |

## Personal folders, notes and grants

### offboarding_marks

Unique on `(plan_id, file_id)`. Holds **no names or paths**. Deleted after step 3 is verified, or when the plan is cancelled.

| Field | Type | Rules |
|-------|------|-------|
| plan_id | bigint | |
| file_id | bigint, index | Folder, or a trash entry that came from a marked folder |
| parent_mark_id | bigint, nullable | Set for trash entries recorded for a mark |
| gone_at | bigint, nullable | Leaver deleted it permanently |

Rules for marking are in research R5. Nested marks count once: only outermost marks contribute to number and size.

### offboarding_notes

Unique on `(plan_id, file_id)`.

| Field | Type | Rules |
|-------|------|-------|
| plan_id, file_id | bigint | Folder owned by the leaver |
| content | text | Plain text, at most 4000 characters |
| updated_at | bigint | |

Hidden from the successor while the folder is personal, deleted with it. Readable by the current successor after cutoff, because file IDs are kept. If a move changes the ID, the note is updated with it.

### offboarding_grants

Unique on `(plan_id, file_id, recipient_uid)`.

| Field | Type | Rules |
|-------|------|-------|
| plan_id, file_id | bigint | Item visible in the preview |
| granted_by | string(64) | Valid only while this is the plan's successor |
| recipient_uid | string(64), index | Enabled account; not leaver or successor |
| mount_name | string(250) | Unique in the recipient's root |
| created_at | bigint | |

## HR connectors

### offboarding_connectors

| Field | Type | Rules |
|-------|------|-------|
| public_id | string(32), unique | Random; part of the event address |
| name, product | string(128) | |
| secret | text | Encrypted with `ICrypto`; never returned |
| state | string(16) | `setup`, `live`, `paused`, `deleted` |
| state_before_pause | string(16), nullable | Restored on resume |
| mapping | text (JSON) | Contract field to path in the payload |
| default_callback_url | text, nullable | Must match an approved destination |
| created_by | string(64) | Receives the creator's copy of reports |
| auth_failures, last_auth_failure_at | integer, bigint, nullable | Shown to admins |

`setup → live` on the first valid signature, never back. Deleting erases secret, samples, destinations and pending callbacks; the row stays so plans can show their source.

### offboarding_destinations

Unique on `(connector_id, origin)`.

| Field | Type | Rules |
|-------|------|-------|
| connector_id | bigint | |
| origin | string(255) | Normalised `scheme://host:port` |
| status | string(16) | `active` or `pending` |
| internal_approved_by | string(64), nullable | Instance admin; required for local addresses or `http` |

### offboarding_hr_events

Unique on `(connector_id, event_id)`. Kept at least 90 days, and as long as the plan is open.

| Field | Type | Rules |
|-------|------|-------|
| connector_id | bigint | |
| event_id | string(128) | As sent |
| type | string(32) | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| data | text (JSON), nullable | Mapped fields; cleared once settled |
| status | string(16), index | `received`, `processed`, `unmatched`, `needs_attention`, `rejected` |
| reason | string(64), nullable | e.g. `address_unconfirmed`, `leaver_is_admin`, `other_connector`, `superseded`, `no_open_plan`, `same_person`, `successor_unavailable` |
| leaver_uid | string(64), nullable, index | After matching |
| plan_id | bigint, nullable | |
| decided_by | string(64), nullable | For held events |
| received_at | bigint | Order is by `id` |

A held event is applied only if no later event for the same leaver was received.

### offboarding_hr_deliveries

Delivery log, newest 500 per connector. In Setup it holds at most 20 rows with `is_sample`, deleted on going live.

| Field | Type | Rules |
|-------|------|-------|
| connector_id | bigint, index | |
| event_id | string(128), nullable | |
| result | string(16) | `sample`, `test`, `accepted`, `duplicate`, `rejected`. Shown with the event's current status |
| is_sample | boolean | |
| payload | text | At most 64 KB, displayed as plain text |
| note | string(64), nullable | e.g. `callback_not_approved` |
| received_at | bigint | |

### offboarding_hr_callbacks

| Field | Type | Rules |
|-------|------|-------|
| connector_id, hr_event_id, plan_id | bigint | |
| url | text | Checked on every attempt |
| body | text (JSON) | |
| state | string(16) | `pending`, `delivered`, `expired`, `refused` |
| attempts | integer | |
| first_attempt_at, last_attempt_at, next_attempt_at | bigint, nullable | The last one is the time shown when polling. Retries after 1, 5, 15, 60 minutes, then hourly, up to 24 hours |
| last_status, last_response | integer, text, nullable | First 2 KB |

### offboarding_addr_trust

| Field | Type | Rules |
|-------|------|-------|
| uid | string(64), unique | |
| email_hash | string(64) | SHA-256 of the lower-case address |
| source | string(16) | `admin` or `confirmed` |
| set_by | string(64) | |

Removed when the address changes.

## Settings

App config, defined in `ConfigLexicon`.

| Key | Default | Who |
|-----|---------|-----|
| `team_leads_enabled` | `true` | Instance admin |
| `review_window_hours` | `48` | Instance admin |
| `default_cutoff_time` | `18:00` | Offboarding admin |
| `out_of_office_template` | Translated default of FR-043 | Offboarding admin |

## Account and file events

| Event | Effect |
|-------|--------|
| Leaver deleted | Open plan ends with `leaver_deleted` |
| Successor disabled or deleted | Preview closes; creator is told |
| Grant recipient deleted | Grants removed |
| Address changed | Trust record removed |
| Marked folder deleted, restored or removed for good | Mark follows or gets `gone_at` |

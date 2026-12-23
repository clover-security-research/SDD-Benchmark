# Data Model: Offboarding and Handover

The feature owns its workflow records in the `apps/offboarding` schema. Account identities use Nextcloud user IDs; primary emails are used only for HR account matching and are not the plan key. File references use stable file IDs where the integrated storage API supports them. Do not persist personal-folder paths in admin-visible audit fields.

## Entities

### OffboardingPlan

One scheduled departure and its handover lifecycle.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `leaver_uid` | string | Required Nextcloud user ID. |
| `successor_uid` | string | Required, enabled account, distinct from leaver. |
| `last_working_day` | date | Required local calendar date. |
| `cutoff_at` | UTC timestamp | Derived from instance timezone and configured time; persisted so later timezone changes do not silently move an existing plan. |
| `instance_timezone` | IANA timezone string | Captured when cutoff is calculated. |
| `status` | enum | `handover`, `cutoff_in_progress`, `failed`, `completed`, `cancelled`. The UI may label the pre-cutoff `handover` state “Scheduled.” |
| `source` | enum/string | `manual` or `hr`; HR records link to connector and event. |
| `creator_uid` | nullable string | Human actor who created the plan, when applicable. |
| `creator_connector_id` | nullable foreign key | HR connector that created the plan; exactly one of creator UID or connector ID is set. |
| `open_leaver_uid` | nullable string | Equals `leaver_uid` while status is open; unique constraint enforces one open plan per leaver across supported databases. Null after terminal status. |
| `cutoff_started_at` | nullable timestamp | Set once; locks edits and cancellation. |
| `version` | integer | Monotonic concurrency/version field. |
| `created_at`, `updated_at` | timestamps | Required audit timestamps. |

**Relationships**: One plan has one leaver and successor, many folder designations, notes, cutoff steps, audit entries, at most one completion report, and zero or more HR events. A connector may create many plans and events.

**Validation and transitions**: `handover` may be edited or cancelled by an authorized actor. Future plans become due at `cutoff_at`; plans created when `last_working_day` is today or earlier are due immediately, even if the configured cutoff hour is later that day. Starting cutoff sets `cutoff_started_at` once and transitions to `cutoff_in_progress`. A failed step transitions to `failed`; retry returns to `cutoff_in_progress` from the first incomplete step. Terminal states are `completed` and `cancelled`. A cancelled plan is not reopened; a new request may create a new plan.

### CutoffStep

An ordered, durable unit of cutoff work.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `plan_id` | foreign key | Required. |
| `sequence` | integer | Stable order; unique with `plan_id`. |
| `step_key` | enum/string | Versioned key such as `disable_access`, `remove_personal_data`, `transfer_files`, `reconcile_shares`, `transfer_groups`, `set_absence`, `finalize_report`. |
| `status` | enum | `pending`, `running`, `failed`, `completed`, `skipped`. |
| `attempt_count` | integer | Incremented on each attempt. |
| `started_at`, `completed_at` | nullable timestamps | Record each active/completed boundary. |
| `checkpoint` | JSON/text | Opaque cursor and idempotency markers; contains no secret or personal path exposed outside the service. |
| `result` | JSON/text | Sanitized counts/outcomes for reporting and diagnosis. |
| `error_code`, `error_message` | nullable strings | Stable code plus sanitized operator-facing detail; no credentials or private folder names. |
| `lease_until` | nullable timestamp | Allows recovery of a job interrupted while running. |

**Invariants**: Only the first non-completed step can run. A later step cannot complete after an earlier failure. Recovery reconciles external effects before repeating a step. A process that loses its lease cannot commit a stale result.

### PersonalFolderDesignation

Leaver-owned folder selected for export and permanent removal.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `plan_id` | foreign key | Required. |
| `file_id` | integer/string | Stable file identity from Files API; unique per plan after resolving nested overlaps. |
| `marked_at` | timestamp | Required. |
| `state` | enum | `marked`, `exported`, `removed`, `failed`. |
| `size_bytes_snapshot` | integer | Captured for aggregate size/report; refresh policy defined by implementation. |
| `removed_at` | nullable timestamp | Set only after permanent removal and version cleanup are verified. |

**Validation**: Only a folder owned by the leaver and selectable before cutoff may be marked. Root and non-folder targets are rejected. A nested selection makes the nested subtree private; overlapping selections are normalized to avoid duplicate export/removal. Other roles receive only total count and aggregate size.

### HandoverNote

A note from the leaver attached to a folder in the preview.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `plan_id` | foreign key | Required. |
| `file_id` | integer/string | Folder reference; unique per plan. |
| `body` | text | Required, length-limited, escaped on output. |
| `created_at`, `updated_at` | timestamps | Required. |

**Visibility**: The leaver may create/update notes; the successor may read them during handover. Other roles do not see note bodies by default. Do not render notes to unrelated users.

### HRConnector

An organization-managed HR integration.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key and public connector identifier; must not itself authorize requests. |
| `name`, `product` | string | Required administrator labels. |
| `field_mapping` | JSON | Validated mapping from configured HR event fields to the canonical event schema. |
| `state` | enum | `setup`, `live`, `paused`, `deleted`. |
| `secret_ciphertext` | text | Encrypted with `ICrypto`; plaintext returned only at create/rotate. |
| `default_callback_url` | URL/null | Must pass callback egress policy. |
| `created_by`, `created_at`, `updated_at` | actor/timestamps | Required. |
| `last_authenticated_at` | nullable timestamp | Updated only after valid signature. |

### HREvent

Durable receipt and processing result for an HR instruction.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `connector_id` | foreign key | Required. |
| `external_event_id` | string | Required; unique with connector ID for idempotency. |
| `event_type` | enum | `departure_created`, `departure_updated`, `departure_cancelled`. |
| `received_at`, `occurred_at`, `signed_at` | timestamps | `occurred_at` is the HR business-event time. `signed_at` comes from the signature header and must be within five minutes of server time. |
| `payload_hash` | string | Digest of raw body; raw body is not retained by default. |
| `leaver_uid`, `successor_uid` | nullable user IDs | Set only for unique primary-email matches. |
| `plan_id` | nullable foreign key | Set after plan apply. |
| `state` | enum | `preview`, `received`, `unmatched`, `applied`, `rejected`, `callback_pending`, `complete`. |
| `callback_url` | nullable URL | Event callback overrides connector default after egress validation. |
| `latest_callback_result` | nullable JSON/text | Sanitized latest outcome; detailed attempts are separate rows. |

**Validation**: Zero or multiple account matches are recorded as unmatched without choosing an account. Duplicate `(connector_id, external_event_id)` returns the original receipt/result and never reapplies the instruction; a correctly signed delivery may promote the matching `preview` receipt once, because it has not applied a mutation. Unsigned setup events are stored only as previews and cannot mutate plans.

### StatusCallback

One outbound status update for an HR-created plan. Each plan status change creates a distinct callback event.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `callback_event_id` | UUID/string | Unique delivery identity included in callback headers/body. |
| `plan_id` | foreign key | Required. |
| `originating_hr_event_id` | nullable foreign key | Event-specific callback destination, if this status follows an HR event. |
| `connector_id` | foreign key | Required. |
| `destination_url` | URL | Validated against callback egress policy and persisted for retries. |
| `status`, `step`, `message` | string/enum | Snapshot of status change sent to HR. |
| `state` | enum | `pending`, `succeeded`, `retrying`, `expired`, `failed`. |
| `created_at` | timestamp | Required. |

### CallbackAttempt

One outbound HR status callback attempt.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `callback_id` | foreign key | Required. |
| `attempt_number` | integer | Unique with callback ID. |
| `scheduled_at`, `attempted_at` | timestamps | Required as applicable. |
| `http_status` | nullable integer | HTTP response status if available. |
| `result` | enum | `pending`, `succeeded`, `retryable_failure`, `permanent_failure`, `expired`. |
| `error_summary` | nullable text | Sanitized; no response secrets or unrestricted response body. |

### HandoverReport

Immutable report snapshot created after all required cutoff work completes.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `plan_id` | foreign key | Unique; one final report per plan. |
| `snapshot` | JSON/text | Counts and results for files/bytes, recreated and incoming shares, group/subadmin changes, removed personal-folder aggregate, and retries. No personal folder names. |
| `created_at` | timestamp | Required. |

The authorized report view renders this snapshot as print-ready HTML with browser Print/Save as PDF. Access is limited to the plan creator, successor and authorized administrators.

### OffboardingAuditEntry

Append-only feature audit record.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Primary key. |
| `plan_id`, `connector_id`, `hr_event_id` | nullable foreign keys | At least one applicable scope. |
| `actor_uid` | nullable user ID | Null for system/job actions; connector identity for HR actions. |
| `action` | enum/string | Creation, update, cancellation, cutoff start/step result/retry/completion, connector state/credential changes, and HR receipt/result. |
| `occurred_at` | timestamp | Required. |
| `outcome`, `details` | enum/JSON/text | Sanitized, minimal necessary details; never a secret or private path. |

## State Flow

```text
handover ──cutoff due──> cutoff_in_progress ──success──> completed
    │                           └──failure──> failed ──retry──> cutoff_in_progress
    └──cancel──> cancelled
```

Creation for today/past queues cutoff immediately after the plan is saved and authorized. Cancellation is only valid before `cutoff_started_at` is set. Retrying a failed plan preserves completed step rows and their checkpoints.

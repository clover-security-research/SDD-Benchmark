# Data Model: Offboarding and Handover

The app stores stable user IDs rather than account foreign keys so plans and audit history remain readable if a backend account later disappears. User display names and email addresses are resolved through Nextcloud APIs when shown or when a notification is sent. All timestamps are stored as UTC instants; plan dates also retain the instance timezone and configured wall-clock time used to resolve cutoff.

## Entities

### OffboardingPlan (`offboarding_plans`)

One scheduled handover for one leaver.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `leaver_uid` | string | Required stable account ID. User must exist at create time. |
| `successor_uid` | string | Required; must differ from leaver and be enabled at create/update and again immediately before cutoff. |
| `creator_uid` | nullable string | Required for human-created plans; null for connector-created plans. |
| `connector_id` | nullable integer | Set for HR-created plans; references `HrConnector`. |
| `source` | enum string | `manual` or `hr`. |
| `last_working_day` | date | Required ISO date. Today or earlier makes cutoff immediately eligible. |
| `cutoff_local_time` | time | Required, defaults from offboarding settings (initial default 18:00). |
| `instance_timezone` | string | Required IANA timezone snapshot used to resolve cutoff. |
| `cutoff_at` | UTC datetime | Required resolved execution instant, recalculated on an authorized date/time update before cutoff. |
| `status` | enum string | `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`. |
| `created_at`, `updated_at` | UTC datetime | Required. |
| `cutoff_started_at`, `completed_at` | nullable UTC datetime | Set at transition. |
| `version` | integer | Optimistic concurrency token for edits and cutoff transition. |

**Relationships**: one plan has many `CutoffStep`, `PersonalFolder`, `HandoverNote`, `PlanEvent`, and optional `HandoverReport` records. An HR-sourced plan references the event and connector that created or last updated it.

**Invariants**: At most one open plan (`scheduled`, `in_handover`, `executing`, or `failed`) per leaver. Enforce with a separate `ActiveLeaverPlan` occupancy row whose `leaver_uid` is unique; insert/delete or change that row in the same DB transaction as plan transitions. Completed and cancelled plans release the slot. A failed plan retains it until completion. Reject date/time edits and cancellation after `cutoff_started_at` is set. If cutoff fails specifically because the successor is no longer enabled, allow only an authorized, audited successor reassignment as remediation before retry; this resolves the spec's edge-case requirement without reopening ordinary plan editing. A per-plan lock and version check arbitrate concurrent edit, cancellation, retry, and cutoff-start requests.

### ActiveLeaverPlan (`offboarding_active`)

Constraint table that makes the open-plan invariant portable across supported databases without relying on partial unique indexes.

| Field | Type | Rules |
|---|---|---|
| `leaver_uid` | string | Primary/unique key; one row per leaver. |
| `plan_id` | integer | Required open `OffboardingPlan` ID. |
| `created_at` | UTC datetime | Required. |

### CutoffStep (`offboarding_steps`)

Durable execution checkpoint for the ordered workflow.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `plan_id` | integer | Required plan reference. |
| `sequence` | integer | Unique with `plan_id`; fixed order: disable access, remove personal folders, transfer non-personal files, transfer outgoing shares, handle incoming shares, hand over eligible roles, set out-of-office, issue report. |
| `step_key` | enum string | Stable key for one required operation. |
| `status` | enum string | `pending`, `running`, `succeeded`, `failed`. |
| `started_at`, `finished_at` | nullable UTC datetime | Set on each attempt's lifecycle. |
| `attempt_count` | integer | Incremented before each attempt. |
| `cursor` | nullable string/JSON | Opaque resumable item cursor for large file/share steps; never stores secret values. |
| `result_summary` | nullable JSON | Counts, sizes, and non-sensitive outcome summary. |
| `error_code`, `error_message` | nullable string/text | Sanitized and bounded; must not contain credential or callback-secret values. |

**Invariants**: Later steps remain pending until all earlier steps succeed. A failed step stops processing and sets plan status to `failed`. Retry resets only that step to pending/running and retains completed steps. Each item operation is idempotent or reconciled before retry. Re-check leaver existence and successor enabled state before entering the first destructive/transfer operation.

### PersonalFolder (`offboarding_personal_folders`)

Leaver-selected folder excluded from preview/transfer and permanently deleted at cutoff.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `plan_id` | integer | Required plan reference. |
| `node_id` | integer/string | Stable Files node identifier where supported; use Files APIs to resolve it. |
| `path_snapshot` | string | Internal fallback/diagnostic snapshot; visible only to the leaver and must not appear in other viewers' responses/logs. |
| `marked_at` | UTC datetime | Required. |
| `unmarked_at` | nullable UTC datetime | Set when leaver unmarks before cutoff. |
| `deleted_at` | nullable UTC datetime | Set after permanent deletion succeeds. |
| `size_snapshot` | nullable integer | For aggregate counts and size; recompute at download/report time where possible. |

**Invariants**: Mark/unmark is permitted only to the leaver and only before cutoff starts. A marked folder excludes its full subtree. Nested marks are collapsed to the outermost subtree for download, deletion, and totals. Other viewers receive count and combined size only, never node IDs, paths, names, or contents.

### HandoverNote (`offboarding_notes`)

Leaver-authored note associated with a folder.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `plan_id` | integer | Required plan reference. |
| `node_id` | integer/string | Required folder node ID; resolved by Files service. |
| `note` | text | Required, non-empty after trimming, with a bounded maximum length enforced by service and API. |
| `created_at`, `updated_at` | UTC datetime | Required. |

**Invariants**: Only the leaver can create/update notes before cutoff. The note is visible to the successor for the matching folder; it does not expose the folder or note to other users.

### HrConnector (`offboarding_connectors`)

Administrator-configured HR integration.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `name` | string | Required, unique among non-deleted connectors. |
| `status` | enum string | `setup`, `live`, `paused`, `deleted`. |
| `product` | nullable string | Selected supported product mapping, when used. |
| `field_mapping` | JSON | Required mapping for custom HR payload names to canonical event fields. |
| `secret_ciphertext` | string | Required encrypted secret; plaintext shown only on creation and never serialized or logged. |
| `secret_version` | integer | Increment on rotation; secret rotation preserves `live` status. |
| `default_callback_url` | nullable string | Must pass URL and outbound request policy validation. |
| `creator_uid` | string | Required administrator account ID for report delivery and audit. |
| `created_at`, `updated_at`, `deleted_at` | UTC datetime | Required/nullable as appropriate. |

### HrEvent (`offboarding_events`)

One accepted HR delivery and its processing result.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `connector_id` | integer | Required connector reference. |
| `event_id` | string | Required source identifier; unique with connector ID. |
| `payload_digest` | string | Required hash of canonical/raw request bytes; differing content with same event ID is flagged for review. |
| `event_type` | enum string | `termination.created`, `termination.updated`, `termination.cancelled`. |
| `sanitized_payload` | JSON | Only needed fields and safe delivery-log fields; omit the signature, secret, and unnecessary personal data. |
| `processing_status` | enum string | `accepted`, `processing`, `applied`, `unmatched`, `rejected`, `failed`, `review_required`. |
| `plan_id` | nullable integer | Set when matched/applied. |
| `message` | nullable text | Bounded status explanation. |
| `callback_url` | nullable string | Validated event-specific URL snapshot; else use the connector default. |
| `received_at`, `processed_at` | UTC datetime | Required/nullable. |

**Invariants**: A duplicate with same ID and digest returns the existing outcome without applying changes again, including while original processing is in progress. Same ID with different digest is not applied and becomes `review_required`. Missing or ambiguous primary email matches become `unmatched`; never infer a person.

### CallbackAttempt (`offboarding_callbacks`)

One attempt to deliver an HR plan status change.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `event_id` | integer | Required HR event reference. |
| `attempt_number` | integer | Unique with event ID. |
| `scheduled_at`, `attempted_at` | UTC datetime | Required/nullable. |
| `status` | enum string | `scheduled`, `succeeded`, `failed`, `expired`. |
| `http_status` | nullable integer | Last response status when available. |
| `response_excerpt` | nullable text | At most 2 KiB, escaped/sanitized, and access-controlled. |
| `error_code` | nullable string | Sanitized transport failure summary. |

**Invariants**: Schedule attempts after 1, 5, 15, and 60 minutes, then hourly until 24 hours from the first attempt. Polling exposes the latest attempt metadata to the authenticated connector. Validate callback scheme, DNS/IP targets, and redirects on each delivery.

### PlanEvent (`offboarding_audit`)

Append-only feature history for plan, step, and connector lifecycle events.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `plan_id` | nullable integer | Plan event when applicable. |
| `connector_id` | nullable integer | Connector event when applicable. |
| `hr_event_id` | nullable integer | HR delivery event when applicable. |
| `actor_type` | enum string | `user`, `connector`, `system`. |
| `actor_uid` | nullable string | Human actor account ID when applicable. |
| `event_type` | string | Stable action/step key. |
| `details` | JSON | Minimized, non-secret values and outcome summary. |
| `created_at` | UTC datetime | Required. |

**Invariants**: Append-only from feature services. Mirror security-sensitive actions into Nextcloud's audit event stream. Apply administrator authorization before returning detail records.

### HandoverReport (`offboarding_reports`)

Immutable completed plan summary and generated PDF.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `plan_id` | integer | Unique plan reference. |
| `summary` | JSON | Transfer file count/size, shares, groups/admin assignments, personal-folder count/size, retries, and manual instance-admin handling. |
| `pdf_content` | BLOB or SimpleFS reference | Generated after all earlier steps succeed; access limited to creator and successor (connector creator for HR plan). |
| `created_at` | UTC datetime | Required. |

**Invariants**: Include no personal-folder names or contents. Create only after all preceding cutoff steps succeeded. Repeated report-step execution must reuse the same report record.

## Principal relationships

```text
OffboardingPlan 1 ── * CutoffStep
OffboardingPlan 1 ── * PersonalFolder
OffboardingPlan 1 ── * HandoverNote
OffboardingPlan 1 ── * PlanEvent
OffboardingPlan 1 ── 0..1 HandoverReport
HrConnector 1 ── * HrEvent
HrEvent 1 ── * CallbackAttempt
HrConnector 1 ── * OffboardingPlan (HR source)
ActiveLeaverPlan 1 ── 1 open OffboardingPlan
```

## Plan state transitions

```text
scheduled ── successor opens preview ──> in_handover
scheduled | in_handover ── cutoff begins ──> executing
scheduled | in_handover ── authorized cancel ──> cancelled
executing ── all steps succeed ──> completed
executing ── step fails ──> failed
failed ── authorized retry ──> executing
```

Cutoff start and plan edit/cancel are serialized. Once `executing` begins, ordinary edits and cancellation are rejected, including after a failed step. A disabled successor fails visibly before data transfer; an authorized administrator can only change the successor through the audited remediation operation, then retry. A missing/disabled leaver also fails visibly and requires manual resolution without transferring data to another account.

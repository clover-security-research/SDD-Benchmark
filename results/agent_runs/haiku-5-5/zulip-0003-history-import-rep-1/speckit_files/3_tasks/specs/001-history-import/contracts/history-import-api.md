# Contract: History Import Internal API, Events, and Audit

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

These are internal endpoints for the Organization settings → Import history page. They are not part of the public REST API (research D11). Paths follow the `/json/` convention of the web app. Confirm the exact style against `zerver/views/` during implementation.

## Access

- Every endpoint requires an authenticated user who is an organization owner, or a member of the `can_import_history_group` (FR-002).
- Users without access receive an authorization error for every endpoint, and the import list is not returned (spec US1 scenario 5).
- Owners can change `can_import_history_group` only (FR-050).

## Endpoints

### List imports

`GET /json/history_imports`

Response: `{ "history_imports": [HistoryImportSummary] }`.

`HistoryImportSummary`: `id`, `source`, `status`, `created_by` (user id), `approved_by`, `approved_at`, `scheduled_start`, `current_phase`, `phase_counts`, `date_created`. The `summary` and `preview` are returned only by the detail endpoint.

Satisfies FR-001, FR-007 (status view), FR-043 (progress).

### Start an import

`POST /json/history_imports`

Request (form or multipart):
- `source`: `slack` | `mattermost` | `microsoft_teams` (required)
- `archive_upload` (file) or `archive_link` (https URL). Exactly one (FR-004).
- `credentials`: source-specific fields required by the existing importers (FR-003).

Response: `{ "history_import": HistoryImportSummary }` with `status: "setting_up"` then `previewing`.

Errors:
- `archive_link` not https: refused (FR-005).
- Upload above the server's maximum data import size: refused (FR-004).
- Feature disabled for this server or organization: refused (FR-049, FR-051).

Side effects: enqueues a `history_import_preview` event (research D8). No archive copy is stored for links (FR-006). Writes audit entry `history_import_created` (FR-048).

### Get an import

`GET /json/history_imports/{history_import_id}`

Response: `{ "history_import": HistoryImportDetail }` where `HistoryImportDetail` adds `preview`, `excluded_source_channels`, `summary`, `failure_reason`, `archive_link_host` (host only, never the full link), and `blocking_issues`.

Must not return `credentials` or the full `archive_link` (FR-047; secret-bearing URLs).

### Update an import (before run start)

`PATCH /json/history_imports/{history_import_id}`

Accepted fields, each allowed only while `status` is before `running`:
- `scheduled_start` (ISO 8601 with offset; null for "as soon as approved") (FR-018, FR-016)
- `excluded_source_channels` (list) (FR-013). Allowed only while `awaiting_approval` or `previewing`. Changing it after approval requires re-approval (see Notes).
- `archive_link` (https only). Keeps preview, approval, and schedule (FR-007, spec US8 scenario 1). Triggers a re-download and re-check for preview consistency.

Errors: any change after `running` begins is refused with a conflict error (spec US8 scenario 2; FR-019).

### Submit

`POST /json/history_imports/{history_import_id}/submit`

Preconditions: preview is complete and `blocking_issues` is empty (spec edge cases). Non-owner submissions move to `awaiting_approval` and notify owners (FR-014). Owner submissions move to `approved` (FR-015).

### Approve (owners only)

`POST /json/history_imports/{history_import_id}/approve`

Preconditions: `awaiting_approval`; approver is an owner other than the import manager. Records `approved_by`, `approved_at` (FR-021). Queues the run for `scheduled_start`, or immediately when null (FR-016, FR-017). Writes audit entry `history_import_approved`.

### Decline (owners only)

`POST /json/history_imports/{history_import_id}/decline`

Preconditions: `awaiting_approval`. Writes nothing to the organization (FR-020). Records `declined_by` and `declined_at` (FR-021). Writes audit entry `history_import_declined`.

### Cancel

`POST /json/history_imports/{history_import_id}/cancel`

- Import manager may cancel before approval (FR-019).
- Owners may cancel an approved import before run start (FR-019).
- Refused once `running` (spec US2 scenario 6).
- Records `cancelled_by` and `cancelled_at` (FR-021). Writes audit entry `history_import_cancelled`.

## Events (server_events)

Type: `history_import`. Recipients: the import manager and organization owners (FR-043). Fields: `history_import_id`, `status`, `current_phase`, `phase_counts`. Sent when status or phase changes and at a bounded interval during writes, so the page updates without reload (spec US7 scenario 1).

Worker event types (queue `deferred_work_high_latency`, research D8):
- `history_import_preview`: `{ history_import_id }`
- `history_import_run`: `{ history_import_id }`

## Notifications (direct messages)

Sent by the system bot, not as imported messages (FR-044, FR-045):
- Preview ready: to the import manager. Spec US1 scenario 1.
- Approval requested: to every owner, with the preview summary and Approve / Decline links (FR-014).
- Run completed: to the import manager and every owner, with the summary counts and the list of files not downloaded with reasons (FR-044, FR-042, SC-007).
- Run failed: to the import manager and every owner (FR-045).

These notifications follow the normal notification rules for system messages. They are not imported messages and do not carry any import marker (FR-035 applies to imported history only).

## Audit log entries

`AuditLogEventType` additions (research D12):
- `history_import_created`
- `history_import_submitted`
- `history_import_approved`
- `history_import_declined`
- `history_import_started`
- `history_import_completed`
- `history_import_failed`
- `history_import_cancelled`

Each entry records `history_import_id` and the summary counts when available (FR-048).

## Error handling

- Expired archive link during a run: the run stops at the current committed batch, is marked `failed`, and the import manager is notified. Replacing the link (PATCH) and starting again resumes from the last committed batch (FR-045; spec edge case).
- Network refusals from the outbound policy (research D5) are reported per file in the summary, not as a run failure (FR-042).

## Notes

- Changing excluded channels after approval would change what the approver saw. The plan treats that as requiring a new submission and approval. This is a decision made here; the spec does not state it. Record it in the review.
- No endpoint returns message content from imported history.
- Errors use the standard Zulip JSON error shape used by the existing `/json/` endpoints.

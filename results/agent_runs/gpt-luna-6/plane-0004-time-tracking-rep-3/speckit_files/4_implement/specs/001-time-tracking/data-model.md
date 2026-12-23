# Time Tracking Data Model

This model extends the existing Django/PostgreSQL schema. All entities use the repository's UUID and audit conventions unless noted. Workspace and project references must be validated against the route workspace; never trust client-supplied tenant IDs. Money uses fixed precision decimals and ISO 4217 currency codes. Durations use integer minutes.

## Entities

### Workspace time-tracking settings

Extend workspace settings (or add a one-to-one settings record if the workspace settings endpoint is not backed by a suitable model):

- `workspace` (unique FK)
- `is_time_tracking_enabled` (boolean; subject to instance availability configuration)
- `default_approver` (nullable workspace-member FK)
- `rounding_minutes` (enum: 1, 5, 6, 15; default 1)
- `calendar_suggestions_enabled` (boolean; default true)
- `calendar_allowed_hosts` (normalized host list; admin-maintained)

Changing rounding applies only to newly recorded durations. Monday remains fixed and is not a setting.

### Project time-tracking settings

Extend `Project`, which already has `is_time_tracking_enabled`:

- `is_time_tracking_enabled` (existing field; default false)
- `time_tracking_client_name` (nullable string)
- `time_tracking_default_billable` (boolean; default true)

Project availability requires both workspace/instance availability and this project flag.

### TimeSheet

One approval aggregate for a person's ISO week.

- `workspace`, `person`, `week_start` (local Monday date), `week_end` (derived Sunday date)
- `status`: `draft`, `submitted`, or `approved`
- `approver` (nullable current approver FK), `submitted_at`, `approved_at`, `approved_by`
- `rejected_at`, `rejected_by`, `rejection_reason`
- `reopened_at`, `reopened_by`
- audit fields

**Constraints and transitions**:

- Unique `(workspace, person, week_start)`; `week_start` must be a Monday.
- First access or write creates the sheet idempotently.
- `draft -> submitted -> approved`; rejection transitions `submitted -> draft`; admin reopen transitions `approved -> draft` only when no sent export includes it.
- Submitted sheets remain editable by the owner; approval and reopen are atomic and update all dependent views.
- Approval routing is recalculated on submission and resubmission.

### TimeSheetRow

Retains a work item in a sheet with no hours.

- `timesheet`, `issue`, `added_at`, `added_by`, optional `sort_order`
- Unique `(timesheet, issue)`
- Validate the work item belongs to the same workspace and to a project enabled for time tracking when the row is created. Existing rows may remain visible if project tracking is later disabled.

### TimeEntry

Recorded work against an issue. Approval state is derived from its `timesheet`.

- `workspace`, `project`, `issue`, `timesheet`, `person`
- `entry_date` (date in the person's configured timezone), `duration_minutes` (integer 1–1,440)
- `description` (nullable, max 2,000 chars), `is_billable`
- `source`: `timer`, `manual`, `timesheet`, `calendar`, `integration`
- optional `calendar_suggestion`, `integration_idempotency_key`
- audit fields including actor (`created_by`/`updated_by`) distinct from `person`

**Validation and invariants**:

- `timesheet.workspace/person/week_start` must match entry workspace/person/date.
- Issue, project, sheet, and workspace must agree. The project must have tracking enabled for new or edited entries; archived/closed issues are allowed.
- Members and guests write for themselves. Project admins may write/edit/delete for people in their project. Reject changes to approved sheets. Submitted sheet edits remain allowed to its owner and authorized admins.
- The configured rounding is applied at recording time; store the resulting canonical integer minutes.
- Approved entries prevent deletion of the associated work item. Unapproved entry cleanup follows the existing soft-delete behavior for the work item.

### RunningTimer

Persistent timer state, separate from finalized entry data so the stop dialog can be edited before save.

- `workspace`, `person`, `project`, `issue`, `started_at`, nullable `stopped_at`
- nullable `saved_entry` one-to-one; `description`, `is_billable` draft fields
- `status`: `running`, `stopped`, `saved`, `discarded`
- audit fields

**Constraints**:

- Partial unique constraint on `(workspace, person)` where `status='running'`.
- Start, stop, switch, and save are transactional. Starting a new timer stops and saves the previous running timer before creating the next.
- Elapsed time is calculated from timestamps, not browser state. Apply rounding when saving the resulting entry.

### TimeSheetActivity

Append-only week-level activity stream.

- `timesheet`, `actor`, `event_type` (`submitted`, `approved`, `rejected`, `commented`, `reopened`, `entry_changed`)
- `message`/`reason` (nullable), `metadata` JSON, created timestamp
- Comments use `event_type='commented'`; rejection requires a non-empty reason.

Work-item entry create/update/delete also emits the existing issue activity record so the Time tab and work-item activity history can explain changes.

### CalendarFeed

One private feed per person/workspace.

- `workspace`, `owner`, encrypted `feed_url`, normalized `host`
- `last_synced_at`, `next_sync_allowed_at`, `consecutive_failures`, `paused_at`
- `last_http_status`, bounded `last_error`, bounded `response_excerpt` (maximum 2 KB)
- Unique `(workspace, owner)`

Only owner/admin endpoints may access diagnostics; only the owner sees the feed's host in personal settings. Remove the URL and outstanding suggestions when disconnected. Never serialize the full URL.

### CalendarSuggestion

An event candidate, not yet a time entry.

- `feed`, `workspace`, `owner`, `event_uid`, `occurrence_start`, `occurrence_end`
- `summary`, `description_excerpt`, nullable suggested `issue`
- `status`: `suggested`, `converted`, `dismissed`
- nullable `time_entry` one-to-one, `synced_at`
- Unique `(feed, event_uid, occurrence_start)`

Create suggestions only for timed busy occurrences in the current or previous local week. Omit all-day and free events. Convert idempotently so one occurrence creates at most one entry.

### MemberRate and ProjectBillRate

Effective-dated private rate records.

**MemberRate** fields: `workspace`, `person`, `valid_from`, `bill_rate`, `cost_rate`, `currency`.

**ProjectBillRate** fields: `workspace`, `project`, `person` (nullable for project-wide override), `valid_from`, `bill_rate`, `currency`.

- Enforce one record per subject and `valid_from`; currency is a normalized ISO 4217 code and rate values are non-negative decimals.
- A project-specific bill rate for the person/entry takes precedence over that person's default bill rate. Cost always uses the person's effective cost rate.
- Require a project override currency to match the person's effective member-rate currency for overlapping dates. Reject a rate update that would make billable value and cost incomparable; no implicit FX conversion is supported.
- Rate values and derived billable value/cost/margin are only serialized to workspace admins and billing managers.
- Resolve by entry date. Billable value and cost, and therefore margin, use the same effective currency. Different people/projects may still produce different currencies; reports and exports group/split by currency and never perform implicit conversion.

### WorkspaceBillingManager

Grants financial access independently of workspace role.

- `workspace`, `member`, `granted_by`, `created_at`
- Unique `(workspace, member)`
- Only workspace admins may create/remove grants. Authorization must check this record plus workspace-admin status on every request.

### TimeReport

Saved, shareable definition; the result is recalculated/cached per viewer scope.

- `workspace`, `created_by`, `name`, optional `description`
- `definition` JSON containing bounded date range, allowed grouping, filter values, and selected non-sensitive columns
- `is_shared` boolean; shared links require authentication and still use viewer-specific scope
- audit fields

Reject unknown dimensions/filters/columns and unbounded ranges exceeding the service's supported query limits. Financial columns are permission-derived and cannot be persisted as an authorization grant.

### TimeExport and TimeExportFile

Auditable, immutable finance output.

**TimeExport** fields: `workspace`, `created_by`, `kind` (`billing` or `payout`), `period_start`, `period_end`, optional client/project scope, `status` (`queued`, `processing`, `completed`, `failed`), `sent_at`, `sent_by`, filters, and audit timestamps.

**TimeExportFile** fields: `export`, `currency`, provider (`csv` or `xero_csv`), storage key, checksum, row count.

**TimeExportEntrySnapshot** fields: `export_file`, source `time_entry`, and immutable exported values (entry date, person/work item labels, description, duration, billable flag, effective rates, amount, currency, source approval timestamp).

- Include approved entries only; payout includes approved contractor hours with effective cost rates; billing includes approved billable entries.
- Snapshot row membership and values at generation. Split output by currency. Reopening is blocked if any sent export snapshot references the sheet.
- Formula-sanitize all CSV/Xero CSV cells.

## Reporting Indexes and Cache

Add database indexes based on actual query filters, beginning with composite indexes on `(workspace, entry_date)` and `(workspace, project, entry_date)`, plus `(workspace, person, entry_date)` for `TimeEntry` and `(workspace, week_start, status)` for `TimeSheet`; retain foreign-key indexes for report groupings. Confirm final ordering and query plans against representative data during implementation. Store no durable report cache rows initially; Redis entries expire within 600 seconds and are keyed by report definition, data freshness bucket, and permission-scope fingerprint. Export generation always queries current approved data.

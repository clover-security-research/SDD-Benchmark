# Data Model: Time Tracking

This describes the logical PostgreSQL model. New backend records use the existing UUID/audit base model and workspace/project scoping conventions. Exact Django field declarations and migration names are implementation work.

## Workspace and project configuration

### Workspace time-tracking settings

One settings record per workspace (or equivalent fields on the existing workspace settings model).

- **Fields**: workspace; feature enabled; default approver (nullable workspace member); rounding increment (`1`, `5`, `6`, or `15`, default `1`); calendar suggestions enabled; approved calendar hostnames; timestamps/audit fields.
- **Relationships**: one-to-one with workspace; default approver references an active workspace member.
- **Validation**: hostnames normalized before comparison; only workspace administrators may update these fields.

### Project time-tracking settings

Extend the existing `Project` fields rather than create a second project settings entity.

- **Fields**: existing `is_time_tracking_enabled`; client name; default billable flag (default `true`).
- **Validation**: project admins can change project settings; only an enabled workspace and enabled project allow new time entries.

### Billing manager designation

Add a `is_billing_manager` designation to the workspace member record, or an equivalent workspace-scoped designation relation if existing membership lifecycle constraints require it.

- Workspace administrators assign/remove the designation.
- Only workspace administrators and designated billing managers can access rates, financial report fields, and time exports.

## Worklog and timer

### TimeEntry

One dated record of time against one accessible work item.

- **Fields**: workspace, project, work item, person, timesheet, work date, timezone snapshot, duration minutes, description (maximum 2,000 characters), billable flag, source (`timer`, `manual`, `timesheet`, `calendar`, `integration`), optional external source/idempotency key, audit timestamps/actors.
- **Relationships**: belongs to workspace/project/work item/person and one timesheet week; may be referenced by a calendar suggestion and one or more exports.
- **Validation**: duration is an integer from 1 to 1,440 minutes; enforce configured rounding at save; work item and project must match; project and workspace feature gates must be enabled for creation; project default billable flag supplies the default; never accept a different person's identity from a non-admin integration request.
- **Locking**: create/update/delete is refused when its timesheet is approved, except after a valid administrator reopen. Disabling time tracking does not invalidate historical records.
- **Indexes**: workspace/work date; workspace/person/work date; project/work date; work item/work date; timesheet/source/work item/work date.

### RunningTimer

At most one live timer per user across all projects and devices.

- **Fields**: workspace, project, work item, user, started-at UTC timestamp, timezone snapshot, optional description, billable flag, stopped-at timestamp (null while active), timestamps.
- **Relationships**: on stop, creates exactly one `TimeEntry` using the local start date and stored timezone.
- **Validation/state**: start/replace/stop operations run atomically and lock the user's timer row; a partial unique constraint enforces one row with null `stopped_at` per user. Stop duration is rounded, must resolve to 1–1,440 minutes, and the timer auto-stops at 24 hours. Starting a new timer stops and saves the prior one before creating the new timer.

## Weekly timesheets and approval

### Timesheet

One personal ISO week per user, including an empty week opened before time is logged.

- **Fields**: workspace, person, Monday `week_start`, timezone snapshot, status (`draft`, `submitted`, `approved`), assigned approver (nullable when workspace admins review), submitted-at, approved-at, approved-by, rejection reason (latest rejection), reopened-at, audit timestamps.
- **Relationships**: has rows, entries, and activity events; approver references a workspace member.
- **Constraints**: unique workspace/person/week start. Week start is a Monday. Entry's saved local date falls within its linked week according to the timezone snapshot.
- **Transitions**: `draft -> submitted -> approved`; `submitted -> draft` on rejection; `approved -> submitted` on permitted reopen. Owner edits during `submitted` leave it submitted and add activity. Workspace admins may reopen only if no included export is marked sent.
- **Approver selection**: project lead of the project with most logged minutes; ties use the project with the newest entry; if no project lead exists use the workspace default approver; if that is absent route to the workspace-admin review queue.

### TimesheetRow

A retained work item row, including rows with no entries.

- **Fields**: timesheet, project, work item, created-by, sort order, timestamps.
- **Constraints**: unique timesheet/work item; work item must be visible to the person and eligible under the project's time-tracking gate when added.
- **Behavior**: rows are created automatically when an entry is created and can also be added without hours. Timesheet display joins the row to the work item to show identifier, title, state, priority, and project.

### TimesheetActivity

Audit trail for timesheet edits, submission, approval, rejection, and reopening.

- **Fields**: timesheet, actor, action, optional entry/row reference, structured change data, rejection comment when applicable, created-at.
- **Validation**: append-only from product workflows. Entry mutations also append corresponding `IssueActivity` records for the work item.

## Calendar connection

### CalendarFeed

One read-only ICS feed per user and workspace.

- **Fields**: workspace, owner, encrypted full feed address, normalized display host, state (`active`, `paused`, `failed`), last checked/success timestamps, consecutive failure count, failure status, error excerpt (maximum 2 KB), manual refresh throttle timestamp, timestamps.
- **Constraints**: unique workspace/owner; host must be permitted by public URL rules or the workspace's approved host list.
- **Security**: full address is encrypted at rest, never included in API responses/logs, and cleared on disconnect. Private-network hosts are permitted only through exact administrator-approved hostnames and still use pinned-IP fetching.

### CalendarSuggestion

A timed, busy calendar occurrence offered for optional conversion.

- **Fields**: feed, provider event UID, recurrence instance key, title, starts/ends timestamps, source timezone, matched work item (nullable), converted time entry (nullable), converted-at, source update token/etag when available.
- **Constraints**: unique feed/event UID/recurrence instance; exclude all-day events and `TRANSP:TRANSPARENT`/free events; only retain occurrences in the current or previous ISO week.
- **Behavior**: parse recognizable work item identifiers for a suggested match; conversion requires user confirmation and normal project/work-item permission checks. Disconnect removes unconverted suggestions but keeps created entries.

## Rates, reports, and exports

### MemberRate

Effective-dated financial rates for a workspace person.

- **Fields**: workspace, person, effective-from date, optional effective-to date, currency code, bill rate, cost rate, timestamps/actors.
- **Validation**: non-negative decimal values, valid currency code, and no overlapping effective periods that make a person's applicable rate ambiguous. Only billing managers/workspace administrators can read or change rates.

### ProjectBillRateOverride

Optional effective-dated bill rate for a person/project combination.

- **Fields**: workspace, project, person, effective-from/to dates, currency, bill rate, timestamps/actors.
- **Validation**: non-negative decimal; no overlapping ambiguous periods. When present for the entry date, overrides the member bill rate. The member cost rate remains the payout rate.

### SavedTimeReport

A shareable report definition; results are always computed using the current viewer's permissions.

- **Fields**: workspace, creator, name, definition JSON (date range, supported grouping, filters, selected measures), visibility, timestamps.
- **Validation**: allowlisted groupings (`project`, `person`, `client`, `week`, `label`) and filters (`project`, `person`, `billable`, `approval status`); no arbitrary SQL or serialized result data. A shared link exposes the definition only, not a permission snapshot.

### TimeExport and TimeExportEntry

Auditable billing or contractor payout handoff.

- **TimeExport fields**: workspace, creator, kind (`billing`, `payout`), period, project/client scope, format (`standard_csv`, `xero_csv` where applicable), status, file reference, generated-at, sent-at, sent-by.
- **TimeExportEntry fields**: export, time entry, exported hours, applied rate, currency, amount snapshot.
- **Validation**: only billing managers/workspace administrators may create or mark sent; included time entries must be approved; billing includes billable entries; payout includes contractor hours. Distinct currencies remain separate. Sent records are immutable and prevent reopening any included week.

## Principal integrity and query rules

- Workspace/project/work-item relationships must be consistent on every entry and rate override.
- User-facing lists scope records to the viewer before serialization or aggregation.
- Financial fields are conditionally serialized only for authorized financial roles; summary responses for others contain hours, billable hours, and approved hours only.
- Add report-filter indexes and inspect query plans against the two-million-entry target. Do not sum across currencies.
- Work item deletion is refused if approved time exists, at the shared deletion/service layer so alternate API entry points cannot bypass the rule.


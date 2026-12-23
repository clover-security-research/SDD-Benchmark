# Time Tracking Data Model

This is the proposed logical schema. Use UUID primary keys and inherited creation/update audit fields from `BaseModel`. Persist timestamps in UTC; derive week boundaries and calendar dates from the owner's timezone snapshot. Use generated Django migrations and enforce invariants in both domain services and database constraints where supported.

## Entities

### Workspace time settings

One settings record per workspace, created with defaults when time tracking is first configured.

| Field | Type | Rules |
|---|---|---|
| workspace | FK, unique | Workspace owning the settings |
| default_approver | nullable FK user | Must be an active workspace member |
| rounding_minutes | small integer | One of 1, 5, 6, 15; default 1 |
| calendar_suggestions_enabled | boolean | Workspace-level feature switch |

Add related `CalendarHostAuthorization` rows (`workspace`, normalized hostname, enabled, audit fields). A URL can only be fetched when its host is authorized; customer-authorized internal calendar hosts are supported subject to safe destination validation.

### Billing manager grant

`BillingManagerGrant` joins a workspace and active user. Unique on `(workspace, user)` while not deleted. Only workspace admins can grant or revoke this role. The grant permits rate administration, cost/margin visibility, and exports; it does not imply project membership.

### Time entry

One dated work interval in normalized minutes for a work item and person. Entry rows are the source of truth for work-item totals, timesheet cells, reports, and export selection.

| Field | Type | Rules |
|---|---|---|
| workspace, project | FK | Derived from the work item; must match the issue and timesheet scope |
| issue | FK work item | Archived/closed items remain valid; issue deletion is restricted when approved entries exist |
| timesheet | FK | Owner and work date must fall within the timesheet week |
| row | FK timesheet row | Unique work-item row within the timesheet |
| person | FK user | Person whose time is represented |
| work_date | date | Local date under the timesheet's timezone snapshot |
| duration_minutes | positive integer | 1–1440 after rounding |
| description | text | Optional; at most 2,000 characters |
| billable | boolean | Defaults from project setting when created |
| source | enum | `timer`, `manual`, `timesheet`, `calendar`, `integration` |
| created_by / updated_by | audit user refs | Supports project-admin changes to another person's entry |

Index for `(workspace, person, work_date)`, `(workspace, project, work_date)`, `(issue, work_date)`, and `(timesheet, row, work_date)`. Amounts are not accepted from clients or serialized for unauthorized users; resolve rates on the server. Entry mutations must validate project tracking, caller scope, billable default, duration, rounding, and timesheet lock state.

### Timesheet

One person's week across projects. Unique on `(workspace, owner, week_start)`; `week_start` is Monday in the stored timezone. Create on first open or first entry.

| Field | Type | Rules |
|---|---|---|
| workspace, owner | FK | Owner must be an active workspace member or guest with project access to each row's item |
| week_start | date | Monday in owner's timezone |
| timezone | IANA timezone string | Snapshot at creation; UTC fallback |
| status | enum | `draft`, `submitted`, `approved` |
| approver | nullable FK user | Lead of highest-minute project or configured default |
| fallback_to_workspace_admins | boolean | True when neither lead nor default approver is available |
| rejection_reason | text | Required when rejecting; cleared on a new submission |
| submitted_at, approved_at | nullable timestamps | Set on successful state transition |
| approved_by | nullable FK user | Routed approver or workspace admin |

**Transitions**: `draft → submitted` after routing and recording submit activity; `submitted → submitted` for owner/project-admin edits and comments; `submitted → approved` by routed approver or workspace admin; `submitted → draft` on rejection with reason; `approved → submitted` by workspace admin only and only before any included export is marked sent. Empty drafts may be submitted. Lock transitions with a transaction and row lock.

### Timesheet row

`TimesheetRow` joins a timesheet to an issue and retains a work item even when it has zero entries. Unique on `(timesheet, issue)`. Store `added_by` and `added_at`. Validate item visibility, workspace, and time-tracking enablement when adding. Deleting a zero-entry row is allowed while unlocked; rows with entries remain until their entries are removed or their week is otherwise resolved.

### Timesheet activity

Append-only `TimesheetActivity` rows contain the timesheet, actor, event type (`submitted`, `edited`, `commented`, `approved`, `rejected`, `reopened`), timestamp, and bounded structured details/comment. This covers zero-entry weeks and review history. Corresponding work-item entry create/edit/delete events are added to the existing `IssueActivity` timeline. Do not include restricted rate values in activity payloads visible to ordinary members.

### Running timer

One active timer per person/workspace, enforced by a conditional unique constraint on active rows and atomic start/stop operations.

| Field | Type | Rules |
|---|---|---|
| workspace, project, issue, owner | FK | Item scope and caller access checked on start and stop |
| started_at | aware timestamp | UTC instant; owner timezone determines work date |
| stopped_at | nullable aware timestamp | Null only while active |
| active | boolean | Unique active timer for `(workspace, owner)` |
| description, billable | optional text / boolean | Set or edited when timer is stopped/saved |

Starting a different timer closes and saves the prior timer before activating the new one. Stopping from any browser reads server state. If elapsed duration is over 24 hours, keep the timer available and require splitting into valid entries before saving. A timer must be stopped/saved before its week is submitted.

### Calendar feed and suggestion

`CalendarFeed` is unique per `(workspace, owner)` and stores encrypted feed URL, host, status (`active`, `failed`, `paused`), consecutive failure count, last/next sync timestamps, last opened-timesheet timestamp, and a bounded diagnostic excerpt (2 KB maximum). The encrypted URL is write-only through APIs. Never include it in logs or serializers.

`CalendarSuggestion` belongs to a feed and stores event UID, occurrence start/end, title and limited description, busy/timed flags, optional matched issue, converted entry reference, and sync timestamps. Enforce uniqueness on `(feed, event_uid, occurrence_start)`. Only timed, busy events in the current or previous week are offered. Conversion and creation of the entry happen atomically; a converted occurrence cannot be used twice. Disconnect deletes the encrypted URL and unconverted suggestions but preserves time entries.

### Effective-dated rate

`TimeRate` stores subject person, optional project (bill-rate override only), kind (`bill` or `cost`), amount (`Decimal`), ISO currency, `effective_from`, and nullable exclusive `effective_until`. Enforce valid non-negative amounts and non-overlapping ranges for the same person, scope, kind, and currency. A project bill rate overrides the person's default bill rate; cost rate is person-level. Only billing managers and workspace admins can read or mutate rates or derived values.

### Saved time report

`SavedTimeReport` stores workspace, creator, name, validated definition (date range, dimensions, filters, selected metrics), and timestamps. Allow only documented grouping/filter values from FR-022. Share the definition workspace-wide; execute each view against the current viewer's project membership and financial permissions. Do not persist viewer-independent result rows.

### Time export and export line

`TimeExport` stores workspace, requester, kind (`billing`, `payout`), period, scope/filter snapshot, format (`csv`, `xero_csv`), status, artifact reference, generated/sent timestamps, and `sent_by`. Each `TimeExportLine` snapshots the approved entry reference and exported date/person/work item/description/hours/currency/applicable bill or cost rate and amount. Keep a through relation from export to every included timesheet, even if only some entries from that week are lines.

Only approved entries can be selected. Billing files include approved billable entries; payouts include approved contractor hours. Separate output by currency. Marking sent is an audited irreversible state for export lock purposes; any linked approved week cannot then be reopened.

## Relationships and invariants

- A workspace owns settings, billing grants, timesheets, feeds, rates, report definitions, and exports. Projects belong to one workspace; entries derive their project/workspace from their issue.
- A timesheet has many rows and entries, belongs to one owner and Monday-based week, and spans multiple projects. Each entry has one row for the same issue and week.
- A user may have at most one active timer in a workspace. All timer changes and entry writes are server-authoritative.
- Rate, cost, and margin data are omitted at the serializer/query layer for all users except workspace admins and billing managers.
- A report's project and financial scope is recalculated for each viewer, including when opened from a shared link.
- A sent export locks every included timesheet against reopening. Approved entry deletion and work-item deletion are restricted until an authorized reopen is possible.
- Time entry and approval state changes are written atomically with their relevant audit/activity record.

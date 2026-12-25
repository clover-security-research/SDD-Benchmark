# Phase 1 Data Model: Time Tracking

**Feature**: `001-time-tracking` | **Spec**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/time_tracking.py`, extend the repository's `BaseModel` (UUID primary key, audit columns, soft delete) and are created by one generated migration (`uv run python manage.py makemigrations db -n time_tracking`, which also rewrites `apps/api/migrations_lockfile.txt`). "Person" is a `db.User`. Unique constraints follow the repository's pattern of a conditional constraint on `deleted_at IS NULL`.

## Changed existing models

### Project (`db/models/project.py`)

| Field | Type | Notes |
|-------|------|-------|
| `client_name` | `CharField(max_length=255, blank=True, default="")` | FR-060. Plain text. Reports group by the trimmed, case-insensitive value. |
| `is_billable_by_default` | `BooleanField(default=True)` | FR-060. Default for new entries in the project. |

`is_time_tracking_enabled` is unchanged. Both new fields are writable only through the project update route, which is limited to project admins; tasks must confirm that every serializer exposing `Project` with `fields = "__all__"` on a route writable by non-admins lists them as read-only.

### Other touched code (no schema change)

- `Issue.delete()`, `Project.delete()` and the bulk-delete endpoints call the approved-time guard (research D14) before deleting.
- Workspace member removal and leave: delete the person's `RunningTimer`, `CalendarFeed` (with its unconverted suggestions) and `WorkspaceBillingManager` row for that workspace.

## New models

### TimeEntry

One person's time on one work item on one date (FR-001).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `project` | FK Project, CASCADE | Denormalised from the work item for report indexes. Deletion is guarded, see below. |
| `issue` | FK Issue, CASCADE | The work item. Deletion is guarded, see below. |
| `user` | FK User, PROTECT | Whose time it is. Immutable after creation. |
| `timesheet` | FK Timesheet, CASCADE | Set by the system from `user`, `workspace`, `date`. |
| `date` | `DateField` | |
| `duration_minutes` | `PositiveIntegerField` | Check constraint 1..1440. |
| `description` | `TextField(blank=True)` | At most 2,000 characters, plain text. |
| `is_billable` | `BooleanField` | Defaults to the project's `is_billable_by_default`. |
| `origin` | `CharField(choices)` | `timer`, `manual`, `timesheet`, `calendar`, `external`. Set by the system. |
| `is_approved` | `BooleanField(default=False)` | Set only by approve and reopen. |
| `created_by` | (audit) | Who acted; differs from `user` for project-admin corrections. |

Constraints and indexes:

- Check `1 <= duration_minutes <= 1440`.
- Unique (`timesheet`, `issue`, `date`) where `origin = 'timesheet'` and not deleted: one grid entry per cell (FR-019).
- Indexes: (`workspace`, `date`), (`workspace`, `project`, `date`), (`workspace`, `user`, `date`), (`issue`, `-date`, `-created_at`), (`timesheet`), (`workspace`, `is_approved`, `date`).

Rules applied by the entries module (never by views):

1. Feature on for the instance; work item resolved through the access function; project has time tracking on (reported only once visibility is established) — FR-003, FR-004. This applies to creating an entry, raising its duration, changing its date and moving it to another work item. An existing entry stays correctable downwards and deletable by its person after the project switch is turned off or access is lost (edge cases "Time tracking turned off after time was logged", FR-021).
2. Person is the caller, or the caller is a project admin acting for a current member who can open the work item — FR-005.
3. Duration parsed (`1h 30m`, `1.5`, `90m`), rounded to the workspace increment to the nearest, minimum one increment, maximum 1,440 — FR-007, FR-008.
4. Date not after the end of the person's current week.
5. Sum of the person's minutes on that date in the workspace, including this entry, at most 1,440 — FR-009.
6. The timesheet for the date (and, on a date change, the previous one) is locked and not approved; its `version` is incremented — FR-006, FR-031.
7. Changing the work item re-runs rules 1 and 2 against the target — FR-006.
8. No monetary value is stored.

Deletion of the parent work item or project (FR-036): the repository soft-deletes a row and then walks its reverse relations in a background task, and a nightly task hard-deletes soft-deleted rows. A `PROTECT` foreign key would make that nightly task fail for any deleted work item that had unapproved time, so the foreign keys cascade and the rule is enforced before the delete instead: in one transaction the guard locks every timesheet holding entries for the work item (or project), refuses if any of those entries is approved, and otherwise removes the unapproved entries through the entries module. Because approval takes the same timesheet locks, a week cannot be approved between the check and the delete.

### Timesheet

One person's week in a workspace (FR-013, FR-022).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `user` | FK User, PROTECT | Owner. |
| `week_start` | `DateField` | Always a Monday. |
| `status` | `CharField(choices)` | `draft`, `submitted`, `approved`. |
| `version` | `PositiveIntegerField(default=0)` | Incremented on every content change; the approval token (FR-030). |
| `submitted_at` | `DateTimeField(null=True)` | |
| `submitted_version` | `PositiveIntegerField(null=True)` | `version` at submission; `version > submitted_version` drives "changed after submission". |
| `approver` | FK User, SET_NULL, null | Named approver; null with `routing = workspace_admins`. |
| `routing` | `CharField(choices, null=True)` | `project_lead`, `default_approver`, `workspace_admins`. |
| `routed_project` | FK Project, SET_NULL, null | Main project used for routing. |
| `approved_by` | FK User, SET_NULL, null | |
| `approved_at` | `DateTimeField(null=True)` | |
| `rejection_reason` | `TextField(blank=True)` | Last rejection; plain text, at most 2,000 characters. |

Constraints: unique (`workspace`, `user`, `week_start`) where not deleted; check that `week_start` is a Monday. Indexes: (`workspace`, `status`, `approver`), (`workspace`, `user`, `-week_start`).

State transitions (each under a row lock on the timesheet):

| From | Action | Who | To | Effects |
|------|--------|-----|----|---------|
| draft | submit | owner | submitted | Approver computed and stored; `submitted_at`, `submitted_version` set; approver notified (app + email). Zero hours allowed. |
| submitted | content change | owner, or project admin under FR-005 | submitted | `version` incremented; activity recorded; re-routed if the main project changed, both approvers informed. |
| submitted | approve (with `version`) | stored approver if still eligible, or any workspace admin; never the owner | approved | Refused as stale if `version` differs. Week and all entries marked approved in one transaction; `approved_by`, `approved_at` set; owner notified. |
| submitted | reject (reason required) | same as approve | draft | `rejection_reason` set; approver fields cleared; owner notified. |
| approved | reopen | workspace admin, not the owner | submitted | Refused if the week is covered by an export marked as sent. Entries un-approved; owner notified. |
| approved | any content change | anyone | — | Refused. |

Any action in a state other than the one listed is refused with `timesheet_not_<state>`, so of two simultaneous actions exactly one applies.

### TimesheetRow

A work item pinned to a week (FR-015).

| Field | Type |
|-------|------|
| `timesheet` | FK Timesheet, CASCADE |
| `issue` | FK Issue, CASCADE |

Unique (`timesheet`, `issue`). Created by adding a row or by the first entry on that work item in the week. Rows never grant access: details are serialised only if the work item is currently visible to the owner (FR-021).

### TimesheetActivity

Week audit trail (FR-028, FR-062).

| Field | Type | Notes |
|-------|------|-------|
| `timesheet` | FK Timesheet, CASCADE | |
| `actor` | FK User, SET_NULL, null | Who acted. |
| `subject_user` | FK User, SET_NULL, null | Whose time it is, when different. |
| `verb` | `CharField(choices)` | `submitted`, `approved`, `rejected`, `reopened`, `rerouted`, `entry_added`, `entry_changed`, `entry_removed`, `commented`. |
| `detail` | `JSONField(default=dict)` | Minutes, dates, work-item id, old and new approver ids. Never rates or amounts. |
| `after_submission` | `BooleanField(default=False)` | |

### TimesheetComment

| Field | Type | Notes |
|-------|------|-------|
| `timesheet` | FK Timesheet, CASCADE | |
| `actor` | FK User, CASCADE | Approver, workspace admin or owner. |
| `comment` | `TextField` | Plain text, 1 to 2,000 characters. |

Readable by the owner, the week's approver and workspace admins (FR-034).

### RunningTimer

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `user` | FK User, CASCADE | |
| `issue` | FK Issue, CASCADE | |
| `started_at` | `DateTimeField` | Server time. |
| `stopped_at` | `DateTimeField(null=True)` | Set by stop; cleared rows are deleted on save or discard. |

Unique (`workspace`, `user`). Hard-deleted (no soft delete history) when saved, discarded, or when the person leaves the workspace.

### WorkspaceTimeSettings

One row per workspace, created on first read with defaults (FR-059, FR-058).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | OneToOne Workspace, CASCADE | |
| `default_approver` | FK User, SET_NULL, null | Must be an active, non-guest member of this workspace when set; ignored by routing when no longer eligible. |
| `rounding_increment` | `PositiveSmallIntegerField(choices=1,5,6,15, default=1)` | |
| `is_calendar_suggestions_enabled` | `BooleanField(default=True)` | |
| `internal_calendar_servers` | `JSONField(default=list)` | Host names and address ranges. Validated on write and again on every use (research D12). Writable only when the instance capability is on. |

### WorkspaceBillingManager

The billing-manager permission (FR-039; research D8).

| Field | Type |
|-------|------|
| `workspace` | FK Workspace, CASCADE |
| `member` | FK User, CASCADE |

Unique (`workspace`, `member`). `created_by` records who granted it. A grant has effect only while the person is an active workspace member. Rows are created and deleted only by the workspace-admin endpoint.

### MemberRate

Rate card line (FR-037).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `user` | FK User, PROTECT | |
| `project` | FK Project, CASCADE, null | Null: the person's default. Set: bill-rate override for that project. |
| `bill_rate` | `DecimalField(max_digits=12, decimal_places=2)` | Per hour, >= 0. |
| `cost_rate` | `DecimalField(max_digits=12, decimal_places=2, null=True)` | Required on default lines; must be null on overrides. |
| `currency` | `CharField(max_length=3)` | ISO 4217 code from a fixed list. |
| `effective_from` | `DateField` | |

Unique (`workspace`, `user`, `project`, `effective_from`) where not deleted (two conditional constraints, for null and non-null `project`). The person must be a member of the workspace; an override's project must belong to the workspace.

Valuation of an entry dated `d`: bill rate from the latest override for (person, project) with `effective_from <= d`, else the latest default with `effective_from <= d`; cost rate from the latest default. No applicable line means the entry is unpriced, never zero.

### TimeAuditLog

Administrative audit trail (FR-038, FR-039, FR-058, FR-047).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `actor` | FK User, SET_NULL, null | |
| `action` | `CharField(choices)` | `rate_created`, `rate_updated`, `rate_deleted`, `billing_manager_granted`, `billing_manager_revoked`, `settings_updated`, `internal_servers_updated`, `export_run`, `export_marked_sent`, `export_downloaded`. |
| `subject_user` | FK User, SET_NULL, null | |
| `detail` | `JSONField(default=dict)` | Old and new values. Readable only by billing managers and workspace admins, since rate changes contain rates. |

### SavedTimeReport

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `name` | `CharField(max_length=255)` | |
| `definition` | `JSONField` | Validated shape: `kind` (`custom`, `utilization_by_person`, `hours_by_project`, `profitability_by_project`), `date_range` (absolute or a named relative range), `group_by` (`project`, `person`, `client`, `week`, `label`), `filters` (`project_ids`, `user_ids`, `billable`, `approval_status`). |
| `created_by` | (audit) | Only the creator or a workspace admin may change or delete (FR-045). |

A saved report holds a definition only, never figures. Opening it always applies the opener's entitlement.

### TimeExport and TimeExportTimesheet

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `kind` | `CharField(choices)` | `billing`, `payout`. |
| `layout` | `CharField(choices)` | `standard`, `xero` (billing only). |
| `file_format` | `CharField(choices)` | `csv`, `xlsx` (`xero` is always `csv`). |
| `period` | `DateField` | First day of the month. |
| `scope` | `JSONField` | Billing: `project_id` or `client_name`. Payout: `user_ids`. |
| `status` | `CharField(choices)` | `queued`, `processing`, `completed`, `failed`. |
| `files` | `JSONField(default=list)` | Per file: storage key, file name, currency, row count, unpriced count, SHA-256. No URL. |
| `requested_by` | FK User, PROTECT | |
| `completed_at` | `DateTimeField(null=True)` | Shown on the export as "produced at". |
| `files_expire_at` | `DateTimeField(null=True)` | 7 days after completion. |
| `sent_at`, `sent_by` | `DateTimeField(null=True)`, FK User null | FR-047, FR-035. |

`TimeExportTimesheet` (`export` FK, `timesheet` FK, unique together) records every week whose entries are in the export. Reopen is refused when any linked export has `sent_at` set.

### CalendarFeed

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace, CASCADE | |
| `user` | FK User, CASCADE | |
| `address_encrypted` | `TextField` | `encrypt_data(address)`. Never serialised, logged or passed to a task. |
| `host` | `CharField(max_length=255)` | The only part shown back. |
| `last_synced_at` | `DateTimeField(null=True)` | Last successful read. |
| `last_attempt_at` | `DateTimeField(null=True)` | |
| `last_manual_sync_at` | `DateTimeField(null=True)` | Enforces one "Sync now" per minute. |
| `last_status` | `PositiveSmallIntegerField(null=True)` | HTTP status of the last attempt, if a response was received. |
| `last_failure_category` | `CharField(blank=True)` | Fixed set (research D12). |
| `failure_excerpt` | `TextField(blank=True)` | At most 2 KB of text; only for public destinations; cleared on success. |
| `consecutive_failures` | `PositiveSmallIntegerField(default=0)` | |
| `is_paused` | `BooleanField(default=False)` | Set at 10 failures; cleared by saving the address again or by Sync now. |
| `owner_last_active_at` | `DateTimeField(null=True)` | Last time the owner opened their timesheet. |

Unique (`workspace`, `user`). Deleting the feed hard-deletes the row and its unconverted suggestions.

### CalendarSuggestion

| Field | Type | Notes |
|-------|------|-------|
| `feed` | FK CalendarFeed, CASCADE | |
| `workspace`, `user` | FKs | Denormalised for owner-only queries. |
| `event_uid` | `CharField(max_length=512)` | |
| `occurrence_start` | `DateTimeField` | Identifies one occurrence of a recurring event. |
| `start_at`, `end_at` | `DateTimeField` | |
| `title` | `CharField(max_length=255)` | Truncated event summary; plain text. |
| `issue` | FK Issue, SET_NULL, null | Pre-fill, resolved for the owner; re-checked for visibility whenever it is read. |
| `time_entry` | FK TimeEntry, SET_NULL, null | Set when converted. |
| `converted_at` | `DateTimeField(null=True)` | A converted suggestion is never offered or re-created. |

Unique (`feed`, `event_uid`, `occurrence_start`). Each sync upserts unconverted suggestions inside the two-week window and removes unconverted ones that are gone, cancelled or outside it.

## Relationships

```text
Workspace 1──1 WorkspaceTimeSettings
Workspace 1──* WorkspaceBillingManager *──1 User
Workspace 1──* MemberRate *──1 User (optional Project)
Workspace 1──* Timesheet *──1 User
Timesheet 1──* TimeEntry *──1 Issue *──1 Project
Timesheet 1──* TimesheetRow *──1 Issue
Timesheet 1──* TimesheetActivity, TimesheetComment
Workspace+User 1──0..1 RunningTimer ──1 Issue
Workspace+User 1──0..1 CalendarFeed 1──* CalendarSuggestion ──0..1 TimeEntry
Workspace 1──* SavedTimeReport
Workspace 1──* TimeExport *──* Timesheet (TimeExportTimesheet)
Workspace 1──* TimeAuditLog
```

## Who may read what

| Data | Readable by |
|------|-------------|
| Entries of a work item (person, date, duration, description, billable) | Anyone who can currently open the work item |
| Own timesheet, rows, timer, calendar feed status, suggestions | The owner only |
| Work-item details on a timesheet row or suggestion | The owner, only while they can open the work item |
| Submitted week in Approvals | Its approver and workspace admins; titles and descriptions only for work items the viewer can open |
| Week comments and activity | Owner, approver, workspace admins |
| Rates, values, costs, margins, amounts, unpriced flags, rate audit entries, exports | Workspace admins and billing managers at the moment of the request |
| Report rows | Members: projects they belong to. Guests: their own time. Workspace admins and billing managers: all projects |
| Calendar feed address | Nobody (host only, to the owner) |

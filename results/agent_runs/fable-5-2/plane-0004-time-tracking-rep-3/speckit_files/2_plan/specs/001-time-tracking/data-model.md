# Phase 1 Data Model: Time Tracking

**Feature**: `001-time-tracking` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/time_tracking.py`, extend the repository's `BaseModel` (UUID primary key, audit columns, soft delete) unless stated, and are created by one migration generated with `uv run python manage.py makemigrations db -n time_tracking` (which also rewrites `apps/api/migrations_lockfile.txt`).

Conventions used below:

- "Workspace-scoped" means the model has a `workspace` foreign key and every query filters on the workspace taken from the request URL after the caller's membership was checked (FR-018).
- "System-set" means the field is written only by the services in `apps/api/plane/utils/time_tracking/` and is read-only in every serializer (FR-001).
- Unique constraints follow the repository pattern: unique where `deleted_at IS NULL`.

## Entity overview

```text
Workspace ─┬─ WorkspaceTimeSettings (1:1)
           ├─ WorkspaceBillingManager (per person)
           ├─ TimeRate ── TimeRateActivity
           ├─ Timesheet (per person, per week) ─┬─ TimeEntry ── Issue, Project
           │                                    ├─ TimesheetRow ── Issue
           │                                    ├─ TimesheetActivity
           │                                    └─ TimesheetComment
           ├─ RunningTimer (per person) ── Issue
           ├─ CalendarFeed (per person) ── CalendarSuggestion ── Issue?, TimeEntry?
           ├─ SavedTimeReport
           └─ TimeExport ── TimeExportEntry ── TimeEntry
Project: + client_name, + is_billable_by_default (existing is_time_tracking_enabled)
Instance configuration: IS_TIME_TRACKING_ENABLED, CALENDAR_INTERNAL_SERVERS
```

## Changes to existing models

### Project (`apps/api/plane/db/models/project.py`)

| Field | Type | Notes |
|---|---|---|
| `is_time_tracking_enabled` | boolean, existing | Reused. Default for projects created after upgrade follows the rollout decision in the spec |
| `client_name` | char(255), blank | New. Plain text; grouping key "client" in reports |
| `is_billable_by_default` | boolean, default true | New. Default for the Billable toggle |

Writable by project admins only (FR-053). The three fields must be on the writable list of the project-settings serializer only, and must be absent from, or read-only in, the serializers used by members and guests.

### Instance configuration (`apps/api/plane/utils/instance_config_variables/core.py`)

| Key | Default | Notes |
|---|---|---|
| `IS_TIME_TRACKING_ENABLED` | `"1"` | Gates every time-tracking route and background task (FR-053) |
| `CALENDAR_INTERNAL_SERVERS` | `""` | Comma-separated hostnames and CIDR ranges. Validated on save: each entry is a hostname or a network; entries that are, or fall inside, loopback, link-local or unspecified ranges are rejected. Instance admins only (FR-048) |

### Notification / IssueActivity

No schema change. New `entity_name` values `timesheet`, `calendar_feed`, `time_export`; new `IssueActivity.field` value `time_entry`.

## New models

### WorkspaceTimeSettings

One row per workspace, created on first read with defaults.

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace, unique | |
| `default_approver` | FK User, null | Must be an active member of this workspace when set (FR-053); cleared when that person is removed from the workspace |
| `rounding_minutes` | small int, default 1 | One of 1, 5, 6, 15 |
| `is_calendar_suggestions_enabled` | boolean, default true | Off: no feeds read, no suggestions returned, feeds kept |

Write: workspace admins. Read: any active workspace member (rounding and calendar on/off are needed by the UI); `default_approver` is returned as a person reference.

### WorkspaceBillingManager

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | |
| `user` | FK User | Must be an active member (any role) of the workspace |
| `granted_by` | FK User | System-set |

Unique `(workspace, user)`. Create/delete by workspace admins only, through a dedicated endpoint; never through any member serializer (FR-035). Deleted when the person leaves or is removed from the workspace. Grant and revoke are written to `TimeRateActivity` (kind `billing_manager_granted` / `billing_manager_revoked`).

Derived rule, not stored: `can_view_money(workspace, user)` = active workspace member AND (workspace role admin OR a row here).

### Timesheet

One person's week in one workspace.

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | |
| `user` | FK User | The author |
| `week_start` | date | Always a Monday (check constraint) |
| `status` | char | `draft` → `submitted` → `approved`; system-set |
| `revision` | big int, default 0 | System-set; +1 on every entry add/change/remove in the week |
| `submitted_at` | datetime, null | System-set |
| `approver` | FK User, null | Stored at submit; null = workspace admins |
| `approver_route` | char, null | `project_lead`, `default_approver`, `workspace_admins` |
| `approver_project` | FK Project, null | Set when route is `project_lead` |
| `approved_by` / `approved_at` | FK User / datetime, null | System-set |
| `reject_reason` | text ≤ 2,000, blank | Required on reject; visible to author, approver, workspace admins |
| `last_opened_at` | datetime, null | Used to decide whether the person's feed is read (FR-046) |

Unique `(workspace, user, week_start)`. Index `(workspace, status, approver)`.

**State transitions** (each performed while holding a row lock on the timesheet):

| From | Action | To | Who | Conditions |
|---|---|---|---|---|
| — | open week / first entry | `draft` | author (or the entry service on their behalf) | |
| `draft` | submit | `submitted` | author | Zero hours allowed; approver computed and stored; approver notified |
| `submitted` | approve | `approved` | stored approver still eligible, or workspace admin | Actor ≠ author; actor active in workspace; request `revision` = current `revision`; all entries set to `approved` in the same transaction |
| `submitted` | reject | `draft` | same as approve | Reason required; approver fields cleared; author notified |
| `approved` | reopen | `submitted` | workspace admin | No entry of the week is in an export marked as sent; entries set to `submitted` |

Any other transition is refused. The second of two simultaneous actions finds the status changed and is told the week is no longer awaiting approval.

**Visibility**: the author; the effective approver; workspace admins. Everyone else: not found (FR-018, US3-10).

### TimeEntry

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | System-set from the work item |
| `project` | FK Project | System-set from the work item |
| `issue` | FK Issue | Resolved through the access resolver (FR-014) |
| `user` | FK User | Whose time it is. Equals the caller, except for project-admin corrections (FR-005) |
| `logged_by` | FK User | System-set: the caller. Differs from `user` for on-behalf entries |
| `timesheet` | FK Timesheet | System-set from `user` + `date` |
| `date` | date | The day the time belongs to |
| `minutes` | int | 1–1,440 after rounding (check constraint) |
| `description` | text ≤ 2,000, blank | Plain text |
| `is_billable` | boolean | Default from the project |
| `source` | char | `timer`, `manual`, `timesheet`, `calendar`, `api`; system-set, immutable |
| `approval_state` | char | Mirrors the timesheet status; system-set |

Constraints and indexes:

- Unique `(user, issue, date)` where `source = 'timesheet'` — one grid entry per cell (FR-015).
- Indexes `(workspace, date)`, `(workspace, project, date)`, `(workspace, user, date)`, `(timesheet)`, `(issue, date)` — reports, grid, Time tab.

Validation performed by the entry service inside the week lock:

- The week of `date` (and, on a move, the week being left) is not `approved` (FR-006, FR-026).
- Sum of the person's minutes on `date` across the workspace, including this write, ≤ 1,440 (FR-009).
- Instance switch on, project tracking on, project not archived (FR-003).
- The person whose time it is can open the work item (FR-004). For an on-behalf write additionally: the caller is an admin of the work item's project and the person is an active member of that project (FR-005).
- On a move to another work item: the destination passes the same checks.

No money is stored on an entry. Value and cost are computed at read time for entitled viewers only.

### TimesheetRow

| Field | Type | Rules |
|---|---|---|
| `timesheet` | FK Timesheet | Must belong to the caller |
| `issue` | FK Issue | Resolved through the access resolver at creation |
| `workspace` | FK Workspace | System-set |

Unique `(timesheet, issue)`. When rows are read, work-item details (identifier, title, state, priority, project) are joined only for work items the person can still open; other rows return the row id, the person's own hours and a `details_available: false` marker (FR-017, US2-8).

### TimesheetActivity

Append-only. Fields: `timesheet`, `workspace`, `actor` (FK User), `on_behalf_of` (FK User, null), `verb` (`submitted`, `approved`, `rejected`, `reopened`, `commented`, `entry_added`, `entry_changed`, `entry_removed`, `approver_unavailable`), `entry` (FK TimeEntry, null), `old_value` / `new_value` (JSON, hours and dates only — never rates or amounts). Entry verbs are recorded from submission onwards (FR-020, FR-054). Visible to the same people as the timesheet; entry detail of projects the viewer cannot access is reduced to hours.

### TimesheetComment

Fields: `timesheet`, `workspace`, `actor`, `comment` (plain text ≤ 5,000). Visible to and writable by the author, the effective approver and workspace admins only (FR-028).

### RunningTimer

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | |
| `user` | FK User | |
| `issue` / `project` | FK | Resolved through the access resolver at start |
| `started_at` | datetime | Server time |
| `start_date` | date | Date of `started_at` in the person's timezone at start |

Unique `(workspace, user)`. Rows are deleted permanently on stop/discard and when the person leaves the workspace. Readable and writable by its owner only.

### TimeRate

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | |
| `user` | FK User | A current or former member of the workspace |
| `project` | FK Project, null | Null = the person's default; set = bill-rate override for that project (must be in the workspace) |
| `bill_rate` | decimal(12,2) | ≥ 0 |
| `cost_rate` | decimal(12,2), null | ≥ 0; required when `project` is null, must be null when `project` is set |
| `currency` | char(3) | ISO 4217, from a fixed list |
| `effective_from` | date | |

Unique `(workspace, user, project, effective_from)` (two partial constraints, for null and non-null project). Rate in effect for an entry: the row with the greatest `effective_from ≤ entry.date`, project override first for the bill rate, the default row for cost and when no override exists. None → "no rate".

Read and write: people for whom `can_view_money` is true, checked on every request (FR-033). No other serializer, task, notification or log includes these fields.

### TimeRateActivity

Append-only. Fields: `workspace`, `actor`, `kind` (`rate_created`, `rate_changed`, `rate_deleted`, `billing_manager_granted`, `billing_manager_revoked`), `subject_user`, `project` (null), `old_value` / `new_value` (JSON). Readable by people for whom `can_view_money` is true (FR-033, FR-035).

### CalendarFeed

| Field | Type | Rules |
|---|---|---|
| `workspace` / `user` | FK | Unique `(workspace, user)` |
| `url_encrypted` | text | Encrypted feed address. Never serialized, never logged |
| `host` | char(255) | Host only, for display |
| `last_synced_at` | datetime, null | |
| `last_status` | char | `ok`, `not_allowed`, `timeout`, `too_large`, `http_status`, `not_calendar`, `too_many_redirects`, `too_many_events` |
| `last_http_status` | int, null | |
| `last_content_type` | char(100), blank | |
| `last_excerpt` | text ≤ 2,048, blank | Only for reads that never used the on-network list; stored as cleaned plain text |
| `is_on_network` | boolean | True if any hop of the last read used the instance admin's list |
| `failure_count` | int | Consecutive failures; reset on success |
| `is_paused` | boolean | Set at 10 consecutive failures; cleared when the address is changed |

Readable and writable by its owner only (FR-050). Deleted permanently on disconnect and when the owner leaves the workspace.

### CalendarSuggestion

| Field | Type | Rules |
|---|---|---|
| `feed` / `workspace` / `user` | FK | |
| `event_uid` | char(512) | Stored as a hash plus a truncated original |
| `starts_at` / `ends_at` | datetime | Timed events only |
| `date` | date | Day column, in the owner's timezone |
| `title` | char(255) | Truncated plain text |
| `matched_issue` | FK Issue, null | Set only when the resolver accepts an identifier for the owner; re-checked when suggestions are read |
| `converted_entry` | FK TimeEntry, null | Set on conversion; converted suggestions are never offered again |

Unique `(feed, event_uid, starts_at)`. Unconverted suggestions are removed permanently when the event disappears, the feed is disconnected or the owner leaves. Owner-only.

### SavedTimeReport

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | |
| `name` | char(255) | |
| `definition` | JSON | Validated against a schema: `kind` (`utilization`, `hours_by_project`, `profitability`, `custom`), date range or relative range, `group_by` (`project`, `person`, `client`, `week`, `label`), filters (`projects[]`, `people[]`, `billable`, `approval_state`) |
| `created_by` | FK User | Owner |

Listed for people who may use reports (members, billing managers, workspace admins). Change/delete: creator or workspace admin (FR-039). A definition of kind `profitability` is listed and opened only for people who see money. Filter ids the viewer cannot see are withheld and reported as a count.

### TimeExport

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK Workspace | |
| `kind` | char | `billing`, `payout` |
| `format` | char | `csv`, `xero_csv` (billing only) |
| `period_start` / `period_end` | date | One calendar month |
| `scope` | JSON | Billing: `client_name` or `project`; payout: optional list of people |
| `currency` | char(3), null | Payout: one export record per currency |
| `status` | char | `queued`, `processing`, `completed`, `failed` |
| `file_key` | text, blank | Storage key; never a URL |
| `file_expires_at` | datetime, null | |
| `warnings` | JSON | e.g. entries with no rate (ids and hours only) |
| `requested_by` | FK User | The only recipient of the notification |
| `sent_by` / `sent_at` | FK User / datetime, null | Mark as sent |

All operations require `can_view_money` at the time of the operation (FR-041).

### TimeExportEntry

Fields: `export` (FK), `entry` (FK TimeEntry), `timesheet` (FK Timesheet), `timesheet_revision` (big int, the week's revision when the file was produced). Unique `(export, entry)`. Used by Reopen (is any entry of this week in a sent export?) and by Mark as sent (are all entries still approved and unchanged?).

## Lifecycle rules across entities

| Event | Effect |
|---|---|
| Person removed from a project | Their entries and weeks are kept. A running timer on that project is discarded. They can add no new time there; their rows for it lose work-item details |
| Person removed from the workspace | Entries and weeks kept. Timer, feed, unconverted suggestions and billing-manager row deleted. Cleared as default approver. Submitted weeks they were to approve fall to the Default approver / workspace admins |
| Project time tracking turned off | No new or changed time in that project; entries kept and counted in reports and exports |
| Work item or project deletion requested | Refused if any week containing its time is approved. Otherwise the affected draft/submitted weeks get a new revision and an activity record |
| Rate changed | Export files already produced are unchanged; later reads and exports use the new rate |
| Billing-manager flag removed | Effective on the next request: rate card, money columns, exports list/download and profitability are refused |

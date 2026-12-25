# Data Model: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This document lists entities, fields, constraints and state changes. It does not contain model code; that is written in tasks. All tables live in the `db` Django app, in one migration (`0126_time_tracking`), and use the repo's base classes (`BaseModel` for workspace-scoped tables, `ProjectBaseModel` where a project applies). Primary keys are UUIDs (repo convention). Timestamps and audit fields come from `AuditModel`.

## Changes to existing models

### Project (existing: `apps/api/plane/db/models/project.py`)

| Field | Type | Notes |
|---|---|---|
| `is_time_tracking_enabled` | bool (exists) | Gates logging on the project's work items (FR-003) |
| `client_name` | CharField(255), blank | New. Used by billing exports (spec US9) |
| `billable_by_default` | Boolean, default `True` | New (FR-059). Initial value for new entries on this project |

### Workspace-level instance flag

- Environment variable `TIME_TRACKING_ENABLED` read through `plane/utils/instance_config_variables/core.py`. Default is `"0"` in this 1.5.0 codebase (research D-16, to be reviewed). Controls whether any time-tracking route, header timer or control is rendered or served (spec US9, scenario 7).

## New entities

### TimeEntry

One block of time on one work item by one person on one date.

| Field | Type | Constraint / Rule |
|---|---|---|
| `id` | UUID | PK |
| `workspace` | FK Workspace | Required; set from project on save (ProjectBaseModel) |
| `project` | FK Project | Required |
| `issue` | FK Issue | Required. Archived or closed work items allowed (FR-003) |
| `user` | FK User | Required. The person who logged the time |
| `timesheet` | FK Timesheet | Required. The week containing `entry_date` (research R-2) |
| `entry_date` | Date | Required. The person's local date |
| `duration_minutes` | PositiveSmallInteger | 1 ≤ value ≤ 1440 (FR-001). Rounded per workspace setting on save (FR-010) |
| `description` | CharField(2000), blank | ≤ 2000 characters |
| `is_billable` | Boolean | Default from `project.billable_by_default` (spec US9) |
| `source` | Enum: `timer`, `manual`, `timesheet`, `calendar`, `api` | Required (FR-001) |
| `approval_status` | Enum: `draft`, `submitted`, `approved` | Mirrors `timesheet.status` (spec Key Entities). Denormalised for report and export filters |
| `calendar_suggestion` | FK CalendarSuggestion, null | Set when created from a suggestion (spec US4 scenario 4) |

Indexes: (`workspace`, `entry_date`, `approval_status`); (`project`, `entry_date`); (`user`, `entry_date`); (`issue`); (`timesheet`).

Unique: (`user`, `issue`, `entry_date`, `source`) is **not** enforced, because a person may log several separate blocks. The timesheet cell rule (FR-016) is enforced by the cell service: one entry per (`user`, `issue`, `entry_date`) created by the timesheet source; cell save updates that entry or deletes it at zero (spec US2 scenarios 7–8).

Validation:
- Duration zero, negative, unreadable, or above 1440 minutes is refused with an explanation of accepted formats (spec edge cases). Above-1440 message asks the person to split the entry.
- Editing or deleting requires `assert_week_editable` to pass (R-3); the author can change their own entries; project admins can change anyone's in their project (FR-004).

State: none of its own. It is locked when its `timesheet` is `approved`.

### RunningTimer

The single active timer for a person (FR-002).

| Field | Type | Constraint / Rule |
|---|---|---|
| `user` | OneToOne User | Unique. One running timer per person |
| `workspace` | FK Workspace | Required |
| `issue` | FK Issue | Required |
| `started_at` | DateTime (UTC) | Required |

Behaviour:
- Start on work item B stops and saves a running timer on A in the same transaction (FR-002, US1 scenario 2).
- Stop: locks the row with `select_for_update`. No row means "nothing was running" (spec Assumption). Otherwise computes minutes (rounded), saves a `TimeEntry` with `source=timer`, deletes the row. If the entry's week is approved, the stop is refused and the time is kept as a `draft` entry in an open week (US5 scenario 4). Implementation note: a `draft` entry needs a `Timesheet` in `draft`; the stop creates or reuses the person's current open week.

### Timesheet

One person's record for one ISO week.

| Field | Type | Constraint / Rule |
|---|---|---|
| `id` | UUID | PK |
| `workspace` | FK Workspace | Required |
| `user` | FK User | Required |
| `week_start` | Date | Monday of the ISO week in `user.user_timezone`. Unique with (`workspace`, `user`) |
| `status` | Enum: `draft`, `submitted`, `approved` | Default `draft` |
| `approver` | FK User, null | Set at submit; null when `routed_to_admins` |
| `routed_to_admins` | Boolean | True when no approver resolves; every workspace admin may act (spec Assumption) |
| `submitted_at` | DateTime, null | Set at submit |
| `submitted_by` | FK User, null | Author |
| `approved_at` | DateTime, null | FR-034 |
| `approved_by` | FK User, null | FR-034 |
| `rejection_reason` | Text, blank | Required when rejected; visible to the author (FR-035) |
| `last_opened_at` | DateTime, null | Drives the 7-day feed polling window (FR-021, D-20) |

State machine:

```text
          submit (zero hours allowed, FR-018)
  draft ─────────────────────────────────────▶ submitted
    ▲                                           │   │
    │        reject (reason required, FR-035)   │   │ approve (FR-034)
    └───────────────────────────────────────────┘   ▼
    ▲                                           approved
    │                                               │
    └──── reopen (workspace admin only, FR-037; ────┘
          refused if covered by an export marked sent)
```

Transitions:
- `draft → submitted`: runs `route_approver` (R-9); sets approver or `routed_to_admins`; notifies the approver (FR-031). Re-submission after rejection recomputes the approver (FR-030).
- `submitted → submitted` (edits): allowed; each edit writes `TimesheetActivity` (FR-032). No re-notification (spec Assumption).
- `submitted → approved`: by the approver or any workspace admin (FR-033). Sets all entries to `approved`.
- `submitted → draft`: reject with a reason (FR-035).
- `approved → submitted`: admin reopen only (FR-037). Refused when any `TimeExport` with `marked_sent_at` set covers the week.

### TimesheetRow

A work item listed on a person's timesheet for a week (spec Key Entities).

| Field | Type | Constraint / Rule |
|---|---|---|
| `id` | UUID | PK |
| `timesheet` | FK Timesheet | Required |
| `issue` | FK Issue | Required |
| `sort_order` | Integer | Display order |

Unique: (`timesheet`, `issue`). Rows persist with zero hours (FR-014). A row is created from: a work item the person logged time on that week (FR-012), or an added row resolved by the server from a link, identifier (`PROJ-123`) or ID (FR-013). Resolution is refused with a non-revealing message when the item is not visible to the person (spec US2 scenario 5).

### TimesheetActivity

Week-level audit trail (FR-039).

| Field | Type | Notes |
|---|---|---|
| `timesheet` | FK Timesheet | |
| `actor` | FK User | |
| `verb` | Enum: `created`, `entry_changed`, `submitted`, `approved`, `rejected`, `reopened`, `row_added`, `row_removed` | |
| `payload` | JSON | Money-free. Never includes rate or value keys (R-7) |
| `created_at` | DateTime | |

### CalendarFeed

A person's connected calendar in a workspace (FR-019). At most one per (`workspace`, `user`).

| Field | Type | Constraint / Rule |
|---|---|---|
| `workspace` | FK Workspace | |
| `user` | FK User | Unique with `workspace` |
| `encrypted_address` | Text | Fernet-encrypted ICS URL (FR-020, R-6). Never returned in full |
| `host` | CharField(255) | Only host shown in UI (spec US4 scenario 10) |
| `last_successful_sync_at` | DateTime, null | Shown as "Last synced" |
| `last_attempt_at` | DateTime, null | |
| `last_result` | Enum: `ok`, `failed` | |
| `last_error_status` | Integer, null | HTTP status when present |
| `last_error_type` | CharField(64), blank | When no HTTP status (timeout, too-large, blocked-host, etc.) |
| `last_error_excerpt` | Text, blank | First 2 KB of response body (FR-024). Stored only for failures |
| `consecutive_failures` | Integer, default 0 | Reset on success |
| `is_paused` | Boolean, default False | Set at 10 consecutive failures (FR-025); person notified |

Behaviour:
- Connect: validates scheme (https), resolves host, rejects private hosts unless listed (FR-026), encrypts address, stores host.
- Sync now: refused if `last_attempt_at` is within 60 seconds (FR-021, spec US4 scenario 6).
- Disconnect: deletes the feed and all unconverted `CalendarSuggestion` rows for that person and workspace (FR-027).
- Poll: the 15-minute beat task reads feeds whose owner has a `Timesheet.last_opened_at` in the last 7 days (D-20).

### CalendarSuggestion

A meeting read from a feed that a person may convert into a time entry (spec Key Entities).

| Field | Type | Constraint / Rule |
|---|---|---|
| `id` | UUID | PK |
| `feed` | FK CalendarFeed | Required; cascade delete (FR-027) |
| `user` | FK User | Denormalised for queries |
| `event_uid` | CharField(512) | ICS UID |
| `occurrence_key` | CharField(255) | RECURRENCE-ID or start timestamp (spec edge case: each occurrence separately) |
| `starts_at` | DateTime (UTC) | |
| `ends_at` | DateTime (UTC) | |
| `entry_date` | Date | Day it starts in the person's timezone (spec edge case: midnight spanning events) |
| `duration_minutes` | Integer | Capped to the part inside the visible week |
| `title` | CharField(512) | |
| `issue` | FK Issue, null | Pre-filled when title or description has an identifier (FR-023) |
| `is_cancelled` | Boolean | Set when the occurrence is cancelled in the feed; cancelled rows are hidden (spec edge case) |
| `converted_entry` | OneToOne TimeEntry, null | Set when converted (spec US4 scenario 4). Converted suggestions are not offered again |

Unique: (`feed`, `event_uid`, `occurrence_key`).

Rules: all-day events and events marked `TRANSP:TRANSPARENT` produce no suggestion (FR-022). Suggestions cover the current and previous week (FR-022). Calendar suggestions never write to the calendar (FR-028).

### BillingManagerGrant

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `member` | FK WorkspaceMember | Unique with `workspace` |
| `granted_by` | FK User | Workspace admin |
| `granted_at` | DateTime | |

Removable by a workspace admin (FR-054). Revocation during an export does not cancel that request (spec edge case).

### RateCard

A person's default bill and cost rate, or a per-project bill-rate override (spec Key Entities: Rate).

| Field | Type | Constraint / Rule |
|---|---|---|
| `workspace` | FK Workspace | |
| `user` | FK User | Subject person |
| `project` | FK Project, null | Null = default rate; set = bill-rate override for that project (FR-040) |
| `kind` | Enum: `bill`, `cost` | Override rows are `bill` only |
| `amount` | Decimal(12,2) | ≥ 0 |
| `currency` | CharField(3) | ISO 4217 code |
| `effective_from` | Date | Rate applies to entries dated on or after this date (spec US6 scenario 3) |

Unique: (`workspace`, `user`, `project`, `kind`, `effective_from`).

Lookup (`rates.py`): for an entry on date D, project P, user U:
- Bill rate: override(P, U) with largest `effective_from ≤ D`; else default bill(U) with largest `effective_from ≤ D`.
- Cost rate: default cost(U) with largest `effective_from ≤ D`.
- Override takes precedence over default (FR-041).
- Value = billable hours × bill rate; cost = hours × cost rate (FR-045). Entries are valued with the rate's currency and the file states it (spec edge case).

Access: rate card reads and writes are limited to rate viewers (R-8, FR-042).

### TimeReport

A named report definition shared by link (FR-044, FR-047).

| Field | Type | Constraint / Rule |
|---|---|---|
| `workspace` | FK Workspace | |
| `created_by` | FK User | |
| `name` | CharField(255) | Required when saved |
| `kind` | Enum: `custom`, `utilization`, `hours_by_project`, `profitability` | Built-ins are kinds, not rows (not stored) |
| `definition` | JSON | `{range: {from, to}, group_by: project|person|client|week|label, filters: {project[], person[], billable, approval_status[]}}` |
| `share_token` | CharField(64), unique | Link sharing. Opening requires the workspace membership (FR-047) |

Figures are not stored; they come from the report cache (R-10, 10-minute reuse window) and carry `computed_at`.

### TimeExport

A billing or payout export for a period and scope (spec Key Entities: Time Export; FR-053).

| Field | Type | Constraint / Rule |
|---|---|---|
| `workspace` | FK Workspace | |
| `kind` | Enum: `billing`, `payout` | |
| `format` | Enum: `csv`, `xero_csv` | `xero_csv` for billing only |
| `period_month` | Date | First day of the month |
| `scope_client` | CharField(255), blank | Billing: client name |
| `scope_project` | FK Project, null | Billing: project alternative to client |
| `currency` | CharField(3), null | Payout: one export per currency (FR-051) |
| `status` | Enum: `queued`, `running`, `ready`, `failed` | |
| `file_key` | Text, blank | Storage key of the produced file(s) |
| `failure_reason` | Text, blank | |
| `requested_by` | FK User | Billing manager or admin |
| `requested_at` | DateTime | |
| `marked_sent_at` | DateTime, null | FR-053: may be set once |
| `marked_sent_by` | FK User, null | |

Coverage: an export covers the set of (`timesheet`) rows whose entries it included. Covered weeks cannot be reopened once `marked_sent_at` is set (FR-037). Coverage is stored as `TimeExportWeek(export, timesheet)` (rows created by the background task).

### WorkspaceTimeTrackingSettings

One row per workspace (D-7).

| Field | Type | Constraint / Rule |
|---|---|---|
| `workspace` | OneToOne Workspace | |
| `default_approver` | FK User, null | Used when a week's project has no lead (FR-029) |
| `rounding_minutes` | Enum: `1`, `5`, `6`, `15` | Default `1` (no change) (FR-010) |
| `calendar_suggestions_enabled` | Boolean | Default `True` (FR-058) |
| `calendar_allowed_hosts` | JSON list of strings | Hostnames or CIDR ranges that may be read directly (FR-026, FR-058) |

Only workspace admins read or write this (spec US9 scenario 6).

## Relationships

```text
Workspace 1─* Timesheet 1─* TimeEntry *─1 Issue
                 │  │             │
                 │  └─* TimesheetRow *─1 Issue
                 │  └─* TimesheetActivity
                 │  └─0..* TimeExportWeek *─1 TimeExport
User 1─1 RunningTimer *─1 Issue
User 1─* CalendarFeed (per workspace) 1─* CalendarSuggestion 0..1─1 TimeEntry
Workspace 1─* RateCard (user, project?, kind, effective_from)
Workspace 1─* BillingManagerGrant *─1 WorkspaceMember
Workspace 1─* TimeReport
Workspace 1─1 WorkspaceTimeTrackingSettings
Project 1─? (client_name, billable_by_default on Project)
```

## Invariants (checked in unit tests)

1. For every `TimeEntry`, `approval_status` equals its `timesheet.status`-derived value (`approved` only if the week is approved).
2. No write to a `TimeEntry` whose `timesheet` is `approved` succeeds except through an admin reopen (R-3; SC-005).
3. At most one `RunningTimer` per user (unique constraint).
4. At most one open `Timesheet` row per (`user`, `week_start`) (unique constraint).
5. `duration_minutes` is in [1, 1440] for every entry and is a multiple of the workspace rounding after save.
6. `TimeExport` rows with `marked_sent_at` set make their covered weeks non-reopenable.
7. No `RateCard` amount or money field appears in any serialised output for non-rate viewers (R-7; SC-007).

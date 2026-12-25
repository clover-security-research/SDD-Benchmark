# Data Model: Time Tracking

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All models extend `BaseModel` (UUID key, audit fields, soft delete) and live in `apps/api/plane/db/models/`. "Unique" means a partial `UniqueConstraint` with `deleted_at IS NULL`, as elsewhere in the repo. `user` is the person the record is about; `created_by` is whoever typed it.

## Overview

```text
Workspace ─┬─ WorkspaceTimeSettings (1:1)
           ├─ BillingProfile (per user)      ├─ TimeRate (per user, optional project)
           ├─ Timesheet (user, week) ─┬─ Worklog ── Issue ── Project
           │                          ├─ TimesheetRow ── Issue
           │                          ├─ TimesheetComment
           │                          └─ TimesheetActivity
           ├─ CalendarFeed (per user) ─ CalendarSuggestion ─(converted)→ Worklog
           ├─ TimeReport
           ├─ TimeExport ─┬─ TimeExportFile
           │              ├─ TimeExportLine
           │              └─ TimeExportSentEntry
           └─ TimeTrackingAuditLog
Project ── ProjectLeadConfirmation (0..1)
User ── WorklogTimer (0..1 running, any held)
```

## Changes to `Project`

| Field | Type | Rules |
|---|---|---|
| `is_time_tracking_enabled` | existing, default false | Project or workspace admin sets it |
| `client_name` | varchar(255), blank | Trimmed on save |
| `client_key` | varchar(255), blank, indexed, not writable by API | `casefold` of `client_name` with whitespace collapsed; one key is one client (FR-079) |
| `is_time_billable_by_default` | bool, default true | Preset for new entries only |

`project_lead_id` joins `TRACKED_FIELDS`. A change deletes the project's `ProjectLeadConfirmation`.

## Worklogs — `worklog.py`

### Worklog

| Field | Type | Rules |
|---|---|---|
| `workspace`, `project`, `issue` | FK, cascade | `project` is always `issue.project` |
| `user` | FK, protect | Immutable |
| `timesheet` | FK, cascade | Same workspace and user; `date` within its week |
| `date` | date | Calendar date; unaffected by later timezone changes |
| `duration_minutes` | smallint | Check 1–1440 |
| `description` | text, blank | ≤ 2,000 characters, plain text |
| `is_billable` | bool | Preset from project |
| `source` | `timer`, `manual`, `timesheet`, `calendar`, `api` | Immutable |
| `needs_correction` | bool, default false | Set for timers saved at 24 h; cleared on edit |

- Unique `(timesheet, issue, date)` where `source = timesheet`.
- Indexes (live rows): `(issue, -date)`; `(timesheet)`; `(workspace, date)` including `project, user, duration_minutes, is_billable, timesheet`; `(project, date)`.
- Service rule: a user's total per workspace and date ≤ 1,440.

### WorklogTimer

| Field | Type | Rules |
|---|---|---|
| `user`, `workspace`, `project`, `issue` | FK | |
| `status` | `running`, `held` | Unique `(user)` where `running` |
| `started_at`, `local_date` | datetime, date | Date in the user's timezone at start |
| `stopped_at`, `elapsed_minutes` | nullable | Set when held; may exceed 1,440 |
| `held_reason` | varchar | `stopped`, `needs_confirmation`, or the refusal code |

```text
(none) ─start→ running ─stop→ held ─log→ Worklog
                  │             └─discard→ (none)
                  └─another start→ Worklog, or held if it cannot be saved
```

## Timesheets — `timesheet.py`

### Timesheet

| Field | Type | Rules |
|---|---|---|
| `workspace`, `user` | FK; user protect | Unique `(workspace, user, week_start)` |
| `week_start` | date | Check: Monday |
| `status` | `draft`, `submitted`, `approved` | |
| `content_version` | int, default 1 | +1 on every entry change in the week |
| `submitted_at`, `submitted_by`, `submitted_version` | nullable | |
| `approver` | FK user, null | Null with `approver_kind = admins` means all admins |
| `approver_kind` | `lead`, `default`, `admins`, null | |
| `fallback_reason` | varchar | e.g. `lead_not_confirmed`, `lead_cannot_open_all_work`, `own_week`, `no_time` |
| `approved_at`, `approved_by`, `approved_version`, `is_self_approved` | nullable; bool | |
| `rejected_at`, `rejected_by`, `rejection_reason` | nullable | Latest rejection; history is in activity |

Index `(workspace, status, approver)`.

| Transition | Who | Conditions |
|---|---|---|
| draft → submitted | Owner; workspace admin if the owner is no longer active | Approver chosen now |
| submitted → draft | Current approver, workspace admin; not the owner | Reason required |
| submitted → approved | Current approver, workspace admin; not the owner, except the sole admin (FR-026) | Eligible now; `version` equals `content_version` |
| approved → submitted | Workspace admin | No entry in `TimeExportSentEntry`; approver chosen again |

Entries can change in draft and submitted, never in approved.

### TimesheetRow
`timesheet`, `issue`, `sort_order`. Unique `(timesheet, issue)`. Cannot be removed while the item has time that week.

### TimesheetComment
`timesheet`, `author`, `comment` (plain text, 1–5,000 characters). Append-only.

### TimesheetActivity
Append-only.

| Field | Notes |
|---|---|
| `timesheet`, `actor` (null for the system) | |
| `verb` | `entry_created`, `entry_updated`, `entry_deleted`, `submitted`, `approved`, `rejected`, `reopened`, `rerouted`, `commented` |
| `version` | `content_version` after the change |
| `worklog_id`, `issue` | UUID copy; nullable FK |
| `old_value`, `new_value` | JSON: date, minutes, description, billable, issue ID. Never money |

Titles are resolved when read, subject to the reader's access.

### ProjectLeadConfirmation
`project` (unique), `lead`, `confirmed_by`, `source` (`manual`, `assigned_by_admin`). Valid only while `lead == project.project_lead`.

## Settings and rates — `time_rate.py`

### WorkspaceTimeSettings
One per workspace, created on first use.

| Field | Rules |
|---|---|
| `default_approver` | FK, null; active workspace member |
| `rounding_increment` | 1, 5, 6 or 15; default 1 |
| `is_calendar_enabled` | default true |
| `calendar_servers` | JSON list of `host` or `host:port`; no wildcards or IP ranges; empty on Plane Cloud |

### BillingProfile
`workspace`, `user` (unique together), `is_billing_manager`, `is_hourly_contractor`; both default false. The first is set by workspace admins only and cleared on departure and on rejoining.

### TimeRate

| Field | Rules |
|---|---|
| `workspace`, `user` | |
| `project` | Null for the default; only allowed for bill rates |
| `rate_type` | `bill`, `cost` |
| `amount` | decimal(14,4) per hour, ≥ 0. Null only on an override: "use the default from this date" |
| `currency` | ISO 4217 code; null only when `amount` is null |
| `effective_from` | Unique with workspace, user, project, type (nulls not distinct) |

Billing managers who are not admins cannot write rows where `user` is themselves.

### TimeTrackingAuditLog
Append-only: `workspace`, `project` (null), `actor`, `subject_user` (null), `event`, `old_value`, `new_value`, `is_financial`. Records settings, lead confirmations, billing flags, contractor markers, rates and exports sent. Financial rows are returned to rate viewers only.

## Reports — `time_report.py`

### TimeReport
`workspace`, `name` (≤ 255), `definition` (JSON), `created_by`.

| Definition key | Values |
|---|---|
| `date_range` | Preset (`this_week`, `last_week`, `this_month`, `last_month`, …) or `from`/`to`; ≤ 24 months |
| `group_by` | `project`, `person`, `client`, `week`, `label` |
| `filters` | `project_ids`, `user_ids`, `is_billable`, `status` |
| `sort` | A column and direction; money sorts fall back to hours for viewers without money |

The definition is validated against a fixed schema. Built-in reports are constants, not rows. Results are cached, not stored.

## Exports — `time_export.py`

### TimeExport

| Field | Rules |
|---|---|
| `workspace`, `kind` | `billing`, `payout` |
| `month` | First day of the month |
| `client_key`/`client_name` or `project` | Exactly one for billing; none for payout |
| `format` | `plain`, `xero` (billing only) |
| `status` | `queued` → `processing` → `completed` or `failed` |
| `requested_by`, `completed_at`, `error_code` | |
| `unapproved_minutes`, `already_sent_minutes`, `no_rate_count` | Summary of what was left out |
| `sent_at`, `sent_by` | Set once, never cleared |

### TimeExportLine
Fixed copy of one entry: `worklog_id` (UUID, not FK), `timesheet_id`, `date`, `user` (null on delete), person name, project name, client name, item identifier and title, `description`, `minutes`, `is_billable`, `rate`, `currency`, `amount`, `is_self_approved`, `status` (`included`, `no_rate`, `excluded`), `excluded_by`.

Only `included` lines are in files. A completed export with `no_rate` lines cannot be marked as sent until each is excluded or the export is run again.

### TimeExportFile
`export`, `currency` (unique together), `object_key` (random; never returned by the API), `file_name`, `line_count`, `total`.

### TimeExportSentEntry
`workspace`, `export`, `kind`, `worklog_id`, `timesheet_id`. Unique `(kind, worklog_id)`, **not** conditional on `deleted_at`. Written only when marking as sent.

## Calendar — `time_calendar.py`

### CalendarFeed

| Field | Rules |
|---|---|
| `workspace`, `user` | Unique together |
| `encrypted_url` | Fernet via `encrypt_data`; no serializer includes it |
| `host` | The only part shown |
| `generation` | +1 when the address changes |
| `status` | `pending`, `ok`, `failing`, `paused` |
| `next_sync_at`, `last_attempt_at`, `last_success_at`, `last_manual_sync_at`, `last_timesheet_opened_at` | Syncs only if opened in the last 7 days |
| `consecutive_failures` | Paused at 10 |
| `last_http_status`, `last_error_code`, `response_kind` | Kind: `sign_in_page`, `web_page`, `invalid_calendar`, null |
| `response_excerpt` | ≤ 2 KB, redacted; always empty if any hop was private |

### CalendarSuggestion

| Field | Rules |
|---|---|
| `feed` | Cascade |
| `event_key`, `recurrence_key` | Hash of UID; occurrence start. Unique with `feed` |
| `title` | Owner only |
| `starts_at`, `local_date`, `duration_minutes` | 1–1440; longer events are skipped |
| `matched_issue` | FK, null; hidden if the owner cannot open it now |
| `worklog` | FK, set null |
| `converted_at` | Set once; stays set if the entry is later deleted |

Both are hard-deleted on disconnect or departure, except that worklogs already created remain.

## Migrations

Generated with `makemigrations db -n <name>`, one per delivery phase, each committed with `migrations_lockfile.txt`. All are additive. The new `Project` columns have constant defaults, so PostgreSQL adds them without rewriting the table. No backfill is needed: existing leads start unconfirmed.

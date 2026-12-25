# Data Model: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Models go in `apps/api/plane/db/models/time_tracking.py` and are exported from `plane/db/models/__init__.py`. Base classes follow the repo: `ProjectBaseModel` when a `project` is always set (it derives `workspace` from the project), `WorkspaceBaseModel` when the project is optional, and `BaseModel` otherwise. Audit fields (`created_by`, `updated_by`, `created_at`, `updated_at`) come from `BaseModel`. Every new schema change is generated with `makemigrations` and recorded in `migrations_lockfile.txt`.

Money fields are `Decimal` with `max_digits=14, decimal_places=4`. Durations are `int` minutes. Dates are calendar `date` values in the person's timezone, not timestamps.

---

## Changes to existing models

### `Project` (`plane/db/models/project.py`)
Already has `is_time_tracking_enabled`. Add:

| Field | Type | Notes |
|---|---|---|
| `billable_by_default` | Boolean, default `False` | Default for the Billable switch on new entries (FR-009, FR-058) |
| `client_name` | CharField(255), null, blank | Used for "per client" grouping and billing export scope (FR-058) |

### `WorkspaceMember` (`plane/db/models/workspace.py`)
| Field | Type | Notes |
|---|---|---|
| `is_billing_manager` | Boolean, default `False` | Granted or revoked by workspace admins in Settings → Members (FR-045, R-14) |

### `Issue` (`plane/db/models/issue.py`)
No new fields. Time entries reference it with `PROTECT` (see TimeEntry).

---

## New models

### WorkspaceTimeTrackingSettings
One row per workspace (FR-057).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | OneToOne → Workspace | unique, cascade |
| `default_approver` | FK → User, null | Used when a project has no lead (FR-031, Assumptions) |
| `calendar_suggestions_enabled` | Boolean, default `True` | Workspace on/off switch for calendar suggestions |
| `rounding_minutes` | SmallInt, default `1`, choices `1, 5, 6, 15` | Applied when an entry is saved (Assumptions: rounding) |
| `calendar_allowlist` | ArrayField(CharField(255)), default `[]` | Hosts or CIDR ranges allowed on the internal network (FR-028) |

### TimeEntry
One block of time on a work item by one person on one date (FR-001).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | FK → Workspace | cascade |
| `project` | FK → Project | cascade; copied from the work item; updated on work-item move (R-12) |
| `work_item` | FK → Issue | `on_delete=PROTECT`; refused while approved entries exist (FR-040, R-12) |
| `user` | FK → User | the person who logged the time |
| `timesheet` | FK → Timesheet | required; the week containing `entry_date` for `user` (R-05) |
| `entry_date` | Date | calendar date in the person's timezone |
| `duration_minutes` | Integer | `CheckConstraint`: `1 <= duration_minutes <= 1440` (FR-001, Edge case) |
| `description` | TextField, blank | max 2,000 characters (FR-001) |
| `is_billable` | Boolean | default from `project.billable_by_default` (FR-009) |
| `source` | CharField(20), choices | `timer`, `manual`, `timesheet`, `calendar`, `api` (FR-001, FR-017) |
| `calendar_suggestion` | OneToOne → CalendarSuggestion, null | set when converted from a calendar suggestion |

Indexes: `(workspace, entry_date, project)`; `(timesheet)`; `(work_item, entry_date)`; `(user, entry_date)`.

Validation rules: `duration_minutes` after rounding must be within 1 to 1,440. The timesheet status must not be `approved` when a row is created, changed or deleted (FR-038). Only the owner, a project admin, or a workspace admin may change or delete an entry (FR-005 to FR-007). An entry's `timesheet.week_start` must match its `entry_date`.

### Timesheet
One person's record for one ISO week (FR-012).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | FK → Workspace | cascade |
| `user` | FK → User | cascade |
| `week_start` | Date | the Monday of the week in the person's timezone at open time (R-05) |
| `status` | CharField(20), choices | `draft`, `submitted`, `approved` |
| `approver` | FK → User, null | fixed at submission (R-11, FR-031) |
| `approver_is_fallback` | Boolean, default `False` | `True` when the approver is "all workspace admins" (no lead, no default) |
| `submitted_at` | DateTime, null | |
| `submitted_by` | FK → User, null | |
| `approved_at` | DateTime, null | records who and when (FR-037) |
| `approved_by` | FK → User, null | |
| `rejected_at` | DateTime, null | last rejection |
| `rejected_by` | FK → User, null | |
| `rejection_reason` | TextField, null | required on reject (FR-035) |
| `reopened_at` | DateTime, null | |
| `reopened_by` | FK → User, null | |
| `timezone_at_open` | CharField(64) | the timezone used to compute `week_start` (R-05) |

Constraints: `UniqueConstraint(fields=["workspace", "user", "week_start"])`.

**State machine** (FR-030, FR-035, FR-039):

```text
draft --submit--> submitted --approve--> approved
  ^                  |                     |
  |                  +--reject(reason)-----+ (reject is only from submitted)
  |                  |                     |
  +------------------+                     +--reopen (workspace admin, not in a sent export)--> submitted
```

- `draft → submitted`: the author submits. Zero hours allowed (FR-030). Sets `approver` and `submitted_*`.
- `submitted → draft`: the approver or a workspace admin rejects with a reason. The author is notified. Resubmission recalculates the approver (Assumptions).
- `submitted → approved`: the approver or a workspace admin approves. Entries become locked (FR-038).
- `approved → submitted`: a workspace admin reopens, refused if any `TimeExportWeek` row points to this timesheet with an export marked as sent (FR-039, US3 scenario 10).
- Submitted weeks stay editable by the author; each edit is recorded in `TimesheetActivity` and does not notify (FR-033).

### TimesheetRow
A work item the person chose to show for a week, kept even with no hours (FR-013, FR-015).

| Field | Type | Constraints / notes |
|---|---|---|
| `timesheet` | FK → Timesheet | cascade |
| `work_item` | FK → Issue | cascade |
| `added_by_user` | Boolean | `True` when added manually rather than derived from entries |

Constraints: `UniqueConstraint(fields=["timesheet", "work_item"])`.

### TimesheetActivity
Week-level events (FR-055).

| Field | Type | Notes |
|---|---|---|
| `timesheet` | FK → Timesheet, cascade | |
| `verb` | CharField(40) | `submitted`, `approved`, `rejected`, `reopened`, `entry_created`, `entry_updated`, `entry_deleted`, `row_added`, `row_removed`, `commented` (payload `{text}`, FR-034) |
| `actor` | FK → User, null | |
| `payload` | JSONField, default `{}` | minimal, no money values |

### RunningTimer
The single active timer a person may have (FR-002, R-04).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | FK → Workspace | cascade |
| `user` | OneToOne → User | unique: one timer per person |
| `project` | FK → Project | cascade |
| `work_item` | FK → Issue | `PROTECT` |
| `started_at` | DateTime | UTC; elapsed time is computed from it |
| `description` | TextField, blank | |
| `is_billable` | Boolean | default from project |

On stop: compute minutes, round (Assumptions: rounding), split at local midnight (R-05), write `TimeEntry` rows with `source="timer"`, delete the `RunningTimer` row, all in one transaction with `select_for_update`.

### CalendarFeed
A person's connection to one calendar in one workspace (FR-021).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | FK → Workspace | cascade |
| `user` | FK → User | cascade |
| `encrypted_url` | TextField | `encrypt_data(url)`; never returned in full (FR-021) |
| `host` | CharField(255) | the only part of the URL shown in the UI (US4 scenario 11) |
| `last_success_at` | DateTime, null | shown on the panel (FR-025) |
| `last_attempt_at` | DateTime, null | |
| `last_failure_status` | CharField(255), null | HTTP status or error class name (FR-025) |
| `last_failure_excerpt` | TextField, null | first 2 KB of the response (FR-025) |
| `consecutive_failures` | SmallInt, default `0` | paused at 10 (FR-026) |
| `is_paused` | Boolean, default `False` | |
| `last_manual_sync_at` | DateTime, null | enforces once per minute on Sync now (FR-022) |
| `last_timesheet_opened_at` | DateTime, null | set when the person opens the timesheet; drives the 15-minute poll window (FR-022) |

Constraints: `UniqueConstraint(fields=["workspace", "user"])` (one feed per person per workspace, FR-021).

**State**: `active` → (10 consecutive failures) → `paused` → (**Sync now**) → `active`, which also resets `consecutive_failures` (Assumptions).

### CalendarSuggestion
A meeting from the feed that may become a time entry (FR-023, FR-024).

| Field | Type | Constraints / notes |
|---|---|---|
| `feed` | FK → CalendarFeed | cascade |
| `external_uid` | CharField(512) | ICS UID |
| `recurrence_id` | CharField(64), blank | per-occurrence key; each occurrence is separate (Edge case) |
| `event_date` | Date | in the person's timezone |
| `duration_minutes` | Integer | 1 to 1,440 |
| `title` | CharField(512) | |
| `work_item` | FK → Issue, null | pre-filled from an identifier in title or description (FR-024) |
| `status` | CharField(20), choices | `open`, `converted`, `removed` |
| `converted_entry` | OneToOne → TimeEntry, null | |

Constraints: `UniqueConstraint(fields=["feed", "external_uid", "recurrence_id"])`.

Rules: all-day and "free" events are not stored (FR-023). Cancelled events set `removed` on the next successful read unless already `converted` (Edge case). Disconnecting deletes all `open` and `removed` rows and keeps `converted` ones (FR-027).

### MemberRate
Bill and cost rates per person, with optional per-project bill-rate overrides (FR-041, FR-042).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | FK → Workspace | cascade |
| `user` | FK → User | cascade |
| `project` | FK → Project, null | null = default rate; set = bill-rate override only (FR-041) |
| `bill_rate` | Decimal, null | required on overrides |
| `cost_rate` | Decimal, null | defaults only |
| `currency` | CharField(3) | ISO 4217 |
| `effective_from` | Date | |

Constraints: `UniqueConstraint(fields=["workspace", "user", "project", "effective_from"])`. Note: in PostgreSQL, the `project` NULL case needs a conditional unique index; add it in the migration as a partial index, not a plain `UniqueConstraint`.

Valuation rule (R-14): for an entry on `(user, project, date)`, the bill rate is the latest project override with `effective_from <= date` and non-null `bill_rate`; if none, the latest default with `effective_from <= date`. No match → value 0, flagged "no rate" (Edge case).

### SavedReport
A named report definition shared across the workspace (FR-049).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | FK → Workspace | cascade |
| `name` | CharField(255) | |
| `definition` | JSONField | validated: date range, grouping (`project`, `person`, `client`, `week`, `label`), filters (`project`, `person`, `billable`, `approval_status`) |
| `kind` | CharField(20) | `custom` for saved; built-ins are code-defined, not rows |
| `created_by` | FK → User | from BaseModel |

Link: `/{workspace}/time/reports/{id}` (FR-049, US6 scenario 4). Visible to all members within their project scope (FR-048).

### TimeExport
A billing or payout file for a period (FR-051 to FR-054, FR-053).

| Field | Type | Constraints / notes |
|---|---|---|
| `workspace` | FK → Workspace | cascade |
| `kind` | CharField(20) | `billing` or `payout` |
| `format` | CharField(20) | `csv` or `xero_csv` (billing); `csv` (payout) |
| `scope_client` | CharField(255), null | billing: client name |
| `scope_project` | FK → Project, null | billing: alternative scope |
| `period_month` | Date | first day of the month |
| `currency` | CharField(3), null | set for payout exports; one file per currency (FR-052) |
| `status` | CharField(20) | `queued`, `running`, `ready`, `failed`, `expired` |
| `requested_by` | FK → User | recorded (FR-053) |
| `requested_at` | DateTime | |
| `file` | FileAsset / storage key, null | |
| `link_expires_at` | DateTime, null | 7 days after `ready` (R-10) |
| `summary` | JSONField, default `{}` | rows, excluded submitted and draft weeks (Edge case) |
| `marked_sent_at` | DateTime, null | |
| `marked_sent_by` | FK → User, null | |

**State**: `queued → running → ready → expired`; `running → failed`; `ready → (marked sent)`, which sets `marked_sent_at` and locks the weeks in `TimeExportWeek`.

### TimeExportWeek
Join table recording which approved weeks an export contains (FR-054, FR-039).

| Field | Type | Notes |
|---|---|---|
| `export` | FK → TimeExport, cascade | |
| `timesheet` | FK → Timesheet, PROTECT | prevents deleting a locked week |

Constraints: `UniqueConstraint(fields=["export", "timesheet"])`.

---

## Relationships (summary)

```text
Workspace ─┬─ WorkspaceTimeTrackingSettings (1:1)
           ├─ WorkspaceMember.is_billing_manager
           ├─ MemberRate ─── User, Project?
           ├─ SavedReport
           ├─ TimeExport ─── TimeExportWeek ─── Timesheet
           └─ Timesheet ─┬─ TimeEntry ─── Issue (PROTECT), Project, CalendarSuggestion?
                         ├─ TimesheetRow ─── Issue
                         └─ TimesheetActivity
RunningTimer (1 per User) ─── Issue, Project
CalendarFeed (1 per User+Workspace) ─── CalendarSuggestion ─── Issue?, TimeEntry?
```

## Migration plan

1. Add `Project.billable_by_default`, `Project.client_name`, `WorkspaceMember.is_billing_manager` (nullable or defaulted, so the migration is online-safe).
2. Create the new tables and constraints. Create the partial unique index for `MemberRate` with `project IS NULL`.
3. No backfill: projects that already have time tracking enabled start with no entries (Assumptions: historical data).
4. Run `makemigrations time_tracking -n <name>` (and `db` if fields are added there). Commit the migration with `migrations_lockfile.txt`; never edit the lockfile by hand. Migration-check CI will fail otherwise.

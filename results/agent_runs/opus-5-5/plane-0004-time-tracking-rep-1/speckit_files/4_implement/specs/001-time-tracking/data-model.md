# Data Model: Time Tracking

**Feature**: `001-time-tracking` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/time_tracking.py` and are exported from `plane/db/models/__init__.py`.

- Unless noted, models extend `BaseModel`, which gives a UUID `id`, `created_at`/`updated_at`, `created_by`/`updated_by` and soft-delete `deleted_at`.
- Every model with a `workspace` FK is scoped by it in every query (FR-071).
- Every unique constraint carries `condition=Q(deleted_at__isnull=True)`, as existing models do.

## Changes to existing models

### Project (`plane/db/models/project.py`)

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `is_time_tracking_enabled` | bool | `False` | **Existing**; the gate for FR-002 |
| `project_lead` | FK User | null | **Existing**; used by approver routing |
| `client_name` | `CharField(255)`, blank | `""` | NEW; trimmed; report group "client"; billing export scope |
| `is_billable_by_default` | bool | `True` | NEW; default for `TimeEntry.is_billable` (FR-006) |

Both new fields are added to the app `ProjectSerializer` and the public API project serializer. They are editable only by project admins, through the existing project PATCH (FR-069).

### WorkspaceMember (`plane/db/models/workspace.py`)

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `is_billing_manager` | bool | `False` | NEW; writable only by workspace admins (FR-042); read on every request, never cached |

## New entities

### WorkspaceTimeTrackingSetting

One row per workspace, created lazily with defaults.

| Field | Type | Constraints |
|-------|------|-------------|
| `workspace` | OneToOne Workspace | unique |
| `default_approver` | FK User, null, `SET_NULL` | must be an active workspace member when set |
| `rounding_minutes` | `PositiveSmallIntegerField` | choices {1, 5, 6, 15}; default 1 |
| `is_calendar_enabled` | bool | default `True` (FR-067) |
| `calendar_private_hosts` | `ArrayField(CharField(253))` | default `[]`; max 50 entries; each a hostname or `*.suffix`; on Cloud, IP literals, `localhost` and names resolving to private/loopback/link-local addresses are rejected (FR-063) |

### TimeEntry (FR-001)

| Field | Type | Constraints / notes |
|-------|------|---------------------|
| `workspace` | FK Workspace | |
| `project` | FK Project | denormalised from `issue.project`; updated when the issue moves |
| `issue` | FK Issue, `PROTECT`-like guard | deletion refused while approved entries exist (FR-036); unapproved entries are soft-deleted with the issue |
| `member` | FK User | the person whose time it is |
| `timesheet` | FK Timesheet | always the (workspace, member, week_start(date)) sheet |
| `date` | `DateField` | calendar date; its ISO week defines the timesheet (FR-017) |
| `minutes` | `PositiveSmallIntegerField` | `CheckConstraint 1 ≤ minutes ≤ 1440` |
| `description` | `TextField` | `blank`, max 2,000 chars (serializer and `CheckConstraint length ≤ 2000`) |
| `is_billable` | bool | default from `project.is_billable_by_default` |
| `source` | `CharField(16)` | choices `timer, manual, timesheet, calendar, api` |
| `status` | `CharField(16)` | choices `open, approved`; mirrors the timesheet; set only by approve/reopen |
| `created_by` | FK User | the actor (differs from `member` for on-behalf entries, FR-004) |

**Indexes**:

- `(workspace, date)` INCLUDE (minutes, is_billable, status)
- `(workspace, project, date)` INCLUDE (minutes, is_billable, status)
- `(workspace, member, date)`
- `(issue, -date)`
- `(timesheet)`

**Constraints**:

- Partial unique `(timesheet, issue, date) WHERE source='timesheet' AND deleted_at IS NULL`: one grid-cell entry per work item per day (FR-022).

**Validation (service layer, under the timesheet lock)**:

- The project's time tracking is on, or the error is `time_tracking_disabled` (FR-002).
- The actor can view the issue. The actor is the member, or else a project admin of `issue.project`, and the member is an active member or guest of that project (FR-003, FR-004).
- The timesheet status is not `approved`, or the error is `week_locked` (FR-036).
- `Σ minutes(member, workspace, date)` after the write is ≤ 1,440, or the error is `daily_limit_exceeded` (FR-015).
- `date` is not more than 1 day in the future relative to the member's "today" (guards typos; error `date_in_future`).

### Timesheet (FR-016, FR-028 to FR-038)

| Field | Type | Constraints / notes |
|-------|------|---------------------|
| `workspace` | FK Workspace | |
| `member` | FK User | author |
| `week_start` | `DateField` | always a Monday (`CheckConstraint EXTRACT(isodow) = 1`) |
| `status` | `CharField(16)` | `draft`, `submitted`, `approved` |
| `version` | `PositiveIntegerField` | default 0; +1 on every entry write and every status change, under the row lock |
| `approver` | FK User, null | null while submitted = all-workspace-admins pool |
| `submitted_at` | datetime, null | |
| `approved_by` / `approved_at` | FK User null / datetime null | |
| `rejected_reason` | `TextField`, blank | last rejection reason |

**Unique**: `(workspace, member, week_start)`.
**Indexes**: `(workspace, status, approver)`, `(workspace, member, -week_start)`.

**State transitions**:

```text
            submit (author)                 approve (approver|admin, version match, not self*)
  draft ───────────────────▶ submitted ──────────────────────────────────▶ approved
    ▲                           │  ▲                                          │
    │   reject (reason req.)    │  │      reopen (workspace admin, no sent   │
    └───────────────────────────┘  └──────── export covers this week) ───────┘

  entry writes: allowed in draft and submitted (submitted ⇒ TimesheetActivity "entry_edited");
                refused in approved (week_locked)
  submit: recompute approver; zero-hour week allowed (FR-024)
  reject: approver := NULL, status := draft; next submit recomputes
  approve: all entries.status := approved (same transaction)
  reopen: status := submitted, entries.status := open
  * self-approval exception: see research.md R9
```

### TimesheetRow (FR-018)

| Field | Type | Notes |
|-------|------|-------|
| `timesheet` | FK Timesheet | |
| `issue` | FK Issue | |
| `sort_order` | `FloatField` | default 65535 (repo convention) |

**Unique**: `(timesheet, issue)`. The grid shows the union of rows and the distinct issues of the week's entries. Rows for projects the member has left are hidden in weeks after the removal (edge case).

### RunningTimer (FR-007, FR-008)

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK Workspace | |
| `member` | FK User | |
| `issue` | FK Issue | |
| `started_at` | datetime (UTC) | |

**Unique**: `(workspace, member)`. A hard delete happens on stop or discard. This model does not need soft delete, but it keeps `BaseModel` for consistency; the unique constraint includes the `deleted_at IS NULL` condition.

### TimesheetActivity (FR-035, FR-038)

| Field | Type | Notes |
|-------|------|-------|
| `workspace`, `timesheet` | FK | |
| `actor` | FK User | |
| `verb` | `CharField(32)` | `submitted, approved, rejected, reopened, commented, entry_created, entry_edited, entry_deleted, rerouted` |
| `comment` | `TextField`, blank | reject reason or comment text (max 2,000) |
| `payload` | `JSONField` | e.g. `{"entry_id", "issue_id", "old_minutes", "new_minutes", "on_behalf_of"}`; never money |

### MemberRate (FR-039, FR-040)

| Field | Type | Constraints |
|-------|------|-------------|
| `workspace` | FK Workspace | |
| `member` | FK User | active workspace member at creation |
| `project` | FK Project, null | null = default rate; set = per-project **bill** override |
| `bill_rate` | `DecimalField(12,2)`, null | ≥ 0 |
| `cost_rate` | `DecimalField(12,2)`, null | ≥ 0; must be null when `project` is set |
| `currency` | `CharField(3)` | ISO 4217 uppercase; a project override must use the same currency as the default effective on the same date |
| `effective_from` | `DateField` | |

**Unique**: `(workspace, member, project, effective_from)`. **Index**: `(workspace, member, effective_from)`.

**Effective-rate rule**: the row with the greatest `effective_from ≤ entry.date`. Bill: project override first, then default. Cost: default only. None found means "no rate" (null), never 0.

### TimeReport (FR-043, FR-046, FR-049)

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK | |
| `name` | `CharField(255)` | unique per workspace (case-insensitive) |
| `definition` | `JSONField` | validated schema: `{date_range: {preset}|{start,end}, group_by: [≤2 of project, person, client, week, label], filters: {project_ids[], member_ids[], billable: bool|null, approval_status: open|approved|null}}`; no money |
| `created_by` | FK User | only creator or workspace admin may edit/delete |

The three built-in reports are code constants (`utilization_by_person`, `hours_by_project`, `profitability_by_project`) and are not stored. Results are never stored in the DB; see the Redis cache in research.md R8.

### TimeExport (FR-050 to FR-054)

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK | |
| `kind` | `CharField(16)` | `billing`, `payout` |
| `format` | `CharField(16)` | `csv`, `xero_csv` (`xero_csv` only for billing) |
| `period_month` | `DateField` | first day of the month |
| `client_name` | `CharField(255)`, blank | billing scope option A |
| `project` | FK Project, null | billing scope option B; exactly one of client/project for billing; neither for payout |
| `status` | `CharField(16)` | `queued, processing, completed, failed` |
| `storage_key` | `TextField`, blank | S3 object key; never a URL |
| `row_count`, `error` | int / text | |
| `requested_by` | FK User | |
| `sent_at` / `sent_by` | datetime null / FK User null | set once; cannot be unset |

### TimeExportWeek

`(export FK, timesheet FK)`, unique. Filled by the export task with every timesheet that has an entry in the file. Reopen is refused while `TimeExportWeek.filter(timesheet=…, export__sent_at__isnull=False)` exists (FR-037).

### CalendarFeed (FR-056 to FR-067)

| Field | Type | Notes |
|-------|------|-------|
| `workspace`, `member` | FK | **Unique** `(workspace, member)` |
| `url_encrypted` | `TextField` | Fernet ciphertext; never serialized |
| `host` | `CharField(253)` | display only |
| `last_synced_at` | datetime null | last success |
| `last_attempt_at` | datetime null | |
| `last_status` | `CharField(32)`, blank | `ok`, `blocked`, `timeout`, `too_large`, `too_many_redirects`, `not_a_calendar`, `dns_error`, `tls_error`, `http_<code>` |
| `last_excerpt` | `TextField`, blank | ≤ 2,048 bytes of UTF-8 text |
| `consecutive_failures` | `PositiveSmallIntegerField` | reset on success |
| `is_paused` | bool | set at 10 failures |
| `last_manual_sync_at` | datetime null | once-per-minute guard |

On disconnect, the feed row is hard-deleted along with its unconverted suggestions. Converted suggestions keep their entry because `TimeEntry` has no FK to the suggestion (FR-066).

When a person last opened their timesheet is needed even when they have no feed, so it is stored in **WorkspaceTimeTrackingMemberState** below rather than on `CalendarFeed` or `WorkspaceMember`.

### WorkspaceTimeTrackingMemberState

| Field | Type | Notes |
|-------|------|-------|
| `workspace`, `member` | FK | unique pair |
| `last_timesheet_opened_at` | datetime null | drives the 15-minute sync eligibility (FR-057) |

### CalendarSuggestion (FR-058 to FR-060)

| Field | Type | Notes |
|-------|------|-------|
| `feed` | FK CalendarFeed, CASCADE | |
| `workspace`, `member` | FK | denormalised for scoping |
| `event_uid` | `CharField(512)` | |
| `occurrence_key` | `CharField(64)` | RECURRENCE-ID or DTSTART, UTC ISO |
| `title` | `CharField(500)` | truncated summary; shown as text |
| `starts_at` / `ends_at` | datetime | |
| `date` | `DateField` | local date in the member's timezone |
| `minutes` | int | `min(1440, ceil((end − start)/60s))` |
| `issue` | FK Issue, null | pre-fill only if visible and time tracking is on at sync time; re-checked at conversion |
| `converted_entry` | FK TimeEntry, null, `SET_NULL` | non-null = frozen |
| `is_dismissed` | bool | default false |

**Unique**: `(feed, event_uid, occurrence_key)`.

## Relationships (summary)

```text
Workspace 1─* Project(+client_name, is_billable_by_default) 1─* Issue 1─* TimeEntry *─1 Timesheet *─1 User(member)
Workspace 1─1 WorkspaceTimeTrackingSetting
Workspace 1─* WorkspaceMember(+is_billing_manager)
Timesheet 1─* TimesheetRow, 1─* TimesheetActivity, *─* TimeExport (via TimeExportWeek)
Workspace/User 1─1 RunningTimer, 1─1 CalendarFeed 1─* CalendarSuggestion ─0..1 TimeEntry
Workspace/User 1─* MemberRate (─0..1 Project)
Workspace 1─* TimeReport
```

## Derived values (never stored)

| Value | Formula | Visibility |
|-------|---------|------------|
| Entry value | `round_half_up(minutes/60 × bill_rate, 2)` | billing viewers only |
| Entry cost | `round_half_up(minutes/60 × cost_rate, 2)` | billing viewers only |
| Margin | `Σ value − Σ cost` per currency | billing viewers only |
| Remaining (Time tab) | `estimate_minutes − logged` when the project estimate type is `time` | everyone who can view the issue |
| Utilization | `logged hours / capacity`, with capacity = 40 h × weeks in range (fixed for v1) | everyone (scoped rows) |
| Main project of a week | project with max minutes, tie → latest entry | approver card |

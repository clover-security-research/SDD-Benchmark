# Data Model: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/time_tracking.py`, unless the entry says "change to existing model". They extend
`BaseModel` (UUID `id`, `created_at/updated_at`, `created_by/updated_by`, soft delete `deleted_at`). The `db` migration is generated with
`uv run python manage.py makemigrations db -n time_tracking`, and its `migrations_lockfile.txt` update is committed.
Unique constraints on soft-deletable models include `condition=Q(deleted_at__isnull=True)`.

Notation: **FK** = ForeignKey, **O2O** = OneToOneField. `User` = `settings.AUTH_USER_MODEL`.

---

## Changes to existing models

### WorkspaceMember (`plane/db/models/workspace.py`)

| Field | Type | Notes |
|---|---|---|
| `is_billing_manager` | Boolean, default `False` | FR-041. Only meaningful while `is_active=True`. Changed only through the admin-only endpoint (R-07). |

### Project (`plane/db/models/project.py`)

There is no schema change. The existing `is_time_tracking_enabled` field (default `False`) is the project toggle (FR-003, FR-052).

### ExporterHistory, Notification, IssueActivity

There is no schema change. `Notification.entity_name="timesheet"` and `IssueActivity.field="time_entry"` are new values only (R-14, R-15).

---

## New entities

### WorkspaceTimeSetting — `workspace_time_settings`

One row per workspace, created lazily with defaults.

| Field | Type | Constraints / default |
|---|---|---|
| `workspace` | O2O Workspace, CASCADE | unique |
| `default_approver` | FK User, SET_NULL, null | Must be an active workspace member (validated on write; re-checked at routing) |
| `rounding_minutes` | PositiveSmallInteger | choices `1, 5, 6, 15`; default `1` |
| `is_calendar_suggestions_enabled` | Boolean | default `True` (FR-027) |
| `allowed_calendar_hosts` | ArrayField(Char 253) | default `[]`; lower-cased hostnames, validated (no scheme/port/path, no wildcards in v1) |
| `allowed_calendar_networks` | ArrayField(Char 49) | default `[]`; each must parse via `ipaddress.ip_network(strict=False)` |

Week start is fixed to Monday and not stored (FR-051).

### ProjectTimeSetting — `project_time_settings`

| Field | Type | Constraints / default |
|---|---|---|
| `project` | O2O Project, CASCADE | unique |
| `workspace` | FK Workspace | denormalised for scoping |
| `client_name` | Char 255, blank | Used for "client" grouping and billing export by client. Blank → "No client" |
| `is_billable_by_default` | Boolean | default `True` |

### TimeEntry — `time_entries`

| Field | Type | Constraints / default |
|---|---|---|
| `workspace` | FK Workspace, CASCADE | |
| `project` | FK Project, PROTECT | Copied from `issue.project_id` **at creation**; never updated (reports attribute by this) |
| `issue` | FK Issue, PROTECT, `related_name="time_entries"` | |
| `person` | FK User, PROTECT, `related_name="time_entries"` | Whose time it is |
| `timesheet` | FK Timesheet, PROTECT, `related_name="entries"` | The person's timesheet for the ISO week of `date` |
| `date` | Date | In person's timezone at entry time; never shifted |
| `duration_minutes` | PositiveSmallInteger | `CHECK 1 <= duration_minutes <= 1440`. Stored after rounding |
| `description` | Text | `max_length=2000`, blank |
| `is_billable` | Boolean | Default from `ProjectTimeSetting.is_billable_by_default` |
| `source` | Char 16 | choices `timer, manual, timesheet, calendar, api` |
| `approval_status` | Char 16 | choices `draft, submitted, approved`; mirrors timesheet status, updated in the same transaction |
| `created_by` | (from BaseModel) | "Who entered it" (FR-001); differs from `person` when a project admin logs for someone |

**Constraints & indexes**
- `UniqueConstraint(person, issue, date, condition=Q(source="timesheet", deleted_at__isnull=True))` → the single grid-cell entry per person, work item and day (FR-014).
- `CheckConstraint(duration_minutes__gte=1, duration_minutes__lte=1440)`.
- `CheckConstraint`: `timesheet.week_start <= date <= week_start+6` is enforced in the service, because cross-table checks are not possible in PostgreSQL CHECK.
- Indexes: `(workspace, date)`, `(project, date)`, `(person, workspace, date)`, `(issue, -created_at)`, `(timesheet)`, and partial `(workspace, date) WHERE approval_status='approved' AND deleted_at IS NULL`.

**Validation (service layer, R-02)**: project time tracking on (else `time_tracking_disabled`); actor may act for `person` (FR-004);
issue accessible to actor **and** person; week not approved (else `timesheet_locked`); rounding then range; description ≤ 2,000.

### Timesheet — `timesheets`

| Field | Type | Constraints / default |
|---|---|---|
| `workspace` | FK Workspace, CASCADE | |
| `person` | FK User, PROTECT | Author |
| `week_start` | Date | Must be a Monday (`CHECK EXTRACT(ISODOW FROM week_start)=1`) |
| `status` | Char 16 | `draft` (default), `submitted`, `approved` |
| `version` | PositiveInteger | default `1`; `+1` on every entry create/update/delete in the week and on each status change |
| `approver` | FK User, SET_NULL, null | Stored at submit; null when routed to workspace admins |
| `approver_kind` | Char 20, null | `project_lead`, `default_approver`, `workspace_admins` |
| `routing_project` | FK Project, SET_NULL, null | Project whose lead was chosen (used to detect "lost lead status") |
| `submitted_at` / `submitted_version` | DateTime null / PositiveInteger null | `version` at submit time; `version != submitted_version` → "changed since submission" badge (FR-035) |
| `approved_at` / `approved_by` | DateTime null / FK User null | |
| `rejected_at` / `rejected_by` / `reject_reason` | DateTime null / FK User null / Text | Reason required (FR-033); kept for display after return to draft |
| `owner_last_opened_at` | DateTime null | Used for calendar scheduling window (FR-019) |

**Constraints**: `UniqueConstraint(workspace, person, week_start, condition=Q(deleted_at__isnull=True))`. Index `(workspace, status, approver)`.

**State machine**

```text
            submit (author)                 approve (effective approver ≠ author, version match)
  draft ───────────────────────▶ submitted ─────────────────────────────────────────────▶ approved
    ▲                               │  ▲                                                     │
    │  reject (reason required)     │  │        reopen (workspace admin, not in a sent export)│
    └───────────────────────────────┘  └─────────────────────────────────────────────────────┘
```

- `draft → submitted`: compute and store route (R-05); `submitted_version = version`; notify (FR-030).
- `submitted → submitted` (edits): allowed; `version++`; `TimesheetActivity(edited_after_submit)`.
- `submitted → approved`: atomic with entries (`approval_status=approved`), records `approved_by/at`.
- `submitted → draft`: reject; clear approver; on resubmit the route is recomputed.
- `approved → submitted`: reopen; refused if any `TimeExport` with `sent_at` not null includes this timesheet (FR-037). Entries return to `submitted`.
- Any entry write while `approved` → `timesheet_locked` (FR-036).

### TimesheetRow — `timesheet_rows`

| Field | Type | Constraints |
|---|---|---|
| `timesheet` | FK Timesheet, CASCADE, `related_name="rows"` | |
| `issue` | FK Issue, CASCADE | Must be accessible to the person at add time |
| `sort_order` | Float | default `65535` (Plane convention) |

`UniqueConstraint(timesheet, issue, condition=Q(deleted_at__isnull=True))`. Adding a duplicate returns the existing row (edge case).
The grid's row set = rows ∪ distinct issues with entries in the week (FR-011).

### RunningTimer — `running_timers`

| Field | Type | Constraints |
|---|---|---|
| `workspace` | FK Workspace, CASCADE | |
| `person` | FK User, CASCADE | |
| `issue` | FK Issue, CASCADE | |
| `started_at` | DateTime | server `now()` at start |

`UniqueConstraint(workspace, person)` (hard row, deleted on stop; no soft delete is needed, so `deleted_at` stays null and is ignored). Start on another
item: within one transaction lock the existing row, save it as an entry (source `timer`), delete it, then create the new one (FR-002). Stop is idempotent.

### TimesheetActivity — `timesheet_activities`

| Field | Type | Notes |
|---|---|---|
| `timesheet` | FK Timesheet, CASCADE | |
| `actor` | FK User, SET_NULL null | |
| `verb` | Char 32 | `submitted, approved, rejected, reopened, edited_after_submit, commented` |
| `data` | JSON | e.g. `{"entry_id", "issue_id", "old_minutes", "new_minutes"}`, `{"reason"}`. **Never** monetary values |

### TimesheetComment — `timesheet_comments`

| Field | Type | Notes |
|---|---|---|
| `timesheet` | FK Timesheet, CASCADE | |
| `actor` | FK User | |
| `comment` | Text, max 5,000 | Plain text. Visible to author, effective approver(s) and workspace admins |

### MemberRate — `member_rates`

| Field | Type | Constraints |
|---|---|---|
| `workspace` | FK Workspace, CASCADE | |
| `person` | FK User, PROTECT | |
| `project` | FK Project, CASCADE, null | null = default rate row; set = per-project bill-rate override |
| `bill_rate` | Decimal(12,2), null | ≥ 0 |
| `cost_rate` | Decimal(12,2), null | ≥ 0; must be null on project override rows |
| `currency` | Char 3 | ISO 4217 upper-case; override rows must match the person's default currency effective on that date |
| `effective_from` | Date | |

`UniqueConstraint(workspace, person, project, effective_from, condition=Q(deleted_at__isnull=True))` with `nulls_distinct=False` (Django 5 supports it).
**Resolution** (R-06): bill = latest override `effective_from <= d` for (person, entry.project) else latest default; cost = latest default.

### RateCardAuditLog — `rate_card_audit_logs`

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `actor` | FK User | |
| `target_person` | FK User | |
| `action` | Char 32 | `rate_created, rate_updated, rate_deleted, billing_manager_granted, billing_manager_revoked` |
| `old_value` / `new_value` | JSON null | |

Readable by billing managers and workspace admins only (FR-042).

### CalendarFeed — `calendar_feeds`

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace, CASCADE | |
| `person` | FK User, CASCADE | |
| `encrypted_url` | Text | Fernet via `plane.license.utils.encryption`; **never serialised** |
| `host` | Char 253 | The only address part returned to clients (FR-018) |
| `last_synced_at` | DateTime null | Last **successful** read |
| `last_attempt_at` | DateTime null | |
| `last_status` | Char 24 | `ok, http_error, invalid_content, blocked, timeout, too_large, network_error, pending` |
| `last_http_status` | PositiveSmallInteger null | |
| `last_error_name` | Char 64, blank | e.g. `ConnectTimeout` |
| `last_response_excerpt` | Text, blank | ≤ 2,048 bytes; always empty when `last_status=blocked` (FR-024) |
| `consecutive_failures` | PositiveSmallInteger | default 0; at 10 → `is_paused=True` (FR-025) |
| `is_paused` | Boolean | default False |
| `last_manual_sync_at` | DateTime null | Sync-now throttle (60 s) |

`UniqueConstraint(workspace, person, condition=Q(deleted_at__isnull=True))` (FR-018). Disconnect = hard delete of the feed and unconverted suggestions (FR-026).

### CalendarSuggestion — `calendar_suggestions`

| Field | Type | Notes |
|---|---|---|
| `feed` | FK CalendarFeed, CASCADE | |
| `workspace`, `person` | FK | denormalised for queries |
| `event_uid` | Char 512 | |
| `recurrence_id` | Char 64, blank | ISO datetime of the instance, `""` for non-recurring |
| `starts_at` / `ends_at` | DateTime | |
| `date` | Date | in person's timezone |
| `title` | Char 512 | Plain text |
| `prefill_issue` | FK Issue, SET_NULL null | only if accessible to the person (FR-021) |
| `converted_entry` | FK TimeEntry, SET_NULL null | non-null → converted; conversion is idempotent (US7 scenario 4) |

`UniqueConstraint(feed, event_uid, recurrence_id)`. On feed delete, converted entries survive because `converted_entry` lives on the suggestion and the entry has no FK back.

### SavedTimeReport — `saved_time_reports`

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `name` | Char 255 | |
| `definition` | JSON | `{date_range: {preset|from,to}, group_by: [..≤2], filters: {project_ids, person_ids, billable, approval_status}}`, validated against a schema |
| `kind` | Char 16 | `custom`; built-ins are code-defined, not stored |

Created by `created_by`. Visible to every active workspace member; editable and deletable by the creator, billing managers and admins (FR-047). It stores **no results**.

### TimeExport — `time_exports` and TimeExportTimesheet — `time_export_timesheets`

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | |
| `kind` | Char 16 | `billing`, `payout` |
| `format` | Char 16 | `csv`, `xero_csv` (billing only) |
| `period_month` | Date | first day of month |
| `scope` | JSON | `{client_name}` or `{project_ids}` (billing); `{person_ids}` optional (payout) |
| `status` | Char 16 | `queued, processing, completed, failed` |
| `file_key` | Text, blank | S3 object key (never a public URL) |
| `expires_at` | DateTime null | download allowed until (created + 7 days) |
| `warnings_count` | PositiveInteger | entries without rate |
| `requested_by` | FK User | "who ran it" (FR-049) |
| `sent_at` / `sent_by` | DateTime null / FK User null | "marked as sent" |

`TimeExportTimesheet(export FK, timesheet FK)` records every timesheet whose entries were included. It is used by the reopen guard (FR-037).

---

## Derived / non-persisted

- **ReportScope**: `{all_projects: bool, project_ids: [...], restricted_guest_project_ids: [...], user_id?: uuid, money: bool}` → sha256 fingerprint (R-10).
- **Report cache entry** (Redis, TTL 600 s): `{rows, totals, computed_at, scope_fingerprint}`.
- **Effective approvers** (R-05): computed per request from stored route plus current memberships.

## Relationships (overview)

```text
Workspace 1─1 WorkspaceTimeSetting
Project   1─1 ProjectTimeSetting
User ─< Timesheet (per workspace, per week) ─< TimesheetRow >─ Issue
                    │ ─< TimeEntry >─ Issue, Project
                    │ ─< TimesheetActivity, TimesheetComment
                    └─< TimeExportTimesheet >─ TimeExport
User ─ RunningTimer (≤1 per workspace) ─ Issue
User ─ CalendarFeed (≤1 per workspace) ─< CalendarSuggestion ─? TimeEntry
User ─< MemberRate (optional Project)
```

## Requirement traceability

| Entity | FRs |
|---|---|
| TimeEntry | FR-001, 003–007, 014, 032, 036, 053 |
| Timesheet / Row / Activity / Comment | FR-010–017, 028–039, 053 |
| RunningTimer | FR-002 |
| CalendarFeed / Suggestion | FR-018–027 |
| MemberRate / RateCardAuditLog / is_billing_manager | FR-009, 040–042 |
| SavedTimeReport | FR-043–047 |
| TimeExport | FR-037, 048–050 |
| WorkspaceTimeSetting / ProjectTimeSetting | FR-051, 052 |

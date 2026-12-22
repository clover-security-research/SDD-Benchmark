# Data Model: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables are Django models in `apps/api/plane/db/models/time_tracking.py`. They extend the existing bases in `plane/db/models/base.py`, `workspace.py` and `project.py`, which give each one:

- a UUID `id`
- `created_at` and `updated_at`
- `created_by` and `updated_by`, set automatically from the current user through `crum`
- soft delete through `deleted_at`, plus the `objects` and `all_objects` managers

They ship in one migration, `db/0126_time_tracking`. Unique constraints follow the repo's pattern: `UniqueConstraint(..., condition=Q(deleted_at__isnull=True))`.

Notation: **FK** = foreign key; **PBM** = `ProjectBaseModel` (adds `workspace` and `project`); **WBM** = `WorkspaceBaseModel`-style (adds `workspace`).

---

## 1. Changes to existing models

### 1.1 `Project` (`projects`), FR-065

| Field | Type | Notes |
|---|---|---|
| `is_time_tracking_enabled` | bool | **Existing**, default `False`. Gate for FR-003 (`time_tracking_disabled`). |
| `client_name` | `CharField(255)`, blank, default `""` | **New**. Used by the "client" group-by and billing-export scope. |
| `is_billable_by_default` | bool, default `True` | **New**. Starting value of the entry's billable toggle. |

These three fields are added to the app `ProjectSerializer` and to `IProject` in `packages/types`. They are writable only by project admins, as with the other feature toggles.

### 1.2 `WorkspaceMember` (`workspace_members`), FR-040

| Field | Type | Notes |
|---|---|---|
| `is_billing_manager` | bool, default `False` | **New**. Only workspace admins can write it. It is read fresh on every request to check money and export access. It is added to the workspace-member read serializer and is hidden from the mass-assignment-protected update serializer except on the admin path. |

### 1.3 `IssueActivity`

There are no schema changes. New activity `field="time_entry"` with verbs `created`, `updated` and `deleted`. `old_value` and `new_value` hold a human-readable "1h 30m on 2027-01-04 for <name>" (hours only). See [research.md §R18](./research.md).

### 1.4 `Notification`

There are no schema changes. New `entity_name` values are `timesheet`, `calendar_feed` and `time_export`, with `sender="time_tracking"`.

### 1.5 `InstanceConfiguration` (license app)

There are no schema changes. These keys are seeded:

| Key | Default | Encrypted | Notes |
|---|---|---|---|
| `IS_TIME_TRACKING_ENABLED` | `"0"` | no | FR-066 kill switch. |
| `TIME_TRACKING_CALENDAR_ALLOWED_HOSTS` | `""` | no | Comma-separated hostnames, FR-062. Always treated as empty when `IS_SELF_MANAGED` is false. |
| `TIME_TRACKING_CALENDAR_ALLOWED_IPS` | `""` | no | Comma-separated CIDRs, FR-062. Always treated as empty on Cloud. |

---

## 2. New models

### 2.1 `WorkspaceTimeSetting` (`workspace_time_settings`), FR-064

There is one row per workspace, created lazily with defaults.

| Field | Type | Constraints / Notes |
|---|---|---|
| `workspace` | `OneToOneField(Workspace, CASCADE)` | Unique. |
| `default_approver` | FK `User`, `SET_NULL`, null | Must be an active `WorkspaceMember`, checked when the value is written. |
| `rounding_increment` | `PositiveSmallIntegerField`, choices `1, 5, 6, 15`, default `1` | FR-008. |
| `calendar_suggestions_enabled` | bool, default `True` | FR-063. |

Only workspace admins can write it. Every workspace member can read it, so the timesheet can show the rounding increment.

### 2.2 `Timesheet` (`timesheets`), FR-010, FR-020–FR-036

There is one row per person, per workspace, per ISO week.

| Field | Type | Constraints / Notes |
|---|---|---|
| `workspace` | FK `Workspace`, CASCADE | |
| `owner` | FK `User`, CASCADE, `related_name="timesheets"` | The person whose week it is. |
| `week_start` | `DateField` | Always a Monday. A `CheckConstraint` enforces `EXTRACT(isodow FROM week_start) = 1`. |
| `status` | `CharField(16)`, choices `draft`, `submitted`, `approved`, default `draft` | |
| `version` | `PositiveIntegerField`, default `1` | Incremented inside the row lock on every entry change and status change (FR-036). |
| `submitted_at` | DateTime, null | |
| `submitted_by` | FK `User`, SET_NULL, null | Always the owner in v1. |
| `routed_to` | `CharField(16)`, choices `user`, `admins`, null | Set on submit (FR-021). |
| `approver` | FK `User`, SET_NULL, null | Set when `routed_to = user`. |
| `allow_self_approval` | bool, default `False` | True only when the submitter is the workspace's only active admin (FR-033). |
| `approved_by` | FK `User`, SET_NULL, null | |
| `approved_at` | DateTime, null | |
| `is_self_approved` | bool, default `False` | Flag shown in the approval record (FR-033, SC-008). |
| `reject_reason` | `TextField`, blank | Last rejection reason. The full history is in `TimesheetActivity`. |

**Constraints and indexes**

- `UniqueConstraint(workspace, owner, week_start, condition=deleted_at IS NULL)`, named `timesheet_unique_owner_week`
- `Index(workspace, status)` for the admin approval queue
- `Index(workspace, approver, status)` for the approver's queue

**Status transitions (FR-020)**

```text
         submit (owner)                approve (approver | ws admin; version match)
 draft ───────────────────▶ submitted ─────────────────────────────────────────▶ approved
   ▲                          │   ▲                                                  │
   │  reject (approver |      │   │  reopen (ws admin only; no entry in a            │
   │  ws admin; reason        │   │  TimeExport with sent_at IS NOT NULL)            │
   └──────── required) ◀──────┘   └──────────────────────────────────────────────────┘
```

- **Submit**: allowed from `draft` only, including weeks with zero entries (FR-018). It runs `resolve_approver` again and sets `routed_to`, `approver`, `allow_self_approval`, `submitted_at`, and `version += 1`.
- **Approve**: allowed from `submitted` only, with `request.version == version`. In one transaction it sets `status=approved`, `approved_by`, `approved_at` and `is_self_approved`, and sets every entry to `approval_status=approved`, `approved_at`.
  - Refused if the actor is the owner, unless `allow_self_approval` is set.
  - Refused if the actor is neither the approver nor a workspace admin.
- **Reject**: allowed from `submitted` only, with a non-empty reason. It sets `status=draft`, `reject_reason`, and clears `routed_to`, `approver` and `allow_self_approval`.
- **Reopen**: allowed from `approved` only, by workspace admins. It sets `status=submitted`, clears `approved_by` and `approved_at`, and sets entries back to `open`. It is refused if any entry is in a sent export.
- Entry writes are refused when `status = approved` (FR-029). They are allowed in `draft` and `submitted`. In `submitted` they also log `TimesheetActivity(entry_changed_after_submit)` (FR-032).

### 2.3 `TimesheetRow` (`timesheet_rows`), FR-011, FR-015

| Field | Type | Constraints / Notes |
|---|---|---|
| `timesheet` | FK `Timesheet`, CASCADE, `related_name="rows"` | |
| `issue` | FK `Issue`, CASCADE | |
| `sort_order` | `FloatField`, default `65535` | Same convention as other Plane sort orders. |

- `UniqueConstraint(timesheet, issue, condition=deleted_at IS NULL)`.
- Rows are created explicitly (Add row) or implicitly when an entry is first written for that work item and week.
- A row can be deleted only when the week isn't approved and the row has no entries, or when the delete request also asks to remove the entries (one confirmed action).

### 2.4 `TimeEntry` (`time_entries`), PBM, FR-001–FR-009

| Field | Type | Constraints / Notes |
|---|---|---|
| `workspace`, `project` | from PBM | `project` always equals `issue.project` and is set on save. |
| `issue` | FK `Issue`, CASCADE, `related_name="time_entries"` | Soft-deleted with the work item through the existing cascade (R20). |
| `owner` | FK `User`, CASCADE, `related_name="time_entries"` | The person whose time it is. |
| `timesheet` | FK `Timesheet`, PROTECT, `related_name="entries"` | The week of `date`. |
| `date` | `DateField` | The day the work was done. |
| `duration_minutes` | `PositiveSmallIntegerField` | `CheckConstraint(1 <= duration_minutes <= 1440)`. Stored after rounding. |
| `description` | `TextField`, blank, max 2,000 | Serializer `max_length=2000`, plus `CheckConstraint(char_length(description) <= 2000)`. |
| `is_billable` | bool | Defaults to `project.is_billable_by_default` when omitted. |
| `source` | `CharField(16)`, choices `timer`, `manual`, `timesheet`, `calendar`, `api` | |
| `approval_status` | `CharField(16)`, choices `open`, `approved`, default `open` | Mirrors the week, written only by approve and reopen. |
| `approved_at` | DateTime, null | |
| `bill_rate_ref` | FK `MemberRate`, SET_NULL, null | The resolved rate (project override, otherwise default) in effect on `date` (R7). |
| `cost_rate_ref` | FK `MemberRate`, SET_NULL, null | The resolved default rate row whose `cost_rate` applies on `date`. |
| `calendar_suggestion` | FK `CalendarSuggestion`, SET_NULL, null | Provenance for `source=calendar`. |
| `created_by` / `updated_by` | from base | The real actor (FR-005). This can differ from `owner` when a project admin acts for a member. |

**Constraints and indexes**

- `UniqueConstraint(owner, issue, date, condition=Q(source="timesheet", deleted_at IS NULL))`, named `time_entry_single_timesheet_cell`. This is the single cell entry (FR-016).
- `Index(workspace, date)` for report date range scans.
- `Index(workspace, project, date)` for project-scoped reports and billing export.
- `Index(timesheet)` and `Index(issue, -date)` for the Time tab, newest first.
- `Index(workspace, owner, date)` for the timesheet grid and payout.
- `Index(workspace, approval_status, date)` for exports.

**Validation rules (all channels; enforced in `plane/utils/time_tracking/entries.py`)**

1. `issue.project.is_time_tracking_enabled` must be true. Otherwise the request fails with `400 {"error":"time_tracking_disabled"}` (FR-003). Closed and archived work items are allowed.
2. The actor must be allowed to act:
   - If `owner == actor`: `can_open_issue(actor, issue)` (R5), FR-004.
   - If `owner != actor`: the actor is a project admin of `issue.project` (an active `ProjectMember` with role 20, or a workspace admin who is an active project member, the same rule as `allow_permission`), and the owner is an active member of that project (FR-005). Guests can never act for others (US1-6).
3. The duration is rounded up with the workspace increment, then checked against 1–1440. The description is at most 2,000 characters. Errors use `{"error":"validation_error","fields":{"duration_minutes":[...]}}` (US1-8).
4. The target week (and, on update, the original week) must not be `approved` (FR-029). The check happens under `select_for_update`, and a violation returns `409 {"error":"timesheet_locked"}`.
5. Moving an entry to another work item repeats checks 1 and 2 on the target (FR-006). A failure returns the same generic `404 work_item_not_found`, so nothing leaks about the target.
6. A successful write sets `timesheet`, re-resolves `bill_rate_ref` and `cost_rate_ref`, ensures a `TimesheetRow`, increments `Timesheet.version`, writes `IssueActivity` and, if the week is submitted, writes `TimesheetActivity`.

### 2.5 `RunningTimer` (`running_timers`), FR-002

| Field | Type | Constraints / Notes |
|---|---|---|
| `workspace` | FK `Workspace`, CASCADE | |
| `user` | FK `User`, CASCADE | |
| `issue` | FK `Issue`, CASCADE | |
| `started_at` | DateTime | Server time. |

- `UniqueConstraint(workspace, user, condition=deleted_at IS NULL)`.
- Timers are hard-deleted on stop, discard or switch, so a stop that is retried never creates a second entry.

### 2.6 `TimesheetActivity` (`timesheet_activities`), FR-035, FR-032, FR-033

| Field | Type | Notes |
|---|---|---|
| `timesheet` | FK `Timesheet`, CASCADE, `related_name="activities"` | |
| `actor` | FK `User`, SET_NULL, null | |
| `verb` | `CharField(32)` | One of `submitted`, `approved`, `rejected`, `reopened`, `commented`, `entry_changed_after_submit`. |
| `comment` | `TextField`, blank | The reject reason or comment text, stored as plain text. |
| `data` | `JSONField`, default `{}` | For example `{"entry_id":..., "before_minutes":..., "after_minutes":..., "is_self_approval": true, "approver_id":..., "routed_to":"admins"}`. **Never** contains money. |

`Index(timesheet, created_at)`. The week's owner, its approver (or workspace admins when `routed_to=admins`) and workspace admins can see it.

### 2.7 `MemberRate` (`member_rates`), FR-037–FR-039

| Field | Type | Constraints / Notes |
|---|---|---|
| `workspace` | FK `Workspace`, CASCADE | |
| `member` | FK `User`, CASCADE | Must be a workspace member, active or inactive. |
| `project` | FK `Project`, CASCADE, null | `NULL` = the person's default rate. Set = a bill-rate override for that project. |
| `effective_from` | `DateField` | |
| `bill_rate` | `DecimalField(12,2)` | `>= 0`. |
| `cost_rate` | `DecimalField(12,2)`, null | Default rows only. A `CheckConstraint` requires `project IS NULL OR cost_rate IS NULL`. |
| `currency` | `CharField(3)` | ISO 4217, uppercase, validated against a fixed list. |

- `UniqueConstraint(workspace, member, project, effective_from, condition=deleted_at IS NULL, nulls_distinct=False)` (Django 5 `nulls_distinct`, so only one default row per date).
- `Index(workspace, member, project, -effective_from)`.
- **Resolution (FR-038)**:
  - The bill rate for an entry `(member, project, date)` is the latest override row with `project=entry.project` and `effective_from <= date`. If there is none, it is the latest default row with `effective_from <= date`.
  - The cost rate comes from the latest default row with `effective_from <= date`.
  - If nothing matches, the value is NULL, shown as "no rate".
  - The currency for a valued amount is the resolved row's currency.
- **On create, update or delete** (same transaction): write a `RateAuditLog` row, then re-resolve that member's `TimeEntry.bill_rate_ref` and `cost_rate_ref` with one set-based update (R7).

### 2.8 `RateAuditLog` (`rate_audit_logs`), FR-039

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `rate` | FK `MemberRate`, SET_NULL, null | |
| `member` | FK `User` | |
| `project` | FK `Project`, null | |
| `action` | `CharField(16)` | `created`, `updated` or `deleted`. |
| `before` / `after` | `JSONField`, null | Rate field snapshots. |
| `actor` | FK `User`, SET_NULL | |

Only billing managers and workspace admins can read it.

### 2.9 `SavedTimeReport` (`saved_time_reports`), FR-041, FR-044, FR-047

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `name` | `CharField(255)` | |
| `definition` | `JSONField` | See below. Validated against a fixed schema; unknown keys are rejected. |
| `created_by` | from base | Owner for edit and delete (FR-047). |

The `definition` schema is:

```json
{
  "date_range": {"preset": "this_week|last_week|this_month|last_month|custom", "from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
  "group_by": "project|person|client|week|label",
  "filters": {"project_ids": [], "person_ids": [], "billable": true, "approval_status": "open|approved"}
}
```

Every member can list saved reports. Opening one applies the viewer's own scope (FR-044). Built-in reports aren't rows; they are fixed definitions in code, keyed `utilization`, `hours_by_project` and `profitability`.

### 2.10 `TimeExport` (`time_exports`), FR-048–FR-051

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `kind` | `CharField(16)`, choices `billing`, `payout` | |
| `format` | `CharField(16)`, choices `csv`, `xero_csv` | `xero_csv` is for billing only. |
| `period_start` / `period_end` | `DateField` | The first and last day of a calendar month. |
| `scope` | `JSONField` | Billing: `{"project_id": "..."}` or `{"client_name": "..."}`. Payout: `{}`. |
| `options` | `JSONField`, default `{}` | Xero options (`invoice_number`, `due_date`, `account_code`, `tax_type`). |
| `status` | `CharField(16)`, choices `queued`, `processing`, `completed`, `failed`, `expired` | |
| `file_key` | `TextField`, blank | S3 object key (a CSV, or a ZIP when there are several currencies). |
| `currencies` | `ArrayField(CharField(3))`, default `[]` | |
| `row_count` / `missing_rate_count` | int | |
| `requested_by` | FK `User`, SET_NULL | "Who ran it" (FR-050). |
| `completed_at` | DateTime, null | |
| `sent_at` / `sent_by` | DateTime / FK `User`, null | "Marked as sent". Locks reopen (FR-030). |
| `error` | `TextField`, blank | |

Transitions: `queued → processing → completed | failed`, then `completed → expired` after 7 days, when the file is deleted. `sent_at` can be set only when the status is `completed` or `expired`, and it can't be unset in v1.

### 2.11 `TimeExportEntry` (`time_export_entries`)

| Field | Type | Notes |
|---|---|---|
| `export` | FK `TimeExport`, CASCADE | |
| `time_entry` | FK `TimeEntry`, CASCADE | |

- `UniqueConstraint(export, time_entry)` and `Index(time_entry)`.
- Reopen check: `TimeExportEntry.objects.filter(time_entry__timesheet=ts, export__sent_at__isnull=False).exists()`.

### 2.12 `CalendarFeed` (`calendar_feeds`), FR-053, FR-054, FR-060, FR-061

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK `Workspace` | |
| `user` | FK `User` | |
| `url_encrypted` | `TextField` | Fernet ciphertext (R15). Never serialized. |
| `host` | `CharField(255)` | The only part of the URL ever shown. Credentials and port are stripped. |
| `last_synced_at` | DateTime, null | |
| `last_attempt_at` | DateTime, null | |
| `last_status` | `CharField(32)`, null | One of `ok`, `http_error`, `address_not_allowed`, `too_large`, `timeout`, `too_many_redirects`, `parse_error`, `network_error`, `invalid_url`. |
| `last_http_status` | `SmallIntegerField`, null | Null for `address_not_allowed`. |
| `last_response_excerpt` | `TextField`, blank | At most 2,048 characters. Empty when `address_not_allowed`. Only the owner can see it. |
| `consecutive_failures` | `PositiveSmallIntegerField`, default 0 | |
| `is_paused` | bool, default False | Set at 10 failures in a row (FR-061). |
| `last_manual_sync_at` | DateTime, null | One manual sync per minute (FR-054). |
| `last_timesheet_opened_at` | DateTime, null | Updated when the owner loads the timesheet. Feeds whose owner hasn't opened the timesheet in the last 7 days aren't synced on schedule. |

- `UniqueConstraint(workspace, user, condition=deleted_at IS NULL)`, so there is one feed per person per workspace.
- Disconnecting hard-deletes the row, which cascades to unconverted suggestions (FR-061).

### 2.13 `CalendarSuggestion` (`calendar_suggestions`), FR-055–FR-057

| Field | Type | Notes |
|---|---|---|
| `feed` | FK `CalendarFeed`, CASCADE | |
| `workspace`, `user` | FKs | Denormalised for scoping. |
| `event_uid` | `CharField(512)` | |
| `recurrence_instance` | `CharField(64)`, default `""` | R13. |
| `starts_at` / `ends_at` | DateTime | |
| `date` | `DateField` | `starts_at` in the user's timezone. |
| `duration_minutes` | `PositiveSmallIntegerField` | `min(ceil((ends_at - starts_at) / 60 s), 1440)`. |
| `title` | `CharField(500)` | Plain text. |
| `suggested_issue` | FK `Issue`, SET_NULL, null | Set only when it resolves for this user (FR-056). It is re-checked with `can_open_issue` when served. |
| `converted_entry` | FK `TimeEntry`, SET_NULL, null | |
| `converted_at` | DateTime, null | |

- `UniqueConstraint(feed, event_uid, recurrence_instance)` (FR-055).
- `Index(user, workspace, date)`.
- A re-sync upserts unconverted rows by key and leaves converted rows unchanged.

---

## 3. Relationships overview

```text
Workspace 1─1 WorkspaceTimeSetting
Workspace 1─* Timesheet *─1 User(owner)
Timesheet 1─* TimesheetRow *─1 Issue
Timesheet 1─* TimeEntry *─1 Issue *─1 Project
TimeEntry *─1 MemberRate (bill_rate_ref, cost_rate_ref)
Timesheet 1─* TimesheetActivity
Workspace 1─* MemberRate *─1 User(member), *─0..1 Project
Workspace 1─* RunningTimer (≤1 per user) *─1 Issue
Workspace 1─* SavedTimeReport
Workspace 1─* TimeExport 1─* TimeExportEntry *─1 TimeEntry
Workspace 1─* CalendarFeed (≤1 per user) 1─* CalendarSuggestion 0..1─1 TimeEntry
WorkspaceMember.is_billing_manager ; Project.client_name / is_billable_by_default
```

## 4. Derived values (not stored)

| Value | Definition | Visible to |
|---|---|---|
| Logged (Time tab) | `SUM(duration_minutes)` of the work item's non-deleted entries | Anyone who can open the work item |
| Estimate | The work item's `estimate_point.value` (minutes) when the project's estimate `type == "time"` (the web constant `EEstimateSystem.TIME`), otherwise not shown | Same |
| Remaining | `max(estimate − logged, 0)` | Same |
| Entry value | `duration_minutes / 60 × bill_rate_ref.bill_rate` | Billing managers and workspace admins only |
| Entry cost | `duration_minutes / 60 × cost_rate_ref.cost_rate` | Billing managers and workspace admins only |
| Margin | Value − Cost, per currency | Billing managers and workspace admins only |
| Billable hours | `SUM(duration) WHERE is_billable` | Everyone with report scope |
| Approved hours | `SUM(duration) WHERE approval_status='approved'` | Everyone with report scope |
| Utilization | billable hours ÷ total hours per person (R9) | Everyone with report scope |

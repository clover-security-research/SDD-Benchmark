# Phase 1 Data Model: Time Tracking

**Feature**: `001-time-tracking` | **Spec**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All models are new, live in `apps/api/plane/db/models/time_tracking.py`, extend the repository's `BaseModel` (UUID id, `created_at`/`updated_at`, `created_by`/`updated_by`, soft delete via `deleted_at`) and are exported from `plane/db/models/__init__.py`. One migration is generated with `uv run python manage.py makemigrations db -n time_tracking`, which also rewrites `apps/api/migrations_lockfile.txt`.

Conventions used below:

- "Unique (…)" means a `UniqueConstraint` with `condition=Q(deleted_at__isnull=True)`, as elsewhere in the schema.
- Every model carries a `workspace` foreign key, and every query filters by it (FR-061).
- **System-set** fields are never accepted from request data on any route (FR-002).
- No existing table gains a column (research B2). The existing `Project.is_time_tracking_enabled` is reused as is.

## Relationships

```text
Workspace ─┬─ WorkspaceTimeSetting (1:1)
           ├─ WorkspaceBillingManager (per user)
           ├─ TimeRate (per user, optional project)
           ├─ Timesheet (per user, per week) ─┬─ TimeEntry ── Issue
           │                                  ├─ TimesheetRow ── Issue
           │                                  ├─ TimesheetComment
           │                                  └─ TimesheetActivity
           ├─ TimeTimer (per user) ── Issue
           ├─ CalendarFeed (per user) ── CalendarSuggestion ──(optional)── Issue / TimeEntry
           ├─ SavedTimeReport
           ├─ TimeExport ── TimeExportWeek ── Timesheet
           └─ TimeTrackingAuditLog
Project ── ProjectTimeSetting (1:1)
```

## Time entry — `TimeEntry` (`time_entries`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK Workspace | system-set from the work item |
| `project` | FK Project | system-set from the work item |
| `issue` | FK Issue, `CASCADE` | the work item; changing it is a "move" |
| `user` | FK User | whose time it is; defaults to the caller; another person only under FR-006 |
| `timesheet` | FK Timesheet, not null | **system-set** from `user` + `date` |
| `date` | date | |
| `minutes` | positive small int | 1–1,440 after rounding; check constraint |
| `description` | text | ≤ 2,000 characters, plain text |
| `is_billable` | bool | defaults to the project's "billable by default" |
| `source` | choice | `timer`, `manual`, `timesheet`, `calendar`, `api` — **system-set** by the route |
| `logged_by` | FK User | **system-set**: the caller |

- Unique (`user`, `issue`, `date`) where `source = "timesheet"` — one grid entry per cell (research D5).
- Indexes: (`workspace`, `date`) covering `project`, `user`, `minutes`, `is_billable`, `timesheet` for reports; (`issue`, `-date`, `-created_at`) for the Time tab; (`timesheet`); (`user`, `date`) for the daily cap.
- Rules: project tracking on and work item openable for create/move (FR-004, FR-005); sum of the person's minutes for `date` ≤ 1,440 (FR-008); week not approved (FR-025).
- **Approval state is not a column.** An entry is approved exactly when `timesheet.status == "approved"` (research D2).
- Monetary value is never stored; it is computed from `TimeRate` for entitled viewers.

## Timesheet (week) — `Timesheet` (`timesheets`)

| Field | Type | Notes |
|---|---|---|
| `workspace`, `user` | FK | |
| `week_start` | date | always a Monday |
| `status` | choice | `draft`, `submitted`, `approved` |
| `revision` | positive int, default 0 | incremented by every change to the week's entries or rows; the token an approval must match |
| `approver` | FK User, null | stored routing result; null with `routed_to_admins = true` means workspace admins |
| `routed_to_admins` | bool | |
| `submitted_at` | datetime, null | |
| `approved_by`, `approved_at` | FK User / datetime, null | |
| `rejection_reason` | text | set on reject, cleared on resubmit |

- Unique (`workspace`, `user`, `week_start`) — FR-012, SC-002.
- Check: `approved_by` ≠ `user` (a database-level backstop for FR-021).
- Index (`workspace`, `status`, `approver`) for the approvals queue.

### State transitions

```text
            submit                      approve (approver/admin, not author,
  draft ───────────────▶ submitted ───────────────────────────────▶ approved
    ▲                      │   ▲          revision matches)            │
    │   reject (reason)    │   │                                       │
    └──────────────────────┘   └───────────────────────────────────────┘
                                 reopen (workspace admin, not in a sent export)
```

| Transition | Who | Preconditions | Effects |
|---|---|---|---|
| submit | author | status `draft`; zero hours allowed | derive and store approver; `submitted_at`; activity; notify approver(s) |
| edit while submitted | author (or project admin on behalf) | status `submitted` | write + `revision` + 1; `TimesheetActivity` row |
| approve | stored approver or workspace admin; never the author | status `submitted`; supplied `revision` equals current | status `approved`, `approved_by`, `approved_at`; activity; notify author |
| reject | same as approve | status `submitted`; non-empty reason | status `draft`; reason stored; activity; notify author |
| reopen | workspace admin | status `approved`; no `TimeExport` with `sent_at` contains the week | status `submitted`; clears approval fields; unsent exports containing it → `is_stale`; activity; notify author |

Every transition and every entry write locks the timesheet row first (research D2).

## Timesheet row — `TimesheetRow` (`timesheet_rows`)

`timesheet` FK, `issue` FK, `workspace`, `sort_order`. Unique (`timesheet`, `issue`). Pins a work item to a week so it shows with no hours (FR-013). Created only for a work item that passes reference resolution (FR-014). Stores no copy of the work item's title, state, priority or project; those are joined at read time through the viewer's access (FR-016).

## Timesheet comment — `TimesheetComment` (`timesheet_comments`)

`timesheet` FK, `workspace`, `actor` FK User, `comment` text (plain, ≤ 2,000). Visible to author, stored approver and workspace admins only (FR-030).

## Timesheet activity — `TimesheetActivity` (`timesheet_activities`)

`timesheet` FK, `workspace`, `actor` FK User, `verb` (`submitted`, `approved`, `rejected`, `reopened`, `entry_created`, `entry_updated`, `entry_deleted`, `rerouted`), `entry_id` UUID null, `old_value` / `new_value` text (minutes, date, work-item identifier, billable — never money). Append-only. Same visibility as comments.

## Running timer — `TimeTimer` (`time_timers`)

`workspace`, `user`, `issue` FK, `started_at` datetime, `stopped_at` datetime null. Unique (`workspace`, `user`) — FR-003. Hard-deleted when saved or discarded. A row with `stopped_at` set is a stopped timer waiting for its form to be saved (research D7).

## Calendar feed — `CalendarFeed` (`calendar_feeds`)

| Field | Type | Notes |
|---|---|---|
| `workspace`, `user` | FK | Unique (`workspace`, `user`) — FR-049 |
| `url_encrypted` | text | Fernet-encrypted address; never serialized |
| `host` | varchar | the only part ever shown |
| `last_synced_at` | datetime, null | |
| `last_status` | choice | `ok`, `http_error`, `not_a_calendar`, `too_large`, `timeout`, `too_many_redirects`, `unreachable`, `address_not_allowed` |
| `last_http_status` | small int, null | null for `address_not_allowed` |
| `last_excerpt` | text | ≤ 2,048 bytes, redacted; empty for `address_not_allowed` |
| `failure_count` | small int | consecutive failures; reset on success |
| `paused_at` | datetime, null | set at the 10th consecutive failure |
| `last_manual_sync_at` | datetime, null | "Sync now" limiter |
| `owner_last_seen_at` | datetime, null | drives the 7-day activity rule |

Hard-deleted on disconnect together with unconverted suggestions (FR-057).

## Calendar suggestion — `CalendarSuggestion` (`calendar_suggestions`)

`feed` FK, `workspace`, `user`, `event_uid` varchar, `occurrence_start` datetime, `starts_at`, `ends_at`, `title` varchar (empty for private events), `is_private` bool, `matched_issue` FK Issue null (`SET_NULL`), `converted_entry` FK TimeEntry null (`SET_NULL`), `converted_at` datetime null. Unique (`feed`, `event_uid`, `occurrence_start`) — FR-054. Visible only to `user`.

## Rate — `TimeRate` (`time_rates`)

`workspace`, `user`, `project` FK null, `bill_rate` decimal(12,2) null, `cost_rate` decimal(12,2) null, `currency` char(3) (ISO 4217, upper case), `effective_from` date.

- `project` null → the person's default: `bill_rate` and `cost_rate` required.
- `project` set → bill-rate override: `bill_rate` required, `cost_rate` must be null.
- Unique (`workspace`, `user`, `project`, `effective_from`) (two constraints, for null and non-null `project`).
- Rates ≥ 0. Lookup rule in research E1.
- Readable and writable only through the rate-card endpoints (FR-034).

## Billing-manager designation — `WorkspaceBillingManager` (`workspace_billing_managers`)

`workspace`, `user`, `granted_by` FK User. Unique (`workspace`, `user`). Effective only with an active workspace membership; removed when that membership ends (research B6).

## Workspace time settings — `WorkspaceTimeSetting` (`workspace_time_settings`)

`workspace` one-to-one, `default_approver` FK User null (must be an active non-guest member when set), `rounding_minutes` choice 1 / 5 / 6 / 15 (default 1), `is_calendar_enabled` bool (default true), `calendar_own_network_hosts` array of varchar (≤ 20; `host` or `host:port`; only honoured while the instance permits). Created lazily with defaults.

## Project time settings — `ProjectTimeSetting` (`project_time_settings`)

`project` one-to-one, `workspace`, `client_name` varchar(255) blank, `is_billable_by_default` bool (default true). Created lazily with defaults. `client_name` is returned only by the project-settings endpoint and to viewers entitled to reports of that project.

## Saved report — `SavedTimeReport` (`saved_time_reports`)

`workspace`, `name` varchar(255), `kind` (`utilization_by_person`, `hours_by_project`, `profitability_by_project`, `custom`), `definition` JSON validated against a fixed schema: date range (absolute or relative preset), `group_by` (`project`, `person`, `client`, `week`, `label`), filters (`project_ids`, `user_ids`, `billable`, `approval_status`). `created_by` is the creator. No results are stored on the row (FR-038).

## Export — `TimeExport` (`time_exports`)

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK | |
| `kind` | choice | `billing`, `payout` |
| `format` | choice | `standard`, `xero` (billing only) |
| `period_start` | date | first day of the month |
| `project` / `client_name` | FK null / varchar | billing scope: exactly one is set |
| `user_ids` | array of UUID | payout: optional narrowing |
| `status` | choice | `queued`, `processing`, `completed`, `failed` |
| `files` | JSON | list of `{storage_key, filename, currency, row_count}`; `storage_key` is never serialized |
| `warnings_count` | int | entries skipped for lack of a rate |
| `is_stale` | bool | set when a contained week is reopened before sending |
| `sent_at`, `sent_by` | datetime / FK User, null | permanent once set |

`created_by` / `created_at` record who ran it and when (FR-048).

### `TimeExportWeek` (`time_export_weeks`)

`export` FK, `timesheet` FK, `workspace`. Unique (`export`, `timesheet`). Used to refuse reopening weeks in a sent export and to flag unsent exports as out of date.

## Audit log — `TimeTrackingAuditLog` (`time_tracking_audit_logs`)

`workspace`, `actor` FK User, `action` (`billing_manager_granted`, `billing_manager_revoked`, `rate_created`, `rate_updated`, `rate_deleted`, `workspace_settings_updated`, `export_marked_sent`), `target_user` FK null, `data` JSON. Append-only. Rows whose `action` starts with `rate_` contain amounts and are readable only by billing managers and workspace admins; no row is ever included in work-item or week activity.

## Instance configuration (existing `InstanceConfiguration` table, no schema change)

Added to `apps/api/plane/utils/instance_config_variables/core.py` under a new `TIME_TRACKING` category:

| Key | Default | Meaning |
|---|---|---|
| `ENABLE_TIME_TRACKING` | `"1"` | instance switch (FR-058) |
| `CALENDAR_OWN_NETWORK_ENABLED` | `"0"` | instance admin permits own-network calendar servers (FR-052); ignored on Cloud |
| `CALENDAR_OWN_NETWORK_CIDRS` | `""` | comma-separated permitted address ranges |

## Reused existing data

| Existing | Used for |
|---|---|
| `Project.is_time_tracking_enabled`, `Project.project_lead`, `Project.archived_at` | tracking switch, approver routing, read-only projects |
| `ProjectMember`, `WorkspaceMember`, `Project.guest_view_all_features` | all access decisions |
| `User.user_timezone` | week boundaries, timer date, calendar window |
| `Issue` (incl. estimate fields), `IssueActivity` | Time tab totals; work-item activity with `field="worklog"` |
| `Notification` | in-app notifications with `entity_name="timesheet"` / `"calendar_feed"` |

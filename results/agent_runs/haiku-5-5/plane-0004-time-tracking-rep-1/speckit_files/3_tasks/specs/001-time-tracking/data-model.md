# Phase 1 Data Model: Time Tracking

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md) | **Date**: 2026-12-24

Target: `apps/api/plane/db/models/time_tracking.py`, migration `0126_time_tracking` in the `db` app. All models extend `BaseModel` (UUID primary key, audit fields, soft delete) unless noted. Workspace-scoped rows carry `workspace`. Money columns use `DecimalField(max_digits=12, decimal_places=2)`; currency is ISO 4217 `CharField(max_length=3)`.

## Entity overview

```text
Workspace ─┬─ TimeTrackingSettings (1)            default approver, rounding, suggestions, network hosts
           ├─ TimeBillingManager (n)              member granted the billing-manager role
           ├─ TimeRate (n)                        default or per-project bill/cost rate, effective date
           ├─ SavedTimeReport (n)                 named report definition
           ├─ TimeExport (n) ── M2M ── Timesheet  billing/payout export, covered weeks, sent marker
           └─ CalendarFeed (≤1 per user) ─┬─ CalendarSuggestion (n)
                                          
Project ─── ProjectTimeSettings (0..1)            client name, billable by default
   (existing is_time_tracking_enabled)

User+Workspace ─┬─ Timesheet (1 per ISO week) ─┬─ TimesheetRow (n)   manually added rows
                │                              └─ TimeEntry (n, via week)
                ├─ RunningTimer (≤1 per user)  → Issue
                └─ TimeEntry (n)               → Issue, Project (via Issue)

TimeActivity (n)  → Issue (entry events) or Timesheet (week events)
```

## Models

### TimeTrackingSettings

One row per workspace (`OneToOne` to `Workspace`).

| Field | Type | Rules |
|---|---|---|
| `workspace` | OneToOne → Workspace | unique |
| `default_approver` | FK → User, null | must be an active workspace member when set (validated on save) |
| `rounding_minutes` | SmallInt | choices 1, 5, 6, 15; default 1 (FR-050) |
| `suggestions_enabled` | Boolean | default true (Story 8, acceptance 4) |
| `network_calendar_hosts` | JSON list of strings | lowercase hostnames; admin-only changes (FR-022). Each entry validated as a hostname, no scheme or path |

### ProjectTimeSettings

One row per project, created on demand (`OneToOne` to `Project`).

| Field | Type | Rules |
|---|---|---|
| `project` | OneToOne → Project | unique |
| `client_name` | CharField(255), null | free text (Story 8) |
| `billable_by_default` | Boolean | default false; used as the initial billable flag (Story 1, acceptance 1) |

The switch itself stays on the existing `Project.is_time_tracking_enabled`.

### TimeBillingManager

Grants the billing-manager role (FR-049).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | |
| `workspace_member` | FK → WorkspaceMember | unique together with `workspace` |

Removing the grant is a hard delete of this row. Workspace admins are always billing managers for the purposes of `can_see_rates` (R8).

### TimeEntry

One block of time on a work item (FR-001).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | |
| `issue` | FK → Issue | work item; may be archived or closed (FR-003) |
| `user` | FK → User | the person (author); must be a member of the issue's project when created |
| `timesheet` | FK → Timesheet | the week the entry falls in; created on first entry (FR-008) |
| `entry_date` | DateField | the person's local date (R5) |
| `duration_minutes` | PositiveSmallInteger | check constraint `BETWEEN 1 AND 1440`; stored after rounding (R4) |
| `description` | CharField(2000), blank | FR-001 |
| `is_billable` | Boolean | initial value from `ProjectTimeSettings.billable_by_default` |
| `source` | CharField choices | `timer`, `manual`, `timesheet`, `calendar`, `api` (FR-001) |
| `calendar_suggestion` | FK → CalendarSuggestion, null | set when converted (FR-024) |
| `created_by`, `updated_by` | audit (from `BaseModel`) | |

**Indexes**: `(workspace, entry_date)` for reports (SC-005); `(workspace, user, entry_date)` for timesheets; `(issue)` for the Time tab; `(timesheet)` for approval and lock checks.

**Validation**: duration bounds (FR-001 and edge case), description length, `issue.project` must have `is_time_tracking_enabled` on create (FR-003, acceptance Story 1.5), `user` may only be the requester unless the requester is a project admin (FR-004), and the week must not be approved (FR-005, FR-032). Refusals use the error codes in contracts.

**Derived**: `value`, `cost`, `rate_status` are computed for privileged responses only (R7, R8). Never stored.

### Timesheet

One person's record for one ISO week (FR-008).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | |
| `user` | FK → User | |
| `week_start` | DateField | Monday in the person's timezone (R5) |
| `status` | CharField choices | `draft`, `submitted`, `approved` |
| `approver` | FK → User, null | set on submit (R6); null means "all workspace admins" |
| `submitted_at`, `submitted_by` | DateTime, FK → User, null | |
| `approved_at`, `approved_by` | DateTime, FK → User, null | FR-031 |
| `rejection_reason` | TextField, null | required on reject (FR-029), cleared on submit |
| `locked_by_export` | FK → TimeExport, null | set when an export containing this week is marked sent (FR-033) |
| `last_viewed_at` | DateTime, null | updates when the timesheet is opened (drives calendar sync, FR-017) |

**Constraints**: unique `(workspace, user, week_start)`.

**State machine** (FR-027 to FR-033):

```text
draft ──submit──▶ submitted ──approve──▶ approved
  ▲                 │   │                    │
  └────reject───────┘   │                    │ reopen (admin only, and locked_by_export is null)
  ▲                     │                    ▼
  └─────────────────────┴────────────────── submitted
```

- `submit`: allowed from `draft` or after `reject`; allowed with zero hours (FR-012); sets `approver` (R6), notifies approver (FR-027).
- `approve`: allowed only for the routed approver or a workspace admin; never for the author (self-approval rule). Sets entries to approved implicitly through `status` (FR-031).
- `reject`: requires `rejection_reason`; returns to `draft` (FR-029).
- `reopen`: workspace admin only; refused when `locked_by_export` is set (FR-033, Story 3.11).
- Edits to entries are allowed in `draft` and `submitted` by the author (FR-028) and refused in `approved` (FR-032).

### TimesheetRow

A work item the person added to a week, kept with no hours (FR-011).

| Field | Type | Rules |
|---|---|---|
| `timesheet` | FK → Timesheet | |
| `issue` | FK → Issue | |
| `added_by` | audit | |

**Constraints**: unique `(timesheet, issue)`. Rows for items with entries that week are derived on read (FR-009), so they are not stored. Removing a stored row with entries is refused (the entries stay visible through derivation).

### RunningTimer

The single timer a person may have running (FR-002).

| Field | Type | Rules |
|---|---|---|
| `user` | OneToOne → User | unique across workspaces |
| `workspace` | FK → Workspace | |
| `issue` | FK → Issue | |
| `started_at` | DateTime | UTC |
| `description` | CharField(2000), blank | |
| `is_billable` | Boolean | |

Lifecycle: created on start, deleted on stop (converted to a `TimeEntry`, source `timer`). Auto-stopped at 24 hours (research R13). Deleting a timer without saving is not offered.

### CalendarFeed

A person's ICS address in a workspace (FR-016). At most one per `(user, workspace)`.

| Field | Type | Rules |
|---|---|---|
| `workspace`, `user` | FK | unique together |
| `encrypted_url` | TextField | Fernet via `encrypt_data` (R12) |
| `host` | CharField(255) | the only address part ever returned |
| `last_success_at` | DateTime, null | shown in panel (FR-020) |
| `last_attempt_at` | DateTime, null | shown in panel |
| `last_error_status` | CharField(100), null | HTTP status or error class name |
| `last_error_excerpt` | TextField(2048), null | first 2 KB of the response (FR-020) |
| `consecutive_failures` | PositiveSmallInteger | reset on success; pause at 10 (FR-023) |
| `is_paused` | Boolean | true after 10 failures; the person is notified |
| `next_sync_allowed_at` | DateTime, null | Sync now at most once per minute (FR-017) |
| `last_timesheet_view_at` | DateTime, null | scheduled reads only while within 7 days (FR-017) |

Disconnect (FR-023) deletes the row, and deletes its unconverted suggestions. The `encrypted_url` is destroyed with the row.

### CalendarSuggestion

A timed event from a feed (FR-018, FR-019, FR-024).

| Field | Type | Rules |
|---|---|---|
| `feed` | FK → CalendarFeed | cascades on delete |
| `workspace`, `user` | FK | denormalised for filtering |
| `external_key` | CharField(512) | event UID plus recurrence-id plus start, for de-duplication |
| `title` | CharField(512) | event title (the person's own data) |
| `starts_at`, `ends_at` | DateTime | UTC; events spanning midnight are split into one suggestion per day in the visible week |
| `duration_minutes` | PositiveSmallInteger | after rounding preview; final rounding on convert (R4) |
| `suggested_issue` | FK → Issue, null | from identifier in title or description (FR-019); null means "pick one" |
| `status` | CharField choices | `pending`, `converted` |
| `converted_entry` | FK → TimeEntry, null | set on convert |

**Constraints**: unique `(feed, external_key)`. Suggestions are created only for timed events, not all-day, not `TRANSP:TRANSPARENT` (FR-018). Rows are kept for the visible week and the previous week, then pruned by the sync task.

### TimeRate

Default and per-project rates (FR-035).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | |
| `user` | FK → WorkspaceMember | the person the rate belongs to |
| `project` | FK → Project, null | null means default rate; set means override (FR-035) |
| `bill_rate` | Decimal(12,2) | ≥ 0 |
| `cost_rate` | Decimal(12,2), null | default rows only; ignored for overrides |
| `currency` | CharField(3) | ISO 4217; entries are never converted (spec Assumption on currencies) |
| `effective_from` | DateField | the rate applies to entries on or after this date (R7) |

**Constraints**: unique `(workspace, user, project, effective_from)`. Resolution is in R7. Visible only to `can_see_rates` (R8). "No rate" is represented as a null value in privileged responses, never zero (FR-038).

### SavedTimeReport

Named report definition (FR-042).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | |
| `name` | CharField(255) | |
| `definition` | JSON | `{range: {from, to}, group_by, filters: {projects, people, billable, approval_status, clients, labels}, columns}`; validated by `reports.py` |
| `kind` | CharField choices | `custom`, `utilization`, `hours_by_project`, `profitability` (built-in kinds are created by seed, not by users) |

Visibility: every workspace member can list and open it. Figures are computed per viewer (FR-042, FR-039, FR-041, R9). The stored definition never includes figures.

### TimeExport

A billing or payout export run (FR-044 to FR-047).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | |
| `kind` | CharField choices | `billing_csv`, `billing_xero_csv`, `payout_csv` |
| `scope` | JSON | `{client or project ids, month (YYYY-MM), currency?}` |
| `run_by` | FK → User | FR-047 |
| `run_at` | DateTime | FR-047 |
| `exporter_history` | FK → ExporterHistory, null | the file, storage and expiry (R14) |
| `timesheets` | M2M → Timesheet | covered weeks; these are the weeks that lock when marked sent |
| `totals_snapshot` | JSON | totals and rates at run time (R14, edge case) |
| `marked_sent_at` | DateTime, null | FR-047 |
| `marked_sent_by` | FK → User, null | FR-047 |

**Rules**: includes approved entries only (FR-044). Restricted to billing managers and workspace admins (FR-048). Marking sent sets `locked_by_export` on every covered `Timesheet`, which blocks reopen (FR-033).

### TimeActivity

Activity record for entries and weeks (FR-053).

| Field | Type | Rules |
|---|---|---|
| `workspace` | FK → Workspace | |
| `project` | FK → Project, null | |
| `issue` | FK → Issue, null | set for entry events |
| `timesheet` | FK → Timesheet, null | set for week events |
| `actor` | FK → User, null | |
| `verb` | CharField(40) | created, updated, deleted, submitted, approved, rejected, reopened, commented, exported, marked_sent, reconnected, paused, timer_auto_stopped |
| `field`, `old_value`, `new_value` | Text, null | JSON-encoded values for changed fields |
| `comment` | TextField, blank | for rejection and comments |
| `created_at` | DateTime | |

Visible to anyone who can see the work item (entry events) or the week (week events, for the author, the approver and workspace admins). `old_value` and `new_value` never contain rates or amounts.

## Relationships and deletion

- Deleting a work item: refused when it has entries in an approved week (FR-032, R16). Otherwise its entries are soft-deleted with it.
- Deleting a user from a workspace: entries remain for history (edge case "guest removed"), the timesheet stays with `approver` re-routed when next viewed (spec Assumption on approver departure).
- Deleting a project: entries stay in reports as history when the project is archived. Hard deletion follows existing project deletion rules.
- `TimeRate` rows are never deleted when a person leaves; they are kept for historical valuation (exports regenerate from approved data).

## Indexes and constraints summary

| Table | Index or constraint | Reason |
|---|---|---|
| `time_entry` | `(workspace_id, entry_date)` | SC-005 reports |
| `time_entry` | `(workspace_id, user_id, entry_date)` | timesheet grid |
| `time_entry` | `(issue_id)` | Time tab |
| `time_entry` | `(timesheet_id)` | lock checks, approval totals |
| `time_entry` | check `duration_minutes BETWEEN 1 AND 1440` | FR-001 |
| `timesheet` | unique `(workspace_id, user_id, week_start)` | FR-008 |
| `timesheet_row` | unique `(timesheet_id, issue_id)` | FR-011 |
| `running_timer` | unique `user_id` | FR-002 |
| `calendar_feed` | unique `(workspace_id, user_id)` | FR-016 |
| `calendar_suggestion` | unique `(feed_id, external_key)` | de-duplication |
| `time_rate` | unique `(workspace_id, user_id, project_id, effective_from)` | FR-035 |
| `time_billing_manager` | unique `(workspace_id, workspace_member_id)` | FR-049 |
| `time_activity` | `(workspace_id, created_at)`, `(issue_id)`, `(timesheet_id)` | activity lists |

## Migration notes

- One migration, generated by `uv run python manage.py makemigrations db -n time_tracking`, from `apps/api`. Commit `apps/api/migrations_lockfile.txt` with it. Never edit the lockfile by hand (`AGENTS.md`).
- No data migration. Existing `Project.is_time_tracking_enabled` values are kept as they are (spec Assumptions).
- Self-managed upgrades need no manual step beyond running migrations (spec Assumptions).

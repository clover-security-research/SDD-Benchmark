# Data Model: Time Tracking

All models extend `BaseModel` (UUID pk, audit fields, soft delete) and carry `workspace` FK. Table names `time_*`/`timesheet*`.

## Changes to existing models
| Model | Field | Notes |
|---|---|---|
| Project | `client_name` (Char 255, blank), `is_billable_by_default` (Bool, default False) | `is_time_tracking_enabled` already exists |
| WorkspaceMember | `is_billing_manager` (Bool, default False) | privileged with role Admin (20) |

## TimeEntry (`time_entries`)
- `workspace`, `project` (denormalised), `issue` FK; `user` FK; `date` (Date); `week_start` (Date, Monday in user tz at date-set)
- `minutes` (int, CHECK 1..1440); `description` (Text ≤ 2000, CHECK via validator); `is_billable` (bool)
- `source` ∈ timer|manual|timesheet|calendar|api
- `timesheet` FK (always set; created on demand)
- `approval_status` mirrors timesheet (draft|submitted|approved) — kept in sync inside the locked approve/reopen transaction
- Snapshot (set at approval, null before): `bill_rate_snapshot`, `cost_rate_snapshot`, `currency_snapshot` — privileged-only serialization
- `over_day_limit_flag` computed (>24h per user/day), not stored
- Unique: `(user, issue, date)` WHERE `source='timesheet'` AND deleted_at IS NULL
- Indexes: `(workspace,date)`, `(workspace,project,date)`, `(workspace,user,date)`, `(timesheet)`, `(issue)`

## RunningTimer (`running_timers`)
`workspace`, `user`, `issue`, `started_at`; unique `(workspace,user)`.

## Timesheet (`timesheets`)
- `workspace`, `user`, `week_start`; unique `(workspace,user,week_start)`
- `status` draft|submitted|approved; `approver` FK null (null = any other admin); `approver_is_self` bool
- `submitted_at`, `approved_by`, `approved_at`, `rejection_reason`, `rejected_by`, `rejected_at`
- `revision` int (bumped on any entry/row change)
- `last_opened_at` per user (drives calendar sync eligibility; stored on CalendarFeed owner too)
- Transitions: draft→submitted (submit; routing stored) · submitted→draft (reject, reason required) · submitted→approved (approve, revision must match) · approved→submitted (admin reopen, blocked if in sent export) · edits allowed in draft/submitted only.

## TimesheetRow (`timesheet_rows`)
`timesheet`, `issue`; unique `(timesheet, issue)`. Deleting requires zero entries for that issue in the week.

## TimesheetActivity (`timesheet_activities`)
`timesheet`, `actor`, `verb` (submit|approve|reject|reopen|entry_created|entry_updated|entry_deleted|self_approved), `old_value`/`new_value` (JSON, hours/ids only — never rates), `comment`.

## Rate (`time_rates`)
`workspace`, `user`, `project` (null = default), `bill_rate` (Decimal 12,2, null for cost-only rows ok), `cost_rate` (Decimal 12,2, null), `currency` (3-char), `effective_from` (Date). Unique `(workspace,user,project,effective_from)`. Privileged-only.

## WorkspaceTimeSettings (`workspace_time_settings`)
`workspace` (1:1), `default_approver` FK null, `rounding_minutes` ∈ {1,5,6,15} default 1, `calendar_enabled` bool, `network_calendar_hosts` (JSON list of hostnames; admin-only).

## CalendarFeed (`calendar_feeds`)
`workspace`, `user` (unique pair), `url_encrypted` (Text), `host` (Char), `status` (ok|error|paused), `last_synced_at`, `last_attempt_at`, `consecutive_failures` int, `last_error_status` int null, `last_error_excerpt` (≤ 2048 bytes, only set for validated destinations), `last_error_reason` (generic text).

## CalendarSuggestion (`calendar_suggestions`)
`feed`, `user`, `event_uid`, `occurrence_start`, `starts_at`, `ends_at`, `title`, `description_excerpt`, `suggested_issue` FK null; unique `(feed,event_uid,occurrence_start)`. Owner-only visibility. Deleted on feed disconnect or when converted.

## SavedReport (`time_saved_reports`)
`workspace`, `name`, `definition` JSON (range, group_by, filters, built-in key), `created_by`. Visible to all members; results always computed for the viewer's scope.

## TimeExport (`time_exports`) and TimeExportTimesheet
`workspace`, `kind` billing|payout, `period` (month), `scope` JSON (client/project or contractor set), `format` csv|xero, `status`, `files` (asset refs, one per currency), `created_by`, `sent_at`, `sent_by`. Link table `(export, timesheet)` used for the reopen guard.

## Validation summary
Duration 1–1,440; description ≤ 2,000; rounding min one increment; entries only on projects with tracking on (`time_tracking_disabled`); user = request user unless project admin acting for a project member; no write when timesheet approved; max 24h/day flagged not blocked.

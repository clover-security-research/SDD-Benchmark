# Data Model: Time Tracking

All models extend `BaseModel` (UUID pk, audit fields, soft delete). New file: `apps/api/plane/db/models/time_tracking.py`. Money is `Decimal(12,2)`; durations are integer minutes.

## Changes to existing models

| Model | Field | Notes |
|---|---|---|
| `WorkspaceMember` | `is_billing_manager` bool, default false | Set only by workspace admins (FR-040) |
| `Workspace` | `time_tracking_enabled` bool (true); `time_default_approver` FK User null (SET_NULL); `time_rounding_minutes` smallint (1) choices 1/5/6/15; `calendar_suggestions_enabled` bool (true); `calendar_network_servers` JSON list of strings | Hostnames or CIDRs; sanitised on save (R8) |
| `Project` | `client_name` char(255) blank; `is_billable_by_default` bool (true) | `is_time_tracking_enabled` already exists |

## New models

### TimeEntry (`time_entries`)
`workspace` FK, `project` FK (copied from issue at creation; never changes, so approved entries keep original project), `issue` FK (PROTECT-style guard: deletion refused when approved entries exist), `user` FK, `timesheet` FK, `date` date, `minutes` int, `description` text(≤2000), `is_billable` bool, `source` enum(timer, manual, timesheet, calendar, api), `approval_status` enum(open, submitted, approved) mirrored from timesheet, `calendar_suggestion` FK null.
- Checks: `1 ≤ minutes ≤ 1440`.
- Unique (partial, `deleted_at IS NULL`): `(user, issue, date)` where `source='timesheet'` — the single timesheet-source entry per cell (FR-013).
- Indexes: `(workspace, date, project)`, `(workspace, user, date)`, `(timesheet)`, `(issue)`.
- Rules: date ≤ today+1 (user tz); immutable when `timesheet.status == approved`; `user` change only via admin-on-behalf creation, never edit.

### Timesheet (`timesheets`)
`workspace`, `user`, `week_start` date (Monday in user tz at creation), `status` enum(draft, submitted, approved), `approver` FK null, `content_version` int (default 0, bumped on every entry/row write), `submitted_at`, `approved_at`, `approved_by` FK, `self_approved` bool, `rejection_reason` text, `rejected_at`, `last_opened_at`.
- Unique: `(workspace, user, week_start)` where not deleted.
- State machine: `draft → submitted` (submit; routes approver) · `submitted → draft` (reject, reason required) · `submitted → approved` (approve with matching `content_version`) · `approved → submitted` (reopen, admin only, none of its entries in a sent export). Author edits allowed in draft and submitted.

### TimesheetRow (`timesheet_rows`)
`timesheet` FK, `issue` FK, `sort_order` float. Unique `(timesheet, issue)`. Rows auto-exist for every issue with entries that week.

### TimesheetActivity (`timesheet_activities`)
`timesheet` FK, `actor` FK, `verb` enum(submitted, approved, rejected, reopened, edited, commented, rerouted, self_approved), `comment` text, `payload` JSON (minutes/date/issue only; never rates), `created_at`.

### RunningTimer (`running_timers`)
`user` FK (unique), `workspace` FK, `issue` FK, `started_at` timestamptz.

### CalendarFeed (`calendar_feeds`)
`workspace`, `user` (unique together), `url_encrypted` text, `host` char, `last_synced_at`, `last_status` char (HTTP code or error name), `last_response_excerpt` text(≤2048, null for blocked destinations), `consecutive_failures` int, `paused_at` null.

### CalendarSuggestion (`calendar_suggestions`)
`feed` FK, `user`, `event_uid`, `occurrence_start`, `occurrence_end`, `title`, `description_excerpt`, `issue` FK null, `entry` FK null (set on conversion), `dismissed_at` null. Unique `(feed, event_uid, occurrence_start)`. Deleted on disconnect when `entry` is null.

### MemberRate (`member_rates`)
`workspace`, `member` FK User, `project` FK null, `bill_rate` dec null, `cost_rate` dec null (cost only when project is null), `currency` char(3), `effective_from` date, `created_by`. Checks: rates ≥ 0. Unique `(workspace, member, project, effective_from)`. Audit via `MemberRateAudit`-style history rows (`actor`, `before`, `after`, `at`) — visible to privileged users only.

### TimeReport (`time_reports`)
`workspace`, `name`, `definition` JSON `{range, group_by, filters}`, `created_by`. Validated against a schema (range ≤ 2 yr, group_by ∈ project/person/client/week/label).

### TimeExport (`time_exports`)
`workspace`, `kind` enum(billing, payout), `format` enum(csv, xero), `scope` JSON (client_name / project ids / person ids), `period` month, `status` enum(queued, running, done, failed), `created_by`, `sent_at`, `sent_by`.

### TimeExportFile / TimeExportLine
- `TimeExportFile`: `export` FK, `currency`, `asset` FK (existing FileAsset) or storage key, `row_count`.
- `TimeExportLine`: `export` FK, `entry` FK, `week` FK, `bill_rate`/`cost_rate`, `amount`, `currency` (snapshot at generation). Unique `(export, entry)`; index on `entry` for the reopen check and month-uniqueness rule.

## Relationships

Workspace 1—* Timesheet 1—* TimeEntry *—1 Issue; Timesheet 1—* TimesheetRow; User 1—1 RunningTimer; User 1—0..1 CalendarFeed (per workspace) 1—* CalendarSuggestion 0..1—1 TimeEntry; TimeExport 1—* TimeExportLine *—1 TimeEntry.

## Migrations

Created with `makemigrations db -n time_tracking_fields` (columns on existing models, all defaulted) then `-n time_tracking_models`; instance config needs none (JSON config). `migrations_lockfile.txt` regenerated by the command only.

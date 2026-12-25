# Data Model: Time Tracking

All models extend `BaseModel` (uuid pk, audit fields, soft delete where the sibling models use it) and carry `workspace` FK. Unprivileged serializers never include `bill_rate`, `cost_rate`, `value`, `amount`, `cost`, `margin`.

## Modified models
- **Project**: `+ client_name` (char 255, blank), `+ billable_by_default` (bool, default false). Existing `is_time_tracking_enabled` unchanged.
- **WorkspaceMember**: `+ is_billing_manager` (bool, default false); only workspace admins may change it.
- **WorkspaceTimeSettings** (new, 1:1 workspace): `default_approver` FK User null, `rounding_minutes` ∈ {1,5,6,15} default 1, `calendar_suggestions_enabled` bool, `network_calendar_hosts` JSON list of hostnames/CIDRs. Week start fixed Monday.

## Entities
| Model | Key fields | Constraints / indexes |
|---|---|---|
| **TimeEntry** | workspace, project (denormalized from issue, updated when issue moves), issue FK, user FK, `date`, `duration_minutes` (1–1440), `description` (≤2000), `is_billable`, `source` (timer/manual/timesheet/calendar/api), timesheet FK, `approval_status` mirror | CHECK duration 1..1440; idx `(workspace, date)`, `(workspace, project, date)`, `(user, date)`, `(issue)`, `(timesheet)` |
| **Timesheet** | workspace, user, `week_start` (Monday date), `status` draft/submitted/approved, `approver` FK null, `submitted_at`, `approved_by`, `approved_at`, `reject_reason`, `submitted_snapshot_version` | UNIQUE `(workspace, user, week_start)`; CHECK week_start is Monday (app-level) |
| **TimesheetRow** | timesheet, issue | UNIQUE `(timesheet, issue)` |
| **RunningTimer** | workspace, user, issue, `started_at`, `started_local_date`, `version` | UNIQUE `(workspace, user)` |
| **CalendarFeed** | workspace, user, `url_encrypted`, `host`, `last_synced_at`, `last_status`, `last_error_excerpt` (≤2 KB, nullable), `failure_count`, `is_paused`, `last_opened_at` | UNIQUE `(workspace, user)` |
| **CalendarSuggestion** | feed, user, `event_uid`, `recurrence_start`, title, description, `starts_at`, `ends_at`, issue FK null, `entry` FK null | UNIQUE `(feed, event_uid, recurrence_start)`; owner-only reads |
| **MemberRate** | workspace, user, project FK null (override), `bill_rate`, `cost_rate`, `currency`, `effective_from` | UNIQUE `(workspace, user, project, effective_from)`; resolution = latest `effective_from ≤ entry.date`, project override for bill rate only |
| **TimesheetActivity** | timesheet, actor, verb (submitted/approved/rejected/reopened/entry_edited), payload JSON (no rate data) | idx `(timesheet, created_at)` |
| **SavedTimeReport** | workspace, name, `definition` JSON (range, group_by, filters), creator | edit: creator or workspace admin |
| **TimeExport** | workspace, kind (billing/payout), period (month), scope (client/project/persons), `ran_by`, `file` (asset FK), `currency`, `sent_at`, `sent_by` | idx `(workspace, kind, period)`; entries covered are recorded via M2M `TimeExportWeek` → blocks reopen when `sent_at` set |

## State transitions
```
Timesheet: draft --submit--> submitted --approve--> approved
           submitted --reject(reason)--> draft
           approved --reopen (workspace admin; blocked if in sent export)--> submitted
```
- Entries inherit `approval_status` from the week. In `approved`, all writes to the week (any source) are refused under the week row lock.
- Moving an entry's date re-evaluates membership; both source and target weeks must be non-approved.
- Issue deletion is refused when any approved entry exists.

## Validation rules (from spec)
- Duration parse (`1h 30m`, `1.5`, `90m`) → minutes → round up per workspace setting → clamp rule 1..1440.
- Date ≤ end of current week (user timezone); project must have time tracking on; entry user = caller unless project admin.
- Work-item ref resolver returns one identical not-found outcome for inaccessible/foreign/missing.

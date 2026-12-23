# Time Tracking API Contract

All requests use the existing Plane authenticated API conventions, JSON request/response bodies, workspace slug scoping, and UUID resource identifiers. Browser workflows use `/api/workspaces/{slug}/...`. Authorized integration/import calls use the equivalent narrowly scoped `/api/v1/workspaces/{slug}/...` routes and existing API-token authentication. Exact pagination envelope and error shape follow the surrounding API serializers.

## Shared behavior

- Workspace and project membership are checked on every request; a caller cannot select a different user's identity unless they are a project admin changing an entry within that project.
- Project tracking must be enabled to create a row or entry. Archived or closed work items remain eligible.
- Submitted weeks remain editable by their owner and eligible project admins. Approved weeks are immutable except through workspace-admin reopen.
- Rate, cost, margin, rate-derived amounts, and full calendar feed URLs are never returned to unauthorized callers. Report and export requests are permission-filtered server-side.
- Invalid durations, descriptions, dates, or unsupported report dimensions return a validation error. Unauthorized or inaccessible references return a permission-safe not-found/forbidden response. Approval locks, already-converted events, duplicate active timers, and sent-export locks return a conflict response with a clear explanation.

## Work-item time and timer

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET /api/workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/time-entries/` | List newest-first entries and work-item totals; include billable value only for billing managers/admins | Anyone allowed to view the work item |
| `POST /api/workspaces/{slug}/time-entries/` | Create a manual, timesheet, calendar, or authorized integration entry | Self; project admin may specify a project member |
| `PATCH /api/workspaces/{slug}/time-entries/{entry_id}/` | Change date, duration, description, or billable state | Entry owner or project admin, subject to week lock |
| `DELETE /api/workspaces/{slug}/time-entries/{entry_id}/` | Remove an unlocked entry | Entry owner or project admin, subject to week lock |
| `POST /api/workspaces/{slug}/time/timer/start/` | Start timer; atomically stop/save prior active timer before creating this one | Self only |
| `POST /api/workspaces/{slug}/time/timer/stop/` | Stop active timer and return its duration for review/save | Self only |
| `GET /api/workspaces/{slug}/time/timer/` | Read active timer across browser/device sessions | Self only |

Entry create accepts `issue_id`, `work_date`, duration (minutes or accepted duration text), optional description, `billable`, and source-specific reference. The server resolves person, project, workspace, row, default billable state, rounding, and applicable rate. Duration must resolve to 1–1440 minutes after rounding; description is at most 2,000 characters. Timer stop supports editing the elapsed duration, description, and billable flag before saving.

## Timesheets and review

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET /api/workspaces/{slug}/time/timesheets/me/{week_start}/` | Get or create the caller's week, rows, entries, day totals, and resolved approver preview | Self |
| `POST /api/workspaces/{slug}/time/timesheets/me/{week_start}/rows/` | Add a recent, identifier-, UUID-, or link-resolved work item | Self; item must be visible and tracking-enabled |
| `DELETE /api/workspaces/{slug}/time/timesheets/me/{week_start}/rows/{row_id}/` | Remove an unused row | Self; no entries and week not approved |
| `POST /api/workspaces/{slug}/time/timesheets/me/{week_start}/submit/` | Submit draft week, including empty week | Owner; server stores routed approver/fallback and notifies |
| `GET /api/workspaces/{slug}/time/timesheets/approvals/` | List weeks routed to caller and weeks manageable as workspace admin | Assigned approver/workspace admin |
| `POST /api/workspaces/{slug}/time/timesheets/{timesheet_id}/comments/` | Add review comment | Assigned approver/workspace admin |
| `POST /api/workspaces/{slug}/time/timesheets/{timesheet_id}/approve/` | Approve one or a supplied set of submitted weeks | Assigned approver/workspace admin |
| `POST /api/workspaces/{slug}/time/timesheets/{timesheet_id}/reject/` | Reject with required reason; returns to draft | Assigned approver/workspace admin |
| `POST /api/workspaces/{slug}/time/timesheets/{timesheet_id}/reopen/` | Reopen approved week to submitted | Workspace admin; conflict if linked to sent export |

Approval detail groups entries by project and reports owner, hours, billable hours, and activity. Cost/margin fields appear only for billing managers/admins. Submission chooses the project with the most logged minutes, tie-breaking by most recent entry; if there are no entries or that project has no lead, use the workspace default approver, then all admins. Return the selected route before confirmation and persist it at submission.

## Settings and calendar

| Method and path | Purpose | Authorization |
|---|---|---|
| `PATCH /api/workspaces/{slug}/time/settings/` | Set default approver, calendar switch, and rounding | Workspace admin |
| `PUT/DELETE /api/workspaces/{slug}/time/billing-managers/{user_id}/` | Grant/revoke billing manager | Workspace admin |
| `GET/POST /api/workspaces/{slug}/time/calendar-feed/` | Read status or connect/replace the caller's read-only feed URL | Self; workspace calendar feature enabled |
| `POST /api/workspaces/{slug}/time/calendar-feed/sync/` | Request a throttled manual sync | Feed owner |
| `DELETE /api/workspaces/{slug}/time/calendar-feed/` | Disconnect; remove secret and unconverted suggestions | Feed owner |
| `GET /api/workspaces/{slug}/time/calendar-suggestions/` | List eligible event occurrences and matched work items | Feed owner |
| `POST /api/workspaces/{slug}/time/calendar-suggestions/{suggestion_id}/convert/` | Convert a suggestion once into an entry | Feed owner; accessible item in enabled project |
| `PUT/DELETE /api/workspaces/{slug}/time/calendar-hosts/{host_id}/` | Authorize/revoke calendar server hostname | Workspace admin |

Feed responses include host, status, last/next sync, and at most 2 KB of sanitized failure excerpt. They never include URL path, query, credentials, or ciphertext. Sync is limited to once per minute manually and polls eligible feeds every 15 minutes. The server applies destination allowlisting and bounded network requests before fetching.

## Rates, reports, and exports

| Method and path | Purpose | Authorization |
|---|---|---|
| `GET/POST /api/workspaces/{slug}/time/rates/` | List or add person rates/project bill-rate overrides | Billing manager/workspace admin |
| `PATCH/DELETE /api/workspaces/{slug}/time/rates/{rate_id}/` | Maintain effective-dated rate row | Billing manager/workspace admin |
| `GET /api/workspaces/{slug}/time/reports/{report_type}/` | Run utilization, project-hours, profitability, or custom report with date/group/filter parameters | Workspace member/guest: accessible projects only; finance columns require billing access |
| `GET/POST /api/workspaces/{slug}/time/saved-reports/` | List or save a validated report definition | Workspace member/guest; results remain viewer-scoped |
| `GET/PATCH/DELETE /api/workspaces/{slug}/time/saved-reports/{report_id}/` | Read, update, or remove saved definition | Workspace member; creator or workspace admin may mutate |
| `POST /api/workspaces/{slug}/time/exports/` | Queue monthly billing or payout CSV/Xero CSV generation | Billing manager/workspace admin |
| `GET /api/workspaces/{slug}/time/exports/{export_id}/` | Read job state and download authorized artifact | Requester, billing manager, or workspace admin |
| `POST /api/workspaces/{slug}/time/exports/{export_id}/sent/` | Mark generated export sent and lock included weeks | Billing manager/workspace admin |

Report dimensions are project, person, client, week, and label; filters are project, person, billable, and approval status. Supported metrics include hours, billable hours, approved hours, and permitted billable value; financial roles may also see cost and margin. Exports include approved entries only, split totals/files by currency, persist line snapshots, and identify every included week for reopen checks.

## Integration/import contract

The `/api/v1/` time-entry create/read endpoints accept the same identifiers and entry validation as browser calls. Integration credentials must have the appropriate workspace/project scope. Resolve issue references by UUID, project identifier, or canonical work-item link through one shared resolver; never trust a supplied user, project, duration, billable default, or rate without membership and server validation. Create audit/activity events with the integration actor/source.

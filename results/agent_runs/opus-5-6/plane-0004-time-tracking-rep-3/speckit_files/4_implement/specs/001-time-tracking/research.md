# Phase 0 Research: Time Tracking

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Every decision below was checked against this checkout; file references are the evidence. Nobody was available for questions, so choices marked **(confirm)** are reasonable defaults that the PM or engineering lead should look at before the affected area is built.

## A. What the repository already gives us, and where it falls short

| # | Finding | Evidence | Consequence |
|---|---|---|---|
| A1 | Only `Project.is_time_tracking_enabled`, some i18n keys, an empty-state illustration and an unused `WORKLOG` activity type exist. No worklog model, endpoint, toggle or panel. | `plane/db/models/project.py`, `packages/types/src/issues/activity/base.ts` | Everything else is new. |
| A2 | "Can open a work item" = active project membership, plus the creator rule for guests when `guest_view_all_features` is off. Workspace admins who are not project members **cannot** open it. | `IssueViewSet.retrieve`, `IssueDetailIdentifierEndpoint`, `issue_hidden_from_guest`, `_visible_issues_q` (`app/views/workspace/user.py`) | One resolver reproduces exactly this rule (D1). |
| A3 | There are **seven** work-item and project deletion routes: app single, app bulk, app intake, public single, public intake, and project delete in the app and public APIs. | `app/views/issue/base.py`, `app/views/intake/base.py`, `api/views/issue.py`, `api/views/intake.py`, `app/views/project/base.py`, `api/views/project.py` | The approved-time guard goes on all of them (D6). |
| A4 | `SoftDeleteModel.delete()` queues a task that soft-deletes everything reachable by CASCADE, **including sub-work-items** (`Issue.parent`), later and without checks. | `plane/db/mixins.py`, `bgtasks/deletion_task.py` | Deleting a parent can destroy a child's approved time. The guard covers descendants (D6). |
| A5 | `BulkDeleteIssuesEndpoint` uses a queryset update, which does not cascade. | `app/views/issue/base.py:775` | Bulk delete must remove the worklogs itself. |
| A6 | A removed workspace member keeps their row (`is_active=False`); accepting a workspace **or project** invite re-activates the same row. | `app/views/workspace/invite.py`, `app/views/project/invite.py:259` | A billing-manager flag would silently come back. It must be cleared on leaving (D4). |
| A7 | Members can leave by three routes: admin removal, leaving, account deactivation (the last by `bulk_update`, so no `save()` or signal). | `app/views/workspace/member.py`, `app/views/user/base.py:320` | An explicit helper is called at each; a model signal would miss one. |
| A8 | SSRF-safe fetching exists: DNS resolution, IP pinning, per-hop redirect checks, body cap. But an allow-listed IP or host **skips every check, including loopback and metadata**. | `utils/url_security.py`, `utils/ip_address.py` | Reuse it with an added absolute deny list (D9). `WEBHOOK_ALLOWED_*` must not be reused for calendars. |
| A9 | `is_blocked_ip` does not block Azure's metadata/wire-server address `168.63.129.16`, which is in public address space. | `utils/ip_address.py` | Named in the absolute deny list. |
| A10 | Issue exports are uploaded to the shared bucket and emailed as 7-day presigned links. `manage.py update_bucket` makes **every object then in the bucket public**. | `bgtasks/export_task.py`, `db/management/commands/update_bucket.py:102` | Finance exports do not go in the bucket (D12). |
| A11 | `sanitize_csv_value` protects against formulas, checking only the first character. | `utils/csv_utils.py` | Reuse, extended to look past leading whitespace. |
| A12 | The notifications list shows only `entity_name="issue"`, but the unread badge counts everything. | `app/views/notification/base.py` | A timesheet notification would raise the badge without appearing. The list must be widened too. |
| A13 | Project serializers use `fields="__all__"`, and public projects are listed to non-members. | `app/serializers/project.py`, `api/serializers/project.py` | A new `client_name` column would leak to people outside the project (D16). |
| A14 | `cache_response(user=False)` shares responses between users; read replicas can lag. | `utils/cache.py`, `utils/core/mixins/view.py` | Neither is used on time endpoints, because access must be current. |
| A15 | The server accepts only `categories` and `points` estimates. The web types know `time`, valued in minutes. | `db/models/estimate.py`, `apps/web/components/estimates` | See D17. |
| A16 | `log_exception` records `str(e)`; `requests` errors contain the URL. | `utils/exception_logger.py` | The calendar task never passes a fetch exception to it (D9). |
| A17 | `encrypt_data` returns `""` when it fails. | `license/utils/encryption.py` | Saving a calendar address must fail if the result is empty. |
| A18 | There is no route that moves a work item to another project. | `app/urls/issue.py`, `api/urls/work_item.py` | FR-036's "move" half has nothing to attach to today; the guard is written so that such a route can call it. |
| A19 | `apps/web` and `packages/utils` have no test runner; `packages/services`, `blocks` and `editor` use vitest. | `package.json` files | See D19. |

## B. Decisions

### D1. One access resolver for every reference to a work item

- **Decision**: `plane/utils/time_tracking/access.py` has a single `resolve_work_item(user, workspace, reference)`. It accepts a UUID, `KEY-123` or a Plane link, and returns the work item or raises one `WorkItemNotFound`. It applies A2 plus: workspace membership active, workspace matches, project not deleted. A queryset form (`openable_issues(user, workspace)`) uses the same predicate for search, lists and redaction. All new endpoints, the CSV import, the calendar matcher and the public API use only these.
- **Rationale**: FR-002/FR-003 fail as soon as one route has its own query. Links are parsed for path and workspace slug only and never requested.
- **Response**: every failure is `404 work_item_not_found`, with an identical body. Existing issue detail returns 403 for a restricted guest and 404 for a missing item, which tells the two apart. Story 1 scenario 6 asks for "the same refusal as opening"; FR-003 asks for no distinction. FR-003 wins for time endpoints, and the UI shows the same not-available state as the work-item page. Existing endpoints are not changed. **(confirm)**
- **Alternatives**: `@allow_permission` per view (answers 403 from the URL project before the item is considered, so it distinguishes cases); copying the predicate into each view (this repository's test names show how often that has gone wrong).

### D2. Approval state lives on the timesheet only

- **Decision**: a worklog has a required FK to its timesheet and no status column. "Approved" is `timesheet.status`.
- **Rationale**: FR-031 requires that week and entries can never disagree. With one stored fact they cannot.
- **Alternatives**: a status copied to each entry (faster filters, but needs a bulk update that can race).

### D3. All writes go through one service, with a fixed lock order

- **Decision**: `plane/utils/time_tracking/entries.py` and `timesheets.py` are the only code that writes worklogs and timesheets. Protocol, lock order and `content_version` are specified in [contracts/access-and-locking.md](./contracts/access-and-locking.md).
- **Rationale**: approval, entry edits, reopening, export marking and deletion all compete for the same week. A row lock on the timesheet serialises them; `content_version`, checked under that lock, is what makes "approve exactly what was shown" (FR-030) true.
- **Alternatives**: comparing `updated_at` (clock ties, and `QuerySet.update()` skips it); serializable isolation (retry handling everywhere, not used in this repository); a database trigger (hidden from readers of the code, and it would break the existing soft-delete cascade).

### D4. Finance viewer

- **Decision**: `is_finance_viewer(user, workspace)` = active member and (role 20 or `WorkspaceMember.is_billing_manager`), read from the primary database on each request. The flag changes only through a dedicated admin-only endpoint; the existing member PATCH keeps accepting only `role`. The flag is cleared by `on_workspace_member_left()`, called from all three leave routes (A7), which also discards the timer and calendar there and re-routes weeks waiting on that person.
- **Money isolation**: non-finance responses are built by serializers that have no money fields. Finance responses use separate subclasses. No serializer in this feature uses `fields="__all__"`. Nothing is computed and then removed.
- The flag appears in the member list only for workspace admins, and to the person themself through the "me" endpoint.

### D5. Approver routing

- **Decision**: a pure function `route_timesheet()` returns `(approver, basis, basis_project)` in FR-026's order. "Author is an admin of that project" uses the *effective* rule: project role 20, or workspace admin who is a member of the project (`allow_permission` grants both). It runs on submit and after each entry change to a submitted week, inside the same transaction.
- **"Can no longer act"** is evaluated live on every approver action and in the approvals list: the recorded approver must still satisfy the rule they were chosen by. A stale approver is refused at once, whether or not the re-routing job has run. Re-routing is queued by the leave helper and by project-member and project-lead changes, with a 15-minute sweep as a safety net.
- **Self-approval** is checked first and separately from routing, in the same function as approve and reject.

### D6. Protecting approved time from deletion

- **Decision**: `guard_time_for_deletion(issues | project)` is a context manager wrapped around all routes in A3. Under an exclusive project lock it finds affected worklogs, including those of descendants wherever the delete cascades (A4), and refuses with `409 approved_time_exists` if any week is approved. Otherwise it soft-deletes the worklogs, raises each week's `content_version`, records activity, and lets the deletion proceed in the same transaction. Descendant work items are deleted in that transaction too, so nobody can log and get approval in the gap before the asynchronous cascade.
- `SoftDeleteModel.delete()` queues its cascade with `transaction.on_commit`. Otherwise a rollback after `delete()` would leave a queued task that carries out the deletion anyway.
- The refusal names work items by identifier, up to 50. Items the caller cannot open (for example a sub-item in another project) are only counted.
- The guard stays active when the feature switch is off, because FR-071 keeps existing data.
- **Warning before deletion**: `GET …/time-impact/` gives the delete dialogs entry count and minutes of unapproved time.
- **Out of scope**: deleting a whole workspace still deletes everything. The PRD and FR-036 cover work items and projects. **(confirm)**

### D7. Timer

- **Decision**: one `RunningTimer` row per user (unique on user), states `running` → `stopped`. Stop freezes the time on the server; the form then saves or discards. Every call names the timer's ID, so a second device acting on a replaced timer gets `409 timer_changed` with the current state rather than creating another entry.
- A timer that cannot be saved stays as `stopped` with a `blocked_reason`, which is how time is not silently lost. Its work-item FK is `SET_NULL`, because the deletion cascade would otherwise remove the timer.
- The entry date is the local date at start, stored at start, so later timezone changes do not move it.
- Clients refresh on window focus and every 60 s. Elapsed time is calculated from `started_at` and a server clock offset.
- **Alternatives**: a WebSocket push (the app has none for this kind of state).

### D8. Durations, rounding and grid cells

- **Decision**: one server parser is the authority; `packages/utils` has a matching one for instant feedback, and both are tested against the same case table. Bare numbers are hours. A comma decimal (`1,5`) is refused as unclear rather than guessed.
- Rounding is to the nearest increment, halves up, at least one increment, at most 1,440.
- **Cells**: the *typed total* is rounded, and the timesheet entry becomes the exact difference. If the difference were rounded instead, the cell could show a total the person did not type whenever older entries used another increment. FR-021 is the stricter rule. **(confirm)**
- When tracking is off for the project, an existing timesheet entry can be corrected but a new one cannot be created.
- Entry dates must lie between 2000-01-01 and one year ahead.

### D9. Reading calendars safely

- **Decision**: a dedicated `plane/utils/calendar_fetch.py` built on `url_security`, specified in [contracts/calendar-fetch.md](./contracts/calendar-fetch.md). `ip_address.py` gains `is_never_allowed_ip()` and an opt-in parameter so that loopback, link-local, metadata, multicast and unspecified addresses are refused *before* any allow list is considered. Webhook behaviour is unchanged.
- Whether the response body may be shown depends on the **final** address reached, not the address the user typed.
- Fetching happens only in Celery, never in a web request, with `soft_time_limit=20` and `time_limit=30`. The worker uses Celery's default prefork pool (`bin/docker-entrypoint-worker.sh`), where these limits work.
- **Libraries**: `icalendar` and `recurring-ical-events`, latest compatible releases at implementation time (seen on PyPI today: 7.3.3, BSD-2; 3.10.3, LGPL-3.0-or-later, compatible with this AGPL project). Added with `uv add`. Hand-writing recurrence, exceptions and VTIMEZONE handling would be error-prone.
- Series with `SECONDLY` or `MINUTELY` frequency are skipped before expansion, since expanding them could use the whole time budget.

### D10. Calendar suggestions after disconnecting

- **Decision**: `CalendarSuggestion` is unique on (workspace, user, event key), where the key is an HMAC of UID and recurrence ID. Converted rows survive disconnection with their title removed, so reconnecting does not offer the same meeting again. Pending rows are hard-deleted.
- The matched work item is resolved again every time suggestions are listed, since access may have changed.

### D11. Rates

- **Decision**: `MemberRate` holds one amount per row: `kind` (`bill`/`cost`), optional project (bill only), amount, currency, effective date. The rate for an entry is the latest row on or before its date, trying project override first. `MemberRateProfile` holds the contractor mark. Changes write `MemberRateChange`.
- **Rationale**: a combined bill+cost row leaves unclear what an empty half means on a new effective date, and forces one currency on both.
- **Rounding**: each entry is `minutes / 60 × rate`, rounded half-up to the currency's minor unit; totals are sums of rounded entries. Reports and exports use the same function, so they reconcile.

### D12. Export files are stored in PostgreSQL

- **Decision**: file bytes go in `TimeExportFile.content` (`BinaryField`) with a SHA-256, in a table separate from `TimeExport` so listings never load them. Downloads stream through one view that checks session and finance status every time.
- **Rationale**: FR-067 says no other route may reach the file. In the bucket it would be exposed by A10's command, by any presigned URL, and by generic asset endpoints if stored as a `FileAsset`. A row also cannot expire or be overwritten, which FR-069 needs. A month's CSV is small; lines are capped at 100,000.
- **Alternatives**: bucket with a private prefix (depends on operator bucket policy); encrypting objects in the bucket (still needs key handling and lifecycle for no gain at this size).
- `ExporterHistory` is not reused: its cleanup job, its URL field and its endpoint have the wrong rules.

### D13. Export correctness

- **Decision**: generation reads entries, rates and timesheets in one `REPEATABLE READ` transaction and stores a snapshot of every line, plus `approval_count` for each week covered. Marking as sent locks those timesheets in ID order and refuses if any is not approved or has a different `approval_count`. Reopening locks the same row and refuses if a sent export covers it. So the two cannot both succeed.
- Marking also refuses if any entry is already in another sent export of the same kind, unless this export was explicitly created to include them. Leaving them out only at generation (FR-066) would still allow two drafts of the same month both to be marked as sent and billed twice.
- **Xero**: the sales-invoice CSV columns are in [contracts/export-files.md](./contracts/export-files.md). Account code and tax type are required by Xero and unknown to Plane, so the billing manager enters them. The column list is from general knowledge and must be tested by importing into a Xero demo company before release. **(confirm)**

### D14. Reports: live SQL with a cache keyed by entitlement

- **Decision**: aggregate with one SQL query over a partial index on (workspace, date), at most 366 days per report. Cache the result for 10 minutes under a hash of: workspace, normalised definition, finance status, sorted accessible project IDs, and the user ID **if** any of those projects restricts them to their own items. Entitlement is recalculated from the primary database before every lookup, so a removed member gets a different key at once.
- A short lock per key stops identical requests from computing the same thing in parallel.
- Saved filters are **intersected** with entitlement. A filter naming only an inaccessible project gives an empty report, never an unfiltered one. Filters the viewer cannot see are returned as a count, without ID or name.
- **Performance**: SC-005 will be measured with a 2-million-entry dataset (quickstart, scenario 9). If it fails, the next step is a daily rollup table by person, project and billable flag, maintained by the entry service. It is not built now, because restricted guests and label grouping would still need the entry-level query.
- **Alternatives**: one shared result per report filtered afterwards (contradicts FR-058).

### D15. Notifications, email and activity

- **Decision**: in-app notifications use the existing `Notification` table with `entity_name="timesheet"` or `"time_tracking"`. Email is sent by one new Celery task using the existing `get_email_configuration` pattern, queued with `on_commit`. Neither contains money.
- Entry changes add an `IssueActivity` with `field="worklog"` through a new pair of functions in `issue_activities_task`, with `notification=False` so subscribers are not notified of each entry. Moving an entry writes "removed" on one item and "added" on the other without naming the counterpart, since readers of one may not see the other.
- `TimesheetActivity` is written synchronously in the entry's transaction, because approvers rely on it to see what changed.

### D16. Client name

- **Decision**: a plain `Project.client_name` text column. Clients are matched by trimmed, case-insensitive equality. Project serializers return it only to active project members and finance viewers.
- `is_billable_by_default` defaults to **false**, so existing internal projects do not start marking time as billable. **(confirm)**

### D17. Estimates

- **Decision**: the Time tab shows estimate and remaining when `project.estimate.type == "time"` and the point's value is a whole number of minutes. This server cannot create time estimates today (A15), and changes to estimates are out of scope, so in this edition the row stays hidden until they exist. Logged totals always show. **(confirm)**

### D18. Instance settings

- **Decision**: two `InstanceConfiguration` keys, `IS_TIME_TRACKING_ENABLED` (default `1` from 1.14; `0` while the feature is being built, see the plan) and `TIME_TRACKING_CALENDAR_ALLOWLIST` (default empty), edited in the admin app. The allow list is validated on save, rejected if `settings.IS_SELF_MANAGED` is false, and read as empty there too, so a stray value has no effect on Cloud.
- When the switch is off every time endpoint answers `404 feature_disabled` and scheduled jobs do nothing. Per-plan control on Cloud belongs to the Cloud edition, which can override the single `is_time_tracking_available(workspace)` function.

### D19. Tests

- **Decision**: backend tests with pytest under `plane/tests/unit` and `plane/tests/contract`, including two-connection concurrency tests (`transaction=True`). Shared frontend logic (duration parsing, week arithmetic, cell totals) goes in `packages/utils`, which gains the vitest setup already used by `packages/services`. Components are checked through types, lint and the quickstart. Adding a component-test stack to `apps/web` is a separate decision.
- A coverage test walks the URL configuration and fails if a time endpoint is missing from the role matrix, so SC-006 covers routes added later.

### D20. Product measures (FR-075)

- **Decision**: most measures are derived from the feature's own tables. Those that are not (calendar failures by cause, suggestions shown and converted, report opening times by bucket, cache reuse) are counted in `TimeTrackingDailyMetric`, one row per workspace, day, measure and label, without user IDs. Instance totals are added to the existing telemetry push, which already respects the opt-out.

### D21. Public API

- **Decision**: `/api/v1/workspaces/{slug}/time-entries/`, using the existing API-key authentication and throttle. It never returns money, even to finance viewers, because request and response bodies are stored in `APIActivityLog`.

### D22. CSV import

- **Decision**: at most 1 MB and 1,000 rows, UTF-8. All rows are validated first, then written in one transaction. If the week already has time, the first request gets `409 week_has_time` and the client repeats with `confirm_existing=true`. Imported entries have source `manual`, the closest of FR-007's five values.

## C. Unknowns resolved

No `NEEDS CLARIFICATION` items remain. The items marked **(confirm)** are D1, D6, D8, D13, D16 and D17; the spec's own "(changes PRD)" list also still needs confirmation.

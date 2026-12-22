# Phase 0 Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

No one was available to answer questions. Each item below is a decision made from the spec, the PRD
assumptions recorded in spec.md, and what already exists in this repository. Paths are repository-relative.

---

## R-01 Where the backend code lives

- **Decision**: Follow the existing single-Django-app layout. Models go in `apps/api/plane/db/models/time_tracking.py`,
  exported from `plane/db/models/__init__.py`. Migrations go in the `db` app, generated with `makemigrations db -n time_tracking`,
  and `migrations_lockfile.txt` is updated by the command. Internal (session) endpoints go in `plane/app/views/time_tracking/` + `plane/app/urls/time_tracking.py`;
  public API endpoints go in `plane/api/views/time_entry.py` + `plane/api/urls/time_entry.py`; domain logic goes in a new package
  `plane/utils/time_tracking/`, and Celery tasks go in `plane/bgtasks/time_tracking_*.py`.
- **Rationale**: Every Plane model lives in `plane/db/models/*` and the migrations lockfile tracks one `db` head.
  A separate Django app would add a second migration head and break with repository convention.
- **Alternatives considered**: A new `plane.time_tracking` Django app, which is more isolated but unlike the rest of the code base and needs
  a new lockfile entry and app registration. Putting the logic inside views was rejected because the same rules must apply to the app, the public API, timer
  stop, calendar conversion and CSV import (FR-006, FR-036). One service layer gives one enforcement point.

## R-02 Single enforcement point for entry writes (permissions, locking, rounding)

- **Decision**: All entry create/update/delete paths call `plane/utils/time_tracking/entries.py`
  (`create_entry`, `update_entry`, `delete_entry`), and nothing else writes `TimeEntry`. Each call:
  1. resolves the work item through `access.resolve_accessible_issue(user, workspace, issue_id)` (R-04);
  2. checks the project's `is_time_tracking_enabled` flag and raises `TimeTrackingError("time_tracking_disabled")` if it is off;
  3. checks actor vs. person (self, or project admin acting on a current project member of the same project);
  4. validates and rounds the duration (R-08);
  5. inside `transaction.atomic()`, `get_or_create`s the person's `Timesheet` for the ISO week of the entry date, then takes
     `select_for_update()` on that timesheet row, refuses with `timesheet_locked` if `status == approved`,
     writes the entry, bumps `timesheet.version` and, if `status == submitted`, writes a `TimesheetActivity(edited_after_submit)`;
  6. queues the issue activity (`issue_activity.delay(type="time_entry.activity.created", ...)`) without monetary fields, using `transaction.on_commit`.
- **Rationale**: FR-032 requires entry writes and approval to be atomic with respect to each other. Locking the one
  timesheet row serialises "edit vs. approve" with PostgreSQL row locks. An edit either commits first, so approval sees a new
  `version` and refuses with "changed since opened", or it waits and then sees `approved` and refuses with "locked".
- **Alternatives considered**: Database triggers, which are opaque and not used elsewhere in Plane. An advisory lock per (person, week)
  needs an extra key scheme with no benefit over the row lock. Optimistic locking only would allow a write to land after the approve commit if the
  check and write are separate.

## R-03 Approval concurrency ("approve only what was seen")

- **Decision**: `Timesheet.version` (positive integer) is returned with every timesheet/approval card read. `POST …/approve`
  requires `version`. The service locks the timesheet (`select_for_update`), requires `status == submitted`,
  `version == expected`, actor ≠ author, and actor ∈ effective approvers (R-05). It then updates the timesheet and
  `TimeEntry.objects.filter(timesheet=ts).update(approval_status="approved")` in the same transaction. Mismatch → HTTP 409
  `{"error_code": "timesheet_changed", "timesheet": <fresh card>}`. Not submitted → 409 `timesheet_not_pending`.
  Bulk approve loops over the ids, one transaction per week, and returns per-week results (FR-034).
- **Rationale**: Directly implements FR-032 and FR-034 and acceptance scenarios 3.4 and 3.6.
- **Alternatives considered**: ETag/If-Match headers. Equivalent, but awkward for bulk approve and not used by other Plane endpoints.

## R-04 Work-item resolution and access (no existence leaks)

- **Decision**: New `plane/utils/time_tracking/access.py`:
  - `accessible_issue_queryset(user, workspace)` returns `Issue.issue_objects`-like base (include archived and completed, exclude soft-deleted, drafts, and
    triage/intake-pending items, matching what the "browse" page opens) filtered to projects with an **active** `ProjectMember` row for the user, then
    excluding issues in projects where the user is a GUEST and `guest_view_all_features=False`, unless `created_by=user`. This is the same rule as
    `plane/app/permissions/base.py::issue_hidden_from_guest`, applied as a queryset.
  - `resolve_work_item_reference(user, workspace, text)` parses a URL (`/<slug>/browse/<PROJ>-<seq>/`, `/<slug>/projects/<uuid>/issues/<uuid>`),
    an identifier `PROJ-123` (case-insensitive project identifier + `sequence_id`), or a UUID. It looks the result up **only** within
    `accessible_issue_queryset`. Unknown, inaccessible and other-workspace items all raise the same `WorkItemNotFound`, which becomes
    HTTP 404 `{"error_code": "work_item_not_found"}` with an identical body, and is used by grid rows, the public API, CSV import and calendar pre-fill.
  - A URL whose workspace slug differs from the current workspace is treated as not found. It is never resolved in another workspace.
- **Rationale**: FR-013 and acceptance scenario 2.4. One queryset keeps guest rules consistent across Time tab, rows, reports (R-10) and calendar.
- **Alternatives considered**: Resolve first, then check permission and return 403. Rejected because it distinguishes "exists" from "doesn't exist".

## R-05 Approver routing and fallback

- **Decision**: `plane/utils/time_tracking/approval.py::compute_route(timesheet)`:
  1. Sum minutes per project for the week (ties → project of the entry with the latest `created_at`). If the top project has a `project_lead` who is
     an active workspace member (guest allowed) and is not the author → route `{"kind": "project_lead", "user": lead, "project": p}`.
  2. Otherwise, if the workspace `default_approver` is set, is active and is not the author → `{"kind": "default_approver"}`.
  3. Otherwise → `{"kind": "workspace_admins"}` (all active admins except the author).
  A zero-hour week skips step 1. The stored `approver` and `routing_project` are written at submit. `effective_approvers(timesheet)` re-checks
  at read and action time. If the stored approver is no longer active, no longer the lead of `routing_project`, or deactivated, it falls through
  rules 2 and 3 with the same author exclusion (edge case "approver changes after submission"). The author is excluded on every path, including
  the workspace-admin override (FR-031).
  The prospective approver for a draft week (FR-029) is `compute_route` evaluated live.
- **Rationale**: FR-028, FR-031, FR-039, edge cases. Storing `routing_project` lets us detect "lost project-lead status".
- **Alternatives considered**: Recomputing the route on every read. Rejected because FR-028 says the approver is stored at submission.

## R-06 Rates, valuation and privacy

- **Decision**: `MemberRate` rows (person, optional project, bill_rate, cost_rate, currency, effective_from). Valuation in
  `plane/utils/time_tracking/rates.py` picks, for an entry date `d`, the project-specific row with the latest `effective_from <= d`,
  falling back to the default (project null) row for the bill rate. Cost always uses the default row. For reports, valuation is done in SQL
  with a `LATERAL`-style correlated `Subquery(...order_by("-effective_from")[:1])` per entry. Missing rate → `NULL` value → "no rate".
  Privacy: `can_view_money(user, workspace)` = active workspace admin OR `WorkspaceMember.is_billing_manager`. Money fields are only
  added by separate serializer classes (`TimeEntryMoneySerializer`, report column builder) when this is true. The non-money serializers have no
  such field at all, rather than a null value (FR-009, user story 4 scenario 4). Rate card endpoints return 403 for everyone else.
- **Rationale**: Prevents inference by omission instead of masking. Keeps the rule in one function.
- **Alternatives considered**: A `fields` filtering mixin on one serializer. Easy to regress silently, and explicit serializer classes are easier to contract-test.

## R-07 Billing-manager flag

- **Decision**: Add `is_billing_manager = BooleanField(default=False)` to `WorkspaceMember`, toggled through a dedicated endpoint
  `PATCH /api/workspaces/<slug>/members/<member_id>/billing-manager/` that allows ADMIN only. Every change writes a `RateCardAuditLog`
  row (FR-042). The flag is ignored for inactive memberships.
- **Rationale**: The flag is per workspace membership (Key Entities). One boolean is the smallest change, and the existing member update endpoint lets
  members edit some of their own fields, so a separate admin-only endpoint avoids privilege escalation through it.
- **Alternatives considered**: A new role value between member and admin, which would break every `ROLE` comparison in the code base. A separate table, which only adds a join.

## R-08 Duration parsing and rounding

- **Decision**: The server is authoritative. `plane/utils/time_tracking/duration.py::parse_duration(text) -> minutes` accepts
  `^\s*(\d+)h(\s*(\d+)m)?\s*$`, `^\s*(\d+)m\s*$`, `^\s*\d+(\.\d+)?\s*$` (hours), and `^\s*(\d+):([0-5]\d)\s*$`. The API also accepts an integer
  `duration_minutes`. Rounding uses the workspace setting (1, 5, 6 or 15): `max(inc, round_half_up(m / inc) * inc)`, then range-checked 1–1,440.
  A mirror `parseDuration` lives in `packages/utils/src/time-tracking/duration.ts` for instant client feedback, with unit tests.
- **Rationale**: FR-007, FR-001, US 8 scenario 1 (7 min @ 15 → 15).
- **Alternatives considered**: A client-only parser. Rejected because the API (FR-006) needs the same rules.

## R-09 Timezone and ISO week

- **Decision**: `TimeEntry.date` is a `DateField`. A week is identified by `week_start` (a Monday `DateField`). "Today/current week" is computed
  with `User.user_timezone` (`apps/api/plane/db/models/user.py`). Because dates are stored as plain dates, a timezone change never moves entries.
  A timer stores `started_at` (aware datetime). On stop, the entry date is `started_at` converted to the user's timezone, and the duration is capped at 1,440.
- **Rationale**: Edge case "Timezone", FR-010.

## R-10 Reports: scoping, computation and the result cache

- **Decision**:
  - Scope: `ReportScope(user)` = (`all_projects` bool for admins/billing managers) or the sorted list of project ids with active membership, plus the
    sorted list of projects where the user is a restricted guest. For restricted guests the scope also includes the user id, because their visible rows differ by
    creator. `money` = `can_view_money`. Fingerprint = sha256 of the canonical JSON.
  - Computation: one aggregated ORM query (`values(group_keys).annotate(Sum(minutes), Sum(billable), Sum(approved))`) over `TimeEntry` filtered by
    workspace, date range and scope. Money columns are computed only when `money` is true. Group by: project, person, client (`ProjectTimeSetting.client_name`,
    with null shown as "No client"), week (`week_start`), label (via issue labels; an entry with N labels counts once per label, and the report says so).
    Project attribution uses `TimeEntry.project_id`, copied at creation (edge case "moving a work item").
  - Cache: Django cache (Redis, `django-redis`, already configured). Key `tt:report:v1:{workspace_id}:{sha256(definition)}:{scope_fingerprint}`,
    TTL 600 s, payload `{rows, totals, computed_at}`. Single-flight: `cache.add(lock_key, 1, 30)`. Losers poll the result key for up to 2 s and then compute
    themselves. Responses include `computed_at` for the "as of" label. There is no explicit invalidation, because the spec allows up to 10 minutes of staleness. A
    `?refresh=1` parameter is not offered in v1.
  - Indexes on `TimeEntry`: `(workspace, date)`, `(project, date)`, `(person, workspace, date)`, `(timesheet)`, partial `(workspace, date) WHERE approval_status='approved'`.
- **Rationale**: FR-044/045/046 and SC-002/SC-010. Including scope in the key makes cross-scope reuse impossible by construction. Leads with identical
  membership share entries, which is the Halcyon case. 60 viewers produce 1 computation per scope per 10 minutes.
- **Alternatives considered**: A materialised daily rollup table (`time_entry_daily_rollup`). Faster cold queries, but a second write path that must
  respect locking. Deferred, and revisited only if cold-query p95 at 2M rows exceeds 1.5 s in the perf test. Caching by report id only, as the PRD
  did, was rejected because it is a privacy defect (see spec Assumptions).

## R-11 Calendar feeds: fetching safely

- **Decision**: Reuse `plane/utils/url_security.py::pinned_fetch_following_redirects` (resolves, validates, and pins **every** hop to the
  validated IP, so DNS-rebinding-safe) with `max_redirects=5`, `allowed_hosts`/`allowed_ips` from `WorkspaceTimeSetting.allowed_calendar_hosts`
  (hostnames) and `allowed_calendar_networks` (CIDRs parsed with `ipaddress.ip_network(strict=False)`), `stream=True`, per-hop timeout 20 s, then
  `read_capped_body(response, 5 * 1024 * 1024, remaining_seconds)` with a 20 s overall deadline across hops. `webcal://` is rewritten to `https://` before
  validation. Any other scheme is refused at save time. `ValueError` from validation → status `blocked`, no excerpt stored. HTTP errors and non-calendar
  bodies (no `BEGIN:VCALENDAR`) → status `http_error`/`invalid_content`, excerpt = first 2,048 bytes decoded as UTF-8 with replacement, stored as text.
  The frontend renders it inside `<pre>` as a text node, never with `dangerouslySetInnerHTML`.
- **Rationale**: FR-022/023/024, SC-009. The repository already contains the hardened client and tests (`plane/tests/unit/bg_tasks/test_url_security.py`).
- **Alternatives considered**: `requests` with `allow_redirects=True` plus a pre-check. Rejected because it is vulnerable to redirect and DNS rebinding, which the spec calls out.

## R-12 Calendar feeds: parsing, storage and scheduling

- **Decision**: Add `icalendar` and `recurring-ical-events` to `apps/api/pyproject.toml` (`uv add`, commit `uv.lock`). Expand events only within
  [Monday of previous week, Sunday of current week] in the user's timezone. Skip `DTSTART` of type `date` (all-day) and `TRANSP:TRANSPARENT` (free).
  Upsert `CalendarSuggestion` on `(feed, event_uid, recurrence_id)`, and delete unconverted suggestions no longer present. Pre-fill: regex
  `\b([A-Z][A-Z0-9]{0,11})-(\d+)\b` over summary and description, resolved through `resolve_work_item_reference` for the feed owner (R-04). The first accessible match wins.
  URL encryption: `plane/license/utils/encryption.py::encrypt_data/decrypt_data` (Fernet, key derived from `SECRET_KEY`). Only `host` is stored in clear.
  Scheduling: Celery beat entry `plane.bgtasks.time_tracking_calendar_task.schedule_calendar_reads` every 15 min selects feeds where `paused=False`,
  workspace calendar suggestions are enabled, the instance flag is on, and `owner_last_opened_timesheet_at >= now-7d`. It enqueues `read_calendar_feed(feed_id)`.
  **Sync now**: a conditional `UPDATE … SET last_manual_sync_at=now WHERE last_manual_sync_at IS NULL OR < now-60s`. If 0 rows are updated → 429 with
  `retry_after_seconds`. 10 consecutive failures → `paused=True` plus a notification. Sync now or reconnect resets the failure count and the paused flag.
- **Rationale**: FR-018–FR-027. Both libraries are the de-facto standard for RFC 5545 plus RRULE expansion in Python, and there is no ICS parser in the lockfile today.
- **Alternatives considered**: Hand-written ICS parsing, which is error-prone for RRULE/EXDATE/timezones. `ics` (ics-py), which has weaker recurrence support.

## R-13 Exports and delivery

- **Decision**: A new `TimeExport` model (not `ExporterHistory`, which is visible to all workspace members via existing endpoints and has no
  "sent" state). Celery task `time_tracking_export_task.generate_time_export(export_id)` reads **live** approved entries, writes CSV with Python `csv`
  (Xero variant uses Xero's sales-invoice import columns: `ContactName, InvoiceNumber, InvoiceDate, DueDate, Description, Quantity, UnitAmount,
  AccountCode, TaxType, Currency`, with `AccountCode`/`TaxType` left blank for finance to fill in v1), and uploads with the same S3 client setup as
  `plane/bgtasks/export_task.py::upload_to_s3` under key `{workspace_id}/time-exports/{uuid}.zip`. A payout export with several currencies
  writes one CSV per currency inside the zip (FR-050). Unvalued entries go into a `warnings.csv` (edge case "rate missing").
  Download: the email and in-app link point at the app endpoint `GET /api/workspaces/<slug>/time/exports/<id>/download/`. It re-checks
  `can_view_money` and the link expiry (`expires_at = created + 7 days`), then redirects 302 to a freshly generated presigned URL valid for 60 s. Mark as sent:
  `POST …/mark-sent/` sets `sent_at`/`sent_by`. Through the `TimeExportTimesheet` join table this blocks Reopen (FR-037).
- **Rationale**: FR-048–FR-050 and US6. "Link only works for billing managers/admins" cannot be guaranteed by a bearer presigned URL alone, so it
  is guarded by an authenticated redirect.
- **Alternatives considered**: Extending `ExporterHistory.type` (already lists `issue_worklogs`). Rejected because of its permissions and missing sent and scope fields.

## R-14 Notifications and email

- **Decision**: In-app notifications reuse `plane.db.models.Notification` with `entity_name="timesheet"` and `sender="in_app:timesheet"`,
  `data={"timesheet": {...}, "action": "submitted|approved|rejected|feed_paused|export_ready"}`, with no monetary data. Email goes through a new
  `plane/bgtasks/time_tracking_notification_task.py` that uses the existing `plane.utils.email` helpers and templates under
  `apps/api/templates/emails/time_tracking/`. For the "workspace admins" route, every eligible admin except the author is notified.
- **Rationale**: FR-030, FR-025, US6 scenario 3. Reuses the notification inbox UI. The web inbox needs a small renderer for `entity_name="timesheet"`.

## R-15 Activity

- **Decision**: Work-item activity reuses `issue_activity` (`plane/bgtasks/issue_activities_task.py`) with new types `time_entry.activity.created|updated|deleted`
  and field `"time_entry"`. The `new_value`/`old_value` strings contain only person, date and duration (for example "1h 30m on 2027-03-01"). Week activity uses the new
  `TimesheetActivity` model (verb, actor, data JSON without money). Rate card and billing-manager changes go to `RateCardAuditLog`, which only billing managers
  and admins can read.
- **Rationale**: FR-053, FR-042. Non-billing roles can read work-item activity, so money must never be written there.

## R-16 Deletion guards

- **Decision**: `plane/utils/time_tracking/guards.py::approved_time_exists(issue_ids|project_id)`. Called from the existing issue delete paths
  (`IssueViewSet.destroy`, bulk delete, the public API issue delete) and project delete (`ProjectViewSet.destroy`, the public API project delete) before soft delete.
  If approved entries exist → 409 `{"error_code": "approved_time_exists", "timesheets": [{id, person, week_start}]}`. `TimeEntry.issue` uses
  `on_delete=PROTECT`, which also guards hard deletion by `plane/bgtasks/deletion_task.py::hard_delete`. For soft-deleted issues without approved
  time, entries are soft-deleted with them (`TimeEntry` extends `BaseModel`, which already includes `SoftDeleteModel` via `AuditModel`;
unique constraints therefore carry `condition=Q(deleted_at__isnull=True)` as elsewhere in `plane/db/models`).
  The hard-delete task must also delete non-approved entries before the issue, so PROTECT does not fire.
  Workspace member removal does **not** delete entries (FR-055). Access checks always require an active membership.
- **Rationale**: FR-036 and the deletion edge case.

## R-17 Feature flags

- **Decision**: Instance flag `IS_TIME_TRACKING_ENABLED` added to `plane/utils/instance_config_variables/core.py` (env default `"1"`, so on by default for
  self-managed 1.14), exposed in the instance config payload the web and admin apps already read, and toggled in God-mode (`apps/admin`) under Features.
  Backend: a `TimeTrackingEnabledMixin`/decorator on every time-tracking view returns 404 `feature_disabled` when it is off. Beat tasks no-op. Project-level:
  the existing `Project.is_time_tracking_enabled` toggle in `settings/projects/:projectId/features` is reused (FR-052).
- **Rationale**: FR-054. Same code path on Cloud and self-managed.

## R-18 Frontend architecture

- **Decision**:
  - Types: `packages/types/src/time-tracking/*.ts` (re-exported from `packages/types/src/index.ts`). Money fields are typed as optional
    (`value?: …`) with separate `TTimeEntryWithValue` types.
  - Constants: `packages/constants/src/time-tracking.ts` (sources, statuses, rounding options, error codes).
  - Services: `packages/services/src/time-tracking/*.service.ts` extending `APIService` (same as `packages/services/src/issue`). Tests use the package's existing vitest setup.
  - Stores (MobX, `apps/web/store/time-tracking/`): `timer.store.ts`, `time-entry.store.ts`, `timesheet.store.ts`, `approval.store.ts`,
    `rate-card.store.ts`, `report.store.ts`, `calendar-feed.store.ts`, `time-export.store.ts`, `time-settings.store.ts`, wired into `apps/web/store/root.store.ts`, with hooks in
    `apps/web/hooks/store/time-tracking/`.
  - Components: `apps/web/components/time-tracking/{time-tab,timer,timesheet,approvals,reports,exports,rate-card,calendar,settings}/`. Primitives come from
    `@makeplane/propel` and composites from `@plane/blocks`. The existing worklog empty-state asset (`packages/blocks/src/empty-state/assets/horizontal-stack/worklog.tsx`)
    is used for the Time tab empty state.
  - Time tab: add a `"time"` key to the activity tabs in `apps/web/components/issues/issue-detail/issue-activity/root.tsx`, shown when the project has time tracking on
    (it also appears in peek overview, which reuses the same root).
  - Running timer chip in the workspace header (`apps/web/app/(all)/[workspaceSlug]/(projects)/header.tsx` area) and the work-item header. A server-side timer is fetched on
    app load and on window focus (`GET …/time/timer/`). Elapsed time is ticked on the client from `started_at`.
  - Routes (added to `apps/web/app/routes/core.ts`): `:workspaceSlug/time/timesheet` (optional `?week=YYYY-MM-DD`), `:workspaceSlug/time/approvals`,
    `:workspaceSlug/time/reports`, `:workspaceSlug/time/reports/:reportId`, `:workspaceSlug/time/exports`; settings:
    `:workspaceSlug/settings/time-tracking`, `:workspaceSlug/settings/billing-rates`; project settings: `:workspaceSlug/settings/projects/:projectId/time-tracking`.
    Sidebar: a "Time" entry in the workspace sidebar (`extended-sidebar.tsx`), hidden when the instance flag is off.
  - i18n: a new namespace `packages/i18n/src/locales/<lang>/time-tracking.json` for every locale (the `translate` skill and `pnpm --filter=@plane/i18n sync:check`).
- **Rationale**: Mirrors how cycles, analytics and estimates are organised. AGENTS.md requires MobX stores under `apps/web/store` and propel/blocks for UI.

## R-19 Testing strategy

- **Decision**: Backend uses pytest in Docker (`docker-compose-test.yml`), following `plane/tests/TESTING_GUIDE.md`:
  - `plane/tests/unit/utils/time_tracking/`: duration parser, rounding, routing, rate resolution, scope fingerprint, ICS parse/expand, reference parsing.
  - `plane/tests/unit/bg_tasks/test_time_tracking_calendar_fetch.py`: blocked private IP, redirect to private, DNS rebinding (mock `getaddrinfo`), allowlist host/CIDR,
    5 MB cap, 20 s timeout, excerpt 2 KB, and blocked → no excerpt.
  - `plane/tests/contract/app/test_time_tracking_*_app.py` + `plane/tests/contract/api/test_time_entry_api.py`: one file per story covering the acceptance scenarios, and a
    **permission-matrix** test (admin / billing manager / member / guest / restricted guest / non-member) asserting money fields are absent and not-found bodies are identical.
  - Concurrency: a `TransactionTestCase`-style test with two threads (edit vs. approve) asserting one of the two allowed outcomes.
  - Performance: a non-CI management command `seed_time_entries --count 2000000` plus a benchmark for report p95 (cold and warm) marked with the existing `slow` marker (`pytest.ini` uses `--strict-markers`;
no new marker is introduced), excluded from the default CI subset.
  Frontend: vitest in `packages/services` (service URL/shape) and in `packages/utils` (duration parser, week helpers). `packages/utils` currently has no test
  runner, so `vitest` is added from the `catalog:` the same way `packages/services` does.
- **Rationale**: AGENTS.md says all features require unit tests using each package's existing framework.

## Open items resolved by assumption (recorded in spec.md Assumptions, reiterated)

Values hidden on the Time tab for non-billing roles, per-scope cache, no self-approval, approve-only-what-was-seen, access-limited resolution,
per-hop calendar checks, Monday-only weeks, one payout file per currency, and no non-billable reason picklist in v1.

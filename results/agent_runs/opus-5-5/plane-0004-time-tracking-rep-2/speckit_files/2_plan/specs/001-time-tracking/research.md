# Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

This document records the Phase 0 decisions. Nobody was available to answer questions, so every open point was decided from the spec, the PRD goals it quotes, and what the repository already does. Each entry gives the decision, the reason, and what else was considered.

---

## R1. Where the backend code lives (Django app and module layout)

- **Decision**: Put all new models in the existing `plane.db` app as a new module, `apps/api/plane/db/models/time_tracking.py`, and export them from `plane/db/models/__init__.py`. Ship one migration, `db/0126_time_tracking`, generated with `uv run python manage.py makemigrations db -n time_tracking`; it also rewrites `migrations_lockfile.txt`. Put domain logic in a new package, `apps/api/plane/utils/time_tracking/`, as plain functions. App endpoints go in `plane/app/views/time_tracking/` with `plane/app/urls/time_tracking.py`. Public API endpoints go in `plane/api/views/time_entry.py` with `plane/api/urls/time_entry.py`. Celery tasks go in `plane/bgtasks/time_tracking_*.py`.
- **Rationale**: `migrations_lockfile.txt` tracks only the `db` and `license` apps, and every product model (issues, estimates, exporters, notifications) is in `plane.db`. Keeping the domain logic in one package means the web app, the public API, CSV import and calendar conversion all call the same entry, locking and access functions. FR-007 and FR-029 require "the same rules in every channel".
- **Alternatives considered**:
  - A new Django app such as `plane.time_tracking`. Rejected: it adds a second migration graph to the lockfile and CI, and nothing else in the repo is split this way.
  - Putting the logic in serializers or views. Rejected: it would be duplicated between `plane.app` and `plane.api`.

## R2. Concurrency between entry writes and approval (FR-036, FR-027, edge case "Concurrent writes")

- **Decision**: The `Timesheet` row is the lock for its week.
  - Every entry write (create, update, delete, cell edit, timer stop, calendar conversion, CSV line, public API, project-admin action) runs inside `transaction.atomic()` and calls `Timesheet.objects.select_for_update().get(...)` for the week or weeks it touches.
  - Inside the lock it re-checks `status != approved`, writes the entry, and increments `Timesheet.version` with `F("version") + 1`.
  - Approve takes the same row lock, compares the client's `version` to the stored one, refuses with `409 timesheet_changed` (returning the latest week) on a mismatch, and otherwise updates every entry and the week in the same transaction.
  - When an entry moves between weeks (its date or owner changes), both timesheets are locked in a fixed order (by `id`) to avoid deadlocks.
- **Rationale**: The writes serialise on one Postgres row, so a write that commits after the version check must wait for the approval transaction. It then sees `approved` and is refused. This gives FR-036's guarantee without a distributed lock. The approval itself is a single transaction, which gives FR-027's all-or-nothing rule.
- **Alternatives considered**:
  - Optimistic `updated_at` checks only. Rejected: there is still a race between the check and the bulk update.
  - Redis locks. Rejected: they don't take part in the DB transaction and add a failure mode.
  - Postgres advisory locks. Rejected: they work, but row locks on an existing row are simpler and easier to read in code review.

## R3. Week computation and timezone

- **Decision**: `week_start = date - timedelta(days=date.weekday())` (ISO Monday). An entry's `date` is a calendar date picked by the user, so it has no timezone. The timezone matters only when a moment has to become a date: "today" for the default week, a timer's start, and calendar event start times. That conversion uses `User.user_timezone`. If that is still the model default `"UTC"` and the workspace timezone is not `UTC`, the workspace timezone is used. Timesheets store `week_start` as a date, so a later timezone change doesn't move existing entries.
- **Rationale**: This matches the spec's edge case ("existing entries keep their dates and timesheets") and the Assumption "profile timezone, otherwise workspace timezone". `user_timezone` defaults to `"UTC"`, so "not set" can't be told apart from an explicit UTC. Treating the default as unset and falling back to the workspace is the closest workable reading.
- **Alternatives considered**: Storing entries as datetimes. Rejected: worklogs are day-granular in every tool the PRD names (Harvest, Toggl, Jira), and the spec talks only about dates.

## R4. Rounding (FR-008)

- **Decision**: Round up on the server: `ceil(minutes / inc) * inc`, where `inc ∈ {1, 5, 6, 15}` comes from `WorkspaceTimeSetting.rounding_increment` (default 1). Validation runs after rounding: the value must be in 1–1440 (1440 is a multiple of every allowed increment). The client shows the rounded value with the same function from `@plane/utils` before saving.
- **Rationale**: This is the spec's assumption, and keeping the server authoritative stops API clients from skipping it.
- **Alternatives considered**: Rounding to nearest. Rejected by the spec's assumption.

## R5. Access checks and work-item resolution (FR-004, FR-012, FR-013, FR-014, FR-056)

- **Decision**: Add one helper, `plane/utils/time_tracking/access.py`:
  - `can_open_issue(user, issue)`: requires an active `ProjectMember` row, plus the existing `issue_hidden_from_guest` rule (`apps/api/plane/app/permissions/base.py`).
  - `resolve_work_item_reference(user, workspace, text)`: accepts:
    - the app URL forms `/<slug>/browse/<IDENT>-<seq>/` and `/<slug>/projects/<pid>/issues/<uuid>`
    - a bare `IDENT-123`
    - a UUID

    It looks the work item up only inside the URL's workspace, applies `can_open_issue`, and turns every failure into the same `404 {"error": "work_item_not_found", "message": "Work item not found or not accessible"}`. Recent items (FR-014) come from one SQL union of assigned, created, commented and logged-time items from the last 30 days, then filtered through the same access rule.
- **Rationale**: The existing `IssueDetailIdentifierEndpoint` (`plane/app/views/issue/base.py:1203`) returns different errors (400, 403, and a `Project.DoesNotExist` 500) and ignores guest visibility. That would leak which projects and items exist (SC-006). One resolver keeps the grid, the CSV import and calendar pre-fill consistent (FR-012).
- **Alternatives considered**: Reusing the existing identifier endpoint. Rejected for the reasons above.

## R6. Approver routing and self-approval (FR-021, FR-022, FR-033)

- **Decision**: Add `approval.resolve_approver(timesheet)`:
  1. Sum minutes per project for the week and pick the highest. Break ties by the project of the most recent entry (`max(date)`, then `max(created_at)`).
  2. Candidate = `project.project_lead` if they are an active workspace member and not the submitter.
  3. Otherwise the workspace's `default_approver`, if they are an active member and not the submitter.
  4. Otherwise route to the admin group (`routed_to = "admins"`), excluding the submitter. If the submitter is the only active admin, set `allow_self_approval=True` and flag it when they approve.

  The same function powers the "Goes to" preview (GET) and submission (FR-022).

  A week with zero hours has no main project and falls through to step 3.

  If a stored approver later loses eligibility, workspace admins can always act. The admin Approvals queue lists all submitted weeks (FR-025), which covers the edge case.
- **Rationale**: This implements the spec's rules exactly, and one function avoids drift between the preview and what is stored.
- **Alternatives considered**: Re-routing automatically when an approver leaves. Rejected because the admin fallback already covers it with no background job.

## R7. Rate storage and valuation performance (FR-037, FR-038, FR-046)

- **Decision**:
  - `MemberRate` rows hold `(member, project|null, effective_from, bill_rate, cost_rate|null, currency)`.
  - Each `TimeEntry` stores the rate rows it resolves to: `bill_rate_ref` (project override if one is in effect on that date, otherwise the default) and `cost_rate_ref` (the default row). They are set on entry create and update.
  - Any rate-card change resolves the member's entries again in the same transaction (one set-based `UPDATE ... FROM` per member, using a `LATERAL` "latest rate with `effective_from <= date`" lookup).
  - Reports and exports compute amounts as `SUM(duration_minutes * rate / 60)` through a join. Entries with no rate resolve to NULL and are reported as "no rate" (never zero).
  - Money columns use `DecimalField(max_digits=12, decimal_places=2)`.
- **Rationale**: Resolving "rate in effect on each entry's date" per row with a correlated subquery over 2 million rows would not meet the 1.5 s p95 target. Storing resolved FKs turns valuation into a plain indexed join. Doing the re-resolution in the same transaction as the rate edit means exports, which read live data (FR-049), never see a half-applied rate change. The rate card changes rarely, and one member has at most tens of thousands of entries.
- **Alternatives considered**:
  - Snapshotting rate values on entries. Rejected: a back-dated rate change wouldn't apply, which contradicts FR-038.
  - Materialised views. Rejected: Plane doesn't use them anywhere, and refresh would add staleness.

## R8. Rate privacy enforcement (FR-052, SC-005)

- **Decision**:
  - Money is never added to a shared serializer through a conditional field. There are separate serializer classes, such as `TimeEntrySerializer` (hours only) and `TimeEntryMoneySerializer` (adds `bill_rate`, `value`), and the view picks one through `can_view_money(user, workspace)`. That function returns `WorkspaceMember.role == ADMIN or WorkspaceMember.is_billing_manager`, read fresh on every request (FR-040).
  - Report queries leave out the money aggregates entirely when the viewer lacks access, rather than computing them and dropping them.
  - Notifications and emails are built from hours-only payloads.
  - The public API v1 returns hours only for everyone. A future version can add money for billing managers.
  - A contract test walks every time-tracking endpoint as a member, guest and project lead and checks that no response contains the keys `rate`, `bill_rate`, `cost_rate`, `value`, `cost`, `margin` or `amount`.
- **Rationale**: Separate classes and queries make a leak a visible code change rather than one forgotten `if`. The key-scan test proves SC-005.
- **Alternatives considered**: One serializer with `get_fields()` trimming. Rejected because it is easier to regress.

## R9. Report computation and result reuse (FR-041–FR-047, SC-002)

- **Decision**:
  - Reports run as Django ORM aggregations over `TimeEntry` (`values(<group key>).annotate(Sum(...))`), using the indexes in [data-model.md](./data-model.md).
  - Group-by keys:
    - project
    - person
    - client: `Project.client_name`, with an empty name shown as "No client"
    - week: `Timesheet.week_start`
    - label: a join through `IssueLabel`, with a note that label totals may add up to more than the overall total
  - Built-in reports:
    - Utilization by person: total hours, billable hours, and billable ratio = billable ÷ total. Plane has no capacity model, so utilization is defined as the billable share.
    - Hours by project.
    - Profitability by project: Value − Cost = Margin for money viewers, hours only for everyone else.
  - Result reuse uses Django's Redis cache (`django_redis`, already configured). The key is `tt:report:{workspace_id}:{sha256(definition)}:{sha256(scope)}`, where scope is `sorted(visible_project_ids) + money_flag`, computed fresh on every request before the cache lookup. The TTL is 600 s. The cached value includes `computed_at`, which the UI shows.
  - Revoking access changes the viewer's scope hash, so a stale entry can no longer be reached (FR-045). Data changes don't invalidate the cache; staleness of up to 10 minutes is allowed by FR-045 and shown through `computed_at`.
- **Rationale**: This meets SC-002's Monday peak: about 60 viewers with the same scope hit one cached result. It removes the cross-scope leak the spec's Assumption describes. The existing `plane/utils/cache.py` decorator caches whole HTTP responses keyed by path and user, which gives no sharing and no scope awareness, so it isn't used.
- **Alternatives considered**:
  - A cache key from the report alone (the PRD's version). Rejected as a privacy leak.
  - A cache key per user. Rejected: it gives no reuse at peak, and "identical numbers" across viewers would drift.

## R10. Exports (FR-048–FR-051, US6)

- **Decision**:
  - Add a new model, `TimeExport`, instead of reusing `ExporterHistory`. The existing model's list endpoint and UI serve issue exports to every member, and it stores a 7-day presigned URL in the row.
  - A Celery task `time_tracking_export_task.generate_time_export` reads approved entries live and writes one CSV per currency. Billing uses plain or Xero format; payout uses one row per contractor. If there is more than one currency, the files are zipped.
  - Files are uploaded with the existing `S3Storage.upload_file` to `time-exports/{workspace_id}/{export_id}/...`.
  - The task records the included entry IDs in `TimeExportEntry`, which the reopen check needs (FR-030).
  - Downloads go through `GET .../time-exports/{id}/download/`. It re-checks `can_view_money` and returns a new presigned URL valid for 10 minutes. The file itself is kept for 7 days: a daily cleanup in `time_tracking_export_task.expire_time_exports` deletes the object and marks the row `expired`, matching the existing 7-day behaviour.
  - The requester gets an in-app notification and an email linking to the in-app Exports page, never a raw presigned URL. Only the requester is notified.
  - Every cell goes through `plane.utils.csv_utils.sanitize_csv_value`, which already handles `= + - @ \t \r \n` (FR-051). Entries with no rate appear with an empty amount and `missing_rate=yes`, and the export summary counts them.
- **Rationale**: Short-lived links issued per request, behind a permission check, make "only billing managers and admins can download" (FR-050) hold even if a link is forwarded. The ZIP pattern copies `export_task.create_zip_file`. Never summing across currencies follows the spec's Assumption.
- **Alternatives considered**:
  - Extending `ExporterHistory.type`. Rejected: its listing and permissions are member-wide.
  - Emailing presigned URLs. Rejected: they are bearer links that can be forwarded outside the allowed roles.

## R11. Xero-ready CSV column set

- **Decision**: Follow Xero's "Sales invoice" import template, with one invoice line per approved billable entry:
  - Columns: `*ContactName, EmailAddress, *InvoiceNumber, Reference, *InvoiceDate, *DueDate, *Description, *Quantity, *UnitAmount, *AccountCode, *TaxType, Currency`.
  - `ContactName` is the project's `client_name`, falling back to the project name.
  - `InvoiceNumber` is supplied in the request, defaulting to `PLANE-{YYYYMM}-{n}`.
  - `InvoiceDate` is the last day of the month.
  - `DueDate` is the request value, defaulting to InvoiceDate + 30 days.
  - `Quantity` is hours as a decimal with 2 places, and `UnitAmount` is the bill rate.
  - `AccountCode` and `TaxType` come from the request and default to `200` and `Tax Exempt`.
  - `Description` is `"{IDENT-seq} {title} — {person} — {date}: {description}"`, truncated to 4,000 characters.

  The exact columns are in [contracts/export-formats.md](./contracts/export-formats.md).
- **Rationale**: Users import this into Xero without editing it, while invoicing itself stays out of scope (Plane doesn't create invoices).
- **Alternatives considered**: Xero's API integration. Rejected as out of scope (no invoicing).

## R12. Calendar feed fetching (FR-058–FR-062, SC-007)

- **Decision**:
  - Reuse `plane/utils/url_security.py`, which already pins the connection to the checked IP, checks every hop, skips proxies and reads with a size cap.
  - Add a calendar-specific loop, `fetch_calendar_feed(url, policy)`, in `plane/utils/time_tracking/calendar_fetch.py`. For each hop it:
    - accepts only http/https
    - normalises the host
    - computes `allowed_ips = INSTANCE_ALLOWED_IP_RANGES` only if the host is in `INSTANCE_ALLOWED_HOSTS`, otherwise `None`
    - calls the existing `_fetch_validated_hop` (promoted to a public `fetch_validated_hop`) with `allowed_hosts=None`

    So an internal address is reachable only when both the host and the resolved IP are on the instance list (FR-059). The existing `allowed_hosts` option skips the IP check entirely, which FR-059 forbids.
  - Limits:
    - at most 5 redirects
    - `timeout=(5, 20)`
    - `stream=True` with `read_capped_body(response, 5 MB, 20 s)`, plus a Celery `soft_time_limit=30`
    - more than 5 MB fails with `too_large`
    - a time-out fails with `timeout`
  - A `ValueError` from address validation becomes the status `address_not_allowed`, with no excerpt and no status code.
  - Any other non-2xx response is stored as `http_error`, with the status and the first 2,048 bytes decoded as UTF-8 with replacement. The UI renders it as plain text (`<pre>`), never as HTML.
- **Rationale**: This closes DNS rebinding and redirect SSRF the same way link previews and webhooks already do (spec Assumption "Every redirect hop is checked"), while adding the AND-rule for the internal allowlist.
- **Alternatives considered**:
  - Calling `pinned_fetch_following_redirects(allowed_hosts=...)`. Rejected: trusted hosts bypass IP checks.
  - An egress proxy. Rejected: it isn't available on self-managed installs.

## R13. ICS parsing and recurrence

- **Decision**: Add two dependencies with `uv add` and commit both `pyproject.toml` and `uv.lock`: `icalendar` (RFC 5545 parser) and `recurring-ical-events` (expands RRULE, RDATE and EXDATE and handles RECURRENCE-ID overrides). Pin each to the latest stable release at implementation time. The sync expands occurrences in `[monday(previous week), monday(next week))` in the user's timezone. It skips:
  - all-day events (`DTSTART` is a date)
  - events with `TRANSP:TRANSPARENT` ("free")
  - events with no `DTEND` and no `DURATION`
  - events longer than 24 h
  - cancelled events (`STATUS:CANCELLED`)

  The suggestion key is `(feed_id, UID, recurrence_instance)`, where `recurrence_instance` is the `RECURRENCE-ID`, or the occurrence's UTC start in ISO form for expanded instances, or `""` for single events. The sync upserts by that key and deletes unconverted suggestions for keys that are gone from the feed in range.

  Pre-fill scans the title and description for `\b([A-Z][A-Z0-9]{0,11})-(\d+)\b` (project identifiers are at most 12 characters) and resolves each match with R5 in order. The first one the user can open wins. The description is not stored; only the title (≤ 500 characters) is kept.
- **Rationale**: Hand-written RRULE expansion is error-prone. Both libraries are pure-Python and widely used.
- **Alternatives considered**: `ics` (ics.py). Rejected: its recurrence support is weak. `python-dateutil` rrule alone. Rejected: it doesn't handle EXDATE or RECURRENCE-ID overrides.

## R14. Calendar sync scheduling and rate limits (FR-054, FR-061, FR-063)

- **Decision**: Add a Celery beat entry, `plane.bgtasks.time_tracking_calendar_task.schedule_calendar_syncs`, every 15 minutes (`crontab(minute="*/15")`) next to the existing entries in `plane/celery.py`. It queues `sync_calendar_feed(feed_id)` for feeds where:
  - `is_paused=False`
  - `last_timesheet_opened_at >= now-7d`
  - the workspace setting `calendar_suggestions_enabled` is on
  - the instance flag is on

  Sync now (`POST .../calendar-feed/sync/`) takes `select_for_update` on the feed. If `last_manual_sync_at > now-60s`, it returns `429 {"error":"sync_rate_limited","next_allowed_at":...}`. Otherwise it stamps `last_manual_sync_at`, clears `is_paused` and queues the sync. Saving the feed again also clears the pause.

  A per-feed Redis lock (`cache.add("tt:cal:lock:{id}", 1, 60)`) stops overlapping syncs. On the 10th consecutive failure, `is_paused=True` and the owner gets an in-app notification. Disconnecting hard-deletes the feed row, which cascades to unconverted suggestions. Converted suggestions keep their entry because `TimeEntry.calendar_suggestion` is `SET_NULL`.
- **Rationale**: Reuses the existing beat scheduler (`django_celery_beat`). The rate limit is server-side and race-free. The 7-day activity window keeps load bounded.
- **Alternatives considered**: DRF throttles. Rejected: they are per-view and in-memory or cache-based with no feed context, and the "next allowed at" message needs the stored timestamp.

## R15. Feed URL secrecy (FR-053)

- **Decision**: Store the URL with `plane.license.utils.encryption.encrypt_data` (Fernet derived from `SECRET_KEY`, already used for instance secrets) in `url_encrypted`, and store `host` separately. If `encrypt_data` returns `""` (it logs and swallows errors), the save is refused. The serializer exposes only `host`. Logs never include the URL; the sync task logs the feed id and host only.
- **Rationale**: Uses the repo's existing at-rest encryption helper.
- **Alternatives considered**: A new KMS or field-encryption library. Rejected as unnecessary new infrastructure.

## R16. Instance-level controls (FR-062, FR-066, FR-067)

- **Decision**: Add three `InstanceConfiguration` keys, seeded from a new `time_tracking_config_variables` list in `plane/utils/instance_config_variables/core.py`:
  - `IS_TIME_TRACKING_ENABLED`: default `"0"`, so the feature ships dark during beat and beta.
  - `TIME_TRACKING_CALENDAR_ALLOWED_HOSTS`: comma-separated.
  - `TIME_TRACKING_CALENDAR_ALLOWED_IPS`: comma-separated CIDRs.

  They are edited through the existing `PATCH /api/instances/configurations/` (instance admin only) on a new God-mode page, `apps/admin/app/(all)/(dashboard)/time-tracking/`. `IS_TIME_TRACKING_ENABLED` is exposed to clients as `config.is_time_tracking_enabled` in the instance endpoint.

  When `settings.IS_SELF_MANAGED` is false (Cloud), the allowlist getters always return empty, and the configuration endpoint refuses changes to those two keys.

  A DRF permission class, `TimeTrackingFeatureEnabled`, is put first on every time-tracking view. It returns 404 when the flag is off. Celery tasks return early when it is off. The value is read with `get_configuration_value` and cached in-process for 30 s.
- **Rationale**: This is how other instance features (SMTP, OAuth providers) are toggled.
- **Alternatives considered**: An environment variable only. Rejected: it isn't editable in instance admin, and the spec says the instance administrator maintains the list.

## R17. Notifications and email (FR-023, FR-061, US6)

- **Decision**: In-app notifications use the existing `Notification` model with:
  - `entity_name` of `"timesheet"`, `"calendar_feed"` or `"time_export"`
  - `sender="time_tracking"`
  - `data={"timesheet": {"id", "week_start", "owner": {...}, "total_minutes", "billable_minutes", "status", "reason"?}}`, hours only

  A new web inbox card variant renders these entities and links to Approvals, My timesheet or Exports.

  Emails are sent by a Celery task, `time_tracking_email_task.send_time_tracking_email(kind, ...)`, using the same pattern as `workspace_invitation_task.py` (`get_email_configuration`, `EmailMultiAlternatives`, `render_to_string`). New templates go under `apps/api/templates/emails/time_tracking/` (`timesheet_submitted.html`, `timesheet_rejected.html`, `timesheet_approved.html`, `time_export_ready.html`).

  Approval emails are transactional and are not gated by `UserNotificationPreference`, which only has issue-property toggles.
- **Rationale**: Reuses the existing pipelines. Payloads carry no money (FR-023, FR-052).
- **Alternatives considered**: Extending the stacked email-notification digest. Rejected: it is tied to issue activities.

## R18. Activity history (FR-035, FR-032)

- **Decision**: Entry create, update and delete on a work item are written to the existing `IssueActivity` through the `issue_activity` Celery task. The new `type` values are `time_entry.activity.created`, `.updated` and `.deleted`, handled in `issue_activities_task.py`. Each activity carries `field="time_entry"`, the actor, the time owner, and hours. Week-level history uses a new `TimesheetActivity` model with these verbs:
  - submitted
  - approved (with `is_self_approval`)
  - rejected (with reason)
  - reopened
  - commented
  - entry_changed_after_submit (with actor, entry id, before/after minutes)
- **Rationale**: The work item's activity timeline already exists and is shown on the work item page. Timesheets need their own history because they cross projects.
- **Alternatives considered**: One generic audit table. Rejected: Plane uses entity-specific activity tables.

## R19. Running timer across tabs and devices (FR-002)

- **Decision**:
  - The server keeps a `RunningTimer` row, unique per `(workspace, user)`.
  - Start is `POST .../timer/start/ {issue_id}`. In one transaction it locks the user's existing timer row, converts it into a `timer` entry (or reports why it couldn't: approved week or lost access), then creates the new timer. The response includes `stopped_timer_result`.
  - Stop is `POST .../timer/stop/ {duration_minutes?, description, is_billable, discard?}`. It creates the entry and deletes the timer.
  - Elapsed time is calculated on the client from `started_at`. The web app fetches `GET .../timer/` on load, on window focus and visibility change, and every 60 s, so other tabs and devices converge.
  - If more than 1,440 minutes have elapsed, the stop form starts at 1440 and shows a "please check" hint. The entry date is the start date in the user's timezone.
- **Rationale**: Server-authoritative, "most recent start wins" (Assumption). Plane's web app has no realtime channel for this; `apps/live` is for collaborative pages only.
- **Alternatives considered**: WebSocket push via `apps/live`. Rejected for v1 because polling on focus meets the requirement.

## R20. Work-item delete guard (FR-031)

- **Decision**: Add `time_tracking.guards.assert_issue_deletable(issue_ids)`. It raises when any non-deleted `TimeEntry` with `approval_status="approved"` exists for those work items. Call it before deletion in:
  - `IssueViewSet.destroy`
  - `BulkDeleteIssuesEndpoint`
  - `plane/api/views/issue.py` work-item delete
  - archived-issue delete paths

  Each returns `409 {"error":"work_item_has_approved_time", "approved_minutes":...}`. Open entries are soft-deleted through the existing `soft_delete_related_objects` cascade (FK `CASCADE`), and an activity is recorded.

  Project and workspace deletion are not guarded in v1. Approved entries go with them, and this is noted as a known limitation for the tasks phase to review.
- **Rationale**: Covers every work-item delete channel named by the spec.
- **Alternatives considered**: A model-level `PROTECT` FK. Rejected: Plane soft-deletes through a Celery cascade, so `PROTECT` would only fire on hard delete after 30 days.

## R21. Frontend architecture

- **Decision**: Follow the conventions in `apps/web`:
  - **Routes**: `apps/web/app/routes/core.ts` gets `:workspaceSlug/time/timesheet`, `time/approvals`, `time/reports`, `time/reports/:reportId` and `time/exports`. The pages live under `apps/web/app/(all)/[workspaceSlug]/(projects)/time/...`, copying the `stickies` and `analytics` layouts.
  - **Sidebar**: Add a "Time" item in `packages/constants/src/workspace.ts` (`WORKSPACE_SIDEBAR_DYNAMIC_NAVIGATION_ITEMS`), plus an icon case in `apps/web/components/workspace/sidebar/helper.tsx`. Show it only when `config.is_time_tracking_enabled`.
  - **Settings**: Add `time-tracking` and `billing-rates` to the `FEATURES` group in `packages/constants/src/settings/workspace.ts` and `TWorkspaceSettingsTabs`. The project setting `features_time_tracking` goes in `packages/constants/src/settings/project.ts`, with a page using `ProjectSettingsFeatureControlItem` plus Client name and Billable by default fields.
  - **Work item**: Add a "Time" tab to `ACTIVITY_TAB_FILTERS` in `apps/web/components/issues/issue-detail/issue-activity/root.tsx`. The timer button goes in the work-item header, and a running-timer pill goes in the workspace header.
  - **State**: New MobX stores in `apps/web/store/time-tracking/`: `time-entry.store.ts`, `timer.store.ts`, `timesheet.store.ts`, `approval.store.ts`, `rate-card.store.ts`, `report.store.ts`, `export.store.ts` and `calendar-feed.store.ts`. They are registered in `apps/web/store/root.store.ts`, which also resets them on sign-out. Each has a hook in `apps/web/hooks/store/use-*.ts`.
  - **Services**: `apps/web/services/time-tracking/*.service.ts`, extending `APIService`.
  - **Types**: `packages/types/src/time-tracking/*.ts`. `IProject` gains `is_time_tracking_enabled`, `client_name` and `is_billable_by_default`.
  - **Components**: `apps/web/components/time-tracking/...`. Primitives come from `@makeplane/propel` and composites (toast, empty state) from `@plane/blocks/*`. The existing `worklog` empty-state illustration is reused.
  - **i18n**: A new namespace, `time-tracking`, in every locale, registered in `packages/i18n/src/constants/namespaces.ts`, using the `translate` skill and `pnpm --filter=@plane/i18n sync:check`.
- **Rationale**: These are the extension points the repo already has.
- **Alternatives considered**: Putting stores in `packages/shared-state`. Rejected: only the web app uses them (AGENTS.md: shared-state is for stores used by more than one app).

## R22. Duration parsing and formatting (US1, FR-008)

- **Decision**: Add `parseDurationInput(text): number | null` and `roundUpMinutes(min, inc)` to `packages/utils/src/time-tracking.ts`, exported from `@plane/utils`:
  - `1h 30m`, `1h30m`, `90m` and `90` → 90 minutes
  - `1.5` and `1,5` → 90 minutes (a decimal number means hours)
  - `1:30` → 90 minutes

  Formatting reuses `convertMinutesToHoursMinutesString` from `packages/utils/src/datetime.ts`.

  `packages/utils` has no test runner today, so add Vitest the same way `packages/services` does: `"test": "vitest run"` and colocated `*.test.ts` files, with `vitest` from `catalog:`.

  The server never parses free text. It receives integer `duration_minutes`; the week CSV import also accepts decimal hours.
- **Rationale**: Spec input examples (`1h 30m`, `1.5`, `90m`). AGENTS.md says every feature needs unit tests in the package's framework.
- **Alternatives considered**: Parsing on the server. Rejected: it isn't needed, and an integer API is easier to validate.

## R23. Testing strategy

- **Decision**:
  - **Backend**: pytest in the Docker stack (`docker-compose-test.yml`).
    - Unit tests in `plane/tests/unit/` cover:
      - rounding
      - week math
      - approver routing
      - rate resolution
      - CSV sanitisation and formats
      - ICS parsing and recurrence
      - the calendar-fetch hop policy, with a mocked resolver following the existing `test_url_security.py` and `test_ssrf_advisories.py`
      - report scope hashing
    - Contract tests in `plane/tests/contract/app/test_time_*_app.py` and `plane/tests/contract/api/test_time_entries*.py` cover:
      - the permission matrix
      - `time_tracking_disabled`
      - locking for every channel
      - the version conflict
      - the money key scan
      - the generic 404 for resolution
    - A concurrency test (`@pytest.mark.slow`, `transaction=True`) uses two threads to race an entry write against an approval.
  - **Performance**: A `slow` test plus a management command, `seed_time_tracking_benchmark`, seeds 2 million entries for the p95 check in quickstart.
  - **Frontend**: Vitest for `packages/utils` (parser and rounding) and `packages/services` if any shared service is added. `apps/web` has no test runner, so UI behaviour is checked with quickstart's manual scenarios.
- **Rationale**: Uses the existing frameworks and markers in `pytest.ini` (`unit`, `contract`, `slow`).

## R24. Constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to gate on. The plan's Constitution Check uses the binding rules in `AGENTS.md` as the effective constitution:
  - strict typing
  - tests for every feature
  - the `workspace:*` and `catalog:` rules
  - the store, component and i18n locations
  - the uv and lockfile workflow
  - migrations committed with the lockfile
  - the COPYRIGHT header on new `.py`, `.ts` and `.tsx` files
  - PRs against `preview`
- **Rationale**: These rules are what CI and reviewers enforce in this repository.

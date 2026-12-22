# Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

The Technical Context had no open `NEEDS CLARIFICATION` items once the codebase was surveyed. Each design question below was settled by reading the existing code and by best-practice research. Nobody was available to answer questions, so every choice is a recorded decision.

---

## R1. Where the code lives

- **Decision**: Models go in `plane/db/models/time_tracking.py`. HTTP-free domain services go in `plane/utils/time_tracking/`. Web-app views go in `plane/app/views/time_tracking/`, and public-API views in `plane/api/views/time_entry.py`. Celery tasks go in `plane/bgtasks/`.
- **Rationale**: Every Plane model lives in the `db` app with one migration graph, and `migrations_lockfile.txt` tracks the `db` app. A separate Django app would add a second lockfile entry and break the convention. A shared service layer is the only reliable way to apply the same rules on every write path, as FR-013 and FR-036 require.
- **Alternatives considered**: a new `plane/time_tracking` Django app was rejected because it departs from the convention and needs a second migration app. Logic inside views/serializers was rejected because it would be duplicated across the app, the public API, CSV import, the timer and calendar conversion.

## R2. Locking: writes vs. approval (FR-032, FR-033, FR-036, edge case "concurrent edit and approval")

- **Decision**: `Timesheet` is the lock unit. Every entry mutation runs in `transaction.atomic()` and starts with `Timesheet.objects.select_for_update().get_or_create(...)` for the entry's (workspace, person, week_start). Get-or-create is guarded by a unique constraint, and on conflict it retries the select. Under the lock the service checks `status != approved`, checks the daily cap, writes, and runs `version = F('version') + 1`. Approve runs in its own transaction: `select_for_update()` the timesheet, require `status == submitted` and `version == expected_version`, then set the timesheet and all its entries to `approved`. A move between dates in different weeks locks both timesheets in primary-key order to avoid deadlocks.
- **Rationale**: Row-level locks in PostgreSQL serialize the two operations on the same week without a table lock. Because the version is incremented under the same lock, approval of stale content is impossible. The daily cap (≤ 1,440 min per person per date) is also safe under the lock, because a date always maps to exactly one timesheet.
- **Alternatives considered**: an optimistic version only (no row lock) was rejected because a write could commit between the version check and the entry update. Advisory locks would work but are invisible in the ORM and harder to test. A DB trigger that blocks updates on approved entries is a defence in depth worth revisiting, but it breaks the repo's no-trigger convention, and approval itself must update the rows.

## R3. Timer semantics (FR-007 to FR-009, edge cases)

- **Decision**: `RunningTimer` has a unique constraint on (workspace, user). *Start* locks the existing row, if any, stops it through the normal entry service, and inserts the new row, all in one transaction. Stopping a timer computes the elapsed time, caps it at 1,440 min, and dates the entry on the start date in the user's `user_timezone`. The client receives a *proposal* (rounded up to the workspace increment). The entry is created when the user confirms with `POST timer/stop`, sending duration, description and billable. If the work item became unavailable, the stop returns `timer_discarded` and deletes the timer. If the target week is approved, it returns `week_locked` and keeps the timer so the user can choose another date. When a new timer replaces a running one, the old one auto-saves with the rounded elapsed duration, as in acceptance scenario 2. Other tabs learn about the change by polling `GET timer/` on focus and every 60 s.
- **Rationale**: A server-side timer makes it work across devices. Unique constraint plus lock gives "at most one". Polling is enough: the spec says latest action wins and other tabs update when they next sync.
- **Alternatives considered**: pushing updates over the live/websocket server was rejected because `apps/live` handles collaborative pages only and adding a channel is out of proportion. A client-only timer fails FR-007.

## R4. Duration parsing and rounding

- **Decision**: one grammar, implemented twice (Python `duration.py` and TS `packages/utils/src/time-tracking/duration.ts`), with a shared table of test vectors kept in both test suites:
  - `^\s*(\d+(?:\.\d+)?)\s*h(?:\s*(\d+)\s*m)?\s*$` → hours plus minutes
  - `^\s*(\d+)\s*m\s*$` → minutes
  - a bare decimal containing `.` or `,` (for example `1.5`) → hours
  - a bare integer ≤ 24 → hours (spec: `1.5` means hours); a bare integer > 24 → minutes (spec: `90` means 90 minutes)
  - the result is rounded to whole minutes; `0`, negative values or values > 1,440 are errors
  - The server is authoritative, and the client parses only for preview. Rounding (`ceil(elapsed / inc) * inc`, minimum one increment) applies to timer proposals only.
- **Rationale**: The spec examples conflict for bare integers (`1.5` means hours, `90` means minutes). A threshold of 24 resolves the conflict: no one logs more than 24 h, and nobody means 24 minutes or less without typing `m`. This choice is recorded as an assumption, and the UI shows a live preview ("= 1 h 30 m") so the reading is never hidden.
- **Alternatives considered**: always treating bare integers as minutes was rejected because it breaks the common `2` → 2 h grid entry (US2 scenario 6 types `2` and expects 120 min). Always treating them as hours contradicts the spec's `90`.

## R5. Visibility and row resolution (FR-003, FR-019 to FR-021, FR-059, SC-006)

- **Decision**: `access.py` wraps the existing helpers: `visible_issue_q` and `is_restricted_guest` (`plane/api/views/issue.py`) and `_visible_issues_q` (`plane/app/views/workspace/user.py`). They are moved or re-exported to one place, which removes the duplicates. `resolve_work_item_ref(user, workspace, text)` accepts a full URL with `/browse/<IDENT>-<seq>/`, a project-scoped URL `/projects/<uuid>/issues/<uuid>`, a bare `PROJ-123`, or a UUID. It parses without any DB call, then runs one query: `Issue.issue_objects`, also including archived and closed items, filtered by `workspace` and `visible_issue_q(user)`. "Not visible" and "does not exist" both return `404 {"error_code": "work_item_not_found"}` with an identical body. A disabled project is reported only after visibility passes (`422 time_tracking_disabled`). Search runs a union of: assignee in the last 30 days, `created_by`, comment author, and entry author, each with `updated_at`/`created_at` ≥ now − 30 d. The union is intersected with the visibility Q and limited to 20.
- **Rationale**: Reusing the guest rule the repo just hardened (commit 33c1f9a83) keeps one definition of "can view". The identical 404 stops enumeration (FR-020).
- **Alternatives considered**: reusing the generic `/search/` endpoint was rejected because it does not enforce the time-tracking switch or the 30-day relation scope, and its result shape leaks more fields.

## R6. Money privacy (FR-012, FR-041, FR-045, SC-005)

- **Decision**: `is_billing_viewer(user, workspace)` = active `WorkspaceMember` with `role == ADMIN` or `is_billing_manager`. The check runs on every request, with no caching, so revocations apply on the next request (FR-042). Serializers come in pairs (`TimeEntrySerializer` and `TimeEntryWithValueSerializer`), and views choose between them. Money is computed only on the billing path. Report and export code takes `include_money: bool` and never computes money columns when it is false, so they cannot leak through cache, logs or errors. Rate-card, export list/download and money-bearing report endpoints are behind `BillingViewerPermission`. Saved-report definitions do not contain money.
- **Rationale**: "Not merely hidden in the interface" requires server-side omission. Separate serializers make the omission testable by schema.
- **Alternatives considered**: a single serializer with `SerializerMethodField` returning `None` was rejected because the field names still leak, and one forgotten branch would leak values.

## R7. Rates and money arithmetic (FR-039, FR-040, edge cases)

- **Decision**: `MemberRate(workspace, member, project NULL|FK, bill_rate Decimal(12,2) NULL, cost_rate Decimal(12,2) NULL, currency CHAR(3), effective_from DATE)`, unique on (workspace, member, project, effective_from). The effective rate for an entry is the latest row with `effective_from ≤ entry.date`: first the project override (`project = entry.project`, bill only), then the default (`project IS NULL`). Cost always comes from the default row. Amount per entry = `(Decimal(minutes) / 60 * rate).quantize(Decimal("0.01"), ROUND_HALF_UP)`. Totals are sums of per-entry amounts, so exports and reports reconcile exactly (SC-004). A missing rate gives `null` ("no rate"), never 0. Money is grouped per currency and never summed across currencies.
- **Rationale**: Decimal avoids float drift. Per-line rounding matches invoice practice and the export lines.
- **Alternatives considered**: an `amount` stored on each entry was rejected because rates can be edited retroactively and the stored value would drift; exports read current data anyway (FR-052). Integer minor units were rejected because the repo already uses Decimal for money-like fields, and currency exponents vary.

## R8. Reports: performance, freshness and scope (FR-043 to FR-049, SC-007, SC-008)

- **Decision**:
  1. **Indexes**: `TimeEntry(workspace, date)`, `TimeEntry(workspace, project, date)` and `TimeEntry(workspace, member, date)`, each with `INCLUDE (minutes, is_billable, status)` where Django supports it (`Index(include=…)`, PostgreSQL ≥ 11).
  2. **Query**: one `values(group_key, member_id, project_id, date).annotate(minutes=Sum, billable=Sum(Case…), approved=Sum(Case…))` over the date range, with the viewer's project filter. Label grouping joins `IssueLabel` (an entry with several labels counts under each label; the UI says so).
  3. **Money**: applied in Python by walking the per-(member, project, date) rows against in-memory rate timelines. Rate rows are few, so this costs O(rows).
  4. **Cache**: `django-redis` key `tt:report:{workspace_id}:{sha256(definition_json)}:{visibility_key}`, TTL 600 s. The value holds `{computed_at, rows, totals}`. `visibility_key` is `"billing"` for billing viewers (all projects, money) and otherwise `sha256(sorted(accessible_project_ids))`. Single-flight: `cache.add(lock_key, 1, timeout=30)`; anyone who loses the race polls the result key for up to 5 s, then computes on its own.
  5. **Freshness**: entry changes do not invalidate the cache; the "as of" time comes from `computed_at`.
- **Rationale**: FR-046 forbids sharing results across visibility, and FR-047 needs identical figures within a visibility class. Keying by the exact project set makes two viewers share a result only when the result would be identical. With 2 M entries per workspace, a one-month range is about 170 k rows, and an index-only aggregate over that takes about 100–300 ms in PostgreSQL. The cache plus single-flight absorbs 60 concurrent openers.
- **Alternatives considered**: a cache key based on the report ID only (as in the PRD) was rejected because it leaks data across viewers. A daily rollup table maintained on write adds write cost and staleness bugs; it is kept as an escalation if the `slow` perf test misses 1.5 s on multi-year ranges. Materialized views were rejected because a whole-table refresh does not scale per workspace.

## R9. Approver routing (FR-025 to FR-028, edge cases)

- **Decision**: `route_approver(timesheet)` does the following:
  1. Compute the minutes per project for the week; ties go to the project of the most recent entry (`max(created_at)`).
  2. Candidate = that project's `project_lead`, if the lead is an active workspace member, is not the author, and is still an active member of the project or a workspace admin.
  3. Otherwise, use `WorkspaceTimeTrackingSetting.default_approver`, if it is active and not the author.
  4. Otherwise, use `approver = NULL`, which means the workspace-admins pool. Admins other than the author may act. If the author is the only admin and no other approver exists, the author's own admin approval is allowed as the last resort (FR-026 forbids self-approval only "if any other workspace admin or the default approver exists").

  The same function powers the "Goes to" preview. Re-routing on access loss is hooked into workspace-member and project-member removal views and into a nightly safety sweep. Main-project drift after submission is computed at read time for the approval card (`main_project_changed`, `current_main_project_lead`).
- **Rationale**: This follows the spec's routing rule and its self-approval guard exactly. Storing NULL for "all admins" avoids copying the admin list into rows.
- **Alternatives considered**: storing a list of approvers was rejected because it goes stale when admins change.

## R10. Notifications and activity

- **Decision**:
  - Week events (submit, approve, reject, reopen, comment, re-route, feed paused, export ready) create `Notification` rows (`entity_name = "timesheet"` / `"time_export"` / `"calendar_feed"`) and send email through the existing `email.py` helpers and templates under `apps/api/templates/emails/time_tracking/`. User notification preferences apply.
  - Week history is stored in a dedicated `TimesheetActivity` table (verb, actor, comment, payload).
  - Work-item activity for entries reuses `issue_activity` (`IssueActivity` rows with `field="time_entry"`, verbs `created/updated/deleted`, `comment` naming the on-behalf person). It is queued through a new branch in `issue_activities_task.py`.
  - Edits after submission add a `TimesheetActivity(verb="entry_edited")`.
- **Rationale**: This reuses the existing channels, as the spec assumptions say. Week activity is not a work-item concept, so it needs its own table.
- **Alternatives considered**: storing week comments as `IssueComment` was rejected because a week has no issue.

## R11. Exports (FR-050 to FR-055)

- **Decision**: a new `TimeExport` model. `ExporterHistory` does not fit: it has no kind/period/scope/sent fields, and its list endpoint is open to all members. The flow: `POST exports/` creates a `queued` row and enqueues `time_export_task`. The task streams approved entries (`status=approved`, `is_billable` for billing, the month's date range, and `project.client_name == client` or `project_id`). It writes `csv` rows through `sanitize_csv_row`, which also covers leading tab/CR, as FR-055 requires. Files are uploaded with the same boto3 path as `export_task.upload_to_s3` under `time-exports/{workspace_id}/{token}.csv`, private ACL. The task records the `TimeExportWeek` links (the timesheets of every included entry) and notifies the requester. Download goes through `GET exports/{id}/download/` (billing viewers only), which returns a redirect to a fresh presigned URL valid for 10 minutes. The presigned URL is never stored.
  - Entries with no rate go to a trailing "Missing rate" section.
  - Payout export: contractors are members with a cost rate effective in the month. The file has one section per currency, separated by a header line and a blank line.
  - Xero layout: `ContactName, InvoiceNumber, InvoiceDate, DueDate, Description, Quantity, UnitAmount, AccountCode, TaxType, Currency`. `InvoiceNumber` is blank for the user to fill in, Quantity is hours (2 dp), Description is `"{IDENT}-{seq} {title} — {person} — {date}: {description}"`, and AccountCode/TaxType are blank.
- **Rationale**: Permission isolation and "mark as sent" locking need their own table. A presigned link generated per request satisfies "time-limited" without leaving long-lived URLs in the DB.
- **Alternatives considered**: extending `ExporterHistory` with a new `type` would require changing its permissive list endpoint and adding nullable columns that only this feature uses.

## R12. Calendar feed fetching — SSRF (FR-061 to FR-063, spec assumption on calendar protection)

- **Decision**: build on `plane/utils/url_security.py`. It already resolves once, pins the socket to the validated IP, keeps the original Host header and SNI, ignores proxies, and follows redirects by hand while re-validating each hop. Two backwards-compatible additions are needed:
  1. `ip_address.is_always_blocked_ip(ip)`: loopback, link-local (including `169.254.169.254` and `fd00:ec2::254`), unspecified, multicast and reserved addresses, IPv4 embedded in IPv6, and every network in the setting `TIME_TRACKING_INFRA_DENY_CIDRS`. Added to that at startup are the resolved addresses of `DATABASE_URL`, `REDIS_URL`, `AMQP_URL` and `AWS_S3_ENDPOINT_URL` hosts, plus the API's own `WEB_URL`/`API_BASE_URL` hosts.
  2. A new `ip_policy` parameter on `_fetch_validated_hop` / `resolve_and_validate`: a callable `(hostname, ip) -> bool` used instead of the default check. Existing callers do not pass it, so their behaviour is unchanged.

  `calendar_fetch.py` builds the policy:
  - block if `is_always_blocked_ip`
  - else allow if not `is_blocked_ip` (public)
  - else (private range) allow only if `settings.IS_SELF_MANAGED`, instance config `CALENDAR_PRIVATE_HOSTS_ENABLED == "1"`, and the hop's hostname matches the workspace list (exact host, or `*.suffix`)

  Every redirect hop is re-checked with the same policy, so a listed host redirecting to an unlisted private host is blocked. Limits: `timeout=(5, 15)` per hop, an overall deadline of 20 s checked by `read_capped_body(max_bytes=5 MiB, max_seconds=remaining)`, `max_redirects=5`, Celery `soft_time_limit=25`. The scheme must be http/https. Failure statuses: `blocked`, `timeout`, `too_large`, `too_many_redirects`, `not_a_calendar`, `http_<code>`, `dns_error`, `tls_error`.
  - On Cloud (`IS_SELF_MANAGED = False`), the settings endpoint rejects private/loopback/link-local literals and hostnames in the list (FR-063). The list then has no effect, because the policy ignores it.
- **Rationale**: Every connection, including redirect hops, is pinned and checked against the address actually connected to, which defeats DNS rebinding. The always-block set ignores the allowlist, so metadata and infrastructure stay unreachable.
- **Alternatives considered**: reusing `allowed_hosts` was rejected because it skips *all* checks (`require_safe=False`), including loopback and metadata, which violates FR-062. An egress proxy (smokescreen) would be good defence in depth for Cloud, but it is not available on self-managed instances.

## R13. ICS parsing

- **Decision**: add `icalendar` and `recurring-ical-events` with `uv add` (latest stable versions pinned in `uv.lock`). The window is Monday of the previous ISO week (00:00 in the user's timezone) through Sunday of the current week (23:59:59).
  - Skipped events: all-day events (`DTSTART` is a `date`), events with `TRANSP:TRANSPARENT`, `STATUS:CANCELLED`, or end ≤ start.
  - Occurrence key: `(UID, RECURRENCE-ID or DTSTART in UTC ISO)`. Upsert happens on `(feed, event_uid, occurrence_key)`. Unconverted suggestions update title, start and end; converted ones are frozen. Unconverted suggestions that are no longer in the feed are deleted.
  - Identifier detection: `\b([A-Z][A-Z0-9]{0,11})-(\d+)\b` over summary and description; the first match that resolves through `resolve_work_item_ref` with the time-tracking switch on is used.
  - Excerpt: the first 2,048 bytes of the response body, decoded as UTF-8 with `errors="replace"` and stored as text. The web UI renders it inside `<pre>` as a text node, never as HTML.
- **Rationale**: These are mature libraries that handle RRULE/EXDATE/RDATE/timezones. Rolling our own would be error-prone.
- **Alternatives considered**: `ics` (the ics.py library) was rejected because its recurrence support is weak.

## R14. Feed storage, scheduling and rate limits

- **Decision**: the URL is stored as Fernet ciphertext with `plane.license.utils.encryption.encrypt_data`, the same mechanism used for encrypted instance config. `host` is stored separately for display. A beat entry runs `calendar_sync_fanout` every 15 minutes. It selects feeds that are not paused, whose workspace has calendar suggestions on, whose instance flag is on, and whose owner has `last_timesheet_opened_at` within 7 days (set by `GET timesheets/current`). It enqueues one task per feed. *Sync now* runs `UPDATE … SET last_manual_sync_at = now WHERE id = … AND (last_manual_sync_at IS NULL OR last_manual_sync_at < now - 60 s)` atomically; zero rows means `429 {"retry_after": seconds}`. After 10 consecutive failures the feed sets `is_paused`, and the owner is notified once. Sync now or reconnecting clears the pause.
- **Rationale**: Encryption reuses the existing key derivation. A conditional UPDATE gives a race-free once-per-minute limit without Redis.
- **Alternatives considered**: a DRF throttle class was rejected because it is per user rather than per feed, and it is in-memory per process unless configured.

## R15. Feature flag and settings

- **Decision**: new instance config keys in `instance_config_variables/core.py`:
  - `IS_TIME_TRACKING_ENABLED`, default `"1"` (FR-070: on by default for self-managed; Cloud sets it per plan through its own config)
  - `CALENDAR_PRIVATE_HOSTS_ENABLED`, default `"1"` on self-managed (FR-063, can be disabled by the instance admin)

  Both are exposed through the existing instance config endpoint used by `apps/web/store/instance.store.ts` and editable in `apps/admin`. `TimeTrackingEnabledPermission` returns 404 when the flag is off, so the feature looks absent (US8 scenario 4). Workspace settings use one `WorkspaceTimeTrackingSetting` row per workspace, created lazily with the defaults (rounding 1, calendar on).
- **Rationale**: This follows how other instance toggles work.
- **Alternatives considered**: an environment variable only was rejected because it cannot be toggled from the admin app.

## R16. Deletion guards and member lifecycle

- **Decision**:
  - Issue delete (app `IssueViewSet.destroy`, bulk delete, and public API detail delete) and project delete check `TimeEntry.objects.filter(issue=…/project=…, status="approved").exists()` and return `409 {"error_code": "approved_time_exists"}`. Project archive stays allowed.
  - Moving a work item to another project, through the existing move/transfer path, updates `TimeEntry.project_id` in the same transaction.
  - Removing a member from the workspace deletes their `RunningTimer` and `CalendarFeed`, and re-routes submitted weeks where they are the approver. Removing a member from a project deletes their timer if it is on that project and re-routes weeks where they were approver via project lead.
- **Rationale**: These are the edge cases listed in the spec; hooking them into the existing views keeps the behaviour explicit.
- **Alternatives considered**: signals were rejected because the repo prefers explicit calls in views and tasks, and signals are easy to bypass with bulk updates.

## R17. Frontend architecture

- **Decision**:
  - Routes are registered in `apps/web/app/routes/core.ts` under the `(projects)` layout: `:workspaceSlug/time/timesheet/:weekStart?`, `:workspaceSlug/time/approvals` and `:workspaceSlug/time/reports/:reportId?`. Settings routes go under `(settings)/settings/(workspace)`: `time-tracking`, `billing-rates`.
  - MobX stores (`TimerStore`, `TimesheetStore`, `ApprovalStore`, `RateStore`, `TimeReportStore`, `TimeExportStore`, `CalendarFeedStore`, `TimeTrackingSettingsStore`) are attached to `root.store.ts` under `timeTracking`.
  - The grid has optimistic cell edits with rollback on error. The timer pill polls every 60 s and on window focus.
  - Money columns render only when the API returns them; the UI never infers money visibility.
  - Primitives come from `@makeplane/propel`, and toasts and empty states from `@plane/blocks`. The existing `worklog` empty-state asset is reused.
- **Rationale**: This follows the repo's store and route conventions (AGENTS.md).
- **Alternatives considered**: SWR-only data fetching without stores was rejected because the timer must be shared between the header, the Time tab and the timesheet.

## R18. Testing strategy

- **Decision**:
  - pytest `unit` tests: duration vectors, rounding, ISO weeks with timezones, rate selection, money rounding, routing table, calendar IP policy (a table of IPs and hosts × Cloud/self-managed × flag), ICS parsing fixtures (recurring, all-day, transparent, cancelled), CSV sanitising, visibility key.
  - pytest `contract` tests: one file per endpoint group, plus a **role matrix** (workspace admin, billing manager, member, guest with and without `guest_view_all_features`, non-member, other workspace) asserting no money keys and no foreign rows (SC-005/SC-006).
  - A **race test** uses two DB connections (`TransactionTestCase` + threads) to prove approve-versus-write serialisation.
  - Calendar fetch tests mock `socket.getaddrinfo` and the pinned adapter, covering redirect-to-private, rebinding and size/time caps. No real network.
  - Report performance test (`@pytest.mark.slow`) seeds 2 M rows with `COPY` and checks p95.
  - Vitest covers `packages/utils` duration/week helpers and `packages/services` time-tracking services.
- **Rationale**: Uses the existing frameworks (AGENTS.md › Testing), and the matrix makes the privacy success criteria testable.
- **Alternatives considered**: Playwright end-to-end was rejected because no harness exists in the repo; quickstart.md covers manual end-to-end checks.

## Decisions recorded as assumptions (made without stakeholders)

1. A bare integer ≤ 24 means hours, and > 24 means minutes (R4).
2. The daily 1,440-minute cap is per person **per workspace**, because timesheets are per workspace.
3. When the author is the only workspace admin and no default approver exists, the author's admin approval is the last resort (literal reading of FR-026).
4. Label grouping counts an entry under every label of its work item; entries without labels go under "No label".
5. "Client" in reports and billing exports is `Project.client_name` (free text, exact match, case-insensitive).
6. The CSV import of a week is all-or-nothing per line: valid lines import, invalid lines are reported, and the whole file is processed in one transaction per affected week.
7. The presigned download URL lives 10 minutes and is regenerated on each download request. Export files are kept 30 days by the existing exporter cleanup schedule.

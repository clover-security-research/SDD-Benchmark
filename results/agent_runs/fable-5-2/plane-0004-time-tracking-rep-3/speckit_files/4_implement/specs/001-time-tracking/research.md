# Phase 0 Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below is a decision taken from the specification and from what the repository already does; each names the code it was checked against. Items marked **Review** should be confirmed by the PM and eng lead before `/speckit-tasks` output is implemented.

There are no open `NEEDS CLARIFICATION` items.

## 1. Repository findings that shape the design

| Finding | Where | Consequence |
|---|---|---|
| The project switch exists and nothing reads it | `Project.is_time_tracking_enabled` in `apps/api/plane/db/models/project.py`; strings in `packages/i18n/src/locales/*/project-settings.json` | Reuse the field; add `client_name` and `is_billable_by_default` beside it |
| "Can open a work item" is: active `ProjectMember`, and for role GUEST with `guest_view_all_features=False` only work items the guest created | `issue_hidden_from_guest` in `apps/api/plane/app/permissions/base.py`; issue detail in `apps/api/plane/app/views/issue/base.py` | One shared resolver implements this rule for every time-tracking route (R-03) |
| Issue detail answers 403 for a hidden work item and 404 for a missing one | `apps/api/plane/app/views/issue/base.py` (retrieve) | Time-tracking routes must not copy this: both cases answer 404 (spec US1-9, FR-014) |
| `Issue.issue_objects` hides archived work items and work items of archived projects; `Issue.objects` does not | `apps/api/plane/db/models/issue.py` | The resolver uses `Issue.objects` with explicit filters, because archived work items accept time (FR-003) |
| `WorkspaceMember` serializers use `fields = "__all__"` | `apps/api/plane/app/serializers/workspace.py` | The billing-manager flag is not a column on `WorkspaceMember` (R-08) |
| An SSRF-safe client already exists: resolve once, validate, connect to the validated IP, re-check every redirect hop, capped body read | `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py` | Calendar reads use it; no new HTTP client (R-12) |
| In that client a host on the trusted-host list skips the blocked-address check completely | `_fetch_validated_hop` (`require_safe=not trusted`) | Not acceptable for calendar reads: loopback and link-local must stay blocked "whatever the list says" (FR-047). The client gets a backward-compatible `deny_networks` argument (R-12) |
| `encrypt_data` / `decrypt_data` return `""` when they fail | `apps/api/plane/license/utils/encryption.py` | Feed-address storage treats an empty result as an error and never saves an empty or plain address (R-11) |
| Existing exports save a 7-day presigned URL in the database and return it from the list endpoint | `ExporterHistory.url`, `apps/api/plane/bgtasks/export_task.py`, `apps/api/plane/app/views/exporter/base.py` | Money exports use their own model and an authenticated download endpoint (R-10) |
| `sanitize_csv_value` neutralises formula-leading characters | `apps/api/plane/utils/csv_utils.py` | Reused for every exported text field (FR-044) |
| `cache_response` keys on path + user id only | `apps/api/plane/utils/cache.py` | Not used for reports; reports need a key built from access, not identity (R-09) |
| Instance settings are key/value rows edited by instance admins, with an env-var mode | `InstanceConfiguration`, `apps/api/plane/license/utils/instance_value.py`, `apps/api/plane/utils/instance_config_variables/core.py` | Feature switch and calendar-server list are instance configuration keys (R-13) |
| API tokens belong to one user | `APIToken.user`, `apps/api/plane/api/middleware/api_authentication.py` | Public API acts as the token's user only (R-14) |
| Public-API requests are logged with (truncated) bodies | `APITokenLogMiddleware` in `apps/api/plane/middleware/logger.py` | Feed addresses and rates are never accepted by the public API in v1, so they cannot land in that log |
| Soft delete cascades in a background task; hard delete runs nightly | `apps/api/plane/db/mixins.py`, `apps/api/plane/bgtasks/deletion_task.py` | "Refuse deletion when approved time exists" is checked before deletion in every delete route (R-07) |
| No ICS library is installed | `apps/api/pyproject.toml` | One new backend dependency (R-12) |
| `.specify/memory/constitution.md` is the unfilled template | `.specify/memory/constitution.md` | Gates are taken from `AGENTS.md` (see plan.md, Constitution Check) |

## 2. Decisions

### R-01 Where the code lives

- **Decision**: Backend in the existing Django app: models in `apps/api/plane/db/models/time_tracking.py`, one migration in `apps/api/plane/db/migrations/`, domain logic in a new package `apps/api/plane/utils/time_tracking/`, web-app endpoints in `apps/api/plane/app/views/time_tracking/`, public endpoints in `apps/api/plane/api/views/time_entry.py`, background work in `apps/api/plane/bgtasks/`. Frontend in `apps/web` (routes, components, MobX stores, services), instance settings in `apps/admin`, shared types/constants/strings in `packages/types`, `packages/constants`, `packages/i18n`.
- **Rationale**: This is how every existing feature is laid out; `AGENTS.md` asks for the existing structure.
- **Alternatives considered**: A new Django app (`plane.time`) — rejected: no existing feature has its own app besides `license`, and the migration lockfile is per app.

### R-02 One write path for time entries, with the week as the lock

- **Decision**: Every creation, change, move and deletion of a time entry — from the Time tab, the timer, the timesheet grid, CSV import, calendar conversion, project-admin corrections, the public API and the work-item deletion guard — goes through one service, `plane/utils/time_tracking/entries.py`. Inside one database transaction the service:
  1. finds or creates the `Timesheet` row(s) for the affected person and week(s) and locks them with `select_for_update()` (two weeks are locked in a fixed order when an entry moves between weeks);
  2. refuses if a locked week is `approved`;
  3. re-checks access, the feature switches and the 24-hours-per-day total;
  4. writes the entry, sets `source`, `timesheet` and `approval_state` itself, increases `Timesheet.revision`, and writes activity.

  Approve, reject, reopen and "mark export as sent" lock the same `Timesheet` rows first.
- **Rationale**: FR-026 requires that there is no instant at which an entry can enter or change inside a week that ends up approved. A check followed by a write (what the PRD described) leaves that gap; a row lock shared by both sides closes it. Locking the person's week also serialises all writes for one person-day, so the 24-hour total (FR-009) cannot be exceeded by two simultaneous requests. FR-001 says source, approval state and week are never taken from input; a single service is where that is guaranteed.
- **Alternatives considered**: Checking `status != approved` in each view — rejected (race). A database trigger — rejected: the repository has no triggers and they are invisible to Django tests. Serializable isolation for the whole feature — rejected: retries everywhere, and the rest of the codebase uses the default isolation level.

### R-03 One resolver for "which work item is this and may this person log time on it"

- **Decision**: `plane/utils/time_tracking/access.py` exposes `resolve_work_item(workspace, user, reference)` and `loggable_work_items(workspace, user)` (a queryset). A reference is a UUID, an identifier (`KF-142`) or a link containing either. Resolution is always filtered by the workspace of the request, never by anything in the reference. The result is a work item only if: the person is an active workspace member, an active member of the work item's project, passes the guest rule above, the project is not archived, and the work item is not a draft, not in triage and not deleted. Otherwise the result is a single `NotFound` value with no detail. Add row, CSV import, calendar matching, moving an entry and the public API call this function; none of them queries `Issue` directly.

  Whether time tracking is on is checked in a second step. Routes that take a pasted reference (Add row, import, calendar matching) turn "tracking off" into the same not-found. Routes that address a work item the person can already open (Time tab, timer) answer with the machine-readable `TIME_TRACKING_DISABLED` reason (FR-003, US1-5).
- **Rationale**: FR-014 and SC-006 require one indistinguishable answer. Five routes with five hand-written filters is how one of them ends up different.
- **Alternatives considered**: Reusing the existing issue-detail view logic — rejected: it distinguishes 403 from 404.
- **Decision (archived projects)**: an archived project accepts no new time; existing entries stay readable and reportable. **Review**: the spec covers archived work items but not archived projects.

### R-04 Weeks, dates and timezones

- **Decision**: An entry stores a plain calendar date. A timesheet is keyed by `(workspace, person, week_start)` where `week_start` is the Monday on or before the entry date. The person's timezone (`User.user_timezone`) is used only to decide what "today" and "this week" are, and which date a timer started on.
- **Rationale**: Entries keep their dates when a person changes timezone (edge case in the spec), and every entry belongs to exactly one week by construction (SC-002).
- **Alternatives considered**: Storing timestamps and deriving the date — rejected: a timezone change would move old entries between days and weeks, including approved ones.

### R-05 Timer

- **Decision**: One `RunningTimer` row per person per workspace, enforced by a unique constraint. Start, stop and discard lock the person's `WorkspaceMember` row first, so two devices cannot both start. Starting on another work item stops the current timer through the entry service (R-02) and then starts the new one in the same transaction. The row stores the start instant and the start date in the person's timezone at that moment. Elapsed time is always computed by the server; a stopped timer is capped at 1,440 minutes. If the entry cannot be saved when the timer stops (week approved, tracking turned off, access lost), the timer is removed, nothing is saved, and the response carries the reason and the elapsed minutes so the person can log by hand where allowed.
- **Rationale**: FR-002, edge cases "two devices", "past midnight", "stopped when logging is no longer possible".
- **Alternatives considered**: Timer in browser storage — rejected by the spec (survives reloads, continues across devices).

### R-06 Timesheet cell semantics

- **Decision**: The number typed into a cell is the wanted total for that work item and day. The system sets the person's single `timesheet`-source entry for that cell to `typed total − minutes from other sources`. If the result is zero the timesheet-source entry is removed; if it would be negative the change is refused and the cell says the timer/manual/calendar/API entries must be edited individually. A partial unique constraint guarantees one timesheet-source entry per person, work item and day.
- **Rationale**: FR-015 says the cell shows the total of all sources but typing changes one entry; this is the only reading under which what the person types is what they then see. **Review**.
- **Alternatives considered**: Typed value = the timesheet-source entry only — rejected: typing 3 into a cell already holding a 1-hour timer entry would display 4.

### R-07 Approval

- **Decision**:
  - **Routing** (`plane/utils/time_tracking/approval.py`): at submit, inside the week lock, compute minutes per project; main project = most minutes, tie → project of the most recently created entry. Candidate 1: that project's `project_lead`, if they are an active workspace member, an active member of that project, and not the author. Candidate 2: the workspace Default approver, if an active workspace member and not the author. Otherwise: no named approver; the week is open to workspace admins. The result is stored on the timesheet (`approver`, `approver_route`, `approver_project`). The same function, run without saving, provides "Goes to: …" before submission.
  - **Who may act**: at the moment of approve/reject, inside the lock, the acting person must not be the author (checked first, for every role), must be an active workspace member, and must be either a workspace admin or the stored approver who still satisfies the condition they were chosen under (still that project's lead and member, or still the Default approver). If the stored approver no longer qualifies, the week is offered to the current Default approver, otherwise to workspace admins (computed when the Approvals list is read; the stored value is not rewritten).
  - **Approving what was seen**: `Timesheet.revision` increases on every entry change (R-02). The Approvals view returns the revision with the content; Approve must send it back. A different current revision → refusal with the current content (FR-024). Approve selected sends one `(week, revision)` pair per week and each is processed in its own transaction (FR-029).
  - **Reopen** (workspace admins only): locks the week, refuses if any entry of the week belongs to an export marked as sent.
  - **Deleting work items and projects**: one guard, `assert_deletable(work_item_ids | project_id)`, is called by every route that deletes a work item or a project (web app single and bulk delete, public API delete, intake delete, project delete in web app and public API). It locks the weeks that contain time on those work items, refuses if any such week is approved, and otherwise increases the revision of the affected draft/submitted weeks so a pending approval cannot go through with stale content.
- **Rationale**: FR-019 to FR-031, SC-003, SC-004.
- **Decision (reopen of one's own week)**: a workspace admin may reopen their own approved week; it returns to *submitted*, and they still cannot approve it. **Review**: the spec forbids approving and rejecting one's own week and is silent on reopening it.
- **Decision (workspace deletion)**: deleting a whole workspace is not blocked by approved time; it removes the workspace's time data with everything else, as today. **Review**.
- **Alternatives considered**: Comparing a content hash instead of a counter — rejected: the counter is cheaper and is maintained by the single write path anyway.

### R-08 Billing-manager flag and money visibility

- **Decision**: The flag is a row in a new table `WorkspaceBillingManager (workspace, user)`, with its own admin-only endpoint and its own change log. A person "sees money" when they are an active workspace member and (are a workspace admin or have a flag row); this is one function, `can_view_money(workspace, user)`, evaluated on every request, never cached and never read from the client. The row is deleted when the person is removed from the workspace, so re-inviting someone does not silently restore it.

  Money is never stored on entries and never part of the ordinary serializers. Rates live only in `TimeRate`. Value, cost and margin are computed by `plane/utils/time_tracking/money.py` and attached by separate "with money" serializers that are only constructed after `can_view_money` returned true. Notifications, activity records, webhooks and measurement events are built from the ordinary (hours-only) representation.
- **Rationale**: FR-034 requires absence, not hiding. A column on `WorkspaceMember` would be returned — and could become writable — through existing `__all__` serializers (FR-035). Keeping money out of the default serializers means a new endpoint is hours-only unless someone deliberately opts in.
- **Alternatives considered**: `WorkspaceMember.is_billing_manager` — rejected (above). A serializer flag `include_money=True` on one shared serializer — rejected: one forgotten argument leaks rates.

### R-09 Reports: correctness of scope first, then speed

- **Decision**:
  - Every report request first computes the viewer's **access descriptor**: `(workspace id, money: yes/no, project scope)` where project scope is `ALL` for people who see money and otherwise the sorted set of projects the viewer is an active member of. Guests without the flag are refused before anything else. The workspace always comes from the URL and the viewer's membership; a project or person filter in the request can only narrow the scope.
  - Results are cached in Redis for 10 minutes under `workspace id + hash(normalised report definition) + hash(access descriptor)`, together with `calculated_at`, which the UI shows. The descriptor is recomputed on every request, so losing the flag or a project membership changes the key immediately. Concurrent cold requests for the same key wait on a short single-flight lock instead of all running the query (SC-007, 60 people).
  - Saved reports store only the definition. Opening one runs the steps above for the person opening it. Project and person filters in a definition are returned to a viewer only for projects/people the viewer can see; the rest are reported as a count.
  - Query shape: aggregate minutes in PostgreSQL over `time_entries` using composite indexes (see data-model.md). For money columns, aggregate to (group, person, project, date) and price in Python from the in-memory rate card, which is small. Amounts in different currencies are returned as separate figures, never summed.
  - Limits: date range at most 366 days; a statement timeout; on either, the answer is "narrow the range" — never partial figures (edge case in the spec).
  - A seeded benchmark (2 million entries, the three built-in reports, the three viewer kinds, cold and warm) is part of the test plan. **Fallback if the cold path misses 1.5 s**: a per-day rollup table `(workspace, project, person, date, billable, approval_state) → minutes`, maintained by the entry service in the same transaction. It is not built up front.
- **Rationale**: FR-037, FR-038, FR-040, SC-007, SC-008. The spec's assumptions already reject one shared result for everyone.
- **Alternatives considered**: The existing `cache_response` decorator — rejected: per-user keys would not give "same access → identical figures", and a path-only key would hand a billing manager's figures to the next viewer. Materialised views — rejected for v1: refresh cost and no precedent in the repository.
- **Decision (label grouping)**: an entry on a work item with several labels counts under each label; the report states that label rows do not add up to the total.

### R-10 Exports

- **Decision**: New models `TimeExport` and `TimeExportEntry` (which entries a file contains). Running an export creates the record and a Celery task; the task re-checks that the requester may still export, reads approved entries and current rates directly (never the report cache), writes CSV with `csv.QUOTE_ALL` and `sanitize_csv_value` on every text field, stores the file in the configured object storage under a non-guessable key, and notifies only the requester in-app and by email with a link to the application.

  Download is an authenticated endpoint that checks `can_view_money` at click time and then redirects to a presigned URL valid for 5 minutes. No presigned URL is stored or listed. Files are deleted after 7 days by a daily task; the record stays.

  Mark as sent locks the weeks of the export's entries, verifies every entry is still approved and unchanged since the file was produced (otherwise: "re-run the export"), then records who and when. Reopen checks for sent exports under the same lock (R-07).

  Entries with no rate in effect are listed in a warnings section of the export result and are not written as zero-amount lines. Payout export: one file per currency.
- **Rationale**: FR-041 to FR-044, US6. The existing `ExporterHistory` flow stores a 7-day bearer URL readable from the list endpoint, which does not satisfy "only billing managers and workspace admins can download" once someone loses the flag.
- **Alternatives considered**: Adding types to `ExporterHistory` — rejected (above, and it has no sent/entries tracking). Streaming the CSV from the API process — rejected: monthly exports of large workspaces would hold a web worker.
- **Decision (Xero format)**: Xero sales-invoice import columns (`ContactName`, `InvoiceNumber`, `InvoiceDate`, `DueDate`, `Description`, `Quantity`, `UnitAmount`, `AccountCode`, `TaxType`, `Currency`), contact = client name (or project name when none), account code and tax type left empty for the accountant. **Review**: the column set must be verified against Xero's current import template during implementation.

### R-11 Calendar feed storage

- **Decision**: The feed address is encrypted with the existing `encrypt_data` helper and stored in `CalendarFeed.url_encrypted`; the host is stored separately for display. `webcal://` is accepted and normalised to `https://`; only `http` and `https` are accepted. No serializer has a field for the address on output. Errors are stored as fixed codes (`not_allowed`, `timeout`, `too_large`, `http_status`, `not_calendar`, `too_many_redirects`, `too_many_events`), never as exception text, because `requests` exception messages contain the URL. Log statements in the calendar code log the feed id and host only.
- **Rationale**: FR-045.
- **Alternatives considered**: A dedicated encryption key — rejected for v1: no key-management precedent in the repository; noted as a hardening follow-up because the existing helper derives its key from `SECRET_KEY` with a fixed salt.

### R-12 Calendar reads

- **Decision**:
  - Library: add `icalendar` to `apps/api/pyproject.toml` (exact version pinned when `uv add` runs). Recurring events are expanded with `dateutil.rrule` (a dependency of `icalendar`) restricted to the two-week window and to a fixed number of instances per event.
  - Transport: `pinned_fetch_following_redirects(..., max_redirects=5, stream=True)` and `read_capped_body(5 MB, 20 s)`, inside a Celery task with a hard time limit. `plane/utils/url_security.py` and `plane/utils/ip_address.py` are extended, without changing behaviour for existing callers, with (a) `deny_networks`: addresses that are refused even for trusted hosts and allow-listed ranges — loopback, link-local (including the cloud metadata address), unspecified, and their IPv6 forms; and (b) a per-hop report of whether the connection used the allow-list. Every hop of every read is therefore checked against the address actually connected to.
  - The allow-list comes only from instance configuration (R-13).
  - If any hop used the allow-list, the feed is "on-network": on failure only the status and content type are stored. Otherwise up to 2 KB of the response is stored, decoded with replacement and stripped of control characters.
  - Limits: 20 s, 5 MB, 2,000 events examined per read, 5 work-item identifiers examined per event. Exceeding a limit is a failed read.
  - Schedule: a Celery beat entry every 15 minutes selects feeds that are not paused, whose workspace has calendar suggestions on, whose owner is an active workspace member and opened their timesheet in the last 7 days, and enqueues one task per feed. Sync now and address changes share one per-person-per-workspace limit of one read per minute, taken atomically with `cache.add`.
  - Suggestions are upserted by `(feed, event uid, occurrence start)`; events that disappeared or were cancelled remove their unconverted suggestion. Work-item matching uses the resolver (R-03) as the feed's owner. Conversion goes through the entry service (R-02) with source `calendar`.
  - Tenth consecutive failure pauses the feed and notifies the owner. Disconnect deletes the feed row and unconverted suggestions permanently (not soft-deleted), so the encrypted address does not linger.
- **Rationale**: FR-046 to FR-052, SC-009. Reusing the audited client avoids a second, weaker one; the one gap found in it (trusted hosts skip all checks) is closed for this caller.
- **Alternatives considered**: `recurring-ical-events` — rejected: second new dependency for a bounded two-week expansion. Fetching from the API process on "Sync now" — rejected: ties up a web worker for up to 20 s.

### R-13 Settings at the three levels

- **Decision**:
  - Instance: configuration keys `IS_TIME_TRACKING_ENABLED` (default `"1"`) and `CALENDAR_INTERNAL_SERVERS` (comma-separated hostnames and CIDR ranges, validated on save), category `TIME_TRACKING`, added to `plane/utils/instance_config_variables/core.py`, edited in `apps/admin`. A DRF permission class `TimeTrackingEnabled` is on every time-tracking view of both APIs; the web app reads the switch from the existing instance config response and hides the navigation. Workspace admins get a read-only endpoint for the calendar-server list.
  - Workspace: new one-row-per-workspace model `WorkspaceTimeSettings` (default approver, rounding, calendar suggestions on/off), writable by workspace admins only.
  - Project: `client_name` and `is_billable_by_default` on `Project`, writable with `is_time_tracking_enabled` by project admins only through the existing project update route.
- **Rationale**: FR-048, FR-053, US8. Follows the existing instance-configuration pattern, including its env-var mode for installations that manage configuration outside the admin UI.
- **Alternatives considered**: A workspace-level calendar-server list — rejected in the spec's assumptions.

### R-14 Public API

- **Decision**: Time entries only, under `apps/api/plane/api/`, authenticated by the existing API key, calling the same entry service with source `api`. The acting person is always the token's user; a `user` field in the body is rejected with a validation error rather than ignored, so a client cannot believe it logged time for someone else. Responses use the hours-only serializer for every caller, including billing managers. Rates, reports, exports, approvals and calendar feeds are not in the public API in v1.
- **Rationale**: FR-010, FR-034. Keeping money out of the public API entirely removes one whole class of leak; nothing in the spec requires it there.
- **Alternatives considered**: Money fields for billing-manager tokens — rejected for v1. **Review**.

### R-15 Notifications, activity, measurement

- **Decision**:
  - In-app: existing `Notification` model with `entity_name="timesheet"` (and `"calendar_feed"`, `"time_export"`); the web notification list gets renderers for these. Email: dedicated Celery tasks and templates under `apps/api/templates/emails/time_tracking/`, sent with the existing email configuration. Texts carry hours only.
  - Work-item activity: entry create/change/delete written to `IssueActivity` (field `time_entry`) by the entry service, naming the actor and, when different, the person on whose behalf. Week activity and comments: new `TimesheetActivity` and `TimesheetComment`.
  - Measurement: structured records on a dedicated logger (`plane.time_tracking.events`) with a fixed allow-list of fields (event name, workspace id, project id, source, status code, duration, cache hit, counts). No rates, amounts, feed addresses, hosts or descriptions. Ratios in FR-055 (entries by source, submit-to-approve time, reject/reopen rates) are computable from the tables.
- **Rationale**: FR-005, FR-019, FR-054, FR-055; spec assumption "existing notification channels are reused".
- **Alternatives considered**: Extending the issue-notification task — rejected: it is built around issue subscribers.

### R-16 Rates and arithmetic

- **Decision**: `TimeRate` rows are append-only versions keyed by `(workspace, person, project or none, effective_from)`; a correction for the same key replaces the amount and is logged in `TimeRateActivity` with old and new values. Amounts are `Decimal(12,2)`, currency is a 3-letter ISO 4217 code validated against a fixed list. Value = minutes ÷ 60 × rate, rounded half-up to 2 decimals per line; totals are sums of rounded lines so exports and reports agree. A project override sets the bill rate only; cost always comes from the person's default. "No rate" is a distinct value, not zero. Rate targets must be people who are or were members of the workspace and projects of the workspace.
- **Rationale**: FR-032, FR-033, edge cases "no rate", "rate changed after export".

### R-17 Durations and rounding

- **Decision**: One server-side parser (`plane/utils/time_tracking/duration.py`) accepts `1h 30m`, `1h`, `90m`, and decimal hours (`1.5`, `1,5`); it returns minutes, then rounds to the workspace increment (nearest, at least one increment), then enforces 1–1,440. The web client has a matching helper in `packages/utils` for instant feedback only; the server result is authoritative.
- **Rationale**: FR-008.

### R-18 CSV import of a week

- **Decision**: Uploaded in the request body to the person's own timesheet endpoint; limits 256 KB and 500 lines; processed synchronously, each line through the resolver and the entry service; response lists a per-line result with only `ok`, `not_found`, `invalid`, `locked`, `disabled_or_not_found` collapsed to the same generic not-found where the reference is concerned. Imported entries have source `manual`. **Review** (limits and source value).
- **Rationale**: FR-016, US2-7.

### R-19 Frontend

- **Decision**: Routes under `apps/web/app/(all)/[workspaceSlug]/(projects)/time/` (`timesheet`, `approvals`, `reports`, `reports/[reportId]`, `exports`), registered in `apps/web/app/routes/core.ts`; settings pages under the existing workspace and project settings trees; MobX stores in `apps/web/store/time-tracking/`; services in `apps/web/services/time-tracking/`; components in `apps/web/components/time-tracking/`; primitives from `@makeplane/propel`, composites from `@plane/blocks`. Server data the viewer is not entitled to is never sent, so the client only decides layout. Calendar titles, response excerpts, descriptions and reject reasons are rendered as React text nodes, never as HTML. Strings go in a new `time-tracking` namespace in every locale using the `translate` skill.
- **Rationale**: `AGENTS.md` conventions; FR-050 (inert text).
- **Decision (frontend unit tests)**: `apps/web` has no unit-test runner; pure helpers (duration parsing, week arithmetic) live in `packages/utils` and vitest is added to that package the way `packages/services` has it. Component behaviour is covered by the backend contract tests plus the quickstart walkthrough.

## 3. Items for PM / eng-lead review

1. R-03 — archived projects accept no new time.
2. R-06 — a typed cell value is the day's total across sources.
3. R-07 — a workspace admin may reopen (not approve) their own week; workspace deletion is not blocked by approved time.
4. R-10 — Xero column set; export file retention of 7 days.
5. R-14 — public API is time entries only and never returns money.
6. R-18 — import limits and source value.
7. R-11 — follow-up: dedicated encryption key for stored feed addresses.

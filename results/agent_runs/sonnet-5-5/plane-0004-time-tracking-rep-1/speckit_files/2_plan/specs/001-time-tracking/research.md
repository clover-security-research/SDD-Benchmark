# Research: Time Tracking

No `NEEDS CLARIFICATION` markers remained in the spec; the items below are the technical decisions the plan depends on. The constitution file is an unfilled template, so `AGENTS.md` is the governing rule set.

## R1. Locking approved weeks without write races (FR-025, FR-026, US3-7)

- **Decision**: `Timesheet` row is the lock. All entry mutations (app, public API, timer stop, calendar conversion, move, delete) go through `TimeEntryService`, which runs in `transaction.atomic()` and does `Timesheet.objects.select_for_update()` on the week(s) involved (sorted by id for multi-week moves). Writes are refused when `status == approved`. Approve takes the same lock, checks `content_version == expected_version` supplied by the client, then sets the week and all its entries approved with one `UPDATE`. Every write increments `content_version`.
- **Rationale**: Postgres row locks give exact serialisation between a write and an approval with no window; a version counter gives "approval covers exactly what the approver saw" cheaply and survives reordering.
- **Alternatives**: DB trigger blocking updates (hidden logic, hard to test with Django); optimistic locking only (leaves a gap between check and write); advisory locks (no benefit over row locks).
- A week row is created on first write for the (user, workspace, week-start) so there is always a row to lock; creation is `get_or_create` guarded by a unique constraint.

## R2. Keeping rates private (FR-031/032, US4-6)

- **Decision**: A single helper `can_see_rates(user, workspace)` (workspace admin or `WorkspaceMember.is_billing_manager`). Serializers for entries/reports/exports are split: base serializers have no rate/value fields; a `…WithRates` subclass is chosen explicitly by the view. Reports compute value/cost/margin only when the flag is set. Activity records and notifications are built from base fields only. A test sweep iterates every registered time-tracking route as non-privileged users and asserts no key matching `rate|value|amount|cost|margin` appears.
- **Rationale**: Making leakage structurally impossible (field absent) is safer than filtering at the edge; also covers value÷hours inference.
- **Alternatives**: Output-filter middleware (fragile, misses cached data); DB views (does not solve cache).

## R3. Rate lookup and currency (US4, edge: currency)

- **Decision**: `MemberRate` rows `(workspace, member, project nullable, bill_rate, cost_rate, currency, effective_from)`; lookup picks the latest `effective_from ≤ entry.date`, preferring the project override for bill rate. Rates are `DecimalField(max_digits=12, decimal_places=2)` (non-negative check constraint). Reports/exports group by currency and never sum across currencies. Exports snapshot rate and amount into `TimeExportLine` at generation (FR-038).
- **Alternatives**: Storing rate on each entry (would be visible/editable per entry and break "entries use rate effective on date" after backdated rate changes).

## R4. Duration parsing and rounding (FR-008, US8-2)

- **Decision**: Server-side parser in `utils/time_tracking/duration.py` accepting `1h 30m`, `90m`, `1.5` (hours), `1:30`; returns minutes; rejects empty/negative/garbage. Rounding up to the workspace step happens in `TimeEntryService` on create/update only; result clamped to 1–1440. The web app uses the same grammar via a small TS util with a shared test-vector fixture so both agree. Spec max `date` = today+1 day in the person's timezone.

## R5. Running timer shared across devices (FR-002, US1-8)

- **Decision**: `RunningTimer` table with a unique constraint on `user` (one per person). Start does an atomic replace: in a transaction, stop-and-save any existing timer (creating a `timer` entry, subject to week locks) then insert the new one. Clients poll `GET /timer/` on window focus and every 60 s; elapsed time is computed from `started_at` server time. A sweep task (every 15 min) stops timers older than 24 h, saving 1,440 minutes dated to the start date and creating an in-app notification. If the start-date week is approved, the stop is refused and the timer stays running (spec edge case).
- **Alternatives**: WebSocket push through `apps/live` (more moving parts; polling is enough for v1).

## R6. Approver routing (FR-023, US3-1/2, edge cases)

- **Decision**: Pure function `route_approver(timesheet)` in `approval.py`: sums minutes per project; picks max (tie → project of latest entry); candidate = `project.project_lead`; skip candidate if it is the author, inactive, or not an active workspace member; fallback `Workspace.time_default_approver` (same filtering); else `approver = null` with `visible_to_admins = true` semantic (any workspace admin may act, authors excluded unless last-admin). Stored on `Timesheet.approver`. Re-route task triggered when an approver is deactivated/demoted (hook in the member-removal paths) — stored approver unchanged for lead changes.
- **Self-approval**: allowed only when the author is the only active workspace admin and no other candidate qualifies; recorded as `self_approved` in week activity.

## R7. Work-item reference resolution (FR-011, US2-2/3)

- **Decision**: `work_item_ref.resolve(user, workspace, text)` parses (a) URL with path `/<slug>/browse/<PROJ-N>/` or `/<slug>/projects/<pid>/issues/<id>/`, (b) `PROJ-N`, (c) UUID; the slug in a URL must equal the current workspace. Lookup is always filtered to projects where the user is an active member (guests respecting existing guest-visibility rules, `issue_hidden_from_guest`). Not found, no access, wrong workspace and unparseable all return the identical `404 {"error": "work_item_not_found"}` with equal timing characteristics (single query path). Used by timesheet rows, public API and later imports.

## R8. Calendar feed fetching and SSRF (FR-016–FR-022, US7)

- **Decision**: Reuse `plane.utils.url_security.pinned_fetch_following_redirects` (max 5 redirects, resolves/validates/pins each hop, no ambient proxies) with timeout 20 s and `read_capped_body(max_bytes=5 MB, max_seconds=20)`. The existing `resolve_and_validate(allowed_ips=…)` **skips the block check for allowlisted networks, including link-local**, so the workspace list is sanitised on save *and* on use: entries overlapping `169.254.0.0/16`, `fe80::/10`, `fd00:ec2::/32`, `100.100.100.200/32` or any other metadata/link-local range are dropped/rejected (FR-020, US7-5). Hostname entries in the admin list resolve to IPs at fetch time and are then re-checked against the same deny-list before pinning.
- Feed URL stored with Fernet (`plane.license.utils.encryption.encrypt_data`), `host` stored separately in plain text; the full URL is never serialised, logged or put in exceptions (errors are mapped to names such as `BlockedDestination`, `Timeout`, `TooLarge`, `HttpError`). Response excerpt (first 2 KB, decoded with `errors="replace"`) is stored only for allowed destinations; for blocked destinations only the error name is stored (US7-6). The UI renders it as text node content, never HTML.
- ICS parsing: `icalendar` + `recurring-ical-events` to expand occurrences for the current and previous week window; skip `VALUE=DATE` (all-day) and `TRANSP:TRANSPARENT`. Suggestion dedupe key `(feed, event_uid, occurrence_start)` unique.
- Sync scheduling: a beat task every 15 min enqueues one task per active, unpaused feed whose user opened the timesheet in the last 7 days (`last_opened_at` stamped by the timesheet GET). Sync-now throttle via Redis `SET NX EX 60`; the refusal returns `retry_after`. 10 consecutive failures sets `paused_at` and notifies; Sync now or reconnect clears it.
- **Alternatives**: Plain `requests` with `validate_url` (TOCTOU/redirect gaps); a separate fetch service (overkill).

## R9. Report performance and shared cache (FR-033–FR-036, US5)

- **Decision**: Aggregate in SQL with `Sum`/`Case` on `time_entries` joined to timesheet status (denormalised `approval_status` on entry avoids the join) and group-by fields. Indexes: `(workspace, date, project)`, `(workspace, user, date)`, `(timesheet)`. Redis cache key = `sha256(workspace_id | definition_json | audience)` where audience = `("all"|sorted project ids hash, "rates"|"norates")`; TTL 600 s; payload includes `computed_at`; `?refresh=1` bypasses (throttled). Built-in reports are the same engine with fixed definitions. A cache-stampede guard (`SET NX` lock with short TTL, others wait/poll up to 2 s) protects the 60-viewer Monday scenario. Label grouping uses `IssueLabel` join; response includes `overlapping_groups: true` and an explicit `unlabeled` group. Range validation: end ≥ start, ≤ 2 years.
- Perf validation: seed 2M entries in a benchmark test (marked `slow`) and assert p95 on the built-in reports; fall back to a nightly rollup table only if the benchmark fails (documented as the escape hatch, not built now).
- Guests are refused for reports unless `is_billing_manager` (spec Assumption).

## R10. Exports (FR-037–FR-039, US6)

- **Decision**: New `TimeExport` + `TimeExportLine` models (not reusing `ExporterHistory`, which has a different lifecycle and no snapshot/sent semantics), but reusing the existing storage upload + signed-URL + email mechanics from `bgtasks/export_task.py`. Generation runs in Celery, reads approved entries live inside one repeatable-read transaction, snapshots rates into lines, writes CSV(s) (`csv_safe` prefixes `'` to cells starting with `= + - @`, also tab/CR), one file per currency for payouts. Xero format is a column-mapping variant. "Mark sent" sets `sent_at/sent_by`; reopen checks `TimeExportLine` membership of the week's entries where export `sent_at` is not null. Month uniqueness (US6-5): a billing export for scope+month excludes entries already in a *sent* export of the same kind.
- **Download**: `GET /exports/<id>/download/` is permission-checked per request, then redirects to a short-lived presigned URL; the emailed link points at this endpoint, not at storage.

## R11. Notifications and activity (FR-028, FR-042)

- **Decision**: Reuse `Notification` + `email_notification_task` patterns for submitted/approved/rejected/paused-feed/stale-timer. Work-item activity uses `issue_activity` with verbs `time_entry_created/updated/deleted` and payloads limited to minutes/date/billable (no rates). Week activity is a new `TimesheetActivity` table.

## R12. Feature switches (FR-041, US8-1)

- **Decision**: Instance switch `ENABLE_TIME_TRACKING` in `instance_config_variables` (default on for self-managed; exposed in `/api/instances/` config). Workspace-level switch `Workspace.time_tracking_enabled` (default true). A DRF permission class `TimeTrackingEnabled` returns 404/`feature_disabled` on all new endpoints; per-project check returns code `time_tracking_disabled` (FR-003). Data untouched when off.

## R13. Frontend approach

- **Decision**: MobX stores under `apps/web/store/time-tracking/` registered in the root store; services in `packages/services/src/time-tracking`; types in `packages/types`. Timesheet grid is a controlled table with debounced cell saves (`PUT /timesheets/<id>/cells/`) sending the previously seen value for the "updated elsewhere" notice (last write wins, FR edge case). Header timer indicator mounts in the workspace header. All strings in a new `time-tracking` i18n namespace for every locale (use the `translate` skill). Primitives from `@makeplane/propel`.

## R14. Deletion guards and observability

- Work item/project delete views check for approved entries and return 409 `has_approved_time`. Metrics (FR-044) are emitted with the existing logging/OTLP utilities as counters (`time.timesheet.submitted`, `time.approval.seconds`, `time.calendar.suggestion.converted`, `time.report.latency_ms`, `time.report.cache_hit`).

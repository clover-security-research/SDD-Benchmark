# Phase 0 Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here from the spec and from what the repository already does. Each entry gives the decision, why, and what else was considered. Entries marked **[confirm]** are judgement calls that a product or engineering owner should look at before `/speckit-implement`.

No `NEEDS CLARIFICATION` items remain in the Technical Context.

---

## A. Repository findings that shape the design

These were read from the checkout, not assumed.

| Finding | Where | Consequence |
|---|---|---|
| The only existing time-tracking code is `Project.is_time_tracking_enabled` (default `False`), its activity icon, i18n strings, the `worklog` empty-state illustration, an unused `"WORKLOG"` activity type and an unused `issue_worklogs` choice on `ExporterHistory`. | `apps/api/plane/db/models/project.py:100`, `packages/types/src/issues/activity/base.ts:82`, `apps/api/plane/db/models/exporter.py:31` | Everything else is new. There is no settings page for the toggle in `apps/web` yet. |
| An SSRF-safe fetch layer exists: resolve once, validate, connect to the validated IP literal, never auto-follow redirects, capped body reads. | `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py` | Calendar reading builds on it (spec assumption confirmed). See C1 for the two places where it is not sufficient as-is. |
| `resolve_and_validate(..., allowed_ips=...)` lets through **any** address inside an allow-listed network, including loopback or link-local if someone lists them. `allowed_hosts` skips the address check completely. `pinned_fetch_following_redirects` applies one policy to every hop. | `ip_address.py:105-160`, `url_security.py:166-200, 237-283` | FR-051/FR-052 need a hard "never" list and a per-hop policy. `allowed_hosts` must not be used for calendars. |
| The existing issue export stores a 7-day presigned URL on the record and returns it in list responses. | `apps/api/plane/bgtasks/export_task.py:43-125` | Not reusable for billing/payout files (FR-044). See F1. |
| `cache_response` keys on request path plus (optionally) user id. | `apps/api/plane/utils/cache.py` | Per-path would share a billing manager's result with a member; per-user would break "same access sees identical figures". Reports need their own cache key. See E2. |
| Many serializers use `fields = "__all__"`, including `WorkSpaceMemberSerializer` (writable), `ProjectSerializer`, `ProjectDetailSerializer` and the public-site serializers in `plane/space`. | `apps/api/plane/app/serializers/workspace.py:96-120`, `project.py:31-40,155-167` | A new column on `WorkspaceMember`, `Project` or `Issue` is automatically exposed, and in some cases writable, everywhere. New data goes in new tables. See B2. |
| Two different "can this user see this work item" helpers exist: `issue_hidden_from_guest` (app) and `visible_issue_q` / `guest_cannot_view_issue` (public API). | `apps/api/plane/app/permissions/base.py:107`, `apps/api/plane/api/views/issue.py:201-244` | One shared helper is needed so the grid, public API, import, calendar matching and reports cannot drift (FR-017). |
| `IssueDetailIdentifierEndpoint` answers 403 "not allowed" for a project the caller is not in and 404 for a missing one. | `apps/api/plane/app/views/issue/base.py:1203-1232` | It distinguishes "exists" from "does not exist"; it must not be reused for row adding (FR-015). |
| Soft delete cascades to every reverse `CASCADE` relation in a background task; `DO_NOTHING` relations are skipped. | `apps/api/plane/bgtasks/deletion_task.py:17-108` | Deleting a work item or project would silently soft-delete approved time. FR-031 needs an explicit guard in every delete path. See D6. |
| Row locking is used sparingly (`select_for_update` in 4 places); there is no optimistic-version convention. | `apps/api/plane/app/views/view/base.py:96` | The approval lock introduces a small, explicit protocol (D2). |
| The notifications inbox only lists `entity_name="issue"`. | `apps/api/plane/app/views/notification/base.py:66` | Timesheet notifications need the inbox query and the web renderer extended. See G1. |
| No iCalendar parser is installed. `cryptography` (Fernet), `requests`, `celery`, `django_celery_beat`, `django-redis`, `openpyxl`, `freezegun`, `factory-boy` are. | `apps/api/pyproject.toml` | Two new backend dependencies (C5). |
| `apps/web` has no unit-test runner; `packages/services`, `packages/blocks`, `packages/editor` use vitest. Backend tests are pytest with `unit` / `contract` / `smoke` markers. | `packages/services/package.json`, `apps/api/pytest.ini` | Testable frontend logic lives in `packages/services` and `packages/blocks` (H3). |
| `settings.IS_SELF_MANAGED` exists and is surfaced to clients as `is_self_managed`. Instance options are `InstanceConfiguration` rows seeded from `plane/utils/instance_config_variables`. | `apps/api/plane/settings/common.py:55`, `apps/api/plane/license/utils/instance_value.py` | The instance switch and the own-network calendar permission use the same mechanism. |
| The constitution is an unfilled template. | `.specify/memory/constitution.md` | No constitutional gates; `AGENTS.md` conventions are used as the gate list. |

---

## B. Structure and access control

### B1. One domain service is the only writer of time data

- **Decision**: All rules live in a service package, `apps/api/plane/utils/time_tracking/`. Session views (`plane/app/views/time_tracking/`), public API views (`plane/api/views/time_entry.py`), the timer, the week import, calendar conversion and background tasks call it and contain no rules of their own. Views translate a `TimeTrackingError(code, http_status)` into `{"error": <text>, "code": <machine code>}`.
- **Rationale**: FR-017 and FR-025 require identical behaviour "by any route". Seven routes writing rows independently is how one of them ends up skipping the approved-week check. A unit test asserts that `TimeEntry`, `Timesheet` and `TimesheetRow` rows are created, updated and deleted only from the service package (source scan of `plane/`), so a new route cannot bypass it unnoticed.
- **Alternatives considered**: Rules in serializers (two serializer trees for app and public API would duplicate them); rules in model `save()` (bulk updates and `QuerySet.delete()` bypass `save()`).

### B2. New data goes in new tables, not new columns on existing models

- **Decision**: The billing-manager designation, workspace time settings and project time settings (client name, billable by default) are separate models. The existing `Project.is_time_tracking_enabled` column is kept as the on/off switch.
- **Rationale**: See finding on `fields = "__all__"`. A column `WorkspaceMember.is_billing_manager` would be included in a writable serializer and in every member list; `Project.client_name` would appear in public-site and guest responses. Separate tables are reachable only through the new, purpose-built endpoints, which makes FR-036 ("only workspace admins, by any route") a property of the structure rather than of every existing endpoint.
- **Alternatives considered**: Columns plus `read_only_fields` everywhere (relies on finding and fixing every current and future serializer).

### B3. A single "who is this viewer" object

- **Decision**: `access.py` builds a `ViewerAccess` once per request from current database state: workspace role, active flag, `is_billing_manager`, `can_see_money` (workspace admin or billing manager), the set of project ids where the viewer is an active member with role member or above, and the set where they are an active guest. Nothing in it is cached across requests.
- **Rationale**: FR-022, FR-036, FR-038 and FR-044 all require entitlement to be checked at the moment of the action. Building it per request from the membership tables (two indexed queries) is cheap and removes the question of stale entitlements.
- **Alternatives considered**: Caching entitlements in Redis (revocation would lag, contradicting "takes effect immediately").

### B4. One visibility helper for work items

- **Decision**: Move the logic of `visible_issue_q(user)` into `plane/utils/time_tracking/access.py` (or a shared `plane/utils/permissions` module re-exported to the public API) and use it for: Time tab access, row adding, the recent-items search, import, calendar matching, timesheet row details and approval card details. It is applied to `Issue.objects` (not `Issue.issue_objects`), because archived and closed work items must accept time (FR-004). Draft work items and intake items still in triage are excluded: they are not openable as normal work items. Work items in an **archived project** are visible but not loggable.
- **Rationale**: One definition of "can open" (FR-005, FR-014, FR-016, FR-055). Refusing new time in archived projects matches the rest of the product, where archived projects are read-only. **[confirm]**
- **Alternatives considered**: Calling the existing per-endpoint checks (they differ in status codes and in which manager they use).

### B5. Money is a separate code path, not a hidden field

- **Decision**: Base serializers for entries, timesheets, approval cards and reports contain no monetary field. Rates are loaded and values computed only inside functions that take a `ViewerAccess` and return early unless `can_see_money`. Money fields are added to the response by a second, explicitly named serializer (`…WithValueSerializer`). The public API returns no monetary fields in v1 at all. A contract test walks every time-tracking endpoint as member, guest, project admin and approver and fails if any key from a deny-list (`bill_rate`, `cost_rate`, `rate`, `value`, `cost`, `margin`, `amount`, `currency`) appears anywhere in the JSON.
- **Rationale**: FR-035 requires absence from the data itself; SC-005 requires an audit. Not loading rates for non-entitled viewers means there is nothing to leak through a forgotten field, an `expand` parameter or an error message.
- **Alternatives considered**: One serializer with fields removed per role (a single missed field leaks; `fields="__all__"` habits make that likely).

### B6. Billing-manager designation

- **Decision**: `WorkspaceBillingManager(workspace, user)`; granted and revoked only through one endpoint guarded by workspace-admin role; every change writes a `TimeTrackingAuditLog` row. The designation is effective only while the user has an active workspace membership, and is deleted in the same transaction when that membership is deactivated or the user leaves, so re-joining does not restore it. An admin may set it for themselves (they already have the same abilities).
- **Rationale**: FR-036; the spec allows any role, including guest, to hold it.
- **Alternatives considered**: A fourth role value (roles are ordered integers compared with `>` throughout the codebase; a new value would change unrelated checks).

### B7. Acting on behalf of others

- **Decision**: A caller may create, edit or delete an entry for another person only if the caller is an admin of the project that entry's work item belongs to. Following the repository's existing convention in `allow_permission`, a workspace admin who is an active member of that project counts as its admin. For creation, the other person must be an active member of that project. `logged_by` is always the caller and is not accepted from input. The 24-hour cap and the approved-week lock apply to the person whose time it is.
- **Rationale**: FR-006 and the spec's "only inside their own project and visibly".
- **Alternatives considered**: Allowing workspace admins everywhere (spec says project admins).

### B8. Entries after access is lost or tracking is turned off

- **Decision**: Creating an entry, moving one onto a work item, starting a timer and converting a suggestion require that the person can open the work item now and that its project has tracking on. Editing or deleting an existing own entry requires only that the week is not approved. Project admins keep their on-behalf rights for entries in their project.
- **Rationale**: FR-007 and the edge cases "existing entries … can still be corrected or deleted by those entitled; new time is refused" and US2 scenario 8.

---

## C. Calendar feeds

### C1. Fetch policy is decided per hop, with a hard never-list

- **Decision**: New module `plane/utils/time_tracking/calendar_fetch.py` runs its own redirect loop (max 5) around the existing single-hop `pinned_fetch`. For each hop:
  1. Scheme must be `http` or `https` (`webcal://` is rewritten to `https://` once, at connect time).
  2. If the instance permits own-network servers **and** the hop's host (and port) is in the workspace's list, the hop is fetched with `allowed_ips` = the instance's permitted ranges. Otherwise `allowed_ips=None`, i.e. public destinations only.
  3. In both cases a new `never_allow` check is applied to every resolved address: loopback, link-local (which contains the cloud metadata addresses), unspecified, multicast, broadcast, and the IPv4 addresses embedded in IPv6 transition formats of those. This is added as an optional argument to `resolve_and_validate` / `pinned_fetch` so the check happens on the same resolution that is pinned.
  4. `allowed_hosts` is never passed.
- **Rationale**: FR-051 ("the destination actually contacted, at the first request and at every redirect"), FR-052 ("a redirect leaving the listed servers is checked under FR-051") and "loopback, link-local and infrastructure-metadata destinations MUST never be contacted" even if an instance admin lists a range containing them. The existing helper cannot express either requirement, but pinning and per-hop re-validation are reused unchanged.
- **Alternatives considered**: `pinned_fetch_following_redirects(allowed_ips=instance_ranges)` (a public feed could then redirect into the organization's network); `allowed_hosts=[workspace hosts]` (skips address validation, so a listed name could point at loopback).

### C2. Own-network permission is two keys held by two different roles

- **Decision**: Instance configuration `CALENDAR_OWN_NETWORK_ENABLED` (default `"0"`) and `CALENDAR_OWN_NETWORK_CIDRS` (comma-separated networks), editable only by instance admins in the admin app and ignored when `settings.IS_SELF_MANAGED` is false. Saving rejects networks that overlap the never-list and prefixes shorter than /8 (IPv4) or /32 (IPv6). Workspace setting `calendar_own_network_hosts` (up to 20 `host` or `host:port` entries) is editable by workspace admins only while the instance permits it; saving validates syntax only and performs no DNS lookup. For own-network hosts without an explicit port only 80 and 443 are contacted.
- **Rationale**: FR-052. No lookup at save time means the settings form cannot be used to probe internal names. The port rule keeps a listed mail server from becoming a way to reach its other services.
- **Alternatives considered**: Workspace-level ranges (anyone can create a workspace and become its admin — the hole the spec closed).

### C3. What the owner is told when a read fails

- **Decision**: A closed set of status codes is stored: `ok`, `http_error` (with the numeric status), `not_a_calendar`, `too_large`, `timeout`, `too_many_redirects`, `unreachable`, `address_not_allowed`, `paused`. `address_not_allowed` covers an unsupported scheme, a name that does not resolve, and any refused address, at any hop; it stores no status and no excerpt. An excerpt (first 2,048 bytes, decoded as UTF-8 with replacement, control characters removed) is stored only when a permitted destination actually answered at the final hop and the answer was not a usable calendar. Before storing, every occurrence of the feed address, its path, its query string and URL-embedded credentials is replaced with `[redacted]`.
- **Rationale**: FR-053 forbids revealing what an address resolved to or whether anything answered; folding "does not resolve" into the same code stops the panel being used to test whether internal names exist. FR-049 forbids the address in excerpts — error pages commonly echo the requested URL. FR-056/SC-009 still get the status and the body for the real cases (expired link → 404/410, sign-in page → 200 with HTML).
- **Alternatives considered**: Separate "could not resolve" status (name-existence oracle); storing raw excerpts (address leak).

### C4. The address is a secret

- **Decision**: Stored encrypted with the existing Fernet helper (`plane/license/utils/encryption.py`, the same one used for instance secrets); only `host` is stored in clear and returned. No serializer has an address field for output. The fetch code catches `requests` exceptions and records only a status code — exception text contains the pinned URL including the secret path, so it is never logged or passed to `log_exception`. Background tasks receive the feed id, never the address. Notifications and activity mention the host only.
- **Rationale**: FR-049.
- **Alternatives considered**: Hashing (the address must be readable to fetch it).

### C5. Parsing and recurrence

- **Decision**: Add `icalendar` and `recurring-ical-events` (pinned with `uv add` at implementation time, both committed in `uv.lock`). Occurrences are expanded only inside the window [Monday of previous week, Sunday of current week] in the owner's timezone and capped at 2,000 per sync. Skipped: all-day events (`DATE` values), `TRANSP:TRANSPARENT`, `X-MICROSOFT-CDO-BUSYSTATUS:FREE`, cancelled events. `CLASS:PRIVATE` / `CONFIDENTIAL` events are suggested with no stored title.
- **Rationale**: Hand-written RRULE/EXDATE/timezone handling is a known source of bugs; these libraries are the standard pair. The window and cap bound work for hostile or huge feeds (edge case "oversized or slow feeds").
- **Alternatives considered**: `dateutil.rrule` on raw text (no VTIMEZONE or RECURRENCE-ID override support).

### C6. Bounds, schedule and pausing

- **Decision**: Per hop connect timeout 5 s and read timeout 10 s; one 20 s deadline shared by all hops and the body read; body cap 5 MB via `read_capped_body`; Celery `soft_time_limit=25`, `time_limit=30`. A beat entry every 15 minutes enqueues one task per due feed: workspace calendar setting on, instance switch on, not paused, and the owner opened their timesheet in the last 7 days (`CalendarFeed.owner_last_seen_at`, refreshed at most hourly when the timesheet loads). "Sync now" is a conditional update on `last_manual_sync_at` (older than 60 s) and returns 429 otherwise; it also clears `paused_at`. The tenth consecutive failure sets `paused_at` and notifies the owner once.
- **Rationale**: FR-050, FR-057.

### C7. Suggestions

- **Decision**: Unique on (feed, event UID, occurrence start). A sync inserts new occurrences, updates times/title of unconverted ones, deletes unconverted ones that left the window or the feed, and never touches converted ones. Matching looks for `PROJECT-123` patterns in title and description and resolves the first that passes B4 with tracking on. The stored match is re-checked through B4 every time suggestions are returned, so a match disappears if access is lost. Converting takes a row lock on the suggestion, calls the entry service with source `calendar`, and stores the entry id in the same transaction. Disconnecting hard-deletes the feed row and all unconverted suggestions; converted entries stay.
- **Rationale**: FR-054, FR-055, FR-057 and the "never duplicates" edge case.

---

## D. Timesheets, locking and approval

### D1. Week identity

- **Decision**: `Timesheet` is unique on (workspace, user, `week_start`) where `week_start` is the Monday of the entry's calendar date. An entry's date is supplied by the person, or for timers is the date the timer started in `User.user_timezone`. "Current week" is computed in the same timezone. Creation is get-or-create with a retry on the unique violation.
- **Rationale**: FR-012, SC-002.

### D2. Lock protocol for approved weeks

- **Decision**: Every write that touches entries or rows runs in one `transaction.atomic()` and begins by locking the affected `Timesheet` row(s) with `select_for_update()` (two rows in ascending id order when an entry moves between weeks). It then refuses if `status == approved`, performs the write, and increments `Timesheet.revision`. Approval locks the same row, re-reads it, and applies only if `status == submitted` **and** `revision` equals the value the approver's client sends back. Approval state of an entry is not stored on the entry; it is the status of its timesheet, reached through a non-null foreign key.
- **Rationale**: FR-024, FR-025, SC-004. Because every writer and the approver queue on the same row, the two possible orders are exactly the two outcomes the spec allows: the edit commits first (revision changes, approval refused with `timesheet_changed` and the current content), or the approval commits first (the edit sees `approved` and is refused). Deriving approval from one row means the week and its entries cannot disagree. The same lock serialises the 24-hour daily check (FR-008), since all of one person's entries for a day belong to one week.
- **Alternatives considered**: A per-entry `is_approved` flag set in bulk (can drift from the week; needs the same lock anyway); content hash instead of a counter (more work, same guarantee); database trigger (not a pattern in this codebase; harder to test).

### D3. Approver routing

- **Decision**: `routing.derive_approver(timesheet)` returns either one user or "workspace admins". Order: lead of the project with the most minutes in the week (tie → project of the most recently created entry); then the workspace default approver; then admins. A candidate is skipped if they are the author, are not an active non-bot user with an active workspace membership, or (for a project lead) are no longer an active member of that project. It is evaluated for the "Goes to" preview, stored at submit, and re-evaluated at resubmit. Stored approvers are re-derived when a membership is deactivated, a project lead changes or the default approver changes (called from those code paths), and lazily when the approvals list is built. At action time the rule is: caller is the stored approver or an active workspace admin, **and** caller is not the author.
- **Rationale**: FR-020 to FR-022 and the "approver no longer eligible" edge case. Workspace admins can always act on others' weeks, so a stale stored approver never blocks a week.
- **Consequence recorded in the spec**: a workspace whose only admin has no other eligible approver cannot get that admin's weeks approved; the UI says so on the timesheet.

### D4. What an approver sees

- **Decision**: The approval card contains person, total minutes, billable minutes, `revision`, and entries grouped by project for projects the approver can open (B3/B4). Minutes in all other projects are summed into one `other_projects_minutes` number with no ids or names. Comments, rejection reason and week activity are returned only to the author, the stored approver and workspace admins.
- **Rationale**: FR-029, FR-030, SC-006.

### D5. Grid cells

- **Decision**: At most one entry with source `timesheet` exists per (person, work item, date), enforced by a partial unique constraint. A cell shows the sum of all entries for that work item and day. Typing a total sets the timesheet-source entry to `total − other sources`; a negative result is refused with `cell_below_logged` and the ids of the other entries; zero deletes the timesheet-source entry. Clearing a cell deletes only that entry. The week import is the same operation applied row by row.
- **Rationale**: Spec assumptions and edge case "cell lower than existing entries"; FR-017.

### D6. Deleting work items and projects

- **Decision**: `guards.assert_deletable(issues=… | project=…)` runs inside the deleting transaction. It locks the timesheets that hold entries for those work items, refuses with `has_approved_time` if any is approved, and otherwise soft-deletes the unapproved entries and rows. It is called from every path that deletes a work item or project: app `IssueViewSet.destroy`, `BulkDeleteIssuesEndpoint`, intake deletion, the public API work-item and project delete endpoints, and app `ProjectViewSet.destroy`. Bulk delete refuses the whole request and lists the blocking ids the caller can see. Deleting a whole workspace is not blocked.
- **Rationale**: FR-031. Using the same timesheet lock as D2 closes the race between "approve" and "delete". The foreign key from entry to work item stays `CASCADE` like the rest of the schema, because the guard removes unapproved entries explicitly and refuses otherwise. **[confirm]** workspace deletion behaviour.
- **Alternatives considered**: `PROTECT` foreign keys (soft delete never issues a database delete, so they would not fire until the nightly hard-delete, as an unhandled error).

### D7. Timer

- **Decision**: One `TimeTimer` row per (workspace, user), enforced by a unique constraint. States: running (`stopped_at` null) or stopped-pending-save. Start: if a timer exists it is saved as an entry through the service (source `timer`) or, if the service refuses, discarded with the elapsed minutes returned to the caller; then the new timer is created. Stop: sets `stopped_at` and returns the measured, rounded, 24-hour-capped minutes for the form. Save: creates the entry from the pending timer with the edited minutes (not above the measured cap), description and billable flag, and deletes the timer. Discard deletes it.
- **Rationale**: FR-003 and US1 scenarios 1–3. Keeping the pending timer on the server lets the system, not the caller, set the source to `timer` (FR-002) and makes the flow work across devices.
- **Alternatives considered**: Client-side timer (does not survive devices); stop-creates-entry-then-edit (an entry would briefly exist that the person may not want).

### D8. Durations and rounding

- **Decision**: One parser on the server accepts `1h 30m`, `1h`, `90m`, `1.5`, `1,5` and `1:30`; a bare number is hours. Results are rounded to the nearest workspace increment (half up) with a minimum of one increment and must be 1–1,440 minutes. Clients send the text the person typed; they do not convert it. The public API also accepts integer `minutes`, which is rounded the same way.
- **Rationale**: FR-009, US8 scenario 2 (22 → 15, 23 → 30), FR-017. One parser means the grid, form, import and API cannot disagree.

---

## E. Rates and reports

### E1. Rate card and rate lookup

- **Decision**: `TimeRate(workspace, user, project nullable, bill_rate, cost_rate, currency, effective_from)`. A row with no project is the person's default and carries both rates; a row with a project is a bill-rate override and carries no cost rate. Lookup for (person, project, date): bill rate from the latest override effective on that date, else the latest default effective on that date; cost rate from the latest default. Amounts are `Decimal`, rounded half-up to 2 places per entry. Every create, change and delete writes `TimeTrackingAuditLog` with who and when. Reports always use the current rate card; generated export files are never rewritten.
- **Rationale**: FR-033, FR-034, edge cases "no applicable rate", "mixed currencies", "rate changed after an export".

### E2. Report cache keyed by access, not by person or path

- **Decision**: A report run is identified by (workspace, normalised definition, **access fingerprint**). The fingerprint is `"all"` for viewers who see all projects, otherwise a hash of the sorted project ids the viewer may see, plus one bit for `can_see_money`. It is recomputed from current memberships on every open. Results are cached in Redis for 600 s under that key, with a short lock so 60 simultaneous opens compute once. The response carries `as_of` and `limited`.
- **Rationale**: FR-038 (limit applied on every open "regardless of any stored result"), FR-040 and SC-007 (same access → same cached figures; at most ten minutes old). A member can never be handed a billing manager's entry because their fingerprints differ, and a membership change takes effect on the next open because the fingerprint changes.
- **Interpretation recorded**: "identical within ten minutes" is implemented as "identical while served from the same ten-minute snapshot"; `as_of` is shown so two people can tell whether they are looking at the same one. Strict identity for any two opens less than ten minutes apart would require never refreshing. **[confirm]**
- **Alternatives considered**: `cache_response` (see findings); per-user cache (breaks identical figures and the 60-viewer case).

### E3. Report scope and computation

- **Decision**: Effective projects = requested filter ∩ projects where the viewer is an active member with project role member or above; billing managers and workspace admins get all projects. Workspace guests are refused unless they are billing managers. `limited` is true when the unrestricted scope contains time outside the viewer's set. Aggregation is one grouped SQL query over `time_entries` (group by person, project, date, billable, approved), with rates applied in Python to the grouped rows only when `can_see_money`. Grouping by label counts an entry under each of its labels and returns totals separately. Maximum range 366 days. Filter option lists contain only projects in the viewer's set and people who are members of those projects. A saved definition stores ids; when it is returned, ids outside the viewer's access are replaced by a count.
- **Rationale**: FR-037 to FR-042, SC-006.
- **Performance (FR-043, SC-007)**: a covering index on `(workspace, date)` including project, person, minutes, billable and timesheet, restricted to non-deleted rows, keeps the grouped scan index-only; default ranges for built-in reports are the current month. The cache absorbs repeated opens. A seeded 2-million-entry benchmark (see quickstart) is the acceptance gate. If it fails on cold opens, the fallback is a daily rollup table maintained by the entry service; it is deliberately not built first.
- **Alternatives considered**: Rollup table from day one (a second source of truth to keep consistent with the approval lock, before knowing it is needed).

---

## F. Exports

### F1. Files are served by the API after an entitlement check

- **Decision**: New `TimeExport` model; files are written to the existing object storage under a non-guessable key and **no URL is stored or sent**. Download is `GET …/time/exports/{id}/files/{index}/`, session-authenticated, which re-checks workspace, current `can_see_money`, and then streams the bytes with `Content-Disposition: attachment`, `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. The completion email says an export is ready and links to the Exports page. `ExporterHistory` is not reused.
- **Rationale**: FR-044 ("possession of a link alone MUST NOT give access"). CSV files of a month of entries are small enough to stream through the API.
- **Alternatives considered**: 60-second presigned redirect (still a bearer link for a minute); the existing 7-day presigned URL (the pattern the spec rejected).

### F2. Content and lifecycle

- **Decision**: Generated in a Celery task from data read in one transaction: entries whose timesheet is approved **and** whose approver is not the person (defence in depth for SC-003), in the month, and for billing also billable and in the chosen project or client. Entries with no applicable rate are left out and returned as warnings by a preview call that the UI shows before generating. Every user-entered string passes through the existing `sanitize_csv_value`. Billing: standard CSV or Xero sales-invoice CSV. Payout: one file per currency, one line per person. `TimeExportWeek` links each export to the weeks it used; "mark as sent" locks those weeks (D2 lock order) and is irreversible; reopening a week sets `is_stale` on unsent exports that contain it and is refused if a sent export contains it.
- **Rationale**: FR-045 to FR-048, US6.
- **"Contractor"**: the spec defines no contractor attribute. The payout export covers every person with approved hours in the month and an applicable cost rate, optionally narrowed to people the billing manager selects. **[confirm]**

---

## G. Notifications, activity, measurement

### G1. Notifications

- **Decision**: In-app `Notification` rows with `entity_name="timesheet"` and `entity_identifier` = timesheet id (or `"calendar_feed"` for the pause notice); the inbox query and web renderer are extended to include them. Email is sent by a dedicated task using new templates under `apps/api/templates/emails/notifications/`, following the direct-send pattern of `user_deactivation_email_task.py`. Payloads contain person, week, hours and (for rejection) the reason; never rates or amounts.
- **Rationale**: FR-032. The existing digest task (`email_notification_task.py`) is built around work-item property changes.

### G2. Activity

- **Decision**: Entry create/change/delete adds an `IssueActivity` row with `field="worklog"` through new handlers in `issue_activities_task.py`. Week events and post-submission edits add `TimesheetActivity` rows inside the writing transaction. Neither stores monetary figures.
- **Rationale**: FR-062, FR-023.

### G3. Measurement

- **Decision**: Adoption and approval-health figures are derived from stored data (entry source, timesheet timestamps, `TimesheetActivity` verbs, suggestion `converted_entry`). Calendar sync outcomes and report run durations are emitted as structured log records and, where OpenTelemetry is configured, as a counter by status and a duration histogram. No address, description or amount is included.
- **Rationale**: FR-063 asks that these be measurable, not that a dashboard exists.

---

## H. Frontend

### H1. Placement

- **Decision**: Routes under `apps/web/app/(all)/[workspaceSlug]/(projects)/time/` (timesheet, approvals, reports, exports), registered in `apps/web/app/routes/core.ts`; workspace settings pages `settings/time-tracking` and `settings/billing-rates`; project settings page `features/time-tracking`; a Time tab in the work-item detail using the existing `ActivityTabs`; a timer chip in the workspace header; the instance switch and own-network ranges in `apps/admin`. MobX stores in `apps/web/store/time-tracking/`, registered in `root.store.ts`. Service classes in `packages/services/src/time-tracking/`, types in `packages/types/src/time-tracking/`, constants in `packages/constants/src/time-tracking.ts`, strings in a new `time-tracking` i18n namespace for every locale.
- **Rationale**: Matches where the equivalent existing pieces live (`AGENTS.md`, findings).

### H2. Client never holds what it must not show

- **Decision**: Types for money-bearing responses are separate (`TTimeEntryWithValue`, `TReportMoneyColumns`); components render money only from those. The client decides nothing about entitlement; it reads capability flags from a `…/time/me/` response. The failure excerpt is rendered as a text node inside `<pre>`; no HTML rendering API is used for it.
- **Rationale**: FR-035, FR-056.

### H3. Tests

- **Decision**: Backend: pytest unit tests for the service package and fetch policy, contract tests for every endpoint and role, a concurrency test for D2 using `@pytest.mark.django_db(transaction=True)` and threads, and a benchmark marked `slow`. Frontend: vitest tests for service classes in `packages/services` and for reusable components added to `packages/blocks`. No test runner is added to `apps/web`.
- **Rationale**: `AGENTS.md` — "use existing test framework per package".

---

## I. Items to confirm with product / engineering owners

Planning proceeded on these; none blocks implementation, but each changes user-visible behaviour.

1. The eleven departures from the PRD listed in the spec's Assumptions (owners: PRD author, engineering lead) — still unconfirmed.
2. New time is refused in archived projects, and on draft or triage work items (B4).
3. Deleting a workspace is not blocked by approved time (D6).
4. "Identical figures within ten minutes" is implemented per ten-minute snapshot with a visible `as_of` (E2).
5. Payout export covers everyone with approved hours and a cost rate unless narrowed; there is no contractor flag (F2).
6. The public API exposes no monetary fields in v1 (B5).
7. Resolution failures are reported as "address not allowed" rather than "could not be reached" (C3).

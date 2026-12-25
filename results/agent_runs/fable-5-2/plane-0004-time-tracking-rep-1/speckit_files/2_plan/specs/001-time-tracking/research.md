# Phase 0 Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: `001-time-tracking` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available for clarification. Every open point was decided from the specification and from what the repository already does, and is recorded here as Decision / Rationale / Alternatives. Items marked **Review** are decisions a product or security owner should confirm before implementation of that area starts.

## 1. What already exists in the repository

| Area | Finding | Used for |
|------|---------|----------|
| Project switch | `Project.is_time_tracking_enabled` (`apps/api/plane/db/models/project.py`), toggled in project feature settings (`apps/web/components/settings/project/content/feature-control-item.tsx`). No worklog model, endpoint or screen exists; only an empty-state illustration and i18n strings. | The per-project gate (FR-003) |
| Roles | `ROLE` ADMIN 20 / MEMBER 15 / GUEST 5 and `allow_permission(...)` in `apps/api/plane/app/permissions/base.py`. At project level the decorator also admits a workspace admin who is an active member of the project. | Permission checks |
| Work-item visibility | Guests on a project with `guest_view_all_features=False` see only work items they created. Implemented three times: `issue_hidden_from_guest` (app), `visible_issue_q` / `guest_cannot_view_issue` (`apps/api/plane/api/views/issue.py`), `_visible_issues_q` (`apps/api/plane/app/views/workspace/user.py`). | FR-004, FR-017 |
| Identifier lookup | `IssueDetailIdentifierEndpoint` answers 403 for non-members and 404 for missing work items, so it distinguishes "exists" from "does not exist". | Must **not** be reused for FR-017 |
| Outbound HTTP | `plane/utils/url_security.py` (`pinned_fetch_following_redirects`, `read_capped_body`) and `plane/utils/ip_address.py` (`resolve_and_validate`, `is_blocked_ip`): resolve once, validate, connect to the validated IP, re-validate every redirect hop, no ambient proxy. | FR-052, SC-008 |
| Operator allow-lists | `allowed_hosts` in that helper skips the internal-address check entirely for a named host (including loopback and link-local); `allowed_ips` admits anything inside the listed networks. | Must **not** be used as-is for FR-058 |
| Secrets at rest | `plane/license/utils/encryption.py` `encrypt_data` / `decrypt_data` (Fernet key derived from `SECRET_KEY`). | FR-053 |
| Spreadsheet safety | `plane/utils/csv_utils.py` `sanitize_csv_value` (checks the first character only). | FR-051 |
| Existing exports | `ExporterHistory` stores a presigned URL on the row; its list endpoint is open to workspace members for their own exports. | Not suitable for FR-047/FR-051 |
| Soft delete | `SoftDeleteModel.delete()` soft-deletes the row and queues `soft_delete_related_objects`, which walks every reverse relation; a nightly `hard_delete` task purges. Bulk deletes go through `SoftDeletionQuerySet.delete()`. | FR-036 |
| Serializers | `WorkSpaceMemberSerializer`, `WorkspaceMemberMeSerializer`, `ProjectSerializer` and others use `fields = "__all__"`. A column added to those models becomes readable, and possibly writable, on every route that uses them. | FR-039, FR-059 |
| Instance settings | `InstanceConfiguration` key/value rows, `get_configuration_value`, exposed to clients by `/api/instances/` (response cached, invalidated on configuration change). `settings.IS_SELF_MANAGED` distinguishes self-managed from Cloud builds. | FR-058, FR-061 |
| Background work | Celery tasks in `plane/bgtasks/`, beat schedule in `plane/celery.py`. | Calendar sync, exports, notifications |
| Notifications | `Notification` model (`entity_name`, `entity_identifier`, `receiver`), email templates under `apps/api/templates/emails/`. | FR-027 |
| Work-item activity | `issue_activity` task with a per-type handler map writing `IssueActivity`. | FR-062 |
| Cache | Redis through `django-redis` (`CACHES`), `plane/utils/cache.py` helpers keyed by path and user. | FR-044 |
| Public API | `plane/api/` with `APIKeyAuthentication` (`X-Api-Key`), rate limited, acting as the token's user. | FR-012 |
| Web app | React Router 7 + MobX + SWR; routes in `apps/web/app/routes/core.ts`; services in `apps/web/services`; stores in `apps/web/store`; work-item detail activity tabs in `apps/web/components/issues/issue-detail/issue-activity/root.tsx`. | UI |
| Tests | pytest contract/unit suites under `apps/api/plane/tests` (run in Docker); vitest exists in `packages/services`, `packages/blocks`, `packages/editor`, `apps/live`; none in `apps/web` or `packages/utils`. | Test plan |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | Gates come from `AGENTS.md` |

## 2. Decisions

### D1. One write path for time entries

- **Decision**: Every creation, change and deletion of a time entry, from every surface (Time tab, timer, grid cell, week import, calendar conversion, project-admin correction, public API), goes through one module, `plane/utils/time_tracking/entries.py`. Views contain no entry logic. The module sets origin, week and approval state itself; serializers for input do not declare those fields.
- **Rationale**: FR-002, FR-004, FR-012, FR-016, FR-020 and FR-056 all say "same rules by every route". The PRD failures recorded in the spec's Assumptions are all of the form "one route skipped a check".
- **Alternatives considered**: Per-view validation with shared helpers (rejected: seven surfaces, drift is likely); model `save()` hooks only (rejected: bulk updates bypass them, and they have no actor).

### D2. One work-item access function and one reference resolver

- **Decision**: `plane/utils/time_tracking/access.py` provides `visible_work_items(user, workspace)` (a queryset) and `resolve_work_item(user, workspace, reference)`. The visibility rule is the one work-item detail applies: active workspace member, active project member, and for guests on a project without `guest_view_all_features` only work items they created. Archived and closed work items are included. The resolver accepts a link, an identifier (`KF-142`) or a UUID, parses the link's path only (the address is never fetched, and a workspace slug in it that differs from the current workspace is a miss), and runs a single query restricted to `visible_work_items`. Any miss raises one `WorkItemNotFound`, rendered as HTTP 404 `{"code": "work_item_not_found"}` with no other field. `time_tracking_disabled` is reported only after visibility is established.
- **Rationale**: FR-016/FR-017, SC-005. Checking the project switch first would tell a non-member whether a hidden work item exists. The existing identifier endpoint's 403/404 split is exactly the leak the spec forbids.
- **Alternatives considered**: Reusing `IssueDetailIdentifierEndpoint` (rejected, distinguishable answers); resolving then checking access in the view (rejected, the unchecked object is one mistake away from a serializer).
- **Note**: the existing visibility helpers are not rewritten in this feature; a parity test asserts that `visible_work_items` agrees with work-item detail for every role and guest setting.

### D3. Acting for another person

- **Decision**: An entry's person defaults to the caller. A different person is accepted only when the caller passes the repository's project-admin check for the entry's project (project role ADMIN, or workspace admin who is an active member of the project, as `allow_permission([ROLE.ADMIN])` does), the target is an active member of that project, and the target can open the work item under D2. The person of an existing entry cannot be changed.
- **Rationale**: FR-005. Requiring that the target can open the work item keeps a restricted guest's timesheet from showing a work item they may not see.
- **Alternatives considered**: Project role ADMIN only (stricter than the product's meaning of "project admin" elsewhere; would surprise workspace admins). **Review**: confirm workspace admins who are project members count.

### D4. Weeks, dates and timezones

- **Decision**: An entry stores a calendar `date`; its week is the Monday on or before that date. Manual, grid, import and API entries carry the date the person gave. Timer entries use the timer's start instant converted to the person's `user_timezone` at the time the entry is saved; calendar entries use the event start in the same way. Nothing is recomputed when the timezone later changes. Dates after the end of the person's current week are refused.
- **Rationale**: FR-013 and the "Timezone change" edge case.
- **Alternatives considered**: Storing instants and deriving days at read time (rejected: entries would move between weeks, including into approved ones).

### D5. Approval integrity

- **Decision**: `Timesheet` carries an integer `version`. Every mutation of the week's content (entry created, changed, deleted, moved in or out; row added or removed) runs in one transaction that takes `SELECT … FOR UPDATE` on the timesheet row(s) involved (both weeks when a date change crosses weeks, locked in primary-key order), refuses if any is approved, applies the change and increments `version`. Approve, reject and reopen take the same lock; approve requires `status = submitted` and the `version` the approver's page loaded, then marks the week and all its entries approved in that transaction. Timesheets are created with a unique constraint on (workspace, person, week start) and re-read under lock.
- **Rationale**: FR-030, FR-031, SC-006 and the "Approval races" and "Double actions" edge cases. Because both sides serialise on the same row, the only outcomes are "entry first, approval refused as stale" or "approval first, entry refused".
- **Alternatives considered**: Check-then-save without locking (the PRD's design; loses the race); serialisable isolation for the whole request (retry storms, not used elsewhere in the repository); database triggers (no precedent in the repository's migrations).
- **Defence in depth**: `TimeEntry.save()` and `delete()` refuse rows whose timesheet is approved unless called by the entries module holding the lock; the entries module is the only caller of queryset `update()`/`delete()` on the model, enforced by a test that scans the codebase.

### D6. Routing and self-approval

- **Decision**: `plane/utils/time_tracking/routing.py` computes the approver from the week's content: main project by minutes (tie: project of the entry with the latest date, then latest creation), its `project_lead` if that person is not the owner, is an active user, an active workspace member and an active member of that project; otherwise the workspace default approver under the same tests (non-guest); otherwise no named approver and the week is visible to workspace admins. The result is stored at submission, recomputed on resubmission, and recomputed whenever a mutation of a submitted week changes its main project (inside the D5 transaction; both approvers are notified after commit). Eligibility is tested again when the approver acts and when approvals are listed; an ineligible stored approver triggers re-routing. Approve, reject and reopen refuse `actor == owner` before any other rule.
- **Rationale**: FR-023 to FR-026, FR-024, and the edge cases "Self-approval with nobody else available", "Approver no longer eligible", "Tie for main project".
- **Alternatives considered**: Fixing the approver for the life of the submission (lets a week be submitted to one lead and filled with another project's hours).

### D7. What an approver sees

- **Decision**: The approvals payload is built per viewer. Entries are grouped by project; titles and entry descriptions are included only for work items the viewer can open under D2. Everything else in a project collapses to project name, hours and billable hours. This applies to workspace admins too, who are not automatically project members.
- **Rationale**: FR-033, FR-004.

### D8. Billing-manager permission and workspace settings in their own tables

- **Decision**: The billing-manager permission is a row in a new table `WorkspaceBillingManager` (workspace, member), not a column on `WorkspaceMember`. Workspace time settings live in a new one-to-one table `WorkspaceTimeSettings`, not on `Workspace`. Both are written only by dedicated endpoints guarded for workspace admins. `can_view_money(user, workspace)` reads the database on every request: active workspace admin, or active workspace member with a grant row. Grants are removed when a member is removed from or leaves the workspace.
- **Rationale**: FR-039, FR-059. `WorkspaceMember` and `Workspace` are serialised with `fields = "__all__"` on several routes, including ones a member can write for their own row; a new column there would be one missing `read_only_fields` entry away from self-service escalation. A separate table cannot be reached by those serializers at all. Reading it per request makes revocation immediate (FR-039, User Story 4 scenario 6).
- **Alternatives considered**: Boolean on `WorkspaceMember` (rejected as above); a new role value (changes the meaning of role comparisons across the product).
- **Review**: the spec lets a billing manager hold any workspace role, including guest, and then see all projects' time in reports. The plan implements that; confirm it is intended.

### D9. Money is computed on read and serialised separately

- **Decision**: Entries store no monetary column. `plane/utils/time_tracking/rates.py` values minutes with `Decimal` arithmetic from `MemberRate` rows (project override first, then the person's default, each the latest with `effective_from <= entry date`); amounts are rounded half-up to two decimals per line. There are two serializer families: the default one has no monetary field, and a `…Valued…` one is selected only when `can_view_money` is true for the caller on this request. Notifications, activity records and emails are built from the default family only. A contract test walks every time-tracking route as member, project lead and guest and fails on any key from a deny-list (`bill_rate`, `cost_rate`, `rate`, `value`, `cost`, `margin`, `amount`, `currency`, `unpriced`).
- **Rationale**: FR-037, FR-040, SC-004; "changing a rate with a past effective date changes report figures from then on".
- **Currencies**: no conversion. Monetary figures are returned per currency. Billing and payout exports produce one file per currency.
- **Alternatives considered**: Storing value on the entry at write time (leak-prone column, and wrong after back-dated rate changes); hiding columns in the UI (forbidden by FR-040).

### D10. Reports and reuse of results

- **Decision**: Reports are aggregate queries over `TimeEntry`, bounded by date range and using composite indexes (see data-model). The caller's entitlement is computed from the database on every request and never cached: `money` (bool) and `scope`, one of `all`, `projects:<sorted project ids>` or `self:<user id>` (guests). The Redis key is a SHA-256 of workspace id, the normalised report definition and the entitlement; TTL 600 s. The stored payload embeds the entitlement and `computed_at`; a payload whose embedded entitlement differs from the caller's is discarded and recomputed. Computation is single-flight per key (`cache.add` lock) so sixty simultaneous openings compute once. The non-money payload contains no monetary keys. Filters are intersected with the entitlement, and ids of projects outside it are removed from the echoed definition.
- **Rationale**: FR-042 to FR-046, SC-007, SC-010; the PRD's one-result-per-report cache would hand a billing manager's result to the next viewer.
- **Performance**: non-money reports aggregate directly by the grouping key. Money reports aggregate minutes by (grouping key, person, project, date) in SQL and apply the rate card in Python. A seeded 2-million-entry benchmark is part of the feature's tests; if the cold path misses the target, a daily roll-up table is the fallback (not built in v1).
- **Alternatives considered**: Keying by user (no reuse, fails SC-010); keying by report only (leaks); materialised roll-ups from day one (more moving parts than the target needs).

### D11. Exports

- **Decision**: A new `TimeExport` model and a Celery task. The task reads approved entries in one transaction, computes amounts from the current rate card, writes the file(s) to object storage under a private key, and records the timesheets it covered. No URL is stored. The download endpoint checks `can_view_money` at the moment of the request and then answers with a redirect to a presigned URL that expires after 60 seconds, with `Content-Disposition: attachment`. Files are downloadable for 7 days, then removed by the existing nightly clean-up pattern; the export record stays. The "ready" notification and email link to the in-app exports page and contain no figures. Mark-as-sent and reopen both lock the covered timesheets, so a week cannot be reopened while it is being marked sent.
- **Formats**: standard layout as CSV or XLSX; Xero-ready layout as CSV following Xero's sales-invoice import columns. All user-supplied text goes through a hardened neutraliser (trigger characters after optional leading whitespace or control characters; CSV fields always quoted; XLSX cells written with explicit string type). Hours, rates and amounts are written as numbers. Entries with no applicable rate are listed in an "Unpriced" block with empty rate and amount, and counted on the export record.
- **Rationale**: FR-047 to FR-051, SC-003. `ExporterHistory` keeps a long-lived presigned URL on the row and is listable by members.
- **Alternatives considered**: Streaming the file through the API process (ties up workers for large files; the repository already redirects to presigned URLs for assets); emailing the file (cannot re-check permission).

### D12. Calendar feed reading

- **Decision**: Reuse `pinned_fetch_following_redirects` (5 redirects, per-hop resolve, validate and pin) with `stream=True` and `read_capped_body` (5 MB, 20 s), inside a Celery task with a 25 s soft time limit. Only `http` and `https` are accepted (`webcal://` is rewritten to `https://`); the address is at most 2,048 characters.
- **Internal calendar servers (FR-058)**: the helper's `allowed_hosts` and `allowed_ips` parameters are not used, because they can admit loopback and link-local. A small, backwards-compatible extension adds an optional per-hop address policy to `resolve_and_validate` / `_fetch_validated_hop`. The time-tracking policy admits an otherwise-blocked address only when all of these hold: the build is self-managed (`settings.IS_SELF_MANAGED`), the instance setting is on, the address is inside the instance administrator's bounds, the hop's host or address is on the workspace's list, and the address is not loopback, link-local (including cloud metadata), unspecified, multicast or broadcast. The policy reports whether any hop used the exception.
- **What is shown back (FR-057)**: status and a failure category always. The first 2 KB of the response only when the final response came from a public address and no hop used the internal exception. Failures before any response map to a small fixed set of categories (`not_allowed_or_unreachable`, `timeout`, `too_large`, `too_many_redirects`, `not_a_calendar`, `http_error`); for internal-list destinations only `unreachable` or `http_error` plus the status. The excerpt is decoded as UTF-8 with replacement, stripped of control characters, stored as text, returned as a JSON string and rendered by the web app as a text node. It is never put in an email, notification or log.
- **Address secrecy (FR-053)**: stored encrypted with `encrypt_data`; only the host is stored in clear and returned. Tasks receive the feed id, never the address. Exceptions from the fetch are never logged or attached to error reports (their text contains the address); they are mapped to a category first. If HTTP client instrumentation is enabled it is suppressed for this call.
- **Parsing**: add `icalendar` and `recurring-ical-events` (pure Python) with `uv add`. Occurrences are expanded only within the previous and current week; at most 500 suggestions per feed. All-day events and events with `TRANSP:TRANSPARENT` are skipped. Only the title is stored from the event.
- **Scheduling**: a beat task every 5 minutes selects feeds that are not paused, in workspaces with suggestions on, whose owner opened their timesheet in the last 7 days and whose last attempt is at least 15 minutes old, and queues one task per feed. "Sync now" is limited to one per minute per person by a conditional update on a timestamp column. Ten consecutive failures pause the feed and notify the owner.
- **Rationale**: FR-052 to FR-057, SC-008, and the "Calendar oddities" edge cases.
- **Alternatives considered**: A new HTTP client (duplicates hardened code); validating the first address only (PRD design; defeated by a redirect); using `allowed_hosts` (permits loopback).

### D13. Feature switches

- **Decision**: Two instance configuration keys in a new `TIME_TRACKING` category: `ENABLE_TIME_TRACKING` (default `1`) and `TIME_TRACKING_INTERNAL_CALENDAR_SERVERS` (default `0`), plus `TIME_TRACKING_INTERNAL_CALENDAR_NETWORKS` (the bounds, a list of address ranges). A mixin on every time-tracking view, app and public, answers 404 `time_tracking_unavailable` when the feature is off; background tasks do nothing; data is untouched. `/api/instances/` exposes `is_time_tracking_enabled` and `is_internal_calendar_servers_enabled` so the web app hides the navigation. The internal-servers capability is additionally hard-wired off when `IS_SELF_MANAGED` is false.
- **Rationale**: FR-058, FR-061.

### D14. Deleting work items and projects

- **Decision**: A guard in `plane/utils/time_tracking/deletion.py` is called from `Issue.delete()` and `Project.delete()` and from the bulk-delete endpoints that use queryset deletes, in both the app and the public API. In one transaction it locks every timesheet that holds entries for the work item (or project), refuses with `approved_time_exists` and the number of approved entries if any is approved, and otherwise removes the unapproved entries through the entries module before the parent is soft-deleted. The web app warns before deleting a work item that has unapproved time.
- **Rationale**: FR-036. The existing soft delete walks every reverse relation in a background task, so without a guard approved time would disappear, and without the locks a week could be approved between the check and the cascade.
- **Alternatives considered**: `on_delete=PROTECT` on the entry's foreign keys (rejected: the nightly `hard_delete` task deletes soft-deleted work items directly and would fail on every deleted work item that had unapproved time); leaving unapproved entries to the background cascade (races with approval).
- **Open point for tasks**: confirm how deleting a parent work item treats sub-work-items and that the guard covers every delete route. Workspace deletion is outside the spec and unchanged.

### D15. Timer

- **Decision**: One `RunningTimer` row per (workspace, person), unique. Start replaces an existing timer in one transaction: the old one is saved through the entries module with its measured duration and the project's default billable setting, or discarded with a reason if it cannot be saved; the response reports which. Stop is two-step to match the form in User Story 1: `stop` records `stopped_at` on the server and returns the measured minutes; `save` creates the entry (origin `timer`) with the edited duration, description and billable flag and removes the timer; `discard` removes it. A second stop finds nothing running. Measured time is capped at 1,440 minutes and floored at one rounding increment. The web app reads the timer with SWR, revalidating on focus and every 30 seconds.
- **Rationale**: FR-010 and the timer edge cases. The repository has no push channel for application data, so polling is the existing pattern.

### D16. Timesheet grid, rows and import

- **Decision**: The timesheet is always the caller's own, addressed by week start date; no route takes a timesheet id or person id for writing. A cell write gives the desired total for (work item, day): the timesheet-origin entry becomes total minus the person's other entries in that cell; a total below those is refused with the ids of the entries in the way; a result of zero removes the timesheet-origin entry. Rows are stored (`TimesheetRow`) and returned with work-item details only when the work item is currently visible to the person; otherwise the row carries hours only and is read-only. Import accepts a UTF-8 CSV of at most 1 MB and 500 lines with columns `work_item`, `date`, `duration`, `description`, `billable`; lines for the same cell are summed, then each cell is applied exactly as a grid write in its own savepoint, with a per-line result.
- **Rationale**: FR-014 to FR-021. CSV only keeps the parser surface small.

### D17. Notifications, activity and comments

- **Decision**: A new task module creates `Notification` rows (`entity_name="timesheet"`) and sends email from new templates under `apps/api/templates/emails/time_tracking/`. Entry activity is written to `IssueActivity` through new handlers in the `issue_activity` task (`time_entry.activity.created|updated|deleted`), without subscriber notifications. Week activity and comments are new tables. Comments are plain text up to 2,000 characters, written by the week's approver, workspace admins and the owner, and read by the same people. The web notification list is extended to render the `timesheet` entity.
- **Rationale**: FR-027, FR-034, FR-062.

### D18. Measurement

- **Decision**: Adoption and approval-health figures are computed from the feature's tables. Report speed and reuse and calendar outcomes are recorded with the OpenTelemetry meter already configured for the API, with attributes limited to enumerations (origin, cache hit, status class, failure category). No address, rate or description is recorded.
- **Rationale**: FR-063.

### D19. Web application

- **Decision**: New routes under `/:workspaceSlug/time/…` in `apps/web/app/routes/core.ts`; a **Time** tab in the work-item activity tab row when the project has time tracking on; a header timer; settings pages for workspace and project; an instance page in `apps/admin`. MobX stores in `apps/web/store/time-tracking/`, services in `apps/web/services/time-tracking/`, shared types in `packages/types`, constants in `packages/constants`, pure helpers (duration parsing, week arithmetic) in `packages/utils` with vitest added there following `packages/services`. Strings go in a new `time-tracking` i18n namespace for every locale. Monetary columns render when the payload contains them; the UI makes no role-based decision about money.
- **Rationale**: `AGENTS.md` conventions.

## 3. Unknowns resolved

All Technical Context items are resolved; no `NEEDS CLARIFICATION` remains. Items marked **Review** above (D3, D8) are implemented as stated unless overruled.

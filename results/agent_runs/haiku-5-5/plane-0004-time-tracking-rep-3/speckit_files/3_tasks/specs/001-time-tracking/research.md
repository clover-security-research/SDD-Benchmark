# Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry gives the decision, why, and the alternatives considered. Findings about the existing code were checked by reading the files named in each entry.

## Existing code facts this research relies on

- `Project.is_time_tracking_enabled` exists (`apps/api/plane/db/models/project.py`, added in migration `0070`), exposed in the project serializer, and has an activity label in the web app (`apps/web/components/common/activity/helper.tsx`).
- `User.user_timezone` exists (`apps/api/plane/db/models/user.py`).
- `ProjectMember.role` uses `ROLE.ADMIN=20`, `MEMBER=15`, `GUEST=5`; `WorkspaceMember.role` uses the same values. Permission classes live in `apps/api/plane/app/permissions/` (`ProjectBasePermission`, `ProjectMemberPermission`, `ProjectAdminPermission`, `WorkSpaceAdminPermission`, and others).
- `ProjectBaseModel` (`apps/api/plane/db/models/project.py`) and `WorkspaceBaseModel` provide `project`/`workspace` FKs and set `workspace` from `project` on save.
- `apps/api/plane/utils/url_security.py` provides `pinned_fetch`, `pinned_fetch_following_redirects` (manual redirects, re-validated and re-pinned each hop, returns `(response, final_url)`), and `read_capped_body(response, max_bytes, max_seconds)`. `allowed_ips` and `allowed_hosts` are accepted parameters.
- `apps/api/plane/license/utils/encryption.py` provides `encrypt_data`/`decrypt_data` (Fernet, key derived from `SECRET_KEY`). **Both swallow exceptions and return `""`** (they call `log_exception` and continue).
- `apps/api/plane/celery.py` defines beat entries (`crontab(minute="*/5")` and others). `django_celery_beat` is installed.
- `apps/api/plane/bgtasks/export_task.py` and the `ExporterHistory` model (`apps/api/plane/db/models/exporter.py`) implement the existing background export pattern, with S3 upload through `boto3`.
- `IssueActivity` exists (`apps/api/plane/db/models/issue.py`) for work-item activity.
- The latest migration is `0125_reset_project_deploy_board_identity`; `migrations_lockfile.txt` tracks the `db` and `license` heads.
- `packages/types/src/issues/activity/base.ts` declares an activity type `WORKLOG`; no backend code produces it.
- `packages/constants/src/subscription.ts` lists "Full Time Tracking" as a paid-plan feature in marketing copy. No plan enforcement code was found for it.
- No ICS/iCalendar parser is present in `apps/api/uv.lock` (only `python-dateutil` is).
- The repo is version `1.5.0` (`package.json`, `apps/web/package.json`). The spec's FR-057 says "on by default from the 1.14 release".
- `apps/web/store/` holds MobX stores (feature stores such as `cycle.store.ts`, `module.store.ts`, `timeline/`, `issue/`, `project/`); `apps/web/app/(all)/[workspaceSlug]/` holds workspace routes.

---

## R-1: Running timer model and cross-device behaviour

- **Decision**: A `RunningTimer` table with a unique constraint on `user`. Starting a timer runs in one transaction that locks the user's row, saves any running timer as a `TimeEntry`, and inserts the new timer. Stopping runs `select_for_update`, deletes the timer row, and saves the entry; a stop that finds no row returns "nothing was running" (spec Assumption, "first stop wins").
- **Rationale**: The database is the only shared state across browsers, so one row per person gives the cross-device guarantee (FR-002, US5) without a second store. Row locking gives the "first stop wins" rule directly.
- **Alternatives considered**:
  - A flag on `TimeEntry` (`running=true`): mixes draft and saved time and makes "one per person" a partial index that is harder to reason about.
  - Browser-held timer (localStorage): fails US5 across devices.
  - Redis-only timer: loses state on eviction, and the spec wants it durable.

## R-2: Week model and timezone

- **Decision**: `Timesheet` is keyed by (`user`, `workspace`, `week_start`), where `week_start` is the Monday of the ISO week in the person's `user_timezone`. A `TimeEntry` belongs to the week containing its `date` (a date, not a timestamp). The `Timesheet` row is created on first open or first entry (FR-011).
- **Rationale**: Dates are what people enter. Keeping entries as dates avoids DST and timezone drift in totals. `user_timezone` already exists.
- **Alternatives considered**: Storing timestamps per entry (complicates week assignment and totals); using the workspace timezone (the spec says the person's timezone); project timezone (not the person's week).

## R-3: Single lock gate for approved weeks

- **Decision**: `plane/utils/time_tracking/locking.py::assert_week_editable(entry_or_week)` is called before every write: in-app entry edit/delete, timer stop, timer start into a closed week, calendar conversion, CSV import, public API write, and cell save. It raises a typed `WeekLockedError` when the week is `approved`.
- **Rationale**: FR-036 and SC-005 require the lock to hold for every path. A single function makes it auditable and testable (one unit test set covers all paths; contract tests check each path calls it).
- **Alternatives considered**: A model-level `save()` guard (bypassed by `bulk_update`, and it cannot produce clear user messages); database triggers (hard to test and not portable to self-managed installs with different Postgres setups).

## R-4: ICS parsing dependency

- **Decision**: Add `icalendar` (and `recurring-ical-events` if `icalendar` does not expand RRULE occurrences with exception dates) through `uv add`, pinned in `uv.lock`. Exact versions are chosen at implementation time, verified against the uv lock and the security advisories in use by the repo (see `pyproject.toml` pins, e.g. `urllib3>=2.8.0`).
- **Rationale**: RRULE expansion with EXDATE and RECURRENCE-ID handling (spec edge case: a cancelled occurrence removes its suggestion) is error-prone to hand-write. Both libraries are maintained and widely used.
- **Alternatives considered**: A hand-written parser (rejected: recurrence correctness and timezone handling are the risky parts); `python-dateutil.rrule` alone (it expands RRULE but does not read ICS).
- **Open item**: Dependency acceptance is flagged in `plan.md` (D-10) for review.

## R-5: Calendar fetching

- **Decision**: Fetch with `pinned_fetch_following_redirects(method="GET", url, allowed_ips=<workspace CIDRs>, allowed_hosts=<workspace hostnames>, timeout=20, max_redirects=5, stream=True)`, then `read_capped_body(response, max_bytes=5*1024*1024, max_seconds=20)`. Failures record the HTTP status (or error type), the failure time, and the first 2 KB of the body for the panel (FR-024, SC-010).
- **Rationale**: This helper already implements the exact rules in FR-026: manual redirects re-validated per hop, DNS rebinding protection through IP pinning, size and time caps. The workspace's calendar-server list maps directly to its `allowed_ips`/`allowed_hosts` parameters.
- **Alternatives considered**: `requests.get` with `allow_redirects=True` (cannot re-validate per hop, fails FR-026); a custom fetcher (duplicates tested security code).

## R-6: Encryption of the feed address

- **Decision**: Add a strict wrapper in `plane/utils/time_tracking/calendar/feed.py` (or a small shared helper) that uses the same Fernet key derivation but **raises** on failure instead of returning `""`. Store `encrypted_address` only; keep `host` in clear for display (FR-020).
- **Rationale**: The existing `encrypt_data` returns `""` when encryption fails, which would silently store an empty address and report "connected". A failure must be visible.
- **Alternatives considered**: Using `encrypt_data` as-is (silent failure); a new key setting (adds configuration burden and a second secret to rotate; the existing `SECRET_KEY` derivation is already how the repo protects instance secrets).

## R-7: Money visibility

- **Decision**: Value and cost fields are declared once in `plane/utils/time_tracking/visibility.py` (`MONEY_FIELDS`). Serializers include them only when `visibility.can_see_money(user, workspace)` is true (billing manager or workspace admin, from R-8). Report and export code paths call the same check before building money columns. Contract tests for every endpoint assert the absence of `MONEY_FIELDS` keys in member responses.
- **Rationale**: FR-043 and SC-007 must hold across work item, timesheet, report and export. A single list with tests that fail on any new endpoint prevents drift.
- **Alternatives considered**: Hiding money only in the frontend (fails FR-043, the data is still returned); per-view checks scattered across views (easy to miss one).

## R-8: Billing managers and rate access

- **Decision**: `BillingManagerGrant` table (workspace, member, granted_by, granted_at), managed by workspace admins (FR-054). "Rate viewer" = workspace admin or has an active grant.
- **Rationale**: A separate table keeps `WorkspaceMember` unchanged and makes grants and revocations auditable. A workspace admin grants per person.
- **Alternatives considered**: A boolean on `WorkspaceMember` (touches a core table used everywhere); a role value (`ROLE` enum changes affect all permission checks).

## R-9: Approver routing

- **Decision**: `approval.py::route_approver(timesheet)` computes minutes per project for the week, picks the max, breaks ties by the project of the most recent entry (by `created_at`), uses that project's lead (`Project.project_lead`), then the workspace default approver, then "all workspace admins" (represented by `approver = NULL` and a `routed_to_admins` flag). Recomputed only on re-submission after rejection (FR-029, FR-030).
- **Rationale**: Pure function of data already in the week; easy to unit test; the spec's tie-break and fallback order map one-to-one.
- **Alternatives considered**: Storing the approver on each entry (wrong granularity); recomputing approvers on every project lead change (spec says no).

## R-10: Report aggregation and reuse window

- **Decision**: Built-in and saved reports run as grouped `TimeEntry` aggregates filtered by workspace, date range, and project scope. Results are cached in Redis under a key built from (report definition hash, date range, viewer scope), with a 10-minute TTL (FR-048). The viewer scope is (rate-viewer flag, sorted tuple of visible project ids) (D-12). The response includes `computed_at`.
- **Rationale**: The scope key gives identical figures to every viewer with the same visibility (SC-009) while keeping project scoping (FR-046) and money gating (FR-045) correct. Redis is already a dependency (`django-redis`).
- **Alternatives considered**: Per-user cache keys (no sharing for SC-009); materialised views refreshed by Celery (more moving parts; revisit only if the load test misses FR-049).
- **Performance**: Composite index on `TimeEntry` (`workspace`, `date`, `approval_status`) and (`project`, `date`), plus (`user`, `date`). Acceptance check is in `quickstart.md` (load step).

## R-11: Exports

- **Decision**: `TimeExport` records (kind: billing | payout; format: csv | xero_csv; period; scope; requested_by; status; file key; marked_sent_at; marked_sent_by). Generation runs in a Celery task (`bgtasks/time_tracking_export_task.py`), reads live approved data (FR-052), writes CSV (one file per currency for payout, FR-051), uploads to storage with the existing S3 helper, and emails a link to the requester through the existing email task. Marking as sent sets `marked_sent_*` and blocks reopen of covered weeks (FR-037).
- **Rationale**: Mirrors the existing `ExporterHistory` + `export_task.py` pattern so ops tooling and file lifetime rules apply unchanged.
- **Alternatives considered**: Synchronous download (large exports time out); reusing `ExporterHistory` directly (its schema is for issue exports; a separate table keeps the period/scope/sent-marks fields clean).

## R-12: Notifications

- **Decision**: Approver notice and feed-paused notice use the existing `Notification` model (in-app) and the existing email notification task (email), per the spec's assumption.
- **Rationale**: No new notification channel; users already have preferences for these.
- **Alternatives considered**: A new notifications table (duplicates an existing system).

## R-13: Work-item activity

- **Decision**: Every entry create, update, delete and every week action writes an `IssueActivity` row for the work item (`field="time_entry"`, verb, actor, old and new values without money fields). Week activity is a separate `TimesheetActivity` table (FR-039).
- **Rationale**: Work-item activity is the existing audit surface; week activity needs its own table because a week spans projects.
- **Alternatives considered**: Using the unused `WORKLOG` activity type (D-18 explains why not); logging only to application logs (not visible to users; the spec requires activity).

## R-14: Public API parity

- **Decision**: The public API (`apps/api/plane/api/`) exposes entries, the timer, and timesheet rows, using the same service functions and the same API-token authentication as other public endpoints. Rate-related fields are excluded from API responses for non-rate-viewers (same rule as R-7).
- **Rationale**: FR-006 requires existing desktop timers to work with the same rules; sharing the service layer prevents drift.
- **Alternatives considered**: A separate API-only implementation (drift risk); not exposing the API in v1 (fails FR-006).

---

## Summary of open items

| Item | Status | Where |
|---|---|---|
| Instance-flag default (1.5.0 repo vs. "on from 1.14") | Decided: default off in this codebase | D-16, REVIEW |
| Plan gating for time tracking | Decided: not enforced in v1 | D-17, REVIEW |
| ICS dependency acceptance | Decided: add `icalendar` (+ `recurring-ical-events` if needed) | D-10, REVIEW |
| Report performance at 2 million entries | Decided: indexes first; rollup only if the load test fails | D-13, quickstart step |
| Constitution | Not defined in the repo | plan.md Constitution Check |

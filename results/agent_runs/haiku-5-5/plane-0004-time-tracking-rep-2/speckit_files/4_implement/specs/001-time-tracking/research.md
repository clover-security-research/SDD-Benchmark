# Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file records the Phase 0 decisions. No `NEEDS CLARIFICATION` items were raised by the Technical Context. The spec's open questions were already decided in its Assumptions section. The decisions below resolve the remaining technical choices. Nobody was available to confirm them, so each one is a reasoned default that a reviewer can overturn. Each entry gives the decision, the rationale, and the alternatives considered.

Codebase facts that drove these choices were verified by reading the repository. They are cited by path.

- `apps/api/plane/db/models/project.py`: `Project.is_time_tracking_enabled` already exists. `ProjectBaseModel` and `BaseModel` (with audit fields) are the model bases.
- `apps/api/plane/db/models/workspace.py`: `WorkspaceBaseModel` exists.
- `apps/api/plane/db/models/exporter.py`: `ExporterHistory` exists, with an `issue_worklogs` type choice, but no period, client, currency or sent-state fields.
- `apps/api/plane/db/models/user.py`: `Profile.user_timezone` exists (pytz choices).
- `apps/api/plane/license/utils/encryption.py`: `encrypt_data` / `decrypt_data` (Fernet, key derived from `SECRET_KEY`) exist.
- `apps/api/plane/utils/ip_address.py`: `validate_url(url, allowed_ips, allowed_hosts)`, `resolve_and_validate`, `is_blocked_ip` exist.
- `apps/api/plane/bgtasks/`: export, exporter-expiry, email-notification and notification tasks exist.
- `apps/api/plane/settings/common.py`: Celery config with `CELERY_IMPORTS`, `django_celery_beat` installed.
- `apps/api/pyproject.toml`: `cryptography`, `openpyxl`, `requests` (>= 2.32), `django-redis`, `django-celery-beat` are already dependencies.
- No instance-level feature-flag mechanism was found in the repository (grep for flag helpers returned nothing relevant).
- No ICS parser (`icalendar`) is locked in `apps/api/uv.lock`.

---

## R-01 — Constitution gates

**Decision**: Treat the constitution as having no ratified principles. Evaluate gates against `AGENTS.md` and the project's test rules, and flag the empty constitution to the maintainers.

**Rationale**: `.specify/memory/constitution.md` still contains only template placeholders. Inventing principles would be unsupported.

**Alternatives considered**: Stop and ask for a constitution (rejected: nobody is available, and the repo's own rules are concrete enough). Invent principles (rejected: not grounded in the project).

## R-02 — Backend placement and module boundaries

**Decision**: Models in a new `plane/db/models/time_tracking.py`. Business rules in a new `plane/utils/time_tracking/` package. Internal views in `plane/app/views/time_tracking/`. Public views in `plane/api/views/time_tracking.py`. Both view layers call the same services. Background work in `plane/bgtasks/time_*.py`.

**Rationale**: FR-011 requires the external API to follow the same rules as the UI. FR-014 and FR-016 require identical resolution and cell rules in the grid, API and CSV import. One service layer is the only way to guarantee that without duplicating logic. The existing `plane/utils/` package already holds shared helpers like `ip_address`.

**Alternatives considered**: Logic in view classes per surface (rejected: duplicates the rules that the spec requires to be identical). A new Django app (rejected: all Plane models live in `plane/db/models`).

## R-03 — Instance feature flag (FR-059)

**Decision**: Add `TIME_TRACKING_ENABLED` to `plane/settings/common.py`, read from the environment with default `True` (on from self-managed 1.14, per the spec). A DRF permission class `TimeTrackingEnabled` and a helper in `plane/utils/time_tracking/permissions.py` check it. When off, the app and public URLs for time tracking return 404 and the web app hides the screens. Cloud per-plan rollout is a later change to the same switch.

**Rationale**: The repo has no instance flag system to reuse. An env-backed setting is the simplest mechanism that matches the spec's "instance flag" wording.

**Alternatives considered**: A database-backed flag in `InstanceConfiguration` (rejected: no existing flag mechanism to follow, and it adds a runtime admin concept the spec does not ask for). Feature-gating only in the web app (rejected: FR-059 says the API must not be offered either).

## R-04 — Running timer and first-stop-wins

**Decision**: `RunningTimer` is a server-side row, one per user. A unique constraint on `user_id` enforces one timer. Start and stop run inside a transaction with `select_for_update` on the timer row. Starting a timer on another work item stops and saves the old one first (FR-002). A stop request on a timer that no longer exists returns a "no timer running" error (Edge case: first stop wins).

**Rationale**: Server-side state is what lets a timer be seen and stopped from another device (Assumptions: timer across browsers). Row locking gives deterministic first-stop-wins without extra conflict UX.

**Alternatives considered**: Timer state in the browser's `localStorage` (rejected: cannot be seen or stopped from other devices). Optimistic versioning (rejected: more complex and gives the same result for this case).

## R-05 — Week boundaries, timezone and midnight splitting

**Decision**: A `Timesheet` is keyed by `(workspace, user, week_start)`, where `week_start` is the Monday of the ISO week in the user's `Profile.user_timezone` at the moment the week is opened (Edge case: timezone change mid-week). Entry dates are stored as calendar dates in the user's timezone at logging time. When a timer stops after local midnight, the service splits it into one entry per local day, and each part goes to the timesheet for its own date. A timer still running at a week's end therefore never changes the earlier week.

**Rationale**: Matches the spec's stated week and midnight rules. Storing a date (not a timestamp) keeps reports and exports stable.

**Alternatives considered**: Storing UTC timestamps and deriving dates at read time (rejected: changes the day an entry is shown on when the user's timezone changes, which the spec forbids).

## R-06 — Money visibility (SC-007, FR-044)

**Decision**: Money fields (bill rate, cost rate, value, cost, margin) are omitted entirely, not nulled, for anyone who is not a billing manager or workspace admin. Two serializer classes exist per money-bearing resource: a base serializer for everyone, and a money serializer that extends it. The view picks the class from `plane/utils/time_tracking/permissions.py::can_see_money(user, workspace)`. Every endpoint that returns money goes through this check, and a contract test asserts the key set for a member, a guest and a billing manager on each one.

**Rationale**: Omitting keys removes the risk of a leak through an empty-string or zero default. A single helper keeps the rule in one place. The contract test is the evidence for SC-007.

**Alternatives considered**: Returning `null` for money fields (rejected: presence of the key still reveals the field exists, and mistakes are easier). Filtering values in the frontend (rejected: the API would still return the data).

## R-07 — ICS parsing dependency

**Decision**: Add `icalendar` and `recurring-ical-events` with `uv add <pkg>==<version>`, pinning the latest versions that resolve cleanly in `uv.lock`. Use `icalendar` to parse the feed and `recurring-ical-events` to expand recurrences within the current and previous ISO week. Commit `pyproject.toml` and `uv.lock` together.

**Rationale**: Hand-written ICS parsing is error-prone for time zones, `RRULE`, `EXDATE` and `RECURRENCE-ID`, and the spec depends on correct recurrence (each occurrence is a separate suggestion). Both libraries are mature and small.

**Alternatives considered**: A custom parser (rejected: recurrence and time-zone handling are too easy to get wrong). Calling a hosted calendar API (rejected: the spec requires reading the ICS address the person pastes, and no third party is wanted).

**Open item**: The exact versions are chosen at `uv add` time. Verify that they resolve under the repo's Python version and pass `uv lock`.

## R-08 — Calendar feed security: SSRF, encryption, storage

**Decision**:
- Fetch with `requests` and redirects disabled. Follow redirects manually, up to 5, re-validating each target with the existing `validate_url(url, allowed_ips=<workspace allowlist>, allowed_hosts=...)`. A target on a private or internal address is refused with the message "address not permitted" unless the workspace allowlist names it (FR-028, Assumptions). Stop reading at 5 MB. Treat any other failure as a failed read.
- Encrypt the full ICS URL with the existing `encrypt_data` before storage. Store only the host in plain text for display (FR-021, US4 scenario 11).
- On a failed read, store the HTTP status (or the error class name) and the first 2 KB of the response body for the panel (FR-025).

**Rationale**: Reuses the SSRF validation that webhooks and link unfurling already use, so there is one policy. The encryption helper is the repo's existing one. Manual redirect handling is needed to re-check each hop, since a redirect can point at a private address.

**Alternatives considered**: Automatic redirect following (rejected: skips the private-address check on each hop). A new encryption scheme (rejected: duplicates the existing one).

## R-09 — Reports performance and the 10-minute freshness window

**Decision**: Built-in and saved reports are SQL aggregates over `time_entries`, filtered by workspace, date range and project scope. Results are cached in Redis via the existing `django-redis` setup for 10 minutes. The cache key is built from the normalised report definition and a hash of the viewer's visibility scope (project set, and whether money is included). Viewers with the same scope and definition therefore see identical figures (FR-050, SC-005). Exports bypass the cache. Indexes: `(workspace_id, entry_date, project_id)` and `(timesheet_id)`, plus `(workspace_id, approval_status)` through the timesheet relation as needed.

**Rationale**: 60 viewers of the same saved report hit one cache entry, which meets SC-011 on a Monday. A 10-minute TTL is the spec's stated tolerance. The scope in the key prevents a member from ever receiving a figure computed for a wider viewer.

**Alternatives considered**: Pre-computed daily aggregate tables (rejected for v1: more write-path complexity, and the spec only requires a 10-minute window). No cache (rejected: 60 simultaneous recomputations on 1.1 million rows would miss SC-011).

## R-10 — Billing and payout exports

**Decision**: A new `TimeExport` model, not `ExporterHistory`. `ExporterHistory` is built around issue exports and lacks period, client, currency and sent-state fields. The export is generated by a Celery task in `plane/bgtasks/time_export_task.py`, following the pattern of the existing export task. Completion sends an email with a time-limited link, reusing the email notification path. Expiry follows the pattern of `exporter_expired_task.py`. The chosen expiry is 7 days. `TimeExportWeek` records the weeks a file contains, and those weeks cannot be reopened once the export is marked as sent (FR-054). The billing CSV and Xero-ready CSV are two format writers over the same row query. Payout exports are split into one file per currency (FR-052). Amounts are computed when the export runs, so a later rate change does not change an export already produced.

**Rationale**: Reuses the existing async and email-link pattern, avoids overloading `ExporterHistory`, and gives exports the audit fields the spec asks for.

**Alternatives considered**: Extending `ExporterHistory` with new choices (rejected: many fields would apply only to time exports). Synchronous download (rejected: the spec says exports are asynchronous with an emailed link).

## R-11 — Approver resolution and locking under concurrency

**Decision**: The approver is computed when a week is submitted, using the project with the most minutes that week (ties go to the project of the most recent entry), then the project lead, then the workspace default approver, then the "all admins" fallback. The result is stored on `Timesheet.approver` (or a null approver plus a fallback flag). Locking is enforced in the service layer: entry create, update and delete, and work-item moves, lock the timesheet row with `select_for_update` and refuse changes when the status is `approved`. Approve, reject and reopen take the same lock, so an edit cannot race an approval.

**Rationale**: The spec fixes the approver at submission and requires approved weeks to be immutable. Locking the timesheet row gives a clear ordering guarantee without database triggers.

**Alternatives considered**: A database trigger that blocks writes to approved weeks (rejected: harder to test and to explain, and it moves business rules out of the codebase). Re-computing the approver on every read (rejected: the spec says it is fixed at submission).

## R-12 — Work-item deletion and project moves

**Decision**: `TimeEntry.work_item` uses `on_delete=PROTECT`. The work-item delete path first checks for approved entries. If any exist, deletion is refused with a message that points to the approved time. Otherwise the unapproved entries are removed after the confirmation step, which the web app shows with the summed hours (Assumptions: work-item deletion). Moving a work item to another project updates the `project` on its entries and keeps their approval state (Assumptions: moving). The existing work-item delete and move views in `plane/app/views/issue/base.py` gain these checks.

**Rationale**: `PROTECT` stops silent data loss at the database level. Doing the check in the existing delete path keeps the behaviour in one place.

**Alternatives considered**: Cascade deletion (rejected: would delete approved time, which the spec forbids). Soft-deleting the work item (rejected: out of scope; Plane's existing deletion semantics are unchanged).

## R-13 — Activity, notifications and week events

**Decision**: Entry create, edit and delete append to the work item's existing `IssueActivity` through the existing activity path. Submit, approve, reject and reopen append to a new `TimesheetActivity` table (FR-055). Notifications for submit, approve, reject, reopen and feed-paused use the existing `Notification` model and `email_notification_task`. Edits after submission are recorded in the week's activity but do not notify (Assumptions).

**Rationale**: Reuses the activity and notification systems the spec names as dependencies. Week events are not work-item events, so they need their own table.

**Alternatives considered**: Putting week events into `IssueActivity` (rejected: a week is not tied to one work item).

## R-14 — Rate valuation and the billing-manager flag

**Decision**: `WorkspaceMember.is_billing_manager` (boolean, default false), set by workspace admins in Settings → Members (FR-045). Rates live in `MemberRate` with `effective_from`, currency, a nullable project (override) and nullable `bill_rate` and `cost_rate`. Valuation picks, for the entry's date and project, the latest override with a bill rate, or otherwise the latest default row. Entries with no covering rate value to zero and are flagged "no rate" for billing managers (Edge case). Value is computed live at read time for reports and the Time tab. Exports store the computed amounts when they run.

**Rationale**: Matches the spec's valuation rules. A boolean on the membership row is the simplest way to grant the billing-manager role without inventing a role system.

**Alternatives considered**: A new workspace role (rejected: the spec describes a flag on a member, not a role). Snapshotting values on each entry (rejected for v1: rate corrections would need a migration of history).

---

## Unresolved / not verified

- **Tests and checks were not run.** This step only produces design artifacts, so no test, build or lint was executed. The plan names the commands that must pass.
- **Exact public API paths** (`/api/v1/workspaces/{slug}/...`) and **internal API paths** (`/api/workspaces/{slug}/...`) follow Plane's common convention. They were not checked against `plane/app/urls` and `plane/api/urls` in full. Confirm during implementation.
- **Frontend test framework** for `apps/web`: `apps/web/package.json` has no `test` script and no test runner dependency, and no `*.test.ts(x)` files exist under `apps/web`. The repo's unit runner is Vitest (catalog `vitest` ^4.1.12, with `@testing-library/react` 16.3.3 and `@testing-library/user-event` 14.6.1), used by `packages/services`, `packages/editor`, `packages/blocks` (`vitest.config.ts`, DOM project) and `apps/live`. Web tests (T130) therefore need Vitest and the Testing Library packages added to `apps/web` as devDependencies (`pnpm add -D` with `catalog:`) plus a `test` script and a `vitest.config.ts`, following `packages/blocks`.
- **`apps/web` store path**: `apps/web/store` exists and matches AGENTS.md.
- **The `icalendar` / `recurring-ical-events` versions** are chosen at `uv add` time (R-07).

# Research: Time Tracking

## Repository findings

- The API is a Django/DRF monolith. Browser APIs are mounted under `/api/` from `plane.app.urls`; token/API endpoints are mounted under `/api/v1/` from `plane.api.urls` (`apps/api/plane/urls.py`).
- Project configuration already includes `Project.is_time_tracking_enabled` and the API serializer exposes it (`apps/api/plane/db/models/project.py`, `apps/api/plane/api/serializers/project.py`). Keep and extend this source of truth.
- Persistent models inherit UUID identity and audit fields from `BaseModel`; workspace and project scoped abstract bases are available (`apps/api/plane/db/models/{base,workspace,project}.py`). Existing membership roles are workspace and project Admin/Member/Guest. Billing manager is a new grant, not an existing role.
- Work-item activity is represented by `IssueActivity`; user notifications and email jobs have existing records/tasks; Celery Beat uses the database scheduler. Exporter history already includes an `issue_worklogs` label, but it does not encode sent export locks, approved-entry snapshots, or currencies.
- There is no existing time-entry/timesheet UI or backend model. The frontend uses React Router routes, MobX stores, API services, and shared `@plane/services` / `@plane/types` packages. App routes live under `apps/web/app/(all)/[workspaceSlug]`.
- API dependencies are declared and pinned through `apps/api/pyproject.toml` and `uv.lock`; JavaScript dependencies use pnpm workspace/catalog conventions. Deployments include both Cloud and self-managed modes.

## Decisions

### Persist the feature in the existing API and web applications

**Decision**: Add relational Django models, serializers, views, routes, and background tasks in the existing `apps/api/plane` organization. Add workspace and work-item UI to `apps/web`, with typed API methods and DTOs in the existing shared packages.

**Rationale**: This matches the deployed architecture and its API boundaries while supporting cross-project timesheets and work-item level time views. It avoids a separate service, deployment configuration, and duplicated auth system.

**Alternatives considered**: A separate time-tracking service would create new deployment and identity boundaries; embedding all APIs in issue CRUD would make workspace-level timesheets and billing reports awkwardly issue-scoped. Both were rejected.

### Use normalized records and database constraints

**Decision**: Store entries, timesheets, rows, timers, review events, calendar feeds/suggestions, rates, report definitions, and exports in relational tables. Add uniqueness and indexes for week identity, one active timer, rows, event occurrences, and effective rate lookup. Scope every query and foreign-key relationship to workspace/project membership.

**Rationale**: Approval state, financial calculations, filtering, and reporting need consistent relational joins and database-enforced invariants. Existing `BaseModel`, `WorkspaceBaseModel`, and `ProjectBaseModel` provide the local audit and scope conventions.

**Alternatives considered**: A generic JSON event store would make filtering and aggregation expensive and could not reliably enforce unique weeks, timer ownership, or rate validity. Storing a timer only in the browser would fail the cross-device requirement.

### Keep billing-manager permission separate from project leadership

**Decision**: Add a workspace billing-manager grant and central permission/query helpers. Workspace admins and explicit billing managers may manage rates and see cost/margin; project admins and leads do not gain that access automatically. Members and guests continue to be constrained by project access for work-item data.

**Rationale**: Existing roles do not include a billing capability. The spec makes role boundaries explicit and requires no restricted values to leak through APIs, exports, saved report definitions, or UI payloads.

**Alternatives considered**: Reusing project-admin or project-lead status would violate the confidentiality rule. Reusing workspace-admin status alone would omit the separate billing-manager role.

### Use transactional server-side timer and approval transitions

**Decision**: Store active timers in PostgreSQL and enforce one active timer per person/workspace with a partial unique constraint and row locking. Perform start/stop, entry mutation, submit, approve, reject, and reopen through atomic domain services. Use an entry's local timer-start date as its work date if it crosses midnight; prompt users to split elapsed durations over 24 hours before saving. Require an active timer to be stopped or saved before submitting its week.

**Rationale**: Shared timers must work across browsers and devices, and concurrent requests must not create overlapping active timers or bypass approval locks. A stable start-date rule avoids silently moving work between days.

**Alternatives considered**: Client-side timers are not shared or authoritative. Updating only from UI code permits races and bypasses server-side locks. Choosing stop date for a timer crossing midnight could shift work unexpectedly.

### Calculate rates from effective-dated rate cards and snapshot exports

**Decision**: Store non-overlapping effective-dated person bill/cost rates and optional project bill-rate overrides. Resolve values by entry date and currency on the server. Keep export line snapshots and related week references so generated output is reproducible and sent exports permanently block reopening those weeks.

**Rationale**: Date-effective rates support historical entries without mutating entry amounts on every display. Dedicated export records are needed for sent status, currency-separated totals, formats, and immutable references to included entries/weeks.

**Alternatives considered**: Storing rate values in client requests would be untrusted and expose private values. Reusing only `ExporterHistory` would not represent send locks or durable line-level rate/amount snapshots. A generic cross-currency total is explicitly excluded.

### Schedule read-only calendar sync with Celery and protect feed URLs

**Decision**: Use a due-feed scan in a periodic Celery task rather than a per-feed scheduler row. Store the secret feed URL encrypted at rest, expose only the host, and fetch only from configured/authorized calendar hosts. Revalidate host resolution and redirects, block unauthorized destinations, cap request time and bytes, bound the diagnostic excerpt to 2 KB, deduplicate events by feed and occurrence UID/start, pause after ten consecutive failures, and remove unconverted suggestions on disconnect.

**Rationale**: Celery Beat, background tasks, and notification/email infrastructure already exist. Scanning a due set keeps scheduling proportional to active feeds and works in self-managed installations. Destination controls are required because a user-provided URL causes server-side network requests, while explicitly authorized internal calendar servers must remain supported.

**Alternatives considered**: Browser polling would reveal the feed URL and would not reliably run when the UI is closed. Allowing arbitrary URLs or redirects would bypass customer host authorization. Persisting full event bodies is unnecessary for suggestions and increases private-calendar data retention.

### Use workspace-scoped APIs, report aggregation, and queued large exports

**Decision**: Expose user workflows through authenticated `/api/workspaces/{slug}/...` endpoints, with narrowly scoped `/api/v1/` endpoints for authorized integration/import use. Apply project-membership and financial-permission filters in server-side query builders. Start reports with indexed PostgreSQL aggregation and pagination; benchmark against SC-005, then add scoped rollups only if needed. Queue large CSV/Xero exports and store generated artifacts using current exporter/object-storage patterns.

**Rationale**: It aligns with current API routing and auth, makes saved-report results viewer-specific, and supports the two-million-entry performance target without premature caching assumptions. Exports are potentially large and can reuse established asynchronous file workflows while maintaining feature-specific sent-lock metadata.

**Alternatives considered**: Client-side filtering would expose unauthorized project or financial data. Eagerly returning all rows would not scale. A generic saved-report result cache risks leaking one viewer's scoped data to another.

## Resolved assumptions for implementation

- The owner profile timezone determines the stored ISO week start; if absent, use UTC. Monday is fixed.
- Workspace rounding is to the nearest configured increment at save time; the default is one minute.
- Effective-dated rates are maintained as historical rows rather than retroactively overwritten. Generated exports retain the resolved values as snapshots.
- Feed polling occurs every 15 minutes only for feeds whose owner opened a timesheet during the previous seven days. Manual sync is limited to once per minute.
- Save only the minimal calendar occurrence details needed for display and conversion. Remove unconverted suggestions when disconnecting, but retain created entries.
- A saved report shares its definition, not cached results; each request is re-evaluated for that viewer's project and financial permissions.
- The specification's one-timesheet-per-person/workspace/ISO-week rule takes precedence over projects' own timezones. Timer entries use the owner's local start date.
- Preserve the existing `issue_worklogs` export label for compatibility where useful, but create dedicated time-export and export-line records for approval locks and repeatable financial output.

## Governance note

`.specify/memory/constitution.md` contains only the generated placeholder headings and example text. No project principles were available to research or gate on; the plan records applicable repository engineering instructions instead.

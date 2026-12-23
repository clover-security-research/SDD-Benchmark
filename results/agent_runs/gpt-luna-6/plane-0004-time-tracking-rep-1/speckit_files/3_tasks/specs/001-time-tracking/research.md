# Research: Time Tracking

This research resolves the implementation choices raised by the feature's technical context. No unresolved `NEEDS CLARIFICATION` items remain.

## Decision 1: Extend Plane's existing API and frontend structure

**Decision**: Implement the backend inside the existing Django app: models in `apps/api/plane/db/models`, serializers/views/URLs in `apps/api/plane/api`, and asynchronous jobs in `apps/api/plane/bgtasks`. Extend the central model and URL registries. Use a focused `time_tracking.py` module; do not create a separate Django app. Implement the UI in `apps/web` with route pages, components, MobX stores, service methods, and shared types under `packages/types`.

**Rationale**: The repository already organizes feature models and DRF endpoints this way. The estimates feature provides a close example in `apps/api/plane/db/models/estimate.py`, `apps/api/plane/api/{serializers,views,urls}/estimate.py`, `apps/web/services/estimate.service.ts`, and `apps/web/store/estimates/`. Work item details are composed in `apps/web/components/issues/issue-detail/`; workspace and project settings have existing route groups.

**Alternatives considered**: A separate Django app or service would add registration, deployment, and permission boundaries without a need for independent deployment. Putting behavior in the Issue model or issue store would mix time tracking with work item state and make the workspace timesheet flow harder to reuse.

## Decision 2: Keep the workspace and project gates, with authoritative API validation

**Decision**: Reuse `Project.is_time_tracking_enabled` as the project-level switch and add workspace-level time-tracking configuration. Creation and conversion actions require both gates to be enabled. Disabling tracking prevents new worklogs but does not erase existing entries. Enforce project access, record ownership, project-admin correction rights, approver/workspace-admin rights, and billing-manager rights in API querysets/services and serializers; frontend role checks only control affordances.

**Rationale**: The existing project field already represents the feature's project gate. DRF permission patterns live in `apps/api/plane/app/permissions` and `apps/api/plane/utils/permissions`. Financial data must not depend on client-side hiding, and integrations must follow the same access rules as the UI.

**Alternatives considered**: A new project flag would duplicate state. Treating UI visibility as authorization would expose rates and cross-project records to direct API callers.

## Decision 3: Use relational records, transactions, and database constraints for accounting state

**Decision**: Store minutes as integer values; store monetary rates and amounts as `Decimal`; store local work date plus the timezone used to assign the entry to a week. Create relational models for entries, timers, timesheets, retained rows, approvals/activity, rates, calendar feeds/suggestions, saved reports, and exports. Use unique/check constraints and atomic transactions for one timesheet per user/week, one retained work item row per timesheet, one active timer per user, timesheet cell upserts, timer replacement, approval, reopening, and export state transitions. A timesheet keeps its original `week_start` and timezone snapshot even if the member later changes timezone.

**Rationale**: These objects have different lifetimes and authorization rules. PostgreSQL constraints protect against concurrent browser/device requests as well as API validation mistakes. Integer minutes avoid duration rounding drift; decimal money avoids binary float errors.

**Alternatives considered**: A single JSON worklog document would complicate filters, indexes, relational access checks, and aggregation. Enforcing uniqueness only in application code would race when a user starts timers from multiple devices.

**Resolved edge behavior**: A timer uses the owner's timezone at start and assigns its saved duration to the local date on which it started, including when it crosses midnight. Starting a replacement timer atomically stops and saves the previous timer. To respect the 1,440-minute entry limit, a timer is automatically stopped at 24 hours. A submitted week cannot be submitted while it has a running timer; the caller receives an instruction to stop it first. Configured rounding is applied when the entry is saved, to the nearest selected increment, with a minimum of one minute.

## Decision 4: Make approval and sent-export transitions auditable and lockable

**Decision**: Model timesheet states as `draft`, `submitted`, and `approved`; rejection returns the week to `draft`, and reopening returns it to `submitted`. Persist approver, decision actor, decision time, and rejection reason. Owners may continue editing while submitted, and every mutation adds an event to timesheet activity and the work item's activity. Approval locks entries. Persist each export's included entry IDs and rate/currency/amount snapshots; marking it sent records actor and timestamp. Reopening is blocked only when an export containing the week has been marked sent.

**Rationale**: Approval and sent exports are accounting controls, and the specification requires reliable history and reopen protection. Existing work item history uses `IssueActivity`; existing notifications use `Notification`/`EmailNotificationLog` and the email queue in `plane/bgtasks/email_notification_task.py`. The existing `ExporterHistory` and `plane/bgtasks/export_task.py` provide asynchronous export patterns, while a dedicated time export record is needed for immutable line membership and sent status.

**Alternatives considered**: A mutable CSV alone cannot prove which entries were sent. A boolean lock on each time entry would not preserve who approved the week or prevent reopening after an export was sent.

## Decision 5: Expose authenticated REST endpoints and an OpenAPI contract

**Decision**: Extend the existing `/api/workspaces/{slug}/...` REST surface with time tracking endpoints. Use existing Plane authentication for UI and authorized integrations. Keep work item resolution by URL, identifier, or UUID centralized in a service and reuse it for timesheet rows and integration/import entry points. Document request/response shapes and authorization expectations in `contracts/openapi.yaml`.

**Rationale**: Plane already exposes its work item, estimate, and project settings through DRF endpoints registered in `apps/api/plane/api/urls/__init__.py`. This gives integrations the same authoritative permission and validation layer as the product UI.

**Alternatives considered**: A separate integration protocol would duplicate authentication and create inconsistent work item resolution. Browser-only mutation flows would not satisfy the authorized public interface requirement.

## Decision 6: Parse calendar feeds asynchronously and reuse SSRF defenses

**Decision**: Use an RFC 5545-compatible parser for ICS content, with recurrence instances expanded only for the current and previous ISO weeks. Refresh eligible feeds with Celery every 15 minutes and allow an owner-triggered refresh no more than once per minute. Enforce response/time/redirect caps, validate every redirect, pin the validated IP, reject private/link-local/loopback/reserved destinations unless the normalized host is explicitly approved by a workspace administrator, and encrypt the complete feed URL at rest. Expose only the host in settings and cap retained error content at 2 KB. Use event UID plus recurrence instance identity to deduplicate suggestions. Remove unconverted suggestions on disconnect while preserving already-created time entries.

**Rationale**: `apps/api/plane/utils/url_security.py` already implements pinned-IP fetches, redirect revalidation, and capped body reads for outbound URLs. Celery Beat is configured in `apps/api/plane/celery.py`, and feature background tasks belong in `apps/api/plane/bgtasks`. The official [`icalendar` documentation](https://icalendar.readthedocs.io/en/6.x/index.html) describes an RFC 5545-compatible parser; choosing a standards-aware parser avoids maintaining custom ICS parsing. Calendar URLs can contain bearer-like secrets, so they must not be returned or logged.

**Alternatives considered**: Direct `requests.get` is vulnerable to DNS rebinding and redirect-to-private-host attacks. Synchronous feed downloads would increase API latency and couple user actions to external availability. A provider SDK would not support arbitrary read-only calendar URLs, including customer-hosted servers.

## Decision 7: Use indexed aggregation first; measure before adding report rollups

**Decision**: Keep time entries as the report fact table. Add indexes for workspace/date, workspace/user/date, project/date, work item/date, timesheet/status/week, and export membership. Apply viewer access filters in the query before aggregation; aggregate in PostgreSQL with bounded result pages and avoid loading raw entries into Python. Preserve currency in each aggregate group and never total unlike currencies. Validate the 1.5-second p95 target against a two-million-entry fixture during implementation; add a derived summary/rollup table only if indexed queries do not meet the target.

**Rationale**: PostgreSQL is the repository's transactional store, while the data has relational dimensions and permission filters. Starting with indexed aggregation keeps results current as submitted-week edits are allowed and avoids a second source of truth.

**Alternatives considered**: Unindexed Python-side sums cannot meet the target. Always-on materialized totals introduce invalidation complexity for edits, approvals, effective-dated rates, and access restrictions. A benchmark-triggered rollup retains a clear fallback if the measured target requires it.

## Decision 8: Resolve financial values from effective-dated rates and preserve currencies

**Decision**: Store member bill/cost rate history with currency and effective start date, plus optional project bill-rate overrides. Validate that the applicable rate is unambiguous for a given user/project and entry date. Prefer project bill rate over member bill rate; use member cost rate for payout. Include financial fields only in authorized API responses. Group reports and exports by currency without conversion. Snapshot applied values on export lines so sent files remain auditable if rate configuration later changes.

**Rationale**: This follows FR-026 and its no-conversion assumption. `Decimal` rate and amount fields provide deterministic multiplication and comparisons.

**Alternatives considered**: Floating-point amounts can introduce billing discrepancies. Converting between currencies without a specified exchange source or policy would invent financial meaning. Returning rate details to every client and relying on UI hiding would fail the rate confidentiality requirement.

## Decisions deferred to implementation

- The exact pinned version of the ICS parsing dependency must be chosen with the implementation's `uv` version and lockfile policy; the parser must provide the required RFC 5545 date/time and recurrence handling.
- The report benchmark determines whether indexed PostgreSQL aggregation alone meets the target or whether the documented rollup fallback is required.


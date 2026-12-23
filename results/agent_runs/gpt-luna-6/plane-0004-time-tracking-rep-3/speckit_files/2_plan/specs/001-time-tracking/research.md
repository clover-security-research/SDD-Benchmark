# Time Tracking Research

## Existing Repository Findings

- `apps/api/plane/db/models/project.py` already defines `Project.is_time_tracking_enabled`; extend this setting and do not add a competing project flag.
- Django model registration is centralized in `apps/api/plane/db/models/__init__.py`. Models inherit UUID/audit fields from `BaseModel` in `apps/api/plane/db/models/base.py`; project data commonly uses `ProjectBaseModel` or `WorkspaceBaseModel`.
- Workspace-scoped API URLs are assembled in `apps/api/plane/app/urls/__init__.py`; the v1 integration API is assembled under `apps/api/plane/api/urls/`. Existing project endpoints use DRF serializers, `BaseAPIView`/`BaseViewSet`, `ProjectEntityPermission`, and `allow_permission` role checks.
- Issue activity is read through project-scoped API views and persisted by Celery activity tasks. Time-entry mutations should write time activity and emit compatible work-item activity records.
- `apps/web` is a React Router application (not a Next.js app). Workspace routes live below `apps/web/app/(all)/[workspaceSlug]/`; work-item details use modular components and MobX stores under `apps/web/components/issues/issue-detail/` and `apps/web/store/issue/issue-details/`. API calls use typed services.
- The repo's analytics code uses scoped ORM aggregation and JSON report definitions (`apps/api/plane/app/views/analytic/`, `apps/api/plane/db/models/analytic.py`). Keep time-report fields allowlisted and apply project visibility before aggregation.
- Calendar feed URLs are attacker-controlled outbound destinations. `apps/api/plane/utils/url_security.py` and `ip_address.py` implement DNS-pinned requests, validation at each redirect, host allowlisting, and bounded response reading. Never fetch feeds with plain `requests` or automatic redirect following.
- Existing Celery export patterns are in `apps/api/plane/app/views/exporter/base.py`, `apps/api/plane/bgtasks/export_task.py`, and `apps/api/plane/bgtasks/analytic_plot_export.py`. CSV cells are sanitized in `apps/api/plane/utils/csv_utils.py` and existing formatters.
- No general report-result cache was found. Reuse Redis and add a narrow, permission-aware cache for report aggregates. Use PostgreSQL indexes and grouped querysets for the scale target.
- The checked-in Spec Kit constitution file contains placeholders only; the plan records that no ratified gate can be evaluated.

## Decisions

### 1. Domain and API placement

**Decision**: Keep the feature in the current Django monolith. Put domain models in `plane.db.models`, product endpoints in workspace/project-scoped `plane.app` routes, and authorized integration endpoints in the `/api/v1/` route tree. Keep frontend features in `apps/web` with typed services and MobX stores.

**Rationale**: This follows the repository's model, API, and app boundaries while reusing current authentication, workspace/project permissions, task workers, and UI infrastructure. The spec requires Cloud and self-managed parity and does not call for an independently deployed service.

**Alternatives considered**: A new service would split authorization and transaction boundaries for entries, sheets, approvals, and rates. Putting every API under the public v1 namespace would also mix ordinary app UI endpoints with integration-facing API conventions.

### 2. Time entry, sheet, timer, and approval consistency

**Decision**: Persist one `TimeSheet` per workspace/person/ISO-week and make its status the authoritative approval state for its entries. Persist retained `TimeSheetRow` records independently of entries. Enforce one running timer per person/workspace with a partial unique constraint and serialize start/stop/switch mutations in a database transaction.

**Rationale**: This models the required zero-hour rows and single approval lock without duplicated status fields. Database constraints prevent concurrent requests from creating duplicate sheets or timers.

**Alternatives considered**: Deriving all rows from entries cannot retain empty work items. Duplicating approval status on every entry can leave the sheet and entries inconsistent. An in-memory timer cannot survive sessions or coordinate multiple API workers.

### 3. Duration and rounding

**Decision**: Parse manual duration input into integer minutes, validate 1–1,440 minutes, and apply the workspace's configured nearest-increment rounding to newly recorded durations with a one-minute minimum. Store canonical minutes; do not recalculate existing entries when settings change.

**Rationale**: Integer minutes avoid floating-point drift for weekly totals, reports, and billing calculations and match FR-002/003 and the stated rounding assumption.

**Alternatives considered**: Decimal-hour storage introduces rounding differences in sums and exports. Applying new workspace rounding retroactively would silently rewrite approved historical records.

### 4. Calendar parsing and recurrence

**Decision**: Add a maintained RFC 5545 parser and recurrence expander through `apps/api/pyproject.toml`/`uv.lock`; isolate parsing behind a calendar service. Use `icalendar` with `recurring-ical-events`, pinned to mutually compatible stable releases after the dependency lock review. Expand events only for the requested current/previous week window.

**Rationale**: The feed may contain timezone definitions, recurrence rules, exceptions, and overrides that should not be reimplemented with string parsing. The `icalendar` documentation describes RFC 5545 parsing and supported Python versions; the recurrence package documents date-range occurrence queries and RRULE/RDATE/EXDATE handling ([icalendar](https://icalendar.readthedocs.io/en/stable/), [recurring-ical-events](https://recurring-ical-events.readthedocs.io/en/latest/)). These support the repository's Python 3.12 target. Dependency versions still need to be selected and locked in implementation.

**Alternatives considered**: Hand-parsing ICS would mishandle standards-compliant escaping, timezone and recurrence semantics. Storing a broad calendar library in the browser would expose feed credentials and bypass server-side host safety controls.

### 5. Calendar fetch safety and stored secrets

**Decision**: Fetch ICS feeds asynchronously through Celery using `pinned_fetch_following_redirects` and the existing URL validation utilities. Enforce HTTPS/HTTP scheme validation, no embedded credentials unless explicitly supported, five redirects, public-address checks for non-allowlisted hosts, approved-host checks for private network destinations, response size/time limits, and a one-minute owner-triggered sync throttle. Encrypt the full feed URL at rest and reveal only the host in settings. Keep response diagnostics to at most 2 KB and readable only by the owner and authorized workspace administrators.

**Rationale**: Calendar URLs often contain bearer secrets. DNS pinning and validation at every redirect close common SSRF and DNS-rebinding paths while retaining the approved customer-network use case in the specification.

**Alternatives considered**: Plain HTTP clients, automatic redirects, URL display in settings, or unbounded response bodies can expose internal services, leak feed credentials, or exhaust worker memory.

### 6. Rates and private financial data

**Decision**: Store effective-dated person bill/cost rates and separate optional project bill-rate overrides, including currency and effective-from date. Resolve the applicable records by entry date in a shared calculation service. Admin/billing-manager authorization gates both rate mutations and the inclusion of every financial field in serializers, queries, exports, and cache responses.

**Rationale**: Separate rate types make the project override rule explicit and allow historical entries to retain the correct effective rate. Server-side omission prevents clients from inspecting hidden JSON fields or shared-report payloads.

**Alternatives considered**: Copying rate values to the entry at creation would make backdated entries and later rate corrections inaccurate. Hiding amounts only in the UI would not protect API consumers.

### 7. Reporting and cache

**Decision**: Keep saved time-report definitions in a dedicated workspace-scoped model with validated JSON for date range, grouping, and filters. Query results using allowlisted ORM aggregates, scoped to the viewer's visible projects before aggregation. Cache aggregates in Redis for at most 10 minutes, keyed by canonical definition and a permission-scope fingerprint; remove financial columns at response construction for unauthorized viewers. Shared links require normal authenticated access. Exports bypass this cache.

**Rationale**: Existing analytics use JSON definitions and ORM aggregation, but time reports need distinct privacy rules and a hard freshness contract. Permission scoping before aggregate calculation reduces leakage through totals and timing.

**Alternatives considered**: A workspace-wide cache could expose totals across inaccessible projects. Caching financial and non-financial payloads together is harder to audit. Running every aggregate against all raw rows without indexes/cache risks the 1.5-second target at two million entries.

### 8. Monthly exports and sent-state lock

**Decision**: Create dedicated time-export audit records with an export run, per-currency file records, and immutable included-entry snapshots. Generate files asynchronously from current approved entries only, using the existing sanitization utilities and current effective rates. Marking an export sent records actor/time and makes its included weeks ineligible for reopening.

**Rationale**: Generic export history captures job state but not the immutable financial snapshot and sent-state relation needed to preserve client billing and payouts. One file per currency avoids implicit FX conversion.

**Alternatives considered**: Recomputing a previously sent export from live entries can alter finance records. Reusing generic export history alone cannot reliably lock exact included weeks or preserve sent file contents.

### 9. External integration writes

**Decision**: Provide versioned API endpoints with the repository's existing API-token authentication. Treat the integration actor separately from the time owner; default writes to the actor's own entries, and allow another person's entries only when the actor has the same project-admin authorization required by the product API. Support an idempotency key for retry-safe creates.

**Rationale**: This gives integrations the same project-availability, ownership, and approval-lock checks without making API credentials an implicit impersonation grant.

**Alternatives considered**: A separate service identity acting as any member would bypass the spec's ownership protection. Reusing only UI-oriented endpoints would leave the external interface version/auth contract unclear.

## Resolved Specification Details

- Keep Monday as the fixed ISO week start and use the person's configured timezone for sheet display and week boundaries.
- Derive approval state from the sheet; submitted sheets remain editable, approved sheets and entries lock, and rejected sheets return to draft with a required reason.
- A zero-hour week routes to the workspace default approver, then all workspace admins. For non-empty sheets, choose the project with the most minutes, break ties by latest entry, then use its lead, workspace default, or all admins.
- Store report sharing as a shared definition, not a public bearer URL. Each viewer receives only authorized project data and financial fields.
- Store export currency per applicable effective rate and split mixed-currency runs; do not convert.
- Require project bill-rate currency to match the person's effective rate currency for overlapping dates so cost, billable value, and margin use comparable units; reject conflicting rate configuration rather than inventing an exchange rate.
- Retain the existing project time-tracking flag and additionally gate by workspace/instance availability.
- Empty timesheet rows remain until the owner removes them or the sheet lifecycle policy removes them; imports use the same issue resolver as manual row addition.

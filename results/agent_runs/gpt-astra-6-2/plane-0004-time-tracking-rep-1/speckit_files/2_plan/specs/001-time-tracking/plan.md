# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature** `001-time-tracking` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [WM-1820 specification](spec.md)

## Summary

Use a single PostgreSQL ledger for work-item time, weekly review and finance. Every entry belongs to its owner's local week. Browser actions, calendar jobs, CSV imports and desktop API requests use the same Django commands. Approval locks the week at a reviewed revision. Reports apply the viewer's current scope before aggregation, and finance exports retain the exact lines used for settlement.

## Technical Context

| Area | Design target |
| --- | --- |
| Runtime | Python 3.12, Django 5.2, DRF, psycopg, Celery 5.5 and Beat. TypeScript 5.8, React 19, React Router 8 and MobX 6 in the pnpm workspace. |
| Storage | PostgreSQL for entries, revisions, assignments, effective rates and export provenance. Redis for bounded report reuse. Existing private object storage for generated CSVs. |
| Platform | Plane Cloud and self-managed API, worker, scheduler, web and instance-admin deployments. Use existing identity, email, notifications and API key authentication. |
| Verification | pytest-django unit, app/v1 contract and smoke tests in Docker. Exercise concurrency on PostgreSQL, calendar boundaries with controlled fixtures, web controls with representative roles, and measured report workloads. |
| Scale and performance | At two million entries per workspace with 60 Monday leads, report open p95 below 1.5 seconds and reusable opens above 80%. Include permission lookup and rendering in end-user measurements. Median known-duration logging below ten seconds on each of three paths. |
| Constraints | Minute-accurate local dates, one running timer per person, one sheet per workspace/person/week, revision-consistent approval, finance-only monetary fields, bounded private feed processing, auditable exports. |

## Constitution Check

Before research, the checked-in constitution contained an unratified template with no project-specific gates. Apply the repository's Agent Development Guide and the feature's acceptance criteria. Keep business rules on the API, build within existing apps, and include unit tests for each feature. Generate migrations with Django and commit the generated lockfile. Pin new Python dependencies and lock with the required uv version. Use strict TypeScript, workspace imports, Propel primitives and translated strings with locale-key parity. New Python and TypeScript files require the repository copyright header.

## Project Structure

| Location relative to repository root | Implementation responsibility |
| --- | --- |
| `apps/api/plane/db/models/`, `apps/api/plane/db/migrations/` | Time models, constraints, indexes, settings defaults and additive migrations. |
| `apps/api/plane/time_tracking/` (new module) | Shared scoped item resolver, ledger mutations, review transitions, calendar policy, report queries and settlement logic. |
| `apps/api/plane/app/{urls,views,serializers}/`, `apps/api/plane/api/{urls,views,serializers}/` | Browser and public v1 adapters. Extend existing deletion paths and permission checks for protected items. |
| `apps/api/plane/bgtasks/`, `apps/api/plane/utils/`, `apps/api/plane/license/` | Calendar scheduling, notifications, export delivery, private storage, instance configuration and rollout. |
| `apps/web/app/routes/`, `apps/web/components/`, `apps/web/store/` | Workspace Time, approvals, calendar chips, reports, sidebar, settings, header timer and item detail. Keep ephemeral stop-form input local and authoritative state in the web store. |
| `apps/admin/`, `packages/{types,services,i18n}/src/` | Instance availability controls, typed DTOs, service clients and translated UI copy. |
| `apps/api/plane/tests/` | Units, integration contracts, permissions, transactional races and smoke coverage. |

Feature design artifacts are [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Phase 0 — Research outcome

The [decision record](research.md) resolves storage, reuse, permissions, calendar transport, concurrency and test choices. Use the existing time-estimate unit when available. Preserve historical records when new logging is disabled. Treat shared reports as saved queries and review assignment as a narrowly scoped permission on one week.

## Phase 1 — Design and delivery dependencies

1. **Ledger and work-item Time (US1, FR-001–005).** Land additive schema, shared item authorization, duration normalization and mutations first. Use the server's active interval for the header and assignee-side timer. Refresh on command completion, window focus and bounded polling while active or visible so idle devices also discover starts. Stop previews use a fixed end instant, editable segments and the project billable default. A failed switch rolls back the entire command. Render newest-first entries and derive remaining minutes as the positive difference between a time estimate and logged minutes.
2. **Weekly grid and review (US2–3, FR-006–008, FR-013–016).** Build the owner grid over the same entries. Index the four recent-activity sources, allow direct lookup outside that window, and persist empty rows independently. Apply CSV imports through the same resolver and grid commands. Introduce week revisions, then approval detail, comments, rejection, bulk approval, notifications and reopen. Deletion guards must cover individual, bulk, API and cascading paths that could remove approved time. Lock source and destination on moves. Make a stale revision actionable by returning the affected sheet for refresh.
3. **Calendar (US4, FR-009–012).** Connect a read-only published feed. Beat schedules eligible active owners every 15 minutes. Serialize sync by connection, validate its generation before committing results, and preserve the previous successful window on failure. Track recurring occurrences across schedule edits. Only the owner may inspect status, diagnostics and suggestions. Recheck project access and settings at conversion. Pause on the tenth consecutive failure and deliver one owner notification.
4. **Rates and reports (US5, FR-017–020).** Establish finance grants, contractor designation and dated rates before money projections. Build all three report presets on one filtered query. Apply membership and finance gating to totals, details, cached results, CSVs and v1 serializers. Restrict cache reuse to equivalent effective scopes. Group amounts by settlement currency and surface missing rates. Validate indexed cold queries and cache coalescing under the Monday workload before beta.
5. **Financial close (US6, FR-021–022).** Generate approved client/project billing and contractor payouts asynchronously from a consistent snapshot. Store membership, resolved rates, amounts and file identity. Serve via authenticated expiring links. Mark-sent revalidates live scope, approval, hours and amounts, serializing with reopen, rate changes and concurrent changes to the qualifying set. Keep a sent manifest immutable.
6. **Controls and measurement (FR-023–024).** Gate all entry points server-side using instance availability, then workspace and project settings at their specified scopes. Initialize self-managed availability for the 1.14 rollout, calendar suggestions on, one-minute rounding and project billable default true. Preserve existing project tracking choices. Instrument distinct weekly logging projects/enabled projects, entries/active logger, source counts, review duration, rejection and reopen events, connected feeds, shown/converted suggestions, sync failure status, report latency and reuse. Use event IDs for deduplication and exclude titles, feed addresses, descriptions and monetary data from telemetry.

### Rollout and acceptance

Deploy additive schema and compatible readers before enabling writers and workers. Existing workspaces start with no sheets or rates. Create sheets lazily. Support disabling new capture while retaining historical review and settlement. Dogfood on January 25, 2027 with US1–3 and retry/race coverage. Gate the February 22 Cloud partner beta and self-managed release candidate on calendar destination controls, viewer-specific reports and export reconciliation. For April 12 Cloud GA and self-managed 1.14, exercise all four partners' workflows and SC-001–005, including median submission-to-approval below 24 hours in beta. Keep measurement results separate from design targets.

### Post-design constitution check

The model, interfaces and validation scenarios fit the existing application and deployment topology. Migration generation, locale parity, typed clients, unit coverage and PostgreSQL concurrency checks carry forward as implementation gates. No constitution exceptions are required.

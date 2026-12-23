# Implementation Plan: Time Tracking

**Branch**: `[001-time-tracking]` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-time-tracking/spec.md`

## Summary

Add time tracking across the Django/DRF API and Plane web app. Persist worklogs, a single cross-device timer per user, weekly timesheets and approvals, calendar suggestions, effective-dated rates, saved reports, and auditable billing/payout exports in PostgreSQL. Reuse the existing per-project time-tracking flag, Celery and notification infrastructure, work-item activity, export processing, and frontend MobX/service/type patterns. Add a workspace feature gate and settings. Enforce authorization, approval locks, and financial-field visibility in the API. Fetch ICS feeds with the repository's pinned-IP URL security helper and keep feed addresses encrypted.

## Technical Context

**Language/Version**: Python 3.12; TypeScript (repository strict mode), React 19.

**Primary Dependencies**: Django 5.2.17, Django REST Framework 3.18.3, Celery 5.5.3, PostgreSQL, Redis, React Router, MobX, and `@plane/types`. Use an RFC 5545-compatible Python parser for calendar feeds, pinned in `apps/api/pyproject.toml` and `apps/api/uv.lock` when implemented.

**Storage**: PostgreSQL for workspace settings, entries, timers, timesheets, rates, report definitions, calendar feed metadata/suggestions, and export audit records. Encrypt the full calendar feed URL at rest. Redis/Celery for scheduled feed refresh, notifications, and asynchronous export generation. Reuse existing export file storage.

**Testing**: Backend pytest-django unit and API contract suites under `apps/api/plane/tests`; web/type validation using repository checks and the test conventions available in the affected packages. Include transaction/concurrency, object-permission, API-contract, export, and calendar-fetch coverage during implementation. No tests are run as part of this planning step.

**Target Platform**: Hosted and self-managed Plane deployments; API and workers run in the existing Linux/Docker deployment, web client in supported browsers.

**Project Type**: Existing web application with Django REST API and React/TypeScript frontend.

**Performance Goals**: Built-in and saved reports under 1.5 seconds at p95 for workspaces with up to 2 million entries. Timer operations and timesheet reads/writes should remain interactive; exports and calendar synchronization run asynchronously where work may be large or network-bound.

**Constraints**: Preserve workspace and project isolation; respect per-viewer work-item access. A project must have time tracking enabled and the workspace feature gate must be on before entries can be created. An approved week is immutable except for an authorized reopen. Rates and derived financial figures are available only to billing managers and workspace administrators. Keep amounts grouped by currency. Calendar fetching must defend against SSRF, redirects, DNS rebinding, unbounded response bodies, and private-network access outside explicit approved hosts. Durations are integer minutes from 1 through 1,440 after configured rounding.

**Scale/Scope**: One weekly timesheet per user and ISO Monday week across their workspace projects; one active timer per user across devices; up to 2 million time entries per workspace for the report target. Includes work item time views, timesheets, approvals, one read-only calendar feed per user/workspace, rates, shared report definitions, integration API access, and billing/payout CSV exports.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the Spec Kit placeholder template and no ratified project principles, constraints, or governance rules. There are therefore no constitution-defined gates to fail. The plan follows the repository's applicable development guidance:

- **Existing architecture**: Extend the current Django model/API layout and React/MobX frontend; no new service or Django app is proposed.
- **Data and permission safety**: Put project access, approval state, and financial permission checks in API/query/serializer logic. Keep immutable audit data for approvals and sent exports.
- **Network safety**: Use the existing SSRF-safe pinned-IP fetch implementation for calendar feeds; apply the configured approved-host policy for customer-managed servers.
- **Database integrity**: Use database uniqueness/check constraints and transactions for one timer, one timesheet per person/week, one row per timesheet/work item, and approval/export state transitions.
- **Compatibility and quality**: Add migrations and lockfile updates through the documented Django workflow; add backend and frontend coverage in implementation. Existing estimates continue to work independently.

**Gate result**: PASS. No unresolved technical-context questions remain; design choices and their alternatives are recorded in [research.md](research.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── openapi.yaml
└── tasks.md                 # Phase 2; not created by this command
```

### Source Code (repository root)

```text
apps/api/plane/
├── db/models/time_tracking.py
├── db/models/__init__.py
├── db/migrations/            # generated migrations and migrations_lockfile.txt
├── api/serializers/time_tracking.py
├── api/views/time_tracking.py
├── api/urls/time_tracking.py
├── api/urls/__init__.py
├── bgtasks/time_tracking_task.py
└── utils/time_tracking/      # domain rules, ICS parsing, reporting, CSV renderers

apps/api/plane/tests/
├── unit/                     # model/service/permission rules
├── contract/api/             # public REST API behavior
└── contract/app/             # application workflow behavior

apps/web/
├── app/(all)/[workspaceSlug]/(projects)/...  # timesheet, approvals, reports
├── app/(all)/[workspaceSlug]/(settings)/...  # workspace/project time settings
├── components/issues/issue-detail/...         # work item Time view
├── components/time-tracking/                  # shared feature UI
├── services/time-tracking.service.ts
├── store/time-tracking/                       # MobX feature stores
└── hooks/store/time-tracking/                 # store hooks

packages/types/src/time-tracking/              # shared request/response types
```

**Structure Decision**: Keep backend behavior in the existing `apps/api/plane` Django app and expose it through the current DRF URL registry. Add a focused model module rather than a separate Django app. Build web UI using the existing workspace route groups, issue detail components, MobX stores, services, and shared package types. Keep domain rules (especially week routing, effective-rate selection, financial visibility, and calendar URL handling) in backend services so the REST integration surface and UI follow the same rules.

## Complexity Tracking

No constitution violations or additional architectural projects are proposed. The feature's separate entities reflect independent lifecycles required by the specification (entry, timer, timesheet, approval, calendar, rates, report definition, and export audit); they remain within existing application boundaries.


# Implementation Plan for Time Tracking

**Branch** `001-time-tracking` · **Date** 2026-12-08 · **Spec** [spec.md](spec.md)

## Summary

Add work-item time entry and timers, cross-project weekly timesheets and approvals, read-only calendar suggestions, viewer-scoped reporting, and monthly finance exports. Use one transactional Django write path across browser and integration surfaces. Treat the approved week version as the basis for immutable entries and reproducible dispatch. Serve fresh report results through permission-scoped caching and generate export files in Celery.

## Technical Context

| Area | Repository choice |
|---|---|
| Language and runtime | Python 3.12, TypeScript 5.8, Node 22, pnpm workspace |
| Dependencies | Django 5.2, DRF, psycopg, Celery 5.5, React Router, MobX, existing Propel and Plane components |
| Storage | PostgreSQL for authoritative state, Redis for report results and coordination, existing private object storage for export artifacts |
| Testing | Django/pytest unit and API contract tests on Docker PostgreSQL, frontend package checks and unit coverage using existing tooling, browser acceptance and load runs |
| Target | Plane web and public API on Cloud and self-managed deployments, with worker and scheduler services |
| Scope | Work items, workspace timesheets, calendar, reports, finance, admin settings and integrations |
| Performance | Visible report results under 1.5 s p95 at two million entries and 60 concurrent viewers, over 80% Monday pilot reuse, up to ten-minute freshness |
| Constraints | Current access on every access-sensitive request, approved entries immutable, integer minute accounting, separate currency totals, calendar I/O limits from FR-018 |

## Constitution Check

**Before research** — `.specify/memory/constitution.md` contains only template placeholders. There are no ratified principles to evaluate. Apply the supplied Agent Development Guide for stack, unit tests, migrations, localization and copyright.

**After design** — Pass against applicable repository guidance. The design extends existing apps and infrastructure, defines unit and contract coverage, uses the generated migration lockfile workflow, and keeps translations in existing locale namespaces. No exception or new deployable service is required.

## Project Structure

```text
specs/001-time-tracking/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── web.md
└── quickstart.md

apps/api/plane/
├── db/{models,migrations}/
├── app/{urls,views,serializers,permissions}/
├── api/{urls,views,serializers}/
├── utils/time_tracking/                  # shared domain operations
├── bgtasks/                              # calendar, notifications and exports
├── analytics/                           # approved aggregate telemetry
├── license/                             # instance feature setting
└── tests/{unit,contract}/
apps/web/{app,components,store}/
apps/admin/                              # instance setting
packages/{services,types,i18n}/
```

Keep session APIs under `plane.app`, API-key integrations under `plane.api`, and access, normalization and mutation rules in shared backend operations. Use workspace routes and existing work-item detail and header components. New API dependencies, if needed for bounded ICS parsing, follow the pinned uv workflow.

## Implementation Design

1. **Settings, entries and timer (FR-001–006, 028).** Apply instance, workspace and project settings through existing admin surfaces. Unify duration and item resolution, access and write guards. Integrate the Time tab and global running timer with existing item details and authenticated navigation. Preserve historical reads when project tracking is disabled.
2. **Weekly workflow (FR-007–016).** Persist empty rows and single grid-source entries. Validate an entire CSV then commit under the week lock. Route submissions and notify after commit. Advance the review version on changes, check it during approval, and share the lock protocol with deletion, date moves and dispatch. Use per-week transactions for bulk approval.
3. **Calendar (FR-017–020).** Schedule eligible connections through Celery, enforce all fetch limits and destination policy, persist safe sync metadata, and convert occurrences idempotently through the standard write path.
4. **Rates, reporting and exports (FR-021–027).** Apply effective rates to entry dates, gate financial projections server-side, use bounded report caching, and generate downloadable finance snapshots from current approvals. Revalidate source and pricing in the dispatch transaction.
5. **Verification and rollout (FR-029, SC-001–006).** Record closed-set metrics for use, approval, calendar and reporting. Validate repository checks, access and transaction tests, reconciliation, browser flows, concurrent report performance and Cloud/self-managed pilots. Preserve the specification’s eligibility and rollout dates.

## Design Artifacts

- [Research decisions](research.md)
- [Data model and transaction rules](data-model.md)
- [API contract](contracts/api.md) and [web contract](contracts/web.md)
- [Validation quickstart](quickstart.md)

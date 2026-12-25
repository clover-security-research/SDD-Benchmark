# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-time-tracking` (Spec Kit feature override on detached HEAD) | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: specs/001-time-tracking/spec.md

## Summary

Use one PostgreSQL entry ledger and weekly approval boundary for item worklogs, timers, imports, calendar conversions and public integrations. Derive reports from permission-filtered entries. Generate finance files from live approved work with immutable line snapshots. Ship the same workflows on Cloud and self-managed installations.

## Technical Context

- **Language/Version** — Python 3.12, TypeScript 5.8.3 strict, Node ≥22.22.0.
- **Primary Dependencies** — Django 5.2.17, DRF 3.18.3, Celery 5.5.3 and Beat, React 19.2.8, React Router 8.3.0, MobX, Propel and Plane blocks. Calendar additions in [research](research.md).
- **Storage** — PostgreSQL authority, Redis for short-lived reports, existing private object storage for CSV.
- **Testing** — Docker pytest unit, API contract and transactional integration tests, Vitest service tests, browser acceptance and load checks.
- **Target Platform / Project Type** — Plane monorepo web and admin clients, Linux API and workers on both deployments.
- **Performance Goals** — P95 opening under 1.5 s at two million entries and 60 leads, Monday reuse above 80%, 90% unaided capture under ten seconds per path.
- **Constraints / Scale** — One global timer per user, weekly consistency across projects, no unauthorized money, ten-minute maximum report lag, 15-week batch review, multi-currency reconciliation.

## Constitution Check

Before research, .specify/memory/constitution.md contains only unratified template placeholders. No binding constitutional gates or exceptions. Repository checks apply.

After design, pass. Existing app boundaries, common permission services, package tests and migration workflow retained. Pin backend changes with uv 0.12.21 in pyproject.toml and uv.lock. Generate migrations with `uv run python manage.py makemigrations db -n time_tracking` and commit generated migrations_lockfile.txt. Use COPYRIGHT.txt headers, catalog and workspace dependency protocols, shared UI imports and translated keys across locales. No unresolved design choices.

## Project Structure

### Documentation (this feature)

```text
specs/001-time-tracking/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/time.md
  quickstart.md
```

### Source Code (repository root)

```text
apps/api/plane/
  db/models/ and db/migrations/    schema and constraints
  time_tracking/                  proposed shared commands, queries and policies
  app/ and api/                   serializers, views and URLs
  license/                        instance configuration
  bgtasks/ and celery.py          feeds, notifications and file jobs
  tests/unit/ and tests/contract/ domain and transport coverage
apps/admin/                       instance controls
apps/web/
  app/routes/core.ts              workspace route registration
  app/(all)/[workspaceSlug]/      Time pages
  components/                     item, header, sidebar and settings surfaces
  store/                          MobX state scoped by workspace and account
packages/
  types/ and services/            shared DTOs, clients and Vitest
  i18n/src/locales/               translated UI
```

**Structure Decision** — Keep business rules outside transport serializers. Both APIs and workers call the same [model operations](data-model.md). Implement the [interfaces](contracts/time.md) in this dependency order.

1. Establish availability, membership predicates and additive schema. Wire project/settings/features-list.tsx, workspace Members and admin controls. Integrate issues/issue-detail/detail-meta-row.tsx and main-content.tsx, header and v1 CRUD. Clear client data on identity, scope or workspace changes.
2. Build My timesheet, resolver and approval queue under workspace Time via components/sidebar/sidebar-navigation.tsx. Establish deletion guards and concurrent review tests before enabling approval. Finance snapshots depend on this lock boundary.
3. Schedule Beat every 15 minutes for enabled feeds opened within seven days. Coalesce jobs per feed. Allow only public destinations at each of at most five redirects except explicit calendar exceptions intersected with deployment customer networks. Always exclude provider infrastructure. Enforce 20 seconds overall and 5 MB decoded. Derive allowlisted plain-text diagnostics from first 2 KB, distinguishing login HTML, expired links and transport failures. Never log URLs or raw content. Pause and notify owner at ten consecutive failures. Successful manual retry clears failures and resumes. Test Google, Outlook, iCloud, Nextcloud, SOGo and Exchange fixtures.
4. Filter before aggregation and before serving cached results. Key by workspace, normalized definition including dates, effective visible project set, item restrictions, finance capability and policy version. Recompute authorization each read. Share only equivalent scopes. Use single-flight cache fills, TTL ≤600 seconds from snapshot and Monday prewarming for popular definitions. Inspect query plans for date indexes, indexed effective-rate joins and label fan-out. Keep exports independent of caches.
5. Roll out behind instance and project gates. Validate Cloud beta for February 22, 2027 and both GA targets for April 12 using [quickstart](quickstart.md). Disable new capture and jobs on rollback, preserve history and sent protections. Avoid destructive schema rollback.

## Measurement and validation

Instrument weekly enabled projects with entries / enabled projects, entries per active user, origin mix, submission-to-decision intervals by submission cycle, rejection share and reopen count. Track connected feeds, chip impressions, conversions and failures by safe status. Measure route-to-render median/P95 and Monday authorized cache hits / opens. Emit counts, durations and bounded categories only. Exclude private text, feed details and financial data. Use [acceptance checks](quickstart.md) for SC-001–006.

## Complexity Tracking

No constitutional violations requiring justification.

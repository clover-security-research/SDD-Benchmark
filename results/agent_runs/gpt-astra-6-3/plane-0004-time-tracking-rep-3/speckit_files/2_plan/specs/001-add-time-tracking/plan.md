# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Branch**: `001-add-time-tracking` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: specs/001-add-time-tracking/spec.md

## Summary

Make a person's local weekly sheet the authority for worklog changes and approvals. Share transactional Django commands between web and desktop clients. Compute reports from visible entries and create auditable finance snapshots only from approved work.

## Technical Context

- Python 3.12, Django 5.2.17, DRF 3.18.3, Celery 5.5.3, PostgreSQL, Redis, existing broker and private object storage. Add ICS dependencies through uv 0.12.21 with lockfile.
- Strict TypeScript, Node ≥22.22, pnpm 11.10, React Router, MobX, Propel and Plane blocks. Browser application and public REST integrations on Cloud and self-managed Linux deployments.
- pytest-django unit and contract tests, PostgreSQL concurrency tests, Vitest service and web tests, Docker acceptance and load runs. Target p95 below 1.5 seconds across two million entries and 60 Monday viewers. Preserve current authorization on every response and exact per-currency amounts.

## Constitution Check

Before research — pass. The constitution contains unratified placeholders only. Apply AGENTS.md for package boundaries, migrations, testing, localization and headers.

After design — pass. Shared commands, existing deployment services and scoped interfaces satisfy those constraints. Generate db migrations and migrations_lockfile.txt together, use catalog and workspace dependencies, copyright headers, translated locale parity and unit coverage. No exceptions required.

## Project Structure

### Documentation (this feature)

- specs/001-add-time-tracking/ contains this plan, [research](research.md), [data model](data-model.md), [interface contracts](contracts/time.md) and [validation guide](quickstart.md).

### Source Code (repository root)

Proposed locations within the existing monorepo

```text
apps/api/plane/
  db/models/ and db/migrations/       persistence and constraints
  time_tracking/                     shared commands, policy, queries and valuation
  app/{urls,views,serializers}/       session endpoints
  api/{urls,views,serializers}/       desktop endpoints
  license/ and utils/                instance configuration and destination policy
  bgtasks/ and celery.py             sync, delivery and export workers
  tests/{unit,contract}/             domain, API and race coverage
apps/admin/                          instance control
apps/web/
  app/routes/core.ts                 workspace Time routes
  components/                        time, workspace, project settings and issue detail
  store/root.store.ts and store/     workspace state and global timer
packages/{types,services,i18n}/      shared DTOs, clients and translated copy
```

**Structure decision** — Keep the domain module inside the existing API process. Register models in db and use thin DRF adapters. Reuse existing workers and web stores.

## Delivery design

1. **Recording and weekly workflow (FR-001–008, 023).** Wire project settings/features-list.tsx, issue-detail root and sidebar, workspace header and sidebar. Put timer beside assignee and editable stop preview in header flow. Render Time for enabled readable items. Default workspace Time to current My timesheet with previous/next controls, paste/search, removable pins and CSV preview. Refresh authoritative versions after conflicts. Use the model transaction rules for all sources.
2. **Review (FR-013–016).** Add recipient preview, visible state and rejection history, grouped queue, comments and per-selection outcomes. Reuse notification and email tasks. Test approval racing every write path and lifecycle operations.
3. **Finance (FR-017–018, 021–022).** Add Members grant and restricted Billing rates and export screens. Select latest dated records ≤ work date, preferring applicable project bill override. Multiply exact minutes by rate / 60 and round half up per line to currency precision. Bill only billable time, cost all time. Missing required inputs flag incomplete totals and block affected files. Filter approved work dates within month before grouping. Apply snapshot checks from data model.
4. **Reports (FR-019–020).** Filter in SQL before joins, options and totals. Finance sees workspace scope, others current member projects with item restrictions. Use indexed effective-date lookups, aggregate before label fanout and inspect query plans at scale. Cache for at most 600 seconds by workspace, normalized definition/revision, resolved date bounds, current visibility fingerprint including guest predicates and finance rights. Coalesce concurrent identical misses and warm popular Monday definitions per equivalent cohort. Recheck scope before serving. Clear local data on account or membership changes.
5. **Calendar (FR-009–012).** Beat selects unpaused feeds opened via sheets in seven days every 15 minutes. Queue IDs only. Check enablement and feed generation before fetch and commit. Permit public HTTP(S) and operator-verified customer hosts/CIDRs only, always excluding infrastructure and unrelated private addresses. Pin each validated hop, maximum five redirects, 20 seconds total and 5 MB decoded. Parse busy timed occurrences, ignore cancelled/free/all-day, resolve a single eligible title/body match. Replace unused chips only after successful sync. On failure retain stale chips, expose only status or error class and up to 2 KB allowlisted plain text, pause and notify once at ten failures. Manual success resets. Disconnect removes ciphertext and unused suggestions.
6. **Measurement and rollout (FR-024).** Emit weekly enabled/eligible project share, entries per active user and source distribution, median review latency, rejection share of decisions, reopen count, connected feeds, chip impressions/conversions, failures by status, report p50/p95 and Monday hit share. Exclude content, URLs and rates. Ship additive schema before workers and UI. Gate dogfood Jan 25, partner beta and self-managed RC Feb 22, GA and 1.14 Apr 12 2027 on validation. Disable new intake on rollback while retaining history and audit data.

## Complexity Tracking

No constitution violations.

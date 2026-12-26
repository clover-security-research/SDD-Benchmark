# Implementation Plan: Time Tracking — Worklogs, Timesheets & Billable Reports

**Spec Kit feature** `001-time-tracking` · **Checkout** detached HEAD · **Date** 2026-12-26 · [Feature specification](spec.md)

## Summary

Use the weekly timesheet as the consistency boundary for recording, reviewing and exporting work. Each source writes an ordinary entry through the same Django service. Approval locks its entire week. Reports may reuse a snapshot for ten minutes, while exports reconcile against live approved entries and keep a permanent record of their inputs.

Deliver the P1 recording, grid and review flows first. Calendar conversion, reporting and exports build on their duration, identity and lock rules. Target Cloud beta on February 22, 2027, Cloud GA on April 12, 2027 and self-managed 1.14.

## Technical Context

| Aspect | Design |
| --- | --- |
| Languages and frameworks | Python 3.12, Django 5.2, DRF, Celery 5.5 with beat. TypeScript 5.8, React 19, React Router, Vite and MobX. Use the checkout's locked versions. |
| Storage | PostgreSQL for source records, audit, reporting facts and export membership. Redis-compatible cache for shared report results. Existing private object storage for export files. |
| Platforms | Plane web, instance admin and public REST v1 on Cloud and self-managed. Workers handle calendar I/O, report refresh, notifications and private file generation. |
| Dependencies | Use existing requests transport, Fernet helper, dated Decimal arithmetic, CSV utilities and OpenTelemetry instrumentation. Pin the iCalendar parser and recurrence library in apps/api/pyproject.toml and uv.lock. |
| Tests | pytest-django unit and contract suites, real PostgreSQL concurrency tests, deterministic Celery/clock/ICS fixtures, client duration and store unit tests, API role matrix and browser acceptance scenarios. |
| Targets | Two million entries per workspace, 60 concurrent Monday reviewers, p95 report open below 1.5 seconds and more than 80% eligible result reuse. Measure medians below ten seconds to save per logging surface and below 24 hours from submission to approval. |
| Constraints | Immutable approved time, current permissions at every read/download, owner-local ISO weeks, integer minutes, multi-currency separation and per-tenant calendar egress policy. No calendar write credentials required. |

## Constitution Check

**Before research — pass.** The repository constitution in `.specify/memory/constitution.md` is an unratified template with no operative principles. The repository development guide supplies the applicable engineering conventions. The proposed feature fits the existing API, worker and web applications.

**After design — pass.** The design uses typed app services, app-local MobX and existing Propel primitives. Implementation includes unit coverage, uv-managed dependencies and generated Django migrations with the generated migration lockfile. Use repository copyright headers on new Python and TypeScript files. Localized UI strings follow the repository translation workflow with key parity across locales. No architectural exception is required.

## Project Structure

### Documentation

| Artifact under specs/001-time-tracking/ | Purpose |
| --- | --- |
| [spec.md](spec.md) | Product behavior and release criteria |
| [research.md](research.md) | Repository findings, decisions and alternatives |
| [data-model.md](data-model.md) | Persistence, validation, lock order and lifecycle |
| [interfaces.md](contracts/interfaces.md) and [csv.md](contracts/csv.md) | Application, public integration and file interfaces |
| [quickstart.md](quickstart.md) | Implementation acceptance and reconciliation guide |

### Source code

| Repository location | Integration |
| --- | --- |
| apps/api/plane/db/models/ and db/migrations/ | Extend project and membership fields, register new time models, constraints and indexes. Generate migrations using the project's makemigrations command. |
| apps/api/plane/app/ and apps/api/plane/api/ | Private and public DRF routes, permission-aware serializers and OpenAPI declarations. Put shared domain operations in a time-tracking module under plane/utils/. |
| apps/api/plane/license/ and apps/admin/ | Instance availability configuration and instance-admin control. Use the deployment's Cloud plan decision at the same availability boundary. |
| apps/api/plane/bgtasks/, plane/celery.py and plane/utils/ | Scheduled work, outbox delivery, safe network transport and export formatting. |
| apps/web/app/routes/core.ts and apps/web/app/ | Register workspace time, approvals, reports, saved views and settings routes within existing layouts. |
| apps/web/components/, services/ and store/ | Work-item detail and peek, assignee timer, workspace header, sidebar, settings and weekly editor. Refresh authoritative timer on focus, mutation and periodic polling across browsers. |
| packages/types/, packages/constants/, packages/i18n/ and packages/blocks/ | Shared contracts, source/status enums, translations and existing composite components. |
| apps/api/plane/tests/ | Exercise domain rules, both HTTP surfaces, privacy boundaries, worker behavior and database races. |

## Implementation design

| Scope | Behavior and dependencies |
| --- | --- |
| Project access and entry capture (FR-001–005, FR-021–022) | Enforce availability, project setting, actor identity and item visibility server-side. Preserve the existing project opt-in. Offer logged/estimated/remaining minutes and chronological entry activity in detail and peek, newest entries first. Compute financial fields only for authorized viewers. Allow project-admin delegation only within the project. |
| Weekly editor (FR-006–008) | Lazily create the sheet for the owner's local Monday. Union persisted rows and entries across projects. Use one resolver for search, canonical links, identifiers, UUIDs and CSV. Index 30-day candidate activity before fetching display metadata. Make row addition and absolute cell replacement idempotent. Show protected source minutes in a failed cell edit. |
| Review (FR-013–015, FR-022) | Preview the leading project by minutes then newest entry, fall back to the configured reviewer then eligible admins, excluding the author throughout. Freeze assignment at submission. Display submitted corrections and invalidate reviewed versions. Commit each bulk decision independently. Guard item deletion, owner/date moves and asynchronous writes with the same approved-week checks. |
| Calendar (FR-009–012) | Schedule eligible feeds every 15 minutes after a timesheet visit in the last seven days. Atomically claim manual sync once per minute. Bound all redirects, DNS/connect/read time, bytes and recurrence expansion; apply workspace and deployment egress policy at every hop. Publish suggestions only after a complete successful sync. Scope matching, conversion, diagnostics and disconnect to the owner. |
| Rates and reporting (FR-016–019) | Restrict rate and contractor settings to their authorized managers. Resolve project and person rates as of the entry date. Group approved, billable and total minutes with utilization and currency-specific margins. Treat saved reports as definitions. Filter by live viewer scope before aggregation and reuse. Keep review-only sheet access separate from project reporting rights. |
| Month close (FR-020) | Pin eligible entries, rate versions, currency and rounded values under approval locks. Workers render the manifest and deliver an authenticated download link. Reopening invalidates a draft, while an entry in a sent file blocks reopening with the export reference. Revalidate current finance privilege and draft eligibility before download and mark-sent. |
| Measurement (FR-023) | Record workspace/project activation and logging counts per local week, distinct loggers and entries by source. Derive submit-to-approve duration, rejection rate and reopen counts from transitions. Count connected feeds, shown and converted occurrences and failures by safe status. Instrument end-to-end report latency, result hits and request counts. Exclude item text, feed URLs and financial amounts from telemetry. |

### Rollout and validation

Deploy additive tables and defaults before enabling writes. Existing projects retain their setting, existing members start without billing-manager or contractor status, and historical point estimates remain points. Warm report projections before enabling report traffic. Stagger Cloud access by plan and keep the instance availability switch independent of project opt-in. With availability disabled, halt new capture and calendar scheduling and retain stored records and export audit history.

Use the [validation guide](quickstart.md) for role-based acceptance, retry and approval races, financial reconciliation and the Monday load profile. Release checks include measuring logging time separately for the item, prepared grid and matched suggestion, and checking every exported line against the entry manifest.

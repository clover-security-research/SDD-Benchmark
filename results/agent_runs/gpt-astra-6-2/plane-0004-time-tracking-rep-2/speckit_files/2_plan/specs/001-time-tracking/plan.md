# Implementation Plan: Time tracking

**Feature** `001-time-tracking` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Carry an entry from an accessible work item through a personal Monday–Sunday timesheet and independent review into an approved monthly export. Keep minutes and approval state authoritative in PostgreSQL. Both DRF APIs, imports, timers and calendar conversions use the same visibility and mutation services. Financial reporting reads that ledger with current viewer permissions.

## Technical context

| Area | Choice |
|---|---|
| Runtime | Python 3.12, Django 5.2, DRF, PostgreSQL, Celery 5.5 and Beat, Redis and existing private object storage. React 19, React Router, strict TypeScript, MobX and pnpm workspace packages. |
| Targets | Browser-based Plane Cloud and self-managed 1.14 rollout, including installations with an approved internal Exchange route. Use instance configuration and Cloud plan entitlement at the API boundary, then existing project toggle. Keep existing project settings on upgrade. |
| Test stack | Django pytest unit/contract suites, real PostgreSQL transaction tests using separate connections, TypeScript feature unit tests, browser acceptance and concurrent load validation. |
| Scale and latency | Two million entries, 60 concurrent leads, report open p95 below 1.5 s and Monday reuse over 80%. Median entry time below ten seconds per path. Median approval latency below 24 h. |
| Delivery | Internal dogfood 2027-01-25, partner beta 2027-02-22, GA target 2027-04-12. Stage additive schema and backend before clients, validate P1 weekly workflow before enabling finance and calendar. |

## Constitution check

Before research, `.specify/memory/constitution.md` contains an unratified template with no active gates. Repository instructions govern stack, migrations, tests, copyright and translations. After design, the proposed changes remain within the existing apps and packages. Generate migrations and their lockfile together, pin new Python packages with uv, apply repository headers, maintain locale parity and include feature unit tests. No gate exception is required.

## Project structure

| Repository location | Implementation responsibility |
|---|---|
| `apps/api/plane/db/models/`, `db/migrations/` under the same package | Time ledger, unique keys, reporting indexes, approval history and export lineage. |
| `apps/api/plane/app/` and `apps/api/plane/api/` | Session and v1 adapters, serializers, OpenAPI, item read/deletion integration. Place common domain operations in a time-tracking module under `plane/utils/`. |
| `apps/api/plane/bgtasks/`, `plane/celery.py`, `plane/license/` under apps/api | Poll active feeds, deliver in-app/email notifications after commit, generate financial files, evaluate instance availability. |
| `apps/web/app/routes/core.ts`, `apps/web/components/workspace/sidebar/`, `apps/web/components/issues/issue-detail/` | Register workspace Time, My timesheet, review queue, reports, shared links and finance screens. Place timer beside assignee and in workspace header. Replace Worklog placeholder with Time tab. Expose settings in existing administration screens. |
| `apps/web/services/`, `apps/web/store/`, `packages/types/`, `packages/i18n/src/locales/` | Typed requests, scoped MobX state and localized interactions using Propel primitives and Plane blocks. Clear data on workspace, user or permission changes. |
| `apps/api/plane/tests/unit/`, `apps/api/plane/tests/contract/` | Verify policy, calculations, both HTTP adapters, concurrent writers and asynchronous workflows. |

## Design by delivery dependency

1. **Entry and week foundation (FR-001–007, FR-021).** Normalize manual input before validating whole minutes. Query eligible nondeleted items in active projects, preserving closed and archived item visibility and Plane's restricted guest rules. Reuse project membership and project_lead. Create weeks and ordered rows on demand. Scope the picker, grid, paste, calendar match, integration and import through the same resolver. Reconcile cell totals on the server. Show timer conflict state and refresh from the active interval.
2. **Review (FR-012–015).** Rank projects by summed minutes then latest recorded entry, using stable project UUID as final tie-break. Use eligible independent lead, then default approver, then independent active admins. Keep assigned review access limited to that sheet. Use transactional revision checks and per-sheet bulk results. Log corrections and decisions with actor and timestamp.
3. **Calendar (FR-008–011).** Beat selects owners who opened within seven days every 15 minutes. Serialize sync per feed, with one manual start/minute. Fetch through validated pinned hops with a shared 20-second deadline including redirects and reads, five redirects and 5 MB decoded body. Intersect deployment and workspace policy at every hop. Use a worker deadline for blocking I/O. Accept only permitted HTTP(S) calendar destinations. Reject empty encryption results. Parse timed busy instances in the owner's two-week window, handling TZID, exceptions, cancellation and meeting changes. Replace outstanding occurrences only after complete successful sync. Check generation and calendar enablement again before publish. On failure store safe status/error name and at most 2 KB sanitized inert diagnostic; omit unsafe body text. Pause and notify once on the tenth consecutive failure. Correcting URL and syncing resumes service. Hide suggestions and stop reads when disabled.
4. **Finance (FR-016–020).** Select latest rate at or before each local date, preferring person/project bill override. Use indexed date-range queries and grouped SQL for three presets and custom filters. Group by project, person, client, ISO week or label; disclose multi-label attribution per group and calculate grand totals from distinct entries. Utilization is billable/total or unavailable at zero. Mark missing rates as incomplete. Cache for at most 600 seconds by workspace, canonical definition, resolved dates, effective project/item visibility (including restricted guest identity), finance privilege and policy version. Recompute authority before every hit. Coalesce concurrent fills; index and examine representative plans before considering preaggregation. Generate files from a consistent approved snapshot, verify again at send and protect reopen as specified in the data model.
5. **Measurement (FR-022).** Record enabled projects with entries / enabled projects per week, entries per active user and source shares. Measure submission-to-approval intervals, rejection share and reopen counts from audit records. Count connected feeds, impressions, conversions and failures by safe status. Record client navigation-to-render and server report duration, cache hits and requests. Keep metric dimensions free of feed URLs, titles, amounts and descriptions.

## Design artifacts

[Research decisions](research.md) · [Data model and transaction protocol](data-model.md) · [API and file contracts](contracts/time-tracking.md) · [Validation guide](quickstart.md)

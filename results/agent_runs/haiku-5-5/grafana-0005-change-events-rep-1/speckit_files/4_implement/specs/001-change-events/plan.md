# Implementation Plan: Change Events

**Branch**: `001-change-events` (name only; no git branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is [research.md](./research.md). Phase 1 output is [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

Change Events lets platform teams send deploy and change signals from GitHub, GitLab, Argo CD, or any CI system into Grafana. Each signal becomes an organization-level annotation tagged with its kind, service, environment and source, so it appears as a marker on dashboards, in the Changes drawer, in Explore, and on alert rule pages. Grafana authenticates each delivery by its format, responds before doing slow work, and fans the change out to any additional organizations. Enrichment with commit and pull request context, and optional quiet silences during deploys, run as durable background jobs after the response.

Technical approach (from research.md):

- A new backend domain package `pkg/services/changeevents/` with per-format parsers, ingest, fan-out, enrichment, quiet windows and a background job worker. HTTP routes are thin handlers in `pkg/api/`.
- Reuse the annotation repository for change markers, so existing annotation reads, retention and Explore queries work unchanged.
- Store raw deliveries, enrichment results and secrets separately from annotation reads, so the raw body and secrets stay behind change-source permissions.
- Use the existing Alertmanager silence path for quiet windows, and durable DB-leased jobs for fan-out, enrichment and expiry.
- Feature toggle `grafana.changeEvents`, with the public-preview stage for 13.6.
- Frontend work in `public/app/features/changes/`, the dashboard-scene built-in annotation, and the alerting detail page. Delivered as a separate PR stream from the backend, per `AGENTS.md`.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend. TypeScript and React (Node version pinned in `.nvmrc`) for the frontend.

**Primary Dependencies**: Existing only; no new third-party dependencies are planned.
- Backend: xorm via `pkg/services/sqlstore`, Wire DI, `pkg/services/annotations` (Repository), `pkg/services/ngalert/notifier` (SilenceService and MultiOrgAlertmanager), `pkg/services/accesscontrol` (fixed roles), `pkg/services/encryption` (secret encryption), `pkg/infra/httpclient/httpclientprovider` (outbound HTTP), `golang.org/x/time/rate` (already in `go.mod`), `pkg/services/featuremgmt` (toggle).
- Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/scenes` (dashboard scenes), Emotion via `useStyles2`, RTK Query for data fetching.

**Storage**: SQL through `sqlstore`, which runs on SQLite by default and is also tested on Postgres and MySQL. New tables: `change_source`, `change_source_target_org`, `change_event_detail`, `change_job`, `change_deploy_window`. Change markers are stored as annotations. Migrations live in `pkg/services/sqlstore/migrations/`.

**Testing**:
- Backend: `go test` with table-driven tests and fixtures under `testdata/`. Time-dependent behavior is tested with `testing/synctest`, not sleeps. SQL-backed tests use the `TestIntegration*` naming so they run across the database matrix. API handler tests cover each status code in the contracts.
- Frontend: Jest with React Testing Library (`pnpm exec jest --no-watch`), following `frontend-testing-strategy`. `panel-testing-strategy` applies to the alert-rule panel and any visualization component. Playwright E2E covers the source setup flow and the Changes drawer.

**Target Platform**: Grafana server on Linux (self-managed and Grafana Cloud-style deployments), and modern browsers for the UI.

**Project Type**: Web service feature inside the Grafana monorepo (Go backend and React frontend), delivered as two PR streams.

**Performance Goals**:
- 50 deliveries per second per instance (spec assumption).
- 95% of accepted deliveries visible on dashboards within 5 seconds of receipt (SC-002).
- 99% of deliveries acknowledged within 150 ms under that load (SC-003).
- Enrichment requests time out after 10 seconds and never delay the response (FR-039, FR-021).

**Constraints**:
- The synchronous path does one primary annotation write plus one detail row, then returns (research R7).
- Signing secrets and enrichment tokens are encrypted at rest, never returned after being set, and never logged (FR-006, FR-060).
- Enrichment must not send tokens to untrusted hosts or reach private addresses without explicit allowance (FR-037, FR-038).
- Raw deliveries are readable only by users with change-source read permission (FR-034).
- The feature is absent when the toggle is off (FR-055).
- Metric labels are bounded and never include source identifiers (FR-061).
- Rate limits and in-memory caches are per instance (research R9, R11). Known limitation, documented.

**Scale/Scope**:
- Up to 100 change sources per organization by default (0 means unlimited).
- Default 600 deliveries per minute per source.
- Up to 20 commit references enriched per event.
- Request bodies up to 256 KB.
- Quiet windows from 60 seconds to 2 hours (default 15 minutes).
- Fan-out to at least 14 target organizations (SC-009).
- Deleted sources purged after 30 days.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status of the constitution**: `.specify/memory/constitution.md` is still the unfilled template and ratifies no principles. The gates below therefore use the repository's own rules from `AGENTS.md` and `contribute/`, which are the binding standards for this codebase.

| Gate | Source | Result |
| --- | --- | --- |
| Follow existing patterns in surrounding code | `AGENTS.md` Principles | **Pass.** Reuses annotations, accesscontrol fixed roles, feature toggles, encryption, httpclientprovider, Wire DI |
| Tests for new functionality, with `synctest` for timing | `AGENTS.md` Principles | **Pass (planned).** Per research R23 |
| Frontend tests follow the repo testing skills | `AGENTS.md` Principles | **Pass (planned).** Jest and RTL, `panel-testing-strategy` for viz |
| Keep changes focused; avoid over-engineering | `AGENTS.md` Principles | **Pass with justification.** See Complexity Tracking; the new tables are required by spec FRs |
| Separate PRs for frontend and backend | `AGENTS.md` Principles | **Pass.** Two PR streams, see Structure Decision |
| Prevent XSS, SQL injection and command injection | `AGENTS.md` Principles | **Pass (planned).** All SQL through xorm parameter binding; the UI renders the raw body as text or formatted JSON, never HTML; no shell execution in the feature |
| Secrets not logged or returned | Spec FR-006, FR-060 | **Pass (planned).** Encrypted at rest, masked in reads |
| Metrics reviewed against instrumentation guide | `AGENTS.md` Code Review Rules, `contribute/backend/instrumentation.md` | **Pass (planned).** Bounded labels, single registration, `grafana_changeevents_` namespace |
| Wire regenerated after service init changes | `AGENTS.md` Key Notes | **Pass (planned).** `make gen-go` |
| Feature toggle naming and generation | `contribute/feature-toggles.md` | **Pass with recorded deviation.** Toggle is `grafana.changeEvents` (spec said `changeEvents`), see research R1 |
| Backend test classification | `AGENTS.md` Key Notes | **Pass (planned).** SQL tests named `TestIntegration*` |
| Unified storage compatibility | `AGENTS.md` Service compatibility | **Not applicable.** No change to `pkg/storage/unified/` |
| Comments: no links, only "why" comments | `AGENTS.md` Comments | **Pass (planned).** |
| Documentation style | `docs/AGENTS.md` | **Deferred.** User docs are a later PR after the feature is stable |
| Human approval before any `git push` | `AGENTS.md` Human Review Gates | **Gate applies.** Nothing is pushed without explicit approval |

**Gate result**: No unjustified violations. The deviation in R1 and the deferred docs are recorded here and in research.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── ingest.md            # Ingest endpoint contract (deliveries, auth, responses)
│   ├── management-api.md    # Change sources management API
│   └── reading-changes.md   # Annotation query, drawer, detail view, alert panel
├── checklists/
│   └── requirements.md      # Existing spec checklist
└── tasks.md                 # Phase 2 output (/speckit-tasks command, not created by this step)
```

### Source Code (repository root)

Backend (PR stream 1):

```text
pkg/services/changeevents/
├── service.go               # Wire-provided service: sources, ingest orchestration
├── store/                   # xorm store for change_source, target orgs, detail, jobs, windows
├── formats/
│   ├── format.go            # Format detection order (FR-009) and canonical event type
│   ├── github.go            # GitHub parser and event mapping (FR-027)
│   ├── gitlab.go            # GitLab parser and event mapping
│   ├── argocd.go            # Argo CD parser and deployment identifier
│   ├── generic.go           # Generic parser and timestamped signature
│   └── testdata/            # Fixture payloads per format
├── auth/                    # Signature and token checks, secret rotation window (R5, R17)
├── ingest/                  # Accept pipeline: state, rate limit, auth, parse, primary write
├── ratelimit/               # Per-source limiter with eviction (R9)
├── fanout/                  # Per-org fan-out job handler (R8, R20)
├── enrich/                  # Provider client, dial guard, trusted hosts, cache (R10, R11)
├── quiet/                   # Deploy windows and Alertmanager silences (R12)
├── jobs/                    # Lease-based worker and expiry/purge loops (R8, R19)
├── provisioning/            # File-based source loader (R21)
└── metrics.go               # Bounded measures, registered once (R18)

pkg/api/
├── changeevents_ingest.go   # POST /api/change-sources/ingest/{uid} (reqNoAuth)
├── changeevents_sources.go  # Management routes under /api/change-sources
└── changeevents_detail.go   # Raw delivery and enrichment detail (read-permission gated)

pkg/services/sqlstore/migrations/
└── change_events_mig.go     # Tables and indexes from data-model.md

pkg/services/accesscontrol/
└── (fixed roles and actions for change-source reader and writer, beside existing fixed roles)

pkg/services/featuremgmt/
└── registry.go              # grafana.changeEvents entry, then make gen-feature-toggles

pkg/services/provisioning/
└── changesources/           # Provisioner wiring for the file loader

pkg/setting/
└── setting_change_events.go # [change_events] instance settings (FR-054)

conf/defaults.ini            # Documented defaults for [change_events]

pkg/server/wire.go           # Service registration; then make gen-go
```

Tests for backend packages sit next to the code (`*_test.go`) and in `pkg/api/` for handlers.

Frontend (PR stream 2):

```text
public/app/features/changes/
├── api/                     # RTK Query endpoints for /api/change-sources and detail
├── pages/                   # Source list, create/edit, Recently deleted
├── components/
│   ├── ChangesDrawer/       # Drawer next to the time picker and in Explore
│   ├── ChangeDetail/        # Detail view, raw delivery, copy as curl
│   └── ChangeFilters/       # Service, environment and free-text filters
└── utils/                   # Tag parsing (kind:, service:), curl builder without secrets

public/app/features/dashboard-scene/serialization/annotations.ts
                             # Built-in "Changes" annotation definition and default

public/app/features/dashboard-scene/                # Toolbar action next to the time picker,
                                                    # new-dashboard default for the Changes query

public/app/features/alerting/unified/               # Rule detail "Changes in the last 6h" panel
                                                    # (read its AGENTS.md first)

packages/grafana-data/, packages/grafana-ui/        # Only if shared types or UI primitives are needed
```

E2E selectors via `@grafana/e2e-selectors` on the new interactive elements (`add-e2e-selectors` skill).

**Structure Decision**: The backend domain logic goes in `pkg/services/changeevents/`, with sub-packages per responsibility. HTTP handlers stay thin in `pkg/api/`, following the repository layering rule. The management API is a classic `/api/change-sources` surface rather than a new App SDK app (research R15). Change markers are annotations written through the existing annotation repository (research R3). Two PR streams: backend PR (feature toggle, migrations, service, routes, provisioning, tests, Wire regeneration) and frontend PR (feature folder, built-in annotation, drawer, detail, alert panel, tests). The frontend PR depends on the backend contracts in `contracts/`, so the contracts are fixed before either stream starts. Open items for the tasks step are listed at the end of research.md.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
| --- | --- | --- |
| New `change_event_detail` table beside annotations | Raw deliveries and enrichment must not be readable by every annotation reader (FR-034). Annotation `Data` is returned to all annotation readers | Storing the raw body in annotation `Data` would expose it to Viewers, which the spec forbids |
| Durable `change_job` table and a background worker | Fan-out to each org (FR-044, SC-009), silence expiry (FR-048) and retries must survive restarts and work with several instances | In-memory queues lose accepted work on restart and cannot be shared across instances |
| `change_deploy_window` table in addition to Alertmanager silences | Extension (FR-049), the 2-hour cap (FR-050) and the "open window" check need Grafana-side state that a silence alone does not carry | Reading state back from silence comments is fragile and cannot express window history |
| Per-source rate limiter in process memory | Keeps the hot path free of database writes (SC-003) | A shared database counter adds a write per delivery and breaks the 150 ms target; per-instance limits are accepted and documented |

## Phase 0 and Phase 1 status

- Phase 0 (research.md): complete. All NEEDS CLARIFICATION items resolved. Four **Open** items are carried to the tasks step (research.md, final section): annotation write path under the migration phase, background service identity, owning squad, and outgoing-proxy setting.
- Phase 1 (data-model.md, contracts/, quickstart.md): complete.
- Constitution Check re-evaluated after design: no new violations. The gate results above still hold.

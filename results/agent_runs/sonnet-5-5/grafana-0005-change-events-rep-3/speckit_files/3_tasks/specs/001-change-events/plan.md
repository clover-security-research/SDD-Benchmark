# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Add an org-scoped "change source" concept, a public per-source ingest endpoint (GitHub, GitLab, Argo CD, Generic), asynchronous processing into org-level annotations tagged `change`, optional commit/PR enrichment with an approved-host allowlist, opt-in "quiet during deploys" alert silences, multi-org fan-out, lifecycle (rotate, disable, delete/restore), provisioning, and frontend surfaces (Changes annotation, drawer, Explore, alert rule panel, management UI). Events are stored as annotations so retention, search and existing readers apply; raw deliveries live in a separate restricted table. See [research.md](./research.md) for decisions.

## Technical Context

**Language/Version**: Go (version in `go.mod`) backend; TypeScript/React (Node per `.nvmrc`) frontend

**Primary Dependencies**: Existing Grafana services: `annotations`, `ngalert/notifier` silences, `secrets`, `accesscontrol`, `featuremgmt`, `serverlock`, `infra/httpclient`, `infra/usagestats`, `provisioning`; Wire DI; `golang.org/x/time/rate`; frontend RTK Query, `@grafana/scenes`, `@grafana/ui`

**Storage**: Grafana SQL DB (SQLite/MySQL/Postgres) via sqlstore migrations: `change_source`, `change_event_delivery`, `change_event_raw`, `change_deploy_window`; events in `annotation` table

**Testing**: `go test` (unit; `TestIntegration*` for SQL/API, `testing/synctest` for time), Jest + React Testing Library, Playwright E2E for the main journey

**Target Platform**: Grafana server (Linux, multi-instance HA capable) and browser UI

**Project Type**: Web application (Go backend + React frontend in the existing monorepo)

**Performance Goals**: 99% of accepted deliveries acked < 150 ms; events visible < 5 s at 50 deliveries/s per instance; disable effective < 1 s

**Constraints**: Public unauthenticated route must not leak source existence; no secret/raw body/upstream body exposure to annotation readers; bounded metric labels; queue durable across restarts; no outbound request on rejected/disabled deliveries

**Scale/Scope**: ≤100 sources/org default; fan-out to ~14 orgs; ≤20 commits enriched per event; 600 deliveries/min/source default

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template with no ratified principles, so there are no constitutional gates to violate. `AGENTS.md` is applied as the governing guidance, and the plan complies:

| Rule | Status |
|---|---|
| Follow existing patterns (Wire DI, service in `pkg/services/<domain>`, thin handlers) | Pass |
| Tests for new functionality; `synctest` over sleeps | Planned (research R16) |
| Separate frontend/backend PRs | Planned: backend phase first, frontend second |
| Metrics per `contribute/backend/instrumentation.md` | Planned (R13), closed label sets, single registration |
| Feature toggle via `featuremgmt` + `make gen-feature-toggles` | Planned (R12) |
| Security: SSRF, injection, secret handling | Addressed (R4, R5, R8, FR-003) |
| Integration test classification (`TestIntegration*`) | Planned |
| Unified storage compatibility | N/A (no changes under `pkg/storage/unified/`) |

**Post-design re-check**: Pass. No complexity violations; design adds no new infrastructure beyond the existing SQL DB.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ingest.md
│   └── management-api.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/changeevents/
├── changeevents.go          # service interface, models, errors
├── service.go               # business logic: sources CRUD, lifecycle, rotation, fan-out authz
├── store.go / sqlstore.go   # SQL persistence (secrets encrypted)
├── ingest/                  # format detection, auth, per-format mappers, rate limiting
├── worker/                  # queue claim/processing background service
├── enrichment/              # GitHub/GitLab clients, host allowlist, SSRF-safe dialer, cache
├── quiet/                   # deploy windows and silence integration
├── metrics.go
└── *_test.go
pkg/api/changeevents.go      # management, timeline and public ingest handlers; routes in api.go
pkg/api/annotations.go       # reserved change tag guard (FR-023)
pkg/services/accesscontrol/  # new actions; ossaccesscontrol fixed roles
pkg/services/featuremgmt/registry.go   # toggle changeEvents (+ generated files)
pkg/services/sqlstore/migrations/change_events_mig.go
pkg/services/provisioning/changeevents/ # file provisioning; wired in provisioning.go
pkg/setting/setting_change_events.go    # [change_events] settings; conf/defaults.ini, conf/sample.ini
pkg/server/wire.go + wire_gen.go        # DI

public/app/features/change-events/
├── api/                     # RTK Query endpoints
├── pages/                   # source list, create/edit, recently deleted
├── components/              # event detail, drawer, tooltip content, raw delivery/curl
└── __tests__ / *.test.tsx
public/app/features/dashboard-scene/     # built-in Changes annotation, drawer entry, default for new dashboards
public/app/features/explore/             # drawer entry
public/app/features/alerting/unified/components/rule-viewer/  # "Changes in the last 6h"
public/app/routes/                       # /org/change-events routes
```

**Structure Decision**: Web application inside the existing Grafana monorepo. Backend in a new `pkg/services/changeevents` package with thin `pkg/api` handlers; frontend as a new feature folder plus small integrations into dashboard-scene, Explore and alerting. Backend and frontend ship as separate PRs.

## Implementation Phases (for /speckit-tasks)

1. **Foundation**: toggle, settings, migrations, permissions/fixed roles, service skeleton, Wire.
2. **Sources + ingest (US1, US5)**: CRUD, secrets, formats, auth, rate limits, queue, worker, annotation writes, spoof guard.
3. **Read paths (US2, US8 backend)**: timeline/detail/raw/curl endpoints.
4. **Enrichment (US4)**, **Quiet windows (US3)**, **Fan-out (US6)**, **Lifecycle (US7)**, **Provisioning + limits (US9)**.
5. **Observability**: metrics, logs, audit, usage stats.
6. **Frontend**: management UI, annotation, drawer, Explore, alert rule panel, detail tools.

## Complexity Tracking

No constitution violations; section intentionally empty.

# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Add an authenticated, signed webhook intake for CI/CD tools (GitHub, GitLab, Argo CD, Generic) that is stored as ordinary org-level annotations tagged `change`, plus management of "change sources" (CRUD, secret rotation, soft-delete/restore, provisioning), asynchronous commit/PR enrichment, optional "quiet during deploys" silences, and read surfaces (Changes annotation, drawer, alert-rule panel). Everything sits behind the `changeEvents` feature toggle.

Technical approach: a new backend service package `pkg/services/changeevents/` (store, intake, worker, enrichment, deploy windows, API) wired through Wire. Events reuse the existing annotation repository (no new event storage). Sources and deploy windows get new SQL tables via sqlstore migrations. Secrets use the existing `secrets.Service` encryption. Silences are created through the ngalert silence store using a dedicated internal service identity. The frontend adds a management UI, a drawer and a built-in annotation query under `public/app/features/changeevents/`.

The spec's security-driven departures from the PRD (per-source accepted formats, a separate Argo CD URL token, deleted sources rejecting deliveries, per-org authorization of Also-post-to, enrichment host allow-list, raw-delivery restriction) are treated as binding requirements.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Grafana Wire DI, sqlstore/xorm, `pkg/services/secrets` (encryption), `pkg/services/annotations`, `pkg/services/ngalert/notifier` silence service/store, accesscontrol (fixed roles + RBAC actions), `pkg/services/provisioning`, `pkg/infra/log`, Prometheus client via `prometheus.Registerer`, `golang.org/x/time/rate`; frontend: RTK Query, `@grafana/scenes`, `@grafana/ui`, Emotion

**Storage**: Grafana SQL DB (SQLite/MySQL/Postgres) — new tables `change_source`, `change_deploy_window`; events as rows of the existing `annotation` table (org-level, `dashboard_uid` empty, tags `change`, `kind:*`, `service:*`, `env:*`, `source:<uid>`) with structured payload in the annotation `data` JSON; enrichment cache in the existing remote-cache/`cachekvstore`-style cache (in-memory + DB fallback is not required)

**Testing**: Go `testing` + `testing/synctest` (no sleeps); `TestIntegration*` for SQL-backed store tests; HTTP handler tests with `httptest`; Jest + React Testing Library for frontend; permission matrix tests for SC-008

**Target Platform**: Grafana server (Linux), browser UI

**Project Type**: web-service (Go backend) + web frontend in the Grafana monorepo

**Performance Goals**: ack p99 < 150 ms; 50 deliveries/s/instance; events visible within 5 s (SC-002)

**Constraints**: 1 MiB body limit enforced before parsing; per-source rate limit (default 600/min) with unauthenticated traffic unable to consume the quota (FR-032); bounded work queue; 10 s enrichment timeout; ≤20 commits enriched per event; no secrets in logs/audit/events; bounded metric label cardinality; annotations API behaviour unchanged (FR-038)

**Scale/Scope**: up to 14 orgs per source fan-out; per-org source cap (configurable); single-instance worker pool plus DB-backed deploy windows so HA instances agree on state

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template and defines no principles, so there are no project-constitution gates to violate. The governing rules are those in `AGENTS.md`, checked here instead:

| Rule | Status |
|---|---|
| Follow existing patterns (Wire DI, service in `pkg/services/<domain>`, logic outside handlers) | Pass — see Structure |
| Tests for new functionality, `synctest` over sleeps | Pass — planned per component |
| Integration test naming (`TestIntegration*` for SQL matrix) | Pass |
| Separate PRs for frontend and backend | Pass — backend lands first; plan keeps the two trees independent |
| Metrics per `contribute/backend/instrumentation.md` (registration, no high-cardinality labels) | Pass — FR-037 label set is bounded |
| Unified storage compatibility (`pkg/storage/unified/`) | Pass — not touched |
| Feature toggle via `make gen-feature-toggles` | Pass — task item |
| Comments only for "why", no links | Pass |

Post-design re-check: no violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ingest-api.md
│   ├── management-api.md
│   └── timeline-api.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/changeevents/
├── changeevents.go          # service interfaces, Wire ProvideService, background service
├── models.go                # Source, Event, DeployWindow, enums, validation
├── store/                   # xorm store for sources + deploy windows (+ store tests)
├── intake/                  # HTTP handler, format detection, per-format auth, mappers, rate limiter
│   ├── github.go gitlab.go argocd.go generic.go
│   └── ratelimit.go         # per-source limiter keyed only after authentication
├── worker/                  # bounded queue, per-org fan-out, annotation writes
├── enrich/                  # code-host clients, host allow-list, SSRF-safe dialer, 24h cache
├── deploywindow/            # silence create/extend/expire, hard cap, expiry sweeper
├── api/                     # management API, timeline API, authorization
├── provisioning/            # file reader + provisioner (server-admin, any org)
├── accesscontrol.go         # actions, scopes, fixed roles (source reader/writer)
├── metrics.go               # bounded-label metrics
└── cleanup.go               # purge deleted sources past retention

pkg/services/sqlstore/migrations/changeevents_mig.go   # tables + indices (+ golden ID test update)
pkg/services/featuremgmt/registry.go                   # `changeEvents` toggle (+ generated files)
pkg/setting/setting_change_events.go                   # [change_events] settings; conf/defaults.ini, conf/sample.ini
pkg/api/api.go, pkg/server/wire.go                     # route registration (unauthenticated ingest route), DI
pkg/services/annotations/                              # tag/`data` conventions only; API behaviour unchanged
conf/provisioning/change_sources/sample.yaml

public/app/features/changeevents/
├── api/                     # RTK Query endpoints
├── pages/                   # Sources list, edit/create wizard, Recently deleted
├── components/              # EventDetail, ChangesDrawer, secret reveal, send-test-event
└── annotations/             # built-in "Changes" annotation query + default-on for new dashboards
public/app/features/alerting/unified/components/rule-viewer/   # "Changes in the last 6h" panel
public/app/features/dashboard-scene/                           # drawer entry next to time picker; Explore toolbar entry
```

**Structure Decision**: Single Grafana monorepo; backend in one new domain package with focused sub-packages so intake, enrichment and silencing are independently testable; frontend in a new `features/changeevents` folder plus two small integration points (rule viewer, dashboard/Explore toolbars). Mirrors how other domains (e.g. `ngalert`, `annotations`) are organised.

## Complexity Tracking

No constitution violations to justify.

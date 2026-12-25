# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Add a `changeEvents`-gated backend service that lets an org define **change sources**, receives CI/CD webhooks (GitHub, GitLab, Argo CD, Generic) on a per-source public endpoint, authenticates them per enabled format, durably queues them, and asynchronously normalises them into org-wide annotations (tagged `change`), optionally enriches commits via an allow-listed SSRF-safe client, and optionally creates/expires Alertmanager silences for deploy windows, across the source's owning org and fan-out orgs. The frontend adds a source-management UI, a built-in "Changes" annotation, a Changes drawer (dashboards + Explore) and an alert-rule "Changes in the last 6h" panel.

Technical approach: a legacy-style Go service (`pkg/services/changeevents`) with SQL tables (xorm migrations), Wire-registered, HTTP routes in `pkg/api`, RBAC actions/fixed roles in `ossaccesscontrol`, secrets through `secrets.Service`, events written via `annotations.Repository`, silences via the ngalert `SilenceService`/`MultiOrgAlertmanager` under an internal service identity. Deliveries are persisted in a DB-backed queue (ack after insert) and drained by a worker, which is what makes disable/delete/restore semantics (FR-035/036) and multi-instance safety tractable. Frontend is Redux Toolkit/RTK Query under `public/app/features/change-events`.

## Technical Context

**Language/Version**: Go (version per `go.mod`), TypeScript/React (Node per `.nvmrc`)

**Primary Dependencies**: Wire DI, xorm/`sqlstore` + migrator, `pkg/services/secrets`, `pkg/services/annotations`, `pkg/services/ngalert/notifier` (silences), `pkg/services/accesscontrol`, `pkg/services/featuremgmt`, `pkg/infra/httpclient`, Prometheus client (`pkg/infra/metrics`), `pkg/services/provisioning`; frontend: RTK Query, `@grafana/ui`, `@grafana/scenes`, `@grafana/data`

**Storage**: Grafana SQL DB (SQLite/MySQL/Postgres). New tables `change_source`, `change_delivery`, `change_deploy_window`; events live in existing `annotation`/`annotation_tag`; enrichment cache in the existing remote cache / short-TTL table (see research R7)

**Testing**: `go test` (unit; `TestIntegration*` for DB-matrix tests, `testing/synctest` for time-based logic); Jest + React Testing Library; Playwright for one E2E path

**Target Platform**: Grafana server (Linux), browser UI

**Project Type**: Web application (Go backend + React frontend in one monorepo; backend and frontend land as separate PRs per AGENTS.md)

**Performance Goals**: ack p99 < 150 ms; write lag < 5 s at 50 deliveries/s/instance; per-source 600/min default

**Constraints**: no outbound request to non-allow-listed hosts; secrets never logged/returned after creation; bounded metric cardinality (no per-source labels); backward-compatible annotation API (hand-built annotations unchanged)

**Scale/Scope**: default 100 sources/org; fan-out to ~14+ orgs per source; ≤20 commits enriched per event; held deliveries for deleted sources bounded (research R5)

All former unknowns are resolved in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no constitutional gates. The binding rules are therefore the repo's `AGENTS.md`, checked as gates:

| Gate (AGENTS.md) | Status |
|---|---|
| Follow existing patterns (Wire, service-in-package, business logic outside handlers) | Pass — service package + thin handlers |
| Tests for new functionality; `synctest` over sleeps | Pass — planned per layer (quickstart) |
| Separate frontend and backend PRs | Pass — phased delivery below |
| Security (XSS, injection, SSRF) | Pass — SSRF-safe dialer, plain-text rendering, constant-time compare |
| Metrics per `contribute/backend/instrumentation.md` | Pass — fixed-label metrics only |
| Feature toggle via `make gen-feature-toggles` | Pass — `changeEvents` |
| Migrations tested on postgres/mysql | Pass — included in tasks |
| Backend test classification (`TestIntegration*`) | Pass |

Post-design re-check: still passing; no complexity violations to track.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── delivery-endpoint.md
│   ├── management-api.md
│   └── timeline-api.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/changeevents/
├── models.go                  # Source, Delivery, DeployWindow, Event DTOs, errors
├── service.go                 # Service interface (CRUD, rotate, restore, purge, timeline)
├── store/                     # sqlstore-backed repositories + integration tests
├── ingest/
│   ├── handler.go             # public endpoint logic: lookup, format detect, auth, rate limit, enqueue
│   ├── detect.go              # FR-008 detection, gated by source's enabled formats
│   ├── auth_{github,gitlab,generic,argocd}.go
│   └── parse_{github,gitlab,argocd,generic}.go   # delivery -> normalised event
├── worker/                    # queue drain, per-source state checks, fan-out, dedup
├── enrich/                    # provider clients, allow-list, SSRF-safe transport, cache
├── quiet/                     # deploy-window manager (silence create/extend/expire)
├── metrics.go
└── accesscontrol.go           # actions, scopes, fixed roles registration

pkg/api/changeevents.go        # management + timeline + ingest route registration
pkg/services/sqlstore/migrations/changeevents_mig.go
pkg/services/provisioning/changeevents/   # file provisioning reader (+ conf/provisioning/ sample)
pkg/services/featuremgmt/registry.go      # changeEvents toggle (+ generated files)
pkg/setting/setting_change_events.go      # [change_events] section; conf/defaults.ini, conf/sample.ini
pkg/server/wire.go (+ wire_gen.go)
docs/sources/...                          # admin docs (per docs/AGENTS.md)

public/app/features/change-events/
├── api/ (RTK Query), state/, types.ts
├── pages/ (SourceList, SourceForm, SourceDetail, RecentlyDeleted)
├── components/ (ChangesDrawer, ChangeEventDetail, ChangeMarkerTooltip, RuleChangesPanel)
└── annotations/ (built-in Changes annotation query + default-on wiring)
public/app/features/alerting/unified/components/rule-viewer/   # embed RuleChangesPanel
public/app/features/dashboard-scene/                           # built-in annotation, drawer entry
public/app/features/explore/                                   # drawer entry, `change` tag query
public/app/routes/routes.tsx                                   # /admin/change-sources routes
```

**Structure Decision**: Backend-first legacy service under `pkg/services/changeevents` with routes in `pkg/api`, matching how annotations, short URLs and alert silences are built today; frontend as a self-contained feature directory. No new app-platform (`apps/`) app: the feature needs sqlstore, cross-org silence writes and an unauthenticated route, all of which are established in the legacy stack, and the spec asks for a classic HTTP API. See research R1.

## Delivery Phasing (separate PRs)

1. Backend A: toggle, settings, migrations, models, RBAC, secrets, source CRUD/rotate/lifecycle API, audit.
2. Backend B: ingest endpoint, auth, parsers, queue + worker, annotations, dedup, limits, metrics.
3. Backend C: enrichment, quiet-during-deploys, fan-out, provisioning.
4. Frontend: management UI, annotation, drawer, alert-rule panel, Explore.

## Complexity Tracking

No constitution violations; nothing to justify.

# Implementation Plan: Change Events — Deploy and Change Markers from CI/CD Tools

**Branch**: `001-change-events` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

CI/CD tools (GitHub, GitLab, Argo CD, any CI) post webhooks to a per-source, unauthenticated ingest URL. Grafana
detects the format, authenticates every format with the source's secret, normalises the delivery into a change
event, and stores it as one org-wide annotation per target org (owner org plus accepted Also-post-to orgs), so
existing annotation APIs, retention and permissions apply. A durable SQL job queue does the slow work after a fast
`202`: deploy windows (Grafana Alertmanager silences through `MultiOrgAlertmanager`) and commit/PR enrichment
against an explicit per-source host allow-list with SSRF-safe HTTP. Sources are managed through a REST API,
the UI under Administration → Change events, and file provisioning. The frontend adds a **Changes** annotation
query type, a **Changes drawer** in dashboards and Explore, and a "Changes in the last 6h" panel on alert rules.
Everything is behind the `changeEvents` feature toggle. Technical decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (backend, `go.mod`); TypeScript 6 + React 19 (frontend, `package.json`)

**Primary Dependencies**: Grafana backend services — `annotations.Repository`, `ngalert/notifier.MultiOrgAlertmanager`
(silences), `secrets.Service`, `accesscontrol` (fixed roles, `AuthorizeInOrg`), `infra/httpclient` provider,
`infra/serverlock`, `featuremgmt`, `provisioning`, Wire DI; `golang.org/x/time/rate`, `golang.org/x/sync/singleflight`
(both already in `go.mod`). Frontend — `@grafana/ui`, `@grafana/runtime`, `@grafana/scenes`, RTK Query, Emotion (`useStyles2`), `@grafana/i18n`.

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL) via xorm/`sqlstore` migrations; events in the existing
`annotation` table (or the annotation app when enabled) through `annotations.Repository`. New tables listed in
[data-model.md](./data-model.md).

**Testing**: `go test` with `testing/synctest` for time logic, `TestIntegration*` for SQL across DB backends,
API tests in `pkg/tests/api/changeevents/`; Jest + React Testing Library; Playwright e2e.

**Target Platform**: Grafana server (Linux/macOS/Windows), single instance and HA; OSS and Enterprise builds (`oss` default tag).

**Project Type**: Web application inside the Grafana monorepo (Go backend service + React frontend feature).

**Performance Goals**: p99 ingest acknowledgement < 150 ms; events visible on dashboards < 5 s at 50 deliveries/s per instance (SC-002).

**Constraints**: 1 MB body limit; 600 deliveries/min/source (per replica); 100 sources/org; 10 s enrichment timeout;
max 20 commits/links per event; enrichment results ≤ 2 KB error bodies; no secrets in logs, metrics, responses (except create/rotate) or curl.

**Scale/Scope**: Up to 100 sources/org, fan-out to ≥ 14 orgs per source (SC-007), 9 user stories, 54 functional
requirements; ~6 new Go packages, 8 SQL tables, ~20 REST routes, 1 provisioning type, 4 frontend surfaces.

No NEEDS CLARIFICATION items remain; all were resolved in [research.md](./research.md) (R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so the gates below come from the repository's
binding guidance in `AGENTS.md` (and the scoped `AGENTS.md` files it references) and `contribute/backend/instrumentation.md`.

| Gate (source) | Pre-research | Post-design | Evidence |
|---------------|--------------|-------------|----------|
| Follow existing patterns (`AGENTS.md` Principles) | PASS | PASS | Service in `pkg/services/changeevents/` with Wire, xorm migrations, `routing.RouteRegister`, `DeclareFixedRoles`, provisioning loader like datasources, RTK Query + `useStyles2` (R1, R15) |
| Tests for new functionality; `testing/synctest` instead of sleeps; frontend testing skill | PASS | PASS | R16; time windows (5 min, 24 h, 6 h) tested with `synctest` |
| Keep changes focused / no over-engineering | PASS | PASS | No new app/unified-storage resource; reuse annotations and Alertmanager; fixed worker pool, no new queue infra |
| Separate frontend and backend PRs | PASS | PASS | R17: backend PRs first, frontend PRs against the contracts |
| Security: XSS, injection | PASS | PASS | Text-only rendering, http(s) links only (FR-021); parameterised xorm queries; no shell exec; curl built with placeholders and single-quoted heredoc |
| Feature toggles via `featuremgmt` + `make gen-feature-toggles` | PASS | PASS | R11 |
| Wire DI regenerated (`make gen-go`) | PASS | PASS | New `ProvideService` in `pkg/server/wire.go` |
| DB migrations in `pkg/services/sqlstore/migrations/`, tested on all DBs | PASS | PASS | `changeevents_mig.go`; `TestIntegration*` store tests |
| Backend test classification (`TestIntegration*` only for SQL matrix) | PASS | PASS | R16 |
| Metrics conventions (`instrumentation.md`): full names, `promauto.With(reg)`, bounded labels, no prefix wrapping | PASS | PASS | R14: 4 metrics, labels `format`, `result`, `provider`, `status_class` only |
| Logging: no secrets, sanitised input | PASS | PASS | R14, FR-052 |
| Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | N/A | N/A | No changes in `pkg/storage/unified/`; annotation app is used only through `annotations.Repository` |
| Alerting frontend patterns (`public/app/features/alerting/unified/AGENTS.md`) | PASS | PASS | Rule-viewer panel follows that guide (R15) |
| Comments only for "why", no links in comments | PASS | PASS | Implementation rule; noted for tasks |
| Human review gate before `git push` | PASS | PASS | Plan step only; no push |

Result: **all gates pass**, no violations to justify (Complexity Tracking empty).

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ingest-api.md
│   ├── change-sources-api.md
│   └── provisioning.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/changeevents/
├── changeevents.go            # Service interface, ProvideService (Wire), toggle gate, Run() for workers/cleanup
├── models.go                  # Source, Link, Event, Window, Job types, errutil errors
├── accesscontrol.go           # actions, scopes, DeclareFixedRoles (fixed:changesources:reader|writer)
├── settings.go                # reads cfg.ChangeEvents
├── metrics.go                 # promauto.With(reg) collectors (R14)
├── store/                     # xorm store: sources, links, events, deliveries, dedupe, windows, cache, jobs
│   └── store_test.go          # TestIntegrationStore*
├── ingest/                    # handler, format detection, per-format auth + parsers, label merge, limits
│   ├── github.go gitlab.go argocd.go generic.go detect.go auth.go normalize.go ratelimit.go
│   └── testdata/{github,gitlab,argocd,generic}/*.json
├── recorder/                  # transaction: change_event + delivery + dedupe + annotations + job
├── worker/                    # job claiming, pool, backoff, lag metric, purge/cleanup loop (serverlock)
├── deploywindow/              # silence create/extend/expire, 6h cap, AlertmanagerSilencer interface
├── enrich/                    # SSRF-safe client, host allow-list, github.go, gitlab.go, cache, singleflight
├── api/                       # REST handlers for /api/change-sources and /api/change-events
└── secrets.go                 # generate, encrypt, verify current/previous secret

pkg/services/sqlstore/migrations/changeevents_mig.go      # + registration in migrations.go
pkg/services/provisioning/changesources/                  # file reader + provisioner (contracts/provisioning.md)
pkg/services/provisioning/provisioning.go                 # call ProvisionChangeSources when toggle on
pkg/services/featuremgmt/registry.go                      # changeEvents toggle (+ generated files)
pkg/services/navtree/navtreeimpl/admin.go                 # Administration → Change events entry
pkg/setting/setting_change_events.go                      # [change_events] section
pkg/server/wire.go                                        # register service; make gen-go
pkg/registry/backgroundsvcs/background_services.go        # register worker as background service
pkg/tests/api/changeevents/                               # end-to-end HTTP tests incl. SC-003 security table
conf/defaults.ini, conf/sample.ini                        # [change_events]
conf/provisioning/changesources/sample.yaml               # commented example

public/app/features/change-events/
├── api/changeEventsApi.ts           # RTK Query endpoints (contracts/change-sources-api.md)
├── pages/ChangeSourcesListPage.tsx  # list + Recently deleted + Inbound links tabs
├── pages/ChangeSourceEditPage.tsx   # create/edit form, secret reveal once, setup instructions, Send test event
├── components/SetupInstructions.tsx # per tool (GitHub, GitLab, Argo CD secret-store, Generic signing)
├── components/ChangesDrawer.tsx     # timeline + free-text filter (dashboards and Explore)
├── components/ChangeEventDetail.tsx # detail, enrichment/error, raw delivery + Copy as curl (gated)
├── components/RuleChangesPanel.tsx  # "Changes in the last 6h"
└── **/*.test.tsx
public/app/plugins/datasource/grafana/        # new annotation query type `changes`
public/app/features/dashboard-scene/          # toolbar button, default Changes annotation, coverage layer
public/app/features/explore/                  # drawer button in Explore toolbar
public/app/features/alerting/unified/components/rule-viewer/   # mounts RuleChangesPanel
public/app/routes/routes.tsx                  # /admin/change-events routes
packages/grafana-e2e-selectors/               # selectors for new UI
e2e-playwright/change-events/                 # Playwright spec
docs/sources/...                              # setup docs (separate docs task, docs/AGENTS.md style)
```

**Structure Decision**: Grafana monorepo web-application layout: one backend domain service under
`pkg/services/changeevents/` with focused sub-packages, wired by Wire and registered as a background service;
a provisioning sub-package next to the existing provisioners; and a frontend feature folder
`public/app/features/change-events/` plus small integration points in dashboard-scene, Explore, the Grafana
datasource and the alerting rule viewer. Backend and frontend ship as separate PRs.

## Phase 0: Research (complete)

See [research.md](./research.md). Key decisions:

| # | Decision |
|---|----------|
| R1 | Legacy REST + SQL service, not an App SDK resource (unauthenticated ingest, transactional state) |
| R2 | One `change_event` + one org-wide annotation per target org; raw body only in owner org |
| R3/R4 | `POST /api/change-events/ingest/{ingestId}`; fixed check order; every format needs a credential |
| R6 | Synchronous record + durable SQL job queue with leases for HA; 202 with event ID |
| R7 | Silences via `MultiOrgAlertmanager`, window table with optimistic locking, 6 h cap, service-identity per org |
| R8 | Origin allow-list, dial-time IP blocking, no cross-host redirects, per-source 24 h cache |
| R9 | `secrets.Service` encryption; secret shown only on create/rotate |
| R10 | `changesources:read/write`, fixed roles, cross-org check via `AuthorizeInOrg` mechanism |
| R11 | `changeEvents` toggle (public preview), `[change_events]` settings, per-replica rate limit |
| R13 | File provisioning with required secret; pre-accepted links |

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md) — 8 tables, payload JSON, state machines for sources, links and deploy windows.
- [contracts/ingest-api.md](./contracts/ingest-api.md) — detection, credentials, responses, Generic body, Argo CD template.
- [contracts/change-sources-api.md](./contracts/change-sources-api.md) — management, inbound links, events read, raw delivery, RBAC.
- [contracts/provisioning.md](./contracts/provisioning.md) — provisioning file format.
- [quickstart.md](./quickstart.md) — automated checks and 10 manual validation scenarios.

### Delivery order (input for `/speckit-tasks`)

1. **Foundation (blocks all)**: toggle, settings, migrations, models, store, secrets, RBAC roles, Wire.
2. **US1 (P1)**: ingest pipeline (detect, auth, parse, normalise, record), management API create/read/test, metrics/logging. *MVP backend.*
3. **US2 (P1)**: events read API, coverage endpoint; frontend admin pages, annotation type, drawer, Explore, rule panel. *MVP.*
4. **US5 (P2)**: disable/enable/delete/restore/rotate, purge loop.
5. **US4 (P2)**: worker + deploy windows.
6. **US3 (P2)**: enrichment.
7. **US6 (P3)**: multi-format sources + Argo CD setup.
8. **US8 (P3)**: raw delivery + Copy as curl.
9. **US7 (P3)**: Also post to links + inbound acceptance.
10. **US9 (P3)**: provisioning; Terraform-ready API docs.

### Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Annotation write latency with 14+ target orgs breaks 150 ms p99 | `SaveMany` in one transaction; if the annotation app path is slower, owner-org write is synchronous and other orgs go through a `fanout` job (event ID still returned) |
| Per-replica rate limit is looser in HA | Documented; revisit with a shared limiter at GA if needed |
| HTTP proxy bypasses dial-time IP checks | Host allow-list still applies; documented that internal-address blocking relies on the proxy then |
| Tag length limit (500) with many labels | Priority ordering of tags (R2); full labels kept in `data` |
| Silence comment cannot hold a separate link | Event URL appended to the comment (R7) |

### Post-design Constitution re-check

Re-evaluated after writing the data model and contracts: no new packages outside existing conventions, no new
infrastructure, metrics and logging follow `instrumentation.md`, security requirements are reflected in the
contracts (check order, placeholders in curl, text-only rendering, allow-lists). **All gates still pass.**

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.

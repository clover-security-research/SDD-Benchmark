# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

CI/CD tools post deliveries to a per-source ingest address. Grafana authenticates each delivery by the rule for its format, turns it into a change event, shows it on dashboards, in Explore and next to alert rules, optionally adds commit and pull request context, and optionally silences alerts for the deploying service while a deploy runs.

Technical approach:

- A new backend service `pkg/services/changeevents/` owns sources, ingest, processing, enrichment and deploy windows. It follows the existing legacy-service pattern (Wire, `RouteRegister`, SQL migrations).
- Ingest does limit → read → recognise → authenticate → state check → map → validate, then stores one `change_delivery` row and answers `202`. Workers write the events afterwards and re-check the source at write time.
- Each event is a row in `change_event` (the authoritative record, read by every Change Events surface) plus an organization-level annotation tagged `change` (the marker for the existing annotations query). The raw delivery body is kept apart from both and served only to readers of the source.
- Enrichment contacts only hosts listed on the source, through an HTTP client that checks the address it actually connects to.
- Deploy windows are silences created through ngalert's silence service by an identity that can do nothing else.
- The frontend adds an admin area, a `changes` annotation type on the built-in Grafana data source, a Changes drawer on dashboards and in Explore, a panel on the alert rule page and an event link on the Silences page.
- Everything sits behind the `changeEvents` feature toggle.

Decisions and their alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, per `go.mod`); TypeScript with React (frontend), Node v26.13.0 (per `.nvmrc`)

**Primary Dependencies**: Backend: Wire DI, `pkg/api/routing`, `pkg/infra/db` (xorm), `pkg/services/accesscontrol`, `pkg/services/secrets`, `pkg/services/annotations`, `pkg/services/ngalert` (silence service), `pkg/services/authn`, `pkg/infra/remotecache`, `pkg/infra/serverlock`, `golang.org/x/time/rate`, `golang.org/x/sync/singleflight`, Prometheus client. Frontend: `@grafana/ui`, `@grafana/data`, `@grafana/runtime`, `@grafana/scenes`, `@grafana/i18n`, Redux Toolkit / RTK Query, Emotion. No new third-party dependency.

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL) through new tables `change_source`, `change_source_host`, `change_source_target`, `change_source_link`, `change_delivery`, `change_event`, `change_deploy_window`; the existing annotation storage for markers; `remotecache` for enrichment results; the per-organization Alertmanager for silences. See [data-model.md](./data-model.md).

**Testing**: `go test` with `testing/synctest` for time-based behaviour, `TestIntegration*` for SQL store tests on the database matrix, `httptest` for provider stubs; Jest and React Testing Library for the frontend (per the `frontend-testing-strategy` skill); one Playwright journey.

**Target Platform**: Grafana server on Linux, macOS and Windows; single instance and HA; modern browsers.

**Project Type**: Web application inside the Grafana monorepo: Go backend service plus React frontend feature.

**Performance Goals**: 99% of accepted deliveries acknowledged in under 150 ms and visible within 5 seconds at 50 deliveries per second on one instance (SC-002); one provider fetch per commit per source in 24 hours (SC-009).

**Constraints**: Nothing stored or acted on before authentication; rate and size limits applied before authentication work; enrichment requests time out after 10 seconds with bounded responses and no cross-host redirects; secrets encrypted at rest and shown once; existing annotations and their API unchanged when the toggle is off; metrics labels bounded; frontend and backend in separate pull requests; no push without human approval.

**Scale/Scope**: Default 100 sources per organization, 600 deliveries per minute per source, 1 MiB bodies, up to 50 target organizations per source. Roughly 65 functional requirements across eight user stories; about ten backend sub-packages, seven tables, four small changes to existing backend code, one new frontend feature folder and five frontend integration points.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains placeholder principle names and no ratified rules. There are therefore no constitution gates to evaluate, and no violations. That file was left as it is; ratifying a constitution belongs to `/speckit-constitution`.

So the plan is still held to something, the project rules in `AGENTS.md` were used as working gates:

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Follow existing patterns in the surrounding code | Pass: legacy service pattern as in `pkg/services/correlations`; provisioning as for data sources; RTK Query and function components on the frontend | Pass |
| Business logic in `pkg/services/<domain>/`, not in API handlers | Pass | Pass: handlers only bind, authorise and call the service |
| Tests for new functionality; `testing/synctest` over sleeps; `TestIntegration*` for the SQL matrix | Pass (planned) | Pass: see research R23 and the quickstart |
| Keep changes focused, avoid over-engineering | Pass with one justified item (two records per event) | Pass: see Complexity Tracking |
| Separate pull requests for frontend and backend | Pass | Pass: slicing in research R24 |
| Security: prevent XSS, SQL injection, command injection | Pass | Pass: plain-text rendering and escaped marker text (R20); parameterised SQL and the dialect's `LIKE` helper for free text; no shell use. Also SSRF (R11), authentication downgrade (R7), cross-organization writes (R13), secret disclosure (R8, R10) |
| Metrics follow `contribute/backend/instrumentation.md` | Pass (planned) | Pass: four metrics with enumerated label values (R22) |
| Wire and feature-toggle code generation | Pass (planned) | Pass: `make gen-go`, `make gen-feature-toggles` are part of the work |
| Comments explain why only; no links in code comments | Pass | Pass |
| Human approval before `git push` | Pass | Pass: this step changes only files under `specs/` and pushes nothing |

Result: no gate failures, no unresolved clarifications.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ingest-api.md        # CI/CD tools → Grafana
│   ├── sources-api.md       # Source management
│   ├── timeline-api.md      # Reading events
│   └── configuration.md     # Toggles, settings, provisioning, metrics
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/changeevents/                 # NEW domain service
├── changeevents.go                        # Service interfaces, errors (errutil)
├── models.go                              # Source, Delivery, Event, DeployWindow, DTOs, limits
├── accesscontrol.go                       # Actions, scopes, fixed roles, evaluators
├── api/                                   # HTTP handlers and route registration
│   ├── api.go                             #   toggle-gated registration
│   ├── sources.go                         #   source management, target orgs, incoming sources
│   ├── timeline.go                        #   timeline, event detail, raw, curl, links, deploy-window lookup
│   └── ingest.go                          #   the two unauthenticated ingest routes
├── ingest/                                # Synchronous part of a delivery
│   ├── pipeline.go                        #   ordered steps, shared by HTTP ingest and "Send test event"
│   ├── ratelimit.go                       #   per-source and per-IP token buckets
│   ├── recognise.go                       #   format recognition
│   ├── auth.go                            #   per-format authentication, constant-time compares
│   ├── validate.go                        #   field limits, label merge
│   └── formats/                           #   github.go, gitlab.go, argocd.go, generic.go (mapping)
├── processor/                             # Workers: claim, gate, write events, markers, fan-out
├── enrich/                                # Allowed-host matching, guarded HTTP client, github.go, gitlab.go, cache
├── deploywindow/                          # Window state machine, silence client interface, reconciler
├── store/                                 # xorm queries for all change_* tables
├── jobs/                                  # Retention, purge of deleted sources, secret-expiry sweep
├── metrics.go                             # Prometheus collectors
├── service/                               # ProvideService wiring, background service Run
└── changeeventstest/                      # Fakes for other packages' tests

pkg/services/provisioning/changesources/   # NEW file provisioner (config reader, types, provisioner)
pkg/services/sqlstore/migrations/changeevents_mig.go   # NEW tables
pkg/setting/setting_change_events.go       # NEW [change_events] section
conf/defaults.ini, conf/sample.ini         # new section
conf/provisioning/change-sources/sample.yaml

# Existing backend files that change
pkg/services/featuremgmt/registry.go       # changeEvents, changeEventsExploreGraph (+ generated files)
pkg/server/wire.go                         # providers (+ generated wire_gen.go via make gen-go)
pkg/registry/backgroundsvcs/background_services.go      # register the background service
pkg/services/provisioning/provisioning.go  # call the change-sources provisioner
pkg/services/navtree/navtreeimpl/admin.go  # Administration → Change events
pkg/services/annotations/                  # reserved-tag helper
pkg/api/annotations.go                     # reject reserved tags; refuse edits of markers
pkg/registry/apps/annotation/k8s_adapter.go             # same rule on the new annotation API
pkg/api/http_server.go, pkg/services/annotations/annotationsapi/   # share the migration-aware repository
pkg/services/publicdashboards/internal/service/query.go # never return change markers
pkg/services/ngalert/ngalert.go            # expose the silence service to the adapter
pkg/middleware/loggermw/logger.go          # redact the Argo CD address secret (and the tracing middleware)

public/app/features/change-events/         # NEW frontend feature
├── api/changeEventsApi.ts                 # RTK Query slice
├── types.ts
├── admin/                                 # Sources list (Sources, Incoming, Recently deleted), source form,
│                                          #   secret-once dialog, tool setup instructions, rotate dialog
├── components/                            # ChangesDrawer, ChangesDrawerButton, EventList, EventDetail,
│                                          #   RawDeliveryModal, CopyAsCurlButton, EnrichmentSummary
├── annotation/                            # Tooltip text builder, default-on and linked-dashboard logic
└── utils/                                 # Plain-text and link-scheme helpers

# Existing frontend files that change
public/app/routes/routes.tsx                                    # toggle-gated admin and event routes
public/app/plugins/datasource/grafana/{types.ts,datasource.ts,components/AnnotationQueryEditor.tsx}
public/app/features/dashboard-scene/scene/DashboardControls.tsx # drawer button next to the time picker
public/app/features/dashboard-scene/                            # default Changes annotation on first save; linked dashboards
public/app/features/explore/ExploreToolbar.tsx                  # drawer button
public/app/features/alerting/unified/components/rule-viewer/    # "Changes in the last 6h" panel
public/app/features/alerting/unified/components/silences/      # link from a silence to its event
public/locales/en-US/grafana.json                               # via make i18n-extract

docs/sources/                              # Feature, API and configuration docs (docs/AGENTS.md applies)
```

**Structure Decision**: The feature is built inside the existing monorepo layout. All new backend logic is one domain service under `pkg/services/changeevents/` with sub-packages by responsibility, plus a file provisioner beside the existing ones. All new frontend code is one feature folder under `public/app/features/change-events/`. Existing code is touched only at the integration points listed above; each of those changes is small and is inactive while the `changeEvents` toggle is off. No new Go module, pnpm workspace, plugin or App SDK app is added.

## Design Overview

### Delivery path

```text
CI/CD tool
   │  POST /api/change-events/ingest/{uid}[/argocd/{secret}]
   ▼
ingest.Pipeline (in the request)
   rate limit → body limit → recognise → authenticate → state → replay → map → validate
   │  INSERT change_delivery (pending)            ──▶ 202 {eventId}
   ▼
processor workers (background, any instance)
   claim row
   TX: lock source, check active + targets, INSERT change_event per organization, mark processed
   per organization: write marker annotation (restricted identity)
   per organization: deploy window open / extend / end
   enrichment (allowed hosts only) → UPDATE change_event.enrichment
```

Details: [contracts/ingest-api.md](./contracts/ingest-api.md), research R5 to R9.

### Requirement coverage

| Requirements | Where it is designed |
|---|---|
| FR-001 to FR-008, FR-056 to FR-060 (sources, lifecycle, permissions) | [contracts/sources-api.md](./contracts/sources-api.md); data model `change_source*`; research R10, R14, R15, R17 |
| FR-009 to FR-019 (receiving deliveries) | [contracts/ingest-api.md](./contracts/ingest-api.md); research R5 to R9, R16 |
| FR-020 to FR-026 (events and labels) | data model `change_delivery`, `change_event`, marker annotation; research R2 to R4, R25 |
| FR-027 to FR-034 (reading changes) | [contracts/timeline-api.md](./contracts/timeline-api.md); research R19 to R21 |
| FR-035 to FR-042 (enrichment) | data model `change_source_host`, `enrichment`; research R11 |
| FR-043 to FR-048 (Quiet during deploys) | data model `change_deploy_window`; research R12 |
| FR-049 to FR-055 (Also post to) | data model `change_source_target`; research R12, R13 |
| FR-061 to FR-066 (configuration, observability, compatibility) | [contracts/configuration.md](./contracts/configuration.md); research R4, R16, R22 |
| Provisioning (FR-002, FR-060) | [contracts/configuration.md](./contracts/configuration.md); research R18 |

### Security controls that must each have a negative test

| Risk | Control | Success criterion |
|---|---|---|
| Unauthenticated or replayed delivery has an effect | Nothing is stored before authentication; unique replay key | SC-003 |
| Format chosen to dodge signature checks | Route-based Argo CD recognition; only enabled formats; fixed order | SC-003 |
| Disabled or deleted source keeps writing | Uncached state check at ingest; transactional gate at write; pending deliveries discarded | SC-004 |
| Server-side request forgery or token leak through commit references | Per-source allowed hosts; URL built from the entry; connect-time address check; no cross-host redirects | SC-005 |
| Writing into an organization without consent there | Per-organization permission check on add; stored grant; restricted writer identity | SC-006 |
| Secrets, Argo CD address or raw deliveries reach other readers | No secret fields in read DTOs; raw and curl routes bound to the owning organization and source permissions; log redaction | SC-007 |
| A delivery silences everything, or forever | `service` matcher and deployment identifier required; 2-hour window; 8-hour cumulative limit; windows end with the source | SC-008 |
| Forged change events | Reserved tags; surfaces read `change_event` only | FR-025 |
| Script or markup in delivery text | Text nodes only; escaped marker text; `http`/`https` links only | FR-034 |

### Items needing confirmation from other squads during implementation

These do not block planning; each has a decision recorded in research.

1. Dashboards squad: sharing the migration-aware annotation repository (R3) and the reserved-tag rule in both annotation APIs (R4).
2. Alerting squad: exposing the silence service, the event link on the Silences page and the rule-page panel (R12, R19).
3. Backend platform: redacting the Argo CD address secret in the request log and traces (R8).
4. Product and engineering leads: the twelve spec deviations from the PRD (spec, Assumptions), and three decisions added here: no HTTP proxy for enrichment (R11), silence permission also required in the owning organization (R12), label precedence for derived labels (R25).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no constitution violations. One design choice goes against "keep it simple" and is recorded here for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two records per event (a `change_event` row and a marker annotation) | FR-024 and FR-030 require annotation storage and tag search; FR-025, FR-026 and FR-040 require content that ordinary annotation readers and writers must not see or forge | Annotation only: raw bodies and provider messages would reach every annotation reader, and anyone who can create annotations could forge a change event |
| Database-backed delivery queue | FR-015 and FR-018 need accepted deliveries to survive restarts, be processed by any HA instance and be discardable when a source is turned off | In-memory queue: loses accepted deliveries on restart and cannot be drained across instances |

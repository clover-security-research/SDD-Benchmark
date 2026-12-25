# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

CI/CD tools post deliveries to a per-source ingest URL. Grafana authenticates each delivery, normalises it into a change event, shows it on dashboards, in Explore and beside alert rules, optionally enriches it with commit and pull-request details, and can silence alerts while a deploy is in progress.

Technical approach:

- A new backend service, `pkg/services/changeevents`, owns sources, ingest, the worker, enrichment, deploy windows and the HTTP APIs. It follows the pattern of `pkg/services/correlations`.
- The ingest handler authenticates first, then normalises, then inserts one row into `change_event`, which is both the record and the durable queue, and answers `202`. A background worker under a server lock writes one organization annotation per target organization, manages silences through the multi-org Alertmanager, and schedules enrichment.
- Annotations are the copy that existing surfaces read (FR-024, FR-030). Provenance, raw bodies and filter columns live in the feature's own tables, because annotation content is readable and editable by people who must not see or forge those.
- The frontend adds `public/app/features/change-events` (admin pages, drawer, event detail), a `changes` query type in the built-in Grafana data source, and small integration points in the dashboard controls, Explore toolbar, alert rule viewer and silences table.
- Everything is behind the `changeEvents` toggle. Backend and frontend ship as separate pull requests.

Decisions and their reasons are in [research.md](./research.md). Six of them go slightly beyond the spec's wording and are listed under "Decisions for review" below.

## Technical Context

**Language/Version**: Go 1.27.4 (backend); TypeScript 6 with React 19 (frontend); Node 26.13

**Primary Dependencies**: Backend: Wire DI, `routing.RouteRegister`, `accesscontrol`, `annotations.Repository`, `ngalert/notifier.MultiOrgAlertmanager`, `secrets.Service`, `serverlock`, `remotecache`, `featuremgmt`, `golang.org/x/time/rate`, Prometheus client. Frontend: Redux Toolkit / RTK Query, `@grafana/ui`, `@grafana/runtime`, `@grafana/scenes`, `@grafana/i18n`. No new third-party dependency.

**Storage**: Grafana SQL database (SQLite, MySQL, PostgreSQL) through `db.DB`; seven new tables created by migrations; existing `annotation` table through the annotations service; `remotecache` for the enrichment cache

**Testing**: `go test` with `testing/synctest` for time-based logic; `TestIntegration*` store tests on the SQL matrix; Jest 29 and React Testing Library; one Playwright journey

**Target Platform**: Grafana server on Linux, single instance or HA; evergreen browsers

**Project Type**: Web application (Go backend and React frontend in one monorepo)

**Performance Goals**: 50 deliveries per second sustained per instance; 99% acknowledged within 150 ms (SC-003); 95% visible on dashboards within 5 seconds (SC-002); silences expire within 10 seconds of the closing event (SC-006)

**Constraints**: Nothing stored or acted on before authentication; acknowledgement before writing; no in-process cache of sources or secrets (SC-005); enrichment requests time out after 10 seconds and never delay writing; bodies up to 1 MB; no secret in logs, traces, metrics, events or errors; metric labels from fixed sets only; existing annotations API unchanged

**Scale/Scope**: Up to 100 sources per organization by default; fan-out to tens of organizations per source; about 20 backend files plus tests, about 30 frontend files plus tests, 12 small integration edits in existing code, user and API documentation

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no principles. The gates below come from the repository's `AGENTS.md`, which is the binding guidance for this checkout.

| Gate (source: AGENTS.md) | Before research | After design |
|---|---|---|
| Follow existing patterns in surrounding code | Pass: legacy service pattern as in `correlations`; RTK Query; scenes | Pass |
| Tests for new functionality; `testing/synctest` instead of sleeps; frontend tests per `frontend-testing-strategy` | Pass: planned in research §31 and quickstart | Pass |
| Keep changes focused | Pass: one new backend package, one new frontend feature folder, minimal edits elsewhere | Pass, see Complexity Tracking for the one shared-code edit |
| Separate PRs for frontend and backend | Pass: delivery split below | Pass |
| Security: prevent XSS, SQL injection, command injection | Pass: research §13, §14, §16, §17 | Pass: contracts state text-only rendering, parameterised filters, tested shell quoting, host-restricted enrichment |
| Business logic in `pkg/services/<domain>`, not API handlers | Pass | Pass |
| Wire changes need `make gen-go`; toggles need `make gen-feature-toggles` | Pass: listed in quickstart | Pass |
| Metrics follow `contribute/backend/instrumentation.md` | Pass: fixed label sets | Pass: contracts/provisioning.md |
| `TestIntegration*` for tests that need the SQL matrix | Pass | Pass |
| Comments only for non-obvious "why"; no links in comments | Pass (implementation rule) | Pass |
| No `git push` without human approval | Pass: this step pushes nothing | Pass |
| Work under `docs/` and `public/app/features/alerting/unified/` follows their own AGENTS.md | Pass: noted for those tasks | Pass |

No gate fails. No unresolved `NEEDS CLARIFICATION`.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md              # This file
├── research.md          # Phase 0: decisions and reasons
├── data-model.md        # Phase 1: tables, states, limits
├── quickstart.md        # Phase 1: how to run and validate
├── contracts/
│   ├── ingest-api.md            # Ingest URLs, authentication, mappings
│   ├── change-sources-api.md    # Source management API
│   ├── change-events-api.md     # Timeline, detail, raw delivery
│   └── provisioning.md          # Provisioning files, configuration, permissions, metrics
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/changeevents/                  # NEW backend service
├── models.go                # Source, Event, DeployWindow, DTOs, errors, limits
├── service.go               # ProvideService, source lifecycle, authorisation rules, background Run
├── store.go                 # SQL access for all feature tables
├── accesscontrol.go         # Actions, fixed roles, evaluators
├── api.go                   # Route registration and handlers (management, read)
├── ingest.go                # Ingest handler and pipeline
├── auth.go                  # Per-format signature and token verification
├── formats/                 # github.go, gitlab.go, argocd.go, generic.go, detect.go
├── ratelimit.go             # Per-source and per-caller limiters
├── worker.go                # Pending events → annotations, windows, enrichment scheduling
├── windows.go               # Deploy-window rules and silence calls
├── enrichment/              # client.go (restricted HTTP client), github.go, gitlab.go, cache.go
├── curl.go                  # Copy as curl builder
├── cleanup.go               # Sweeper: windows, purge, orphan targets, links
├── metrics.go
└── *_test.go, changeeventstest/ (fakes)

pkg/services/provisioning/changesources/    # NEW provisioning loader (config_reader.go, types.go, changesources.go)
pkg/services/sqlstore/migrations/change_events_mig.go   # NEW
pkg/setting/setting_change_events.go                    # NEW

# Edits to existing backend files
pkg/services/sqlstore/migrations/migrations.go          # register migrations
pkg/services/featuremgmt/registry.go                    # changeEvents toggle (+ generated files)
pkg/services/provisioning/provisioning.go               # call the new loader
pkg/services/navtree/navtreeimpl/admin.go               # Administration → Change events
pkg/server/wire_core.go                                 # provide the service (+ make gen-go)
pkg/registry/backgroundsvcs/background_services.go      # register the worker
pkg/middleware/loggermw/logger.go                       # mask Argo CD token segment
pkg/middleware/request_tracing.go                       # mask Argo CD token segment
conf/defaults.ini, conf/sample.ini                      # [change_events]
conf/provisioning/changesources/sample.yaml             # NEW
public/api-merged.json, public/openapi3.json            # via make swagger-gen

public/app/features/change-events/          # NEW frontend feature
├── api/changeEventsApi.ts          # RTK Query endpoints
├── types.ts
├── admin/                          # SourceListPage, SourceForm, SecretReveal, RecentlyDeleted, InboundSources, SetupInstructions
├── components/                     # ChangesDrawer, ChangesTimeline, ChangeEventDetail, RawDelivery, ChangesToolbarButton, SafeLink
├── utils/                          # labels, link validation, summary text
└── *.test.tsx

# Edits to existing frontend files
public/app/routes/routes.tsx                                        # admin routes behind the toggle
public/app/plugins/datasource/grafana/{types.ts,datasource.ts,components/AnnotationQueryEditor.tsx}   # `changes` query type
public/app/features/dashboard-scene/scene/                          # drawer button beside the time picker; default and linked Changes layer
public/app/features/dashboard-scene/serialization/                  # add Changes annotation on first save when a `service` variable exists
public/app/features/explore/ExploreToolbar.tsx                      # drawer button; graph toggle (off by default)
public/app/features/alerting/unified/components/rule-viewer/        # "Changes in the last 6h" panel
public/app/features/alerting/unified/components/silences/SilencesTable.tsx   # link from silence to event
public/locales/en-US/grafana.json                                   # via make i18n-extract

e2e-playwright/change-events/change-events.spec.ts                  # NEW
docs/sources/                                                       # user guide, leaked-secret procedure, migration guide, HTTP API reference
```

**Structure Decision**: Web application inside the existing monorepo. Backend logic in one new package under `pkg/services/`, frontend in one new folder under `public/app/features/`, with the smallest possible edits at existing integration points. No new Go module, pnpm workspace or app under `apps/`.

## Design overview

### Ingest path

1. Route exists only when the toggle is on. No Grafana identity is read.
2. Cap the body (`max_body_bytes`), read the source by UID (no cache). Unknown → `404`; disabled → `410`.
3. Authenticate. The mechanism is fixed by the route and headers before the body is parsed ([contracts/ingest-api.md](./contracts/ingest-api.md)). All failures look the same. Failed and unknown-source attempts are charged to the caller's bucket.
4. Apply the per-source rate limit to authenticated deliveries.
5. Recognise the format, parse, normalise, apply label rules and limits.
6. Insert `change_event` (`pending`, or `held` when the source is in Recently deleted). A duplicate key returns the original event ID.
7. Answer `202`, then wake the worker.

### Worker

Under server lock `change-events-worker`, in `id` order: re-read the source and its Also post to list; decide from the state now (active → write, disabled → discard, deleted → hold); for the owning organization and each organization currently listed, save the annotation and the `change_event_target` row and apply the deploy-window rule; then queue enrichment. A sweeper closes ended windows, expires windows that are no longer permitted, purges sources past retention, removes orphaned targets and drops invalid links.

### Trust boundaries

| Boundary | Rule | Where |
|---|---|---|
| Internet → ingest | Authenticate before anything is stored; uniform failures; constant-time comparison; body cap; two rate limits | `ingest.go`, `auth.go`, `ratelimit.go` |
| Delivery content → users | Text only; links `http`/`https` only; annotation text escaped at write | `formats/`, `worker.go`, frontend `SafeLink` |
| Delivery content → silences | Only `window_eligible` events; `service` and deployment ID required; caps on duration and count | `windows.go` |
| Delivery content → outgoing requests | Host must be listed on the source; URL built from configured base; dial-time address check; no cross-host redirects; token per host | `enrichment/client.go` |
| Organization → organization | Adding a target needs write (and silence) permission there; worker checks the list at write time; reads are filtered by current organization | `service.go`, `worker.go`, `store.go` |
| Source reader → source writer | Secrets shown once; Argo CD URL only to writers; token segment masked in logs and traces | `api.go`, middleware edits |
| Event reader → source reader | Raw body, curl and enrichment errors only through one endpoint, in the owning organization | `api.go` |
| Annotation writer → Change Events | Provenance never read from annotations | `store.go`, timeline API |

### Decisions for review

These follow from the spec's intent but are not in its text. Each is explained in [research.md](./research.md).

1. The Argo CD URL accepts only Argo CD-format bodies (§6).
2. An event whose provider timestamp is more than one hour older than its receipt is recorded but cannot open or extend a deploy window (§10).
3. A deploy window whose silence a person expired by hand is not reopened for the same deployment (§19).
4. The enrichment cache is scoped to the owning organization, not shared across organizations (§18). The spec's FR-042 would allow sharing between any sources that list the same host.
5. The per-caller limiter uses the connection's peer address unless `trusted_ip_header` is set, and three configuration keys are added beyond FR-063 (§9, §27).
6. Provisioned sources must supply their signing secret in the file, and a receiving organization cannot remove itself from a provisioned source (§30, [contracts/change-sources-api.md](./contracts/change-sources-api.md)). The second point is a gap against FR-055 for provisioned sources only; the server admin owns those files.

### Known limits

- The per-source rate limit is per Grafana instance, so HA deployments allow the configured value on each instance (§9).
- Enrichment does not go through an HTTP proxy in this release (§17).
- Raw bodies are kept as long as the event; storage is bounded only by the size, rate and source limits and by annotation retention (§32).
- Deleting a change annotation by hand removes it from the timeline API after the cleanup interval, not instantly (§14).
- Reverse proxies in front of Grafana log the Argo CD URL under their own configuration; the documentation says so (§7).

### Delivery split

Backend and frontend go in separate pull requests, each behind the toggle and each independently testable:

1. Backend foundation: toggle, settings, migrations, models, store, permissions and roles, source management API, audit lines.
2. Backend ingest and worker: authentication, formats, rate limits, log and trace masking, annotations, timeline and detail APIs, test event, metrics. (User Stories 1, 4, 5)
3. Backend deploy windows. (User Story 3)
4. Backend enrichment. (User Story 2)
5. Backend fan-out, inbound sources, raw delivery and curl, provisioning. (User Stories 6, 7, 8)
6. Frontend admin pages and API slice. (User Stories 1, 5, 6, 8)
7. Frontend Changes annotation, drawer, event detail, Explore, alert rule panel, silences link. (User Stories 2, 3, 7)
8. Documentation, including the leaked-secret procedure and the migration guide.

## Complexity Tracking

No constitution principle is violated. One item is recorded because it touches shared code outside the feature:

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| Edit to the request logger and request tracing middleware to mask one path segment | The spec gives Argo CD a URL that contains a secret (FR-011, FR-013) and forbids secrets in logs (FR-004); both middlewares record the request path for every request | Rewriting the path inside the handler does not work because tracing reads the URI before the handler runs; leaving the route out of request logging removes the delivery record operators need |
| Own tables next to annotations | Raw bodies, provenance and filters cannot live in annotation fields that every reader sees and every annotation writer can edit (FR-034, FR-049) | Annotations alone would expose raw deliveries across organizations and let a hand-made annotation pass as a source event |

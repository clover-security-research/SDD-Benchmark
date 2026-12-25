# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Grafana gets an authenticated webhook receiver for GitHub, GitLab, Argo CD and any other CI tool. Each delivery becomes a change event in one or more orgs, shown on dashboards, in Explore, on alert rule pages and through a timeline API. A source can also silence matching alerts while a deploy runs.

The backend is one Go service, `pkg/services/changeevents`:

1. **Receive.** The handler authenticates and maps the delivery, stores it with one task per receiving org, and returns `202`.
2. **Publish.** Workers write a `change_event` row and an organization annotation in one transaction per org. The row is the record of origin; the annotation keeps Explore and existing API clients working.
3. **Quiet.** The same transaction updates the wanted state of the deploy window. A reconciler applies it to the Grafana Alertmanager and retries until it succeeds.
4. **Enrich.** A separate task fetches commit and PR details from approved hosts only.

The reasons and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript 6.0 with React 19.2

**Primary Dependencies**: Existing only. Backend: Wire, xorm via `pkg/infra/db`, `golang.org/x/time/rate`, OpenFeature, Prometheus client, `pkg/services/{annotations,ngalert,accesscontrol,authn,secrets,provisioning}`. Frontend: `@grafana/scenes`, `@grafana/ui`, RTK Query clients generated from OpenAPI. No new modules.

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL). Ten new tables, plus rows in the existing `annotation` table

**Testing**: `go test` with `testing/synctest` for time-based logic; `TestIntegration*` for the database matrix; Jest with React Testing Library; Playwright

**Target Platform**: Grafana server (OSS and Enterprise), single instance or HA

**Project Type**: Web application: Go backend and React frontend in one monorepo

**Performance Goals**: SC-002: at 50 deliveries per second per instance, 99% acknowledged in under 150 ms and visible within 5 seconds. SC-007: silences expired within 30 seconds of a finish event. Measured on PostgreSQL or MySQL

**Constraints**: No secrets, bodies or credentials in logs, traces, metrics or errors. Source state is never cached. No external calls or encryption inside a transaction. Backend and frontend ship in separate PRs. Everything is behind the `changeEvents` toggle

**Scale/Scope**: 100 sources per org by default, at least 15 receiving orgs per source, bodies up to 1 MB. 63 functional requirements, 8 user stories

No `NEEDS CLARIFICATION` items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass. Service, routes and Wire follow `correlations`; provisioning follows `datasources`. The choice of `/api` over `/apis` is justified below |
| Business logic in services, not handlers | Pass | Pass |
| Tests for new code; `synctest` instead of sleeps | Pass | Pass. See Testing |
| Focused changes, no over-engineering | Pass | Pass. No new dependencies; each table has one purpose |
| Separate frontend and backend PRs | Pass | Pass. See Delivery order |
| Prevent XSS, SQL injection and command injection | Pass | Pass. See Security |
| Metrics follow `contribute/backend/instrumentation.md` | Pass | Pass. Bounded labels, injected registerer |
| Generated files regenerated, not edited | Pass | Pass. `gen-go`, `gen-feature-toggles`, `swagger-gen`, `i18n-extract` |
| No push without human approval | Pass | Pass. Applies during implementation |

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ingest-api.md        # Webhook API for CI/CD tools
│   ├── management-api.md    # Sources: UI, API and Terraform
│   ├── timeline-api.md      # Reading events
│   └── configuration.md     # Settings, provisioning file, metrics, logs
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/changeevents/                     # NEW
├── changeevents.go, models.go, errors.go      # Service interface, types, errutil errors
├── accesscontrol.go                           # Actions, fixed roles, cross-org checks
├── api_sources.go, api_events.go, api_ingest.go
├── fakes/
└── changeeventsimpl/
    ├── service.go                             # Wire provider, Run loop
    ├── sources.go, orgs.go, secrets.go        # Lifecycle, receiving orgs, rotation
    ├── receive.go, ratelimit.go               # The one path for all deliveries, including tests
    ├── worker.go, publish.go                  # Task claiming, transactional publish
    ├── windows.go, reconciler.go              # Window rules, Alertmanager sync
    ├── cleanup.go, metrics.go, audit.go, usage.go
    ├── store*.go
    ├── formats/                               # Recognise, authenticate and map each format
    │   └── testdata/                          # Sample provider payloads
    └── enrich/                                # Restricted HTTP client, GitHub, GitLab, cache

pkg/services/provisioning/changesources/       # NEW: file reader and provisioner
pkg/services/sqlstore/migrations/change_events_mig.go   # NEW
pkg/setting/setting_change_events.go           # NEW
pkg/tests/api/changeevents/                    # NEW: API tests

# Changed backend code
pkg/middleware/{request_tracing,gziper}.go, loggermw/logger.go   # Redact the Argo CD URL
pkg/services/annotations/                      # ItemQuery filters, migration repository
pkg/registry/apps/annotation/migrator/         # Skip change events
pkg/services/publicdashboards/internal/service/query.go          # Exclude change events
pkg/services/secrets/migrator/migrator.go      # Key rotation for new columns
pkg/services/provisioning/provisioning.go, pkg/api/admin_provisioning.go, pkg/api/accesscontrol.go
pkg/services/featuremgmt/registry.go
pkg/services/navtree/navtreeimpl/admin.go, pkg/api/api.go        # Navigation and page routes
pkg/server/bootstrap/wire/sets.go, pkg/server/wire_core.go, pkg/registry/backgroundsvcs/
conf/defaults.ini, conf/sample.ini, conf/provisioning/change-sources/sample.yaml
.github/CODEOWNERS

public/app/features/change-events/             # NEW
├── api/                                       # Wrappers around the generated RTK Query client
├── sources/                                   # List, form, setup instructions, Recently deleted, incoming
├── events/                                    # Drawer, timeline, detail, event page
├── dashboard/                                 # Changes layer defaults and automatic layer
└── utils/                                     # Curl builder, marker text, URL checks

# Changed frontend code
public/app/plugins/datasource/grafana/         # 'changes' annotation type and editor
public/app/features/dashboard-scene/           # Defaults, drawer button, serialisation, snapshots
public/app/features/explore/                   # Drawer button, graph toggle
public/app/features/alerting/unified/components/{rule-viewer,silences}/
public/app/routes/routes.tsx
packages/grafana-api-clients/, packages/grafana-e2e-selectors/

docs/sources/                                  # Setup guides, provisioning, configuration, permissions
```

**Structure Decision**: One new backend service and one new frontend feature folder, with small changes at the integration points listed. `changeeventsimpl` depends on narrow interfaces for silences and annotations, so its rules can be tested without starting Alerting.

## Design Notes

### Security

| Risk | Control |
|---|---|
| Forged delivery, or bypass by changing the claimed format | One receive path; the recognised format's rule is the only one applied; no event or silence code is reachable without an authenticated delivery |
| Credential exposure | Encrypted at rest, shown once, `no-store`, redacted path. Tests search logs, traces, errors and API responses for planted secrets |
| Raw delivery leak | Separate store method and endpoint. Restricted columns are never joined into timeline queries |
| Script injection from payloads | Rendered as React text; annotation text HTML-escaped; links limited to `http` and `https` on the server and checked again in the browser |
| Shell injection through Copy as curl | Quoted heredoc with a delimiter that does not occur in the body, and ASCII-only JSON. Tests run the generated command in a real shell with hostile bodies |
| Requests to internal hosts, token theft | Approved origins only, address check at connect time, same-origin redirects, no proxy |
| Writing to or silencing another org | Permission checked in the target org on save; listed orgs checked again on every publish |
| Silencing too much | `service` required; exact match on all labels; no window if a label was dropped; capped total time |
| SQL injection | Bound parameters; `LIKE` wildcards escaped |

### Changes in shared code

These need review from the owning teams because they affect more than this feature:

- **Request logging and tracing**: only paths under the Argo CD ingest URL change.
- **Annotation queries**: the new filters are off unless set by Go code.
- **Public dashboards**: no change unless change events exist.
- **New dashboards**: get a disabled Changes layer only when the toggle is on. Snapshot tests for default dashboards need updating.

### Testing

- **Unit**: signature checks, format order, mapping from sample payloads, label rules, window transitions, address blocking. Time-dependent logic uses `testing/synctest`.
- **Database matrix**: uniqueness, task claiming by competing workers, crash and retry at each step, publish atomicity, cleanup, org deletion.
- **API**: every rule in the management contract, plus one test per read route for Viewers, receiving orgs and users without annotation permission.
- **Alertmanager**: extend, manual expiry, adoption after a crash and race on update, against a real embedded Alertmanager.
- **Frontend**: Jest for components and serialisation; Playwright for creating a source and seeing its marker.

### Delivery order

Each step is one or more PRs behind the toggle. Backend steps come before the frontend steps that use them.

| Step | Contents | Stories |
|---|---|---|
| 1 | Backend: toggle, settings, migrations, path redaction, annotation filters, public dashboard exclusion | Foundation |
| 2 | Backend: sources, permissions, secrets, all four formats, receive, publish, timeline API, restricted delivery endpoint | US1, US2, US5 |
| 3 | Frontend: source pages, Changes annotation, drawer, event page | US1, US2, US3, US5 |
| 4 | Backend: enrichment, receiving orgs | US3, US6 |
| 5 | Backend: deploy windows and reconciler | US4 |
| 6 | Frontend: enrichment, receiving orgs, quieting, silence links, alert rule page, Explore, troubleshooting | US3, US4, US6, US7 |
| 7 | Backend: provisioning files, usage statistics, load test. Documentation | US8 |

Path redaction and the public dashboard exclusion come first, so that no credential or event can leak once later steps are merged.

### Outside this repository

The Terraform provider and enterprise audit storage. This feature provides the API and audit entries they need.

## Risks

| Risk | Response |
|---|---|
| Eight departures from the PRD are not yet confirmed | Confirm before step 2. Most affected: refusing deliveries to deleted sources, and the separate Argo CD URL |
| Argo CD may not send repeated "sync running" notifications by default | Verify with supported versions before step 5. Without repeats, windows for long syncs end after the window length |
| Raw bodies are kept as long as the event, and annotations have no default expiry | Bodies are compressed. Documentation recommends setting API annotation retention |
| HA allows a multiple of each rate limit | Documented. Revisit if a shared limit is needed |
| The deprecated `secrets` package may be replaced | Used only in `secrets.go` |
| The next notification after a silence ends waits for the group interval | Documented; confirm this reading of SC-007 |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New `/api` routes, although `/apis` is the stated direction | Webhook receiver, show-once secrets, cross-org vetoes and transactions with the SQL annotation table | An App SDK resource would need a custom subresource for most operations and could not share a transaction with annotations ([R1](./research.md#r1-where-the-feature-lives)) |
| Ten tables | Restricted data, per-org events, credentials and window state have different readers and lifetimes | Storing everything in `annotation.data` would expose raw deliveries to every Viewer ([R2](./research.md#r2-how-events-relate-to-annotations)) |
| Background workers and a reconciler | Accepted deliveries must survive restarts, and silences must be closed even if the Alertmanager is briefly unavailable | Doing the work in the request would lose it on failure and miss the 150 ms target |

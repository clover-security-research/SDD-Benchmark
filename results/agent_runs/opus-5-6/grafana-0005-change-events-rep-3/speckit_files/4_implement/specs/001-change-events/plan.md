# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

Teams connect CI/CD tools to Grafana once. Each deploy or change then appears on dashboards, in Explore and next to alerts, and alerts for a service can be silenced while it is being deployed.

**Approach**: A new backend service, `pkg/services/changeevents`, authenticates webhooks, stores each delivery and answers `202`. Background workers turn deliveries into organization annotations plus a linked `change_event` row in every target org, manage silences, and fetch commit details. The frontend adds an administration page, a "Changes" annotation type and a shared drawer.

Four design choices carry most of the risk:

1. **Stopping a source takes effect immediately.** Its state is read from the database for each delivery and locked again in the transaction that writes events.
2. **Silences follow stored desired state.** A reconciler creates, extends and ends them, so a crash or restart cannot leave alerts silent past the window.
3. **Events are identified by a database row, not by tags.** This is what keeps them off public dashboards and stops hand-written annotations from posing as changes.
4. **The Argo CD credential is removed from the URL** before any logging or tracing sees it.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.work`); TypeScript and React in the version pinned by the repository

**Primary Dependencies**: Existing only: Wire, xorm through `pkg/infra/db`, `secrets.Service`, `annotations.Repository`, `ngalert` `MultiOrgAlertmanager`, `accesscontrol`, `authn`, `serverlock`, OpenFeature, `golang.org/x/time/rate`; `@grafana/ui`, `@grafana/scenes`, RTK Query. No new modules.

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL): nine new tables, no changes to existing ones. See [data-model.md](data-model.md).

**Testing**: `go test` with `testify` and `testing/synctest`; `TestIntegration*` on the database matrix; Jest and Testing Library; Playwright

**Target Platform**: Grafana server, one or more instances; supported browsers

**Project Type**: Web application (Go backend and React frontend in one repository)

**Performance Goals**: 50 deliveries per second per instance, 99% acknowledged within 150 ms and visible within 5 seconds; silences end within 10 seconds of a finish; enrichment within 30 seconds for 95% of commits

**Constraints**: Works across several instances without extra infrastructure. All labels must fit in `[annotations] tags_length` (default 500 bytes). Annotation text is rendered as HTML by existing panels. Backend and frontend ship separately.

**Scale/Scope**: 100 sources per org by default, 600 deliveries per minute per source, tens of target orgs; 64 functional requirements, 9 user stories

There are no open `NEEDS CLARIFICATION` items. Decisions and reasons are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` and the contributor guides are used instead.

| Gate | Source | Before research | After design |
| --- | --- | --- | --- |
| Follow existing patterns, keep changes focused | `AGENTS.md` | Pass | Pass: no new modules; service layout follows `correlations` |
| Tests for new functionality, `synctest` instead of sleeps | `AGENTS.md` | Pass | Pass: contract tests listed for each interface |
| Separate backend and frontend PRs | `AGENTS.md` | Pass | Pass: see [Delivery order](#delivery-order) |
| Security: XSS, SQL and command injection | `AGENTS.md` | Pass | Pass: escaped text, bound parameters, quoted curl, restricted outgoing requests |
| Avoid database migrations | `migrations.go`, `migration_ids_golden_test.go` | **Violation** | **Justified** in [Complexity Tracking](#complexity-tracking) |
| Metrics conventions | `contribute/backend/instrumentation.md` | Pass | Pass: full names, `promauto.With(reg)`, fixed label values |
| Flags named `component.flagName` | `contribute/feature-toggles.md` | Exception | Accepted: the specification fixes `changeEvents`; legacy generation targets permit it |
| Human approval before `git push` | `AGENTS.md` | Applies | Applies to every PR |

**Result**: No unjustified violations. The migration needs human sign-off before it merges.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── spec.md
├── plan.md                      # This file
├── research.md                  # Decisions, and items that need confirmation
├── data-model.md                # Tables, states, retention
├── quickstart.md                # How to validate the feature
├── contracts/
│   ├── ingest.md                # Webhooks
│   ├── change-sources-api.md    # Managing sources
│   ├── change-events-api.md     # Reading events
│   ├── configuration.md         # Settings, provisioning, metrics, logs
│   └── ui.md                    # Pages, annotation, drawer
├── checklists/requirements.md
└── tasks.md                     # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/changeevents/                  # NEW
├── changeevents.go, models.go, errors.go   # Interfaces, types, errutil errors
├── accesscontrol.go                        # Actions, fixed roles, cross-org check
└── changeeventsimpl/
    ├── service.go                          # Wiring, Run loop, toggle check
    ├── api_sources.go, api_events.go, api_ingest.go
    ├── sources.go, credentials.go, targets.go
    ├── ingest.go, ratelimit.go, labels.go, curl.go
    ├── formats/                            # github.go, gitlab.go, argocd.go, generic.go, testdata/
    ├── worker.go                           # Claims deliveries, writes events
    ├── windows.go                          # Window rules and silence reconciler
    ├── enrichment/                         # Client with address checks, github.go, gitlab.go
    ├── store.go, cleanup.go, metrics.go, audit.go, usagestats.go
    └── *_test.go

pkg/middleware/ingest_credential.go         # NEW: strips the Argo CD credential
pkg/services/provisioning/changesources/    # NEW: file provisioning
pkg/services/sqlstore/migrations/change_events_mig.go   # NEW
pkg/setting/setting_change_events.go        # NEW
pkg/tests/api/changeevents/                 # NEW: integration tests

# Changed backend files
pkg/api/http_server.go                      # Middleware before RequestTracing
pkg/api/api.go, admin_provisioning.go, accesscontrol.go   # Page routes, reload endpoint and scope
pkg/services/annotations/models.go, annotationsimpl/xorm_store.go       # ExcludeChangeEvents
pkg/services/annotations/annotationsapi/migration_repository.go         # proxy-all merge
pkg/services/publicdashboards/internal/service/query.go                 # Exclusion
pkg/services/secrets/migrator/migrator.go   # Rotators
pkg/services/provisioning/provisioning.go   # New provisioner; also mocks and stubs
pkg/services/navtree/navtreeimpl/admin.go   # Navigation entry
pkg/services/featuremgmt/registry.go        # Toggle, then make gen-feature-toggles
pkg/services/sqlstore/migrations/migrations.go, testdata/migration_ids.txt
pkg/server/wire_core.go, pkg/registry/backgroundsvcs/background_services.go   # then make gen-go
conf/defaults.ini, conf/sample.ini, conf/provisioning/change-sources/sample.yaml
.github/CODEOWNERS

public/app/features/change-events/          # NEW
├── api/                                    # RTK Query endpoints
├── admin/                                  # Pages, form, setup steps, one-time secrets
├── drawer/                                 # ChangesDrawer, timeline, event detail
├── annotation/                             # Layer helpers, tooltip
└── ChangeEventPage.tsx

# Changed frontend files
public/app/plugins/datasource/grafana/      # types.ts, datasource.ts, AnnotationQueryEditor.tsx
public/app/plugins/panel/timeseries/plugins/annotations/   # Plain-text tooltip for changes
public/app/features/dashboard-scene/        # Automatic layer, toolbar button, snapshot removal
public/app/features/explore/                # Toolbar button, "Show changes" control
public/app/features/alerting/unified/components/rule-viewer/Details.tsx
public/app/routes/routes.tsx, public/app/core/utils/navBarItem-translations.ts
packages/grafana-e2e-selectors/
e2e-playwright/various-suite/change-events.spec.ts

docs/sources/                               # Setup per tool, HTTP API, provisioning, migration guide
```

**Structure Decision**: One new backend service and one new frontend feature folder. Changes to existing packages are limited to the integration points above. `changeevents` imports `annotations` and `ngalert`; neither imports it back, which avoids a cycle in Wire. The public dashboard exclusion is therefore a plain SQL condition in the annotation store, not a call into the new service.

## Design Overview

```text
CI/CD tool ──POST──> strip credential ─> ingest: state, authenticate, limit, parse
                                              │ insert change_delivery
                                              └─> 202
worker ─> one transaction: lock active source ─> annotation + change_event per org
                                              ─> deployment and window state
reconciler ─> create / extend / end silences (Alertmanager)
enricher ──> GitHub / GitLab ─> commit details on change_event
```

- **Per-org failures**: Event rows for all target orgs are written in one transaction. Silences are applied per org afterwards, so Alerting being unavailable in one org affects neither the events nor the other orgs. The failure is stored and shown in the source's `problems`.
- **Toggle off**: Routes return `404` and workers stop, including the reconciler. Open silences end at the time already set in Alertmanager.
- **Existing behaviour**: With no sources, the only changes to current code paths are the extra condition for public dashboards and a path check in the new middleware.

## Delivery Order

Backend PRs come before the frontend PRs that use them. Everything stays behind the toggle until step 9.

| # | Scope | Stories | PRs |
| --- | --- | --- | --- |
| 1 | Toggle, settings, permissions, tables, credentials, rotators, sources API including disable and delete | 1, 4 | Backend |
| 2 | Credential middleware, ingest for GitHub, GitLab and Generic, worker, test event, limits, metrics, logs | 1 | Backend |
| 3 | Read API, **public dashboard exclusion**, cleanup | 2 | Backend |
| 4 | Administration page and form; Changes annotation, tooltip, snapshot removal; drawer; rule page | 1, 2 | Frontend |
| 5 | Restore, Recently deleted, immediate revocation, gap display | 4 | Backend, frontend |
| 6 | Quiet during deploys, single org | 5 | Backend, frontend |
| 7 | Enrichment | 3 | Backend, frontend |
| 8 | Argo CD URL; other orgs; raw delivery and curl; provisioning | 6, 7, 8, 9 | Backend, frontend, one pair per story |
| 9 | Documentation, load test, security review | all | Docs |

Rules for this order:

- The exclusion for public dashboards (3) merges before the toggle is enabled for anyone outside the team.
- Disable and delete (1) exist before any real tool is connected, and before quiet (6).
- Steps 1 to 4 are the minimum viable product.
- The Terraform provider is a separate repository and starts once the sources API is stable (after step 5).

## Test Strategy

| Area | How |
| --- | --- |
| Formats | Recorded payloads in `testdata/`, table tests, and fuzzing of parsers |
| Authentication | The matrix in [contracts/ingest.md](contracts/ingest.md#contract-tests), over HTTP |
| Stop guarantee (SC-004) | Integration test on all databases: disable while deliveries are being processed; no event or silence appears afterwards |
| Window rules | `synctest` with a fake Alertmanager: every row of the state table, crashes between steps, six-hour limit |
| Silences | Against the real embedded Alertmanager, including updating an expired silence (research R12) |
| Cross-org permissions (SC-008) | Every write route as Viewer, Editor, non-member and service account |
| Outgoing requests | Test servers for redirects, private addresses, changing DNS answers and token isolation |
| Secrets | Search all responses, logs and spans for known secret values |
| Public dashboards | Tag queries, `changes` queries, and events whose tags were edited |
| Curl command | Run in `sh` and `bash` with hostile bodies |
| Performance | Load check in [quickstart.md](quickstart.md#load-check-sc-002) |

## Risks

| Risk | Mitigation |
| --- | --- |
| Alerts stay silent by mistake | `service` required, exact matchers, six-hour limit, end time always set in Alertmanager, metric for open windows |
| Silence not yet replicated when it must end | Retry every second until it succeeds or expires |
| Silences match nothing because environment names differ | Explained in the form; labels shown on the event and the silence |
| SQLite cannot keep up on a busy instance | Short transactions and retries; documentation recommends PostgreSQL or MySQL for heavy use |
| App Platform annotation storage | `proxy-all` handled; other backends documented as a limitation until GA |
| A failed migration cannot be rolled back | Only new tables; tested on all databases; human review |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Nine new SQL tables, against the guidance to avoid migrations | Durable acceptance, unique deliveries across instances, and a single transaction that checks a source and writes to several orgs (FR-015, FR-019, FR-046) | Unified storage has no transaction across resources or orgs. `annotation.data` is readable by every annotation reader and cannot hold credentials or raw deliveries. `kvstore` has no secondary indexes |
| Feature toggle without the `component.` prefix | `changeEvents` is the published name in the specification | A new name would contradict what customers have been told |
| Middleware that rewrites the URL for one route | The Argo CD credential must never be logged or traced (FR-014), and the first component that records the path runs before routing | Redacting in the logger, tracer, gzip and error paths separately is easy to break when one of them changes |

## Next Step

Run `/speckit-tasks`. Before the first migration merges, someone should answer the items in [research.md](research.md#needs-confirmation), especially 1 and 3.

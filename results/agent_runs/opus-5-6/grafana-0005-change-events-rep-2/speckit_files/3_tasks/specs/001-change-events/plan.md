# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

## Summary

CI/CD tools post signed webhooks to a per-source ingest URL. Grafana authenticates each one, stores it in a SQL-backed queue and answers `202`. Workers write the event as an organization annotation in the owning org and every authorised target org, add commit details, and keep a matching silence open during a deployment. Users see changes through an annotation query, a drawer on dashboards and in Explore, and a panel on alert rules.

The backend is a new service, `pkg/services/changeevents`, composing existing annotation, silence, secret, access control and provisioning services. The frontend is a new feature folder plus small changes to dashboards, Explore, alerting and the Grafana data source.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript with React 19 on Node 26.13.0

**Primary Dependencies**: Existing only. Backend: Wire, xorm via `db.DB`, `annotations.Repository`, `ngalert/notifier.SilenceService`, `secrets.Service`, `accesscontrol`, `authn`, `serverlock`, OpenFeature, `golang.org/x/time/rate`, Prometheus client. Frontend: `@grafana/ui`, `@grafana/scenes`, RTK Query, `react-hook-form`

**Storage**: Main Grafana database (SQLite, MySQL, PostgreSQL), 11 new tables. Events are also rows in `annotation`. Silences live in each org's Alertmanager

**Testing**: `testing` with testify and `testing/synctest`; `TestIntegration*` for the database matrix; Jest with React Testing Library and MSW; Playwright

**Target Platform**: Grafana server (single-tenant), including multi-replica HA; browsers Grafana supports

**Project Type**: Web application: Go backend and React frontend in one repository

**Performance Goals**: 50 deliveries/s sustained per instance; 99% acknowledged in under 150 ms; 95% visible within 5 s; alerts can notify again within 10 s of a finish

**Constraints**: No accepted delivery lost on restart; disable and revoke take effect immediately on every replica; 1 MiB bodies; silences never exceed 6 h per deployment; no credential in logs, traces, metrics or errors; backend and frontend ship in separate PRs

**Scale/Scope**: 100 sources per org by default, 600 deliveries/min per source, at least 15 orgs per source, 63 functional requirements

No open clarifications. See [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The gates below come from the repository's own rules in `AGENTS.md` and `contribute/`.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns; business logic in `pkg/services/<domain>` | Pass | Pass. Handlers only bind, authorise and map errors |
| Keep changes focused | Pass | Pass. No new dependency; shared code changes are listed below |
| New resources use the app platform; a migration is a last resort | **Deviation** | **Justified** in Complexity Tracking |
| Tests for new behaviour; `synctest` instead of sleeps | Pass | Pass. Clock-dependent parts take their time from the standard library so `synctest` applies |
| Separate frontend and backend PRs | Pass | Pass. See Delivery Order |
| Prevent XSS, SQL injection, command injection | Pass | Pass. R14, parameterised queries, R20 |
| Metrics follow `instrumentation.md` | Pass | Pass. Bounded labels, full names |
| Migrations not behind toggles; golden file updated | Pass | Pass |
| Flag names use `component.feature` | **Deviation** | **Justified** in Complexity Tracking |
| No push without human approval | Pass | Pass |

**Result**: Pass, with two justified deviations.

## Design Overview

```text
CI/CD tool
   │ POST /api/change-events/ingest/{uid}
   ▼
Scrub key ─► tracing, logging ─► Ingest: authenticate, normalise, store ─► 202
                                                    │ change_delivery + one task per org
                                                    ▼
                         Workers (every replica, leased tasks)
              ┌─────────────────────┼──────────────────────┐
              ▼                     ▼                      ▼
       write per org          enrich once            deploy window row
   lock source, re-check,   approved hosts only,           │
   index row + annotation   copy result to orgs            ▼
                                                  Reconciler ─► silence per org
```

### Security invariants

Each needs at least one test that fails if it is broken.

| # | Invariant | Where |
|---|---|---|
| S1 | Nothing is stored before the credential for the detected, enabled format is verified | `ingest` |
| S2 | A missing or empty stored credential never validates | `ingest/auth.go` |
| S3 | The Argo CD key is gone from the URL before tracing and logging run | `middleware/change_events_key.go` |
| S4 | Source, target and block state are re-checked, under lock, for every write | `processing` |
| S5 | Permission in target orgs is checked in the service, not in handlers | `sources` |
| S6 | Provider requests go only to stored connections, on allowed IPs, with that connection's token | `enrichment` |
| S7 | Raw deliveries and provider errors leave only through the delivery route of the owning org | `api` |
| S8 | A silence always contains every label of its event, including `service` | `windows` |
| S9 | Delivery text is HTML-escaped wherever existing code renders HTML | `processing` |
| S10 | Public dashboards never return change events, even with the toggle off | `publicdashboards` |
| S11 | Credentials appear in a response only on create, first Argo CD enable, and rotate | `api` |

### Changes to shared code

| File | Change |
|---|---|
| `pkg/api/http_server.go` | Register the key-scrubbing middleware before `RequestTracing` |
| `pkg/api/annotations.go` | After deleting an annotation, remove its raw delivery |
| `pkg/api/api.go`, `admin_provisioning.go` | Provisioning reload route |
| `pkg/services/ngalert/ngalert.go`, `api/api.go` | Expose the existing `SilenceService` construction |
| `pkg/services/publicdashboards/internal/service/query.go` | Filter out change events |
| `pkg/services/provisioning/provisioning.go` | Provision change sources after data sources |
| `pkg/services/cleanup/cleanup.go` | Raw delivery removal around the annotation cleaner; source purge |
| `pkg/services/secrets/migrator/migrator.go` | Re-encrypt `change_source` |
| `pkg/services/sqlstore/migrations/` | New migration file and golden IDs |
| `pkg/services/featuremgmt/registry.go` | `changeEvents` |
| `pkg/services/navtree/navtreeimpl/admin.go` | Navigation entry |
| `pkg/server/wire*.go`, `pkg/registry/backgroundsvcs/` | Wiring and background service |
| `pkg/setting/`, `conf/defaults.ini`, `conf/sample.ini` | `[change_events]` |

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1–R23
├── data-model.md        # Tables, states, validation
├── quickstart.md        # Validation scenarios
├── contracts/
│   ├── ingest-api.md
│   ├── sources-api.md   # Includes the provisioning format
│   ├── read-api.md      # Includes the annotation query
│   ├── ui.md
│   └── operations.md    # Settings, roles, metrics, logs, audit
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/
├── middleware/change_events_key.go          # + _test.go
├── services/changeevents/
│   ├── changeevents.go                      # Service interfaces
│   ├── models.go                            # Domain types, errutil errors
│   ├── accesscontrol.go                     # Actions, fixed roles
│   ├── identity.go                          # Limited background identity
│   ├── store/                               # xorm store, including the read-only event lookup
│   ├── sources/                             # Lifecycle, credentials, target authorisation, limits
│   ├── ingest/                              # Detection, authentication, rate limits, format mappers
│   ├── processing/                          # Workers, re-check, annotation writes, retention
│   ├── enrichment/                          # Provider clients, guarded dialer, cache
│   ├── windows/                             # State machine, silence reconciler
│   ├── timeline/                            # Reading and filtering
│   ├── api/                                 # Routes, DTOs, swagger, curl generation
│   ├── changeeventsimpl/                    # Wire provider, background service, metrics
│   └── changeeventstest/                    # Fakes
├── services/provisioning/changesources/
├── services/sqlstore/migrations/change_events_mig.go
├── setting/setting_change_events.go
└── tests/api/changeevents/

public/app/
├── features/change-events/
│   ├── api/                                 # RTK Query client
│   ├── admin/                               # Sources, Recently deleted, Incoming, forms
│   ├── drawer/                              # Timeline, details, raw delivery
│   ├── components/                          # SafeLink, EventSummary, RecentChangesPanel
│   ├── dashboards/                          # Changes layer, defaults for new dashboards
│   └── analytics/main.ts
├── features/dashboard-scene/scene/          # Drawer button, linked layer, snapshot exclusion
├── features/explore/                        # Toolbar button, graph toggle
├── features/alerting/unified/components/rule-viewer/   # Recent changes panel
└── plugins/datasource/grafana/              # `changes` query type, annotations in Explore

packages/grafana-e2e-selectors/src/selectors/
e2e-playwright/various-suite/change-events.spec.ts
devenv/dev-dashboards/annotations/
docs/sources/administration/change-events/
docs/sources/developer-resources/api-reference/http-api/
```

**Structure Decision**: One backend service split into sub-packages by responsibility, because ingestion, enrichment and windows have different trust boundaries and are tested apart. `store` depends on no other sub-package, so `publicdashboards` can use its lookup without a Wire cycle. Frontend code sits in one feature folder, with thin integration points in the areas it extends.

## Delivery Order

Each step is one or more PRs and leaves `main` releasable with the toggle off.

| Step | Content | Stories |
|---|---|---|
| 1 | Backend: toggle, settings, migrations, store, roles, secrets rotation | – |
| 2 | Backend: sources with disable, delete, restore and rotate; ingestion for all formats; key scrubbing; annotation writes; test events; raw deliveries and retention; metrics and logs | 1, 5, 6, part of 8 |
| 3 | Backend: timeline API, public dashboard filter, dashboard links | 2 |
| 4 | Frontend: admin pages, drawer, annotation, Explore, alert rule panel | 1, 2, 5, 6 |
| 5 | Backend: enrichment. Frontend: commit details | 3 |
| 6 | Backend: deploy windows, after Alerting squad agreement. Frontend: quiet settings | 4 |
| 7 | Backend, then frontend: target orgs, incoming sources, blocking | 7 |
| 8 | Backend: provisioning, audit, usage statistics. Frontend: delivery troubleshooting | 8, 9 |
| 9 | Documentation, load test, security review | – |

- Disable, delete and rotate ship with ingestion, because they are the response to a leaked secret.
- The public dashboard filter must merge before the toggle is enabled anywhere outside development.
- Processing handles several orgs per delivery from step 2, so step 7 adds only configuration and checks.

## Risks and Items to Confirm

| Item | Handling |
|---|---|
| Spec decisions D1–D13 await product and engineering confirmation | The plan follows them. D1, D3 and D9 would change the most if reversed |
| Alerting squad has not agreed to automated silences | Step 6 is isolated and can move without blocking others |
| Provisioned credentials come from files, although FR-004 says the system generates all of them | Limited to server administrators, 32-character minimum. Confirm |
| Service accounts cannot add target orgs, so Terraform needs user credentials for that | Follows from FR-048. Document |
| With the app-platform annotation store, a write already in flight can land just after a disable | One request wide (R5). The SQL store has no such gap |
| Raw deliveries can outlive an event by up to 10 minutes when it is deleted outside `/api/annotations` | Unreadable at once; removed by the next sweep (R18). Confirm this satisfies FR-026 |
| Enrichment ignores `HTTP_PROXY`, so it fails on networks that require a proxy | Needed for the address check (R13). Revisit on demand |
| MySQL and Argo CD, GitLab payload details | Integration tests on all three databases; recorded sample payloads as fixtures |
| 50 deliveries/s on SQLite | The load target is checked on MySQL and PostgreSQL. SQLite is for small installs |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New legacy SQL tables and `/api` routes instead of an app-platform resource | Queue, deduplication and window state need unique constraints and conditional updates. Stopping a source must be atomic with event writes. Restore must keep credentials for 30 days | A resource would split state across two stores, so FR-017 could not be met. Keeping everything in annotations is forgeable and cannot express FR-024 |
| Toggle named `changeEvents` without a component prefix | The name is fixed by the PRD, FR-058 and admin documentation | `grafana.changeEvents` would break that contract. The generator permits legacy names |
| Event data in both `annotation` and `change_event` | FR-025 requires annotations. Filtering and origin must not rely on user-editable data | Tags lose text after a second colon, have a length limit, and can be written by any Editor |
| Reconciler for silences instead of direct calls | A crash between creating a silence and saving its ID would leave alerts muted with no way to end them early | Direct calls cannot recover from that, or from replicas that have not yet received the silence |

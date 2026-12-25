# Implementation Plan: Change Events (deploy and change markers)

**Branch**: `001-change-events` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions taken without a clarification round are recorded in [research.md](research.md), and the entities in [data-model.md](data-model.md).

## Summary

Change Events add deploy and change markers to Grafana. A CI/CD tool (GitHub, GitLab, Argo CD or any tool that sends the Generic format) posts to a per-source ingest address. Grafana authenticates the delivery with the tool's own signature scheme, stores the raw delivery, and then, asynchronously, writes a **change event**. The event is an organization-wide annotation tagged `change`, so it appears on any dashboard whose service matches. A worker enriches each commit from the code host (title, author, pull request, diff size) with an allow-listed token and SSRF guards. Quiet during deploys opens an alerting silence for the deployment's labels and ends it when the deployment finishes. One source can post to several organizations.

**Technical approach** (details in [research.md](research.md)):
- A new App SDK app `apps/changeevents` holds the `ChangeSource` kind, so the UI, file provisioning and infrastructure-as-code share one schema (R1).
- Deliveries, deployment windows, the enrichment cache and change-event detail use SQL tables through `sqlstore` migrations. Signing secrets and the enrichment token use secure values, not the deprecated `pkg/services/secrets` (R2).
- One public ingest route, `POST /api/change-events/ingest/:sourceName`, registered beside `/login`. It authenticates by format and needs no Grafana identity (R3, R4).
- Ingest does only validate, store and enqueue, to meet the 150 ms acknowledgement goal. A background worker does parsing, annotation and window writes, and enrichment (R5).
- Silences use the existing multi-org Alertmanager `CreateSilence` and `DeleteSilence` (R6).
- The whole feature sits behind the `changeEvents` feature toggle, public preview first (R12).

## Technical Context

**Language/Version**: Go (version from `go.mod`, currently 1.27.x) for the backend; TypeScript and React 18 for the frontend on the Node version in `.nvmrc`.

**Primary Dependencies**: Grafana App SDK (`grafana-app-sdk`, as used by `apps/annotation` and `apps/quotas`); the existing annotations repository (`pkg/services/annotations`); the multi-org Alertmanager (`pkg/services/ngalert/notifier`); the secure-value service (`pkg/registry/apis/secret`); accesscontrol; Wire for dependency injection; Emotion and `@grafana/ui` on the frontend; RTK Query for data fetching.

**Storage**: App SDK kind for sources (unified storage path); SQL tables `change_delivery`, `change_event`, `change_deployment_window` and `change_enrichment_cache` via `pkg/services/sqlstore/migrations/`; organization-wide annotations for the marker; secure values for secrets.

**Testing**: Go `testing` with `testing/synctest` for time-based rules and `TestIntegration*` for the SQL matrix (SQLite, MySQL, Postgres); Jest and React Testing Library for frontend unit tests; Playwright for the create-source journey. The skills `frontend-testing-strategy` and `panel-testing-strategy` define frontend conventions.

**Target Platform**: Grafana server on Linux (in-process by default, with the SQLite default and the MySQL and Postgres matrix); browsers supported by Grafana's frontend.

**Project Type**: web application with a backend API and a frontend in the Grafana monorepo.

**Performance Goals**: 95% of valid deliveries visible within 5 s under 50 deliveries per second per instance (SC-002); 99% of valid deliveries acknowledged within 150 ms (SC-003); enrichment capped at 10 s per request (FR-034); a "finished" event ends its silence within 1 minute (SC-006).

**Constraints**: Ingest never waits on enrichment or on the worker. Tokens are sent only to allow-listed hosts (FR-032). No request to private, loopback or link-local addresses unless the instance allows it (FR-033). Secrets and route tokens never appear in logs or metric labels. Request body capped at 1 MiB. Per-source rate limit 600 per minute per instance (FR-018). Feature off by default in public preview (FR-056).

**Scale/Scope**: up to 100 sources per organization by default; any number of organizations via "Also post to"; 30-day Recently deleted retention; 20 commits enriched per event; delivery log retained 30 days (decision, see research R7).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified rules. There are therefore no constitution gates to evaluate. As a substitute, the repository's `AGENTS.md` and the guides it links are used as the gate set. The table records the check at each point.

| Gate (from `AGENTS.md` and linked guides) | Before research | After design | Notes |
|---|---|---|---|
| Follow existing patterns in surrounding code | Pass | Pass | Uses `apps/annotation` for the kind, `pkg/api/api.go` for an unauthenticated route, `pkg/services/ngalert` for silences, `pkg/services/annotations` for markers. |
| Tests for new functionality, with `synctest` for time | Pass | Pass | Test plan in research R10. |
| Keep changes focused | Pass | Pass with note | Three backend parts (app, domain, route) and one frontend area. Complexity is recorded below. |
| Separate PRs for frontend and backend | Pass | Pass | Backend and frontend PRs are separate (R12). |
| Security: no XSS, SQL injection or command injection | Pass | Pass with conditions | SQL via sqlstore parameters only. Delivery bodies and messages rendered as text, never as HTML. The "Copy as curl" command is built server-side and never contains the GitLab secret (contracts/change-events-read.md). |
| Metrics reviewed against `contribute/backend/instrumentation.md` | Pass | Pass | Full names, bounded labels, no source label (contracts/ingest.md). |
| Wire DI regenerated after service init changes | Pass | Pass | `make gen-go` is part of the backend PR. |
| Feature toggles regenerated | Pass | Pass | `make gen-feature-toggles` after adding `changeEvents`. |
| Unified storage compatibility | Pass | Pass | This feature adds an app kind and does not change `pkg/storage/unified/`. If that changes, the rules in `pkg/storage/unified/AGENTS.md` apply. |
| Comments only for non-obvious *why* | Pass | Pass | Enforced in review. |
| Documentation style and migration guide (FR-062) | Pass | Pass | Guide under `docs/`, written per `docs/AGENTS.md`. |
| No push without human approval | Pass | Pass | No push is part of this step. |

**Result**: PASS. No unjustified violations. The decisions flagged in research and data-model (re-enable, delivery retention, enrichment-error cache, the Argo CD copy-as-curl visibility, host allow-list defaults) are for review, not gate failures.

## Project Structure

### Documentation (this feature)

```text
specs/001-change-events/
├── spec.md              # Feature specification (speckit-specify)
├── plan.md              # This file (speckit-plan)
├── research.md          # Phase 0 output: decisions R1 to R12
├── data-model.md        # Phase 1 output: entities, storage, state transitions
├── quickstart.md        # Phase 1 output: end-to-end validation guide
├── contracts/
│   ├── ingest.md            # Public ingest route and its responses
│   ├── change-source-api.md # ChangeSource kind, operations, permissions
│   └── change-events-read.md # Reading changes: annotation, drawer, detail
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by speckit-tasks, not by this step
```

### Source Code (repository root)

The layout follows the existing Grafana structure: an App SDK app under `apps/`, domain logic under `pkg/services/`, the route under `pkg/api/`, the app registration under `pkg/registry/apps/`, and the frontend under `public/app/features/`.

```text
apps/changeevents/                       # new App SDK app (own Go module, like apps/annotation)
├── go.mod
├── Makefile
├── kinds/
│   ├── cue.mod/module.cue
│   ├── config.cue
│   ├── manifest.cue
│   └── changesource.cue                 # ChangeSource spec and status (CUE)
├── pkg/
│   ├── apis/changeevents/               # generated Go types and clients (make gen-apps)
│   └── app/
│       ├── app.go                       # managed kind, custom routes (rotate, test-event, restore)
│       ├── app_test.go
│       └── config.go
└── plugin/src/generated/                # generated frontend types (make gen-apps)

pkg/services/changeevents/               # domain logic
├── service.go                           # Wire provider, lifecycle
├── ingest/
│   ├── ingest.go                        # bounded read, format detection, auth, store, enqueue
│   ├── ratelimit.go                     # per-source token bucket (in-process)
│   └── *_test.go
├── formats/
│   ├── github.go                        # X-Hub-Signature-256, deployment_status, push
│   ├── gitlab.go                        # X-Gitlab-Token, deployment and push hooks
│   ├── argocd.go                        # user-agent and application object, route token
│   ├── generic.go                       # timestamp and signature, 5-minute window
│   └── *_test.go
├── auth/
│   ├── signature.go                     # constant-time HMAC and token checks, previous-secret overlap
│   └── *_test.go
├── worker/
│   ├── worker.go                        # queue consumer, pending-row fallback, retention pruning
│   └── *_test.go
├── events/
│   ├── write.go                         # annotation projection, sidecar, per-org fan-out
│   └── *_test.go
├── enrichment/
│   ├── enrich.go                        # commit and PR lookup, 10 s timeout, 20 commits, cache
│   ├── hostguard.go                     # allow-list, private and loopback address refusal (dialer)
│   └── *_test.go
├── windows/
│   ├── windows.go                       # open, extend, end, expire state machine
│   ├── silence.go                       # silence create and expire via MultiOrgAlertmanager
│   └── *_test.go
├── store/
│   ├── store.go                         # SQL access for delivery, event, window, enrichment cache
│   └── store_integration_test.go        # TestIntegration* for the SQL matrix
├── metrics/
│   └── metrics.go                       # grafana_change_events_* (instrumentation.md)
└── api/
    └── ingest_handler.go                # thin HTTP handler used by pkg/api

pkg/api/changeevents_ingest.go           # registers POST /api/change-events/ingest/... (no signed-in middleware)
pkg/api/changeevents_ingest_test.go

pkg/registry/apps/changeevents/          # app registration and authorization
├── register.go
└── authz.go                             # source-read and source-write (pattern: registry/apps/annotation/authz.go)

pkg/services/sqlstore/migrations/changeevents/
└── migrations.go                        # change_delivery, change_event, change_deployment_window, change_enrichment_cache

pkg/services/accesscontrol/...           # source-read, source-write and the two fixed roles

conf/defaults.ini                        # [change_events] section (limits and defaults, research R7)
pkg/services/featuremgmt/registry.go     # changeEvents toggle, public preview, default off

public/app/features/changeevents/        # frontend (separate PR)
├── sources/                             # list, recently deleted, source form, setup instructions
├── events/                              # event detail, raw delivery view, copy as curl
├── drawer/                              # Changes drawer next to the time picker
└── index.ts

public/app/features/dashboard/state/DashboardModel.ts                 # built-in Changes annotation (edit)
public/app/features/dashboard-scene/serialization/transformSaveModelSchemaV2ToScene.ts   # built-in (edit)
public/app/features/alerting/unified/RuleViewer.tsx                   # "Changes in the last 6 hours" panel (edit)
public/app/features/alerting/unified/components/silences/             # silence comment link (small edit)

docs/sources/                            # migration guide: replacing hand-built CI annotation and silence scripts (FR-062)
```

**Structure Decision**: Use the existing Grafana layering and keep the feature in three backend parts plus one frontend area. The App SDK app holds the configuration schema, which IaC and provisioning need (FR-005). The domain package holds all logic, so the HTTP handlers stay thin, as `AGENTS.md` requires. Operational records (deliveries, windows, cache) use SQL because they are high-volume, append-mostly and need to be cheap to write on the ingest path. Each part has the same name and is found in the same place as the code it resembles.

## Phases and pull request plan

Each step ships with its tests. Server-side changes land before any change that depends on them, following `pkg/storage/unified/AGENTS.md`.

1. **Backend PR 1 (foundation)**: feature toggle, `[change_events]` settings, SQL migrations, `apps/changeevents` kind and generated code, accesscontrol roles, app registration. No ingest yet. Wire regenerated.
2. **Backend PR 2 (ingest and events)**: formats, authentication, ingest route, delivery store, worker, annotation projection and sidecar, rate limit, metrics. Includes the test-event and raw-delivery read paths.
3. **Backend PR 3 (enrichment and quiet windows)**: enrichment with host guard and cache, deployment windows, silence create and expire, multi-org fan-out, Recently deleted purge worker.
4. **Frontend PR**: sources pages and form, setup instructions, event detail, raw delivery, copy as curl, Changes drawer, built-in annotation, alert rule panel, Silences link.
5. **Docs and e2e**: migration guide under `docs/`, Playwright journey for User Story 1.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Ingest latency under load misses SC-003 | Ingest does one insert and one enqueue. A benchmark runs in PR 2 at 50 deliveries per second. |
| The enrichment token reaches an unintended host (flagged in spec) | Host allow-list, empty by default, and the dialer guard on resolved addresses (R8). Security review before enabling enrichment tokens. |
| A "finished" event misses its silence and alerts stay quiet | The window stores the silence id. A failed expire is retried by the worker, and the window is marked for expiry. The metric for open windows shows any that stay open. |
| Argo CD route token appears in access logs (spec Assumption) | Stated in the setup instructions. Rotation changes it. Route tokens are not logged by Grafana. |
| The PRD and FR-049 conflict on deleted sources (flagged in spec) | Implemented as the spec's Assumption: disable stops writes, delete keeps accepting. Setup documentation says so. |
| Rate limit is per instance, not cluster-wide | Documented in research R7. The spec asks for an instance-wide default. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution is unfilled, so this table records the complexity added against the repository's own guidance, not constitutional violations.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| A new app module `apps/changeevents` | The source schema must be shared by UI, file provisioning and IaC (FR-005). | A hand-written REST API alone would need a second, hand-maintained schema for provisioning and IaC. |
| Two storage mechanisms (App SDK kind for sources; SQL tables for deliveries, windows, cache and event detail) | Sources are configuration. Deliveries and windows are high-volume records on the ingest path, where a storage-layer write would break the 150 ms goal (SC-003). | One mechanism for everything either breaks SC-003 or loses the typed schema. |
| A public, unauthenticated route (`/api/change-events/ingest/...`) | Tools authenticate with their own signatures and have no Grafana identity (FR-008). | An App SDK custom route assumes app authorization middleware, which ingest cannot use (research R3). |
| An in-process queue plus a `pending` fallback | Enrichment and annotation writes must not block the acknowledgement (R5). | Synchronous processing lets enrichment timeouts push acknowledgements past the tools' timeouts. |

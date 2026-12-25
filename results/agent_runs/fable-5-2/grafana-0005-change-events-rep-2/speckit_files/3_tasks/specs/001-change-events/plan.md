# Implementation Plan: Change Events

**Branch**: `001-change-events` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-change-events/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Organizations register **change sources**; GitHub, GitLab, Argo CD or any CI system posts deliveries
to a source's ingest URL; Grafana authenticates each delivery, normalises it into a change event and
shows it on dashboards, in Explore and beside alert rules, optionally enriched with commit and PR
details, optionally silencing alerts while a deploy runs, and optionally fanned out to other
organizations.

Technical approach (details in [research.md](./research.md)):

- A new backend domain service, `pkg/services/changeevents/`, following the layout of
  `pkg/services/correlations/`: REST management API, an unauthenticated ingest endpoint, SQL tables
  for sources, a durable delivery queue, restricted event detail and deploy windows, and a
  background worker.
- Events are written as organization annotations through the existing `annotations.Repository`,
  so retention, the annotations API and existing rendering apply. Anything not meant for every
  annotation reader (raw delivery, provider error text) is kept in a separate table behind
  `changesources:read`.
- Deploy windows use the existing alerting silence service; credentials use `secrets.Service`;
  enrichment uses `httpclient.Provider` with a host allow-list enforced at URL construction and at
  connection time.
- Frontend feature `public/app/features/change-events/` plus small integration points in the
  built-in Grafana data source, dashboard controls, Explore, the alert rule view and Silences.
- Everything is behind the `changeEvents` feature toggle. Backend and frontend ship as separate PRs.

## Technical Context

**Language/Version**: Go 1.27 (backend, per `go.mod`); TypeScript 6 / React 19 (frontend, Node per `.nvmrc`)

**Primary Dependencies**: Backend — Wire DI, `routing.RouteRegister`, `accesscontrol`, `annotations.Repository`, ngalert silence service, `secrets.Service`, `httpclient.Provider`, `remotecache`, `featuremgmt`, `golang.org/x/time/rate`, `hashicorp/golang-lru/v2` (all already in `go.mod`; no new modules). Frontend — Redux Toolkit / RTK Query, `@grafana/ui`, `@grafana/runtime`, `@grafana/scenes`, Emotion via `useStyles2`, `@grafana/i18n`

**Storage**: Grafana SQL database (SQLite / MySQL / PostgreSQL) through `db.DB`; six new tables via `pkg/services/sqlstore/migrations/`; existing `annotation` table through its repository; `remotecache` for the enrichment cache

**Testing**: Go `testing` with `testify`, `testing/synctest` for time-dependent logic (grace periods, timestamp window, deploy-window state, leases, rate limits), `TestIntegration*` for store tests on the database matrix; Jest + React Testing Library for frontend; Playwright for one end-to-end journey

**Target Platform**: Grafana server (Linux/macOS/Windows; single instance and HA) and supported browsers; OSS build, with enterprise consuming audit events

**Project Type**: Web application inside the existing monorepo (Go backend service + React frontend feature)

**Performance Goals**: 99% of accepted deliveries acknowledged in < 150 ms and visible within 5 s at a sustained 50 deliveries/s per instance (SC-002); enrichment requests time out at 10 s and never delay event visibility

**Constraints**: Delivery body ≤ 1 MB; ≤ 64 labels, ≤ 256 characters each; 600 deliveries/min per source and 100 sources per org by default; deploy window ≤ 2 h per extension and ≤ 24 h in total; annotation tag list ≤ `[annotations] tags_length`; no credential, token, secret URL part or delivery body in logs, traces, metrics, audit events or annotation data; feature inert when the toggle is off

**Scale/Scope**: Up to 100 sources per org, up to 100 target orgs per source, tens of deliveries per second per instance; about 14 REST routes, 6 tables, 4 metric families, one admin area (5 screens) and 5 integration points in existing screens

No item is left as NEEDS CLARIFICATION; all were resolved in [research.md](./research.md), with the
points still needing human confirmation listed there under "Open points for confirmation".

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or
gates. The gates below are taken from the repository's binding guidance (`AGENTS.md`,
`contribute/backend/instrumentation.md`) and from the spec's own non-negotiable outcomes.

| Gate | Source | Status before research | Status after design |
|---|---|---|---|
| Follow existing patterns in surrounding code | AGENTS.md | PASS — service modelled on `correlations`; provisioning on the data source provisioner | PASS |
| Business logic in `pkg/services/<domain>/`, DB via sqlstore, Wire DI regenerated | AGENTS.md | PASS | PASS |
| Tests for new functionality; `testing/synctest` instead of sleeps; `TestIntegration*` only for DB-matrix tests; frontend tests per `frontend-testing-strategy` | AGENTS.md | PASS — planned per component | PASS |
| Changes focused, no over-engineering | AGENTS.md | PASS — no new infrastructure, no new Go modules | PASS — see Complexity Tracking for the two justified additions |
| Separate PRs for backend and frontend | AGENTS.md | PASS — two delivery tracks | PASS |
| Prevent XSS, SQL injection, command injection | AGENTS.md | PASS — see Security design | PASS |
| Feature toggle defined in `featuremgmt` and generated | AGENTS.md | PASS | PASS |
| Metrics follow naming/registration conventions, bounded labels | instrumentation.md, FR-055 | PASS | PASS — [contracts/provisioning-and-config.md](./contracts/provisioning-and-config.md) |
| Comments only for non-obvious "why"; no links in comments | AGENTS.md | PASS (implementation rule) | PASS |
| No `git push` without human approval | AGENTS.md | PASS (process rule) | PASS |
| Unified storage two-way compatibility | AGENTS.md | N/A — `pkg/storage/unified/` is not touched | N/A |
| SC-003, SC-005, SC-006, SC-007 hold "through any interface" | spec | PASS — each has a server-side control and a test | PASS |

Result: no violations. Recommendation outside this step: run `/speckit-constitution` so later
steps have real gates.

## Security design

The spec's departures from the PRD (D1–D8) are all about who may write, mute and read. This table
fixes where each rule is enforced, so that tasks and reviews can check them one by one. Enforcement
is always on the server; UI behaviour (hidden buttons, filtered pickers) is convenience only.

| Rule | Enforced in | Proved by |
|---|---|---|
| A delivery is authenticated on its raw bytes before anything is parsed or stored; failures leave no trace (FR-020, SC-003) | `ingest` handler, fixed check order ([contracts/ingest-api.md](./contracts/ingest-api.md)) | table test over every format × {no auth, wrong auth, other format's auth, expired previous secret}; asserts no queue row, no annotation, no silence call, no HTTP call |
| Format recognition cannot weaken authentication; Argo CD exists only on its own secret URL (D1, FR-015, FR-019) | separate route and code path; standard route has no Argo CD branch | test: Argo-shaped unsigned requests on the standard URL → 401 for all source types |
| Source UID is not a credential | all three standard formats need the signing secret; Argo CD token is separate, random, and absent from tags, annotation data and read APIs | test scanning timeline, annotation and list/get responses for secret values |
| Disabled and deleted sources write nothing from the next delivery on (D2, FR-008, FR-009, SC-004) | state check at ingest **and** again in the worker before writing | test: delivery accepted, source disabled before processing → nothing written |
| Credentials revealed once, to writers only; never logged (D6, FR-004, SC-007) | distinct DTO types for read vs. create/rotate; path sanitiser for the Argo CD route in router log and tracing; feature logger takes no body/headers | handler tests per role; log-capture test asserting secrets absent |
| Immediate revocation at rotation (D8) | `revokePrevious` clears the previous credential in the same update | synctest over the 24 h boundary and the immediate case |
| Also post to needs write permission in each added org, checked on every save (D3, FR-041, SC-005) | `changeevents` service, not the handler, so provisioning is the only other path | tests: Viewer in C, non-member of C, nonexistent org, direct API call, unrelated edit keeping existing targets, service account |
| Processing writes only to orgs stored on the source (FR-044) | worker reads targets from the source row; the delivery schema has no org field | test with deliveries carrying org-like fields |
| Management calls cannot reach another org's source | every store query takes `(org_id, uid)` | integration test per route with a foreign UID → 404 |
| Raw delivery and provider error text only for source readers of the owning org (D5, FR-030, FR-037) | stored in `change_event`, never in annotations; dedicated endpoint checks permission and owning org | tests as Viewer, as admin of a target org, via `/api/annotations` |
| Copy as curl carries no secret and is safe to paste (FR-031) | generated on the server with shell quoting and placeholders | unit tests with quotes, newlines, `$()` and backticks in body and headers |
| Enrichment only reaches approved hosts; token never leaves them (D4, FR-035, FR-036, SC-006) | URL built from the approved entry; same-origin-only redirects; connection-time address check | tests with look-alike hosts, user-info tricks, redirects, rebinding resolver, loopback and link-local targets |
| Deploy windows never have empty or service-less matchers and never exceed 24 h (D7, FR-046, FR-050) | matcher builder returns an error; ceiling applied in the window transaction | state-machine tests under synctest |
| Sender text cannot become markup or script (FR-033) | server escapes annotation `text`; new UI renders text nodes; links filtered to http/https on write and on render | backend unit tests; RTL tests with HTML/JS payloads and `javascript:` links |
| Silences-page link cannot be spoofed into an external link | frontend builds an in-app route from a pattern-checked event UID | RTL test with a crafted `createdBy`/comment |
| Unauthenticated endpoint cannot be used to exhaust memory or CPU | body cap before read; limiters created only for existing sources, in bounded LRUs; failed-auth throttle before crypto | unit tests |
| SQL injection | parameterised queries through the session API only | code review; store tests with hostile names and labels |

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
│   ├── management-api.md
│   ├── read-api.md
│   └── provisioning-and-config.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/changeevents/
├── changeevents.go            # Service interface, ProvideService, route registration, toggle gate
├── models.go                  # Source, commands, DTOs (read DTOs carry no secret fields), errors
├── accesscontrol.go           # actions, fixed roles, evaluators
├── api.go                     # management handlers (+ swagger annotations)
├── api_read.go                # timeline and restricted delivery handlers
├── store.go                   # sources, hosts, targets (always keyed by org)
├── store_queue.go             # change_delivery: enqueue, claim, complete, purge
├── store_events.go            # change_event, change_event_target, change_deploy_window
├── credentials.go             # generation, encryption, rotation, constant-time verification
├── targets.go                 # Also post to permission check, picker, inbound view
├── ingest/
│   ├── handler.go             # fixed check order, responses, per-delivery log line
│   ├── auth.go                # GitHub / GitLab / Generic / Argo CD verification
│   └── limiter.go             # per-source rate limit, failed-auth throttle (bounded LRU)
├── formats/
│   ├── github.go  gitlab.go  argocd.go  generic.go   # pure mappers
│   └── labels.go              # merge, reserved prefix, limits, link and text sanitising
├── worker/
│   ├── worker.go              # background service: claim, process, cleanup sweeps
│   ├── annotate.go            # writes annotations per org with a service identity
│   └── curl.go                # shell-quoted Copy as curl text
├── enrichment/
│   ├── enricher.go            # commits → details, cache, concurrency bound
│   ├── hosts.go               # approved-host matching and URL construction
│   ├── client.go              # httpclient.Provider client, redirect and dial guards, error capture
│   └── github.go  gitlab.go   # provider API calls
├── deploywindow/
│   ├── window.go              # state machine, matcher builder, ceiling
│   └── silencer.go            # adapter interface over the alerting silence service
├── metrics.go
├── usagestats.go
└── changeeventstest/          # fakes for other packages' tests

pkg/services/provisioning/changesources/   # config reader, types, provisioner (+ testdata)
pkg/services/sqlstore/migrations/change_events_mig.go
pkg/setting/setting_change_events.go

# Existing backend files touched
pkg/services/featuremgmt/registry.go        # changeEvents toggle (then make gen-feature-toggles)
pkg/server/wire.go                          # providers (then make gen-go)
pkg/registry/backgroundsvcs/                # register the worker
pkg/services/provisioning/provisioning.go   # call the new provisioner
pkg/services/navtree/navtreeimpl/admin.go   # Administration → Change events
pkg/api/api.go                              # page routes for the admin area
pkg/middleware/loggermw/logger.go, pkg/middleware/request_tracing.go   # redact Argo CD token segment
pkg/services/sqlstore/migrations/migrations.go
pkg/services/ngalert/                       # small exported adapter for system-created silences
conf/defaults.ini, conf/sample.ini          # [change_events]
docs/sources/                               # feature, HTTP API, provisioning, configuration docs

public/app/features/change-events/
├── api/changeEventsApi.ts                  # RTK Query: sources, timeline, delivery
├── types.ts
├── admin/                                  # SourcesListPage, SourceForm, CredentialsReveal,
│                                           # RecentlyDeleted, InboundSources, SetupInstructions
├── components/                             # ChangeEventDetail, ChangesTimeline, ChangesDrawer,
│                                           # RawDeliveryPanel, SafeLink
├── hooks/                                  # useChangeEvents, usePermissions
└── utils/                                  # link safety, label formatting

# Existing frontend files touched
public/app/routes/routes.tsx                                   # admin routes behind the toggle
public/app/plugins/datasource/grafana/                         # annotation query type "Changes"
public/app/features/dashboard-scene/scene/                     # drawer entry in dashboard controls;
                                                               # default Changes annotation
public/app/features/explore/ExploreToolbar.tsx                 # drawer entry
public/app/features/alerting/unified/components/rule-viewer/   # "Changes in the last 6h" panel
public/app/features/alerting/unified/components/silences/      # link to the event
public/locales/en-US/grafana.json                              # via make i18n-extract
e2e-playwright/                                                # one journey: create source → test event → marker
```

**Structure Decision**: Existing monorepo layout — one new backend domain package under
`pkg/services/`, one new frontend feature directory under `public/app/features/`, plus the listed
touch points. Tests sit beside the code they cover (`*_test.go`, `*.test.tsx`), as elsewhere in the
repository. Sub-packages inside `changeevents` separate the parts with different trust levels
(unauthenticated `ingest`, outbound `enrichment`, alert-affecting `deploywindow`) so each can be
tested and reviewed in isolation.

## Delivery sequence

For `/speckit-tasks`; each step leaves the toggle-off product unchanged.

| Step | PR track | Content | Spec coverage |
|---|---|---|---|
| 1 | backend | toggle, settings, migrations, permissions and roles, source CRUD + lifecycle + credentials, management API, nav entry | US5, US1 (create), FR-001–FR-013, FR-052–FR-054 |
| 2 | backend | ingest endpoint, authentication, limits, formats, durable queue, worker writing annotations, test event, timeline and restricted-detail endpoints, metrics and log line, log/trace redaction | US1, US2 (API), US6, FR-014–FR-033, FR-055, FR-056 |
| 3 | backend | deploy windows | US4, FR-045–FR-051 |
| 4 | backend | enrichment | US3, FR-034–FR-039 |
| 5 | backend | Also post to, target-org picker, inbound view | US7, FR-040–FR-044 |
| 6 | backend | file provisioning, audit events, usage stats, cleanup sweeps, docs | US8, FR-010, FR-057, FR-058 |
| 7 | frontend | admin area (list, form, credentials reveal, lifecycle, recently deleted, inbound) | US1, US5, US6, US7 |
| 8 | frontend | Changes annotation query, drawer (dashboards, Explore), alert rule panel, event detail, Silences link, analytics, e2e | US2, US3, US4 |

Steps 3–6 depend only on 2 and can proceed in parallel; 7 needs 1; 8 needs 2.

## Risks

| Risk | Handling |
|---|---|
| Spec decisions D1–D8 and proposed limits were not confirmed by PM/engineering lead | Implemented as specified; listed as O1 in research.md for sign-off before GA |
| Argo CD secret in a URL leaks through infrastructure logs outside Grafana | Redacted inside Grafana, documented for operators, rotation with immediate revocation; header-based option proposed (O4) |
| Raw deliveries accumulate when annotation retention is unlimited | Noted (O5); cleanup follows annotation deletion; revisit before GA |
| Holder of source credentials can mute any service in all fed orgs (accepted in D7) | Off by default, capped windows, visible and removable silences, open-windows metric, docs warning |
| Private-network enrichment hosts vs. SSRF by org admins | Server-admin setting, default off (O3) |
| Per-instance rate limits in HA | Documented (O7) |
| Enterprise audit of request bodies could capture `enrichmentToken` | Audit event carries field names only; flagged for the enterprise repository |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two additions go beyond the minimum the spec names and are recorded here for
transparency:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `change_event` table next to annotations | Annotation `data` is readable by every annotation reader and is copied to target orgs; raw deliveries and provider error text must not be (FR-030, FR-037) | Storing them in annotation `data` would expose them to all viewers in all target orgs |
| Setting `enrichment_allow_private_networks` (not in FR-054) | Without it, either self-managed hosts on private networks cannot be enriched, or any org admin can make the server call internal addresses and read part of the reply | Always allowing is an SSRF path; always denying breaks the self-managed use case in FR-035 |

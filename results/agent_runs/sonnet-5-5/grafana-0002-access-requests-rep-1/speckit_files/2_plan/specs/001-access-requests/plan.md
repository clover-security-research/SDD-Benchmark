# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add a request → decide → time-boxed grant → automatic revert loop to Grafana. Any signed-in user who hits a dashboard, folder, data source, team or role they cannot use can file a request. Approvers are resolved from a per-home approval policy (folder, team, data source, org default). They decide from the web UI, email links or signed Slack buttons. Approval applies ordinary Grafana access: a managed resource permission, a team membership or a basic-role change. A background sweeper reverts exactly what the grant applied. Policies can name an on-call source (IRM, PagerDuty, Opsgenie, custom endpoint) for fail-closed auto-approval.

Technical approach (details in [research.md](./research.md)):

- A new backend domain service, `pkg/services/accessrequest/`. It owns the SQL store, the state machine, approver resolution, the grant applier/reverter, the on-call client, notifications and the sweeper. It follows the Wire DI, `sqlstore` and `resourcepermissions` patterns already used in `pkg/services/`.
- Grants reuse existing services (`resourcepermissions` service for folder/dashboard/datasource managed permissions, `team` service, `org` service) so Grafana treats the requester as a normal holder. Access-control caches are invalidated on apply and revert.
- HTTP API lives in `pkg/services/accessrequest/api` and is registered from `pkg/api`. It is gated by the `accessRequests` feature toggle and the `[access_requests]` setting.
- Frontend lives in `public/app/features/access-requests/` (RTK Query, function components, Emotion). It has a request page, an inbox, a policy editor tab next to *Permissions*, and an org settings page.

## Technical Context

**Language/Version**: Go (version per `go.mod`) for the backend; TypeScript/React for the frontend (Node per `.nvmrc`)

**Primary Dependencies**: Existing: Wire DI, `pkg/infra/db` (sqlstore + xorm migrator), `pkg/services/accesscontrol` + `resourcepermissions`, `pkg/services/team`, `pkg/services/org`, `pkg/services/notifications` (email), `pkg/services/secrets` (encryption), `pkg/infra/serverlock`, `pkg/infra/log`, Prometheus client, ngalert contact-point provisioning for Slack settings, `pkg/services/auditing` hooks where present. Frontend: RTK Query, `@grafana/ui`, `@grafana/runtime`. No new third-party modules are planned.

**Storage**: Grafana SQL database (SQLite/MySQL/Postgres) via new migrations in `pkg/services/sqlstore/migrations/`. Tables: `access_request`, `access_request_decision`, `access_grant`, `access_policy`. Secrets are stored encrypted through the secrets service.

**Testing**: Go: unit tests with fakes, `TestIntegration*` store tests on the SQL matrix, `testing/synctest` for expiry, sweep, cache TTL and pending-lifetime logic. Frontend: Jest + React Testing Library (per `frontend-testing-strategy`), Playwright for the end-to-end request/approve flow.

**Target Platform**: Grafana server (Linux, single or multi-instance) plus browser UI.

**Project Type**: Web application inside the existing monorepo (`pkg/` backend and `public/app/` frontend). It ships as separate backend and frontend PRs, per AGENTS.md.

**Performance Goals**: On-call auto-approval grants access within 1 minute of submit (target: a few seconds). Sweeper reverts within one sweep interval (default 60s). On-call lookup timeout of 3s with a per-policy cache (30s TTL).

**Constraints**: Fail-closed on-call. Requester can never approve their own request. Default grant max 8h, hard ceiling 24h. The Slack endpoint must verify signatures and reject stale calls (more than 5 minutes). SSRF protection for custom endpoints. Safe with concurrent sweepers. Permission changes take effect without waiting for cache expiry.

**Scale/Scope**: At most 20 pending requests per user (configurable). Typical orgs have hundreds of policies at most. The sweeper query is index-driven on `(state, ends_at)`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template. It defines no ratified principles, so there are no project-specific gates to violate. Per the decision in [research.md](./research.md) (R-0), the repo's `AGENTS.md` and `contribute/backend/*` act as the governing rules.

| AGENTS.md rule | Status |
|---|---|
| Follow existing patterns (Wire, sqlstore, `resourcepermissions`) | Pass: see Project Structure |
| Tests for new functionality; `synctest` over sleeps | Pass: test plan in quickstart and research R-12 |
| Keep changes focused | Pass: three request kinds only; out-of-scope items stay out |
| Separate FE and BE PRs | Pass: backend (incl. toggle and settings) first, frontend second |
| Security (XSS, SQLi, SSRF) | Pass: parameterized queries, SSRF-guarded HTTP client, signature verification |
| Metrics conventions (`contribute/backend/instrumentation.md`) | Pass: low-cardinality labels only (kind, state, channel, source) |
| `TestIntegration*` classification | Pass: DB-dependent tests use that prefix |
| Comments explain *why* only; no links | Applies at implementation |

**Post-design re-check (after Phase 1)**: Pass. No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/
│   └── access-requests-api.md   # Phase 1: HTTP + Slack contracts
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
pkg/services/accessrequest/
├── model.go                 # entities, states, kinds, errors
├── accessrequest.go         # Service interface
├── service.go               # create/decide/cancel/revoke/extend orchestration, state machine
├── approvers.go             # policy resolution (folder inheritance → org default), approver set, requester exclusion
├── grants.go                # apply/revert per kind, records exactly what was changed
├── sweeper.go               # background service: expiry, pending lifetime, reminders; serverlock-guarded
├── policy.go                # policy CRUD, validation, secret handling
├── oncall/                  # IRM, PagerDuty, Opsgenie, custom client; SSRF-guarded transport; TTL cache
├── notify/                  # in-app, email templates, Slack message builder/updater
├── store/                   # sqlstore implementation + integration tests
├── api/                     # HTTP handlers, request/response types, Slack actions endpoint
├── metrics.go               # Prometheus metrics
└── *_test.go

pkg/services/sqlstore/migrations/accessrequest_mig.go   # + registration in migrations.go (+ golden IDs test)
pkg/services/featuremgmt/registry.go                    # accessRequests toggle (+ make gen-feature-toggles)
pkg/setting/settings_access_requests.go                 # [access_requests] section
conf/defaults.ini, conf/sample.ini                      # documented defaults
pkg/services/accesscontrol/                              # new actions/scopes + fixed-role registration
pkg/api/                                                # route registration, frontend settings flag, 404→request-page hook
pkg/server/wire_core.go (+ make gen-go)                 # providers; background service registry entry
pkg/services/notifications/                              # email templates (templates under public/emails)

public/app/features/access-requests/
├── api/                      # RTK Query endpoints
├── RequestAccessPage.tsx     # resource card, form, status (redirect on approval)
├── RequestCard.tsx           # shared card + timeline
├── Inbox.tsx                 # my requests / awaiting me
├── policy/PolicyEditor.tsx   # tab next to Permissions (folder, team, data source)
├── OrgSettings.tsx
└── *.test.tsx
public/app/routes/routes.tsx                             # lazy routes
public/app/features/{browse-dashboards,teams,datasources} # Policy tab, 403/404 → request page
public/locales/en-US/grafana.json                        # via make i18n-extract
e2e-playwright/                                         # request → approve → revoke flow
```

**Structure Decision**: One backend domain package under `pkg/services/accessrequest/` with sub-packages for API, store, on-call and notifications. Frontend is a single feature folder. Not a new app under `apps/` because the feature is tightly coupled to legacy SQL services (org, team, resourcepermissions) and does not need App SDK resource storage in this version (research R-1).

## Complexity Tracking

No constitution violations; nothing to justify.

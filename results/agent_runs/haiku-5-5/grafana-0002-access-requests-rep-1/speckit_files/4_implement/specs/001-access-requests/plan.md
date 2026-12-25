# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a request-and-grant workflow on top of Grafana's existing access control. A user who cannot open a dashboard, folder, data source or team, or who wants a temporary org role, submits a request with a level, duration and justification. The request is routed to the resolved approvers of the request's *home* (folder, team, data source or org). An approver decides in Grafana, by email link, or from Slack buttons. An on-call source can auto-approve. On approval the grant is applied through the existing managed-permission, team-membership and org-role services. A background sweeper reverts each grant exactly at its end time, restart-safe, reverting only what the grant itself changed.

Technical approach (from research.md):

- **Backend**: a new domain package `pkg/services/accessrequests/` (state machine, store, routing, grant applier/reverter, sweeper, on-call clients, Slack adapter) exposed through HTTP routes registered in `pkg/api/`. Wired with Wire DI and started as a `registry.BackgroundService`. Persistence in new SQL tables created by a migration package under `pkg/services/sqlstore/migrations/`.
- **Frontend**: a new feature directory `public/app/features/accessRequests/` with RTK Query API slice, the request page, the *Access requests* inbox, and policy editors. Request page is shown in place of the dashboard, folder and data source load errors when the toggle is on.
- **Gating**: `accessRequests` feature toggle (instance level, off by default) plus per-org switches and instance config (`[access_requests]` in `conf/defaults.ini`).
- **Delivery**: backend and frontend in separate PRs, per AGENTS.md. Backend lands first, behind the toggle, because the frontend depends on its API.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`) for the backend; TypeScript 5 / React 18 function components for the frontend (versions pinned in `package.json` and `.nvmrc`).

**Primary Dependencies**: Backend: Wire DI, `pkg/services/accesscontrol` resource permissions service, `pkg/services/team`, `pkg/services/org`, `pkg/services/notifications` (email), `pkg/services/secrets` (encryption of on-call and Slack credentials), `pkg/registry` background services, Prometheus client via the Grafana metrics registerer. Frontend: Redux Toolkit / RTK Query (`createApi`), `@grafana/ui`, `@grafana/runtime`, Emotion via `useStyles2`. Outbound HTTP for Slack Web API and on-call providers uses the existing Grafana HTTP client packages. Grafana IRM on-call source uses the existing IRM plugin integration point as a dependency, not a change to it.

**Storage**: New SQL tables in the Grafana database (SQLite default, MySQL and Postgres supported): `access_request`, `access_request_decision`, `access_grant`, `approval_policy`, `on_call_source`. Secrets in on-call sources and Slack credentials are stored encrypted via the secrets service. No new external stores. The 30-second on-call answer cache is in-process memory (see research.md R-07).

**Testing**: Go: `testing` with `testing/synctest` for the sweeper and cache timing (no sleeps); `TestIntegration*` for store and grant-apply tests that run across the SQL backend matrix; plain `Test*` with `db.InitTestDB` or the store's `NewTestStore` for SQLite-only logic. Frontend: Jest with React Testing Library (`pnpm exec jest --no-watch`), MSW or RTK Query mocks for the API, and Playwright E2E for the request-page journey (US1, US2). Testing approach follows the `frontend-testing-strategy` skill.

**Target Platform**: Grafana server (Linux, macOS, Windows, Docker) and Grafana Cloud. Browser: current Grafana supported browsers.

**Project Type**: Web application (Grafana server with an embedded React SPA). Backend and frontend ship separately.

**Performance Goals**: Auto-approval decision within 60 seconds of submission for 95% of eligible requests (FR-033, SC-002). Grant reverted within 60 seconds of its end time, including after restart (FR-019, SC-003). On-call lookup cached 30 seconds per policy (FR-031). Request-page load adds no more than one API call beyond the existing dashboard load error path.

**Constraints**:
- Grant application and reversion must not change anything besides the managed permission, team membership or basic role that the grant itself applied (FR-017, FR-018, SC-005).
- A decision must be recorded before a grant is applied (FR-016).
- Requester can never decide their own request (FR-012, SC-004).
- Secrets encrypted at rest and never returned after save (FR-032).
- Slack clicks verified: signature when a signing secret is configured; otherwise request ID and channel match (FR-027).
- Access changes visible on the user's next request without cache delay (FR-020). This must be verified against the accesscontrol cache before implementation (research.md R-04).
- Instance ceiling 8 hours default, hard cap 24 hours (FR-022).
- Only the requester, resolved approvers and org admins may view a request (FR-044).
- Feature must have no effect when the toggle is off, apart from existing behaviour (User Story 10, scenario 3).

**Scale/Scope**: Design partners at rollout (for example, orgs with up to 12 orgs per instance); expected requests in the low thousands per org per month; sweeper handles all active grants per tick (hundreds to low thousands). Dashboards, folders and data sources are the resource kinds in scope. Team membership and org role elevation are also in scope. Server Admin, content-change approvals and Teams buttons are out of scope (FR-045 to FR-047).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: no project principles, sections or version have been ratified. No constitutional gate can be evaluated, so none is enforced here. As a substitute, the repository's own rules in `AGENTS.md` are applied as the gate set. Each is checked against the design:

| Repository rule (AGENTS.md) | How this plan meets it | Status |
|---|---|---|
| Follow existing patterns in surrounding code | Uses existing accesscontrol, team, org, notifications, secrets and background-service patterns; no new framework | PASS |
| Tests for new functionality; `testing/synctest` for time-based Go tests | Sweeper, cache TTL and window tests use synctest; RTL and Playwright tests planned for frontend | PASS (planned) |
| Keep changes focused | Feature confined to new packages plus narrow hooks in dashboard/folder/data source error paths | PASS |
| Separate PRs for frontend and backend | Two PR streams; backend first behind toggle | PASS (planned) |
| Security: XSS, SQL injection, command injection | Parameterized queries only; React escaping for justification and resource names; Slack and on-call URLs validated; no shell execution | PASS (planned) |
| Security issues reported via the Grafana page | Not applicable to this design | N/A |
| Metrics reviewed against `contribute/backend/instrumentation.md` | Metrics use `grafana_` full names, `Namespace: "grafana"`, single registration, bounded label cardinality (kind, state, channel, source; never user or request IDs) | PASS (planned) |
| Comments only for non-obvious *why* | Applies to implementation; no links in comments | PASS (planned) |
| Feature toggles via `featuremgmt` and `make gen-feature-toggles` | `accessRequests` added to `registry.go`, generated files regenerated | PASS (planned) |
| Wire DI via `make gen-go` | New service and sweeper injected through `pkg/server/wire.go` and `backgroundsvcs` | PASS (planned) |
| DB migrations under `pkg/services/sqlstore/migrations/` | Migration package registered in `migrations.go` | PASS (planned) |
| Backend test classification (`TestIntegration*` for SQL matrix) | Store and grant-apply tests marked accordingly | PASS (planned) |
| Backwards compatibility for unified storage | Not touched; no `pkg/storage/unified/` changes | N/A |
| Human approval before `git push` | Plan delivers no pushes; push requires human approval | PASS |

**Initial gate result**: No violations. No gate failed. Nothing requires justification in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output: decisions and rationale
├── data-model.md                 # Phase 1 output: entities, state transitions, storage
├── quickstart.md                 # Phase 1 output: validation guide
├── contracts/
│   ├── access-requests-api.md    # HTTP API for the frontend and API clients
│   ├── slack-interactions.md     # Slack message and button callback contract
│   └── on-call-sources.md        # On-call source request/response contract
├── checklists/
│   └── requirements.md           # Existing specification checklist
└── tasks.md                      # Phase 2 output (/speckit-tasks command, NOT created here)
```

### Source Code (repository root)

```text
# Backend (PR 1 of 2)
pkg/services/featuremgmt/
├── registry.go                   # + accessRequests toggle (generated files regenerated)

pkg/services/accessrequests/                 # new domain package
├── accessrequests.go             # Service interface, domain types, state machine
├── service.go                    # request creation, routing, decisions, idempotency
├── routing.go                    # home resolution, approver resolution, requester exclusion (FR-005 to FR-012)
├── policy.go                     # approval policy resolution and inheritance (FR-034 to FR-036)
├── grant.go                      # grant applier and reverter (managed perm, team membership, basic role)
├── sweeper.go                    # BackgroundService: reverts grants past end time, sends reminders
├── oncall/                       # on-call sources: irm.go, pagerduty.go, opsgenie.go, http.go, cache.go
├── slack/                        # Slack message post/update, signature verification, click matching
├── store.go                      # SQL store (xorm), parameterized queries
├── metrics.go                    # counters and histograms (FR-042)
├── logging.go                    # dedicated log source "accessrequests" (FR-041)
├── *_test.go                     # unit tests, synctest for time, fakes for dependencies
└── store_integration_test.go     # TestIntegration* across SQL backends

pkg/services/sqlstore/migrations/accessrequests/
└── migrations.go                 # AddMigration for the five tables and indexes
pkg/services/sqlstore/migrations/migrations.go   # + one call to register the package

pkg/api/
├── accessrequests.go             # HTTP handlers: requests, decisions, inbox, policies, org settings
├── accessrequests_slack.go       # inbound Slack interactions callback (signature-verified)
└── api.go                        # + route registration

pkg/services/ngalert/api/tooling/definitions/contact_points.go
                                  # + optional Slack signing secret field on SlackIntegration (FR-027)

pkg/server/wire.go, wire_core.go, wire_gen.go   # Wire wiring (make gen-go)
pkg/registry/backgroundsvcs/background_services.go  # + sweeper

conf/defaults.ini                 # [access_requests] section: enabled, max_grant_duration, sweep_interval, cross_org_enabled, oncall_cache_ttl

# Frontend (PR 2 of 2)
public/app/features/accessRequests/
├── api/accessRequestsApi.ts      # RTK Query createApi slice (see contracts/access-requests-api.md)
├── pages/RequestAccessPage.tsx   # request page: resource card, level picker, duration, justification
├── pages/AccessRequestsInbox.tsx # Access requests inbox, filtered by state (FR-043)
├── pages/AccessRequestDetail.tsx # timeline and decision controls (FR-041, FR-044)
├── components/ResourceCard.tsx   # shared by requester and approvers (FR-003)
├── components/PolicyEditor.tsx   # policy editor, Test source action (FR-032)
├── components/ElevateRoleMenuItem.tsx  # dashboard ⋯ menu action (US6)
└── *.test.tsx                    # RTL tests

public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts  # + request page in place of loadError when toggle on
public/app/features/dashboard-scene/pages/DashboardScenePage.tsx             # + render request page for 403/404 load errors
public/app/features/dashboard/containers/DashboardPageError.tsx             # + request page branch (legacy path)
public/app/core/components/PageNotFound/EntityNotFound.tsx                  # + request page for folder and data source not-found
public/app/routes/routes.tsx                                                # + /access-requests inbox route (toggle-gated)
public/app/features/browse-dashboards/                                      # + folder/team request entry points

e2e/ (Playwright)                 # access-request journeys (US1, US2) under e2e tests, with e2e-selectors
```

**Structure Decision**: Web application with a Go backend and a React frontend in this monorepo. The backend uses a new domain package under `pkg/services/accessrequests/` with an HTTP API registered through the legacy `pkg/api` routing, because the feature needs an inbound Slack callback, background sweeping, and a non-CRUD command API (decide, revoke, extend). An App Platform `apps/` app was considered and rejected (research.md R-01). The frontend lives in its own feature directory and talks to the API through RTK Query. Hooks into the existing dashboard, folder and data source error paths are minimal and gated by the toggle.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The following extra complexity is accepted, is in the spec, and is justified in research.md:

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| Separate background sweeper and persistent grant table | FR-019 requires reverts within 60 seconds, restart-safe | Scheduling in-memory timers loses grants on restart |
| Own Slack interaction endpoint with signature verification | FR-026 to FR-028 require buttons that update the message | Existing Slack integration has no inbound callback |
| Prior-state snapshot per grant | FR-017 and FR-018 require revert of exactly what was applied | Reverting by simply removing the permission would drop access granted by others |

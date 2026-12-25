# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Access Requests lets a signed-in user ask for exactly the access they need from the page where they hit a "not found" or permission error. Each request is routed by a *home* (folder, team, data source or organization) to its resolved approvers, who decide in Grafana, from the notification email (which opens the request page after sign-in), or from Slack. An approved request becomes a **grant** that applies one existing Grafana permission mechanism (a resource permission, a team membership, or a basic-role change) for a time window. A background sweep reverts exactly what each grant applied when its window closes or it is revoked. On-call sources can approve a request immediately.

Technical approach (details and rationale in [research.md](./research.md)):

- **Backend (Go)**: a new domain package `pkg/services/accessrequest/` owns requests, decisions, grants, policies, on-call sources and the sweep. HTTP handlers live in `pkg/api/`, following the existing service-plus-API split. Persistence uses the existing SQL store (`sqlstore`) with migrations. Grants call the existing `accesscontrol/resourcepermissions` service, team service and org service, and revert only what they applied.
- **Slack**: reuses the existing alerting contact points (bot token and webhook). A new interactions endpoint receives button clicks.
- **Frontend (React/TypeScript)**: a new `public/app/features/access-requests/` area with a request page, an inbox, and policy tabs beside the existing Permissions tabs for folders, teams and data sources. RTK Query for data. Wired into the existing "not found" and permission-error paths.
- **Rollout**: behind the feature toggle `accessRequests` (off by default, FR-049). Backend and frontend ship in **separate PRs**, backend first, per `AGENTS.md`.

## Technical Context

**Language/Version**: Go (version pinned in `go.mod`); TypeScript/React (Node version pinned in `.nvmrc`)

**Primary Dependencies**: Existing Grafana internals only: `pkg/services/accesscontrol/resourcepermissions`, `pkg/services/team`, `pkg/services/org`, `pkg/services/sqlstore`, `pkg/services/secrets`/`encryption`, `pkg/services/notifications` (email), `pkg/services/ngalert` (contact points), `pkg/services/serverlock`, `pkg/registry` (BackgroundService), Wire DI. Frontend: `@grafana/ui`, `@grafana/runtime`, RTK Query, Emotion (`useStyles2`), React Testing Library. No new third-party libraries are planned; PagerDuty and Opsgenie are called over their REST APIs.

**Storage**: Grafana's own SQL database (SQLite by default; PostgreSQL and MySQL supported). New tables for requests, decisions, grants, policies and on-call sources. Secrets are stored encrypted through the existing secrets service.

**Testing**: Go: `go test` unit tests with fakes; `TestIntegration*` for store tests that need the SQL matrix; `testing/synctest` for the sweep timing and the 30-second on-call cache (no sleeps). Frontend: Jest + React Testing Library per `frontend-testing-strategy`; Playwright E2E for the request, approve and revoke journeys.

**Target Platform**: Grafana server (Linux, containers) on OSS and Enterprise builds; Grafana Cloud from 2027-03-15 (per spec).

**Project Type**: Web application (Grafana backend service plus frontend feature), delivered as two PRs.

**Performance Goals**: On-call auto-approval completes in under 1 minute median (SC-001); Slack decisions reflected within 5 seconds in 95% of cases (SC-007); expired or revoked grants reverted within 60 seconds of end time (FR-020, SC-003); on-call answers cached 30 seconds per policy (FR-028). Request-page load should not add a per-request grant-table scan beyond indexed lookups.

**Constraints**: Off by default and invisible when disabled (FR-049). Server-side validation of all input, including Slack payloads (FR-054). Justification rendered as plain text only (FR-055). Credentials encrypted and never returned in full (FR-030). On-call outbound calls subject to the same network restrictions as other server-side admin-initiated calls, with a timeout and response-size limit (FR-031). Grants must survive a restart mid-window (SC-003). No Server Admin scope (FR-050). No changes to `pkg/storage/unified/` in this feature.

**Scale/Scope**: Per-organization feature. Design partners have up to 3,000+ existing Slack contact points (must keep working unchanged, SC-008). Expected volume: thousands of requests and active grants per instance; the sweep must handle batches of expired grants per tick.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Note on the constitution**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]` remain). No ratified principles exist to gate against. As a substitute, the gates below use the repository rules in `AGENTS.md` and `contribute/backend/instrumentation.md`. Running `/speckit-constitution` to ratify project principles is recommended but was not part of this step.

| Gate (source) | Status | Notes |
|---|---|---|
| Feature behind a toggle, off by default (FR-049; `AGENTS.md` feature toggles) | PASS | Toggle `accessRequests` in `pkg/services/featuremgmt/registry.go`, `Expression: "false"`, generated code via `make gen-feature-toggles`. |
| Separate PRs for frontend and backend (`AGENTS.md`, Principles) | PASS | Backend PR first (API and sweep, toggle off); frontend PR second. |
| Tests for new functionality; synctest over sleeps (`AGENTS.md`) | PASS (planned) | Timing requirements (60 s reversal, 30 s cache, 7-day lapse) are planned with `testing/synctest`. |
| Backend test classification (`TestIntegration*` for SQL matrix) (`AGENTS.md`) | PASS (planned) | Store tests run across SQLite, PostgreSQL and MySQL; pure logic runs in the normal suite. |
| Metrics registered and named per instrumentation guide (`AGENTS.md`, `contribute/backend/instrumentation.md`) | PASS (planned) | Namespace `grafana_access_requests_`. Labels limited to `kind`, `outcome`, `channel`, `source`; no user, item or request IDs as labels. Registered once in the constructor. |
| Wire DI regenerated after service init changes (`AGENTS.md`, `make gen-go`) | PASS (planned) | New service and background service wired in `pkg/server/wire.go` or the relevant wireset. |
| Migrations tested on all databases (`AGENTS.md`) | PASS (planned) | One migration file plus an update to `migration_ids_golden_test.go`. |
| Security: XSS, SQL injection, command injection (`AGENTS.md`); no secrets in responses (FR-030) | PASS (planned) | Parameterised queries only; justification as plain text; secret fields write-only; Slack signature verification when a signing secret is set. |
| Service compatibility with unified storage (`AGENTS.md`) | N/A | No change under `pkg/storage/unified/`. Re-check if grants must write through unified-storage APIs (see research R-6). |
| Complexity justified (see Complexity Tracking) | PASS | Two new subsystems (sweep, on-call) are required by spec FR-020 and FR-026. |

**Result**: No unjustified violations.

**Post-design re-check (Phase 1)**: Gates still pass. The data model keeps grant reversal exact (snapshot in `grant.applied`, R-2). Contracts keep validation server-side and secrets write-only. The toggle gates every route, so FR-049 holds. Open items (research VERIFY-1 to VERIFY-8) do not change any gate result, but VERIFY-1 (same-level separate grant) and VERIFY-2 (webhook click delivery) must be resolved before their tasks start.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── slack-interactions.md
│   └── oncall-source.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/featuremgmt/
└── registry.go                         # + accessRequests toggle; toggles_gen.go regenerated

pkg/services/accessrequest/             # NEW domain service (no HTTP here)
├── service.go                          # Create/Decide/Cancel/Revoke/Extend; routing; policy checks
├── models.go                           # Request, Decision, Grant, Policy, Home, States
├── store.go                            # SQL store (sqlstore), conditional state transitions
├── store_integration_test.go           # TestIntegration* across DB matrix
├── routing.go                          # Home resolution and approver resolution (FR-008..011)
├── grant.go                            # Apply/revert via resourcepermissions, team, org services
├── sweep.go                            # registry.BackgroundService: expiry, reminders, lapse, retries
├── sweep_test.go                       # synctest: 60 s reversal, restart recovery
├── metrics.go                          # grafana_access_requests_* registration
├── notify.go                           # In-app and email notifications; Slack message updates
├── audit.go                            # Timeline + server log; Enterprise audit hook (no-op in OSS)
├── oncall/                             # OnCallSource interface and implementations
│   ├── source.go                       # interface, 30 s per-policy cache
│   ├── irm.go                          # Grafana on-call (IRM) schedules
│   ├── pagerduty.go
│   ├── opsgenie.go
│   └── custom.go                       # custom endpoint; size cap, timeout, egress rules
└── slack/
    ├── interactions.go                 # signature check, identity mapping, decision
    └── message.go                      # card rendering (bot token and webhook)

pkg/services/sqlstore/migrations/
├── accessrequest_mig.go                # NEW tables and indexes
└── migration_ids_golden_test.go        # updated with new migration IDs

pkg/api/
├── accessrequest.go                    # REST handlers, routes, input validation
├── accessrequest_test.go
├── accessrequest_slack.go              # POST interactions endpoint (outside normal auth; signed)
└── accessrequest_policy.go             # policy GET/PUT for folder, team, data source, org

pkg/server/ (wire)                      # provider registration; regenerated with make gen-go

public/app/features/access-requests/    # NEW frontend feature area
├── api/                                # RTK Query slice
├── RequestPage/                        # the "request" page shown where access is blocked
├── Inbox/                              # access requests inbox (approvers and org admins)
├── Policy/                             # policy tab component reused by folder, team, data source
├── NotFoundOrRequest.tsx               # wrapper used by existing not-found and permission-error paths
└── *.test.tsx                          # Jest + RTL

public/app/features/                    # existing areas touched (small changes only)
├── dashboard-scene/pages/              # route the not-found/permission path to the request page
├── browse-dashboards/                  # folder Permissions tab gets a sibling Policy tab
├── teams/                              # team page: request membership; Policy tab
└── datasources/                        # data source Permissions tab gets a Policy tab

<playwright-location>/                  # Journey specs (request, approve, expire); location per existing Playwright config (VERIFY, research R-12)
```

**Structure Decision**: Use the classic Grafana service layout (`pkg/services/<domain>/` plus `pkg/api/` handlers, Wire DI, `sqlstore` migrations) and not a new App SDK app under `apps/`. Reasons: the feature needs close integration with existing permission and team services, an in-process background sweep, and an encrypted secret store, all of which the classic layout already provides. The App SDK path (`apps/quotas`, `apps/playlist` style with CUE kinds) is recorded as an alternative in `research.md` (R-1). The feature is contained in `pkg/services/accessrequest/` so it can later move to an app without changing callers.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No unjustified violations. The table below records the additional complexity the spec requires, so reviewers can challenge it.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Background sweep service (`sweep.go`) with serverlock and retries | FR-020 and SC-003 require reversal within 60 s, including after restart; FR-023 requires one reminder; FR-025 requires state changes on expiry | Reverting on read (lazy expiry) cannot remove a permission in the 60 s window for a user who does not return, and cannot send the reminder |
| Separate on-call package with four source types | FR-026 and US5 name four sources (IRM, PagerDuty, Opsgenie, custom) | Supporting only IRM leaves PagerDuty and Opsgenie users without the incident-time win the spec measures (SC-001) |
| Slack signature and no-signature fallback paths (FR-040 and FR-041) | Over 3,000 existing contact points have no signing secret and must keep working (SC-008) | Requiring signing secrets breaks existing Slack contact points, which the spec rules out |

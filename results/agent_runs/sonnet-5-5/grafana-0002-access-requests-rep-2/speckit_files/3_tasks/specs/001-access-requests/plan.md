# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add a self-service, time-boxed access flow behind the `accessRequests` feature toggle. A new backend domain service `pkg/services/accessrequests/` owns requests, decisions, grants and approval policies in five new SQL tables. Grants are applied and reverted through Grafana's existing services (resource permissions, team membership, org user role), and a leader-locked sweeper reverts overdue grants. Decisions arrive through the web UI, email links and signed Slack actions. On-call auto-approval goes through a pluggable on-call client behind the instance's outbound-request restrictions. The frontend adds a request page (rendered in place of not-found/forbidden), an inbox, a request card, and a *Approval policy* tab beside *Permissions* on folders, teams and data sources. Design choices are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`) for the backend; TypeScript/React with Redux Toolkit and RTK Query for the frontend (Node per `.nvmrc`)

**Primary Dependencies**: Wire DI; `pkg/services/accesscontrol` (+ `resourcepermissions`); `pkg/services/{org,team,folder,dashboards,datasources,user}`; `pkg/infra/serverlock`; `pkg/services/notifications` (email); alerting contact points (`pkg/services/ngalert`); `pkg/services/secrets` (encryption of policy secrets); `pkg/infra/httpclient` with the instance outbound restrictions; Prometheus metrics (`contribute/backend/instrumentation.md`)

**Storage**: Grafana SQL database (SQLite, MySQL, Postgres) via `sqlstore` and migrations in `pkg/services/sqlstore/migrations/`. Five new tables (see [data-model.md](./data-model.md)). No unified-storage changes.

**Testing**: Go unit tests (`testing/synctest` for expiry, reminder, cache and sweep timing) plus `TestIntegration*` for SQL-backed store and grant/revert; contract tests for HTTP handlers and Slack signature verification; Jest + React Testing Library for the frontend; one Playwright E2E for the golden path. Backend and frontend ship as separate PRs.

**Target Platform**: Grafana server (Linux, single or HA multi-instance) and browser UI

**Project Type**: Web application (Go backend + React frontend in the existing monorepo)

**Performance Goals**: Access effective on the requester's next action (permission cache invalidated on apply and revert); revert within 2 min of end time (sweep interval default 30s); on-call approval under 1 min end to end (lookup timeout 5s, cache 30s)

**Constraints**: No access may outlast its window, including after restart or with several instances. The sweeper takes a `serverlock` lock and every apply or revert is idempotent through a state-transition compare-and-set. Existence of targets must not leak. Outbound on-call calls are size- and time-bounded and restricted. Feature off means unchanged behavior.

**Scale/Scope**: Per-user cap of 10 pending requests; typical orgs have up to thousands of users and hundreds of requests per day. The scope is large: 5 tables, about 20 endpoints and 5 UI surfaces.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no ratified principles, so there are no project-specific gates to violate. The repository's `AGENTS.md` rules serve as the effective gate:

| Rule (AGENTS.md) | Status |
|---|---|
| Follow existing patterns (Wire, services behind interfaces, sqlstore, business logic outside handlers) | Pass |
| Tests for new functionality, `synctest` over sleeps | Pass (see Testing) |
| Focused changes; separate FE and BE PRs | Pass (the backend lands first, the frontend follows) |
| Security: XSS, SSRF, injection | Pass (outbound restrictions, signed Slack, bounded previews) |
| Metrics conventions | Pass (registered once in the service constructor, low-cardinality labels: kind, state, channel, source) |
| Migrations tested on Postgres and MySQL | Planned (integration tests in the DB matrix) |
| Feature toggle via `make gen-feature-toggles` | Planned |

Post-design re-check: still passes. No complexity violations, so the Complexity Tracking table is not needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/accessrequests/
├── models.go                  # Request, Decision, Grant, Policy, states, kinds
├── service.go                 # Interface + implementation (create, decide, cancel, revoke, extend)
├── store.go / store_sql.go    # sqlstore persistence, CAS state transitions
├── routing.go                 # Home resolution, policy inheritance, approver resolution
├── grants.go                  # Apply/revert per kind, recorded undo data
├── sweeper.go                 # Background service: expiry, reminders, retries (serverlock)
├── preview.go                 # Minimal vs approver-only summaries, uniform not-available
├── notify/                    # In-app, email, Slack (signature verify, user matching, message update)
├── oncall/                    # Source interface; irm, pagerduty, opsgenie, custom (JSONPath)
├── metrics.go
├── api/                       # HTTP handlers, route registration, Slack action endpoint
└── *_test.go

pkg/services/accesscontrol/        # New actions + fixed-role grants (access.requests:*)
pkg/services/featuremgmt/registry.go  # accessRequests toggle (+ generated files)
pkg/services/sqlstore/migrations/accessrequests_mig.go
pkg/setting/setting_access_requests.go  # [access_requests] section, conf/defaults.ini, conf/sample.ini
pkg/server/wire.go, wireexts_oss.go     # Provide service + background service
pkg/api/api.go                          # Route registration

public/app/features/access-requests/
├── api/                        # RTK Query endpoints
├── RequestAccessPage.tsx       # Replaces not-found/forbidden for dashboards, folders, data sources
├── RequestCard.tsx, Timeline.tsx
├── Inbox/                      # My requests / waiting for me
├── ApprovalPolicyTab.tsx       # Policy editor + Test source
├── RequestElevation / JoinTeam entry points
└── *.test.tsx
public/app/routes/routes.tsx, features/dashboard*/folder/teams/datasources  # Tab, menu entry, fallback hook-ins
e2e-playwright/ (golden path)
```

**Structure Decision**: A classic Grafana domain service (`pkg/services/accessrequests`) with a SQL store, plus a frontend feature folder. See research R1 for why not a k8s-style app under `apps/`.

## Complexity Tracking

No constitution violations to justify.

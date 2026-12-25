# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests-jit` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests-jit/spec.md`

## Summary

Let any signed-in user request time-boxed access (resource access, team membership, org role elevation) from the page they landed on. Approvers decide in Grafana, by email link, or from Slack. On-call responders are auto-approved. Every grant reverts itself.

Approach: a new classic backend service `pkg/services/accessrequest` with its own SQL tables and migrations, exposed through `pkg/api` HTTP routes under `/api/access-requests`. It applies and reverts grants through the existing `resourcepermissions` services, the team service and the org service, so granted access is ordinary Grafana access (FR-029). A `registry.BackgroundService` sweeper, guarded by `serverlock`, ends grants, sends reminders and expires stale requests. The frontend lives in `public/app/features/access-requests` and uses RTK Query, with a new *Approval policy* tab beside *Permissions*. The whole feature is gated by the feature toggle `accessRequests` and the `[access_requests]` settings section. Design decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (per `go.mod`); TypeScript/React (pnpm workspace, Node per `.nvmrc`)

**Primary Dependencies**: Wire DI, `pkg/services/accesscontrol` (+`resourcepermissions`), `pkg/services/team`, `pkg/services/org`, `pkg/services/folder`, `pkg/services/dashboards`, `pkg/services/datasources`, `pkg/services/notifications` (email), `pkg/infra/serverlock`, `pkg/services/secrets` (encryption), `pkg/infra/httpclient`, `pkg/services/ngalert` contact points (Slack), `github.com/grafana/alerting` (Slack integration schema, external module), Prometheus client; frontend: RTK Query, `@grafana/ui`, Emotion.

**Storage**: Grafana SQL database (SQLite/MySQL/Postgres) through `sqlstore` with new migrations in `pkg/services/sqlstore/migrations/accessrequest_mig.go`. Policy secrets use `secrets.Service` encryption.

**Testing**: `go test` (unit; `TestIntegration*` for SQL-backed store and API; `testing/synctest` for sweeper, expiry, cache and rate-limit timing); Jest + React Testing Library for the frontend; Playwright for one end-to-end flow.

**Target Platform**: Grafana server (Linux) and browser; Grafana Cloud from 2027-03-15.

**Project Type**: Web application inside the existing Grafana monorepo (Go backend plus React frontend).

**Performance Goals**: on-call auto-approval p95 ≤ 10 s end to end (SC-002); the grant ends within one sweep interval, default 60 s (SC-003); preview and decision endpoints under 300 ms p95 excluding external calls.

**Constraints**: on-call lookups time out at 3 s and fall back to humans (FR-046); outbound calls are SSRF-restricted (FR-047); the permission cache is invalidated on apply and revert (FR-029); idempotent, retried revert (FR-032); the instance ceiling is at most 24 h; no secrets in API reads (FR-041).

**Scale/Scope**: about 10^4 requests per org per year; the sweeper scans only active grants and pending requests via indexed `ends_at` and `expires_at`. About 55 functional requirements, 7 user stories.

**Open Technical Unknowns**: none left. All were resolved in research.md (R1–R14).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principles and no ratified rules, so it defines no gates. The binding project rules are in `AGENTS.md` and `contribute/backend/*`, so those are used as the gate set.

| Gate (source) | Status |
|---|---|
| Follow existing patterns: service interfaces, Wire DI, business logic in `pkg/services`, not in handlers (AGENTS.md) | PASS: `pkg/services/accessrequest` with an interface, store and Wire provider |
| Write tests; `synctest` over sleeps; test classification `TestIntegration*` for the SQL matrix | PASS: see Testing |
| Separate PRs for frontend and backend | PASS: delivery split in two PR series (backend first) |
| Metrics follow `contribute/backend/instrumentation.md` (registration, low label cardinality) | PASS: labels limited to kind, state, channel, source. No user, org or resource labels |
| Migrations tested on Postgres and MySQL | PASS: planned, quickstart step |
| Feature toggles generated via `make gen-feature-toggles` | PASS: `accessRequests` toggle |
| Security: XSS, injection, SSRF | PASS: plain-text rendering, parameterised SQL, SSRF-safe client |
| Unified-storage compatibility (`pkg/storage/unified/AGENTS.md`) | PASS: not touched |
| Comments explain only why; no links in comments | Applies at implementation |

Re-check after Phase 1 design: PASS, with no unjustified violations. One external dependency is noted in R9 (the Slack signing-secret field lives in the `grafana/alerting` module).

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests-jit/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── slack-interactivity.md
│   ├── oncall-source.md
│   └── settings-and-toggles.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/accessrequest/
├── accessrequest.go          # Service interface, request/decision/grant/policy models, errors
├── service.go                # create, preview, decide, cancel, revoke, extend orchestration
├── routing.go                # home derivation, policy resolution (folder chain, org default), approver resolution
├── decision.go               # authority checks, quorum, race-safe state transitions
├── apply.go                  # grant apply/revert via resourcepermissions, team, org services
├── sweeper.go                # BackgroundService: expiry, reminders, retried reverts (serverlock)
├── summary.go                # server-built resource summaries (FR-009/FR-010)
├── ratelimit.go              # per-user limiter for create/preview
├── notify.go                 # in-app, email, contact-point messages; plain-text sanitising
├── permissions.go            # actions, scopes, fixed roles registration
├── metrics.go
├── onCall/                   # irm.go, pagerduty.go, opsgenie.go, custom.go, cache.go, ssrf.go
├── slack/                    # signature verification, user matching, message building
├── store/                    # sqlstore implementation + store tests
└── accessrequesttest/        # fakes

pkg/services/sqlstore/migrations/accessrequest_mig.go   # tables; registered in migrations.go
pkg/api/access_requests.go                              # routes and handlers; registered in api.go
pkg/api/dtos/access_requests.go
pkg/services/featuremgmt/registry.go                    # toggle accessRequests
pkg/setting/setting_access_requests.go                  # [access_requests] section
conf/defaults.ini, conf/sample.ini                      # settings
pkg/server/wire.go + wire_gen.go                        # providers (make gen-go)
pkg/services/user/userimpl, org, team                   # hooks: deactivate/delete/remove-from-org end grants (FR-037)

public/app/features/access-requests/
├── api/                      # RTK Query endpoints
├── RequestAccessPage.tsx     # link landing: preview, form, status, auto-navigate on approval
├── RequestCard.tsx           # shared card + timeline
├── AccessRequestsInbox.tsx   # route /access-requests
├── PolicyTab.tsx             # approval policy editor, Test source
├── RequestElevationModal.tsx # menu action
├── routes.tsx
└── *.test.tsx
public/app/features/dashboard-scene, folders, teams, datasources  # hook "not found/forbidden" into request page; policy tab; elevation menu item
public/app/routes/routes.tsx, public/locales/en-US/grafana.json    # routes, i18n strings
e2e-playwright/                                         # one request, approve, expire flow
```

**Structure Decision**: web application inside the existing monorepo. The backend is a classic `pkg/services` domain service plus `pkg/api` handlers rather than an App Platform app. The feature needs transactional state transitions, tight coupling to legacy access control, and background revoke. These are simplest and best supported in the classic stack. The frontend follows `public/app/features/<domain>` with RTK Query.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| None | | |

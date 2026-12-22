# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Signed-in users can request time-boxed access to dashboards, folders and data sources, team membership, or org role elevation from the place where they were refused. Requests go to the owners of that access (the "home": folder, data source, team or org). Owners decide in Grafana, by following an email link, or with Slack buttons. An approval is applied as ordinary Grafana access and is reverted automatically when the window ends. On-call responders can be auto-approved from an on-call schedule.

**Technical approach** (see [research.md](./research.md)):
- A new Wire-provided Go domain service `pkg/services/accessrequests/` with legacy REST routes under `/api/access-requests` (queryhistory/correlations pattern), its own SQL tables (migrations in `pkg/services/sqlstore/migrations/`), and a background sweeper coordinated through `serverlock`.
- Grants call the existing managed-permission, team, org and basic-role services directly (`accesscontrol.*PermissionsService`, `org.Service`). The exact before/after state is recorded so revert never undoes changes made by others.
- State changes use optimistic concurrency, a grant outbox and unique indexes, which give exactly one final state and idempotent decisions.
- Slack reuses the alerting Slack contact points. A new secure `signingSecret` field is added upstream in `grafana/alerting`, and an HMAC-verified callback endpoint is added per contact point.
- On-call providers (IRM, PagerDuty, Opsgenie, custom HTTPS + JMESPath) go through a dial-time SSRF-guarded HTTP client.
- The frontend is a new `public/app/features/access-requests/` feature (RTK Query, `@grafana/ui`). It adds a request gate on dashboard, folder and data source 403/404 pages, *Access requests* tabs next to *Permissions*, an inbox and request page, and *Request elevation* actions.
- Everything is gated by the `iam.accessRequests` toggle, `[access_requests] enabled`, and a per-org switch.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend. TypeScript 6 / React 19 on Node 26.13.0 (`.nvmrc`) for the frontend.

**Primary Dependencies**: Existing Grafana services: `accesscontrol` (+ `resourcepermissions`, `ossaccesscontrol` dashboard/folder/datasource/team permission services), `org`, `team`, `user`, `folder`, `dashboards`, `datasources`, `notifications` (email), `secrets` (encryption), `ngalert/notifier.ReceiverService` (contact points), `infra/serverlock`, `infra/localcache`, `infra/log`, `infra/httpclient`, `routing`, `featuremgmt`/OpenFeature, `apimachinery/errutil`. Libraries: Prometheus client, `github.com/jmespath-community/go-jmespath` (already a direct dependency), `github.com/grafana/alerting` (Slack schema; needs an upstream change). Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/data`, `@grafana/i18n`, Redux Toolkit / RTK Query, Emotion (`useStyles2`).

**Storage**: Grafana SQL database (SQLite / MySQL / PostgreSQL) through `sqlstore`. Seven new tables (`access_request`, `access_request_decision`, `access_request_grant`, `access_request_policy`, `access_request_org_settings`, `access_request_event`, `access_request_notification`); see [data-model.md](./data-model.md). Grants write to existing stores (managed permissions, team membership, `org_user`), including the unified-storage dual-write paths already handled by the permission services.

**Testing**: Go `testing` + testify. `testing/synctest` for sweeper, expiry, reminder and cache TTL (no sleeps, per AGENTS.md). `TestIntegration*` tests on the SQL matrix for store and migrations. HTTP handler tests with the existing `webtest`/`routing` test helpers. Frontend: Jest + React Testing Library + MSW, following the `frontend-testing-strategy` skill. E2E: Playwright (`e2e-playwright/`).

**Target Platform**: Grafana server (Linux/macOS/Windows; single instance or HA with a shared DB) in OSS and Enterprise builds (`oss`/`enterprise`/`pro` tags). Data source user permissions only take effect in builds that provide them (research R6). Modern browsers for the UI.

**Project Type**: Web application inside an existing monorepo (Go backend service + React frontend feature).

**Performance Goals**: On-call auto-approval ends in an effective grant in < 10 s (lookup timeout 5 s, cache 30 s; SC-001). Grants are effective on the requester's next request (cache invalidation). Every expired grant is reverted within one sweep interval, 60 s by default (SC-003). Each sweep is a single indexed query on `(state, ends_at)`. Slack callbacks are acknowledged within Slack's 3 s budget.

**Constraints**: There is no self-approval in any channel. Decisions are accepted only from live-authorized approvers. Slack callbacks are HMAC-verified with a 5-minute replay window. On-call HTTP is HTTPS-only, has dial-time internal-address blocking, redirect re-validation and a response-size cap. Secrets are encrypted and write-only. There is no cross-org existence disclosure. Requesters only see the minimal preview. Metric labels are bounded enums. Revert only touches what the grant changed. Durations are ≤ policy max ≤ `max_grant_duration` (≤ 24h). The backend PRs and frontend PRs are separate (AGENTS.md).

**Scale/Scope**: Seven user stories and 45 FRs. A target of ~10k requests per org per year and thousands of concurrently active grants per instance, plus up to hundreds of orgs. Approver notification fan-out is capped at 100 per request. Roughly 7 tables, ~16 REST endpoints, 1 callback endpoint, 4 on-call providers, 4 email templates, about 6 new frontend pages/components groups, and integrations in 6 existing UI surfaces.

All Technical Context unknowns are resolved in [research.md](./research.md). No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only). Gates are therefore taken from the repository's binding rules in `AGENTS.md` and `contribute/backend/instrumentation.md` (research R1).

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---------------|:-----------:|:-----------:|----------|
| G1 | Follow existing patterns (AGENTS.md › Principles) | PASS | PASS | Service under `pkg/services/accessrequests` like queryhistory/correlations. Wire DI. `sqlstore` migrations. `routing.Wrap` + swagger. RTK Query, function components, `useStyles2` (R2, R18) |
| G2 | Business logic in `pkg/services/<domain>/`, not handlers; Wire regenerated (`make gen-go`) | PASS | PASS | Handlers are thin. Service, appliers and sweeper live in the domain package. `pkg/server/wire.go` + background registry updated |
| G3 | Tests for new functionality; Go uses `testing/synctest` over sleeps; frontend per `frontend-testing-strategy` | PASS | PASS | Test plan in Technical Context and [quickstart.md](./quickstart.md). Sweeper and expiry tests are synctest-based |
| G4 | Backend test classification: `TestIntegration*` only for SQL-matrix tests | PASS | PASS | Store and migration tests are `TestIntegration*`. Service logic uses fakes |
| G5 | Keep changes focused / avoid over-engineering | PASS | PASS | No new RBAC model (R16), no generic notification platform (R12), no app-platform resources (R2). Polling instead of Live |
| G6 | Separate PRs for frontend and backend | PASS | PASS | PR slicing in R20 |
| G7 | Security: prevent XSS, SQLi, command injection | PASS | PASS | Parameterized `sqlstore` queries only. React escaping. Slack mrkdwn escaping. No shell execution. Plus feature-specific controls: HMAC Slack, SSRF guard, no self-approval, minimal disclosure (R11, R14, R15) |
| G8 | Metrics/logging per `instrumentation.md` (registration once, bounded labels, naming) | PASS | PASS | `grafana_access_requests_*` with enum labels only. Named loggers. No secrets or justification text in logs (R17) |
| G9 | Feature toggles defined in `featuremgmt` with `make gen-feature-toggles`; naming `component.featureName` | PASS | PASS | `iam.accessRequests` (R3) |
| G10 | Database migrations in `pkg/services/sqlstore/migrations/`, tested on Postgres/MySQL | PASS | PASS | `accessrequests_mig.go` + golden IDs. No partial indexes, so the schema is portable (data-model.md) |
| G11 | Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | PASS | PASS | No changes in `pkg/storage/unified/`. Dashboard and folder grants go through the existing permission services |
| G12 | Comments explain *why* only, no links in comments | n/a | PASS (rule recorded for implementation) | — |
| G13 | Human review gate before `git push` | n/a | PASS | The plan does not push. Implementation must stop for approval |

**Result**: All gates pass. No violations, so Complexity Tracking is empty except for one external-dependency note.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── slack-interactions.md
│   └── ui-and-config.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Backend (Go)
pkg/services/accessrequests/
├── accessrequests.go          # Service interface, public types (Kind, State, Level, …), AuditSink interface
├── models.go                  # Request, Decision, Grant, Policy, OrgSettings, GrantChanges, DTOs
├── errors.go                  # errutil errors (accessrequests.*)
├── metrics.go                 # Prometheus collectors (registered once)
├── service/
│   ├── service.go             # ProvideService, gates, BackgroundService.Run (sweeper loop)
│   ├── create.go              # validation, home derivation, dedupe, summary capture, on-call check
│   ├── routing.go             # policy inheritance, approver resolution/fan-out, live authority check
│   ├── decide.go              # approve/deny/cancel/revoke/extend state machine (optimistic concurrency)
│   ├── sweeper.go             # expiry revert, apply retries, reminders, validation pass, notification GC
│   ├── policies.go            # policy CRUD + re-evaluation of pending requests
│   ├── notify.go              # in-app rows, email (notifications.Service), Slack dispatch
│   └── visibility.go          # preview/requester/approver read models
├── store/                     # sqlstore implementation (+ TestIntegration* tests)
├── grants/                    # appliers: resource.go, team.go, role.go, orgmembership.go (apply/revert)
├── oncall/                    # provider.go, irm.go, pagerduty.go, opsgenie.go, custom.go, cache.go
│   └── safeclient/            # HTTPS-only, dial-time IP guard, redirect checks, size cap
├── slack/                     # client.go (postMessage/update/users.info), blocks.go, verify.go
├── api/                       # api.go (route registration, swagger), dtos.go, slack_callback.go
└── accessrequeststest/        # fakes for other packages' tests

pkg/services/sqlstore/migrations/accessrequests_mig.go     # + registration in migrations.go, golden IDs
pkg/setting/setting_access_requests.go                     # [access_requests] parsing (+ _test)
pkg/services/featuremgmt/registry.go                        # iam.accessRequests (+ generated files)
pkg/server/wire.go, pkg/registry/backgroundsvcs/background_services.go   # DI + background service
pkg/api/frontendsettings/…                                  # accessRequests settings for the UI
pkg/services/navtree/navtreeimpl/navtree.go                 # "Access requests" nav item
conf/defaults.ini, conf/sample.ini                          # [access_requests] section
emails/templates/access_request_{new,decided,reminder,ended}.{mjml,txt}  # → public/emails/
go.mod                                                      # bump github.com/grafana/alerting (signingSecret)

# Frontend (TypeScript/React)
public/app/features/access-requests/
├── api/accessRequestsApi.ts   # RTK Query slice (+ MSW handlers in mocks/)
├── pages/                     # AccessRequestsInboxPage, AccessRequestPage, NewAccessRequestPage, OrgAccessRequestsSettingsPage
├── components/                # RequestAccessGate, RequestForm, RequestCard, Timeline, DecisionControls,
│                              # RequestElevationModal, PolicyEditor, OnCallSourceEditor, ContactPointPicker
├── hooks/                     # useAccessRequestsConfig, useNotificationsBadge
└── routes.tsx                 # route definitions imported by public/app/routes/routes.tsx
public/app/features/dashboard-scene/pages/…                 # 403/404 → RequestAccessGate
public/app/features/browse-dashboards/…                     # folder gate + "Access requests" tab
public/app/features/teams/TeamPages.tsx                     # tab + "Request to join"
public/app/features/datasources/… / connections/…           # data source gate + tab
packages/grafana-e2e-selectors/src/selectors/pages.ts       # AccessRequests selectors
public/locales/en-US/grafana.json                           # via make i18n-extract
e2e-playwright/various-suite/access-requests.spec.ts

# Docs (separate follow-up)
docs/sources/administration/access-requests/                # follows docs/AGENTS.md
```

**Structure Decision**: This is a web application inside the existing Grafana monorepo. The backend is a single domain service under `pkg/services/accessrequests/`, with sub-packages per concern (store, grants, oncall, slack, api), wired through `pkg/server/wire.go`. The frontend is a single feature folder `public/app/features/access-requests/` plus small hooks into existing pages. No new Go module, App SDK app or pnpm workspace is created.

## Phase 0: Research (complete)

See [research.md](./research.md): R1–R20 cover governing principles, service shape, gating, configuration, grant application and revert, OSS data source limits, concurrency, the sweeper and HA, target lifecycle, routing and authority, disclosure, in-app notifications, email, Slack, on-call/SSRF, authorization, audit and metrics, frontend, cross-org, and PR slicing.

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): 7 tables, enums, validation and state machines, GrantChanges revert rules.
- [contracts/http-api.md](./contracts/http-api.md): REST endpoints, error IDs, visibility rules.
- [contracts/slack-interactions.md](./contracts/slack-interactions.md): contact point extension, outbound messages, verified callback.
- [contracts/ui-and-config.md](./contracts/ui-and-config.md): routes, entry points, `[access_requests]` config, toggle, metrics, audit.
- [quickstart.md](./quickstart.md): automated checks and manual validation scenarios S1–S8.

**Post-design Constitution Check**: re-evaluated above, all gates PASS.

## Requirement → Design traceability (summary)

| Requirements | Design element |
|--------------|----------------|
| FR-001–008 | `create.go`, `visibility.go`, `GET /preview`, `POST /`, RequestAccessGate, `pending_key` |
| FR-009–014 | `routing.go` (home derivation, inheritance, live authority, requester exclusion, fallback) |
| FR-015–018 | `decide.go`, decision table unique `(request_id, actor_key)`, `/approve` `/deny` |
| FR-019–025 | `grants/` appliers, `GrantChanges`, outbox + sweeper, `/revoke`, `/extend`, reminders |
| FR-026–031 | `oncall/` providers, `safeclient`, `localcache`, `/oncall/test`, `oncall_secure` |
| FR-032–035 | `access_request_policy`, `policies.go`, PolicyEditor tabs, `/settings` |
| FR-036–040 | `notify.go`, email templates, `slack/`, callback endpoint, alerting `signingSecret` |
| FR-041–045 | visibility rules, `access_request_event`, audit logger/AuditSink, `metrics.go`, toggle + setting |

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| `signingSecret` requires a change in the external `grafana/alerting` module | Do it first as a separate upstream PR (R20). Until it merges, every Slack contact point is link-only, which still satisfies FR-038's day-one behaviour |
| One Slack app per interactive contact point (Interactivity URL is per app) | Documented v1 limitation. Link-only messages always work |
| Grant apply partially fails (unified-storage dual write) | Outbox state `applying` with sweeper retries. `failed` after max attempts, org admins notified. Revert is idempotent |
| Live authority evaluation cost for inbox listing | `to_decide` listing pre-filters by home and policy membership, and checks Admin-on-home with batched `accesscontrol` evaluation. Page size ≤ 100 |
| OSS cannot grant data source user permissions | Kind hidden or rejected on OSS (R6) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. Noted for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (none) — external module change to `github.com/grafana/alerting` | FR-037 requires a *Signing secret* on existing Slack contact points, whose schema is defined in that module | Storing the secret on access-request policies or in `[access_requests]` would not extend the contact point as specified (research R14) |

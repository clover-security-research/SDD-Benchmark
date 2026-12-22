# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Users who hit a dashboard, folder, data source or team they can't use get a one-click request page; requests for org-role elevation come from the dashboard ⋯ menu. Requests are routed **server-side** to the owners of the access: the requester's target determines a *home* (folder, data source, team or org), whose approval policy (inherited down the folder tree, with an org default) names approvers, required approvals (1–2), durations, allowed kinds, a Slack contact point and an optional on-call source. Approvers decide in Grafana, from email links, or from signature-verified Slack buttons. Approved requests become **ordinary Grafana access** (user-managed permission, team membership via managed permission, or basic-role change) applied by the service on behalf of the decision, time-boxed and reverted by a sweeper with compare-and-restore semantics so nothing granted separately is touched.

Technically this is a new backend service `pkg/services/accessrequests/` (legacy REST API under `/api/access-requests`, SQL tables, background sweeper with `serverlock`, email templates, Slack client, SSRF-guarded on-call clients, RBAC actions added to existing Admin permission sets), plus a frontend feature `public/app/features/access-requests/` (RTK Query) wired into the existing dashboard/folder/data source/team pages, all behind the `accessRequests` feature toggle and `[access_requests] enabled`. All security deviations from the PRD that the spec adopted (no self-approval, derived home, signed Slack actions, restricted summaries, SSRF controls, guarded role revert) are implemented as described in [research.md](./research.md).

## Technical Context

**Language/Version**: Go 1.27.4 (per `go.mod`) backend; TypeScript + React 19 frontend on Node v26.13.0 (per `.nvmrc`)

**Primary Dependencies**: Existing Grafana services — `accesscontrol` (+ `resourcepermissions`, `ossaccesscontrol` permission services), `folder`, `dashboards`, `datasources`, `team`, `org`, `user`, `notifications` (email), `ngalert/notifier.ReceiverService` (Slack contact points), `secrets` (encryption), `serverlock`, `licensing`, `featuremgmt`, `pluginsettings` (IRM URL); libraries already in `go.mod`: `golang.org/x/time/rate`, `hashicorp/golang-lru/v2`, `jmespath-community/go-jmespath`, `prometheus/client_golang`. Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/api-clients/rtkq` (RTK Query), `@grafana/i18n`, `@grafana/e2e-selectors`. No new third-party dependencies.

**Storage**: Grafana SQL database (SQLite / MySQL / Postgres) via `sqlstore` + migrator — 7 new tables (see [data-model.md](./data-model.md)); secrets encrypted with `secrets.Service`.

**Testing**: Go `testing` + `testify`, `testing/synctest` for all time-dependent logic, `TestIntegration*` for SQL-matrix tests and `pkg/tests/testinfra` API tests; Jest + React Testing Library + MSW; Playwright e2e (`e2e-playwright/various-suite/`).

**Target Platform**: Grafana server (Linux/macOS/Windows, single instance or HA), OSS build with Enterprise extension points (data source permissions, audit log).

**Project Type**: Web application (Go backend service + React frontend feature) inside the Grafana monorepo.

**Performance Goals**: Request creation p95 < 500ms excluding on-call lookup; on-call auto-approval end-to-end < 10s (lookup budget 5s); grants reverted ≤ 2 min after end (60s sweep); access visible on next page load (permission cache cleared on apply/revert).

**Constraints**: Never grant broader than requested or Server Admin; requester never approves; elevation routing/auto-approval only via org-admin config; Slack actions only with valid v0 signature ≤ 5 min old; on-call/custom destinations SSRF-guarded; user text plain everywhere; HA-safe (single sweeper via `serverlock`, optimistic concurrency); sweeping continues while the feature is disabled; backend and frontend shipped as separate PRs.

**Scale/Scope**: Per user ≤ 20 pending requests; per-user create/preview rate limits; sweeper batches of 500; notification fan-out capped at 50 approvers per request; instances with thousands of folders/teams and hundreds of orgs. ~8 user stories, 54 FRs; ~25 backend files, ~30 frontend files.

All Technical Context unknowns were resolved in [research.md](./research.md) (R1–R20); none remain `NEEDS CLARIFICATION`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unratified Spec Kit template (placeholders only), so it defines no enforceable gates. Decision: use the repository's binding agent rules (`AGENTS.md`, `contribute/backend/instrumentation.md`, `contribute/backend/style-guide.md`) as the gate set. Ratifying a real constitution is left to `/speckit-constitution`.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Follow existing patterns (AGENTS.md Principles) | PASS | PASS | Service layout mirrors `pkg/services/correlations`; RTK Query pattern from `browse-dashboards/api`; settings in `pkg/setting/setting_*.go` |
| G2 | Business logic in `pkg/services/<domain>/`, not `pkg/api/` | PASS | PASS | All handlers/logic in `pkg/services/accessrequests/`; `pkg/api` only gets frontend-settings DTO fields |
| G3 | Tests for new functionality; `synctest` over sleeps; frontend testing skill | PASS | PASS | Research R20; quickstart automated checks |
| G4 | Keep changes focused, avoid over-engineering | PASS | PASS (see Complexity Tracking) | No new dependencies; no App Platform app; polling instead of Live |
| G5 | Separate frontend and backend PRs | PASS | PASS | Project Structure delivery split below |
| G6 | Security: XSS / injection / SSRF prevention | PASS | PASS | Plain-text rendering (FR-037), xorm parameterised queries, SSRF dialer (R12), signed Slack (R11), write-only secrets |
| G7 | Metrics conventions (naming, `promauto.With(reg)`, closed label sets) | PASS | PASS | Research R17 |
| G8 | Wire DI regenerated; feature toggle generated; migrations golden test updated; i18n extracted | PASS | PASS | Listed in Project Structure and quickstart |
| G9 | `TestIntegration*` only for SQL-matrix tests | PASS | PASS | Store + flow tests only; logic tests are plain unit tests |
| G10 | Human review gate before `git push` | N/A for planning | N/A | Implementation phase must stop for approval before pushing |
| G11 | No links in code comments; comments explain *why* only | N/A | N/A | Applies during implementation |

No unjustified violations → gates pass.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── slack-actions.md
│   ├── oncall-sources.md
│   ├── settings.md
│   └── ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Backend (PR series 1)
pkg/services/accessrequests/
├── accessrequests.go        # Service interface (Create, Preview, Decide, Cancel, Revoke, policies, settings)
├── models.go                # entities, enums, DTOs, errutil errors (accessrequests.*)
├── provider.go              # ProvideService (Wire), route registration, fixed role declaration
├── api.go                   # HTTP handlers for contracts/rest-api.md
├── accesscontrol.go         # actions, scopes, fixed roles, row-level visibility filters
├── store.go / database.go   # SQL store (xorm sessions), conditional state transitions
├── home.go                  # target → home/context derivation (FR-009–FR-011)
├── policy.go                # effective policy resolution + validation + elevation-field guard
├── eligibility.go           # single approver eligibility function (FR-012/013/016/020)
├── grants.go                # apply/revert via permission services, org service (R3)
├── sweeper.go               # BackgroundService: expiry, reminders, timeouts, retries (R7)
├── notify.go                # fan-out: in-app rows, email, Slack
├── summary.go               # resource summary snapshot + per-viewer redaction (FR-044/045)
├── ratelimit.go             # per-user / per-IP limiters (FR-043/048)
├── metrics.go               # collectors (R17)
├── audit.go                 # AuditSink interface (no-op in OSS)
├── slack/                   # client, block builder, mention neutraliser, signature verify, actions handler
├── oncall/                  # Source interface, irm/pagerduty/opsgenie/custom, SSRF-guarded client, cache
└── accessrequeststest/      # fakes for other packages
pkg/services/sqlstore/migrations/accessrequests_mig.go   (+ migrations.go, migration_ids_golden_test.go)
pkg/services/featuremgmt/registry.go                       (+ generated toggles files)
pkg/services/accesscontrol/ossaccesscontrol/{folder,team}.go  # add decide/read/policy actions to Admin sets
pkg/setting/setting_access_requests.go                     (+ conf/defaults.ini, conf/sample.ini)
pkg/server/wire.go, pkg/registry/backgroundsvcs/background_services.go  (+ make gen-go)
pkg/api/dtos/frontend_settings.go, pkg/api/frontendsettings/  # config.accessRequests
pkg/services/navtree/navtreeimpl/                          # Access requests nav items
emails/templates/access_request_*.mjml → public/emails/access_request_*.{html,txt}
pkg/tests/api/accessrequests/                              # testinfra API integration tests

# Frontend (PR series 2)
public/app/features/access-requests/
├── api/accessRequestsApi.ts         # RTK Query endpoints (contracts/rest-api.md)
├── RequestAccessPage.tsx            # preview + form + post-submit state + polling/auto-open
├── RequestCardPage.tsx              # card, timeline, approve/deny/cancel/revoke/extend
├── InboxPage.tsx                    # mine / to decide / all, state filters, notifications
├── OrgSettingsPage.tsx              # /admin/access-requests
├── PolicyEditor/                    # tab for folder/team/datasource/org; elevation section; OnCallSourceEditor + Test source
├── RequestElevationModal.tsx, RequestTeamMembershipButton.tsx
├── components/                      # DurationPicker, LevelPicker, ApproverList, Timeline, UnreadBadge
└── __mocks__/ + *.test.tsx          # MSW handlers, RTL tests
public/app/routes/routes.tsx                                    # new routes
public/app/features/dashboard-scene/pages/DashboardScenePage.tsx  # 403/404 → RequestAccessPage
public/app/features/browse-dashboards/BrowseDashboardsPage.tsx    # folder error → RequestAccessPage; policy tab
public/app/features/datasources/components/ (EditDataSource)      # error → RequestAccessPage; policy tab
public/app/features/teams/TeamPages.tsx                           # Request to join; policy tab
public/app/features/dashboard-scene/scene/ (⋯ menu)               # Request elevation
packages/grafana-data/src/types/config.ts, packages/grafana-runtime/src/config.ts
packages/grafana-e2e-selectors/src/selectors/pages.ts             # selectors
public/locales/en-US/grafana.json                                 # make i18n-extract
e2e-playwright/various-suite/access-requests.spec.ts
docs/sources/administration/access-requests/                      # user/admin docs (follows docs/AGENTS.md)
```

**Structure Decision**: Grafana web-application layout — a single new backend domain package under `pkg/services/accessrequests/` (with `slack/` and `oncall/` subpackages) plus a single new frontend feature folder `public/app/features/access-requests/`, integrated into existing pages. Delivery in separate backend and frontend PRs (AGENTS.md): backend first (behind the toggle, API complete and tested), then frontend. Suggested increments aligned to spec priorities: (1) core loop P1 — models, migrations, home/policy/eligibility, create/decide/apply/revert, sweeper, email + in-app; (2) policies UI + team/elevation; (3) on-call sources; (4) Slack; (5) cross-org; (6) org admin settings polish, docs.

## Post-design Constitution Check

Re-evaluated after Phase 1 (data model, contracts, quickstart): all gates G1–G9 remain PASS; G10/G11 apply at implementation. The design introduced no new frameworks, no new third-party dependencies, and no App Platform resources. Two items need attention outside this repo and are tracked, not violations: the `grafana/alerting` Slack `signingSecret` schema field (with built-in fallback) and Enterprise implementations of data source user permissions / audit sink.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate violations. Items that add moving parts, recorded for reviewers:

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own in-app notification table | FR-029/FR-036 need durable in-app notices; Grafana has no notification centre and Live can be off | Toasts are session-local; Live push isn't guaranteed |
| Dedicated SSRF-guarded HTTP client | FR-033 private/link-local refusal incl. DNS rebinding and redirects; no existing guard in the codebase | Plain `http.Client` or data-source proxy perform no IP filtering |
| Slack signing secret via upstream `grafana/alerting` schema change | FR-039 names the contact point's *Signing secret* | Storing the secret on the access-request policy splits Slack config; kept as fallback if upstream rejects |
| `pending_key` column for duplicate uniqueness | Portable "one pending per target" without partial indexes (MySQL/SQLite) | Application-only check races under concurrent submits |

# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Signed-in users can request time-boxed access instead of hitting a not-found page. The request can be for:
- a dashboard, folder or data source permission level;
- team membership;
- an org basic-role elevation.

Requests are routed to the owners of the request's *home* (folder, team, data source or org) through approval policies. Folder policies are inherited, and the default approvers are the Admins of the home. Approvers decide in Grafana, from a signed Slack button, or automatically through an on-call schedule. Approved requests are applied as **ordinary Grafana access** through the existing managed-permission, team, and org services, under the authority of the recorded decision. A background sweeper that survives restarts reverts them precisely when the window ends.

Technical approach (details in [research.md](./research.md)):
- **Backend**: a new Go service package, `pkg/services/accessrequest/`, with legacy REST handlers under `/api/access-requests` and SQL tables created by `sqlstore` migrations.
- **Concurrency**: optimistic `version` columns.
- **Sweeper**: a `serverlock`-guarded background service.
- **Permission cache**: invalidated locally, plus an HA grant-change watcher on every instance.
- **Slack**: an alerting Slack contact point extension with a `signingSecret` and an HMAC-verified interaction endpoint.
- **On-call**: an egress-restricted HTTP client.
- **Frontend**: a new `public/app/features/access-requests/` feature with an RTK Query client, an in-place request prompt on the dashboard, folder and data source not-found paths, an inbox, and policy tabs.
- **Rollout**: everything sits behind the `accessRequests` toggle and `[access_requests] enabled`.

## Technical Context

**Language/Version**:
- Go 1.27.4 (per `go.mod`), backend.
- TypeScript 6 with React 19.2 on Node 26.13.0 (per `.nvmrc`), frontend.

**Primary Dependencies**:
- Backend, inside Grafana:
  - Wire DI;
  - `pkg/services/accesscontrol` (`PermissionsService`, `ossaccesscontrol` folder/dashboard/data source/team permission services, `ClearUserPermissionCache`, `DeclareFixedRoles`);
  - `pkg/services/org`, `pkg/services/team`, `pkg/services/folder`, `pkg/services/dashboards`, `pkg/services/datasources`, `pkg/services/user`;
  - `pkg/services/notifications` (email), `pkg/services/secrets` (encryption);
  - `pkg/services/ngalert` `ReceiverService` (Slack contact points);
  - `pkg/infra/serverlock`, `pkg/infra/httpclient`, `pkg/infra/localcache`, `pkg/registry/backgroundsvcs`, `pkg/services/featuremgmt`, `pkg/setting`.
- Backend, external: `github.com/grafana/alerting`, which needs a version bump for the Slack `signingSecret` schema field, and `golang.org/x/time/rate`.
- Frontend: `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, `@grafana/e2e-selectors`, RTK Query, dashboard-scene, browse-dashboards, datasources, teams.

**Storage**: Grafana's SQL database (SQLite, MySQL or Postgres) through new `sqlstore` migrations. There are 9 tables; see [data-model.md](./data-model.md). On-call secrets are encrypted with the secrets service. Nothing goes into unified storage in v1.

**Testing**:
- Go `testing` with `testify`. Use `testing/synctest` for the sweeper, reminder, on-call cache, Slack timestamp window and pending timeout.
- `TestIntegration*` for SQL-matrix behaviour: optimistic concurrency, the NULL-unique slot columns, migrations.
- `httptest` for the Slack signature, egress guard and on-call adapters.
- Jest with React Testing Library and MSW for the frontend, following the `frontend-testing-strategy` skill.
- Playwright E2E for the US1 flow.

**Target Platform**: Grafana server (Linux, macOS and Windows; single instance or HA) and the Grafana web frontend in modern browsers. OSS build. Enterprise and Cloud plug in through interfaces (`AuditSink`, `SlackAppVerifier`).

**Project Type**: Web application, inside the existing Grafana monorepo (Go backend under `pkg/` and React frontend under `public/app/`).

**Performance Goals**:
- Request preview and create p95 under 300ms, excluding on-call lookup.
- On-call auto-approval within 10s at p95 (SC-002), with a 3s lookup timeout and a 30s cache.
- Grant revert within one sweep interval (60s) of `ends_at`, and within 2 minutes in all cases (SC-003), including after a restart.
- Revoke takes effect on the deciding instance immediately and on other HA instances within 5s.
- Slack interaction answered within 3s.

**Constraints**:
- Grants must be ordinary managed permissions, team memberships or basic roles, with no changes to how those work.
- Revert only what the grant changed (FR-034).
- The four-eyes and no-escalation rules are enforced server-side on every channel (FR-019, FR-020).
- No disclosure of restricted resource details or emails to requesters (FR-008, FR-009).
- Responses are uniform for unknown or unrequestable targets, and preview and create are rate-limited (FR-011).
- Slack decisions require a verified signature and replay protection (FR-041).
- SSRF-safe on-call egress (FR-047).
- Metrics carry no high-cardinality labels (FR-051).
- Frontend and backend ship as separate PRs (AGENTS.md).
- Backwards-compatible migrations.

**Scale/Scope**:
- Sized for instances with up to about 100k users and about 100 orgs, at an expected rate of at most 10³ requests per day per instance.
- At most 10 pending requests per user.
- Active grants are expected to stay below 10⁴, and the sweeper uses an indexed `(state, ends_at)` scan.
- The work spans 8 user stories and 52 FRs, about 1 backend service package with sub-packages, 9 tables, about 20 REST endpoints, about 6 frontend screens or entry points, 4 email templates and 1 upstream alerting change.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it has no ratified principles. In its place, the binding project rules in `AGENTS.md` (root, plus the directory-scoped files it references) serve as the gates:

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---------------|--------------|-------------|----------|
| G1 | Follow existing patterns (AGENTS.md *Principles*) | PASS | PASS | Service in `pkg/services/<domain>/`, handlers via `RouteRegister`, `sqlstore` migrations, Wire DI, `featuremgmt` toggle, `[section]` settings, RTK Query and `useStyles2` (R-01, R-10, R-15) |
| G2 | Business logic in services, not API handlers (AGENTS.md *Architecture*) | PASS | PASS | Handlers in `accessrequest/api` only parse, authorize the action and map errors. Rules live in `accessrequest/service`, `resolver` and `grants` |
| G3 | Write tests; Go uses `testing/synctest`, not sleeps; frontend follows `frontend-testing-strategy` (AGENTS.md *Principles*) | PASS | PASS | Testing section above. Time-dependent code takes a clock and is tested in `synctest` bubbles |
| G4 | Separate PRs for frontend and backend (AGENTS.md *Principles*) | PASS | PASS | PR sequence below |
| G5 | Security: prevent XSS, SQLi and command injection (AGENTS.md *Principles*) | PASS | PASS | Plain-text rendering everywhere (FR-043), `html/template` emails, Slack `plain_text`, parameterized `xorm` queries, SSRF guard, HMAC verification (R-12, R-13, R-14) |
| G6 | Metrics conventions: registration, no duplicate registration, label cardinality (AGENTS.md *Code Review Rules*, `contribute/backend/instrumentation.md`) | PASS | PASS | R-19: `grafana_access_requests_*`, injected registerer, bounded enum labels only |
| G7 | Wire / feature toggles / swagger / i18n codegen (AGENTS.md *Code Generation*) | PASS | PASS | `make gen-go`, `make gen-feature-toggles`, `make swagger-gen`, `make i18n-extract` are tasks in the plan |
| G8 | Migrations in `pkg/services/sqlstore/migrations/`, tested on the SQL matrix; `TestIntegration*` only for tests that need it (AGENTS.md *Key Notes*) | PASS | PASS | R-20. Migration-ID golden test updated |
| G9 | Unified storage compatibility (`pkg/storage/unified/AGENTS.md`) | N/A | N/A | Nothing changes under `pkg/storage/unified/` (R-01) |
| G10 | Comments explain *why*, no links (AGENTS.md *Comments*) | PASS | PASS | Applies at implementation. Noted for reviewers |
| G11 | Human review gate before `git push` (AGENTS.md) | PASS | PASS | This step creates documents only. Nothing is pushed |
| G12 | Alerting area conventions (`public/app/features/alerting/unified/AGENTS.md`) | PASS | PASS | The only alerting touch is the schema-driven Slack `signingSecret` field. No alerting UI code is hand-edited |

**Result**: all gates pass and there are no unjustified violations. One governance follow-up is not a gate failure: the spec's seven deliberate security deviations from the PRD need PRD-owner confirmation before the toggle leaves *experimental* (research R-25).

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
│   ├── slack.md
│   ├── oncall-sources.md
│   ├── rbac-config-observability.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/accessrequest/                 # NEW backend service (Go)
├── accessrequest.go                        # Service interface, errors (errutil), Kind/State enums
├── models.go                               # AccessRequest, Decision, Grant, Policy, OrgSettings DTOs
├── accesscontrol.go                        # RBAC actions, scopes, fixed roles (DeclareFixedRoles)
├── metrics.go                              # grafana_access_requests_* (injected registerer)
├── audit.go                                # accessrequests.audit logger + AuditSink interface (OSS no-op)
├── service/                                # create/preview/decide/cancel/revoke/extend orchestration
├── resolver/                               # effective policy, home derivation/validation, approvers, eligibility
├── summary/                                # server-side resource summary (public/restricted)
├── grants/                                 # apply/revert engine (only caller of permission/team/org writes)
├── sweeper/                                # BackgroundService: revert, remind, expire, reconcile; HA watcher
├── policy/                                 # policy CRUD + validation + secrets encryption
├── notify/                                 # email + in-app counts + Slack poster (chat.postMessage/update)
├── slack/                                  # interaction handler: HMAC verify, replay guard, users.info, user match
├── oncall/                                 # Source interface, irm/pagerduty/opsgenie/custom, cache, egress client
├── store/                                  # xorm store (sqlstore), optimistic-concurrency updates
├── api/                                    # HTTP handlers + swagger annotations, rate limiter
└── accessrequesttest/                      # fakes for other packages' tests

pkg/services/sqlstore/migrations/accessrequest/    # NEW table migrations (+ register in migrations.go)
pkg/services/accesscontrol/ossaccesscontrol/       # folder.go, team.go, datasource.go: add actions to Admin level
pkg/services/featuremgmt/registry.go               # accessRequests toggle (+ generated files)
pkg/setting/setting_access_requests.go             # [access_requests] parsing (+ conf/defaults.ini, conf/sample.ini)
pkg/api/api.go                                     # route registration
pkg/api/dtos/frontend_settings.go, pkg/api/frontendsettings.go   # config.accessRequests
pkg/registry/backgroundsvcs/background_services.go # register sweeper
pkg/server/wire.go (+ wire_gen.go via make gen-go) # DI bindings, OSS defaults for AuditSink/SlackAppVerifier
emails/templates/access_request_*.mjml|txt         # 4 templates (+ compiled public/emails/)
go.mod                                             # github.com/grafana/alerting bump (signingSecret)

public/app/features/access-requests/        # NEW frontend feature
├── api/accessRequestsApi.ts                # RTK Query (generated client wrapper)
├── components/AccessRequestPrompt.tsx      # in-place request card for not-found/forbidden
├── components/RequestCard.tsx, Timeline.tsx, DecisionBar.tsx, ExtendModal.tsx, ElevationModal.tsx
├── pages/AccessRequestsInboxPage.tsx, AccessRequestPage.tsx, NewAccessRequestPage.tsx, AccessRequestsAdminPage.tsx
├── policy/ApprovalPolicyTab.tsx, OnCallSourceEditor.tsx
└── *.test.tsx                              # RTL + MSW
public/app/features/dashboard-scene/…       # render AccessRequestPrompt on 404/403; ⋯ menu "Request elevation"
public/app/features/browse-dashboards/…     # folder page prompt + Approval policy tab
public/app/features/datasources/…           # data source page prompt + Approval policy tab
public/app/features/teams/…                 # "Request to join" + Approval policy tab
public/app/features/profile/…               # "Request role elevation"
public/app/routes/routes.tsx                # new routes
packages/grafana-e2e-selectors/…            # selectors for new interactive elements
public/locales/en-US/grafana.json           # i18n (make i18n-extract)
e2e-playwright/access-requests/             # US1 E2E
docs/sources/administration/…/access-requests/   # user/admin docs (follow docs/AGENTS.md)
```

**Structure Decision**: This is a web application inside the existing monorepo. The backend is one new domain service, `pkg/services/accessrequest/`, split into the sub-packages above so the sensitive pieces can each be reviewed and tested in isolation: grant engine, resolver, Slack verifier and egress client. The frontend is one new feature folder, `public/app/features/access-requests/`, plus small, gated hooks into the existing dashboard, folder, data source, team and profile pages. No new Go module or pnpm workspace is added.

### Delivery sequence (separate frontend and backend PRs)

1. **Upstream**: `grafana/alerting` adds the Slack `signingSecret` secure field. Then a Grafana PR bumps `go.mod`.
2. **Backend foundation**: toggle, settings, migrations, store, RBAC actions and managed-permission mappings, metrics, audit.
3. **Backend core (US1/US2)**: resolver, summary, service, grant engine, sweeper, HA watcher, REST API, emails.
4. **Frontend core (US1/US2)**: API client, prompt, request page, inbox, policy tabs, admin page.
5. **Backend and frontend, in separate PRs each**:
   - US3 elevation;
   - US6 teams;
   - US7 reminder, extend and revoke;
   - US8 cross-org;
   - US5 Slack (needs step 1);
   - US4 on-call.
6. Docs and E2E.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution or AGENTS.md gate is violated. The deliberate design choices below add complexity, and each is recorded with the simpler option it replaces:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Legacy REST + SQL tables instead of App Platform resources (R-01) | Atomic request/decision/grant transitions; unauthenticated, signature-verified Slack endpoint; cross-org access | Unified storage has no multi-row transactions or indexed `ends_at` scans in v1. Leaves a migration path, because DTOs map 1:1 to future kinds |
| HA grant-change watcher (R-07) | FR-032 "next request" across instances. `ClearUserPermissionCache` is local only | Lowering the global permission cache TTL would hurt every request; a remote cache is not always configured |
| Upstream `grafana/alerting` change (R-13) | FR-040 requires the signing secret on the Slack contact point | Storing the secret on the policy contradicts FR-040 and splits Slack configuration |
| NULL-unique "slot" columns (`pending_key`, `role_slot`) (R-04, R-22) | FR-015 and the one-active-elevation rule must hold under concurrency on all three SQL dialects | Partial indexes are not portable. Application-level checks race |

**Follow-up (non-blocking)**: PRD owners need to confirm the seven security deviations listed in the spec's Assumptions (research R-25).

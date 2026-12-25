# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Any signed-in user can ask for time-boxed access — a dashboard / folder / data source permission, a team membership, or an org role elevation — from the place that refused them. The owners of that access (Admins of the system-derived *home*, or the approvers named in its policy; org admins as fallback and for role elevation) decide in Grafana or through a signature-verified Slack button; requesters who are on call right now are approved automatically. Approved access is written as ordinary Grafana access and undone exactly when the window closes.

Technical approach: a new backend domain service `pkg/services/accessrequest` (SQL store, HTTP API under `/api/access-requests`, a server-locked sweeper for expiry/reminders/cancellation, Slack and on-call integrations) and a new frontend feature `public/app/features/access-requests` (RTK Query, request form rendered in place of not-found/forbidden pages, inbox, request page with timeline, policy editor tab, org settings). Everything is behind the `accessRequests` toggle and `[access_requests] enabled`.

Four design rules carry the feature's trust model; each is one choke point in the code (details in [research.md](./research.md)):

1. **One decision function** (`decisions.Decide`) for every channel: requester ≠ actor unconditionally, eligibility evaluated at decision time on the system-derived home, compare-and-set on request state (R6).
2. **One grant writer** (`grants.Apply` / `grants.Revert`) that takes only a request ID, re-validates, writes exactly what the request states, and reverts only what is still its own by fingerprint comparison (R2, R3).
3. **One visibility function** choosing between a *minimal* and a *detailed* response shape, with identical behavior for hidden and non-existent targets (R5).
4. **One guarded HTTP client** for admin-supplied on-call URLs, and Slack clicks accepted only with a valid HMAC, then mapped to a Grafana user through Slack-held, Grafana-trusted e-mail (R10 – R12).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, `go.mod`); TypeScript 6 / React 19.2 on Node 26.13 (`.nvmrc`) (frontend)

**Primary Dependencies**: Backend — Wire DI, `pkg/infra/db` (xorm/sqlstore), `pkg/api/routing`, `pkg/services/accesscontrol` (+ `resourcepermissions`, `ossaccesscontrol`), `pkg/services/{folder,dashboards,datasources,team,org,user,login}`, `pkg/services/notifications` (e-mail), `pkg/services/ngalert/notifier` (`ReceiverService` for Slack contact points), `pkg/services/secrets`, `pkg/infra/serverlock`, `pkg/infra/remotecache`, `prometheus/client_golang`, `jmespath-community/go-jmespath` (already a direct dependency). Frontend — Redux Toolkit / RTK Query, `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, react-hook-form. **No new third-party dependency** is planned.

**Storage**: Grafana SQL database (SQLite / MySQL / PostgreSQL) — nine new tables via `pkg/services/sqlstore/migrations/accessrequest/` ([data-model.md](./data-model.md)); `remotecache` for rate-limit counters and Slack replay markers; in-memory cache for on-call answers. Secrets encrypted with `secrets.Service`.

**Testing**: Go `testing` + testify; `testing/synctest` for sweeper/time logic (repo rule); `TestIntegration*` for SQL-backed store and end-to-end service tests (DB matrix); Jest + React Testing Library (`pnpm exec jest --no-watch`); Playwright (`e2e-playwright/`) for the P1 journeys; `make lint-go`, `pnpm lint`, `pnpm typecheck`.

**Target Platform**: Grafana server (Linux, single binary, HA with several replicas sharing one database) and the browser SPA. OSS build; Enterprise extension points noted (audit log, per-user data source permissions).

**Project Type**: Web application — Go backend service + React frontend in the existing monorepo.

**Performance Goals**: Auto-approved requests granted ≤ 10 s p95 (on-call lookup budget 3 s); overdue grants reverted ≤ ~1 min (sweep 60 s), 99.9 % ≤ 2 min; approved access visible to the requester's open page ≤ 5 s (poll); create/decide endpoints add no work proportional to approver count on the request path (fan-out is asynchronous).

**Constraints**: No behavior change with the feature off (SC-011); no disclosure or existence oracle towards requesters (SC-006); zero self-approvals (SC-003); no decision without a signed-in eligible approver or a verified Slack interaction (SC-007); server-side requests confined to operator-permitted destinations; secrets write-only; must be correct with multiple replicas; metric labels from fixed enums only; backend and frontend shipped as separate PRs; DB migrations portable across the three engines.

**Scale/Scope**: Instances with up to ~10⁵ users, thousands of folders, hundreds of orgs; expected thousands of requests per org per year and at most low thousands of concurrently active grants per instance. 9 user stories, 65 functional requirements; ~9 tables, ~30 HTTP routes, 5 frontend pages + 4 embedded entry points.

Nothing is left as NEEDS CLARIFICATION; all unknowns were resolved in [research.md](./research.md) (items needing owner confirmation are listed at its end).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template — no principles have been ratified, so there are no constitutional gates to pass or violate. The repository's `AGENTS.md` principles are applied as the working gates:

| Gate (from `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|
| Follow existing patterns in the surrounding code | PASS | PASS | Legacy service layout, Wire, `sqlstore` migrations, fixed roles, RTK Query, `useStyles2`, nav tabs added where Permissions tabs are defined (R1, R8, R19) |
| Tests for new functionality; `synctest` over sleeps; frontend testing skill | PASS | PASS | Test strategy below; sweeper logic takes a clock and is tested under `synctest` |
| Keep changes focused, avoid over-engineering | PASS | PASS | One service, no new dependency, no generic notification center or workflow engine; polling instead of Live |
| Separate PRs for frontend and backend | PASS | PASS | Delivery slices below; backend inert while toggle is off |
| Security: prevent XSS, SQL injection, command injection | PASS | PASS | Parameterised queries only; justification rendered as text in React / e-mail / Slack; plus the feature-specific controls in *Security design* below |
| Metrics per `contribute/backend/instrumentation.md` | PASS | PASS | Single registration, fixed label sets, `grafana_access_requests_*` ([contracts/config-and-rbac.md](./contracts/config-and-rbac.md)) |
| Comments only for *why*; no links in comments | PASS | PASS | Implementation rule carried into tasks |
| Feature toggles / Wire / swagger / i18n generated | PASS | PASS | `make gen-feature-toggles`, `make gen-go`, `make swagger-gen`, `make i18n-extract` in the slices |
| Human approval before `git push` | PASS | PASS | Not part of this step; carried into implementation |

No violations → Complexity Tracking is empty.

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
│   ├── slack-and-oncall.md
│   └── config-and-rbac.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/accessrequest/
├── accessrequest.go            # Service interface(s), AuditRecorder interface
├── model.go                    # entities, enums, commands, per-audience DTOs
├── errors.go                   # errutil-based errors (accessrequest.*)
├── accesscontrol.go            # actions, scopes, fixed role declaration
├── metrics.go
├── accessrequestimpl/
│   ├── service.go              # ProvideService, wiring, create/cancel/list
│   ├── visibility.go           # minimal vs detailed shape (R5)
│   ├── home.go                 # home + effective policy resolution (R4)
│   ├── approvers.go            # enumeration + decision-time eligibility (R6, R7)
│   ├── decisions.go            # Decide(): the single decision path
│   ├── grants.go               # Apply / Revert / Revoke / Extend, fingerprints (R2, R3)
│   ├── policies.go             # policy, elevation-rule, org-settings validation and CRUD
│   ├── limits.go               # pending cap, rate limit, cool-down
│   ├── trustedemail.go         # R11
│   └── sweeper.go              # background service under serverlock (R13)
├── database/                   # store (xorm sessions, CAS updates), integration tests
├── api/                        # HTTP handlers + swagger annotations, route registration
├── notify/                     # async queue, e-mail, in-app rows, Slack post/update
├── slack/                      # signature verification, replay store, interaction handler, users.info
└── oncall/
    ├── source.go               # provider interface, cache
    ├── pagerduty.go  opsgenie.go  irm.go  custom.go
    └── safehttp/               # guarded HTTP client (R12)

pkg/services/sqlstore/migrations/accessrequest/     # table migrations (+ registration in migrations.go)
pkg/services/sqlstore/migrations/accesscontrol/     # add new actions to existing Admin grants if needed (R8)
pkg/services/accesscontrol/ossaccesscontrol/        # folder.go, team.go, datasource.go: Admin level gains new actions
pkg/services/featuremgmt/registry.go                # accessRequests toggle (+ generated files)
pkg/setting/setting_access_requests.go              # [access_requests]
conf/defaults.ini, conf/sample.ini
pkg/server/wire.go (+ wire_gen.go)                  # providers
pkg/registry/backgroundsvcs/background_services.go  # sweeper registration
pkg/services/navtree/navtreeimpl/                   # nav items
pkg/services/org/orgdelete, pkg/services/team/teamdelete   # clean-up hooks
pkg/api/ (frontend settings / boot data only)       # expose per-org enabled flags
emails/templates/access_request_*.{mjml,txt}        # new e-mail templates
public/api-merged.json, public/openapi3.json        # make swagger-gen

public/app/features/access-requests/
├── api/                        # RTK Query slice + types
├── pages/                      # AccessRequestsPage (inbox / mine), RequestDetailPage, NewRequestPage, OrgSettingsPage
├── components/                 # RequestAccessForm, RequestTimeline, ApproverCard, PolicyEditor,
│                               # OnCallSourceEditor (+ Test source), ElevationRulesTable, SlackIntegrationForm
├── hooks/  utils/
└── *.test.tsx

public/app/features/dashboard/containers/DashboardPageError.tsx        # entry point
public/app/features/dashboard-scene/pages/DashboardScenePage.tsx       # entry point + "Request elevation" menu item
public/app/features/browse-dashboards/, public/app/features/folders/state/navModel.ts   # folder error state + tab
public/app/features/datasources/state/navModel.ts, public/app/features/connections/hooks/   # tab + error state
public/app/features/teams/                                              # tab + "Request to join"
public/app/routes/routes.tsx
public/locales/en-US/grafana.json                                       # make i18n-extract
e2e-playwright/access-requests-suite/                                   # P1 journeys
docs/sources/administration/access-requests/                            # user/admin docs (follows docs/AGENTS.md)
```

**Structure Decision**: Web application inside the existing monorepo — a legacy-style Go domain service under `pkg/services/accessrequest/` and a React feature under `public/app/features/access-requests/`, touching existing files only at registration and entry points. Not an App SDK app (rationale in research R1).

## Security design (requirements → mechanism)

This feature writes permissions on behalf of people who could not write them themselves, so the plan fixes where each guarantee is enforced. Tasks must keep these in the named single places and cover each with a negative test.

| Requirement | Mechanism | Where |
|---|---|---|
| FR-004 request only for oneself | Requester = authenticated identity; no user field in any body; unknown fields rejected | `api/`, `service.go` |
| FR-009/010/011 no disclosure, no existence oracle | Two response shapes chosen by one function; identical handling of hidden / missing targets incl. stored unresolved requests; pre-resolution limits; async fan-out; instance-level defaults on minimal page; 404 for requests one may not view | `visibility.go`, `service.go`, R5 |
| FR-012/013 per-audience data | Separate `RequesterView` / `ApproverView` DTOs; entitlement re-checked on every read and list; approver view has no connection details or folder contents | `model.go`, `api/` |
| FR-015/016 home | Always derived server-side and re-derived at decision; supplied home only compared; elevation origin validated against requester's read access and used only to select an org-admin rule | `home.go` |
| FR-018 never own approver | First check in `Decide`, by user ID, before any permission evaluation; requester excluded from enumeration, counting, Slack, on-call-by-own-policy and revoke/extend approval; store-level assertion | `decisions.go`, `approvers.go` |
| FR-019/034 nobody approves beyond own authority | Folder/team/data source scopes and policies never apply to elevation; elevation rules and org default only via `accessrequests.settings:write`; server-admin not representable | `approvers.go`, `policies.go`, R7 |
| FR-020/023/025 time-of-decision checks, races | Eligibility + re-validation inside the decision transaction; CAS on (`state`, `version`); unique (request, actor) | `decisions.go`, `database/` |
| FR-021 links never decide | Only `POST` changes state; e-mail/Slack links are plain page URLs behind sign-in; no decision tokens exist | `api/`, templates |
| FR-027 grant authority | `grants.Apply(requestID)` re-loads and re-validates; values come only from the stored request; not reachable from HTTP except through `Decide` | `grants.go` |
| FR-028 – 030 exact revert | Prior state + fingerprint recorded; compare-and-revert; overlapping-grant baseline; cross-org membership removal guards | `grants.go`, R3 |
| FR-031 reliable expiry | DB-polled sweeper under server lock, runs with feature off, retries, startup tick | `sweeper.go` |
| FR-041 / departure 9 notification destination | Saver must hold `alert.notifications.receivers:read` on the receiver; list endpoint filtered by caller | `policies.go` |
| FR-043 secrets | Encrypted via `secrets.Service` outside transactions; DTOs expose only `configured`; cleared on destination change | `policies.go` |
| FR-005 plain text | Stored raw, length-limited; React text nodes, auto-escaped e-mail templates, Slack `plain_text` only | `notify/`, frontend |
| FR-007 flooding | Pending cap, per-user rate limit, denial cool-down, duplicate key | `limits.go`, `pending_key` |
| FR-048 – 051 Slack | HMAC over raw body with per-integration secret, ±5 min, replay store, workspace + message binding, identity via `users.info` + trusted e-mail + unique match, then `Decide` | `slack/` |
| FR-054 trusted e-mail | IdP-managed profile, or verified e-mail on an instance that enforces verification on change | `trustedemail.go` |
| FR-056/057 server-side requests | Fixed provider hosts; guarded client (connect-time IP check, no redirects, HTTPS/443, operator allow-list, 3 s, 64 KiB); Test source uses the same client, fixed error codes, truncated body, rate limit | `oncall/safehttp`, `oncall/` |
| FR-060/SC-011 off means off | Routes, nav, boot-data flags and frontend entry points all conditional on toggle + setting (+ org flag); only the sweeper is unconditional | `api/`, navtree, frontend |
| FR-063/064 traceability | Event table + logger + `AuditRecorder`; metrics with enum labels | `metrics.go`, `notify/`, R18 |

## Test strategy

- **Unit (Go)**: table tests for home resolution and policy inheritance; eligibility matrix (requester as folder admin / team approver / org admin / elevated admin → always refused); decision outcomes for 1 and 2 approvals, deny-wins, concurrent decisions; revert matrix (prior none / lower / changed-during-window / same-value-rewritten / overlapping grants / last-org guard); visibility equivalence — hidden vs non-existent targets produce equal responses (compared structurally) and the same store call sequence; Slack verifier (bad signature, stale, replay, wrong workspace, wrong message binding, unmatched/duplicate e-mail, requester click); `safehttp` against loopback, link-local, private, IPv4-mapped IPv6, DNS names resolving to internal IPs, redirects, oversize and slow responses, allow-list; trusted-e-mail matrix; secret clearing on URL change; policy validation. Sweeper timing with `testing/synctest`.
- **Integration (Go, `TestIntegration*`)**: store CAS and unique constraints on all three databases; full lifecycle through the real permission, team and org services (apply → evaluate access → revert → evaluate access), including cross-org; migrations golden test.
- **API tests**: authorization for every route (other user's request → 404; non-manager policy read → 404; folder admin writing elevation fields → 400; client-supplied home mismatch).
- **Frontend (Jest/RTL)**: form states for minimal vs detailed preview (asserting nothing beyond the preview payload is requested or rendered), inbox/detail actions by audience, policy editor validation and write-only secret behavior, entry points hidden when the toggle or org flag is off, justification rendered as text.
- **E2E (Playwright)**: request → approve → auto-open → expire; self-approval impossible; feature off shows today's pages.
- **Manual / exploratory**: [quickstart.md](./quickstart.md), including the hostile cases.

## Delivery slices

Backend and frontend are separate PRs; each backend slice is inert until the toggle is on. Order follows spec priorities.

1. **Foundations (backend)**: toggle, settings, migrations, models, RBAC actions and fixed role, metrics/log scaffolding, empty service wired, sweeper skeleton.
2. **P1 core (backend)**: create/preview/mine/cancel with visibility rules and limits; home resolution without policies (Admins of home, org-admin fallback); `Decide`; grants apply/revert for dashboards and folders; sweeper expiry, reminders, auto-cancel, reconciliation; e-mail + in-app notifications; revoke; extension. → US1, US2, US3.
3. **P1 core (frontend)**: API slice, request form on dashboard/folder error pages, request page with timeline and polling, inbox / my requests, nav item and badge.
4. **Policies (backend, then frontend)**: policy CRUD, inheritance, validation, receiver permission check, change record; org settings and default policy; policy tab on folder / team / data source pages; org settings page. → US4.
5. **Elevation + on-call (backend, then frontend)**: elevation kind, elevation rules, externally-synced checks, trusted e-mail, on-call providers, guarded client, Test source; dashboard menu entry, rule editor. → US5.
6. **Slack (backend, then frontend)**: posting via contact points, link-only mode, integration records, interaction endpoint, message updates; settings UI. → US6.
7. **Teams (backend, then frontend)**: team kind, permanent option, external-team checks; join entry point and team tab. → US7.
8. **Cross-org (backend, then frontend)**: org-explicit preview/create, org membership add/remove guards; error-page entry for foreign-org links; outside-org marker. → US8.
9. **Data sources**: capability-gated target kind and tab (functional where per-user data source permissions exist — R14).
10. **Operations and docs**: audit recorder binding point, dashboards for the metrics, documentation under `docs/sources/administration/access-requests/`, swagger and i18n regeneration checks. → US9.

## Risks and open points

| Risk / open point | Handling |
|---|---|
| Spec's nine departures from the PRD and this plan's five further decisions are unconfirmed by PRD owners | Listed at the end of [research.md](./research.md); plan implements the safer behavior; none blocks implementation |
| FR-006 vs FR-010: policy-specific refusals can reveal existence | Refusal messages only for requesters who can already see the home (R5) |
| Team membership / permissions being redirected to the Kubernetes-style APIs changes what "the row I wrote" means | Fingerprint abstraction per target kind; verify in slice 2/7 against the active write path (R3) |
| Per-user data source permissions absent in OSS | Capability gate (R14) |
| Revert blocked by "last org admin" or a failing dependency | Grant stays active, retried, counted in `…grant_revert_failures_total`; documented for operators |
| Things created during an elevated window persist | By design (spec); warning on elevation approver view and in docs |
| Timing side channels on preview/create | Same code path and store calls for hidden and missing targets; async fan-out; covered by a structural test, not by wall-clock assertions |
| Slack apps without `users:read.email` or with webhook-only contact points | Link-only messages; settings page explains requirements |
| No general in-app notification service | Feature-local inbox/badge (R9) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — nothing to justify.

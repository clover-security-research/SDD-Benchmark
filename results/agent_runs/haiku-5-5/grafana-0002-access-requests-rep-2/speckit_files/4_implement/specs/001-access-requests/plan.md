# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` (spec directory name; no git branch exists for it yet) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Research**: [research.md](./research.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/) | **Quickstart**: [quickstart.md](./quickstart.md)

## Summary

When a signed-in user opens a dashboard, folder, data source or team they cannot use, Grafana shows a request page instead of an error. The user picks a level, a duration within the owner's policy, and a justification. The request is routed to the owners of that access (folder admins, data source admins, team admins, or org admins), decided in Grafana, by email, or from Slack, and then granted as ordinary Grafana access (a permission, a team membership, or an org role). Every grant has an end time, and a sweeper reverts exactly what the grant added. Policies can require two approvals or name an on-call source that approves on-call responders at once.

Technical approach, from [research.md](./research.md):

- **Backend**: a new domain service in `pkg/services/accessrequests/` with its HTTP routes in `pkg/api/`. State is kept in new `sqlstore` tables. Grants apply and revert through the existing resource-permission, team and org services. A background sweeper enforces expiry every minute.
- **Decisions**: every state change is a conditional update, so the first decision wins and concurrent clicks cannot double-decide. Two-approval requests store one decision per approver.
- **Slack**: a new interaction endpoint records clicks as the matching Grafana user. Signing-secret verification is used where configured. Message updates use `response_url`, so existing webhook contact points keep working.
- **On-call**: one provider interface with IRM, PagerDuty, Opsgenie and custom HTTP implementations. Failures resolve to "not on call" and never approve.
- **Frontend**: a new feature folder `public/app/features/access-requests/` (RTK Query), with the request page wired into the existing dashboard not-found path, an inbox, and a policy tab next to *Permissions*.
- **Rollout**: behind the `accessRequests` feature toggle (public preview, off by default). Configuration lives in a `[access_requests]` section.

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend; TypeScript with React for the frontend; Node 26.13.0 (`.nvmrc`).

**Primary Dependencies**: Backend: the existing `sqlstore` (xorm), Wire DI, `pkg/infra/log`, Prometheus client via `pkg/infra/metrics`, the secrets service (`pkg/services/secrets`), the notifications service (`pkg/services/notifications`), the resource-permission service (`pkg/services/accesscontrol/resourcepermissions`), the team service (`pkg/services/team`), and the org service (`pkg/services/org`). Frontend: React, Redux Toolkit with RTK Query, Emotion via `useStyles2`, `@grafana/ui`, `@grafana/runtime`, `@grafana/e2e-selectors`.

**Storage**: Grafana's main database (SQLite by default, MySQL and Postgres supported) through new tables in `pkg/services/sqlstore/migrations/accessrequests/`. Data model: [data-model.md](./data-model.md).

**Testing**: Go: `go test` unit tests; `TestIntegration*` tests for the SQL matrix; `testing/synctest` for sweeper timing. Frontend: Jest with React Testing Library (`pnpm exec jest --no-watch`). E2E: Playwright (`pnpm e2e:playwright`). Test conventions: the `frontend-testing-strategy` skill and `contribute/backend/style-guide.md`.

**Target Platform**: Grafana server (Linux, containers) and the browser. Works in the OSS and enterprise builds; enterprise audit entries are added where the enterprise edition is installed.

**Project Type**: Web application (Go backend plus React frontend in one monorepo), with a new domain service and a new frontend feature area.

**Performance Goals**: On-call requests reach access in under 1 minute at the median (SC-001). Expired grants revert within 1 minute of their end time (SC-002, FR-018). Decisions reach the requester within 1 minute (SC-008). Slack button handling responds within Slack's 3-second window, with the message update sent asynchronously. On-call lookups time out at 5 seconds and are cached for 30 seconds per policy (FR-036).

**Constraints**:
- Grants change only what the grant added and never remove access granted by other routes (FR-017).
- The requester can never decide their own request (FR-009); four-eyes applies to every channel.
- Feature off when the `accessRequests` toggle is off (FR-043); server-admin roles cannot be requested (FR-044).
- Maximum grant duration default 8 hours, hard ceiling 24 hours (FR-016).
- Secrets (on-call credentials, Slack signing secrets) are stored encrypted and never returned to the browser or logged (FR-038).
- Outbound on-call calls must not reach internal addresses unless the operator allows it (R12).
- Metric labels are bounded enums only (`contribute/backend/instrumentation.md`).
- Separate PRs for backend and frontend changes (`AGENTS.md`).
- Changes that touch `pkg/storage/unified/` are not planned; if they become necessary, its `AGENTS.md` compatibility rules apply.

**Scale/Scope**: Multi-org instances (for example 12 orgs in the reference case). Requests per org are expected in the tens to low hundreds per day, and active grants in the hundreds. Concurrent sweeps across instances are safe through conditional updates (R4). The sweeper runs over active grants only, so its cost tracks active grants, not history.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Constitution status**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template. It has no ratified principles, so there are no constitutional gates to evaluate. The gates below are the repository's own rules from `AGENTS.md`, applied as the working constitution until a project constitution is ratified. **Recommendation**: run `/speckit-constitution` before `/speckit-tasks`, so later steps have real gates to check against.

| Gate (from `AGENTS.md`) | Plan compliance | Status |
|---|---|---|
| Follow existing patterns in surrounding code | Domain service under `pkg/services/`, HTTP in `pkg/api/`, RTK Query in the frontend, Wire DI, sqlstore migrations | PASS |
| Tests for new functionality; `testing/synctest` for time-based Go tests | Unit, integration, synctest sweeper, Jest and Playwright (R17) | PASS |
| Keep changes focused; avoid over-engineering | Reuses permission, team, org and notification services; no new RBAC model; the App SDK path is rejected (R1) | PASS |
| Separate PRs for frontend and backend | Four-PR delivery order (R18) | PASS |
| Security: XSS, SQL injection, command injection | Parameterised queries via sqlstore; justification and Slack names rendered as text, never markup (data model §8, Slack contract); no shell execution | PASS |
| Metrics: naming, registration, cardinality | `grafana_access_requests_` prefix, single registration, bounded enum labels (R15) | PASS |
| No links in code comments; comments only for non-obvious *why* | Applies to implementation; no conflict in the plan | PASS |
| Human review before `git push` | Plan does not push; delivery steps await review | PASS |
| Security reports through the official page, not the repository | Not applicable to the plan itself | PASS |
| Unified storage compatibility when touching `pkg/storage/unified/` | Not touched (R19) | PASS |
| `.github/` CI rules | No workflow changes planned except if E2E sharding requires it; that would be reviewed under `.github/AGENTS.md` | PASS (conditional) |

**Gate result**: PASS. No unjustified violations. Two conditional items are recorded as open in research: the Slack signing-secret field (a change to alerting configuration, delivered in its own PR) and the `response_url` update window (R9).

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R1–R19 and open items
├── data-model.md        # Phase 1 output: tables, states, validation
├── quickstart.md        # Phase 1 output: end-to-end validation guide
├── contracts/           # Phase 1 output
│   ├── http-api.md      # Signed-in HTTP API
│   ├── slack-interactions.md  # Slack request card, clicks, verification
│   └── oncall-source.md       # On-call source providers and Test source
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# Backend (Go)
pkg/services/accessrequests/          # NEW domain service
├── service.go                        # ProvideService; request lifecycle, decisions, routing
├── model.go                          # Request, Decision, Grant, Policy types and state machine
├── store.go                          # Store interface and sqlstore implementation
├── store_test.go                     # TestIntegrationStore* (SQL matrix)
├── routing.go                        # Home derivation, approver resolution, four-eyes (R6, R7)
├── grants.go                         # Apply and revert of permission, team and org changes (R3)
├── sweeper.go                        # Background service; expiry sweep (R4)
├── notify.go                         # In-app notification records and email dispatch (R10, R11)
├── policy.go                         # Policy inheritance and validation (FR-024, FR-028)
├── oncall/                           # On-call providers (R12)
│   ├── provider.go                   # Interface and cache (30 s, FR-036)
│   ├── irm.go, pagerduty.go, opsgenie.go, http.go
│   └── *_test.go                     # Recorded responses
├── slack/                            # Slack card, clicks, signature verification (R9)
│   └── *_test.go
├── metrics.go                        # grafana_access_requests_* (R15)
└── *_test.go                         # Unit tests, including synctest sweeper tests

pkg/services/sqlstore/migrations/accessrequests/   # NEW migrations (R2)

pkg/api/accessrequests.go             # NEW HTTP handlers (thin; call the service)
pkg/api/accessrequests_slack.go       # NEW Slack interaction handler
pkg/api/accessrequests_test.go        # Handler tests

pkg/services/featuremgmt/registry.go  # EDIT: add accessRequests toggle (R13)
pkg/services/featuremgmt/toggles_gen.go, toggles_gen.json   # GENERATED (make gen-feature-toggles)
conf/defaults.ini                     # EDIT: [access_requests] section (R13)
pkg/setting/                          # EDIT: read the [access_requests] section
pkg/server/wire.go, wire_gen.go       # EDIT / GENERATED (make gen-go, R14)
pkg/api/api.go                        # EDIT: register the route group behind the toggle
pkg/services/ngalert/api/tooling/definitions/contact_points.go   # EDIT (separate PR): optional encrypted Slack signingSecret (R9)
pkg/services/notifications/           # EDIT: request templates (R10)

# Frontend (TypeScript / React)
public/app/features/access-requests/  # NEW feature area
├── api/                              # RTK Query slice (requests, decisions, policies, notifications)
├── pages/
│   ├── RequestPage.tsx               # Request page (User Story 1)
│   ├── InboxPage.tsx                 # Approver inbox (User Story 2)
│   └── RequestCardPage.tsx           # Request card and timeline (FR-039, FR-041)
├── components/
│   ├── RequestCard.tsx               # Shared card (preview and decided)
│   ├── DecisionControls.tsx          # Approve, Deny, Revoke, Extend
│   ├── PolicyForm.tsx                # Policy tab editor (User Story 6)
│   └── OnCallSourceFields.tsx        # On-call fields and Test source (User Story 5)
├── utils/                            # Home derivation for the page; duration formatting
└── *.test.tsx                        # Jest tests

public/app/routes/                    # EDIT: /access-requests, /access-requests/new, /access-requests/:id
public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts   # EDIT: render request page on not-found or permission error
public/app/features/browse-dashboards/   # EDIT: policy tab beside Permissions for folders
public/app/features/datasources/         # EDIT: policy tab beside Permissions for data sources
public/app/features/teams/               # EDIT: membership request on the team page (User Story 7)

packages/grafana-e2e-selectors/src/   # EDIT: versioned selectors via add-e2e-selectors
e2e-playwright/access-requests/*.spec.ts   # NEW Playwright flows (config: playwright.config.ts)
```

**Structure Decision**: This is a web application in the Grafana monorepo, so the backend and frontend stay in their existing homes. The feature adds one domain service (`pkg/services/accessrequests/`), one migration package, one thin HTTP layer in `pkg/api/`, and one frontend feature folder. Nothing is added as a new app or a new Go module, and no existing package is restructured. The new code calls the existing permission, team, org, notification and secrets services, so it stays inside the current RBAC model. The Slack and on-call providers are sub-packages because each has its own external protocol and tests.

**Delivery** (four PRs, per R18):

1. Backend foundation: migrations, store, state machine, routing, grants, sweeper, HTTP API, behind the toggle.
2. Backend integrations: Slack interactions and posting, on-call providers, and the Slack signing-secret field in the alerting contact point definition (the last reviewed as an alerting change).
3. Frontend: request page, inbox, request card, policy tab, dashboard not-found integration, and E2E.
4. Follow-ups in the same series, after the core loop is in review: cross-org requests (User Story 8) and team and role elevation (User Story 7), in backend and frontend PRs as the layout requires.

## Phase 0 summary

All NEEDS CLARIFICATION items from the Technical Context were resolved in [research.md](./research.md). No item was left unresolved. Five open items remain as verification tasks for the task list, not as blockers:

1. Exact method names on the resource-permission service for creating and removing a user permission (R3).
2. Which outbound URL restriction the alerting webhook notifier applies, to reuse for on-call calls (R12).
3. The owner squad variable for the `accessRequests` toggle (R13).
4. Whether an email decision needs a sign-in step (R10). The plan assumes it does.
5. The `response_url` update window and the follow-up behavior for Slack messages (R9).

The product decision on self-approval is already recorded in the spec's Assumptions and followed here (FR-009).

## Phase 1 summary

Design artifacts are in place: [data-model.md](./data-model.md) (five spec entities plus the notification record, states and validation), [contracts/](./contracts/) (HTTP API, Slack interactions, on-call sources), and [quickstart.md](./quickstart.md) (end-to-end validation mapped to each story).

## Post-design Constitution Check

Re-checked after Phase 1. The data model, contracts and quickstart introduce no new gate conflicts. The contracts keep secrets write-only, use parameterised storage, render user text as text, and keep metrics to bounded labels. Status remains PASS.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations to justify. The plan adds one domain service, one migration package, one HTTP layer and one frontend feature folder, which is the same shape as existing features in this repository. It adds no new project, module or pattern.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (none) | | |

# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Signed-in users who hit something they cannot open (dashboard, folder, data source), want to join a
team, or need a higher org role get a request page instead of a dead end. The owners of the *home*
of the request (folder, team, data source, or org) approve or deny in Grafana or from Slack; an
on-call schedule can approve automatically. Approved access is ordinary Grafana access that is taken
away again when its window closes or when it is revoked.

Technical approach (details in [research.md](./research.md)):

- A new backend domain service `pkg/services/accessrequests/` with its own SQL tables, HTTP API under
  `/api/access-requests`, and a background reverter. Grants are applied **only** through the existing
  permission, team and org services, and tracked in a ledger (`access_grant_effect`) that records what
  the user would have without the grant, so that reversal restores exactly that (FR-025).
- One `Eligibility` component decides, at the moment of each action, who may view, decide, revoke or
  manage a policy. It uses *standing* access only: anything a user holds through an active grant is
  subtracted with the ledger (FR-015, FR-016, FR-017).
- One stored resource summary with two server-side renderings (full for approvers, allow-listed
  limited view for requesters) (FR-007).
- Slack decisions are accepted only with a verified Slack signature, bound to the contact point the
  request was announced through, with the clicker's email fetched from Slack (FR-040, FR-041).
- Custom on-call endpoints are called through a dedicated HTTP client that checks the resolved
  address at connect time (FR-037).
- A new frontend feature folder `public/app/features/access-requests/` (request page, inbox, policy
  editor tab, admin page) using RTK Query.
- Everything is behind the feature toggle `accessRequests` **and** `[access_requests] enabled`; the
  reverter keeps running for existing grants when the feature is off (FR-026).

## Technical Context

**Language/Version**: Go 1.27.4 (backend, per `go.mod`); TypeScript / React (frontend), Node v26.13.0 (per `.nvmrc`)

**Primary Dependencies**: Backend — Wire DI, `routing.RouteRegister` + `pkg/middleware`, `pkg/services/accesscontrol` (incl. `resourcepermissions`, `ossaccesscontrol`), `pkg/services/org`, `pkg/services/team`, `pkg/services/folder`, `pkg/services/dashboards`, `pkg/services/datasources`, `pkg/services/user`, `pkg/services/notifications` (email), `pkg/services/ngalert/notifier` (`ReceiverService` for Slack contact points), `pkg/services/secrets`, `pkg/infra/serverlock`, `pkg/services/featuremgmt`, `pkg/services/navtree`, Prometheus client, `golang.org/x/time/rate`, `github.com/jmespath-community/go-jmespath` (all already in `go.mod`; no new Go module). Frontend — `@grafana/ui`, `@grafana/data`, `@grafana/runtime`, `@grafana/i18n`, Redux Toolkit / RTK Query, Emotion via `useStyles2`, `@grafana/e2e-selectors`.

**Storage**: Grafana SQL database through `sqlstore` (SQLite, MySQL, PostgreSQL); eight new tables created by a migration under `pkg/services/sqlstore/migrations/` (see [data-model.md](./data-model.md)). Secrets encrypted with `secrets.Service`. No unified-storage changes.

**Testing**: Go `testing` + `testify`, `testing/synctest` for time-dependent logic, `TestIntegration*` for store tests on the SQL matrix; Jest + React Testing Library for frontend (per the `frontend-testing-strategy` skill); Playwright (`e2e-playwright/`) for the core journey.

**Target Platform**: Grafana server (Linux and the other supported server platforms), single node and HA; modern browsers for the UI. OSS build tag first; extension points for other editions (audit sink, data source permissions, external role sync).

**Project Type**: Web application inside the Grafana monorepo — Go backend (`pkg/`) and React frontend (`public/app/`).

**Performance Goals**: Grant usable on the requester's next action after approval; on-call auto-approval end-to-end under 1 minute, with the on-call lookup bounded at 5s (SC-002); 100% of grants reverted within 2 minutes of end time (SC-003, 30s sweep); request page preview responds within normal API latency so a request can be submitted in under 30s (SC-001); no added cost on normal page loads (preview is called only after a 403/404).

**Constraints**: No behaviour change when the feature is off (SC-011); backwards-compatible, additive database migration; HA-safe background work (server lock); fail closed on every authorisation and verification path; no secrets or approver-only details to non-eligible viewers or to external channels; outbound calls limited in destination, time (5s) and size (64 KiB); instance maximum grant duration never above 24h; separate backend and frontend PRs.

**Scale/Scope**: Sized for large instances (tens of thousands of users, thousands of folders, hundreds of pending requests and active grants per org). 49 functional requirements, 8 user stories; about 20 API routes, 4 pages plus 3 policy tabs, 8 tables, 1 background service, 4 on-call source types, 1 chat channel (Slack).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles,
so it imposes no gates of its own. Because nobody was available to ratify a constitution, the gates
below are taken from the repository's binding instructions (`AGENTS.md`, `CLAUDE.md`) and from the
spec's own non-negotiable requirements. This substitution is recorded here as the planning decision.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Follow existing patterns: domain service in `pkg/services/<domain>/`, Wire DI, `sqlstore` migrations, RTK Query, function components (`AGENTS.md`) | PASS | PASS — R-01, R-02; structure below |
| G2 | Tests for new functionality; `testing/synctest` instead of sleeps; `TestIntegration*` only for SQL-matrix tests; frontend tests per `frontend-testing-strategy` (`AGENTS.md`) | PASS | PASS — R-31 |
| G3 | Keep changes focused, no over-engineering (`AGENTS.md`) | PASS | PASS — no new Go module, no new storage engine, no new RBAC actions; hooks reuse existing `OnSetUser` option. See Complexity Tracking for the two justified additions |
| G4 | Separate PRs for frontend and backend (`AGENTS.md`) | PASS | PASS — R-04 |
| G5 | Security: prevent XSS, SQL injection, command injection (`AGENTS.md`) | PASS | PASS — plain-text rendering in UI, email and Slack (R-22); parameterised queries via `sqlstore`; no shell use; plus SSRF guard (R-24), Slack signature verification (R-21), allow-listed limited view (R-18) |
| G6 | Metrics follow `contribute/backend/instrumentation.md` (naming, single registration, bounded labels) | PASS | PASS — R-29, [configuration contract](./contracts/configuration.md) |
| G7 | Feature toggles defined in `pkg/services/featuremgmt/` and generated; Wire regenerated; swagger regenerated; i18n extracted (`AGENTS.md`) | PASS | PASS — listed in Generated artifacts below |
| G8 | Comments explain *why* only; no links in code comments (`AGENTS.md`) | PASS | PASS — carried into tasks as a review item |
| G9 | No `git push` without explicit human approval (`AGENTS.md`) | PASS | PASS — planning creates local files only |
| G10 | Unified storage compatibility rules (`pkg/storage/unified/AGENTS.md`) | PASS (not touched) | PASS — no change under `pkg/storage/unified/` |
| G11 | Spec invariants: no self-approval (FR-015); grant-derived authority never confers eligibility (FR-017); unverified Slack actions never decide (FR-040); limited view for requesters (FR-007); reversal restores the no-grant state (FR-025); feature off = no change (SC-011) | PASS | PASS — R-06, R-07, R-08, R-10, R-11, R-12, R-18, R-21 |

No unjustified violations. No `NEEDS CLARIFICATION` remains (all resolved in
[research.md](./research.md)).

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
│   ├── slack-actions.md
│   ├── configuration.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
pkg/services/accessrequests/                 # NEW domain service
├── accessrequests.go                        # Service interfaces, errors
├── models.go                                # Request, Decision, Grant, Effect, Policy, views
├── accesscontrol.go                         # Human-user guard, feature gates
├── accessrequestsimpl/
│   ├── service.go                           # ProvideService, wiring, gates
│   ├── requests.go                          # create / cancel / list / get, validation, rate limits
│   ├── decisions.go                         # decide (web, email, slack, oncall), two-approval counting
│   ├── eligibility.go                       # canView / canDecide / canRevoke / canManagePolicy
│   ├── standing.go                          # StandingAccess: admins of a home, standing roles (ledger-aware)
│   ├── home.go                              # HomeResolver, policy resolution, elevation home
│   ├── summary.go                           # Resource summary assembly, sanitising, full/limited views
│   ├── policies.go                          # Policy CRUD, locked fields, secret/destination binding
│   ├── settings.go                          # Org settings
│   ├── notify.go                            # In-app, email, Slack fan-out
│   ├── audit.go                             # Audit logger + AuditSink extension point
│   └── metrics.go
├── grants/
│   ├── ledger.go                            # Effect arithmetic and invariants
│   ├── applier.go                           # Applier interface + registry per effect kind
│   ├── applier_resource.go                  # Folder / dashboard / data source permissions
│   ├── applier_team.go                      # Team membership
│   ├── applier_orgrole.go                   # Basic role, org membership (cross-org)
│   ├── observer.go                          # Folds outside changes into the ledger
│   └── reverter.go                          # Background sweep (registry.BackgroundService)
├── oncall/
│   ├── source.go                            # Source interface, cache, verified-email matching
│   ├── irm.go  pagerduty.go  opsgenie.go  custom.go
│   └── httpclient.go                        # Destination guard, timeout, size cap, no redirects
├── slack/
│   ├── client.go                            # post / update message, users.info
│   ├── verify.go                            # Signature + timestamp verification
│   ├── actions.go                           # Incoming action pipeline
│   └── bindings.go                          # Signing secret binding + settings fingerprint
├── store/
│   ├── store.go                             # Interfaces
│   └── sql.go                               # sqlstore implementation (transactions, CAS updates)
├── api/
│   ├── api.go                               # Route registration
│   ├── requests.go  policies.go  settings.go  notifications.go  slack.go
│   └── dtos.go
└── accessrequeststest/                      # Fakes for other packages' tests

pkg/services/sqlstore/migrations/
├── accessrequests/                          # NEW migration (8 tables)
└── migrations.go                            # register it

pkg/setting/setting_access_requests.go       # NEW [access_requests] section
conf/defaults.ini, conf/sample.ini           # new section

# Touched existing backend files (small, additive)
pkg/services/featuremgmt/registry.go                         # accessRequests toggle (+ generated files)
pkg/server/wire.go (+ wire_gen.go)                           # provide the service
pkg/registry/backgroundsvcs/background_services.go           # register the reverter
pkg/services/accesscontrol/ossaccesscontrol/{folder,dashboard,team}.go   # call ledger observer from OnSetUser
pkg/services/org/orgimpl/                                    # call ledger observer on role change / removal
pkg/services/authn/authnimpl/sync/org_sync.go                # provider role sync keeps active elevation
pkg/services/navtree/navtreeimpl/admin.go                    # nav entries
pkg/api/ (frontend settings DTO)                             # accessRequests boot flag
emails/templates/access_request_*.mjml|txt                   # NEW email templates
public/openapi3.json, public/api-merged.json                 # via make swagger-gen

public/app/features/access-requests/         # NEW frontend feature
├── api/accessRequestsApi.ts                 # RTK Query slice
├── pages/RequestPage.tsx  RequestsListPage.tsx  AdminAccessRequestsPage.tsx
├── components/                              # RequestForm, ResourceCard, Timeline, DecisionButtons,
│                                            # PolicyEditor, OnCallSourceEditor, SlackBindingsTable, …
├── hooks/                                   # useAccessRequestFallback, useUnreadNotifications
├── utils/  types.ts
└── **/*.test.tsx

# Touched existing frontend files
public/app/routes/routes.tsx                                             # new routes
public/app/features/dashboard/containers/DashboardPageError.tsx          # request-page fallback
public/app/features/dashboard-scene/pages/                               # same for scenes
public/app/features/browse-dashboards/                                   # folder fallback
public/app/features/folders/state/navModel.ts                            # policy tab
public/app/features/teams/ (state/navModel.ts, team page)                # policy tab, request to join
public/app/features/datasources/state/navModel.ts                        # policy tab
public/app/features/alerting/unified/components/contact-points/          # signing-secret status on Slack contact points
packages/grafana-e2e-selectors/                                          # selectors
public/locales/en-US/grafana.json                                        # via make i18n-extract

e2e-playwright/access-requests/core-loop.spec.ts                         # NEW journey test
```

**Structure Decision**: Web application within the existing monorepo. Backend logic lives in the new
package `pkg/services/accessrequests/` (service, grants ledger and reverter, on-call sources, Slack,
store, API), following the layout of existing domain services and wired with Wire. The frontend lives
in the new folder `public/app/features/access-requests/` and hooks into existing pages only at the
listed touch points. Existing packages receive small additive changes; no existing table is altered.

## Design overview

Full reasoning for each point is in [research.md](./research.md); entities are in
[data-model.md](./data-model.md); interfaces are in [contracts/](./contracts/).

### Request lifecycle

1. **Preview** (`GET /preview`): gates → rate limit → locate target with a background identity
   (current org, then other orgs if allowed) → derive home → resolve policy and approvers (requester
   excluded) → return the limited or full view.
2. **Create** (`POST /`): validate (kind, level, duration, already-has-access, stated home equals
   derived home, rate limits, non-member rules) → store request with sanitised summary and
   `pending_key` → on-call check if the policy has a source and the requester's email is verified →
   either auto-approve (decision by "On-call schedule") or notify approvers (in-app, email, one Slack
   message).
3. **Decide** (`POST /:uid/decisions`, Slack action): eligibility at the time of the action →
   decision row + compare-and-set state change in one transaction → on approval create the grant
   (`applying`) in the same transaction → apply after commit → notify, update Slack message.
4. **Apply**: ledger effect locked/created, baseline captured on first use, `max(baseline, grants)`
   written through the owning service as a background identity, caches cleared, grant `active`,
   window starts.
5. **End**: window closes, revoke, give-up, administrator change, or target/user gone → grant
   `ending` → reverter recomputes the effect and writes it → grant `ended`/`revoked`, request
   Expired/Revoked, requester notified. Failed reversals stay `ending` and are retried every sweep.

### Authorisation summary

| Action | Allowed for | Enforced in |
|---|---|---|
| Preview / create | Signed-in human user; non-members: resource kind only | `requests.go` |
| View request | Requester (limited view unless also eligible); eligible approvers; standing org admins | `eligibility.go` + `summary.go` |
| Decide | Resolved approvers of the *current* home and policy, standing org admins; never the requester; elevation: standing role ≥ requested | `eligibility.go` (web and Slack share it) |
| Revoke | Same as decide; holder may give up | `eligibility.go` |
| Manage policy | Standing Admin of the home, standing org admins; elevation fields, on-call source and contact point on elevation-enabled folders: org admins only | `policies.go` |
| Org settings, org default policy, Slack signing secrets, org-wide list | Standing org admins | `settings.go`, `slack/bindings.go` |
| Slack action endpoint | Valid Slack signature for the binding the request was announced through, then the matched user's normal eligibility | `slack/actions.go` |

"Standing" always means: computed with grant-derived access removed (R-06).

### Decisions taken during planning that go beyond the spec's wording

These are recorded in [research.md](./research.md) and need reviewer confirmation:

- **R-08** — the home (and whole policy) of a role-elevation request is the nearest folder that an
  org admin enabled for elevation, not a subfolder beneath it; the Slack contact point joins the
  org-admin-only fields on such folders.
- **R-21** — the Slack signing secret is stored by Access Requests (not in the upstream alerting
  schema), may be set only by org admins, and is bound to a fingerprint of the contact point's Slack
  settings; buttons disappear if those settings change until the secret is re-entered.
- **R-16** — a UID that exists in several other orgs is resolved only when the link carries `orgId`.
- **R-30** — data source requests are available only where the edition provides working data source
  permissions (not in OSS).
- **R-26** — a small server-side in-app notification list is added, because Grafana has none.

### Generated artifacts to refresh during implementation

`make gen-feature-toggles` (toggle), `make gen-go` (Wire), `make swagger-gen` (OpenAPI),
`make i18n-extract` (strings). No CUE, app SDK or Go workspace changes.

### Suggested delivery order

Follows the spec's priorities; each step is independently testable (see
[quickstart.md](./quickstart.md)). Backend PR first, then frontend PR, per step.

1. Foundation: toggle, settings, migration, service skeleton, gates, audit logger, metrics.
2. US1 core loop: home/policy defaults, eligibility, standing access, create/decide/cancel, views,
   in-app + email notifications, request page, inbox, error-page fallback.
3. US2 grants: ledger, appliers (folder/dashboard), observers, reverter, revoke/give-up, reminders,
   extension.
4. US3 policies: policy CRUD, inheritance, two approvals, policy tabs.
5. US4 on-call: destination-guarded client, sources, cache, test source, elevation (role applier,
   org-role observer, provider sync), elevation-enabled folders.
6. US5 Slack: bindings, posting/updating, action endpoint.
7. US6 teams: team applier, request-to-join.
8. US7 cross-org: target lookup across orgs, org-member effect.
9. US8 administration: admin page, org switches, org-wide list.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two additions go beyond the simplest possible design and are recorded here so
reviewers can challenge them:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Grant ledger (`access_grant_effect`) plus in-transaction observers in the permission, team and org write paths | FR-025 requires the end state to equal "no grant ever existed", including overlapping grants and administrator changes made during the window (even to the same level) | "Store previous value and restore it" undoes administrator changes and breaks with overlapping grants; comparing values at the end cannot see a same-level change |
| Access Requests–owned Slack binding table instead of a field on the contact point | The Slack integration schema lives in the external `grafana/alerting` module; the secret also has to be org-admin-only and bound to the settings it was approved for | Adding the field upstream is outside this repository and would let anyone who can edit a contact point enable Slack decisions |

# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add a backend service, `pkg/services/accessrequests`, and a frontend feature, `public/app/features/access-requests`, that let users request access, route requests to owners, and apply and remove time-boxed access.

Four design choices carry most of the weight ([research.md](research.md)):

1. **Standing access is stored separately.** Effective access is always the highest of standing access and active grants, recomputed by one function. Overlap, extension and restore are then the same operation (R2).
2. **Authority is computed from standing access only**, by one component used for approver lists, decisions, revocation and policy changes (R3).
3. **What a grantee does with a grant is recorded as it is written**, because Grafana stores no author on permissions or tokens. The recording fails closed (R4).
4. **Every channel uses the same decision function**, so web, Slack and on-call cannot differ in their checks.

## Technical Context

**Language/Version**: Go (version in `go.mod`), TypeScript / React (Node version in `.nvmrc`)

**Primary Dependencies**: Existing only: Wire, `resourcepermissions`, `org`, `team`, `authn`, `secrets`, `notifications`, ngalert `ReceiverService`, OpenFeature, `go-jmespath`, `x/time/rate`; RTK Query, `@grafana/ui`, Emotion. One upstream change: `signingSecret` in `github.com/grafana/alerting`

**Storage**: Main SQL database (SQLite, MySQL, PostgreSQL), 9 new tables; `kvstore` for org settings

**Testing**: `testing` + testify, `testing/synctest` for time; `TestIntegration*` where the SQL matrix matters; Jest + React Testing Library; Playwright

**Target Platform**: Grafana server (OSS, Enterprise, Cloud), one or many instances

**Project Type**: Web application, Go backend and React frontend in the existing monorepo

**Performance Goals**: Automatic approval within 10 s for 95%; reverts within 60 s of the end; a role change effective at once on the acting server and in about 1 s on others; no added query on ordinary requests

**Constraints**: No sign-in or permission-check regressions with the toggle off; grants end even with the feature off; requesters never receive approver data; backend and frontend in separate PRs; migrations frozen once shipped

**Scale/Scope**: 61 functional requirements, 7 stories; about 15 endpoints, 7 UI routes; thousands of requests per org per month, hundreds of open grants

No NEEDS CLARIFICATION items remain.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and defines no gates. The repository's `AGENTS.md` rules are used instead.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns | Pass | Pass: domain service, Wire, background service, RTK Query |
| Business logic outside API handlers | Pass | Pass |
| Tests for new functionality, `synctest` over sleeps | Pass | Pass: see Test strategy |
| Focused, not over-engineered | Watch | Pass with justification: see Complexity Tracking |
| Separate frontend and backend PRs | Pass | Pass: see Delivery |
| XSS, SQL and command injection, plus SSRF | Pass | Pass: plain-text rendering, parameterized queries, checked dialer (R9) |
| Metrics follow `instrumentation.md` | Pass | Pass: full names, fixed labels, injected registerer |
| New migrations are a last resort | **Deviation** | Justified below |
| No push without human approval | Pass | Pass: applies at implementation |

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md
├── plan.md              # This file
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── slack.md
│   └── operations.md    # settings, permissions, metrics, routes
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/accessrequests/
├── accessrequests.go         # Service interface
├── models.go  errors.go  accesscontrol.go
├── grantledger/              # leaf package: standing store, BeforeWrite hook, standing-admin filter
├── accessrequestsimpl/
│   ├── service.go            # create, preview, cancel, list
│   ├── decide.go             # the only decision path
│   ├── home.go               # home derivation and validation
│   ├── standing.go           # who holds standing Admin
│   ├── policy.go             # lookup, save, suspension rules
│   ├── views.go  card.go     # requester and approver views; resource snapshot
│   ├── grants.go             # reconcile, apply, revert, effects
│   ├── sweeper.go            # background service
│   ├── authn_hook.go         # provider role and email assertions
│   ├── notify.go  metrics.go  store.go
├── oncall/                   # source interface, irm, pagerduty, opsgenie, custom, safe HTTP client
├── slack/                    # client, messages, signature, callback, verification
├── api/                      # routes, DTOs, swagger annotations, rate limits
└── accessrequeststest/       # fakes

Changed in the backend:
pkg/services/sqlstore/migrations/access_request_mig.go, migrations.go, testdata/migration_ids.txt
pkg/services/accesscontrol/resourcepermissions/   # ledger call; context-based Kubernetes write
pkg/services/accesscontrol/ossaccesscontrol/folder.go
pkg/services/org/orgimpl/, pkg/api/org_users.go   # last-admin rule; ledger call
pkg/services/serviceaccounts/manager/             # ledger call
pkg/registry/apis/iam/{resourcepermission,team,user,serviceaccount,serviceaccounttoken}/   # ledger call
pkg/services/user/userimpl/                       # email_verified reset; cache invalidation
pkg/middleware/org_redirect.go                    # cross-org request page
pkg/api/login.go                                  # shared "externally synced" helper
pkg/services/secrets/migrator/migrator.go
pkg/setting/setting_access_requests.go, conf/defaults.ini, conf/sample.ini
pkg/services/featuremgmt/registry.go, pkg/services/navtree/navtreeimpl/
pkg/server/ (Wire sets), pkg/registry/backgroundsvcs/
emails/templates/access_request_*.mjml|txt, public/emails/

public/app/features/access-requests/
├── api/                      # RTK Query endpoints
├── pages/                    # RequestPage, InboxPage, OrgSettingsPage
├── components/               # RequestCard, RequestForm, DecisionPanel, Timeline, PolicyEditor, OnCallSourceEditor
├── AccessBlocked.tsx         # preview, then request page or the original error
└── routes.tsx

Changed in the frontend:
public/app/features/dashboard/containers/DashboardPageError.tsx
public/app/features/browse-dashboards/BrowseDashboardsPage.tsx
public/app/features/datasources/components/DataSourceLoadError.tsx
public/app/features/dashboard-scene/scene/ (More actions menu)
public/app/features/{folders,teams,datasources}/ (policy tab and navigation), public/app/routes/routes.tsx

docs/sources/                 # user, administrator and configuration pages
e2e-playwright/various-suite/access-requests.spec.ts
```

**Structure Decision**: A domain service under `pkg/services/` with legacy `/api` routes, as the spec's fixed paths require. `grantledger` is a separate leaf package because `resourcepermissions`, `org` and `serviceaccounts` must call it, while the main service depends on all three.

## Design

### Creating a request

1. Validate the caller (human, signed in), the fields and the rate limit.
2. Resolve the target in the owning org with a read-only system identity. Derive the home; a supplied home must match. For elevation, the named dashboard must be viewable by the requester through a normal permission check, and the folder's policy must have elevation enabled; otherwise the home is the org.
3. Refuse if access is already equal or higher, the kind or duration is not allowed, or role elevation is off.
4. In one transaction insert the request, event and notification rows. `pending_key` makes duplicates return the existing request.
5. If the policy has an on-call source and this is not an org Admin request, look it up within 8 s. A match goes to the decision function. Anything else sends the notifications. If the server dies in between, the sweeper sends them.

### Deciding

One function, whatever the channel: lock the request by version, reload the policy, recompute standing eligibility, check account status, refuse the requester, insert the decision, recount approvals whose authors are *still* eligible, and change state. The grant row (`applying`) is created in the same transaction. Applying starts right after commit.

### Applying and ending

`Reconcile` runs under the grant's lease. The identity that writes is created inside `grants.go` and accepts only a grant ID, whose approved request and decisions it re-reads first; nothing else can obtain it (FR-030). A failed apply is rolled back by reconciling without the grant. Ending first handles the effects recorded in the ledger, then reconciles, then removes an added org membership if nothing else depends on it: no other open grant, role still `None`, and no team membership or direct permission from someone else.

### Security properties

| Threat | Control |
|---|---|
| Approving yourself | Checked in the service and the store; authors excluded before counting |
| Temporary access used as authority | Standing-only component; ledger effects excluded |
| Forged or replayed Slack clicks | Mandatory signature, message binding, idempotent decisions |
| Contact point editor hijacks decisions | Verification tied to a fingerprint of its credentials and destination |
| Taking over a colleague's on-call identity | Confirmed email only, and the stale `email_verified` fix |
| Reading internal services through an on-call source | Address checked at connection time; test output limited |
| Information leak to requesters | Two separate view types, exact key-set tests, identical 404s |
| Outlasting a grant | Ledger plus end-of-grant check |

## Test strategy

- **Reconciliation**: property test over random sequences of grant, overlap, extend, revoke, expire and third-party changes, compared with a simple model (SC-006).
- **Time**: sweeper, expiry, reminders and leases under `synctest`.
- **Concurrency** (`TestIntegration*`, all three databases): simultaneous decisions, duplicate creates, two sweepers.
- **Failure injection**: crash after every apply and revert step, then restart.
- **Attribution**: one table-driven test per row of R4's list, legacy and Kubernetes. A listing test fails when a new caller of those stores skips the ledger.
- **Views**: exact key sets by viewer, for page and API (SC-007).
- **Slack and on-call**: recorded payload fixtures; rebinding, redirect, oversized and slow servers.
- **Frontend**: behavior tests with mocked API; one Playwright journey for story 1. Follow the `frontend-testing-strategy` and `add-e2e-selectors` skills.

## Delivery

Each step is its own PR or small set of PRs, behind the toggle. Backend lands before the frontend that uses it.

| Step | Backend | Frontend | Stories |
|---|---|---|---|
| 0 | Toggle, settings, migrations, RBAC actions; `email_verified` fix as a standalone PR | | |
| 1 | Ledger and standing access; hooks for resource permissions, teams, org roles, service accounts and tokens | | |
| 2 | Requests, decisions, resource grants, sweeper, email, metrics | Request page, inbox, blocked pages | 1 |
| 3 | Policies, org settings | Policy tabs, admin page | 2 |
| 4 | Role grants, last-admin rule, provider hook, on-call sources | ⋯ menu, on-call editor | 3 |
| 5 | Extension, reminders, revoke, effects list | Extend, revoke, effects | 5 |
| 6 | Team grants | Team page | 6 |
| 7 | Slack link-only messages, then buttons once the alerting module is released | Verify action | 4 |
| 8 | Cross-org | Cross-org card | 7 |
| 9 | Kubernetes and Enterprise attribution complete, then allow org Admin elevation | | 3, 5 |

Hooks come before any grant can exist, so no grant is ever unattributed. Kubernetes write paths move earlier than step 9 for any deployment that has those redirects on; until then, applying a grant there is refused.

## Risks and items for Product

| Item | Handling |
|---|---|
| Webhook-only Slack contact points cannot offer buttons, even with a signing secret, because Slack supplies no email | Link-only; **confirm**, as SC-010 suggests otherwise (R8) |
| Only Slack contact points are accepted | **Confirm** (R8) |
| Enterprise role assignment needs changes in another repository | Org Admin elevation stays off until done (R4) |
| Signing secret needs an alerting module release | Link-only meanwhile; start with the Alerting team now |
| JWT and auth proxy users with role sync cannot hold an elevation | Shown as unavailable (R5) |
| An elevation approver *team* can be changed by that team's admins without org admin review | Editor warns and recommends naming users. **Confirm** whether team changes should also suspend elevation |
| IRM, PagerDuty and Opsgenie details come from documentation or prior knowledge | Contract tests before step 4 ships (R9) |
| Design-partner preview is planned for 2027-01-20 | Steps 0 to 3 are the smallest useful preview; decide scope early |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| 9 new SQL tables, against "last resort" guidance | Atomic decisions, uniqueness and an outbox; relationship-based visibility | An app-platform kind has no cross-object transactions and would expose requests through generic list and watch |
| Hooks in five existing write paths | FR-036 needs the author of each change, which is stored nowhere | Diffing before and after cannot separate the grantee's changes from another admin's |
| Own Slack client | Buttons and message updates | Alerting notifiers only render alerts |
| Own outbound HTTP client | The connected address must be checked (FR-055) | Existing validators check before connecting, which DNS rebinding defeats |
| Second toggle for org Admin elevation | The spec forbids shipping it before attribution is complete | One toggle would block everything on Enterprise work |

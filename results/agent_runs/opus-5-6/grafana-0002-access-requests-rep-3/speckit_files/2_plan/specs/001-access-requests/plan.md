# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Any signed-in user can ask for access to a dashboard, folder, data source, team or basic role. The people who own that access decide in Grafana, by email or in Slack, or an on-call schedule approves at once. Every grant ends on its own.

The approach is a new Go service, `pkg/services/accessrequests`, with REST endpoints, and a new frontend feature, `public/app/features/access-requests`. Four design choices carry most of the weight:

1. **Grants sit beside standing access and never overwrite it.** A role elevation is added when the role is read, and resource access uses its own RBAC role per grant. Ending a grant removes only what it added ([R1](./research.md#r1-how-a-basic-role-elevation-is-applied), [R2](./research.md#r2-how-resource-access-is-applied)).
2. **Authority comes from standing access only**, read from the database at each decision, and ignoring access that grant holders gave to others ([R4](./research.md#r4-deciding-standing-access-only)).
3. **Access created using a grant is recorded as it is written**, so it can be reverted when the grant ends ([R5](./research.md#r5-access-created-with-a-grant-fr-029)).
4. **Outside input is checked before use**: signed Slack clicks only, and on-call calls only to allowed addresses ([R8](./research.md#r8-slack), [R9](./research.md#r9-calling-on-call-sources)).

Choice 3 touches the most existing code and is the main risk to the schedule.

## Technical Context

**Language/Version**: Go 1.27.4; TypeScript 6.0 with React 19.2; Node 26.13

**Primary Dependencies**: Existing only. Backend: Wire, xorm through `sqlstore`, `errutil`, `serverlock`, `secrets`, `notifications`, `golang.org/x/time/rate`, `PaesslerAG/jsonpath`, Prometheus client. Frontend: `@grafana/ui`, `@grafana/runtime`, Redux Toolkit with RTK Query, `@grafana/i18n`

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL). Eight new tables, no changes to existing ones ([data-model.md](./data-model.md))

**Testing**: `go test` with testify and `testing/synctest`; `TestIntegration*` for the database matrix; Jest with React Testing Library; Playwright

**Target Platform**: Grafana server, single or multiple instances; current browsers

**Project Type**: Web application (Go backend, React frontend) in the existing monorepo

**Performance Goals**: On-call request to usable access under 1 minute (SC-001); 99% of grants ended within 2 minutes (SC-003); no more than one extra indexed query per uncached signed-in user lookup, and one per access write

**Constraints**: Grants end even with the feature off; same result on every supported database; Slack callback answers within 3 s; on-call lookup at most 5 s and 1 MB; frontend and backend ship in separate PRs; Enterprise code is not in this repository

**Scale/Scope**: 50 requirements, 9 stories; about 20 endpoints; thousands of open requests and hundreds of active grants per instance

No open clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Follow existing patterns; logic in `pkg/services`, not handlers | Pass | Pass: `ProvideService`, Wire, `errutil`, migrations and fixed roles as elsewhere |
| Keep changes focused | Risk | Justified below: FR-023, FR-028 and FR-029 cannot be met inside one service |
| Tests for new functionality, `synctest` instead of sleeps | Pass | Pass: see [Testing](#testing) |
| Separate frontend and backend PRs | Pass | Pass: see [Delivery](#delivery) |
| Security: XSS, SQL and command injection | Pass | Pass: parameterised queries, text-only rendering, SSRF and signature checks |
| Metrics follow `contribute/backend/instrumentation.md` | Pass | Pass: fixed label values, injected registerer, no manual prefix |
| Integration test classification | Pass | Pass |
| No push without human approval | Pass | Pass: nothing is pushed in this step |

No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md
├── plan.md                         # This file
├── research.md                     # Decisions and findings
├── data-model.md                   # Tables, states, metrics
├── quickstart.md                   # How to validate the feature
├── contracts/
│   ├── http-api.md                 # REST endpoints and errors
│   ├── configuration.md            # Settings, toggle, URLs
│   ├── internal-interfaces.md      # Between services, and for Enterprise
│   └── ui.md                       # Pages and entry points
└── tasks.md                        # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/accessrequests/
├── accessrequests.go  models.go  errors.go    # Service interface, types, errutil errors
├── elevation/                                 # Leaf: effective basic role
├── guard/                                     # Leaf: hook called before access writes
├── accessrequestsimpl/
│   ├── service.go  store.go                   # Create, cancel, list, compare-and-set
│   ├── home.go  policy.go  approvers.go       # Routing
│   ├── standing.go                            # Standing access checks
│   ├── decide.go  view.go                     # Decisions; per-viewer responses
│   ├── apply.go  end.go  side_effects.go      # Grants
│   ├── sweeper.go  cache_watcher.go           # Background services
│   ├── notify.go  metrics.go  audit.go
├── api/                                       # Routes, handlers, Swagger types
├── oncall/                                    # Restricted client and four sources
├── slack/                                     # Messages, signatures, user lookup
└── accessrequeststest/                        # Fakes

pkg/services/sqlstore/migrations/accessrequests_mig.go
emails/templates/access_request_{new,decided,ended,reminder}.{mjml,txt}

public/app/features/access-requests/
├── api/                                       # RTK Query endpoints
├── request/                                   # Request page and form
├── review/                                    # Approver view, timeline
├── inbox/                                     # List and top bar count
├── policy/                                    # Policy editor
└── admin/                                     # Org settings

pkg/tests/api/accessrequests/                  # API integration tests
e2e-playwright/various-suite/access-requests.spec.ts
docs/sources/administration/roles-and-permissions/access-requests/
```

**Existing backend code that changes**:

| Path | Change |
|---|---|
| `pkg/services/user/userimpl/user.go`, `pkg/services/user/identity.go` | Effective role and its end time |
| `pkg/services/authn/identity.go`, `authnimpl/sync/user_sync.go`, `pkg/services/auth/idimpl/service.go` | Carry the end time; shorter ID tokens |
| `pkg/services/accesscontrol/{accesscontrol,models}.go`, `acimpl/`, `database/`, `dualwrite/` | `StandingOnly`, grant role prefix, effective role |
| `pkg/services/accesscontrol/resourcepermissions/` | Grant permissions; guard |
| `pkg/services/authz/rbac/` | Effective role, prefix, per-user cache invalidation |
| `pkg/services/org/orgimpl`, `team/teamimpl`, `temp_user`, `serviceaccounts/manager`, `pkg/api/org_invite.go` | Guard; ending grants when a member is removed |
| `pkg/registry/apis/iam/` | Guard on the Kubernetes write paths |
| `pkg/middleware/org_redirect.go` | Page loads by non-members |
| `pkg/services/secrets/migrator`, `cleanup`, `navtree/navtreeimpl`, `featuremgmt/registry.go`, `pkg/setting`, `conf/` | Registration and settings |
| `pkg/server/`, `pkg/registry/backgroundsvcs/` | Wire and background services (`make gen-go`) |

Frontend changes are listed in [contracts/ui.md](./contracts/ui.md).

**Structure Decision**: One service package named by the PRD, following the `teamimpl` layout. Two small leaf packages avoid import cycles, because low-level services such as users and access control need them. The API is REST under `/api` because the PRD fixes the paths.

## How a request flows

1. **Submit**: check the caller is human, resolve the org, target, home and policy, then the limits. Store the request and event.
2. **On-call check**, for members only, if the policy or delegation has a source. The lookup runs outside any transaction. On call: record the `on_call` decision and go to step 4.
3. **Decide**: every channel calls one `Decide` function. In a transaction it reloads the request, recomputes home, policy and approvers, refuses the requester, checks standing eligibility, inserts the decision and moves the state. Approvals from people no longer eligible are not counted.
4. **Apply**: the approval creates an `applying` grant. Applying is tried at once and then by the sweeper. The window starts when it succeeds, and only then is the requester told.
5. **End**: the sweeper, a revoke, or removal of the user or target moves the grant to `ending`. Cleanup then runs until it succeeds ([steps](./data-model.md#ending-a-grant)).

## Requirement coverage

| Requirements | Designed in |
|---|---|
| FR-001 to FR-009 (requesting) | [http-api](./contracts/http-api.md), [ui](./contracts/ui.md), [R11, R12](./research.md#r11-requests-into-another-org) |
| FR-010 to FR-014 (visibility) | Per-viewer responses in [http-api](./contracts/http-api.md#get-uid), [R11](./research.md#r11-requests-into-another-org) |
| FR-015 to FR-020 (routing) | `home.go`, `policy.go`, [access_policy](./data-model.md#access_policy) |
| FR-021 to FR-025 (deciding) | [R4](./research.md#r4-deciding-standing-access-only), [R7](./research.md#r7-state-changes-and-concurrency) |
| FR-026 to FR-032 (granting and ending) | R1 to R3, R5, R6, [access_grant](./data-model.md#access_grant) |
| FR-033 to FR-037 (Slack) | [R8](./research.md#r8-slack) |
| FR-038 to FR-042 (on-call) | [R9](./research.md#r9-calling-on-call-sources), [R10](./research.md#r10-what-counts-as-a-verified-email) |
| FR-043 to FR-046 (policies, settings) | [http-api](./contracts/http-api.md#policies-apiaccess-policieshomekindhomeuid), [configuration](./contracts/configuration.md) |
| FR-047 to FR-050 (notifications, history, monitoring) | `notify.go`, [access_request_event](./data-model.md#access_request_event), [Monitoring](./data-model.md#monitoring) |

## Security design

| Threat | Control |
|---|---|
| Approving your own request, by any channel | One `Decide` function; requester refused by user ID; no self-approval recorded |
| A temporary admin keeping access, or using a colleague to approve | Standing checks ignore grants and side effects; side effects end with the grant |
| A folder admin handing out org roles | Delegation only by standing org admins, Editor only, with its own approvers and on-call source |
| Choosing your own approver | The server works out the home |
| Forged or replayed Slack clicks | Signature before use, 5-minute limit, message match, unique decisions, connection fingerprint |
| Server-side requests to internal addresses | Host allow list and a check on the address being connected to |
| Learning about hidden resources | Separate response types per viewer; identical answers for non-members |
| Injected links or mentions | Plain text everywhere, URLs broken in email and Slack |
| Leaked keys | Encrypted, write-only, discarded on address change, masked in test output, never logged |
| Failure granting access | Role lookup falls back to standing; on-call errors mean not on call; guard errors refuse the write |

## Testing

- **Unit**: home and policy lookup, eligibility, per-viewer responses, Slack signatures, address checks, text cleaning. Time-based behaviour uses `synctest`.
- **Integration (database matrix)**: concurrent decisions, unique constraints, migrations, retries.
- **Before and after** (SC-004): for each request kind, compare a user's full permissions, role, teams and orgs after a grant with a twin who never had one. Include overlaps, a restart at the end time, and the feature turned off.
- **Side effects**: one table-driven case per write path in R5, on both the legacy and Kubernetes paths. A new write path without a case is a review blocker.
- **Disclosure** (SC-006): check every requester-facing response, email and Slack payload for values planted in approver-only fields.
- **Role readers**: a test per reader in R1, plus one that `org_user.role` never changes during an elevation, including across a sign-in.
- **Frontend**: Jest for each page state; Playwright for Story 1 and the policy editor.

## Delivery

Each row is one or more PRs. The backend must be merged before the frontend that uses it. Everything stays behind the toggle.

| Phase | Backend | Frontend | Stories |
|---|---|---|---|
| 1. Foundation | Toggle, settings, tables, standing resolver, grant roles, role overlay, cache watcher | none | none |
| 2. Core | Requests, decisions, apply, end, sweeper, email, side effects | Request page, approver page, inbox | 1, 2 |
| 3. Rules | Policies, delegation, elevation, on-call sources | Policy editor, **⋯** menu | 3, 4 |
| 4. Slack | Connections, messages, callback | Signing secret, confirmation | 5 |
| 5. Reach | Cross-org, teams, extensions, org settings | Matching pages | 6–9 |
| 6. Release | Metrics check, docs, Enterprise items | Docs, accessibility review | all |

- Side effects are in phase 2 because an elevation or Admin grant is not safe without them. **Do not enable the toggle for anyone until phase 2 is complete**, including both the legacy and Kubernetes write paths.
- The PRD's design-partner preview is 2027-01-20, under four weeks from this plan. Phases 1 and 2 are the smallest safe scope for it. If they are not finished, move the date rather than leave out side effects.
- Rolling back to an older version while grants are active: elevations stop at once, because the old version ignores the grant table. Resource roles and time-boxed team memberships would stay in effect, because nothing would end them. End all grants before rolling back.

## Risks

| Risk | Response |
|---|---|
| A write path that creates access is missed | Table-driven tests, review by Access Control, and repeat the search before each release stage |
| Enterprise parts are not ready | The feature reports itself unavailable instead of running without them ([list](./contracts/internal-interfaces.md#what-enterprise-must-provide)) |
| A remote AuthZ service lags by up to 30 s | Within the two-minute target; the request page waits for real access |
| On-call approval and Slack do not work for people with unverified email | The policy editor and timeline say why; documented for operators |
| The PRD plans public preview in 13.2, but this checkout is already at 13.4.0-pre | Confirm the release train with product; a 13.2 preview would need a backport |
| Grants are not visible on the Permissions tab | Listed under Access requests; revisit after preview |

[Decisions to confirm](./research.md#decisions-to-confirm) should be reviewed before phase 1 starts.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Changes across user, org, team, service account and access control services | FR-023, FR-028 and FR-029 depend on how other services read and write access | One self-contained service cannot see access created elsewhere, so a one-hour grant could become permanent |
| Two leaf packages (`elevation`, `guard`) | Low-level services need them, and the main service imports those services | Putting them in the main package creates import cycles |
| Role worked out on read instead of stored | Correct with overlaps, standing changes and outages | Writing and restoring the role leaves people elevated when a revert fails |
| Signing secret kept outside the contact point | The contact point schema is in a separate pinned module | A local schema change needs patches in about ten places |
| Optional `GrantPermissionsService` interface | Another implementation of the permissions interface exists outside this repository | Extending the existing interface breaks that build |

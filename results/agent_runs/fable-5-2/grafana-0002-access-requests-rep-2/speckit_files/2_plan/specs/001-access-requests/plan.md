# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Users who land on a dashboard, folder, data source or team they cannot use get a request page instead of an error. They ask for a level and a duration; the owners of that access (its *home*) decide in Grafana, from an email link, or from Slack; an on-call schedule can decide automatically. Approved access is applied as ordinary Grafana access and removed again on its own.

Technical approach, from [research.md](./research.md):

- **Storage** is three App Platform kinds — `AccessRequest`, `AccessGrant`, `ApprovalPolicy` — in a new App SDK app, `apps/accessrequests`. No SQL migration is added; the repository treats new migrations as a last resort.
- **Behaviour** lives in one domain service, `pkg/services/accessrequests`, which is the only reader and writer of those kinds and exposes the feature at `/api/access-requests`. Every channel (web, email link, Slack, on-call) goes through the same authority check, `MayDecide`, evaluated when the decision is made and again just before access is applied.
- **Grants** are applied through the existing permission, team and org services. `AccessGrant` is an intent log recording what was there before and what was set; a revert writes only if the access is still what the grants left it, and never a higher value.
- **Expiry** is a background sweeper under `serverlock` that runs whether or not the feature is switched on, and completes one sweep after start before requests are served.
- **Outbound calls** to on-call sources go through one guarded HTTP client that checks the address at connection time; **inbound Slack calls** are verified by signature, age and single use before anything in them is read.
- **Frontend** adds a feature folder, hooks the existing not-found and error states to a probe endpoint, and adds a policy editor on folder, team and data source pages. Backend and frontend ship as separate pull requests.

The plan makes four decisions beyond the spec that the PRD's owners should see; they are listed under [Decisions for review](#decisions-for-review).

## Technical Context

**Language/Version**: Go 1.27.4 (`go.mod`) for the backend; TypeScript with React for the frontend, Node v26.13.0 (`.nvmrc`); CUE for kind definitions.

**Primary Dependencies**: Backend — Grafana App SDK (`github.com/grafana/grafana-app-sdk`) for kinds; Wire for dependency injection; existing services `accesscontrol` (resource permissions), `team`, `org`, `user`, `folder`, `dashboards`, `datasources`, `ngalert` receivers, `notifications` (email), `serverlock`, `remotecache`; OpenFeature Go SDK for the flag; `errutil` for errors; `github.com/PaesslerAG/jsonpath` (already a dependency) for custom on-call responses; `golang.org/x/time/rate`. No new third-party Go modules. Frontend — `@grafana/ui`, `@grafana/runtime`, `@grafana/i18n`, RTK Query through `@grafana/api-clients`. No new npm packages.

**Storage**: App Platform (unified storage) for the three kinds, namespaced per org. Inline secure values for on-call credentials and the Slack signing secret. `remotecache` for rate counters and Slack replay nonces. The existing `server_lock` table for the sweeper lock. No new SQL tables or migrations.

**Testing**: Go `testing` with testify; `testing/synctest` for anything involving time; `TestIntegration*` API tests under `pkg/tests/api/accessrequests/` on the SQLite/MySQL/Postgres matrix; Jest with React Testing Library following the `frontend-testing-strategy` skill; Playwright for stories 1 and 2 before public preview.

**Target Platform**: Grafana server (Linux, macOS, Windows; single instance and HA) and the Grafana web frontend. OSS build; Enterprise adds audit sinks and per-user data source permissions.

**Project Type**: Web application inside an existing monorepo — Go backend under `pkg/` and `apps/`, React frontend under `public/app/` and `packages/`.

**Performance Goals**: Access applied within seconds of the deciding approval (FR-023). 99% of grants reverted within 1 minute of their end or revocation, and all overdue grants reverted before new requests are served after a restart (SC-003). On-call lookup bounded at 5 seconds; a request is never held longer than that waiting for one. Probe endpoint fast enough to sit in front of an error page (one existence lookup, one policy resolution).

**Constraints**: Feature off by default. A revert never raises access (FR-026). No self-approval through any channel (FR-012). A requester learns nothing about a target beyond its kind and the identifier they supplied (FR-003). Secrets never returned or logged (FR-034). Server-side calls only to addresses the operator's rules permit (FR-043). Grants keep expiring when the feature is off (FR-051). HA-safe: one sweeper at a time, shared counters and nonces.

**Scale/Scope**: Per org, up to thousands of requests per month and hundreds of concurrently active grants; instances with many orgs. 8 user stories, 53 functional requirements. Roughly: one new app with 3 kinds, one domain service with about 10 sub-packages, about 20 HTTP routes, 3 email templates, 4 frontend pages plus hooks into 4 existing pages.

No item is left as NEEDS CLARIFICATION. Seven facts could not be confirmed in this checkout; they are listed with their fallbacks in [research.md](./research.md#not-verified--check-first-during-implementation) and are the first tasks of the phases they affect.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template: it contains placeholders and no ratified principles, so it defines no gates. Running `/speckit-constitution` is a separate step and was not done here. In its absence the gates below are taken from the repository's own binding instructions (`AGENTS.md`, `contribute/backend/*`, `contribute/feature-toggles.md`, and the migration guide in `pkg/services/sqlstore/migrations/migrations.go`).

| # | Gate (source) | Before research | After design |
|---|---------------|-----------------|--------------|
| G1 | Follow existing patterns in the surrounding code (`AGENTS.md`) | PASS | PASS — service layout, route registration, settings file, App SDK app and frontend feature folder each follow a named in-repo precedent ([research.md](./research.md)) |
| G2 | Tests for new functionality; `testing/synctest` instead of sleeps; frontend testing skill (`AGENTS.md`) | PASS | PASS — [research R21](./research.md#r21-testing) |
| G3 | Keep changes focused; avoid over-engineering (`AGENTS.md`) | PASS | PASS — one app, one service, no new third-party dependencies; see Complexity Tracking for the two places the design is larger than the minimum |
| G4 | Separate pull requests for frontend and backend (`AGENTS.md`) | PASS | PASS — [research R22](./research.md#r22-delivery) |
| G5 | Security: prevent XSS, SQL injection, command injection (`AGENTS.md`) | PASS | PASS — all user and resource text rendered as plain text in web, email and Slack; no SQL written; no shell; plus the feature's own rules on self-approval, disclosure, Slack verification and outbound calls |
| G6 | A database migration is a last resort (`migrations.go`, golden-file test) | **At risk** — the PRD specifies tables | PASS — App Platform kinds, no migration ([research R1](./research.md#r1-storage-app-platform-kinds-not-new-sql-tables)) |
| G7 | New feature flags are dotted and evaluated through OpenFeature at runtime (`contribute/feature-toggles.md`) | **At risk** — the PRD names `accessRequests` | PASS — `grafana.accessRequests`; startup gating is an ini setting ([research R4](./research.md#r4-gating)) |
| G8 | Metrics follow `contribute/backend/instrumentation.md` | PASS | PASS — injected registerer, full names, bounded labels ([contracts/configuration.md](./contracts/configuration.md#metrics)) |
| G9 | Comments only where they explain why; no links in comments (`AGENTS.md`) | PASS | PASS — applies during implementation |
| G10 | No `git push` without explicit human approval (`AGENTS.md`) | PASS | PASS — this step writes only under `specs/` |
| G11 | Errors use `errutil` with `<service>.<identifier>` message IDs; responses that must be indistinguishable share one base (`contribute/backend/errors.md`) | PASS | PASS — one `accessrequests.notFound` base for every not-found case ([contracts/http-api.md](./contracts/http-api.md)) |

Result: no unjustified violations. G6 and G7 were resolved by design rather than waived.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md             # /api/access-requests routes
│   ├── slack-interactivity.md  # Slack message and inbound button calls
│   ├── oncall-sources.md       # On-call source types and outbound call rules
│   └── configuration.md        # ini settings, feature flag, metrics, log events
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/accessrequests/                       # NEW App SDK app (own Go module; add to go.work)
├── kinds/
│   ├── manifest.cue                       # group accessrequests.grafana.app, v0alpha1
│   ├── accessrequest.cue
│   ├── accessgrant.cue
│   └── approvalpolicy.cue
└── pkg/
    ├── apis/                              # generated (make gen-apps)
    └── app/
        ├── app.go
        ├── authorizer.go                  # service identities only
        └── validate.go                    # immutable specs, bounds, secret binding

pkg/registry/apps/accessrequests/
└── register.go                            # NEW app installer
pkg/registry/apps/apps.go                  # add installer
pkg/registry/apps/wireset.go               # add installer

pkg/services/accessrequests/               # NEW domain service
├── accessrequests.go                      # Service interface, models, errutil bases
├── service.go                             # ProvideService, create / decide / cancel / revoke / extend
├── api/                                   # route registration, handlers, DTOs, requester and approver views
├── store/                                 # typed access to the three kinds via K8sHandler
├── home/                                  # home resolution, target lookup, target summary and redaction
├── authority/                             # MayDecide / MayManage, approver resolution, grant-derived exclusion
├── policy/                                # policy resolution up the folder tree, validation, elevation rules
├── grants/                                # ledger; appliers: resource permission, team membership, org role
├── sweeper/                               # background service: expire, revoke, recover, lapse, remind, purge
├── notify/                                # email, inbox counts, announcement records
├── slack/                                 # Web API client, message builder, inbound verification
├── oncall/                                # source types, matching, cache
├── egress/                                # guarded HTTP client
└── metrics.go

pkg/setting/setting_access_requests.go     # NEW; plus one field and one call in setting.go
conf/defaults.ini, conf/sample.ini         # [access_requests]
pkg/services/featuremgmt/registry.go       # grafana.accessRequests (+ generated files)
pkg/server/wire_core.go                    # provide the service (+ wire_gen.go)
pkg/registry/backgroundsvcs/background_services.go   # register the sweeper
pkg/services/navtree/navtreeimpl/admin.go  # "Access requests" under Users and access
pkg/api/login.go, pkg/api/org_users.go     # extract the "role is externally synced" check into a shared helper
pkg/api/admin_users.go                     # call the service on user delete and disable
pkg/tests/api/accessrequests/              # NEW TestIntegration* API tests

emails/templates/access_request_new.{mjml,txt}        # NEW (+ built files in public/emails/)
emails/templates/access_request_update.{mjml,txt}
emails/templates/access_grant_expiring.{mjml,txt}

public/app/features/access-requests/       # NEW frontend feature (separate PRs)
├── RequestAccessPage.tsx                  # form, pending state, auto-advance
├── AccessRequestPage.tsx                  # requester view / approver view, decide, revoke, extend
├── AccessRequestsInboxPage.tsx
├── ApprovalPolicyDrawer.tsx               # policy editor, Test source
├── OrgSettingsPage.tsx
├── components/
├── hooks/useRequestableTarget.ts          # wraps the probe
└── *.test.tsx
public/app/api/clients/accessRequests/     # NEW wrapper around the generated client
packages/grafana-api-clients/src/clients/rtkq/accessRequests/    # generated
public/app/routes/routes.tsx               # /access-requests routes
public/app/features/dashboard/containers/DashboardPageError.tsx          # probe, then request page
public/app/features/browse-dashboards/BrowseDashboardsPage.tsx           # error branch + probe
public/app/features/browse-dashboards/components/FolderActionsButton.tsx # "Approval policy"
public/app/features/datasources/components/EditDataSource.tsx            # probe
public/app/features/datasources/state/navModel.ts                        # policy tab
public/app/features/teams/TeamPages.tsx, state/navModel.ts               # request membership, policy tab
public/app/features/dashboard-scene/scene/new-toolbar/Actions.tsx        # "Request elevation"
public/locales/en-US/grafana.json          # via make i18n-extract
e2e-playwright/various-suite/access-requests.spec.ts   # NEW
docs/sources/administration/               # user and operator documentation (docs/AGENTS.md applies)
```

**Structure Decision**: The feature is built inside the existing monorepo layout rather than as a new project. Stored data is an App SDK app under `apps/accessrequests` with its installer in `pkg/registry/apps/accessrequests`, following `apps/shorturl`. Behaviour is a domain service under `pkg/services/accessrequests`, following the service conventions in `contribute/backend/services.md`, because it orchestrates core services an app module cannot import. The frontend is a feature folder under `public/app/features/access-requests` with small, flag-guarded hooks in the existing pages where users hit the missing access today.

## Design overview

Details are in the Phase 0 and Phase 1 documents; this section says how the pieces meet the requirements that are easiest to get wrong.

### One authority check

`authority.MayDecide(ctx, request, actor)` is the only place that answers "may this person decide this request", and `authority.MayManage` the only place for policies. Web handlers, the Slack handler and the pre-apply re-check all call it; the on-call path calls the same policy and elevation rules with the system actor. It always resolves home and policy at the time of the call (FR-015), refuses the requester regardless of role (FR-012), and replaces anything the actor holds through an active grant with its pre-grant value before judging (FR-014). See [research R8](./research.md#r8-authority-and-approvers) and [R9](./research.md#r9-role-elevation).

### Apply and revert

Apply: re-check the request (FR-022) → write the `AccessGrant` in `Applying` with prior, applied and baseline values → change the access through the ordinary service → read back → `Active`. Revert: compare the current value with what the holder's active grants left behind; if equal, set it to the next-highest active grant's value or the baseline; if not, leave it and record `superseded`. A failed revert stays `Reverting`, is retried every sweep, and is counted as overdue after one minute (FR-029). See [research R5](./research.md#r5-grant-ledger-and-revert) and the invariants in [data-model.md](./data-model.md#invariants).

### What each party can see

Two server-chosen views of a request ([contracts/http-api.md](./contracts/http-api.md#get-requestsuid)). The stored target summary and the requester's login are in the approver view only. The probe and every request route return one indistinguishable 404 for "does not exist", "not requestable" and "not yours". The kinds themselves are closed to everyone but the service.

### Trust boundaries for the two integrations

- Slack calls carry no Grafana identity. The signature, age and single-use checks run on the raw body before parsing; the request must belong to the org whose secret verified the call and must have been announced in that exact message; the person is whoever Slack's own API says that user ID is, matched by verified email; then `MayDecide`. See [contracts/slack-interactivity.md](./contracts/slack-interactivity.md).
- On-call lookups are server-side calls configured by folder, team and data source admins. They go through `egress`, are refused for internal addresses unless the operator allows them, and their secrets are bound to the address they were entered for. See [contracts/oncall-sources.md](./contracts/oncall-sources.md).

### Requirement coverage

| Requirements | Where |
|--------------|-------|
| FR-001 – FR-008 (kinds, request page, limits) | `api`, `home`, `service.go`; [http-api.md](./contracts/http-api.md); research R11, R16 |
| FR-009 – FR-015 (home, approvers, authority) | `home`, `authority`, `policy`; research R8, R9 |
| FR-016 – FR-020 (deciding, summary, timeline) | `service.go`, `home` (summary), [data-model.md](./data-model.md#accessrequest) |
| FR-021 – FR-031 (grants, expiry, revert, extension, states) | `grants`, `sweeper`; research R5, R6, R10 |
| FR-032 – FR-035 (policies, secrets, change record) | `policy`, app validator; research R14; [data-model.md](./data-model.md#approvalpolicy) |
| FR-036 (notifications) | `notify`, `slack`; research R15 |
| FR-037 – FR-039 (Slack decisions) | `slack`; research R12 |
| FR-040 – FR-044 (on-call) | `oncall`, `egress`; research R13 |
| FR-045 – FR-047 (cross-org) | `home`, `grants`; research R19 |
| FR-048 – FR-053 (visibility, admin, audit, metrics) | `api`, `authority`, `metrics.go`; [configuration.md](./contracts/configuration.md); research R17 |

### Order of work

Story order, backend before frontend within each story, each slice independently testable as the spec's "Independent Test" describes. The first slice includes the checks listed as not verified. `/speckit-tasks` produces the task list; the suggested pull-request slices are in [research R22](./research.md#r22-delivery).

## Decisions for review

Made without anyone available to confirm; each is a planning choice, not a requirement from the spec.

| Decision | Why | Effect if reversed |
|----------|-----|--------------------|
| Flag is named `grafana.accessRequests`, not `accessRequests` | The repository's naming rule for new flags is enforced by a test | Rename before first release; the key is also what operators put in `custom.ini` |
| Data is stored as App Platform kinds, not the PRD's SQL tables | Migration guide rule 5 and the golden-file test | `store/` is the only package that would change |
| Slack signing secret is held per org and set by org admins, not on the contact point | The contact point schema is in another repository; a per-policy secret would let one policy's manager forge calls about another's requests | Moves to the contact point once `grafana/alerting` has the field; verification is unchanged |
| Role elevation can be enabled on a folder policy only if it names approvers or an on-call source | Otherwise "the folder's admins", a set that changes with any permission edit, would decide org roles | Loosening it reopens the escalation the spec's FR-013 closes |
| Data source requests are offered only where per-user data source permissions exist (not in OSS) | The OSS implementation of those permissions is a no-op | None in OSS; Enterprise is unaffected |
| Cross-org requests are off by default at instance level | The story widens who can reach an org's owners | One setting |

Also carried forward unchanged from the spec: holders of time-boxed Admin or an elevated role can create things that outlast the window. The plan warns approvers and audits; it does not prevent it. The spec asks for a decision before public preview.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two parts of the design are larger than the simplest thing that could work, and are recorded here so reviewers can weigh them against G3.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New App SDK app plus a domain service, instead of a service with its own tables | G6 forbids a migration except as a last resort; the logic needs core services an app module cannot import | A single service with SQL tables contradicts the migration guide and needs a human-regenerated golden file |
| A grant ledger with prior, applied and baseline values and compare-before-revert, instead of "write the old value back at expiry" | Permission, membership and role rows carry no author, and FR-026/FR-027 forbid undoing other people's changes or raising access | Writing the old value back restores a role an admin lowered during the window and breaks with overlapping grants |

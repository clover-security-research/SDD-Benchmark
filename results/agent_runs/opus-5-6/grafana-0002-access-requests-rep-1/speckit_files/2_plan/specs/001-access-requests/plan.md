# Implementation Plan: Access Requests & Just-in-Time Access

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Users who hit a permission error can ask for a specific level of access for a limited time. The request goes to the owners of the folder, team or data source, who decide in Grafana, by following an email link, or in Slack. Whoever is on call can be approved automatically.

The central design choice is that **a grant never edits standing access**. It adds separate, tagged rows that existing permission checks already combine with the user's own access, and ending it deletes only those rows. Overlapping grants, mid-window changes by admins, provider sync and the last-admin check then work without restore logic. On top of that sit three mechanisms: an evaluator that ignores grants (who may approve), a guard on every place that gives access (nothing outlives a grant), and a per-org version number in cache keys (changes apply at once on every server).

## Technical Context

**Language/Version**: Go 1.27; TypeScript 6 with React 19

**Primary Dependencies**: Existing only: Wire, xorm and `sqltemplate`, `serverlock`, `secrets`, `notifications`, alerting's receiver service, the plugin client; Redux Toolkit Query, `@grafana/ui`, Emotion. One external change: a `signingSecret` field in `github.com/grafana/alerting`

**Storage**: Grafana's SQL database (SQLite, MySQL, PostgreSQL). 12 new tables, 5 new columns ([data-model.md](./data-model.md))

**Testing**: `go test` with `testing/synctest` for time; `TestIntegration*` for the SQL matrix; Jest and React Testing Library; Playwright

**Target Platform**: Grafana server, single or multi-server; OSS and Enterprise

**Project Type**: Web application (Go backend, React frontend) in the existing monorepo

**Performance Goals**: On-call approval within 10 s for 95% of requests; 99.9% of grants ended within 2 minutes; at most one extra primary-key read per authenticated request, and none when the feature is unavailable

**Constraints**: Off by default with no visible change; additive migrations; ending grants must work with the feature off; no dependence on Live, Slack or email; backend and frontend in separate PRs

**Scale/Scope**: 8 user stories, 57 functional requirements, about 20 endpoints, 4 pages, 3 policy tabs. Designed for thousands of orgs and hundreds of active grants per org

No unresolved clarifications. Decisions are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The repository's `AGENTS.md` rules are used instead.

| Rule | Before research | After design |
|---|---|---|
| Follow existing patterns; logic in `pkg/services`, not handlers | Pass | Pass. Classic service, Wire, `sqltemplate`, RTK Query |
| Focused, no over-engineering | Watch | Pass with justification. See Complexity Tracking |
| Tests for new behavior; `synctest` over sleeps | Pass | Pass. See Testing |
| Separate frontend and backend PRs | Pass | Pass. See Delivery order |
| Security: XSS, SQL injection, SSRF | Pass | Pass. Text-only rendering, parameterized SQL, restricted outbound client |
| Metrics conventions | Pass | Pass. Bounded labels, full names |
| Unified storage compatibility | Pass | Pass. `pkg/storage/unified` isn't changed. A remote RBAC service must be deployed first |
| No push without human approval | Pass | Pass |

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── slack-actions.md
│   └── configuration-and-internals.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
pkg/services/accessrequests/          # NEW: the workflow
├── accessrequests.go, models.go, errors.go
├── api/                              # routes, DTOs, requester and approver views
├── accessrequestsimpl/
│   ├── service.go, submit.go, decide.go, homes.go, approvers.go, policies.go
│   ├── notify.go, sweeper.go, metrics.go, audit.go
│   └── store.go, queries/*.sql
├── oncall/                           # IRM, PagerDuty, Opsgenie, custom, restricted client
├── slack/                            # messages, signature check, user lookup
└── accessrequeststest/
pkg/services/accesscontrol/grants/    # NEW: overlay types, interfaces, epoch context
└── grantsimpl/                       # apply, end, standing evaluator, guard, epochs

pkg/services/accesscontrol/           # CHANGED: role prefix, cache keys, acimpl, database, resourcepermissions
pkg/services/authz/rbac/              # CHANGED: effective role, prefixes, epoch in cache keys
pkg/services/user/, org/, team/       # CHANGED: effective role, email trust, grant-only rows
pkg/services/temp_user/               # CHANGED: invitations created under a grant
pkg/services/serviceaccounts/         # CHANGED: guard
pkg/services/authn/authnimpl/sync/    # CHANGED: org sync, email trust, epoch loading
pkg/registry/apis/iam/register.go     # CHANGED: refuse grant-backed writes in Validate
pkg/middleware/org_redirect.go        # CHANGED: cross-org request page
pkg/api/                              # CHANGED: org users, invites, page routes, frontend settings
pkg/services/ngalert/                 # CHANGED: signing secret in Slack contact points
pkg/services/secrets/migrator/        # CHANGED: re-encrypt policy secrets
pkg/services/sqlstore/migrations/     # NEW: access_requests_mig.go
pkg/services/featuremgmt/, pkg/setting/, conf/defaults.ini, conf/sample.ini
pkg/server/, pkg/registry/backgroundsvcs/   # Wire and background service
emails/templates/access_request_*.mjml      # NEW: new request, outcome, reminder

public/app/features/access-requests/  # NEW
├── api/, pages/, components/, hooks/
public/app/features/{dashboard,dashboard-scene,browse-dashboards,datasources,teams,users,serviceaccounts}/
public/app/core/components/AccessControl/   # CHANGED: grant notice
public/app/features/alerting/unified/       # CHANGED: signing secret help text
docs/sources/administration/roles-and-permissions/access-requests/   # NEW
e2e-playwright/various-suite/access-requests.spec.ts                 # NEW
```

**Structure Decision**: The workflow is one new service in the usual layout. The overlay is a separate leaf package because access control, org and team code must use its types without importing the workflow, and because it is the part that needs the closest security review.

## Design

### Submitting

1. Check identity, count against the user's limits, and commit that count so refused attempts are limited too.
2. Resolve the org, target, home and policy. Any failure the caller isn't entitled to know about becomes one generic refusal, with the reason logged.
3. Insert the request as pending.
4. If the effective policy has an on-call source, look the requester up, for at most five seconds. A match approves the request through the same code as a human decision. It is skipped for org Admin elevation and for whoever last changed the source.
5. Otherwise notify approvers. If the server stops between 3 and 5, the sweeper finishes the work.

### Choosing approvers

`homes.go` derives the home and `approvers.go` turns home and policy into a list of eligible people. Both are used at submission, on viewing, and inside the decision transaction, so there is one definition of who may decide. Org admins are added to those asked when too few approvers remain after removing the requester.

### Deciding, granting, ending

See research [R2](./research.md#r2-how-a-grant-is-stored-an-overlay-never-an-edit-to-standing-access), [R7](./research.md#r7-deciding-exactly-once) and [R8](./research.md#r8-ending-grants-on-time). Grafana, email and Slack all call one `Decide` method. Slack only establishes who the person is.

### Risks for reviewers

| Risk | Handling |
|---|---|
| A code path gives access without the guard | Guard sits in shared services rather than handlers; a caller-list test fails on new callers; IAM `/apis` writes are refused |
| A server serves cached access after revocation | Epoch in every key; two-server integration test |
| Cross-org leaks | One generic refusal; requester and approver responses are separate types, not one filtered type |
| Forged approvals | Signature, message binding and fingerprint must all match; no other route in |
| Outbound calls to internal hosts | Empty allowlist by default; address checked at connect time |
| A migration on `org_user` or `user` in large databases | Added columns are nullable or have constant defaults, and nothing is backfilled |
| Rolling upgrade: old servers ignore grants | They give less access, never more. Old servers don't use the epoch, so the docs say to enable the feature after all servers are upgraded |
| Downgrade with active grants | Old versions don't filter grant roles in Enterprise and won't end them. Docs: revoke active grants before downgrading |

## Testing

- **Overlay**: table-driven tests over grant, standing change and ending order, checking that final access equals standing plus remaining grants. Run on all three databases.
- **Guard**: each row of the table in research R5, including chained access and tokens created under a grant.
- **Decisions**: concurrent decisions, lost eligibility, moved and deleted targets, and every channel for the requester's own request.
- **Time**: `synctest` for windows, reminders, retries and timeouts.
- **Privacy**: requester responses compared byte for byte for existing and missing targets.
- **Slack and on-call**: recorded payloads, forged, altered, replayed and cross-channel clicks; a DNS rebinding resolver and redirects for the outbound client.
- **Off state**: existing suites unchanged with the feature off.
- **Frontend**: behavior tests with the mock API, plus one Playwright run of the core loop.

## Delivery order

Each step is a separately reviewable PR and leaves Grafana working. Nothing is user-visible until the toggle and setting are both on.

| # | Step | Side | Stories |
|---|---|---|---|
| 1 | Toggle, settings, migrations | Backend | All |
| 2 | Overlay, effective role, epochs, standing evaluator | Backend | All |
| 3 | Guard and its call sites | Backend | All |
| 4 | Requests, routing, decisions, sweeper, notifications, email | Backend | 1 |
| 5 | Policies and org settings | Backend | 2 |
| 6 | Request page, inbox, policy tabs, settings, grant notices | Frontend | 1, 2 |
| 7 | Elevation and delegation | Backend, then frontend | 3 |
| 8 | Email trust, on-call sources | Backend, then frontend | 4 |
| 9 | Slack, signing secret | Backend, then frontend | 5 |
| 10 | Extensions; teams; cross-org | Backend, then frontend | 6, 7, 8 |
| 11 | Docs, dashboards for metrics, end-to-end tests | Both | All |

Steps 1 to 6 are the first usable release. **The guard (step 3) must ship before any grant can be applied**, because a folder Admin grant already lets its holder give access to others.

## Complexity Tracking

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Overlay package separate from the workflow | Low-level packages need its types | One package creates import cycles through access control, org and user |
| Guard on all access-giving paths | FR-027, SC-007 | Reverting only the grant leaves behind whatever a temporary admin created |
| Per-org epoch read on each request | FR-029 requires the next action on every server | Clearing local caches leaves other servers up to 60 s behind |
| `email_trust` alongside `email_verified` | FR-048 | `email_verified` stays true after an unverified change and is false for provider users |
| Two transactions for approve and apply | Failed applies must be visible and retryable | A single transaction loses the approval when applying fails |

## Before enabling for users

[Open items](./research.md#open-items) lists eight points for product, security, alerting, Enterprise, IRM and release owners. The two with the most effect on scope are the Enterprise companion work, without which the feature stays unavailable in Enterprise, and whether Opsgenie support is still worthwhile.

# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

An organization owner connects a secret backend (HashiCorp Vault or AWS Secrets Manager in 1.29) and grants repositories, optionally limited to environments, the path prefixes they may read. A job declares the secrets it needs in a new `external-secrets` block. When a runner picks the job, Gitea checks the grants, reads each value from the backend as that repository, and delivers it to that job only through the existing `secrets` context. Nothing is stored.

Technical approach, with the reasoning in [research.md](research.md):

- **Resolution at task pick-up** in `services/actions/task.go`, moved outside the pick limiter and bounded by a timeout. A refused or failed reference fails the job on the server before the runner receives it.
- **Reads carry the repository's identity.** Vault: Gitea signs a job identity token with the existing Actions OIDC key and logs in through Vault's JWT auth. AWS: `AssumeRole` per job with session tags and a session policy. The backend's own policy and audit log therefore see the repository.
- **The stored connection credential never reads secrets on Vault.** It only renews and revokes leases by token accessor, which lets Gitea release leases after a restart without storing any token.
- **No value cache.** Every job reads from the backend, so rotation and revocation apply to the next job.
- **Fork pull requests** get empty values for every event type, with no backend call.
- **All backend traffic** uses the instance's existing egress policy, `https` only, without following redirects.
- **Records**: a dedicated table for resolution attempts (feeds the job view, the owners' Activity page and the admin counters); connection and grant changes go to the existing audit log.

Nobody was available for questions. The choices that need confirmation by Product and the security review are listed in [research.md](research.md#decisions-to-confirm), and the points that could not be checked from this checkout in [research.md](research.md#to-verify-during-implementation).

## Technical Context

**Language/Version**: Go 1.27 (backend), TypeScript with Vue 3 (run view), Go HTML templates (settings pages)

**Primary Dependencies**: chi (routing), XORM (database), `gitea.dev/actionslib` (workflow model, runner protocol), `golang-jwt/jwt/v5` (job identity token), `modules/egress` (outbound policy). New: `github.com/aws/aws-sdk-go-v2` with `credentials`, `service/sts`, `service/secretsmanager`. Vault is called over plain HTTPS without a client library

**Storage**: The instance database (SQLite, MySQL, PostgreSQL, MSSQL) through XORM. Four new tables, one migration (370). No existing table changes

**Testing**: `go test` unit tests next to the code, integration tests in `tests/integration` with the existing mock runner and an `httptest` fake backend, one Playwright e2e test in `tests/e2e`, a migration test

**Target Platform**: Self-hosted Gitea server on every platform Gitea supports. No runner change

**Project Type**: Web service with server-rendered UI and a REST API (existing monolith)

**Performance Goals**: Resolution adds under 5 seconds to job start for a job with up to 10 references against a healthy backend (SC-008): one login plus parallel reads. Leases released within 1 minute of job end (SC-006)

**Constraints**: Resolved values, backend tokens and passthrough credentials never reach the database, logs or records (FR-028, SC-007). Backend calls never hold a task-pick limiter slot. Resolution is bounded by `EXTERNAL_SECRETS_RESOLVE_TIMEOUT` (default 4s). Every backend call passes the egress policy at dial time (FR-009). Off by default (FR-001)

**Scale/Scope**: Organization-level only. Two backends. About 10 references per job, tens of connections per organization. Roughly: 4 models, 1 migration, 2 backend clients, 1 service package, 10 API routes, 10 web routes, 4 templates, 1 Vue change, 2 cron tasks, 3 settings

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The repository's `AGENTS.md` and `docs/` guides are the binding rules for this project and are used as the gates instead.

| Gate (source) | Status | How the plan meets it |
|---------------|--------|-----------------------|
| Follow package layout and dependency direction `cmd → routers → services → models → modules` (`docs/guidelines-backend.md`) | PASS | Backend clients in `modules`, tables in `models/secret`, logic in `services/secretbackend`, handlers in `routers` |
| Check prior art in GitHub and GitLab before designing behavior (`AGENTS.md`) | PASS | Research D1, D4, D5: GitLab's job-level `secrets` keyword and both platforms' OIDC-to-Vault model |
| No code for theoretical edge cases (`AGENTS.md`) | PASS | No value cache, no session reuse, no alternative auth methods, no redirect handling in 1.29 |
| Avoid migrations unless the alternative is a workaround (`docs/development.md`) | PASS | New tables are required; no existing table is altered |
| `go.mod` changes must be justified (`docs/guidelines-backend.md`) | PASS, needs PR justification | AWS SDK for request signing, research D5. Vault needs no dependency |
| API follows the route, method, status and pagination rules; swagger regenerated (`docs/guidelines-backend.md`) | PASS | [contracts/rest-api.md](contracts/rest-api.md) |
| New settings documented in `app.example.ini` plus the docs companion PR (`docs/development.md`) | PASS | Research D14 |
| Only `locale_en-US.json` is edited (`AGENTS.md`) | PASS | |
| Fewest, fastest tests; unit tests where logic is isolated (`AGENTS.md`, `docs/testing.md`) | PASS | Research D18: security rules are pure functions with unit tests; one integration file; one e2e test |
| Fix causes rather than weaken checks (`AGENTS.md`) | PASS | The pick limiter is narrowed rather than bypassed |

**Post-design re-check (after Phase 1)**: PASS. The design added no package outside the layout above, no second dependency, and no change to an existing table. One item is carried as a known limitation rather than a violation: configuration-change records depend on the audit log being enabled (research D13).

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── workflow-syntax.md
│   ├── rest-api.md
│   ├── web-ui.md
│   └── backend-interface.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/actions.go                    # EXTERNAL_SECRETS_ENABLED, EXTERNAL_SECRETS_RESOLVE_TIMEOUT
├── egress/policies.go                    # secret-backend policy constructor
├── actions/jobparser/
│   ├── model.go                          # Job: environment, external-secrets
│   ├── validate.go                       # allow the new job key
│   └── external_secrets.go               # parse and validate the block, evaluate path
├── secretbackend/                        # new
│   ├── backend.go                        # interface, value and lease types, error categories
│   ├── path.go                           # path and prefix rule
│   ├── httpclient.go                     # egress-checked client, https only, no redirects
│   ├── vault/                            # JWT login, reads, leases, passthrough check
│   └── awssm/                            # AssumeRole, GetSecretValue
└── structs/secret_backend.go             # API request and response structs

models/
├── secret/
│   ├── backend_connection.go             # new tables, see data-model.md
│   ├── backend_grant.go
│   ├── backend_resolution.go
│   └── backend_lease.go
├── audit/action.go                       # organization:secretbackend:* actions
└── activities/statistic.go               # counters

modelmigration/
├── migrations.go                         # register 370
└── v29/v370.go                           # create the four tables

services/
├── secretbackend/                        # new
│   ├── connection.go                     # create, edit, delete, credential rules, audit
│   ├── grant.go                          # grant changes, lease release on removal
│   ├── resolve.go                        # authorize and resolve a job's references
│   ├── lease.go                          # renew, release, notifier on job end
│   └── health.go                         # health checks
├── actions/
│   ├── task.go                           # call resolution in task assembly, narrow the limiter, fail job
│   ├── oidc.go                           # environment claim, token for backend login
│   └── cleanup.go                        # prune old resolution records
├── cron/tasks_actions.go                 # check_secret_backends, release_external_secret_leases
└── forms/                                # connection and grant forms

routers/
├── api/v1/
│   ├── api.go                            # routes, owner-only, feature gate
│   ├── org/secret_backend.go             # handlers
│   └── swagger/                          # options and responses
└── web/
    ├── web.go                            # routes in the organization settings group
    ├── org/setting/secret_backends.go    # handlers
    └── repo/actions/view.go              # external secrets in the job view data

templates/org/settings/
├── navbar.tmpl                           # menu item
├── secret_backends.tmpl                  # list
├── secret_backend_edit.tmpl              # create and edit
├── secret_backend_view.tmpl              # details and grants
└── secret_backends_activity.tmpl         # resolution records

web_src/js/components/ActionRunJobView.vue  # External secrets block
options/locale/locale_en-US.json
custom/conf/app.example.ini
modules/metrics/collector.go

tests/
├── integration/
│   ├── actions_external_secrets_test.go  # mock runner + fake backend
│   └── api_org_secret_backends_test.go
└── e2e/org-secret-backends.test.ts
```

**Structure Decision**: The feature is added inside Gitea's existing layers; there is no new top-level project. New code is concentrated in two new packages, `modules/secretbackend` (backend clients behind one interface, no database access) and `services/secretbackend` (authorization, resolution, leases, records). The new tables join `models/secret`, next to stored secrets. Touch points in existing code are deliberately few: task assembly in `services/actions/task.go`, the job parser, the OIDC claims, routes, and the job view.

## Design Overview

### Resolution flow

```text
runner FetchTask
  └─ claim job (inside pick limiter)            CreateTaskForRunner
  └─ assemble task (outside pick limiter)       buildRunnerTask
       ├─ stored secrets, as today              GetSecretsOfTask
       └─ external secrets                      secretbackend.ResolveForTask
            1. parse external-secrets from the job payload; none → done
            2. fork pull request → empty values, records "withheld", done
            3. feature off → refuse all
            4. per reference: connection in the run repository's organization,
               called-workflow rule, evaluate and validate path, match grants
            5. any refusal → write records, fail the job, contact no backend
            6. per connection: open a session as the job, read references in
               parallel under the timeout, issue passthrough if requested
            7. any failure → revoke what was issued, write records, fail the job
            8. success → store lease rows if any, write records,
               merge values into Task.Secrets
```

Steps 4 to 5 run entirely before step 6, so a job with one ungranted reference causes no backend read at all (FR-023, SC-003).

### Requirement coverage

| Requirements | Where |
|--------------|-------|
| FR-001, FR-002 availability | Settings, route gates, `feature_disabled`; stored-secret code path unchanged |
| FR-003 to FR-008 connections | `models/secret/backend_connection.go`, `services/secretbackend/connection.go`, `health.go`, web and API handlers |
| FR-009 to FR-011 outbound safety | `modules/secretbackend/httpclient.go`, `modules/egress`, typed errors (research D6) |
| FR-012 to FR-017 usage policy | `backend_grant.go`, `grant.go`, repository transfer and delete notifier (research D9) |
| FR-018 to FR-021 references | `jobparser/external_secrets.go`, `modules/secretbackend/path.go` (research D1) |
| FR-022 to FR-030 resolution | `resolve.go`, `services/actions/task.go` (research D2, D3) |
| FR-031 to FR-033 untrusted triggers | `resolve.go` steps 2 and 4 (research D11) |
| FR-034 to FR-040 freshness and leases | No cache (research D12); `lease.go`, cron task (research D7) |
| FR-041 to FR-044 passthrough | `vault` passthrough with scope check; unavailable on AWS (research D8) |
| FR-045 to FR-049 records | `backend_resolution.go`, audit actions, Activity page, job view, statistics (research D13) |

### Delivery order

Each step leaves the tree working and the feature off by default.

1. **Foundation**: settings, migration and models, path rule, job parser support for `external-secrets` and `environment`, backend interface and HTTP client.
2. **Story 1 (P1)**: connections and grants in the service, web interface and API, health check, audit actions.
3. **Stories 2 and 3 (P1)**: Vault reads, resolution in task assembly with the limiter change, server-side job failure, fork pull request and called-workflow rules, resolution records.
4. **Story 4 (P2)**: version pinning, lease rows, release on job end, cron renewal and release, release on grant and connection changes.
5. **AWS Secrets Manager** (FR-004): the second backend behind the same interface.
6. **Story 5 (P3)**: Vault passthrough.
7. **Story 6 (P3)**: job view block, Activity page, API listing, admin counters.

The verification items in [research.md](research.md#to-verify-during-implementation) belong at the start of step 3, because two of them (runner fetch timeout, server-side job failure) can change how that step is built.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The entries below are the places where the design is more involved than the simplest reading of the spec, and why.

| Added complexity | Why needed | Simpler alternative rejected because |
|------------------|------------|-------------------------------------|
| Two identities per Vault connection (job identity for reads, stored AppRole for leases) | FR-025 needs reads attributed to the repository; FR-038 needs leases released after a restart | One stored credential reading for all repositories fails FR-025. No stored credential means leases are lost with the process |
| Narrowing the task-pick limiter | Backend calls of up to several seconds must not block job assignment for the instance | Leaving resolution inside the limiter lets one slow backend stall all runners |
| Dedicated resolution table next to the audit log | The job view and counters need structured rows, and they must exist even when the audit log is off | Audit events store metadata as a blob and are disabled by default |
| New Go dependency (AWS SDK) | Request signing for STS and Secrets Manager | Hand-written signing is security-sensitive code to maintain |
| Passthrough scope check against an internal Vault endpoint | FR-042 limits the credential to Gitea's grants, and Vault cannot intersect policies | Handing out the role's token unchecked could exceed the grants; a generated policy needs a near-root credential |

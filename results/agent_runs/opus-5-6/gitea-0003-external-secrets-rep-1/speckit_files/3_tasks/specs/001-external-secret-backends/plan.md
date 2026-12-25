# Implementation Plan: External Secret Backends & Rotation for Actions

**Branch**: `001-external-secret-backends` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-external-secret-backends/spec.md`

## Summary

Organizations connect HashiCorp Vault or AWS Secrets Manager. Workflows reference secrets by path, and Gitea reads them when a job is assigned to a runner, without storing the values.

- **Syntax**: `secrets.ext(...)` is converted to a legal expression when a workflow is parsed, and to an ordinary secret name when a job is delivered. Runners need no change.
- **Access**: Gitea checks the feature switch, the run's trust, the grants and the environment rule before any backend contact. It then signs in to the backend with an identity specific to that repository and environment.
- **Rotation**: every job reads the current value. There is no value cache.
- **Leases**: a dynamic credential's Vault session is stored encrypted, renewed while the job runs, and revoked when it ends.

Reasons and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27, TypeScript with Vue 3, Go HTML templates

**Primary Dependencies**: existing only (XORM, chi, `gitea.dev/actionslib` v1.5.2, `golang-jwt/jwt/v5`, `prometheus/client_golang`). `go.mod` does not change

**Storage**: the Gitea database (SQLite, PostgreSQL, MySQL, MSSQL): six new tables and one new column, in migration 370. The existing queue carries lease IDs only

**Testing**: `go test`, `make test-integration`, `make test-migration`, Vitest, Playwright. Fake HTTPS backends with `httptest`

**Target Platform**: Gitea server, including several instances sharing one database

**Project Type**: web service with server-rendered pages and Vue components

**Performance Goals**: under 2s added to job start for 95% of jobs with up to 10 references (SC-006). 99% of leases released within 1 minute (SC-007)

**Constraints**: the runner gives up on a job fetch after 5s, so resolution has a 4s deadline. No values in the database, queue, logs, traces or errors. Backend calls must not hold a task assignment slot or a database transaction

**Scale/Scope**: 7 user stories, 44 requirements, 2 backend types, about 15 API operations, 1 settings area, 1 run view block

No open "NEEDS CLARIFICATION" items.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The repository's binding rules, in `AGENTS.md` and `docs/`, are used as gates instead.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Verify, never assume | `AGENTS.md` | Pass | Pass. Parser behaviour tested, runner timeout and Vault permissions endpoint read in source |
| Check prior art in GitHub and GitLab | `AGENTS.md` | Pass | Pass (R3) |
| Dependencies flow `routers → services → models → modules` | `guidelines-backend.md` | Pass | Pass. Backend clients do not import models |
| Justify `go.mod` changes | `guidelines-backend.md` | Pass | Pass. None (R10) |
| No code for theoretical edge cases | `AGENTS.md` | Pass | Pass. Cache dropped (R7), one Vault method (R3) |
| Avoid migrations unless needed | `development.md` | Pass | Pass. New persistent state requires one |
| API conventions, Swagger, pagination | `guidelines-backend.md` | Pass | Pass ([contracts/api.md](contracts/api.md)) |
| Fewest and fastest tests | `AGENTS.md` | Pass | Pass. Most logic is testable without a server |
| Document new options | `development.md` | Pass | Pass. `app.example.ini` here, companion PR in `gitea/docs` |

No violations.

## Design

### Job start

```text
FetchTask → TryPickTask
  [task slot held]   claim the job, build the task payload as today
  [slot released]    find references in the job and in its callers' secrets mappings
                     none → deliver as today
                     1. feature on?  2. run trusted?  3. callers inherit?
                     4. evaluate and check paths
                     5. connection enabled and grant found?  6. environment rule met?
                     any refusal → fail the job, no backend contact at all
                     7. one sign-in per grant, reads in parallel, 4s in total
                     8. store leases, then check that the job is still active
  success → replace references, add values to the task's secrets, deliver
  failure → release leases, fail the job, write the message, tell the runner to poll again
```

- All references are checked before the first backend request, so a job with one refused reference causes no reads.
- Steps 1 to 6 use current data, so grant changes affect queued jobs and re-runs (FR-021).
- On failure, `StopTask(StatusFailure)` ends the task, and the usual job, run and commit status notifications follow.
- A failed job must not look like "no work available". `TryPickTask` returns `throttled`, so the runner polls again without skipping other waiting jobs.
- `PickTask` currently sends its "job started" notifications before returning. They stay in that order, so a failed job goes from started to completed.

### Components

| Component | Responsibility |
|---|---|
| `modules/actions/jobparser/external_secret.go` | Find, check, normalize and replace references. Evaluate paths |
| `modules/secretbackend` | Vault and AWS clients, path rules, reasons |
| `models/secretbackend` | Tables and queries |
| `services/secretbackend` | Connection, grant and rule management, authorization, health checks, lease renewal and release, audit |
| `services/actions/external_secret.go` | Job start flow, identity statements, failure message |
| `services/actions/external_secret_trust.go` | Trust verdict at run creation |

`services/actions` imports `services/secretbackend`, never the reverse. Signing is passed in as a function.

### Changes to existing behaviour

| File | Change |
|---|---|
| `modules/actions/jobparser/aliases.go` | Normalize references in `resolveYamlAliases` |
| `modules/actions/jobparser/model.go` | Keep `environment` on `Job`, including in `Clone` |
| `modules/actions/jobparser/workflow_call.go` | Accept a reference as a mapped secret |
| `models/secret/secret.go` | Caller chain walk skips mapped references. They are resolved in the job start flow |
| `services/actions/task.go` | Split claiming from delivery. Remove `environment` and replace references in the payload |
| `services/actions/oidc.go` | Sign backend statements. Refuse the reserved audience in `CreateOIDCToken` |
| `services/actions/notifier_helper.go`, `workflow.go`, `schedule_tasks.go` | Set the trust verdict on new runs |
| `services/actions/cleanup.go`, `services/repository/delete.go`, `services/repository/transfer.go`, `services/org/org.go` | Remove rows and grants, never leases |
| `services/migrations/codecommit.go` | Use the shared SigV4 helper |

### Security invariants

Each needs a test that fails if it is broken.

1. A run not marked trusted causes no backend request, for every event type, after approval, and after a re-run.
2. The path that is authorized is byte for byte the path that is sent.
3. A job cannot obtain a token with a backend audience.
4. No stored row, log line, error or API response contains a value, a credential, a session token in clear, or backend response text.
5. A connection never uses credentials from the server's environment, files or metadata service.
6. A lease is stored before its value is delivered.
7. A passthrough token is delivered only after its permissions have been checked.

## Project Structure

### Documentation (this feature)

```text
specs/001-external-secret-backends/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1-R14, points needing confirmation
├── data-model.md              # Tables, states, reasons
├── quickstart.md              # Validation guide
├── contracts/
│   ├── workflow-syntax.md
│   ├── api.md
│   └── backends.md
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

```text
modelmigration/v29/v370.go                       # new, and migrations.go
models/secretbackend/                            # new: backend, environment, grant, lease, resolution
models/actions/run.go                            # external_secret_trust
models/audit/action.go                           # new audit actions
modules/actions/jobparser/external_secret.go     # new
modules/secretbackend/                           # new: backend.go, path.go, vault.go, aws.go
modules/auth/awssig/                             # new: SigV4 helper moved from codecommit.go
modules/setting/actions.go                       # EXTERNAL_SECRETS, EXTERNAL_SECRETS_TIMEOUT
modules/metrics/collector.go
modules/structs/secret_backend.go                # new
services/secretbackend/                          # new: manage, authorize, health, lease, notifier
services/actions/external_secret*.go             # new
services/cron/tasks_actions.go                   # lease and health tasks
services/forms/secret_backend_form.go            # new
routers/api/v1/api.go                            # routes, next to addActionsRoutes for organizations
routers/api/v1/org/secret_backend.go             # new
routers/api/v1/swagger/                          # response and option registration
routers/web/org/setting/secret_backends.go       # new
routers/web/web.go
routers/web/repo/actions/view.go                 # references block, only for Actions writers
templates/org/settings/secret_backends.tmpl      # new list page
templates/org/settings/secret_backend_edit.tmpl  # new: details, grants, environment rules
templates/org/settings/{navbar,actions}.tmpl
web_src/js/components/ActionRunView.ts, ActionRunJobView.vue
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/actions_external_secret_test.go    # new
tests/integration/api_org_secret_backend_test.go     # new
tests/e2e/secret-backends.test.ts                    # new
```

**Structure Decision**: Follow the existing layered layout. Backend clients go in `modules` because they need nothing from Gitea's data. The feature gets its own model and service packages instead of growing `models/secret`, which covers stored secrets and stays almost unchanged.

## Configuration

```ini
[actions]
;; Allow organizations to connect external secret backends
;EXTERNAL_SECRETS = false
;; Time limit for resolving a job's external secrets, must stay below the runners' fetch_timeout (default 5s)
;EXTERNAL_SECRETS_TIMEOUT = 4s
```

Cron tasks: `sync_secret_backend_leases` every minute and `check_secret_backends` every 5 minutes. The lease task is registered whenever Actions is enabled, even with `EXTERNAL_SECRETS` off. If Actions itself is disabled, leases expire by themselves.

## Delivery Phases

| Phase | Content | Release rule |
|---|---|---|
| 1. Foundation | Settings, migration, models, parser, path rules, trust verdict, identity statements | No visible effect |
| 2. Stories 1, 2, 3 (P1) | Both backends, grants, job start flow, connection and grant management in web and API, resolution records and run view block, audit events | Ship together |
| 3. Story 4 (P2) | Environment rules | Until then, grants cannot be limited |
| 4. Story 5 (P2) | Leases. Until then a response with a lease is refused and its session revoked | Independent |
| 5. Story 6 (P2) | Health checks, release on disable, metrics | Release on disable needs phase 4 |
| 6. Story 7 (P3) | Passthrough | Needs phase 4 |
| 7. Finish | User documentation, screenshots, security test pass, [quickstart](quickstart.md) | Before enabling for pilots |

The migration creates the full schema in phase 1, so later phases need none. Phases 1 and 2 are the minimum for the 5 February 2027 freeze.

## Test Strategy

| Level | Covers |
|---|---|
| Unit: `jobparser` | Syntax, placement, normalization round trip, unchanged output without references, path evaluation and injection |
| Unit: `modules/secretbackend` | Requests and responses against fake HTTPS servers, error reasons, redirects, passthrough permission check, SigV4 vectors |
| Unit: `models`, `services` | Grant matching, environment rules, trust table, lease states, credential re-entry |
| Integration | `FetchTask` from claim to delivery or failure, slow backend beside an unrelated job, caller mappings, every fork event, transfer and deletion, permissions of the API |
| Migration | New tables, and existing runs left as unknown |
| E2E | One pass through adding a connection and a grant |

A recording fake backend asserts "no request was made" for invariant 1. A sentinel value searched for in the database and logs covers invariant 4 and SC-009.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-005, FR-007 | [Connection](data-model.md#secret_backend-connection), R3, R8, R10 |
| FR-006 | [Backends](contracts/backends.md), cron task |
| FR-008 to FR-013 | [Syntax](contracts/workflow-syntax.md), R1, R2, R12 |
| FR-014 to FR-018 | [Grant](data-model.md#secret_backend_grant-grant), [environment rule](data-model.md#secret_backend_environment-environment-rule), R12 |
| FR-019, FR-020 | R3, R4, [identity statement](contracts/backends.md#identity-statement) |
| FR-021, FR-023 to FR-026 | Job start flow, R6 |
| FR-022, FR-041 | [API](contracts/api.md) |
| FR-027 to FR-029 | R7. Always the latest version, no cache |
| FR-030, FR-031 | R5 |
| FR-032 to FR-034 | R8, [lease](data-model.md#secret_backend_lease-lease) |
| FR-035, FR-036 | R9 |
| FR-037, FR-038 | R11 |
| FR-039, FR-040, FR-043 | R13, R14, audit actions |
| FR-042, FR-044 | Configuration, phase 7 |

## Risks

| Risk | Response |
|---|---|
| 4s is short for a distant or busy backend | Setting can be raised together with the runners' `fetch_timeout`. The message names the timeout |
| Vault changes the internal permissions endpoint | Passthrough is refused, nothing else is affected |
| An administrator does not check `aud` or `sub` in the backend | The settings page shows the exact values, and the documentation gives complete examples |
| Private backends are blocked by the outbound policy | The message gives a general "unreachable" reason, and the documentation covers `ALLOWED_HOST_LIST` |
| Four decisions await confirmation | Listed at the end of [research.md](research.md#points-for-product-or-the-security-reviewer). None blocks phase 1 |

## Complexity Tracking

No violations to justify.

# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-11-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The feature adds named deployment environments for Gitea Actions at repository and organisation level. Each environment has write-only secrets, variables and protection rules: required reviewers with a count and self-review prevention, a wait timer, branch and tag policies, and an external change-management gate. It also adds deployment history, a complete `actions:environment` audit trail, admin break-glass and a REST API. Everything is behind `[actions] ENABLE_ENVIRONMENTS` (default off).

**Technical approach.** Jobs that declare `environment:` stay in the existing `Blocked` status. One service chokepoint in the job emitter (`gateJobEnvironment`) creates an `action_deployment` row for each job and evaluates rules against the current configuration. A deployment is released exactly once, through conditional updates that move the deployment from `waiting` to `approved` and the job from `Blocked` to `Waiting`. `claimJobForRunner` refuses any job that declares an environment without an approved deployment. Environment secrets and variables live in separate tables, so no existing query can leak them. They are added only in `buildRunnerTask`, for the gated job, after release, and never for fork pull requests. Gate requests use the webhook egress policy and HMAC signing. Decisions require a hashed, single-use token tied to one deployment. A 15-second cron sweep handles wait timers, gate retries and timeouts, and 30-day expiry. Every decision path (web, API, gate, cron, break-glass) goes through one service function, so permissions and auditing are the same everywhere (FR-038). Where the PRD conflicts with G6, the spec's deviations were adopted unchanged. Full rationale is in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`: `go 1.27`, toolchain go1.27.4); TypeScript and Vue 3 for the run page; Go HTML templates for settings pages

**Primary Dependencies**: chi router, XORM, `gitea.dev/actionslib` v1.5.2 (runner protocol and expression evaluator), in-repo `modules/actions/jobparser`, `modules/egress`, `modules/secret`, `modules/glob`, `modules/queue`, `services/cron`, `services/audit`, `services/mailer`, Fomantic UI and Tailwind (`tw-*`)

**Storage**: SQL database through XORM (SQLite, MySQL, PostgreSQL, MSSQL). Seven new tables in one migration (`modelmigration/v29/v370.go`); no changes to existing tables. See [data-model.md](data-model.md)

**Testing**: Go unit tests next to the code; integration tests in `tests/integration/` with the existing `mockRunner`; one Playwright e2e test in `tests/e2e/`; `make test-migration`. See [quickstart.md](quickstart.md)

**Target Platform**: The Gitea server on Linux, macOS, Windows or containers; any registered `gitea-runner` (runner protocol unchanged)

**Project Type**: A monolithic web service with a server-rendered UI, a REST API and a runner gRPC/Connect API

**Performance Goals**: An approved deployment starts within 30 seconds of its last rule being satisfied (SC-005). Approvals and gate decisions release the job at once; wait timers depend on the 15-second sweep. Gating adds at most a few indexed queries per job start. The runner claim path adds one indexed lookup, only for jobs that declare an environment

**Constraints**: No path may give a job environment secrets before release, or to any other job (SC-001, SC-003). Correctness holds on MSSQL, which has no `FOR UPDATE`, through conditional updates and unique indexes. Behaviour with the feature off is unchanged. The runner protocol is unchanged. Swagger and the GitHub API shape are followed where they exist

**Scale/Scope**: Dozens of environments per repository or organisation; up to 20 reviewer entries and 50 ref policies per environment; deployments grow with runs and are removed with run retention. Nine user stories; Stories 1–4 and 8 are the first increment (spec Assumptions)

No `NEEDS CLARIFICATION` items remain. All open points were decided in [research.md](research.md) (D1–D19).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to check against. As the user asked, this was decided without asking: the project's binding rules in `AGENTS.md` and the `docs/` guides serve as the constitution. Gates:

| # | Gate (source) | Status | Evidence |
|---|---------------|--------|----------|
| G1 | Dependencies flow `cmd → routers → services → models → modules` (guidelines-backend) | PASS | Models in `models/actions`, business logic in `services/actions`, handlers in `routers/{web,api/v1}`, settings in `modules/setting` |
| G2 | No new third-party dependencies unless justified (guidelines-backend, -frontend) | PASS | Reuses `modules/egress`, `modules/secret`, `modules/glob` and `modules/queue` |
| G3 | DB read-then-write guarded by conditional `UPDATE` or lock; MSSQL-safe (guidelines-backend) | PASS | research D5; data-model state machine |
| G4 | Migrations only when needed; declare indexes in models (development, guidelines-backend) | PASS | One additive migration with new tables only, indexes declared on the structs |
| G5 | API follows GitHub, structs in `modules/structs`, swagger regenerated, pagination and `X-Total-Count` (guidelines-backend) | PASS | [contracts/api.md](contracts/api.md) |
| G6 | New config options documented in `app.example.ini` plus a docs companion PR (development) | PASS | [contracts/workflow-and-config.md](contracts/workflow-and-config.md) |
| G7 | Templates render only and Go prepares the data; frontend conventions (`tw-*`, `fetch-action`, no `?.` when a value always exists) | PASS | [contracts/web-ui.md](contracts/web-ui.md) |
| G8 | Locale: edit only `locale_en-US.json` (AGENTS.md) | PASS | web-ui contract |
| G9 | Check prior art in GitHub and GitLab before designing (AGENTS.md) | PASS | research "Prior art" |
| G10 | No code for theoretical edge cases; document the ones ignored (AGENTS.md) | PASS | research D19 |
| G11 | Fewest and fastest tests; unit tests where possible; integration tests under 2 s and e2e under 4 s (AGENTS.md, testing) | PASS | Matrix in quickstart: the rule logic is unit-tested; one integration test per story group; one e2e test |
| G12 | Spec G6, "no new way to escalate", is a design gate | PASS | SC-003 is covered by the chokepoint plus the claim-time check (D3), separate secret tables (D2), eligibility checks (D6), PR-ref exclusion (D7), gate tokens and egress (D11), and break-glass limits (D12) |

**Post-design re-check (after Phase 1)**: all gates still pass. The design does not introduce a new `Status` value or touch the runner protocol, and it changes no existing table. Complexity Tracking is therefore empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md              # This file
├── research.md          # Phase 0: decisions D1–D19, verified code facts, prior art
├── data-model.md        # Phase 1: 7 tables, state machine, cleanup
├── quickstart.md        # Phase 1: validation commands and manual scenarios
├── contracts/
│   ├── api.md                  # REST API v1 endpoints
│   ├── gate-protocol.md        # Outbound gate request + decision callback
│   ├── audit-events.md         # actions:environment:* audit actions
│   ├── workflow-and-config.md  # `environment:` syntax, runner payload, app.ini
│   └── web-ui.md               # Web routes, run page review panel, email
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
modules/
├── actions/jobparser/model.go          # + Job.RawEnvironment, Clone, EnvironmentName()
├── setting/actions.go                  # + Actions.EnableEnvironments
└── structs/repo_actions_environment.go # NEW API structs

models/
├── actions/environment.go              # NEW ActionEnvironment, reviewers, RefPolicy, finders
├── actions/environment_secret.go       # NEW encrypted env secrets (reuses modules/secret)
├── actions/environment_variable.go     # NEW env variables
├── actions/deployment.go               # NEW ActionDeployment, DeploymentStatus, conditional transitions
├── actions/deployment_decision.go      # NEW decisions (append-only)
├── actions/deployment_gate.go          # NEW gate rows, token hash/lookup
├── actions/task.go                     # claimJobForRunner: refuse unreleased environment jobs
├── audit/action.go                     # + actions:environment:* actions
├── repo.go / organization deletion     # + cleanup beans
└── fixtures/action_environment*.yml    # NEW fixtures for unit tests

modelmigration/
├── migrations.go                       # + newMigration(370, …)
└── v29/v370.go                         # NEW create tables

services/
├── actions/environment.go              # NEW CRUD + validation + audit
├── actions/environment_gate.go         # NEW gateJobEnvironment (single chokepoint), rule evaluation, release
├── actions/deployment_review.go        # NEW ReviewDeployments (web/API/batch), BreakGlass
├── actions/deployment_gate.go          # NEW gate delivery queue, signing, decision handling
├── actions/deployment_sweep.go         # NEW cron sweep: timers, retries, timeouts, expiry
├── actions/job_emitter.go              # call gateJobEnvironment before PrepareToStartJobWithConcurrency
├── actions/run.go, rerun.go, approve.go# keep env jobs Blocked/Pending and request post-commit emit
├── actions/task.go                     # buildRunnerTask: overlay env secrets/vars after release
├── actions/cancel.go, notify.go        # cancel waiting deployments; update deployment result on job finish
├── cron/tasks_actions.go               # + registerDeploymentProtection
└── mailer/mail_deployment_review.go    # NEW reviewer email

routers/
├── api/v1/api.go                       # + routes (contracts/api.md)
├── api/v1/repo/action_environment.go   # NEW repo env, secrets, vars, pending, approvals, deployments
├── api/v1/org/action_environment.go    # NEW org env endpoints
├── api/v1/actions/deployment_gate.go   # NEW gate decision callback
├── api/v1/swagger/{repo,options}.go    # + registrations
├── web/web.go                          # + routes (contracts/web-ui.md)
├── web/shared/actions/environments.go  # NEW shared repo/org settings handlers
└── web/repo/actions/view.go, deployments.go # ViewResponse.deployments, review, bypass, env page

templates/
├── repo/settings/navbar.tmpl, actions.tmpl   # + Environments entry
├── shared/actions/environment_list.tmpl, environment_edit.tmpl  # NEW
├── repo/actions/environment.tmpl             # NEW read-only env page for reviewers
└── mail/repo/actions/deployment_review.tmpl (+ .devtest.yml)  # NEW

web_src/js/components/RepoActionView.vue + ActionRunView.ts  # review panel, labels, bypass modal
options/locale/locale_en-US.json                             # new keys
custom/conf/app.example.ini                                  # ENABLE_ENVIRONMENTS, cron section

tests/
├── integration/actions_environment_test.go     # NEW Stories 1–3, 8 (mockRunner)
├── integration/api_actions_environment_test.go # NEW Story 9
├── integration/actions_deployment_gate_test.go # NEW Story 5
└── e2e/actions-environments.test.ts            # NEW review panel
```

**Structure Decision**: This is Gitea's existing single-repository layout. Persistence goes in `models/actions` next to the related secret and variable code. All rule logic goes in `services/actions`, so web, API, gate callback and cron share one implementation. Repository and organisation settings share handlers through `routers/web/shared/actions`, the same pattern used for runners and variables.

## Delivery increments (for /speckit-tasks)

1. **Foundation**: feature switch, jobparser field, migration and models, audit actions.
2. **P1, Stories 1–2**: environment CRUD and secrets UI and API; the gate chokepoint with no rules and with required reviewers; secret overlay; claim-time check; review panel; email.
3. **P2, Stories 3–4**: ref policy, wait timer and sweep, full audit coverage. Story 8 (rerun) fits here too, because it falls out of the per-job deployment rows.
4. **P3, Stories 5–7 and 9**: external gate, organisation environments, break-glass, deployment history API.

Each increment can ship on its own behind the feature switch.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no violations.

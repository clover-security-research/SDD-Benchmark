# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Give an Actions job a named deployment target (`environment:`) that owns secrets, variables and protection rules (required reviewers, wait timer, branch/tag policy, external gate), with every decision in the audit log, an administrator break-glass and a REST API.

Technical approach (details in [research.md](research.md)):

- New `action_environment*` and `action_deployment*` tables in `models/actions`; environment secrets and variables are kept apart from the existing `secret` and `action_variable` tables so no existing query can return them.
- A job that targets an environment stays `Blocked` until its deployment is `released`. One gate function is called wherever a job can become `Waiting`; runner pickup and secret resolution check the deployment again on their own, so a missed call site blocks a job instead of leaking a secret.
- Decisions that release or end a deployment write their audit entry in the same transaction through a new error-returning recorder; the existing recorder is best effort and cannot satisfy FR-036.
- External gate requests go through the webhook egress policy and are answered with a single-use credential, never with a run ID alone.
- Everything is behind `[actions] ENVIRONMENTS` (default off).

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`); TypeScript and Vue 3 for the run view; Go HTML templates

**Primary Dependencies**: chi router, XORM, `gitea.dev/actionslib` (workflow model, runner protocol), `modules/queue`, `modules/egress`, `modules/glob`, `services/audit`, `services/mailer`. No new third-party dependency.

**Storage**: SQLite, MySQL, PostgreSQL, MSSQL through XORM; one migration (ID 370 in `modelmigration/v29`) adding eight tables and one column

**Testing**: `go test` unit tests next to the code, `tests/integration` (mock runner) for end-to-end flows, Vitest for the run view, one Playwright test in `tests/e2e`, `make test-migration`

**Target Platform**: Gitea server (Linux, macOS, Windows), single or multi-instance

**Project Type**: Web service with server-rendered pages, a Vue component and a REST API

**Performance Goals**: A deployment starts within one minute of its last rule being satisfied (SC-007); the gate adds no query for jobs without `environment` and one indexed lookup per pickup for jobs with one

**Constraints**: Fail closed everywhere (unknown environment, unreachable gate, audit write failure, feature off). No behaviour change with the switch off (SC-011). Secret values and gate credentials never leave the server except to the released job and the gate request respectively.

**Scale/Scope**: 9 user stories, 42 functional requirements, two delivery phases (see below); roughly 8 models, 1 migration, 20 API routes, 3 settings pages, 2 Actions pages, 1 run-view panel, 24 audit actions, 1 cron task, 1 queue

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles. The repository's own rules (`AGENTS.md` and the `docs/` guides) were used as the gates instead.

| Gate (source) | Status | How the plan meets it |
|---------------|--------|-----------------------|
| Verify before claiming (`AGENTS.md`) | Pass | Every code fact in research.md was read from this checkout; prior art was read from the linked GitHub and GitLab pages |
| Check prior art in GitHub and GitLab (`AGENTS.md`) | Pass | research.md D3, D6, D8, D12, D16 |
| Package layout and dependency direction (`docs/guidelines-backend.md`) | Pass | models in `models/actions`, logic in `services/actions`, handlers in `routers`; `models/secret` already imports `models/actions` |
| API modelled on GitHub, structs in `modules/structs`, swagger regenerated | Pass | contracts/rest-api.md; deviations listed in D16 |
| Transactions and conditional updates for read-then-write | Pass | every transition out of `waiting` is a conditional `UPDATE` inside `db.WithTx` (data-model.md) |
| Avoid migrations unless needed (`docs/development.md`) | Pass, justified | New persistent entities need tables; existing tables get only one additive column |
| New config option documented in `app.example.ini` | Pass | contracts/workflow-and-config.md; the docs-repository companion change is noted for the PR |
| No code for theoretical edge cases; ask humans when it matters | Pass with open items | Decisions that matter and could not be asked are listed in research.md "Open decisions for humans" |
| Fewest, fastest tests; unit tests where logic is isolated | Pass | Gate, eligibility, policy and re-run rules are pure functions over models and unit tested; one integration test file with subtests per story; one e2e test |
| Only `locale_en-US.json` edited; `tw-*` utilities; `make fmt`/lint | Pass | Applies to implementation; listed in quickstart.md |

Post-design re-check: no new violations. The design adds no dependency, no new package layer and no new job status.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── external-gate.md
│   ├── audit-events.md
│   ├── workflow-and-config.md
│   └── web-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/actions.go                  # Environments switch, startup check against [audit]
├── actions/jobparser/model.go          # Job.RawEnvironment
└── structs/                            # API request and response types

models/
├── actions/
│   ├── environment.go                  # Environment, reviewers, branch policies
│   ├── environment_secret.go           # environment secrets and variables
│   ├── deployment.go                   # Deployment, reviews, gate requests, state transitions
│   ├── run_job.go                      # DeploymentID
│   └── task.go                         # claimJobForRunner backstop
├── secret/secret.go                    # GetSecretsOfTask adds released environment secrets
└── audit/action.go                     # actions:environment:* actions

modelmigration/
├── v29/v370.go                         # new tables, action_run_job.deployment_id
└── migrations.go

services/
├── actions/
│   ├── environment.go                  # create, update, delete, rules, secrets, variables
│   ├── environment_gate.go             # evaluateEnvironmentGate: resolve name, policy, hold or release
│   ├── deployment.go                   # review, bulk review, break-glass, expiry, completion
│   ├── deployment_gate.go              # external gate queue worker and callback handling
│   ├── run.go, approve.go, job_emitter.go, rerun.go   # call the gate before Waiting
│   ├── cancel.go, cleanup.go           # cancel and delete deployments with their run
│   └── task.go                         # environment variables in the runner payload
├── audit/event.go                      # RecordRequired
├── notify/, mailer/                    # DeploymentAwaitingApproval, DeploymentBreakGlass
├── cron/tasks_actions.go               # actions_deployments task
├── convert/                            # model to API struct conversion
└── repository/, org/                   # delete environments with their owner

routers/
├── api/v1/
│   ├── api.go                          # routes, job-token refusal
│   ├── repo/environment.go             # environments, rules, secrets, variables
│   ├── repo/deployment.go              # pending, review, history, break-glass
│   ├── org/environment.go              # organisation environments
│   ├── misc/deployment_gate.go         # gate callback
│   └── swagger/
└── web/
    ├── web.go
    ├── shared/actions/environments.go  # settings handlers shared by repo and org
    ├── repo/setting/, org/setting/     # thin wrappers
    └── repo/actions/                   # environment pages, review and break-glass posts, view.go payload

templates/
├── shared/actions/environment_list.tmpl, environment_edit.tmpl
├── repo/settings/, org/settings/       # navigation entries
├── repo/actions/environments.tmpl, environment.tmpl
└── mail/                               # two mails

web_src/js/components/
├── ActionRunView.ts                    # deployments in the view state
└── ActionRunDeployment.vue             # deployment panel

options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/actions_environment_test.go
├── integration/api_actions_environment_test.go
└── e2e/actions-environment.test.ts
```

**Structure Decision**: The feature extends the existing Actions code in place, following the repository's layering (`models/actions` → `services/actions` → `routers/api/v1` and `routers/web`). New behaviour goes into new files; existing files change only where a job can start, where a task's secrets and variables are assembled, and where runs are cancelled or deleted.

## Delivery phases

The spec's two releases map to two independently shippable increments. Both are behind the same switch.

| Phase | User stories | Content |
|-------|--------------|---------|
| 1 | 1 to 5, basic 6 | Schema (all tables, so phase 2 needs no migration), workflow field, repository environments with secrets and variables, the gate with reviewers, timer and branch policy, re-run rule, audit family and required recording, settings pages, run-page panel, environment page with bulk approval, reviewer mail, management and review API, cron task |
| 2 | rest of 6, 7 to 9 | External gate (queue, callback, credential), organisation environments (settings, API, resolution fallback), deployment history API, break-glass with its mail |

Order inside phase 1: switch and schema → workflow field and secret isolation (story 1) → gate and reviewers (story 2) with required audit recording (story 3) → timer and branch policy (story 4) → re-run (story 5) → API (story 6).

## Security-relevant design points

These are the places where a mistake would defeat the feature; each has a dedicated test in the plan.

| Risk | Control | Requirement |
|------|---------|-------------|
| A job reads another environment's secret | Separate tables; secrets added only from the job's own `released` deployment | FR-006, SC-001 |
| A held job reaches a runner | Pickup backstop in `claimJobForRunner` | FR-007 |
| Self-approval through trigger or re-run | Trigger users of the run and all its attempts are excluded, at decision and at release | FR-016, SC-004 |
| Approval by a job token with `actions: write` | Explicit refusal of the `gitea-actions` user on all state-changing routes | FR-040 |
| Approving `staging` releases `production` | Reviews belong to one deployment, which is one run attempt and one environment | FR-019 |
| Re-run as a bypass | Carry-over only for a failed, never-succeeded deployment, same rules version, within 24 hours | FR-027 |
| Gate decision by guessing an ID | 256-bit single-use credential, stored hashed, consumed by conditional update | FR-031, SC-010 |
| Gate URL used to reach internal hosts | Webhook egress policy at save and at call | FR-030 |
| Unrecorded release | Audit entry in the same transaction; startup refuses the switch without the audit log | FR-036, SC-002 |
| Fork pull request reaches an environment | No deployment for untrusted runs; the job fails | FR-009 |
| Workflow edits weaken the gate | Rules live only on the environment; the workflow supplies a name | FR-005 |
| Organisation and repository rules mixed | First match by name wins, nothing merged | FR-012 |

## Open decisions

Six decisions were made without a human and are listed in [research.md](research.md#open-decisions-for-humans). The two with the widest effect: Gitea will not start with environments enabled and the audit log disabled, and the default 30-day audit retention is shorter than the quarterly review the spec describes.

## Complexity Tracking

No constitution violations to justify.

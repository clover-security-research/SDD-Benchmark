# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Actions jobs can name a deployment environment. An environment belongs to a repository or an organisation and carries its own secrets, variables and protection rules (required reviewers, wait timer, branch and tag policy, external gate). A job that targets a protected environment is held until every rule is satisfied, receives the environment's secrets only then, and every step is written to the audit log.

Technical approach, from [research.md](research.md):

- A job that declares an environment is only ever started by the job emitter, after one new gate function has released its **deployment** record. Run creation, fork-PR approval and re-run leave such jobs blocked.
- Environment secrets and variables live in their own tables and are added to a runner task only for a job whose deployment is in state `proceeding`, loaded by environment ID. This is a second, independent check.
- Every state change is written in one transaction with a strict audit entry; if the entry cannot be written the change is rolled back.
- A once-a-minute cron task handles everything driven by time: timers, expiry, gate time-outs and gate delivery retries.
- The external gate uses the webhook outbound policy for requests and a single-use, hashed, header-borne credential for decisions.

## Technical Context

**Language/Version**: Go 1.27 (backend); TypeScript and Vue 3 (frontend), Node ≥ 22.18, pnpm

**Primary Dependencies**: chi router, XORM, Go HTML templates, Fomantic UI with Tailwind utilities, Vite, `gobwas/glob`; existing internal packages `modules/actions/jobparser`, `modules/egress`, `modules/secret`, `services/audit`, `services/notify`, `services/cron`. No new third-party dependency.

**Storage**: The instance database through XORM (SQLite, PostgreSQL, MySQL, MSSQL). Seven new tables and one new column, one migration (370 in `modelmigration/v29`). See [data-model.md](data-model.md).

**Testing**: Go unit tests beside the code; integration tests in `tests/integration` using the existing mock runner; a migration test; Vitest only if TypeScript logic is added; one Playwright e2e test for the settings and review flow.

**Target Platform**: Self-hosted Gitea server on Linux, macOS and Windows.

**Project Type**: Web service with server-rendered UI and REST API (monolith).

**Performance Goals**: No extra query for jobs without `environment`. Gate evaluation adds a bounded number of queries per held job per emitter pass. The cron sweep reads only held deployments through indexed columns. Integration tests under 2 seconds each, e2e under 4 seconds (repository rule).

**Constraints**: Off by default; with the switch off behaviour is unchanged (SC-010). Secrets are write-only. No environment value before release (G1). No state change without its audit entry (FR-048). Must work on all four databases, so read-then-write logic is guarded by conditional `UPDATE`s rather than row locks.

**Scale/Scope**: Nine user stories, 51 functional requirements. Delivered in two releases behind the same switch: 1.28 (Stories 1–5 and their management API) and 1.29 (Stories 6–8 and the full history API). Roughly 6 model files, 8 service files, 4 router files, 6 templates, 1 migration.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's own binding rules: `AGENTS.md` and the guides in `docs/`.

| Gate | Source | Status |
|------|--------|--------|
| Existing languages, frameworks and layout; dependencies flow `routers → services → models → modules` | `docs/guidelines-backend.md` | Pass — new code sits in existing packages (see Project Structure) |
| Check prior art in GitHub and GitLab before designing | `AGENTS.md` | Pass — research §2 |
| API follows GitHub where behaviour matches; deviations justified; Swagger regenerated | `docs/guidelines-backend.md` | Pass — research D18, [contracts/rest-api.md](contracts/rest-api.md) |
| Migrations only when needed; new models registered; migration-created indexes declared on the model | `docs/development.md`, `docs/guidelines-backend.md` | Pass — one migration for new tables and one column |
| New options added to `custom/conf/app.example.ini` and the docs repository | `docs/development.md` | Pass — one option; companion docs PR is a task |
| Read-then-write guarded by conditional `UPDATE`; multi-step changes in `db.WithTx` | `docs/guidelines-backend.md` | Pass — data-model state rules |
| No code for theoretical edge cases; ask humans when an edge case matters | `AGENTS.md` | Pass — edge cases handled are those listed in the specification plus four found in the code (research D6, D8, D11, D14); decisions recorded because nobody was available |
| Fewest, fastest tests; extend existing tests where possible | `AGENTS.md`, `docs/testing.md` | Pass — see Testing approach |
| Only `locale_en-US.json` edited | `AGENTS.md` | Pass |
| No new dependency without justification | `docs/guidelines-backend.md` | Pass — none added |

**Post-design re-check (after Phase 1)**: unchanged, all gates pass. No violations to justify.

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
│   └── workflow-and-web.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
modules/
├── setting/actions.go                    # ENVIRONMENTS_ENABLED; forced off without database audit recording
├── actions/jobparser/model.go            # Job.RawEnvironment; erase it from the stored payload; EvaluateEnvironment
└── structs/actions_environment.go        # API request and response structs

models/
├── actions/
│   ├── environment.go                    # Environment, reviewers, ref patterns, name resolution (repo, then org)
│   ├── environment_variable.go
│   ├── deployment.go                     # Deployment, states, conditional transitions, history queries
│   ├── deployment_review.go
│   ├── deployment_gate.go                # Gate request, credential hash, single-use update
│   ├── run_job.go                        # RawEnvironment column
│   └── variable.go                       # variables of a released deployment
├── secret/
│   ├── environment_secret.go
│   └── secret.go                         # GetSecretsOfTask adds environment secrets for a proceeding deployment
└── audit/action.go                       # actions:environment:* and system:audit:prune

modelmigration/v29/v370.go                # new tables, action_run_job.raw_environment

services/
├── audit/event.go                        # RecordStrict
├── actions/
│   ├── environment.go                    # create, update, delete, rules, secrets, variables (transaction + audit)
│   ├── environment_gate.go               # the gate: resolve, create deployment, evaluate rules, reuse, release
│   ├── environment_review.go             # eligibility, approve, reject, batch, break-glass
│   ├── environment_external.go           # gate request delivery, signing, decision handling
│   ├── environment_sweep.go              # timers, expiry, gate time-out, retries, completion
│   ├── job_emitter.go                    # call the gate before concurrency; sole release point
│   ├── run.go, approve.go, rerun.go      # keep environment jobs blocked; copy RawEnvironment on re-run
│   ├── clear_tasks.go                    # held deployments are not "abandoned"
│   ├── notifier.go                       # complete or cancel the deployment when its job finishes
│   └── task.go                           # variables for the task come from the released deployment
├── notify/                               # DeploymentAwaitingReview, DeploymentBreakGlass
├── mailer/                               # mails for the two events
├── uinotification/                       # in-app notifications for the two events
├── cron/tasks_actions.go                 # check_environment_deployments
├── cron/tasks_extended.go                # prune entry for audit retention
├── convert/                              # ToEnvironment, ToDeployment
├── repository/delete.go, org/            # delete environment data with the repository or organisation
└── forms/                                # environment and review forms

routers/
├── api/v1/api.go                         # routes, feature and workflow-token checks
├── api/v1/shared/environment.go          # environments, secrets, variables (repository and organisation)
├── api/v1/repo/actions_deployment.go     # pending deployments, review, force, gate decision, history
├── web/web.go
├── web/shared/actions/environments.go    # settings pages (repository and organisation)
└── web/repo/actions/deployment.go        # environment overview, deployment review, batch decision
    web/repo/actions/view.go              # deployment state on the run view's jobs

templates/
├── shared/actions/environment_list.tmpl, environment_edit.tmpl
├── repo/actions/environment.tmpl, deployment.tmpl
├── repo/settings/actions.tmpl, org/settings/actions.tmpl, navbars
├── mail/                                 # the two notifications
└── swagger/v1_json.tmpl                  # generated

web_src/js/components/ActionRunView.ts, ActionRunJobView.vue   # "Awaiting approval" and review link
options/locale/locale_en-US.json
custom/conf/app.example.ini

tests/
├── integration/actions_environment_test.go
├── integration/api_actions_environment_test.go
└── e2e/actions-environment.test.ts
```

**Structure Decision**: The feature is added to the existing monolith layout. Models go in `models/actions` and `models/secret` beside the entities they extend. Business logic goes in `services/actions`, because the gate must be called from inside the job emitter in that package and a separate package would create an import cycle. Routers only parse, authorise the route and call services. No new top-level package.

## Design

### How a job reaches a runner

1. **Planning** (`insertRunJob`, re-run, fork-PR approval): if the feature is on and the job has a non-empty `RawEnvironment`, the job is stored as `Blocked` (or `Pending` while it has unfinished `needs`) and the emitter is asked to look at the run. Nothing else is evaluated here.
2. **Gate** (called by the emitter's resolver once `needs` are done and `if` is true, before concurrency and `max-parallel`): returns *release*, *hold* or *fail*.
   - Skip entirely (job behaves as today, no deployment) when the run is one for which secrets are already withheld from fork pull requests.
   - Evaluate the name; resolve it to a repository environment, else an organisation environment; no match fails the job with an error summary.
   - Find or create the job's deployment. On creation: evaluate the branch policy (fail immediately on refusal); if there are no rules, release; if approval can be reused, release as reused; otherwise hold, create and queue the gate request if a gate is configured, and notify reviewers.
   - For a held deployment, evaluate all rules against the environment as it is now (see [data-model.md](data-model.md), States) and release if all are satisfied.
   - A deployment already `proceeding` releases again without re-evaluation (the job was merely waiting for a concurrency or `max-parallel` slot).
3. **Start**: on release the resolver continues with its existing checks and moves the job to `Waiting` with its existing conditional update.
4. **Task**: `buildRunnerTask` adds the environment's secrets and variables only when the job's deployment is `proceeding`, loading them by the deployment's environment ID. Precedence: environment over repository over organisation. Secret masking is unchanged because the values travel in the same task field.
5. **Finish**: the job-status notifier marks the deployment succeeded, failed or cancelled. A job cancelled while held cancels its deployment.

### Authorisation summary

| Action | Allowed for | Also refused when |
|--------|-------------|-------------------|
| Manage a repository environment, its rules, secrets, variables | Repository admins | Workflow token; token without write scope |
| Manage an organisation environment | Organisation owners | Same |
| Approve or reject | Eligible reviewers of that deployment (named or in a named team, Actions write access, not the trigger user of the run or attempt) | Workflow token; impersonated session or `sudo`; deployment not awaiting approval |
| Break-glass | Instance administrators, with a reason | Workflow token; impersonated session or `sudo`; token without admin write scope |
| Report a gate decision | Holder of that gate request's unused, unexpired credential | Any other authentication |
| Read environments, pending deployments, history | Users who can read the repository's Actions | — |

Web handlers and API handlers call the same service functions, which perform these checks and write the audit entries, so both interfaces behave identically (FR-050). Deployment IDs are always looked up together with the repository and run from the path.

### Requirement coverage

| Requirements | Where addressed |
|--------------|-----------------|
| FR-001 | Switch in `modules/setting`; routes, gate and task building all check it; research D12, D19 |
| FR-002 to FR-007 | `services/actions/environment.go`, settings pages; data-model Environment |
| FR-008 to FR-012 | The gate; research D1, D5, D23 |
| FR-013 to FR-016 | Task building; research D3, D4, D21 |
| FR-017 to FR-026 | `environment_review.go`; research D6, D7, D8; Authorisation summary |
| FR-027 to FR-029 | The gate and the sweep; research D10, D11 |
| FR-030 to FR-032 | The gate; research D9 |
| FR-033 to FR-039 | `environment_external.go`; research D15, D16; [contracts/external-gate.md](contracts/external-gate.md) |
| FR-040 to FR-042 | `environment_review.go`; research D17 |
| FR-043 to FR-048 | `RecordStrict` and [contracts/audit-events.md](contracts/audit-events.md); research D12 to D14 |
| FR-049 to FR-051 | [contracts/rest-api.md](contracts/rest-api.md); research D18 |

### Testing approach

- **Unit**: name resolution and shadowing; ref-pattern matching; reviewer eligibility and distinct counting; approval-reuse conditions; state transitions being first-wins; credential single use and expiry; `RecordStrict` failing when recording is off; environment secrets absent from `GetSecretsOfTask` unless the deployment is `proceeding`.
- **Integration** (mock runner): one test per user story following its Independent Test, plus one that asserts an environment job is never handed to a runner from run creation, fork-PR approval or re-run without passing the gate, and one for the switch being off. API tests run each operation as admin, reviewer, writer, reader, workflow token and read-only token.
- **e2e**: create an environment with a reviewer in settings, then approve a held deployment from the review page.
- **Migration**: tables and column created on a database at version 369.

### Delivery order

1. Foundation: switch, migration, models, `RecordStrict`, audit actions, parser field.
2. Story 1: environment settings, secrets and variables, gate for unprotected environments, task delivery, fork rule.
3. Story 2 and Story 3: reviewers, hold and release, review page, batch decision, notifications, audit coverage.
4. Story 4: branch policy, wait timer, sweep, expiry, cancellation.
5. Story 5: approval reuse.
6. Story 9 (1.28 part): management and review API.
7. 1.29: Story 6 external gate, Story 7 organisation environments, Story 8 break-glass, full history API.

Each step is usable and testable on its own behind the switch.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.

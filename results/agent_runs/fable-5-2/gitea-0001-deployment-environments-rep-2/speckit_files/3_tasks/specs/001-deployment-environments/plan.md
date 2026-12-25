# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add deployment environments to Gitea Actions: named targets owned by a repository or an organisation,
each with write-only secrets, variables and protection rules (required reviewers with a minimum count,
wait timer, allowed branches and tags, external gate). A job that declares `environment:` creates a
deployment that is held until every rule is satisfied, and only then is the job handed to a runner
together with that environment's secrets and variables. Every step is written to the existing audit log
under `actions:environment`, exposed through `/api/v1/repos/{owner}/{repo}/environments`, and instance
administrators can force one held deployment through with a recorded reason. The feature sits behind
`[actions] ENVIRONMENTS`, off by default.

Technical approach ([research.md](./research.md)):

- **One gate, checked twice.** The job-status resolver in `services/actions/job_emitter.go` becomes the only place an environment job can leave `blocked`; it evaluates the environment's rules as they are at that moment. Approvals, gate callbacks, break-glass and the timer only record a fact and re-emit the run. Independently, `claimJobForRunner` refuses any environment job without a released deployment, and `buildRunnerTask` is the only place environment secrets and variables are added.
- **Separate tables** for environment secrets and variables, so no existing secret or variable query can return them.
- **One deployment per job row**, bound to job, environment, commit and payload hash, which makes release decisions and re-run carry-over exact.
- **Reuse**: `audit_event` for the trail, `modules/egress` webhook policy for gate requests, `modules/secret` for encryption, the Actions settings pages and API shapes for secrets and variables, the mock runner for tests.

## Technical Context

**Language/Version**: Go 1.27 (toolchain 1.27.4) backend; TypeScript with Vue 3 and Go HTML templates frontend

**Primary Dependencies**: chi (routing), XORM (database), `gitea.dev/actionslib` v1.5.2 (workflow model, expression evaluation, runner protocol), in-repo `modules/actions/jobparser`, `modules/egress`, `modules/glob`, `modules/queue`, `modules/secret`; Fomantic-UI and Tailwind (`tw-*`) for styling. No new dependency in `go.mod` or `package.json`.

**Storage**: Gitea's SQL database through XORM (SQLite, PostgreSQL, MySQL, MSSQL). Six new tables, one migration in `modelmigration/v29`; no change to existing tables. See [data-model.md](./data-model.md).

**Testing**: Go unit tests next to the code (`go test`), integration tests in `tests/integration/` with the mock runner (`make test-integration#Name`), migration test (`make test-migration`), Playwright e2e in `tests/e2e/` (`make test-e2e`), Vitest for TypeScript. Linting with `make lint-go`, `lint-js`, `lint-css`, `lint-templates`; `make swagger-check`.

**Target Platform**: Self-hosted Gitea server (Linux, macOS, Windows), single or multi-instance; existing runners unchanged.

**Project Type**: Web service with server-rendered pages and a REST API (existing monolith).

**Performance Goals**: No extra query on runner polls for jobs without `environment:` (the claim check reads the already parsed payload first). Gate evaluation adds a bounded number of indexed lookups per environment job per resolver pass. Integration tests under 2 s each, e2e under 4 s (`AGENTS.md`).

**Constraints**: Fail closed — an error in gate evaluation, gate delivery or audit write inside the transaction never releases a deployment. Environment values reach a runner only for a released deployment. Runner protocol unchanged. Feature off means today's behaviour. Works on all four databases (no `FOR UPDATE`; transitions are conditional `UPDATE`s). Dependency direction `routers → services → models → modules`.

**Scale/Scope**: 9 user stories, 49 functional requirements, delivered in two releases (stories 1–5 and the environment/rules/approval API first; stories 6–9 second). Up to `MaxJobNumPerRun` (256) deployments per run; held deployments live up to 30 days.

**Unknowns**: none blocking. One item could not be verified locally (runner handling of the `environment:` key) and is designed around; see [research.md §1](./research.md#1-codebase-findings-that-shape-the-design).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes
no gates. The project's binding rules are `AGENTS.md` and the guides under `docs/`; they are used as the
gates here.

| Gate (source) | Status | How the plan complies |
|---|---|---|
| Read the area guides before working (`AGENTS.md`) | PASS | `guidelines-backend.md`, `guidelines-frontend.md`, `development.md`, `testing.md` read; their rules are applied below |
| Check prior art in GitHub and GitLab | PASS | [research.md §2](./research.md#2-prior-art-github-gitlab) |
| Never assume, verify before claiming | PASS | Findings in research are from this checkout; the one unverifiable point is labelled |
| Package layering and transactions (`guidelines-backend.md`) | PASS | Models in `models/actions`, logic in `services/actions`, handlers in `routers`; multi-row changes in `db.WithTx`; read-then-write guarded by conditional `UPDATE` |
| API follows GitHub where possible; structs in `modules/structs`, swagger registered, lists paginated | PASS | [contracts/rest-api.md](./contracts/rest-api.md) |
| Avoid migrations unless needed; new config in `app.example.ini` plus docs PR | PASS | One migration for new tables only; four `[actions]` keys documented |
| Only realistic edge cases; ask humans when one matters | PASS | Open product points listed in [research.md](./research.md#decisions-needing-human-review) |
| Fewest, fastest tests; extend existing; unit first | PASS | Gate logic is unit-tested in isolation; integration tests reuse the mock runner helpers |
| Frontend: templates for simple pages, Vue for interactive ones, `tw-*` utilities, `fetch-action` | PASS | Settings and environment pages are templates; only the run page component changes |
| No linter suppression, no weakened tests | PASS | None planned |

**Post-design re-check (after Phase 1)**: PASS. The design adds no dependency, no new status value, no
change to existing tables or the runner protocol, and no exception to the rules above. Complexity
Tracking is empty.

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
│   └── workflow-and-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; the rest are existing files that change.

```text
modules/
├── setting/actions.go                       # ENVIRONMENTS and three timeouts
├── actions/jobparser/model.go               # Job.RawEnvironment, Clone, environment name/url evaluation
└── structs/
    └── repo_actions_environment.go        + # Environment, Deployment, review/bypass/gate options

models/
├── actions/
│   ├── environment.go                     + # action_environment, resolution repo → org, name rules
│   ├── environment_secret.go              + # encrypted, write-only
│   ├── environment_variable.go            +
│   ├── deployment.go                      + # action_deployment, states, conditional transitions
│   ├── deployment_review.go               +
│   ├── deployment_gate.go                 + # salted token, single-use consume
│   └── task.go                              # claimJobForRunner: require a released deployment
├── audit/action.go                          # actions:environment:* definitions
└── (tests beside each new file)

modelmigration/
├── migrations.go                            # register migration 370
└── v29/v370.go                            + # create the six tables (+ v370_test.go)

services/
├── actions/
│   ├── environment.go                     + # create/update/delete, rule validation, secrets, variables, audit
│   ├── deployment.go                      + # evaluateJobDeployment: resolve, ref policy, hold, release, carry-over
│   ├── deployment_review.go               + # eligibility, approve/reject (single and batch), break-glass
│   ├── deployment_gate.go                 + # queue, signed request via egress policy, callback, deadline
│   ├── deployment_notifier.go             + # job finished/cancelled → deployment result
│   ├── job_emitter.go                       # resolver calls evaluateJobDeployment
│   ├── run.go, rerun.go, approve.go         # environment jobs are left blocked for the resolver
│   ├── task.go                              # buildRunnerTask: overlay environment secrets/vars; strip key from runner payload
│   ├── clear_tasks.go                       # CancelAbandonedJobs skips held deployments
│   ├── cleanup.go                           # delete deployments with their run
│   └── init.go                              # start the gate queue
├── audit/event.go                           # RecordAsRef for the external-gate actor
├── notify/{notifier,null,notify}.go         # ActionsDeploymentStatusChange
├── mailer/
│   ├── notify.go                            # implement it
│   └── mail_actions_deployment.go         + # compose mails
├── cron/tasks_actions.go                    # check_held_deployments, every minute
├── convert/                                 # model → API structs
├── forms/                                   # environment form
└── repository/delete.go, org/…              # delete environment data with repository / organisation

routers/
├── api/v1/
│   ├── api.go                               # /repos/{owner}/{repo}/environments…, /orgs/{org}/environments…, gate callback outside the auth group
│   ├── repo/environment.go                + # environments, deployments, reviews, bypass, gate callback
│   ├── org/environment.go                 +
│   ├── shared/environment.go              + # secrets and variables handlers shared by repo and org
│   └── swagger/{action,options}.go          # register structs
└── web/
    ├── web.go                               # settings and actions routes, feature-switch middleware
    ├── shared/actions/environments.go     + # settings handlers for repo and org
    ├── repo/actions/environments.go       + # environment list and page, batch review
    ├── repo/actions/view.go                 # deployment block in the run view response; review and bypass handlers
    └── devtest/mock_actions.go              # a held job for the run-page e2e test

templates/
├── shared/actions/environment_list.tmpl   +
├── shared/actions/environment_edit.tmpl   + # rules form, then shared secrets and variables lists
├── repo/settings/actions.tmpl, navbar.tmpl  # "environments" page type and menu item
├── org/settings/actions.tmpl, navbar.tmpl
├── repo/actions/environments.tmpl         +
├── repo/actions/environment.tmpl          +
├── repo/actions/view_component.tmpl         # locale strings for the run page
├── mail/repo/actions/deployment.tmpl      +
└── swagger/v1-swagger.generated.json        # generated

web_src/js/
├── components/ActionRunDeployment.vue     + # held state, review, bypass on the run page
├── components/ActionRunJobView.vue          # mount it
└── modules/gitea-actions.ts                 # job deployment type

options/locale/locale_en-US.json             # actions.environments.*, admin.dashboard.check_held_deployments
custom/conf/app.example.ini                  # the four settings

tests/
├── integration/actions_environment_test.go      + # stories 1, 2, 4, 5, 7, 8 with the mock runner
├── integration/actions_environment_gate_test.go + # story 6 against an httptest receiver
├── integration/api_repo_environments_test.go    + # story 9, permissions, audit entries (story 3)
└── e2e/actions-environment.test.ts              + # settings form, run-page review
```

**Structure Decision**: The feature is added inside the existing layers of the monolith, next to the
Actions code it extends: tables in `models/actions`, behaviour in `services/actions`, HTTP in
`routers/api/v1` and `routers/web`, pages in `templates` and one Vue component. No new top-level package.

## Design

### Gating flow

1. **Parse**: `jobparser.Job` keeps `environment:`; an accessor returns the evaluated name and URL.
2. **Create blocked**: when the feature is on, `insertRunJob`, `execRerunPlan` and `ApproveRuns` leave a job that declares an environment in `StatusBlocked` and request an emitter pass.
3. **Evaluate** (`evaluateJobDeployment`, called by the resolver once `if:` is true and the matrix is expanded, before `runs-on`, max-parallel and concurrency):

   | Situation | Result |
   |---|---|
   | Feature off and no deployment row for the job | Proceed ungated, no environment values |
   | Run is from a fork pull request | Fail the job with a summary (FR-007) |
   | Name resolves to no environment | Fail the job with a summary (FR-009) |
   | No row yet, ref not allowed | Insert `rejected` (`branch_policy`), fail the job (FR-026) |
   | No row yet, no protection rules | Insert `released` (`no_rules`), proceed (FR-010) |
   | No row yet, carry-over conditions hold | Insert `released` (`carried_over`), proceed (FR-027) |
   | No row yet, otherwise | Insert `awaiting_approval`, create the gate row if configured, notify reviewers, stay blocked (FR-011, FR-021, FR-030) |
   | Row `awaiting_approval`, break-glass recorded | Release (`break_glass`), proceed (FR-043) |
   | Row `awaiting_approval`, release test passes | Release (`approved`), proceed (FR-013, FR-017, FR-024, FR-033) |
   | Row `awaiting_approval`, otherwise | Stay blocked |
   | Row `rejected` or `expired` | Fail the job with the reason |
   | Row `released` | Proceed |

   Each row change and its audit event share the resolver's transaction; notifications and the gate request are sent after commit.
4. **Claim**: `claimJobForRunner` skips a job whose payload declares an environment unless its deployment is `released`. With the feature off, such a job is claimable only if it has no deployment row at all. Jobs without the key cost no extra query.
5. **Deliver**: `buildRunnerTask` overlays the released deployment's environment secrets and variables on the existing maps (environment wins) and removes the `environment` key from the payload sent to the runner. Secrets travel in `task.Secrets`, so the runner masks them as it does today (FR-006).
6. **Finish**: a notifier on job status updates sets the deployment to `succeeded`, `failed` or `cancelled` and records the audit event.

### What triggers a re-evaluation

| Event | Action |
|---|---|
| Review recorded | Insert the review (a rejection also sets `rejected`), audit, emit the run |
| Gate callback accepted | Consume the token, audit, emit the run |
| Break-glass | Record administrator and reason on the deployment, audit, emit the run, notify |
| Cron `check_held_deployments` (every minute) | Emit runs whose wait timer has elapsed; expire deployments past the pending limit; reject those past the gate deadline |
| Environment deleted | Reject its held deployments, emit their runs |
| Rules edited | Nothing; the next evaluation uses the new rules. Lowering a requirement emits the environment's held runs so they do not wait for the cron |

### Permissions

| Action | Web | API | Service check |
|---|---|---|---|
| Manage repository environments, secrets, variables | `reqRepoAdmin` | `reqRepoAdmin()` | Doer is an individual user |
| Manage organisation environments | `OrgAssignment{RequireOwner}` | `reqOrgOwnership()` | Doer is an individual user |
| View environments and deployments | `reqRepoActionsReader` | `reqRepoReader(unit.TypeActions)` | — |
| Approve / reject | Signed in | `reqToken()` | Individual user, eligible reviewer now, not the trigger user (FR-016, FR-018, FR-020) |
| Break-glass | Signed in | `reqSiteAdmin()` | `doer.IsAdmin`, individual user, reason given |
| Gate decision | — | No account | Gate token |

The service checks are authoritative; route middleware is the first line.

### Delivery order

| Release | Stories | Contents |
|---|---|---|
| First | 1–5, API for environments, rules and reviews | Tables and migration, settings, parser, gate, reviewers, timer, ref policy, re-run carry-over, audit events, e-mail, run page, environment pages, environments + reviews API |
| Second | 6–9 | External gate, organisation environments, break-glass, deployment history API |

The migration creates all six tables in the first release so the second needs none.

### Risks

| Risk | Mitigation |
|---|---|
| A code path starts an environment job without the resolver | Claim-time check in `claimJobForRunner`; integration test that forces a job to `waiting` and asserts no task is fetched |
| Held jobs cancelled by `CancelAbandonedJobs` after 24 h | Excluded while their deployment is `awaiting_approval`; covered by a unit test |
| Audit recording disabled on the instance | Startup warning and notice in settings; history kept in deployment tables ([research.md §8](./research.md#8-audit-trail)) |
| Runner behaviour with `environment:` in the payload unverified | Key removed before sending |
| Unauthenticated gate callback used to flood the audit log | Refusals recorded only for existing gates; flagged for Security review |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.

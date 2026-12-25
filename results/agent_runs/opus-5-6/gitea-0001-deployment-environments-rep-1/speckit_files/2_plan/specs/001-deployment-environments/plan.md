# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Jobs can declare an `environment`. Its secrets and variables reach only that job, and only after the environment's protection rules are satisfied. Every step is recorded in a tamper-evident part of the audit log.

Technical approach:

- **One gate.** A job with an environment never starts at insertion. It always goes through the job emitter's resolver (`services/actions/job_emitter.go`), which creates a *deployment* and then releases, holds or fails it.
- **Held is a real job status.** A new `StatusAwaitingApproval` keeps held jobs away from runners, the abandoned-job cleanup and concurrency holders without special cases.
- **The deployment row is the lock.** Every decision, release, expiry and cancellation is a conditional update on that row, so exactly one outcome wins.
- **Separate tables for environment secrets and variables**, so existing queries cannot return them by accident.
- **Audit in the same transaction.** Decisions, releases and environment changes write their audit entry strictly. Entries of the `actions:environment` family form an HMAC chain.

Reasons and alternatives are in [research.md](./research.md). References such as (R3) point there.

## Technical Context

**Language/Version**: Go 1.27, TypeScript, Vue 3, Go HTML templates

**Primary Dependencies**: existing only: XORM, chi, `gitea.dev/actionslib` v1.5.2 (expression evaluation), Fomantic-UI CSS, Tailwind (`tw-`). No new dependency.

**Storage**: SQLite, PostgreSQL, MySQL and MSSQL through XORM. New tables and columns through `modelmigration/v29` (next free ID is 370).

**Testing**: `go test` unit tests, integration tests in `tests/integration`, Vitest, Playwright e2e, `make test-migration`

**Target Platform**: Gitea server, single instance or cluster (shared database and queue)

**Project Type**: web application, server-rendered with Vue parts

**Performance Goals**: 95% of deployments start processing within 1 minute of their last rule being satisfied (SC-006). No extra query for jobs that declare no environment, except where the job row is already being reloaded.

**Constraints**: off by default. Fails closed: when rules or audit cannot be evaluated, nothing is released. Runner protocol unchanged. No network or git calls inside database transactions.

**Scale/Scope**: up to 256 jobs per run, tens of environments per repository, up to a few thousand held deployments per instance. About 8 pages or panels and about 20 API endpoints.

There are no open NEEDS CLARIFICATION items. Decisions that people should confirm are listed under [Points for human confirmation](#points-for-human-confirmation).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The project rules in `AGENTS.md` and `docs/guidelines-*.md` are used instead.

| Gate (source) | Before research | After design |
|---|---|---|
| Dependencies flow `cmd → routers → services → models → modules` | Pass | Pass. Models change deployment state; services write audit entries (R9). |
| Check prior art in GitHub and GitLab | Pass | Pass (R1) |
| GitHub-compatible API; Swagger; pagination and `X-Total-Count` | Pass | Pass, deviations listed in [contracts/api.md](./contracts/api.md) |
| Avoid migrations unless the alternative is a workaround | Pass | Pass. New persistent entities need tables. No existing index or column is changed. |
| Read-then-write guarded by conditional `UPDATE` or lock | Pass | Pass (R5, R8) |
| No code for theoretical edge cases | Pass | Pass. Handled cases come from the spec or from code paths found in research. |
| No new dependencies | Pass | Pass |
| Fewest, fastest tests; unit tests preferred | Pass | Pass, see [Test strategy](#test-strategy) |
| New config documented in `app.example.ini` and the docs repository | Pass | Pass, companion PR needed in `gitea.com/gitea/docs` |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md                # REST API
│   ├── audit-events.md       # event family, metadata, chain, CLI
│   ├── external-gate.md      # outgoing request and callback [1.29]
│   ├── web-ui.md             # pages, permissions, run view
│   └── workflow-and-config.md
└── tasks.md                  # created later by /speckit-tasks
```

### Source Code (repository root)

Files marked `+` are new; the others are changed.

```text
modules/
├── setting/actions.go, audit.go          # ENVIRONMENTS, ENVIRONMENT_RETENTION_DAYS
├── actions/jobparser/model.go            # Job.RawEnvironment (also in Clone), EvaluateEnvironment
└── structs/repo_environment.go +         # API types
models/
├── actions/
│   ├── environment.go +                  # Environment, rules, lookup
│   ├── environment_variable.go +
│   ├── deployment.go +                   # Deployment, state transitions, sync from job status
│   ├── deployment_decision.go +
│   ├── status.go, run_job.go             # new status, aggregation, new columns
│   ├── run.go                            # concurrency replacement, inherited initiators
│   └── task.go                           # refuse to claim an unreleased environment job
├── secret/environment_secret.go +        # EnvironmentSecret, load for a released task
├── secret/secret.go                      # merge environment secrets last
├── audit/action.go, audit_event.go       # new actions, chain columns, pruning exclusion
├── audit/chain.go +                      # append, verify, prune
└── activities/notification.go            # deployment notification source
modelmigration/v29/                       # v370 and following, plus tests
services/
├── actions/
│   ├── environment.go +                  # create, update, delete, secrets, variables
│   ├── deployment_gate.go +              # resolve name, create deployment, evaluate rules
│   ├── deployment_decision.go +          # approve, reject, batch
│   ├── deployment_reuse.go +             # re-run reuse
│   ├── deployment_sweep.go +             # timers, expiry, recovery, unrecorded entries
│   ├── deployment_review.go +            # review page data, comparison
│   ├── job_emitter.go, run.go, rerun.go, approve.go, cancel.go, cleanup.go
│   ├── task.go, workflow.go, commit_status.go, reusable_workflow.go, notifier_helper.go
│   └── deployment_external_gate.go +     # [1.29]
├── audit/strict.go +                     # RecordStrict
├── convert/environment.go +, convert.go, notification.go
├── cron/tasks_actions.go, tasks_extended.go
├── mailer/mail_deployment.go +
├── uinotification/notify.go
└── repository/delete.go, org/org.go
routers/
├── api/v1/repo/environment.go +, deployment.go +; api.go; shared/action.go; swagger/
├── web/repo/setting/environments.go +
├── web/repo/actions/environments.go +, view.go, actions.go
└── web/web.go
cmd/admin_audit.go +                      # gitea admin audit verify
templates/
├── repo/settings/environments.tmpl +, environment_edit.tmpl +, navbar.tmpl
├── repo/actions/environments.tmpl +, deployment.tmpl +, sidebar.tmpl
├── mail/repo/actions/deployment_review.tmpl +
└── user/notification/notification_div.tmpl
web_src/js/
├── components/RepoActionView.vue, ActionStatusIcon.vue, ActionRunView.ts
├── modules/gitea-actions.ts
└── features/repo-environments.ts +       # select-all and rule form toggles
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/actions_environment_test.go +, api_repo_environment_test.go +, actions_deployment_test.go +
tests/e2e/environments.test.ts +
```

**Structure Decision**: extend the existing Actions packages. A separate `services/environment` package would create an import cycle, because the emitter calls the gate and the gate calls the emitter.

## Design Overview

### Life of an environment job

1. **Insert.** `insertRunJob`, `insertCallerChildren` and `execRerunPlan` store the raw `environment` on the job. If it applies, the job is inserted as `Blocked` (or `Pending` with needs) and an emitter pass is requested after commit. `ApproveRuns` also leaves such jobs to the emitter. "Applies" means the feature is on, or the repository already has an environment (R4).
2. **Resolve.** Once needs are done, `if:` is true and the matrix is expanded, the gate evaluates the name with the same contexts as `concurrency`. No environment secret or variable is in those contexts.
3. **Create the deployment.** It is unique per job row. An empty name, an unknown environment, or the feature being off fails the job with a job summary message.
4. **Branch policy.** A mismatch fails the job at once, without notifying anyone.
5. **Evaluate the other rules.** All satisfied: release. Otherwise: hold. The hold stores the evaluated concurrency group, sets the job to `AwaitingApproval`, and notifies reviewers after commit.
6. **Release.** Triggered by a decision, the 30-second sweep, a gate result or break-glass. The transaction locks the deployment, re-evaluates every rule, writes the audit entry, marks it released and returns the job to `Blocked`. After commit the emitter applies max-parallel and concurrency as usual.
7. **Run.** `CreateTaskForRunner` refuses a job whose deployment is not released. The task payload adds environment secrets and variables last, unless the run is a fork pull request.
8. **Finish.** `UpdateRunJob` moves the deployment along with the job status in the same transaction.

State transitions are defined in [data-model.md](./data-model.md#deployment-states).

### Rules for the implementation

- Take locks in this order: deployment row, job row, audit chain head. Append to the chain as the last step before commit. The emitter collects its entries and appends them at the end of its pass (R8).
- Notifications, mail, gate calls and `EmitJobsIfReadyByRun` happen after commit. The sweep repairs anything lost in a crash.
- `modules/actions/jobparser.Job.Clone`, `cloneRunJobForAttempt` and `insertCallerChildren` list fields by hand. Each must carry the new environment field, and `cloneRunJobForAttempt` must not carry `DeploymentID`.
- `cancellableJobs` spares jobs with `if: always()`. Held jobs must still be cancelled there.
- Every `switch` on `Status` must handle the new value. `convert.ToWorkflowRunAction` and `ToActionsStatus` panic in development on unknown values.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-006 | `services/actions/environment.go`, settings pages, API |
| FR-007 to FR-013 | `deployment_gate.go`, `job_emitter.go`, `task.go`, `secret.go` (R2, R3, R4) |
| FR-014 to FR-023 | `deployment_decision.go`, `deployment_review.go`, environment page (R5, R6, R11) |
| FR-024 to FR-027 | `deployment_gate.go`, `deployment_sweep.go` (R7) |
| FR-028 to FR-030 | `deployment_reuse.go`, `rerun.go` (R10) |
| FR-031 to FR-036 [1.29] | `deployment_external_gate.go` (R12) |
| FR-037 to FR-043 | `services/audit/strict.go`, `models/audit/chain.go` (R8, R9) |
| FR-044 to FR-046 [1.29] | `deployment_decision.go` (R13) |
| FR-047 to FR-049 [1.29] | `environment.go` lookup by owner (R14) |
| FR-050 to FR-052 | `routers/api/v1/repo/environment.go`, `deployment.go` |
| FR-053, FR-042 | `modules/setting/actions.go`, `deployment_gate.go` (R4) |
| FR-054 | docs repository companion PR |

## Delivery Phases

Each phase is one or more reviewable PRs. The switch stays off by default throughout.

**First release [1.28]**

1. **Audit foundation**: strict recording, chain, separate retention, `gitea admin audit verify`. Useful on its own and required by everything else.
2. **Environments and isolation (story 1)**: tables, settings pages, management API, parsing, gate without holding, claim guard, secret and variable delivery, fork restriction. Until phase 3 lands, an environment with reviewer rules cannot be saved.
3. **Hold and approve (story 2)**: new status, decisions, notifications, review page, batch decisions, run view, decision API.
4. **History and audit completion (story 3)**: full event set, deployment history page, unrecorded-entry sweep, deletion behaviour.
5. **Timers and branch policy (story 4)**.
6. **Re-run reuse (story 5)**. Before this ships, every re-run needs new approval.

Expiry (FR-027) ships with phase 3, because it needs no timer. Phases 1 to 4 are the minimum release.

**Second release [1.29]**

7. **External gate (story 6)**
8. **Break-glass (story 7)**
9. **Organisation environments (story 8)**
10. **Full history API (story 9)**

## Test Strategy

- **Unit (most coverage)**: rule evaluation and eligibility tables, branch and tag matching, name evaluation, reuse conditions, state transitions, status aggregation, chain append, verify and prune including altered, removed, reordered and truncated entries.
- **Integration**: secret isolation per trigger type (push, tag, schedule, dispatch, fork `pull_request`, `pull_request_target`, reusable, scoped), approve and reject, concurrent decisions, cancel while held, re-run, run and environment deletion, permission matrix for web and API, feature off, audit write failure rolls the decision back. Reuse the mock runner from the existing `actions_*_test.go` files.
- **Race cases** run against PostgreSQL and MySQL in CI, because SQLite serialises writers.
- **e2e**: one test that creates an environment with a reviewer, and one that approves two selected deployments.
- **Migration**: one test for adding columns to a populated `action_run_job` and `audit_event`.

## Points for Human Confirmation

1. **Release numbers.** The spec says 1.28 and 1.29. In this checkout, `modelmigration/migrations.go` closes `28.0.0` at migration 355 and is collecting migrations for v29. New migrations therefore go to v29, so the first phase can only ship in the release after 28.0 unless maintainers backport schema changes. The labels [1.28] and [1.29] are kept here to mean "first" and "second" release.
2. **Fork pull requests** that name an environment still go through its rules and, if released, run without its credentials. Failing them outright would be stricter; the spec's wording ("its jobs still receive no environment secrets") suggests they run.
3. **Concurrency.** A held deployment does not occupy its concurrency group. A newer job or run in the same group that starts will cancel an older held one (R3).
4. **Audit rollback limit.** Someone with database write access who restores an earlier copy of both the entries and the chain head is detected only by comparing with a saved checkpoint (R8).
5. The seven deliberate PRD changes in the spec still need product and security confirmation.

## Complexity Tracking

No constitution or guideline violations to justify.

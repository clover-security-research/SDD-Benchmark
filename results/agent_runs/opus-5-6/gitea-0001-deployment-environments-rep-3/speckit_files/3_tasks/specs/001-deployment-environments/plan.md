# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

An Actions job can name an environment. The environment has its own secrets, variables and rules, and the job is held until the rules are satisfied.

- **One gate**: The job emitter sends every environment job through a single check before it can become available to runners. A held job gets the new status `awaiting_approval`.
- **A second check at the runner**: When a runner claims the job, Gitea checks again that the deployment was released. Secrets are only added after that.
- **Separate storage**: Environment secrets and variables have their own tables, so no existing query can return them.
- **Audit**: Environment entries join the existing audit log and are linked by a keyed hash chain, with anchors outside the database. A decision takes effect only if its entry is stored.

Delivery follows the specification: phase A is usable alone, phase B adds external gates, break-glass, organisation environments and the history API. Decisions and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27, TypeScript

**Primary Dependencies**: chi, XORM, `gitea.dev/actionslib` (expressions, runner protocol), Vue 3, Go templates, Tailwind. No new dependencies.

**Storage**: SQLite, MySQL, PostgreSQL and MSSQL through XORM. Audit anchors use the existing Actions log storage (local, MinIO or Azure).

**Testing**: `go test`, integration tests in `tests/integration`, Vitest, Playwright, migration tests

**Target Platform**: Gitea server on Linux, macOS and Windows, including several instances sharing one database

**Project Type**: Web application, one repository

**Performance Goals**: Reviewers notified, and released jobs available to runners, within 1 minute (SC-006). Ten deployments decided in one submission (SC-007).

**Constraints**:
- Existing workflows are unaffected while the feature is off (SC-010).
- Errors leave a deployment held or fail it, never release it (FR-019).
- No runner changes. Gitea removes `environment` from the payload.
- Locking must work on all four databases, so conditional updates instead of `ForUpdate`.

**Scale/Scope**: Up to 256 jobs per run and thousands of held deployments per instance. Appending audit entries is serialised across the instance, which is acceptable because each deployment writes only about five to eight.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The rules in `AGENTS.md` and `docs/` were used instead.

| Rule | Before research | After design |
|---|---|---|
| Check GitHub and GitLab first | Pass | Pass. Differences are listed in research R13 |
| Dependencies flow `routers → services → models → modules` | Pass | Pass. The claim check needs only models; audit writes and notifications stay in services |
| Avoid migrations unless needed | Pass | Pass. New tables and columns only, no conversion |
| Guard read-then-write with a conditional update | Pass | Pass. Research R7 |
| API follows GitHub, lists are paginated, fields optional on edit | Pass | Pass. Deviations are for security |
| No code for theoretical edge cases | Pass | Pass, with the additions justified below |
| Fewest, fastest tests | Pass | Pass. Rules are unit tested, integration tests cover the paths between components |
| Only `locale_en-US.json` is edited | Pass | Pass |

No unjustified violations.

## Design Overview

### How a job reaches a runner

1. `insertRunJob`, `ApproveRuns` and `execRerunPlan` leave an environment job `Blocked` and emit the run.
2. The resolver checks `needs`, `if:`, matrix and `runs-on`. It then hands the job to the gate instead of starting it.
3. After the resolver commits, the gate opens a transaction for that job. It resolves the name, creates the deployment, writes audit entries, and evaluates the rules in the order given in [data-model.md](data-model.md#evaluation-order).
4. The result is failure, `awaiting_approval`, or release. A released job goes back to `Blocked`, and the run is emitted again.
5. The resolver sees the released deployment and applies max-parallel and concurrency.
6. `claimJobForRunner` moves the deployment to `running`, or fails the job. `buildRunnerTask` adds the environment's values.
7. `UpdateRunJob` records the outcome on the deployment. The cron task writes the completion entry.

Decisions, timers, rule changes, environment deletion and gate callbacks all go through `evaluateDeployment`.

### Security properties and where they are enforced

| Property | Enforced in |
|---|---|
| Only released jobs get secrets | `claimJobForRunner`, `buildRunnerTask` |
| Fork runs never deploy | Gate, before anything is held |
| Requesters cannot approve | Decision and release, from the snapshot on the run |
| Job tokens cannot manage or decide | Middleware on every write route, and the decision service |
| Approval covers only what was shown | Decisions take deployment IDs only |
| No decision without an audit entry | Same transaction |
| Gate callbacks cannot be forged | Credential per deployment, looked up by hash |

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── web-ui.md
│   ├── workflow-and-config.md
│   └── external-gate.md        # phase B
└── tasks.md                    # created by /speckit-tasks
```

### Source Code (repository root)

`+` marks new files. Phase B files are marked (B).

```text
modules/
├── setting/actions.go, audit.go            # settings, ActionsEnvironmentsEnabled
├── actions/jobparser/model.go              # RawEnvironment
├── actions/jobparser/environment.go +      # EvaluateEnvironment
└── structs/repo_environment.go +

modelmigration/
├── migrations.go
└── v29/v370.go … +                         # next free numbers

models/
├── actions/environment.go +                # environment, reviewers
├── actions/environment_secret.go +, environment_variable.go +
├── actions/deployment.go +, deployment_approval.go +
├── actions/status.go, run.go, run_job.go, run_list.go, task.go, schedule.go
├── audit/action.go, audit_event.go         # new actions, retention exclusion
├── audit/chain.go +                        # append, verify, prune
└── activities/notification.go              # run source

services/
├── actions/environment.go +                # create, edit, delete, secrets, variables
├── actions/deployment_gate.go +            # gate and evaluateDeployment
├── actions/deployment_review.go +          # decisions, eligibility, batch
├── actions/deployment_reuse.go +           # FR-033, content hash
├── actions/deployment_cron.go +
├── actions/deployment_baseline.go +        # changes since the last deployment
├── actions/deployment_external.go + (B)
├── actions/deployment_breakglass.go + (B)
├── actions/requester.go +
├── actions/run.go, approve.go, rerun.go, job_emitter.go, matrix.go,
│   reusable_workflow.go, task.go, cancel.go, clear_tasks.go,
│   notifier_helper.go, schedule_tasks.go, commit_status.go
├── audit/audit.go, anchor.go +             # RecordRequired, anchors
├── notify/, uinotification/, mailer/       # approval requested, too few reviewers
├── convert/                                # API objects, status mapping
├── cron/tasks_actions.go, tasks_extended.go
├── repository/delete.go, transfer.go
├── org/team.go, user/delete.go             # reviewer clean-up
└── forms/

routers/
├── api/v1/repo/environment.go +, api.go, swagger/
├── web/repo/setting/environments.go +
├── web/repo/actions/environments.go +, view.go
├── web/admin/audit.go, admin.go            # verify button, self-check
├── web/org/setting/environments.go + (B)
├── web/misc/deployment_callback.go + (B)
└── web/web.go

cmd/admin_audit.go +                        # gitea admin audit verify

templates/repo/settings/environments.tmpl +, environment_edit.tmpl +, navbar.tmpl
templates/repo/actions/environments.tmpl +, environment_view.tmpl +
templates/mail/repo/actions/deployment_review.tmpl +
templates/user/notification/, templates/repo/icons/action_status.tmpl
web_src/js/components/ActionRunDeployments.vue +, ActionRunSummaryView.vue, ActionStatusIcon.vue
web_src/js/modules/gitea-actions.ts, action-status-icon.ts
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/integration/actions_environment_test.go +, api_environment_test.go +
tests/e2e/actions-environments.test.ts +
```

**Structure Decision**: Everything fits Gitea's existing layers. Rules and decisions live in `services/actions` because they depend on that package's job emitter, evaluators and notification helpers. The audit chain lives in `models/audit` because pruning and verification work on rows, and does not depend on Actions.

## Delivery Order

Each step can be reviewed and merged alone. The setting stays off by default throughout, and should not be recommended for use before step 5.

**Phase A**

1. **Audit foundation**: chain, anchors, `RecordRequired`, retention, verification command and page.
2. **Environments**: settings, migrations, models, services, settings pages, API for environments, secrets and variables.
3. **Gate** (story 1): status, parsing, gate, claim check, fork refusal, delivery of values, behaviour with the feature off. The status change must include every location in research R2.
4. **Reviewers** (stories 2 and 3): requester snapshot, decisions, notifications, run page, baseline, completion entries.
5. **Branch policy, timers, expiry** (story 4): cron task and warnings.
6. **Re-runs** (story 5) and **batch decisions** (story 6).

**Phase B**: external gate (story 7), break-glass (8), organisation environments (9), history API (10). These are independent of each other.

Branch policy is evaluated from step 3 if patterns exist, so no intermediate version stores a rule without enforcing it. For the same reason, step 2 must not offer a rule in the interface or API before the step that enforces it.

## Testing Approach

- **Unit**: rule evaluation, eligibility, reuse conditions, requester resolution, ref matching, chain verification (alter, delete, reorder, truncate, roll back, prune), `environment` parsing.
- **Integration**, with the mock runner: secrets per trigger type and job kind (SC-001), decisions through web and API, job token refusal, simultaneous approve and reject, audit write failure, cancellation including `if: always()`, abandoned-job clean-up with a held job, environment deletion while held and while queued, feature off.
- **All databases**: locking and the chain, because row locking and text storage differ.
- **End to end**: one test that sets up an environment and approves a deployment.
- **Regression**: existing Actions tests pass unchanged with the feature off.

## Risks

| Risk | Mitigation |
|---|---|
| A status list is missed, and held jobs are cancelled or block others | The list in research R2, and a test for each entry |
| Audit chain lock slows busy instances | It is taken last and held briefly. Only environment events use it |
| Deadlocks between decisions and the emitter | Fixed lock order (R7) and a concurrency test on each database |
| Approved deployment differs from what runs | Content hash on re-run. Moving action tags and changed variables are documented limits |
| Workflows that already use `environment:` start failing when the feature is enabled | Off by default. Upgrade notes explain how to define environments first |
| Operators overestimate isolation | Documentation covers shared runners, OIDC tokens without environment claims, and edit access to workflows |

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Hash chain with anchors outside the database | FR-039 names an attacker who can write to the database | A chain alone cannot show that its newest entries were removed and the head restored |
| Separate secret and variable tables | SC-001 allows no leaks | A column on existing tables makes every current query a possible leak, also for older binaries |
| Check at claim in addition to the gate | The environment can be deleted, or the feature turned off, while a job is queued | The gate alone does not see later changes |
| Requester snapshot on the run | Parent runs can be deleted | Looking it up later lets a requester remove the evidence and approve |

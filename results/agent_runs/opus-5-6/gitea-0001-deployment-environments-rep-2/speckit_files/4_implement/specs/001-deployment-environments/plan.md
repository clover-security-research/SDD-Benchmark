# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Repositories get named environments with their own secrets, variables and protection rules. A job that declares `environment:` is held until every rule is satisfied, and only then receives the environment's values.

The approach:

1. **One gate, checked twice.** The job emitter holds environment jobs in a new status `awaiting_approval`. Independently, a runner can only claim such a job if its deployment is released. A path that misses the first check fails closed at the second.
2. **Separate records.** A `deployment` row per job and attempt holds state and outlives the run. Environment secrets get their own tables, so existing secret queries cannot return them.
3. **Short transactions.** Decisions, releases and their audit entries commit together, outside the emitter's transaction. A sweeper that runs every 10 seconds handles timers, expiry and anything interrupted by a crash.
4. **Provable audit log.** Environment events are recorded as a precondition and linked in a keyed hash chain that administrators can verify.

The first increment ([1.28] in the spec) covers stories 1 to 7. The second ([1.29]) adds external gates, break-glass, organisation environments and the history API, without changing the first increment's tables beyond added columns.

## Technical Context

**Language/Version**: Go 1.27, TypeScript with Vue 3, Go HTML templates

**Primary Dependencies**: Existing only: chi, XORM, `gitea.dev/actionslib`, `gocron`, Fomantic-UI, Tailwind. No new dependency

**Storage**: SQLite, PostgreSQL, MySQL/MariaDB and MSSQL through XORM. Seven new tables in the first increment, and columns on three existing ones

**Testing**: `go test`, integration tests in `tests/integration`, Vitest, Playwright, migration tests

**Target Platform**: Gitea server, single or multiple instances. Existing runners work unchanged

**Project Type**: Web application (Go monolith with server-rendered pages and Vue components)

**Performance Goals**: Release within 30 seconds of the last rule being met for 95% of deployments (SC-007). For jobs without an environment, no extra query when claiming and one indexed update when finishing

**Constraints**: Off by default, with unchanged behaviour while off (SC-011). No secret leaves the server before release. A rule error leaves the deployment held. Audit entries for environment events are written one at a time across the instance

**Scale/Scope**: Up to 256 jobs per run (existing limit), batches of up to 100 decisions, thousands of held deployments per instance

No open clarifications remain. Decisions are in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` and `docs/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Dependencies flow `routers → services → models → modules` | Pass | Pass. Job completion is flagged in `models` and recorded by `services` (R11) |
| Prior art in GitHub and GitLab checked | Pass | Pass (R17) |
| API follows GitHub, deviations justified | Pass | Pass. `deployment_ids` is required by FR-039 |
| Read-then-write guarded by conditional update or lock | Pass | Pass (R2) |
| No code for theoretical edge cases | Pass | Pass. Accepted limits are documented in research instead |
| Migrations only where needed | Pass | Pass, additive only |
| No new dependencies | Pass | Pass |
| Fewest, fastest tests | Pass | Pass. Rules and chain are unit-tested, with few integration tests |
| New configuration documented | Pass | Pass. Two keys, plus a companion change in the documentation repository |

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R20
├── data-model.md        # Tables, states, rule evaluation, migrations
├── quickstart.md        # Validation scenarios
├── contracts/
│   ├── rest-api.md
│   ├── audit.md
│   ├── workflow-syntax.md
│   └── web-ui.md
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

`+` marks new files. Everything else is an existing file to change.

```text
modules/
├── actions/jobparser/            # model.go: RawEnvironment; + environment.go: EvaluateEnvironment
├── setting/                      # actions.go, audit.go: two settings and the startup check
├── badge/badge.go
└── structs/                      # + repo_environment.go
models/
├── actions/
│   ├── + environment.go, environment_reviewer.go, environment_secret.go, environment_variable.go
│   ├── + deployment.go, deployment_decision.go
│   ├── status.go, run.go, run_list.go, run_attempt.go
│   ├── run_job.go                # aggregate status, close deployment when the job is done
│   └── task.go                   # claim and release-claim checks
├── audit/                        # action.go, audit_event.go; + chain.go
├── activities/notification.go    # deployment source
├── secret/secret.go              # GetSecretsOfTask adds environment secrets
└── user/user_system.go           # system actor
modelmigration/                   # migrations.go and new files in the current version package
services/
├── actions/
│   ├── + environment.go          # settings, secrets and variables, with audit
│   ├── + environment_reviewer.go # eligibility (R7)
│   ├── + deployment.go           # open, decide, release, cancel
│   ├── + deployment_rules.go     # rule evaluation and re-run reuse
│   ├── + deployment_sweep.go     # timers, expiry, recovery, outcome recording
│   ├── + deployment_changes.go   # comparison for the review page
│   ├── job_emitter.go, run.go, rerun.go, approve.go, workflow.go
│   └── task.go, cancel.go, clear_tasks.go, commit_status.go, notify.go
├── audit/                        # event.go: RecordRequired; export.go; + verify.go
├── cron/                         # tasks_actions.go, tasks_extended.go
├── notify/, mailer/, uinotification/
├── repository/                   # delete.go, transfer.go, setting.go
└── convert/                      # status mapping; + environment.go
routers/
├── api/v1/                       # api.go, swagger/; + repo/environment.go, repo/deployment.go
└── web/                          # web.go, admin/audit.go
    ├── repo/setting/+ environments.go
    └── repo/actions/+ deployments.go, view.go, actions.go
cmd/                              # admin.go; + admin_audit.go
templates/
├── repo/settings/                # navbar.tmpl; + environments.tmpl, environment_edit.tmpl
├── repo/actions/                 # + environments.tmpl, environment_view.tmpl, deployment_view.tmpl, deployment_table.tmpl
├── repo/icons/action_status.tmpl
├── shared/audit/list.tmpl
└── mail/repo/actions/            # + deployment_awaiting_approval.tmpl
web_src/js/                       # RepoActionView.vue, gitea-actions.ts, action-status-icon.ts, WorkflowGraph.utils.ts
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/
├── integration/                  # + actions_environment_test.go, api_environment_test.go
└── e2e/                          # + actions-environment.test.ts
```

**Structure Decision**: The feature extends the existing Actions and audit packages instead of adding a top-level package. The gate has to work on job status and claiming inside `models/actions` and `services/actions`, and a separate package would create import cycles.

## Delivery Sequence

Each step can be reviewed and merged alone, because the feature stays off by default. The setting must not be documented as usable before step 6.

| Step | Content | Depends on | Requirements |
|---|---|---|---|
| 1 | Audit: `RecordRequired`, chain, retention, verification, export | none | FR-030 to FR-037 |
| 2 | Settings, tables, environment management, secrets and variables, settings pages | 1 | FR-001 to FR-006 |
| 3 | Workflow syntax, new status, gate, claim check, secret injection, fork refusal | 2 | FR-007 to FR-017 |
| 4 | Reviewers, decisions, review page, notifications | 3 | FR-018 to FR-024 |
| 5 | Timers, expiry, branch policy, re-run reuse | 4 | FR-026 to FR-029 |
| 6 | Batch decisions, API, end-to-end test, security review | 5 | FR-025, FR-038, FR-039 |
| 7 [1.29] | External gate | 6 | FR-041 to FR-046 |
| 8 [1.29] | Break-glass | 6 | FR-047 to FR-049 |
| 9 [1.29] | Organisation environments, history API, OIDC claim | 6 | FR-040, FR-050 to FR-052 |

The audit work comes first because no later step may take effect without it (FR-033).

## Test Strategy

| Level | Covers |
|---|---|
| Unit | Rule evaluation, eligibility, reuse conditions, environment expressions, status aggregation, chain verification including each kind of tampering, startup check |
| Integration | Secret isolation for each trigger type; hold, approve and run; reject; fork refusal after fork approval; cancel racing with release; audit failure blocks release; API permissions; retention; reusable workflow secrets; enabling the feature while jobs are waiting |
| E2E | One flow: configure, hold, review, approve |
| Migration | Upgrade from the previous schema |

Time-based tests set timestamps in the database or use `timeutil.MockSet` instead of sleeping.

## Risks and Points for Review

| Point | Handling |
|---|---|
| Deviations from the PRD in the spec | Need confirmation by Product and security review before step 6 |
| Restoring an earlier copy of the database hides newer audit entries | Exports reveal it. Accepted limit, to be confirmed (R12) |
| Changing `SECRET_KEY` makes older audit entries unverifiable | Documented, as for existing secrets |
| Held runs keep their workflow-level concurrency group, possibly for weeks | Intended and documented (R10) |
| Workflows that already use `environment:` fail once the feature is enabled | Release note and setting description |
| This checkout is already past the 28.0.0 schema, so the first increment would land in 29 | Maintainers decide which release gets the first increment (R20) |
| Reuse is stricter than FR-027: the job definition must also be unchanged | Follows from approving "the workflow definition that will run" (R9) |

## Complexity Tracking

There are no constitution violations. These choices add complexity on purpose:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate secret and variable tables | Existing queries cannot leak environment values | An extra column on `secret` relies on every query filtering by it |
| New job status | A held job must not be treated as blocked or abandoned | A flag on `Blocked` is cancelled after 24 hours and woken by concurrency |
| Keyed hash chain | FR-035 requires detecting changes made in the database | An unkeyed chain can be recomputed by anyone who can edit the table |
| `owner_id` before it is used | Organisation environments are committed for the next increment | Adding it later means rebuilding a unique index |
| `trigger_task_id` on attempts | Without it, a helper workflow hides who started a deployment | Excluding only the direct triggerer allows self-approval |

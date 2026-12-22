# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` | **Date**: 2026-11-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

## Summary

Gitea Actions jobs that name an `environment:` get that environment's secrets and variables only after its protection rules pass. The rules are: required reviewers (the triggering user can never approve), a wait timer, a branch or tag policy, and (in 1.29) an external gate. Each step is written to the audit log under the `actions:environment` family, and the repository keeps its own deployment history.

Technical approach:

- **Parse**: add `RawEnvironment` to the in-repo `jobparser.Job`. Today the `environment:` key is accepted but dropped.
- **Hold**: in the job emitter, just before `PrepareToStartJobWithConcurrency`, a gated job stays `Blocked`. Runners only pick `Waiting` jobs, so a held job is never handed out.
- **Deployment record**: a new `action_deployment` row per run attempt and environment. It is created and decided with conditional `WHERE status=…` updates.
- **Secrets and variables**: they get an `environment_id` column, and existing queries default to `environment_id = 0`. Environment values are merged into the task payload in `buildRunnerTask` only after the deployment is `released` and checked again there.
- **Surfaces**: settings pages, a review panel in `RepoActionView.vue`, and GitHub-shaped REST endpoints. Email and in-app notifications reuse existing channels.

Everything sits behind `[actions] ENVIRONMENTS` (default `false`). Details and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Go 1.27 (module `gitea.dev`). TypeScript, Vue 3 and Go HTML templates for the UI.

**Primary Dependencies**:
- Existing only, no new modules.
- XORM, chi.
- The in-repo `modules/actions/jobparser` and `gitea.dev/actionslib`.
- `modules/glob`, `modules/egress` (1.29 gate), `modules/secret` (encryption), `services/audit`, `services/notify`, `services/mailer`, `modules/queue` (1.29 gate delivery).

**Storage**: The databases Gitea supports (SQLite, MySQL, PostgreSQL, MSSQL) through XORM. There is one migration (#370, `modelmigration/v29/`).

**Testing**:
- `go test` unit tests next to the code.
- Integration tests in `tests/integration/`, using the `mockRunner` helper.
- Playwright e2e tests in `tests/e2e/`.
- `make test-migration`.

**Target Platform**: Gitea server, Linux, macOS and Windows. The runner protocol does not change.

**Project Type**: Monolithic web service: `routers → services → models → modules`.

**Performance Goals**:
- A wait-timer job starts within 1 minute after its gates pass (SC-006), using a `@every 1m` cron.
- Gate evaluation adds at most a few indexed queries per gated job in the emitter. Ungated jobs pay nothing beyond one empty-field check.

**Constraints**:
- No environment secret may reach a runner unless the deployment is `released` (G1). This is enforced both at release and at task build.
- Audit entries carry no secret values or credentials.
- The feature is invisible while the flag is off.

**Scale/Scope**:
- Per environment: 10 reviewers, unlimited branch policies, and the existing secret limits.
- Phase 1.28 covers US1–US6 and the 1.28 part of US10. Phase 1.29 covers US7–US9 and the history API. The 1.29 tables ship in the 1.28 migration.

All open questions are resolved in [research.md](research.md), R1–R17. Decisions taken without a human are recorded there, and those that affect security are marked **[security review]**.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below therefore come from the repository's binding rules: `AGENTS.md`, `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`.

| # | Gate (source) | Pre-design | Post-design |
|---|---|---|---|
| 1 | Prior art in GitHub and GitLab checked before designing (AGENTS.md) | ✅ R1 | ✅ API mirrors GitHub `environments`, `pending_deployments` and `deployment-branch-policies`. Gitea-only fields don't collide |
| 2 | Dependency direction `routers → services → models → modules` (backend guide) | ✅ | ✅ Models in `models/actions`, logic in `services/actions`, handlers in `routers/{web,api}`. The jobparser change stays in `modules` |
| 3 | No new Go or JS dependencies unless justified (backend and frontend guides) | ✅ | ✅ None added |
| 4 | Avoid migrations unless the alternative is a workaround (development.md) | ⚠️ Needed: new persisted entities | ✅ A single migration. Justified in Complexity Tracking |
| 5 | Config options documented in `app.example.ini` plus a docs cheat-sheet PR (development.md) | ✅ | ✅ [contracts/config-and-audit.md](contracts/config-and-audit.md) |
| 6 | API: request and response structs in `modules/structs`, swagger regenerated, pagination with `X-Total-Count`, correct status codes (backend guide) | ✅ | ✅ [contracts/rest-api.md](contracts/rest-api.md) |
| 7 | Only edit `locale_en-US.json` (AGENTS.md) | ✅ | ✅ |
| 8 | No code for theoretical edge cases; realistic ones only (AGENTS.md) | ✅ | ✅ Environment renames are disallowed rather than handled. Deployments deleted with run retention is accepted and documented (R11) |
| 9 | Fewest, fastest tests; prefer unit tests; integration tests under 2 s (testing.md, AGENTS.md) | ✅ | ✅ Gate logic is a pure evaluator unit-tested in isolation. Integration tests only cover end-to-end secret delivery and the API |
| 10 | Security goal G6 / G1 takes priority (spec) | ✅ | ✅ Double check at release and at task build. Reviewer eligibility evaluated live. Job token refused by middleware and by eligibility. Conditional state updates |
| 11 | XORM gotchas: explicit WHERE, `SyncWithOptions(IgnoreDrop…)` for partial migrations, unique tiebreaker (backend guide) | ✅ | ✅ Noted in [data-model.md](data-model.md). The rebuilt unique indexes are declared on the models too |
| 12 | Frontend: Vue without JSX, `fetch-action.ts`, `tw-*` utilities, no `node.dataset` (frontend guide) | ✅ | ✅ [contracts/web-ui.md](contracts/web-ui.md) |

**Result**: PASS. Gate 4 has a justified exception, below.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md              # This file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/
│   ├── rest-api.md
│   ├── web-ui.md
│   ├── workflow-syntax.md
│   ├── external-gate.md       # 1.29
│   └── config-and-audit.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
modules/
├── actions/jobparser/model.go            # + RawEnvironment, Clone(), environment decoder
├── setting/actions.go                    # + Environments, PendingDeploymentTimeout
└── structs/actions_environment.go        # new: API request/response structs

models/
├── actions/environment.go                # new: ActionEnvironment, reviewers, branch policies, env repos
├── actions/deployment.go                 # new: ActionDeployment, ActionDeploymentDecision, GateRequest
├── actions/run_job.go                    # + EnvironmentName, DeploymentID
├── actions/variable.go                   # + EnvironmentID, default filter
├── secret/secret.go                      # + EnvironmentID, default filter
├── activities/notification.go            # + NotificationSourceDeployment, DeploymentID
└── audit/action.go                       # + actions:environment:* actions

modelmigration/
├── v29/v370.go (+ _test.go)              # tables, columns, unique-index rebuilds
└── migrations.go                         # register 370

services/
├── actions/environment.go                # new: CRUD, validation, lookup (repo → org)
├── actions/deployment.go                 # new: create/evaluate/release/decide/cancel/expire/bypass
├── actions/deployment_gate.go            # new (1.29): signed delivery, callback verification
├── actions/job_emitter.go                # environment step before PrepareToStartJobWithConcurrency
├── actions/task.go                       # merge environment secrets/vars after re-check
├── actions/rerun.go                      # reset DeploymentID on re-run clones
├── actions/clear_tasks.go                # CancelAbandonedJobs excludes held deployments; cancel → deployment cancelled
├── cron/tasks_actions.go                 # actions_environment_deployments (@every 1m)
├── notify/{notifier,notify,null}.go      # DeploymentReviewRequested, DeploymentBypassed
├── mailer/mail_deployment.go             # new: review-request and bypass mails
└── forms/repo_form.go                    # environment settings forms

routers/
├── web/repo/setting/environments.go      # new: settings pages
├── web/repo/actions/view.go              # ViewResponse deployments, approve/reject/bypass handlers
├── web/repo/actions/environment.go       # new: environment page, batch decide
├── web/web.go                            # route registration behind flag
├── api/v1/repo/environment.go            # new: environments, policies, env secrets/variables
├── api/v1/repo/deployment.go             # new: pending_deployments, approvals, decide, bypass, history
├── api/v1/actions/deployment_gate.go     # new (1.29): callback
├── api/v1/api.go                         # routes, reqNotActionsUser()
└── api/v1/swagger/{options,repo}.go      # swagger registrations

templates/
├── repo/settings/navbar.tmpl             # + Environments entry
├── repo/settings/actions_environments.tmpl, actions_environment_edit.tmpl   # new
├── repo/actions/environment.tmpl         # new: pending + history
├── repo/actions/view_component.tmpl      # + locale strings
└── mail/actions/deployment_review.tmpl   # new

web_src/js/components/
├── RepoActionView.vue                    # deployment banner + review panel
└── ActionRunView.ts                      # ViewDeployment type/defaults

options/locale/locale_en-US.json
custom/conf/app.example.ini               # [actions] ENVIRONMENTS, PENDING_DEPLOYMENT_TIMEOUT

tests/
├── integration/actions_environment_test.go      # US1–US6 with mockRunner
├── integration/api_actions_environment_test.go  # contract + permissions
└── e2e/actions-environments.test.ts             # settings + review panel
```

**Structure Decision**: Use Gitea's existing monolith layout. Environment and deployment logic lives in the existing `services/actions` package rather than a new sub-package, because the job emitter, task builder and rerun code that must call it are already there. A sub-package would create an import cycle.

## Implementation Phases (for /speckit-tasks)

1. **Foundation**:
   - flag and settings;
   - jobparser field;
   - models and migration;
   - default-filter change for secrets and variables, with a regression test.
2. **US1, environment secrets**:
   - environment CRUD (service, settings UI, API);
   - environment secret and variable scope;
   - emitter step for unprotected environments;
   - secret merge in `buildRunnerTask`.
3. **US2, reviewers**:
   - evaluator;
   - decisions;
   - review panel;
   - notifications;
   - batch decide;
   - API `pending_deployments`;
   - `reqNotActionsUser`.
4. **US3, audit and history**: audit actions at every transition, environment page history, retention warnings.
5. **US4 and US5, branch policy and wait timer**: policy matching, the cron task, and the `CancelAbandonedJobs` exclusion.
6. **US6, re-runs**: reset `DeploymentID` on clone and link the previous deployment.
7. **1.29**: external gate, organisation environments, break-glass, history API.

## Post-Design Constitution Re-check

Repeated against the Phase 1 artifacts. All gates still pass (see the "Post-design" column above). The design adds no new dependency, no new job status, and no runner protocol change.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New migration, with unique-index rebuilds on `secret` and `action_variable` (gate 4) | Environments, rules, deployments and decisions are new persisted state. Environment-scoped secrets need `environment_id` in the uniqueness key | Encoding the environment in the secret name (for example `ENV_production__X`) is a workaround that leaks into the existing settings pages and breaks name validation. Separate secret tables duplicate encryption and CRUD (R7) |
| Organisation and gate tables created in the 1.28 migration although they are unused until 1.29 | Avoids a second migration and a backport conflict in the next release | Shipping them in 1.29 is possible, but development.md prefers fewer migrations. The columns are inert until used |

## Companion docs PR

Not opened yet: no human was available to approve an outward-facing PR. The cheat-sheet and user-docs content is drafted in [docs-companion.md](docs-companion.md); open it in gitea/docs with a `WIP:` title prefix and link it here.

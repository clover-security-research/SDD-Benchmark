# Implementation Plan: Deployment Environments & Approval Gates

**Branch**: `001-deployment-environments` (not created; the worktree is detached) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-deployment-environments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add named deployment environments to Gitea Actions. A job that declares `environment: <name>` receives that environment's secrets and variables only after the environment's protection rules pass for that run: required reviewers (N distinct eligible approvals, never the triggering user), an optional wait timer, and a branch/tag policy. Approvals, rejections, environment and secret changes, and deployment lifecycle events are written to the existing audit log under a new `actions:environment` family.

Technical approach (details in [research.md](research.md)):

- Parse `environment:` in the in-repo job parser (`modules/actions/jobparser`), which currently drops the key.
- Store environments, their reviewers, environment-scoped secrets and variables, and one deployment record per job that targets an environment, in new XORM models under `models/actions`. Each approval or rejection is a row keyed by deployment and decider.
- Hold a targeted job in the existing `StatusBlocked` until its gates pass, reusing the release path that approval already uses (`services/actions/approve.go`). No runner task exists while the job is held, so no environment value can be injected early.
- Overlay environment secrets and variables on the repository and owner values at task pickup (`models/secret/secret.go` `GetSecretsOfTask`, `models/actions/variable.go` `GetVariablesOfRun`), only for a deployment that has passed its gates.
- Enforce the instance switch `[actions] ENVIRONMENTS_ENABLED` (default `false`) in every entry point.
- Expose the feature through repository settings pages (Go templates), the run page and a batch-approval page (Vue/TS where interactive), and API v1 routes with Swagger regeneration.

Scope is 1.28 only, per FR-039. External gates, break-glass, shared environments and the full deployment history (FR-002, FR-023 to FR-030, full FR-037) are designed only where they constrain 1.28 choices. They are not implemented here.

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`, module `gitea.dev`); TypeScript and Vue 3.5 for interactive pages; Go `html/template` for server-rendered settings pages

**Primary Dependencies**: chi v5 (routing), XORM v1.4.3 (ORM), `gitea.dev/actionslib` (runner protobuf and act model; the workflow parser used for Actions lives in-repo at `modules/actions/jobparser`), Vitest (frontend unit tests), Playwright (e2e)

**Storage**: Relational database through XORM: SQLite, MySQL, PostgreSQL and MSSQL. Schema changes go through `modelmigration/v29/` (latest is `v369.go`, so the next file is `v370.go`). Secret values are encrypted at rest with `modules/secret` and `setting.SecretKey`, as repository secrets are today.

**Testing**: `go test` unit tests in `models/actions`, `models/secret`, `modules/actions/jobparser` and `services/actions`; integration tests in `tests/integration` via `make test-integration#<TestName>` (per `make help`); Vitest for TS; Playwright e2e via `GITEA_TEST_E2E_FLAGS='<filepath>' make test-e2e`

**Target Platform**: Linux server (Gitea web and background services); runners are external and unchanged

**Project Type**: Web application (server-rendered Go templates plus Vue islands, REST API v1, background cron tasks)

**Performance Goals**: No measurable change for jobs that do not declare an environment. Gate evaluation and approval are O(number of reviewers) queries within one transaction. The wait timer is checked at least once per minute, which satisfies "delays the job by at least 10 minutes" (SC-007).

**Constraints**:
- Feature off by default (FR-038). With the switch off, `environment:` is ignored and a message is written to the run log.
- Secret values are never returned by any API or page and never written to audit metadata (FR-003, FR-031).
- Fork pull request jobs never receive environment values and never pass an environment gate (FR-018, SC-006).
- Approval checks (write access, team membership, not the triggering user, not already decided) run inside the same transaction as the state change (`db.WithTx`, per `docs/guidelines-backend.md`).
- No new `go.mod` dependency. Any `actionslib` change would need an upstream release, so the parser change is made in-repo.

**Scale/Scope**: Same order as existing Actions per instance: tens of environments per repository, a handful of reviewers per environment (GitHub caps required reviewers at six; the spec sets no cap, so this plan uses a soft limit of 10 reviewers per environment, see research.md), and a few hundred pending deployments per instance at most.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it has placeholder principles (`[PRINCIPLE_1_NAME]` and so on) and no ratified rules. No gates can be derived from it. The repository rules in `AGENTS.md` and `docs/` are applied as the gates instead:

| Rule (source) | Status | Note |
|---|---|---|
| Read the guides for every area touched (`AGENTS.md`) | Pass for planning | Backend, development and testing guides read. Frontend guide and the full testing guide must be read before the UI and test phases. |
| Check prior art in GitHub and GitLab before designing (`AGENTS.md`) | Pass | GitHub and GitLab documentation, and upstream go-gitea/gitea#38149 and #30079, reviewed. Results in research.md. |
| Database migrations for changed persisted structs (`docs/development.md`) | Pass | New tables only, through `modelmigration/v29/v370.go`. No change to existing columns. |
| New config option documented (`docs/development.md`) | Action required | `ENVIRONMENTS_ENABLED` goes into `modules/setting/actions.go` and `custom/conf/app.example.ini`, with a companion docs PR. |
| Swagger regeneration after API change (`AGENTS.md`) | Action required | `make generate-swagger` after the API routes land. |
| No speculative code for unrealistic edge cases (`AGENTS.md`) | Pass | Edge cases from the spec are handled where they realistically occur. Others are recorded in research.md. |
| `go.mod` changes only when the feature needs them (`docs/guidelines-backend.md`) | Pass | No dependency change planned. |

**Result**: PASS, with the action items above carried into tasks.

## Project Structure

### Documentation (this feature)

```text
specs/001-deployment-environments/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md           # REST API v1 routes
│   ├── audit-events.md  # actions:environment audit family
│   └── config.md        # [actions] ENVIRONMENTS_ENABLED and workflow key semantics
├── checklists/
│   └── requirements.md  # Written by /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Option 2 (web application) applies: Go backend with a Vue/TS frontend. Real paths for this feature:

```text
modules/
├── actions/jobparser/model.go            # add Environment field (string or {name, url}) to Job
├── actions/jobparser/jobparser.go        # expose the parsed environment for a job
├── setting/actions.go                    # Environments.Enabled ([actions] ENVIRONMENTS_ENABLED)
├── glob/glob.go                          # branch and tag pattern matching (existing helper)
└── structs/environment.go                # API request and response types

models/actions/
├── environment.go                        # ActionEnvironment, ActionEnvironmentReviewer, CRUD and lookup by repo and name
├── environment_secret.go                 # ActionEnvironmentSecret (encrypted values, write-only)
├── environment_variable.go               # ActionEnvironmentVariable
├── deployment.go                         # ActionDeployment, ActionDeploymentDecision, status transitions with optimistic version
├── run_job.go                            # ActionRunJob gains no column; deployment links by RunJobID
└── belonging_scope.go                    # unchanged; environment scope is a separate table, not a new scope value

models/audit/action.go                    # actions:environment:* actions (define(...))

modelmigration/
├── migrations.go                         # newMigration(370, "Add deployment environments", ...)
└── v29/v370.go                           # create action_environment*, action_deployment* tables

services/actions/
├── environment.go                        # resolve name (repo, then owner org per FR-005; no org environments exist until 1.29), evaluate gates, release job
├── environment_approve.go                # approve and reject with FR-011 to FR-013 checks, batch approve
├── environment_timer.go                  # wait timer promotion called from cron
├── run.go                                # insertRunJob: detect environment, set job to Blocked when gates pending
├── job_emitter.go                        # call gate evaluation when a job's needs are met
├── approve.go                            # release of gated jobs reuses the same release helper
├── rerun.go                              # carry approval over for same environment, commit and workflow hash (FR-021, FR-022)
├── cancel.go                             # cancelling a held job records cancellation; no secrets (edge case)
└── task.go                               # fail job at pickup if environment vanished or gate not passed

services/cron/tasks_actions.go            # register actions_environment_timers (@every 1m)
services/audit/                           # existing; new records use audit.Record

models/secret/secret.go                   # GetSecretsOfTask overlays environment secrets for approved deployments only
models/actions/variable.go                # GetVariablesOfRun overlays environment variables for approved deployments only

routers/api/v1/repo/environment.go        # environment CRUD, secret and variable write-only endpoints, deployment list, approve and reject
routers/api/v1/repo/action.go             # existing action routes (approve run) unchanged
routers/api/v1/api.go                     # route registration under /repos/{owner}/{repo}
routers/web/repo/setting/environment.go   # settings list, create, edit, delete
routers/web/repo/actions/actions.go       # run page approve and reject; batch approve from the environment page
routers/web/shared/actions/environment.go # shared handlers used by the repo settings page

templates/repo/settings/environments.tmpl
templates/repo/settings/environment_edit.tmpl
templates/repo/settings/navbar.tmpl       # add Environments entry, shown only when the switch is on

web_src/js/components/ActionRunView.ts    # approval buttons and wait/reviewer status on the job
web_src/js/components/ActionDeploymentReview.vue   # batch approval list on the environment page
web_src/js/components/ActionRunView.test.ts
web_src/js/components/ActionDeploymentReview.test.ts

options/locale/locale_en-US.json          # only English strings; other locales sync automatically
custom/conf/app.example.ini               # [actions] ENVIRONMENTS_ENABLED

tests/
├── integration/actions_environment_test.go       # secret isolation, reviewer gate, self-approval refusal, fork PR, branch policy, rerun
├── integration/api_repo_environments_test.go     # API CRUD, write-only secrets, approve and reject via API
├── integration/admin_audit_test.go               # extend existing test: actions:environment filter
└── e2e/repo-settings.test.ts                     # environment setup under 5 minutes path (smoke only)
```

**Structure Decision**: Extend the existing Actions packages. Environments are a repository-scoped model in `models/actions`, not a new `BelongingScope`, because a secret row with an environment ID would break the `OwnerID`/`RepoID` unique-key invariant in `models/secret/secret.go`. Gate logic lives in `services/actions` next to approval and job emission, which already own run and job state transitions. Settings pages follow the existing secrets and variables pages (`routers/web/shared/actions`), and interactive parts follow the existing Actions run view components.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution is unfilled). The following deliberate additions go beyond the minimum and are justified:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four new tables plus per-decision rows (environment, reviewer, environment secret, environment variable, deployment, decision) | Per-deployment decisions, audit of who decided and when, and write-only secret storage (FR-003, FR-014, FR-016) | Storing approvals as JSON on the job row loses the decider-per-row uniqueness that makes "approve twice is a no-op" (spec edge case) enforceable in SQL, and makes the audit query in SC-004 a JSON scan |
| Environment secrets in their own table, not the existing `secret` table | The existing table enforces a unique `(owner, repo, name)` key, so one name could not exist in two environments of the same repository | Adding an `EnvironmentID` to `secret.Secret` and changing its unique key touches every repository-secret path and its migration risk is higher |
| Parser change in-repo (`modules/actions/jobparser`), not in `gitea.dev/actionslib` | `actionslib` is a separate module with its own release cycle; the in-repo parser already owns the job struct Gitea uses | Waiting for an upstream release blocks the feature |
</content>

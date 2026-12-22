---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The spec has a mandatory testing section with an independent test per story, `quickstart.md` names the test functions and files, and `AGENTS.md` requires tests. Following `AGENTS.md` and `docs/testing.md`, tests are the fewest and fastest that cover each behaviour: unit tests for pure logic, one integration file per surface (`mockRunner`, under 2 s per test), one e2e file.

**Organization**: Tasks are grouped by user story. 1.28 covers US1–US6 and the 1.28 part of US10. 1.29 covers US7–US9 and the history API (spec Assumptions: Phasing).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US10)
- Field constraints are cited as `data-model.md Entity.field` and are not repeated here. `data-model.md` is canonical.

## Path Conventions

Gitea monolith at the repository root: `models/` → `services/` → `routers/` → `templates/`, `web_src/`. Tests sit next to the code (`*_test.go`), in `tests/integration/` and in `tests/e2e/`.

## Decisions taken while generating tasks (no human available)

- **Mail template path**: plan.md says `templates/mail/actions/deployment_review.tmpl`, but existing Actions mail templates live in `templates/mail/repo/actions/` (`workflow_run.tmpl`, loaded as `mail/repo/actions/workflow_run`). Tasks use `templates/mail/repo/actions/deployment_review.tmpl` plus a `.devtest.yml`, matching that convention.
- **`reqNotActionsUser()`**: plan.md lists it under US2, but the US1 environment management API (mark **A** in contracts/rest-api.md) already needs it. It is built in US1.
- **Run cancel → deployment `cancelled` (FR-025)**: this is US5.3, but held deployments first exist in US2, so it is built in US2. US5 only verifies it during a wait timer.
- **Fork/untrusted rejection for protected environments**: built in US2, where an environment first becomes protected. US1 only covers "untrusted run, unprotected environment → no environment secrets".
- **Deployment status derivation** (`running`/`succeeded`/`failed`): built in US1, because US2's "last successful deployment" (FR-019) and US3's `start`/`complete` audit events depend on it.
- **Audit action definitions** go into Foundational so every story can record events. US3 then adds the `Record` calls at every transition and verifies them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag and configuration. No new modules or dependencies (plan Constitution Check gate 3).

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`, as `AGENTS.md` requires before touching Go, TS/Vue/templates, tests, config and migrations
- [X] T002 Add `Environments bool` (`ENVIRONMENTS`, default `false`) and `PendingDeploymentTimeout time.Duration` (`PENDING_DEPLOYMENT_TIMEOUT`, default `720h`) to the `Actions` settings struct and loader in `modules/setting/actions.go` (research R15)
- [X] T003 [P] Document `ENVIRONMENTS` and `PENDING_DEPLOYMENT_TIMEOUT` under `[actions]` in `custom/conf/app.example.ini`, using the exact text in contracts/config-and-audit.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Parser, models, migration and the default secret/variable filter that every story depends on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 [P] Add `RawEnvironment yaml.Node \`yaml:"environment,omitempty"\`` to `jobparser.Job`, copy it in `Clone()`, and add a decoder that returns `(name, url)` for both the string form and the `{name, url}` mapping form (contracts/workflow-syntax.md) in `modules/actions/jobparser/model.go`. This stores the raw value of `data-model.md jobparser.Job.RawEnvironment` in `WorkflowPayload`
- [X] T005 [P] Add `TestParseEnvironment` covering the string form, the mapping form, a missing key and an expression kept unevaluated in the re-marshalled payload in `modules/actions/jobparser/model_test.go`
- [X] T006 [P] Create `ActionEnvironment`, `ActionEnvironmentReviewer`, `ActionEnvironmentBranchPolicy` and `ActionEnvironmentRepo` with XORM tags and indexes, `db.RegisterModel` in `init()`, `IsProtected()`, and find/get helpers (by repo + lower name, by owner + lower name, by ID) in `models/actions/environment.go`. Fields and indexes per `data-model.md` `ActionEnvironment.OwnerID`, `.RepoID`, `.Name`, `.LowerName`, `.URL`, `.WaitTimerMinutes`, `.RequiredApprovals`, `.RestrictRepos`, `.GateURL`, `.GateSecret`; `ActionEnvironmentReviewer.UserID`, `.TeamID`; `ActionEnvironmentBranchPolicy.Type`, `.Pattern`; `ActionEnvironmentRepo.EnvironmentID`, `.RepoID`
- [X] T007 [P] Create `ActionDeployment`, `ActionDeploymentDecision` and `ActionDeploymentGateRequest` with XORM tags and indexes, status/kind/outcome constants with `String()`, `db.RegisterModel` in `init()`, and a conditional transition helper `UpdateDeploymentStatus(ctx, d, from, to, cols...)` that updates `WHERE id=? AND status=?` and reports whether it won, in `models/actions/deployment.go`. Fields per `data-model.md` `ActionDeployment.RunAttemptID`, `.EnvironmentID`, `.EnvironmentName`, `.CommitSHA`, `.Ref`, `.WorkflowID`, `.TriggerUserID`, `.PreviousDeploymentID`, `.Status`, `.StatusReason`, `.WaitUntil`; `ActionDeploymentDecision.Kind`, `.ActorID`, `.GateRequestID`, `.Comment`, `.BypassedGates`, `.Counted`; `ActionDeploymentGateRequest.TokenHash`, `.TokenSalt`, `.Used`, `.Outcome`. Transitions follow the data-model.md state machine
- [X] T008 [P] Add `EnvironmentName` and indexed `DeploymentID` to `ActionRunJob` per `data-model.md` `ActionRunJob.EnvironmentName` and `ActionRunJob.DeploymentID` in `models/actions/run_job.go`
- [X] T009 [P] Add `EnvironmentID` to `Secret`, change its unique index to `UNIQUE(owner_repo_env_name)`, add `EnvironmentID optional.Option[int64]` to `FindSecretsOptions`, and make `ToConds` add `environment_id = 0` when it is unset, per `data-model.md` `Secret.EnvironmentID`, in `models/secret/secret.go`
- [X] T010 [P] Same change for `ActionVariable` and `FindVariablesOpts`, per `data-model.md` `ActionVariable.EnvironmentID`, in `models/actions/variable.go`
- [X] T011 [P] Add `NotificationSourceDeployment` and the `DeploymentID` column per `data-model.md` `Notification.DeploymentID` in `models/activities/notification.go`, and map it to subject type `Deployment` linking to the run in `services/convert/notification.go`
- [X] T012 [P] Define the 1.28 and 1.29 audit actions from contracts/config-and-audit.md (`actions:environment:create|update|delete`, `rule:update`, `secret:*`, `variable:*`, `deployment:*`, `gate:*`) with `define(id, template)` in `models/audit/action.go`
- [X] T013 Write migration 370 in `modelmigration/v29/v370.go`: create every table from T006/T007 (1.29 tables included), add the columns from T008–T011, and rebuild the `secret` and `action_variable` unique indexes using `SyncWithOptions(IgnoreDrop…)` per the backend guide; register it as `newMigration(370, ...)` in `modelmigration/migrations.go` (depends on T006–T011)
- [X] T014 Add `modelmigration/v29/v370_test.go` checking new tables exist, new columns default to 0/empty, and an existing repo secret stays unique on `(owner, repo, env=0, name)` (depends on T013)
- [X] T015 [P] Extend `TestGetSecretsOfTask` in `models/secret/secret_test.go` and the variables test in `models/actions/variable_test.go` (create it if absent) to assert that an environment-scoped row (`data-model.md` `Secret.EnvironmentID` / `ActionVariable.EnvironmentID` ≠ 0) is never returned to the existing callers (`GetSecretsOfTask`, `GetVariablesOfRun`, settings list) (research R7, SC-001)
- [X] T016 [P] Add the new beans (`ActionEnvironment` and its child tables, `ActionDeployment`, `ActionDeploymentDecision`, `ActionDeploymentGateRequest`) to the repository delete list in `services/repository/delete.go` and organisation environments to `services/org/org.go`; delete a run's deployments, decisions and gate requests in `DeleteRun` in `services/actions/cleanup.go` (data-model.md Deletion behaviour, research R11)

**Checkpoint**: Schema migrated, existing secret/variable behaviour unchanged, `go test ./models/... ./modules/actions/jobparser/` passes.

---

## Phase 3: User Story 1 - Environment-scoped secrets (Priority: P1) 🎯 MVP

**Goal**: Repository admins manage environments with secrets and variables. A job that names an environment gets that environment's values (environment > repository > organisation); other jobs never do. Unknown names fail the job.

**Independent Test**: Two environments with `DB_PASSWORD` set to different values, and a three-job workflow (no environment, `staging`, `production`; no rules). Each job's `task.Secrets` holds only the value it should (quickstart scenarios 1, 2 and 9).

### Tests for User Story 1

- [X] T017 [P] [US1] Create `TestActionsEnvironment` with US1 subtests in `tests/integration/actions_environment_test.go` using `mockRunner`: isolation of three jobs, precedence env > repo > org, `environment: prod` not found fails with `Environment "prod" not found` and creates nothing, case-insensitive match `Production` → `production`, fork run to unprotected env gets no env secrets, and flag off delivers no env secrets
- [X] T018 [P] [US1] Create `TestAPIActionsEnvironment` with environment CRUD and environment secret/variable subtests (names only, 422 on invalid names, read user sees no values, job token gets 403 on writes) in `tests/integration/api_actions_environment_test.go`

### Implementation for User Story 1

- [X] T019 [US1] Implement environment CRUD in `services/actions/environment.go`: create (validate `data-model.md` `ActionEnvironment.Name`, `.URL`, and exactly one of `.OwnerID`/`.RepoID`; set `.LowerName`), update URL, refuse rename, delete (remove children, secrets and variables with matching `EnvironmentID`, reject held deployments with reason `environment_deleted` through `UpdateDeploymentStatus`), and `LookupEnvironmentForRepo(ctx, repo, name)` that resolves by repository `lower_name` only (org lookup added in US8)
- [X] T020 [US1] Add environment-scoped secret and variable create/update/delete functions that set `data-model.md` `Secret.EnvironmentID` / `ActionVariable.EnvironmentID` and reuse existing name validation and encryption, in `services/secrets/secrets.go` and `services/actions/variables.go`
- [X] T021 [US1] Implement the deployment lifecycle core in `services/actions/deployment.go`: `GetOrCreateDeployment(ctx, job, run, attempt, env)` keyed by `data-model.md` `ActionDeployment.RunAttemptID` + `.EnvironmentID` (fill `.EnvironmentName`, `.CommitSHA`, `.Ref`, `.WorkflowID`, `.TriggerUserID` from the attempt), `EvaluateDeployment` returning the pending gates (empty for an unprotected environment in this story), and `ReleaseDeployment` (`held → released` via `UpdateDeploymentStatus`)
- [X] T022 [US1] Add the environment step to `jobStatusResolver.resolve` just before `PrepareToStartJobWithConcurrency` in `services/actions/job_emitter.go`, only when `setting.Actions.Environments` is on and the job has `RawEnvironment`: evaluate the name with the job's expression context (as `EvaluateJobConcurrencyFillModel` does), store `data-model.md` `ActionRunJob.EnvironmentName`; empty → no environment; not found → fail job with the contracts/workflow-syntax.md message; else get/create the deployment, set `ActionRunJob.DeploymentID`, release if no gates pending, otherwise `continue` (job stays `Blocked`); terminal deployment → fail job (research R5)
- [X] T023 [US1] In `buildRunnerTask` in `services/actions/task.go`, when `job.DeploymentID != 0`, load the deployment and require `data-model.md` `ActionDeployment.Status` = `released`, matching `ActionDeployment.RunAttemptID`, and a trusted run (not `IsForkPullRequest`, `ApprovedBy == 0`); then overlay the environment's secrets and variables on top of repository/organisation values after the reusable-workflow filter. Untrusted run → no overlay. Failed check → fail task build so the claim is released (research R6, FR-007, FR-008)
- [X] T024 [US1] Derive `running` / `succeeded` / `failed` for `data-model.md` `ActionDeployment.Status` (and set `.FinishedAt`) when the deployment's jobs change status, hooked into the job status update path in `services/actions/notify.go` (or the existing `WorkflowJobStatusUpdate` handling) with conditional updates
- [X] T025 [P] [US1] Add environment create/edit and secret/variable forms with binding validation in `services/forms/repo_form.go`
- [X] T026 [US1] Implement settings handlers (list, new, create, edit, save URL, delete, secrets and variables via `routers/web/shared/secrets/secrets.go` and `routers/web/shared/actions/variables.go` with an environment scope) in `routers/web/repo/setting/environments.go`
- [X] T027 [P] [US1] Create `templates/repo/settings/actions_environments.tmpl` (list with rule summary) and `templates/repo/settings/actions_environment_edit.tmpl` (URL, secrets with names only, variables, danger-zone delete with confirm modal noting held deployments are rejected) per contracts/web-ui.md, using `tw-*` and `flex-*` helpers
- [X] T028 [US1] Register the settings routes from contracts/web-ui.md only when `setting.Actions.Environments` is on, behind `actions.MustEnableActions`, in `routers/web/web.go`; add the "Environments" entry gated by `.EnableActions` and `.EnvironmentsEnabled` in `templates/repo/settings/navbar.tmpl`
- [X] T029 [P] [US1] Create API structs `Environment`, `EnvironmentList`, `CreateOrUpdateEnvironmentOption`, `EnvironmentProtectionRule`, `EnvironmentBranchPolicy` (shapes from contracts/rest-api.md) in `modules/structs/actions_environment.go` and converters in `services/convert/actions_environment.go`
- [X] T030 [US1] Add `reqNotActionsUser()` (403 when `ctx.Doer.ID == user_model.ActionsUserID`) and register the environment routes (`GET/PUT/DELETE /repos/{owner}/{repo}/environments[/{name}]`, environment `secrets` and `variables`) with the R/A marks from contracts/rest-api.md, only when Actions and environments are enabled, in `routers/api/v1/api.go`
- [X] T031 [US1] Implement the environment, environment-secret and environment-variable API handlers with swagger comments (names only for secrets, 201 on create, 422 per contracts/rest-api.md validation list) in `routers/api/v1/repo/environment.go`, and register swagger types in `routers/api/v1/swagger/repo.go` and `routers/api/v1/swagger/options.go`; run `make generate-swagger`
- [X] T032 [P] [US1] Add US1 strings (settings pages, not-found and fork messages) to `options/locale/locale_en-US.json`

**Checkpoint**: US1 independently testable. Environment secrets reach only their jobs. This is the MVP.

---

## Phase 4: User Story 2 - Required-reviewer approval with independent review (Priority: P1)

**Goal**: Jobs targeting an environment with reviewers are held until N distinct eligible reviewers approve. The triggering user, non-reviewers and the job token can never approve. One rejection rejects. Reviewers see commit, workflow and changes before deciding. Batch decisions run per-run checks.

**Independent Test**: One reviewer configured. Trigger a run: the job holds, the runner gets nothing, the trigger user and a write-access non-reviewer are refused, the configured reviewer approves, and the job runs with its secrets (quickstart scenarios 3, 4 and 10).

### Tests for User Story 2

- [X] T033 [P] [US2] Create `TestEvaluateDeployment` reviewer cases (self-review refused, non-reviewer with write refused, two team memberships count once, reviewer removed or access revoked stops counting, N=2 quorum, system user refused, untrusted run on protected env rejected) in `services/actions/deployment_test.go`
- [X] T034 [P] [US2] Add US2 subtests to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go`: held job not handed to `mockRunner`, approve releases with secrets, reject fails the job and skips `needs` dependents, run cancel moves deployment to `cancelled`
- [X] T035 [P] [US2] Add `pending_deployments` GET/POST, `approvals` GET and batch `decide` subtests (422 for ineligible, per-item results with `not_found` across repos, job token 403) to `TestAPIActionsEnvironment` in `tests/integration/api_actions_environment_test.go`

### Implementation for User Story 2

- [X] T036 [US2] Add reviewer configuration to `services/actions/environment.go`: replace reviewer rows and set `data-model.md` `ActionEnvironment.RequiredApprovals` with validation per `data-model.md` `ActionEnvironmentReviewer.UserID`, `ActionEnvironmentReviewer.TeamID` and the reviewer table's validation rules (≤ 10 rows, no duplicates, read access to Actions at save time); plus `CountEligibleReviewers` for the "fewer eligible reviewers than N" warning
- [X] T037 [US2] Extend `EvaluateDeployment` in `services/actions/deployment.go` with the reviewer gate: count distinct approving users who are still listed (directly or via `organization.IsUserInTeams`), still `CanRead(unit.TypeActions)`, are not the attempt's `TriggerUserID` and are not system users (research R9); reject untrusted runs targeting a protected environment with `data-model.md` `ActionDeployment.StatusReason` = `fork_not_allowed`. On release, set `data-model.md` `ActionDeploymentDecision.Counted` once for the approvals that made quorum
- [X] T038 [US2] Implement `ApproveDeployment`, `RejectDeployment` (comment per `data-model.md` `ActionDeploymentDecision.Comment`) and `CanDecide(ctx, doer, d) (bool, blockedReason)` with reasons `not_reviewer`, `self_review`, `already_approved`, `insufficient_eligible_reviewers` in `services/actions/deployment.go`; each decision writes a row of `data-model.md` `ActionDeploymentDecision.Kind` in its own transaction, rejection uses `UpdateDeploymentStatus(held → rejected)`, then calls `EmitJobsIfReadyByRun`
- [X] T039 [US2] Implement `DecideDeployments(ctx, doer, repo, env, ids, state, comment)` that runs the single-decision path per ID and returns per-ID `{ok, reason}`, with `not_found` for IDs outside the repo/environment (FR-021, research R17), in `services/actions/deployment.go`
- [X] T040 [US2] Move held deployments to `cancelled` with `UpdateDeploymentStatus` when a run or job is cancelled, in the run cancel path in `services/actions/clear_tasks.go` (FR-025)
- [X] T041 [US2] Re-evaluate held deployments of affected runs (`EmitJobsIfReadyByRun`) after environment rule changes, so tightened rules apply at release (Edge Case "Rules tightened while held"), in `services/actions/environment.go`
- [X] T042 [P] [US2] Add `DeploymentReviewRequested(ctx, repo, deployment, reviewers)` to the notifier interface and its fan-out/null implementations in `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`; call it from the emitter when a deployment first becomes `held` with reviewers, expanding team members, de-duplicating and excluding the trigger user (research R12)
- [X] T043 [P] [US2] Implement the in-app "Deployment review requested" notification (source `NotificationSourceDeployment`, `data-model.md` `Notification.DeploymentID`) in `services/uinotification/notify.go`
- [X] T044 [P] [US2] Implement the review-request email honouring `EmailNotificationsPreference != disabled` in `services/mailer/mail_deployment.go` (hook into `services/mailer/notify.go`), with template `templates/mail/repo/actions/deployment_review.tmpl` and preview data `templates/mail/repo/actions/deployment_review.devtest.yml`
- [X] T045 [US2] Add reviewer + N fields to the edit form and handler, using the protected-branch user/team search dropdown, and the "fewer eligible reviewers than N" warning, in `routers/web/repo/setting/environments.go` and `templates/repo/settings/actions_environment_edit.tmpl`; accept `reviewers` and `required_approvals` in the API `PUT` in `routers/api/v1/repo/environment.go`
- [X] T046 [US2] Add `deployments: ViewDeployment[]` to `ViewResponse.State.Run`, the JSON endpoint `GET /{owner}/{repo}/actions/runs/{run}/deployments/{id}` (commit, trigger user, jobs with this `DeploymentID`, workflow payloads as YAML, workflow-file diff and compare link against the last `released`-and-`succeeded` deployment's commit, or "first deployment"), and `approve` / `reject` POST handlers, in `routers/web/repo/actions/view.go`; register the routes behind the flag in `routers/web/web.go` (research R16, FR-019, FR-020)
- [X] T047 [P] [US2] Add the `ViewDeployment` type and defaults in `web_src/js/components/ActionRunView.ts`
- [X] T048 [US2] Add the held-deployment banner, "Waiting for approval" job label, and review panel (summary, read-only YAML, inline workflow diff, compare link, comment, Approve/Reject with reject requiring a comment, disabled buttons with `blockedReason` text) using `fetch-action.ts` in `web_src/js/components/RepoActionView.vue`, with locale keys passed through `templates/repo/actions/view_component.tmpl`
- [X] T049 [US2] Create the environment page handler (held deployments with checkboxes, batch decide POST flashing per-item results) in `routers/web/repo/actions/environment.go` with template `templates/repo/actions/environment.tmpl`; register routes in `routers/web/web.go`
- [X] T050 [P] [US2] Add API structs `PendingDeployment`, `ReviewPendingDeploymentsOption`, `Deployment`, `DeploymentReview`, `DeploymentDecisionsOption`, `DeploymentDecisionResult` (contracts/rest-api.md) in `modules/structs/actions_environment.go` and converters in `services/convert/actions_environment.go`
- [X] T051 [US2] Implement `GET/POST /actions/runs/{run}/pending_deployments`, `GET /actions/runs/{run}/approvals` and `POST /environments/{name}/deployments/decide` (V/R marks) in `routers/api/v1/repo/deployment.go`, register them in `routers/api/v1/api.go` and swagger in `routers/api/v1/swagger/repo.go` / `options.go`; run `make generate-swagger`
- [X] T052 [P] [US2] Add US2 strings (banner, panel, blocked reasons, notification, mail subject, environment page) to `options/locale/locale_en-US.json`
- [X] T053 [US2] Create `tests/e2e/actions-environments.test.ts` covering settings creation of an environment with one secret and one reviewer (SC-004) and the review panel approve/reject flow, using semantic locators and deterministic waits

**Checkpoint**: US1 and US2 work independently. Approval is genuinely independent (G6).

---

## Phase 5: User Story 3 - Complete audit trail for auditors (Priority: P1)

**Goal**: Every environment configuration change and deployment transition is in the audit log under `actions:environment` with actor, scope, environment, run, attempt, SHA and time, never with secret values. The repository keeps its own deployment history.

**Independent Test**: With audit recording on, run one approved deployment, one rejected deployment and one configuration change, then answer "who approved deployment X and which commit" from the audit log alone (quickstart scenario 8).

### Tests for User Story 3

- [X] T054 [P] [US3] Add an audit subtest to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go` asserting the expected `actions:environment:*` entries and metadata keys (`environment`, `deployment`, `run`, `attempt`, `sha`, `workflow`) for an approved and a rejected deployment, and that no secret value appears in any entry

### Implementation for User Story 3

- [X] T055 [US3] Record `actions:environment:create|update|delete`, `rule:update` (old/new summary without secrets), `secret:add|update|remove` and `variable:add|update|remove` (names only) via `services/audit` in `services/actions/environment.go`, `services/secrets/secrets.go` and `services/actions/variables.go`
- [X] T056 [US3] Record `deployment:request|hold|approve|reject|cancel|expire|start|complete` at each transition with the metadata from contracts/config-and-audit.md, using `RecordAs(ctx, user_model.NewActionsUser(), ...)` for system actors and `batch=true` for batch approvals, in `services/actions/deployment.go` (and the cancel path in `services/actions/clear_tasks.go`)
- [X] T057 [US3] Add deployment history to the environment page (environment, commit, workflow, trigger user, approvers or bypasser with justification, gate results, result, from `action_deployment` and `action_deployment_decision`) and median held duration per environment (SC-008) in `routers/web/repo/actions/environment.go` and `templates/repo/actions/environment.tmpl`
- [X] T058 [US3] Show the FR-037 warning (audit `RECORD_OUTPUT` disabled, or `RETENTION_DAYS` 1–89, read via `setting.AuditRecordEnabled()` / `setting.AuditRetentionPeriod()`) on the environment settings pages in `routers/web/repo/setting/environments.go`, in the API `warnings` field (admins only) in `routers/api/v1/repo/environment.go`, and on the admin dashboard in `templates/admin/dashboard.tmpl` when any environment exists
- [X] T059 [P] [US3] Add US3 strings (history columns, audit warnings, audit action templates if rendered from locale) to `options/locale/locale_en-US.json`

**Checkpoint**: US1–US3 (all P1) complete.

---

## Phase 6: User Story 4 - Branch and tag policies (Priority: P2)

**Goal**: Environments can be limited to branches and tags. Disallowed refs (including PR refs) fail at once, are never offered for approval and receive no secrets.

**Independent Test**: Policy allows `main` and tag `v*`. Runs from `feature/x` fail immediately, a `v1.2.0` tag run is allowed, a branch named `v1.2.0` and a PR ref are not (quickstart scenario 5).

### Tests for User Story 4

- [X] T060 [P] [US4] Add branch-policy cases to `TestEvaluateDeployment` in `services/actions/deployment_test.go`: exact and glob branch match, tag rule vs branch with the same name, `refs/pull/N/head` never matches, no rows allows everything

### Implementation for User Story 4

- [X] T061 [US4] Add branch-policy create/list/delete with validation per `data-model.md` `ActionEnvironmentBranchPolicy.Type` and `ActionEnvironmentBranchPolicy.Pattern` (pattern must compile with `glob.Compile(pattern, '/')`) in `services/actions/environment.go`
- [X] T062 [US4] Check the branch policy against `data-model.md` `ActionDeployment.Ref` when the deployment is created and again at release: branch rules only for `refs/heads/*`, tag rules only for `refs/tags/*`, anything else never matches; on failure set `rejected` with `ActionDeployment.StatusReason` = `branch_not_allowed` before ever entering `held`, and fail the job with the contracts/workflow-syntax.md message, in `services/actions/deployment.go`
- [X] T063 [US4] Add the branch/tag policy section and the "secrets but no branch policy" warning (D1) to `routers/web/repo/setting/environments.go` and `templates/repo/settings/actions_environment_edit.tmpl`
- [X] T064 [US4] Implement `GET/POST/DELETE /environments/{name}/deployment-branch-policies[/{id}]`, reject `protected_branches: true` with 422, and add the `no_branch_policy_with_secrets` warning in `routers/api/v1/repo/environment.go`; register routes in `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T065 [P] [US4] Add a branch-policy API subtest to `TestAPIActionsEnvironment` in `tests/integration/api_actions_environment_test.go`, and US4 strings to `options/locale/locale_en-US.json`

**Checkpoint**: Write access alone can no longer reach `production` secrets from an arbitrary branch.

---

## Phase 7: User Story 5 - Wait timer / soak window (Priority: P2)

**Goal**: A wait timer holds a deployment for a fixed time from when the job reached the environment. It combines with reviewers (both must pass). Held deployments expire after `PENDING_DEPLOYMENT_TIMEOUT` and survive `ABANDONED_JOB_TIMEOUT`.

**Independent Test**: Short timer, no reviewers: the job starts after `WaitUntil` passes and within one cron tick. In tests, move `WaitUntil` into the past and call the cron function directly instead of sleeping (quickstart scenario 6).

### Tests for User Story 5

- [X] T066 [P] [US5] Add `TestCancelAbandonedJobs` cases in `services/actions/clear_tasks_test.go` (create if absent): a `Blocked` job whose deployment is `held` is not cancelled after `ABANDONED_JOB_TIMEOUT`; other jobs still are
- [X] T067 [P] [US5] Add wait-timer cases to `TestEvaluateDeployment` in `services/actions/deployment_test.go` (timer pending + approval in, timer passed + approval missing), and a US5 subtest to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go` that sets `WaitUntil` in the past, runs the cron function and sees the job picked; plus an expiry case and cancel-during-wait case

### Implementation for User Story 5

- [X] T068 [US5] Validate and save `data-model.md` `ActionEnvironment.WaitTimerMinutes` in `services/actions/environment.go`; expose it in the settings form/template (`routers/web/repo/setting/environments.go`, `templates/repo/settings/actions_environment_edit.tmpl`) and API `wait_timer` (`routers/api/v1/repo/environment.go`)
- [X] T069 [US5] Set `data-model.md` `ActionDeployment.WaitUntil` from `.HeldAt` plus the timer when the deployment is created, and treat `now < WaitUntil` as a pending gate in `EvaluateDeployment` in `services/actions/deployment.go`
- [X] T070 [US5] Exclude jobs with `deployment_id != 0` whose deployment is `held` from `CancelAbandonedJobs` in `services/actions/clear_tasks.go` (research R10)
- [X] T071 [US5] Add `ProcessHeldDeployments(ctx)` in `services/actions/deployment.go`: emit runs whose `WaitUntil <= now`, and expire `held` deployments older than `setting.Actions.PendingDeploymentTimeout` (`held → expired`, `StatusReason` = `expired`, fail jobs, audit `deployment:expire`); register cron task `actions_environment_deployments` (`@every 1m`, only when actions and environments are enabled) in `services/cron/tasks_actions.go`
- [X] T072 [P] [US5] Show "Waiting for wait timer" with remaining time in the banner of `web_src/js/components/RepoActionView.vue` (field `waitUntil`), and add US5 strings and the cron task name to `options/locale/locale_en-US.json`

**Checkpoint**: SC-006 met by the 1-minute cron.

---

## Phase 8: User Story 6 - Re-running a deployment (Priority: P2)

**Goal**: A re-run is a new deployment that passes the current rules again, and the prompt links to the earlier attempt.

**Independent Test**: Approve a deployment, fail it, re-run: it is held again, the panel links to the previous deployment, and the re-run's trigger user cannot approve it. An unprotected environment proceeds at once (quickstart scenario 7).

### Tests for User Story 6

- [X] T073 [P] [US6] Add a US6 subtest to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go`: re-run of an approved, failed deployment is held again with `previous_deployment_id` set; re-run on an unprotected environment proceeds at once

### Implementation for User Story 6

- [X] T074 [US6] Reset `data-model.md` `ActionRunJob.DeploymentID` to 0 for re-run jobs and keep it for pass-through jobs in `cloneRunJobForAttempt` in `services/actions/rerun.go`
- [X] T075 [US6] When creating a deployment, set `data-model.md` `ActionDeployment.PreviousDeploymentID` to the latest earlier deployment for the same run and environment, in `services/actions/deployment.go`
- [X] T076 [US6] Fill `previousDeploymentLink` and "re-run of an approved attempt of the same commit" in the deployment JSON in `routers/web/repo/actions/view.go`, render it in the panel in `web_src/js/components/RepoActionView.vue`, and add strings to `options/locale/locale_en-US.json`

**Checkpoint**: 1.28 scope (US1–US6 plus the 1.28 API) complete.

---

## Phase 9: User Story 7 - External change-management gate (Priority: P3, 1.29)

**Goal**: An environment can call an external system through the webhook egress controls, with a signed notification and a single-use per-attempt callback credential.

**Independent Test**: Point a gate at a test receiver; the notification arrives signed; forged, replayed, stale and wrong-deployment callbacks are refused; a valid callback records a gate decision and (with other rules passed) releases the job.

### Tests for User Story 7

- [X] T077 [P] [US7] Add unit tests for signing and callback verification (missing, unknown, wrong deployment, replay, already decided) in `services/actions/deployment_gate_test.go`
- [X] T078 [P] [US7] Add a gate subtest to `TestAPIActionsEnvironment` in `tests/integration/api_actions_environment_test.go` with a local `httptest` receiver on the allow-list: signed delivery, 401/409 refusals with `gate:reject_callback` audit, 204 on success, gate approve without reviewer approval keeps the job held; a disallowed host is refused on save

### Implementation for User Story 7

- [X] T079 [US7] Save the gate with `data-model.md` `ActionEnvironment.GateURL` (checked with `egress.NewWebhookPolicy()` `CheckHost` and resolved host IPs on save) and `ActionEnvironment.GateSecret` (encrypted, write-only), in `services/actions/environment.go`; expose it in the settings form/template and API `external_gate` (URL only to admins, `url_configured` to readers)
- [X] T080 [US7] Implement gate delivery in `services/actions/deployment_gate.go`: on `held` with a gate, create a gate request storing `data-model.md` `ActionDeploymentGateRequest.TokenHash` and `.TokenSalt` for a 32-byte credential, send the contracts/external-gate.md payload signed with `X-Gitea-Signature-256` through `egress.NewWebhookPolicy().NewHTTPTransport()`, retry 3 times via `modules/queue`, and set `ActionDeploymentGateRequest.Outcome` to blocked/failed without releasing; audit `gate:request`
- [X] T081 [US7] Implement callback verification in order (hash lookup, deployment match, `Used` conditional update per `data-model.md` `ActionDeploymentGateRequest.Used`, held + unchanged attempt), record a decision of `data-model.md` `ActionDeploymentDecision.Kind` `gate_approve`/`gate_reject` with `.GateRequestID`, audit `gate:decide` or `gate:reject_callback`, never log the token, in `services/actions/deployment_gate.go`; add the external-gate check to `EvaluateDeployment` in `services/actions/deployment.go`
- [X] T082 [US7] Add the callback handler `POST /api/v1/actions/deployment-gates/callback` (bearer token, no `reqToken`, rate-limited) in `routers/api/v1/actions/deployment_gate.go`, register it in `routers/api/v1/api.go`, and run `make generate-swagger`
- [X] T083 [P] [US7] Add gate settings strings and "Waiting for external gate" to `options/locale/locale_en-US.json`

---

## Phase 10: User Story 8 - Organisation shared environments (Priority: P3, 1.29)

**Goal**: Organisation owners define environments inherited by repositories, optionally limited to selected repositories. A repository environment with the same name cannot weaken the organisation's rules.

**Independent Test**: Org `production` with a reviewer and branch policy; a repo job uses it. A repo `production` shadows it but both rule sets apply. A repo outside the selected list gets "not found". A repo admin who is not an owner cannot edit it.

### Tests for User Story 8

- [X] T084 [P] [US8] Add org cases to `TestEvaluateDeployment` in `services/actions/deployment_test.go` (shadowing: both branch policies must allow, both quorums, max wait timer) and an org subtest to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go` (inherit, restricted repo not found, org secret precedence)

### Implementation for User Story 8

- [X] T085 [US8] Extend `LookupEnvironmentForRepo` to fall back to the owner organisation's environment when the repo has none, honouring `data-model.md` `ActionEnvironment.RestrictRepos` and `ActionEnvironmentRepo.RepoID`, and add org environment CRUD (owner-only) in `services/actions/environment.go`
- [X] T086 [US8] Evaluate the shadowed organisation environment's rules in addition to the repository's (research R8) in `EvaluateDeployment` in `services/actions/deployment.go`, and overlay org environment secrets/variables under repo environment values in `services/actions/task.go`
- [X] T087 [US8] Add org settings handlers under `reqOrgOwnership` with a "Repository access" section in `routers/web/org/setting/environments.go`, templates `templates/org/settings/actions_environments.tmpl` and `templates/org/settings/actions_environment_edit.tmpl`, navbar entry in `templates/org/settings/navbar.tmpl`, and routes in `routers/web/web.go`
- [X] T088 [P] [US8] Record org-scoped audit entries for org environment changes in `services/actions/environment.go`, and add US8 strings to `options/locale/locale_en-US.json`

---

## Phase 11: User Story 9 - Break-glass by instance administrator (Priority: P3, 1.29)

**Goal**: An instance administrator can force-release one held deployment with a justification. Pending gates are marked bypassed, not deleted; branch policy, missing environment and fork rules cannot be bypassed.

**Independent Test**: As instance admin, bypass a held deployment with a justification: it runs, a bypass decision lists the bypassed gates, admins and reviewers are notified. A repo admin cannot see break-glass; a branch-policy rejection is not bypassable (409).

### Tests for User Story 9

- [X] T089 [P] [US9] Add a bypass subtest to `TestAPIActionsEnvironment` in `tests/integration/api_actions_environment_test.go`: repo admin 403, missing justification 422, branch/fork/env-missing rejection 409, success records a bypass decision with `bypassed_gates` and audit `deployment:bypass`

### Implementation for User Story 9

- [X] T090 [US9] Implement `BypassDeployment(ctx, admin, d, justification)` in `services/actions/deployment.go`: only `held` deployments, record a decision with `data-model.md` `ActionDeploymentDecision.Kind` = bypass, `.Comment` (justification) and `.BypassedGates`, release via `UpdateDeploymentStatus`, audit `deployment:bypass`, emit the run
- [X] T091 [US9] Add `DeploymentBypassed` to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`, with in-app notification in `services/uinotification/notify.go` and email in `services/mailer/mail_deployment.go` to repository admins and environment reviewers
- [X] T092 [US9] Add the `bypass` web handler (`ctx.Doer.IsAdmin`) and `canBypass` in `routers/web/repo/actions/view.go`, the Break glass button with justification modal in `web_src/js/components/RepoActionView.vue`, and the S-mark API `POST /actions/runs/{run}/deployments/{id}/bypass` in `routers/api/v1/repo/deployment.go` and `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T093 [P] [US9] Add break-glass strings to `options/locale/locale_en-US.json`

---

## Phase 12: User Story 10 - API access (Priority: P3; history API 1.29)

**Goal**: Automation lists environments, rules, pending deployments and history; reviewers decide via API with the same rules as the UI; the job token is always refused. Most endpoints were built in US1, US2, US4 and US9; this phase adds the history API and closes permission coverage.

**Independent Test**: As a reviewer PAT approve via API (audited as that user); as the job token every write/decision endpoint returns 403; as a read user, listings show names, URLs and rule summaries only.

### Tests for User Story 10

- [X] T094 [P] [US10] Add a permission matrix subtest to `TestAPIActionsEnvironment` in `tests/integration/api_actions_environment_test.go` covering every route from contracts/rest-api.md for read user, write user, repo admin, reviewer PAT and job token, plus flag-off 404

### Implementation for User Story 10

- [X] T095 [US10] Implement `GET /repos/{owner}/{repo}/deployments` (history, R mark, paginated with `X-Total-Count`, filter by environment) in `routers/api/v1/repo/deployment.go`, register it in `routers/api/v1/api.go`, and run `make generate-swagger`
- [X] T096 [US10] Audit every environment route in `routers/api/v1/api.go` against the R/A/V/W/S marks in contracts/rest-api.md and fix any missing `reqNotActionsUser()` or scope; confirm reviewer eligibility also refuses `ActionsUserID` in `services/actions/deployment.go`

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Formatting, linting, generated files and end-to-end validation.

- [X] T097 Run `make fmt` and `make lint-go`, fix findings in the touched Go files
- [X] T098 [P] Run `make lint-js lint-css lint-templates` and fix findings in `web_src/js/components/RepoActionView.vue`, `web_src/js/components/ActionRunView.ts` and the new templates
- [X] T099 [P] Run `make generate-swagger && make swagger-check` and commit the regenerated `templates/swagger/v1_json.tmpl`
- [X] T100 Run `make test-migration` and the single-test commands listed in `specs/001-deployment-environments/quickstart.md` (Automated checks table)
- [X] T101 Walk through the manual scenarios in `specs/001-deployment-environments/quickstart.md` and fix any deviation
- [X] T102 [P] Prepare the companion docs-repository PR for the `[actions] ENVIRONMENTS` and `PENDING_DEPLOYMENT_TIMEOUT` config cheat-sheet entries and the user docs (environments, reviewers, branch policy, "only custom branch policies are supported"), as required by `docs/development.md`; record the link in `specs/001-deployment-environments/plan.md`
- [X] T103 List deviations D1–D7 and the **[security review]** decisions from `specs/001-deployment-environments/research.md` (R7, R9) in the PR description for the scheduled security review

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: depends on Setup. Blocks all stories. T013 depends on T006–T011; T014 on T013.
- **US1 (Phase 3)**: depends on Foundational. It is the base for every other story (environment CRUD, deployment core, emitter step, secret overlay).
- **US2 (Phase 4)**: depends on US1.
- **US3 (Phase 5)**: depends on US1 for configuration events and on US2 for approve/reject/cancel events. Config auditing (T055) can start right after US1.
- **US4 (Phase 6)**, **US5 (Phase 7)**: depend on US1 only; they add gates to `EvaluateDeployment`. Their UI tasks edit the same settings files as US2, so serialise those edits.
- **US6 (Phase 8)**: depends on US1; its user-visible prompt link depends on US2's panel (T048).
- **US7, US8, US9 (1.29)**: depend on US2 (held deployments, decisions) and US3 (audit). Independent of each other.
- **US10 (Phase 12)**: depends on the endpoints from US1, US2, US4 and US9.
- **Polish**: after the stories in the release being shipped.

### Story order

```text
Setup → Foundational → US1 ─┬─ US2 ─┬─ US3 ─┬─ US7 (1.29)
                            │       │       ├─ US8 (1.29)
                            ├─ US4  │       └─ US9 (1.29) ─ US10
                            ├─ US5  └─ US6 (panel link)
                            └─ US6 (rerun core)
```

### Within each story

- Tests first; they must fail before implementation.
- Models (Foundational) → services (`services/actions/*.go`) → routers → templates/Vue → locale.
- `services/actions/deployment.go` and `services/actions/environment.go` are touched by most stories: tasks editing them are never marked [P] with each other.

### Parallel Opportunities

- Setup: T003 alongside T002.
- Foundational: T004–T012, T015 and T016 are in different files and run in parallel; T013 then T014 follow.
- US1: T017, T018, T025, T027, T029, T032 in parallel; then services T019–T024 in order; then routers.
- US2: T033–T035 in parallel; T042, T043, T044, T047, T050, T052 in parallel once T038 exists.
- After US1: US4 and US5 service work can run in parallel with US2 if settings-file edits are coordinated.
- 1.29: US7, US8 and US9 can proceed in parallel by different developers.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T017 TestActionsEnvironment US1 subtests in tests/integration/actions_environment_test.go"
Task: "T018 TestAPIActionsEnvironment CRUD subtests in tests/integration/api_actions_environment_test.go"

# Independent files together:
Task: "T025 Environment forms in services/forms/repo_form.go"
Task: "T027 Settings templates in templates/repo/settings/actions_environments.tmpl and actions_environment_edit.tmpl"
Task: "T029 API structs in modules/structs/actions_environment.go"
Task: "T032 Locale strings in options/locale/locale_en-US.json"
```

## Parallel Example: User Story 2

```bash
Task: "T033 TestEvaluateDeployment reviewer cases in services/actions/deployment_test.go"
Task: "T034 US2 integration subtests in tests/integration/actions_environment_test.go"
Task: "T035 pending_deployments API subtests in tests/integration/api_actions_environment_test.go"
# After T038:
Task: "T043 In-app notification in services/uinotification/notify.go"
Task: "T044 Review email in services/mailer/mail_deployment.go"
Task: "T047 ViewDeployment type in web_src/js/components/ActionRunView.ts"
Task: "T050 Deployment API structs in modules/structs/actions_environment.go"
```

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Phase 1 Setup and Phase 2 Foundational.
2. Phase 3 US1: environment-scoped secrets with no protection rules.
3. **Stop and validate** with T017/T018 and quickstart scenarios 1, 2 and 9. This alone resolves the "shared secrets" audit finding.

### Incremental delivery

1. US1 → MVP.
2. US2 → independent human approval (G2, G6).
3. US3 → audit trail (G3). Ships together with US1/US2 because all three are P1.
4. US4, US5, US6 → the rest of 1.28, behind `[actions] ENVIRONMENTS`.
5. 1.29: US7, US8, US9, then the US10 history API.

### Parallel team strategy

After US1: developer A on US2 then US3, developer B on US4 and US5 services, developer C on US6 and the e2e test. In 1.29, one developer each on US7, US8 and US9.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- Every task respects `AGENTS.md`: copyright year on new `.go` files, few same-line comments, only `locale_en-US.json`, `make fmt` after Go edits.
- Commit after each task or logical group, using Conventional Commits with an `Assisted-by` trailer.
- Avoid adding code for theoretical edge cases (environment renames are refused, not handled).

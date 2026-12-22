---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing, Constitution Check "Tests" gate) and quickstart.md ("Automated checks") name the exact test files to produce. Following `AGENTS.md`, tests are kept to the fewest and fastest: unit tests for pure logic (parser, release rule, eligibility, ref policy, signing), one integration file per surface (`tests/integration/actions_environment_test.go` for web/job, `tests/integration/api_actions_environment_test.go` for API), one e2e file. Each story extends those files with subtests instead of adding new files.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

**Before starting any task**: read the `docs/` guides for the areas touched, as required by `AGENTS.md` (`guidelines-backend.md` for Go, `guidelines-frontend.md` for TS/CSS/Vue, both for templates, `testing.md` for tests, `development.md` for config options and migrations). Run `make fmt` after `.go` edits and `make generate-swagger` after API changes.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US8)
- Constrained fields cite `data-model.md` as `Entity.field`; the constraint is defined there and not repeated here

## Path Conventions

Gitea monolith at repository root: `modules/` → `models/` → `services/` → `routers/`, plus `templates/`, `web_src/js/`, `options/locale/`, `tests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag and workflow syntax, which every later phase reads

- [X] T001 Add `EnableEnvironments bool` (ini key `ENABLE_ENVIRONMENTS`, default `false`) to the Actions settings struct in modules/setting/actions.go (research.md R17)
- [X] T002 [P] Document `ENABLE_ENVIRONMENTS` in the `[actions]` section of custom/conf/app.example.ini, one short line stating it enables deployment environments and is off by default
- [X] T003 [P] Add `RawEnvironment yaml.Node \`yaml:"environment,omitempty"\`` to `Job` in modules/actions/jobparser/model.go, copy it in `Clone()`, and add a method returning the name for both `environment: name` and `environment: {name, url}` forms (`url` parsed and ignored) per contracts/workflow-syntax.md and research.md R2
- [X] T004 Evaluate the environment name with the `github`, `inputs`, `vars` and `matrix` contexts at the same point `runs-on` is interpolated in modules/actions/jobparser/jobparser.go, leaving unresolved expressions as-is so the gate treats them as undefined (R2)
- [X] T005 [P] Add `TestJobParserEnvironment` (scalar form, mapping form, matrix-interpolated name, absent key) in modules/actions/jobparser/jobparser_test.go

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, migration, job-row column, and the single gate check point in the job emitter (research.md R1, R5, R6, R20). Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T006 [P] Create `ActionEnvironment` and `ActionEnvironmentReviewer` XORM models, registered with `db.RegisterModel`, in models/actions/environment.go with fields, indexes and unique constraints per data-model.md `ActionEnvironment.OwnerID`, `ActionEnvironment.RepoID`, `ActionEnvironment.Name`, `ActionEnvironment.LowerName`, `ActionEnvironment.URL`, `ActionEnvironment.RequiredApprovals`, `ActionEnvironment.WaitTimerMinutes`, `ActionEnvironment.BranchPatterns`, `ActionEnvironment.TagPatterns`, `ActionEnvironment.RefPolicyEnabled`, `ActionEnvironment.GateURL`, `ActionEnvironment.GateSecretEncrypted`, `ActionEnvironmentReviewer.EnvironmentID`, `ActionEnvironmentReviewer.UserID`, `ActionEnvironmentReviewer.TeamID`; add queries `GetRepoEnvironmentByName(ctx, repoID, name)` (case-insensitive via `LowerName`), `FindEnvironments` (paginated, `id` tie-breaker), `GetEnvironmentReviewers`, `ReplaceEnvironmentReviewers`, and `HasProtectionRules()` on the struct
- [X] T007 [P] Create `ActionEnvironmentSecret` and `ActionEnvironmentVariable` models in models/actions/environment_secret.go per data-model.md `ActionEnvironmentSecret.EnvironmentID`, `ActionEnvironmentSecret.Name`, `ActionEnvironmentSecret.Data`, `ActionEnvironmentSecret.Description`, `ActionEnvironmentVariable.EnvironmentID`, `ActionEnvironmentVariable.Name`, `ActionEnvironmentVariable.Data`, `ActionEnvironmentVariable.Description`; encrypt/decrypt `Data` with `modules/secret` and `setting.SecretKey` like models/secret/secret.go; add list (names, descriptions, timestamps only), upsert, delete-by-name, `GetEnvironmentSecretsDecrypted(ctx, envID) map[string]string`, `GetEnvironmentVariablesMap(ctx, envID) map[string]string`, and delete-all-by-environment (research.md R3)
- [X] T008 [P] Create `ActionDeployment` with `DeploymentStatus`, `GateState` and `ReleaseReason` int enums (each with `String()` matching the API strings in contracts/rest-api.md and an `IsDone()` on status) in models/actions/deployment.go per data-model.md `ActionDeployment.RepoID`, `ActionDeployment.EnvironmentID`, `ActionDeployment.EnvironmentName`, `ActionDeployment.EnvironmentOwnerID`, `ActionDeployment.RunID`, `ActionDeployment.RunAttemptID`, `ActionDeployment.JobID`, `ActionDeployment.Attempt`, `ActionDeployment.CommitSHA`, `ActionDeployment.Ref`, `ActionDeployment.TriggerUserID`, `ActionDeployment.IsRerun`, `ActionDeployment.Status`, `ActionDeployment.RequiredApprovals`, `ActionDeployment.WaitUntil`, `ActionDeployment.GateState`, `ActionDeployment.GateTokenHash`, `ActionDeployment.GateTokenSalt`, `ActionDeployment.GateTokenLastEight`, `ActionDeployment.GateTokenUsed`, `ActionDeployment.ReleaseReason`, `ActionDeployment.FailureReason`, `ActionDeployment.Version`, `ActionDeployment.Created`, `ActionDeployment.Updated`, `ActionDeployment.Released`, `ActionDeployment.Stopped`; add `GetDeploymentByJobID`, `GetDeploymentByID` (repo-scoped), `FindDeploymentsOptions` (repo, environment, status, run, attempt; `id DESC`), `GetLastSucceededDeployment(ctx, repoID, envID)`, and `TransitionDeployment(ctx, id, from, to DeploymentStatus, cols...) (bool, error)` implemented as a conditional `UPDATE ... WHERE id=? AND status=?` that also bumps `Version` (research.md R8; no `ForUpdate`)
- [X] T009 [P] Create `ActionDeploymentDecision` with a `DecisionKind` enum in models/actions/deployment_decision.go per data-model.md `ActionDeploymentDecision.DeploymentID`, `ActionDeploymentDecision.Kind`, `ActionDeploymentDecision.UserID`, `ActionDeploymentDecision.Comment`, `ActionDeploymentDecision.Created`; add `InsertDecision` (treat a unique-index conflict as "already recorded", not an error) and `GetDecisionsByDeploymentIDs` for batch loading
- [X] T010 [P] Add `EnvironmentName` to `ActionRunJob` in models/actions/run_job.go per data-model.md `ActionRunJob.EnvironmentName`
- [X] T011 Add migration `AddDeploymentEnvironments` in modelmigration/v29/v370.go creating the six tables and the `action_run_job.environment_name` column with frozen copies of the structs from T006–T010, and register `newMigration(370, "Add deployment environments", v29.AddDeploymentEnvironments)` in modelmigration/migrations.go (depends on T006–T010)
- [X] T012 [P] Add a migration test in modelmigration/v29/v370_test.go following v369_test.go (tables exist, existing `action_run_job` rows get `environment_name = ''`)
- [X] T013 [P] Add fixtures models/fixtures/action_environment.yml, action_environment_reviewer.yml, action_environment_secret.yml, action_environment_variable.yml, action_deployment.yml and action_deployment_decision.yml (empty lists where unused) and add them to the fixture list used by models/actions and services/actions `main_test.go` if fixtures are listed explicitly there

### Job creation hand-off (R1)

- [X] T014 In `insertRunJob` in services/actions/run.go set `EnvironmentName` from the parsed job and, when `setting.Actions.EnableEnvironments` is on and the name is non-empty, create the job as Blocked (Pending if it has `needs`) instead of Waiting, so only the emitter can release it (R1)
- [X] T015 [P] In `ApproveRuns` in services/actions/approve.go leave environment jobs Blocked instead of moving them to Waiting when the flag is on, and emit the run afterwards so the gate evaluates them (R1)
- [X] T016 [P] In services/actions/rerun.go copy `EnvironmentName` in `cloneRunJobForAttempt` and leave environment jobs Blocked when the flag is on so the rerun creates a new deployment for the new job row (R1, R5, FR-023)
- [X] T017 [P] Reject `environment:` on a reusable-workflow caller job with a clear invalid-workflow error where caller jobs are expanded in services/actions/reusable_workflow.go (R2)

### Gate check point (R1, R5, R6)

- [X] T018 Create `evaluateEnvironmentGate(ctx, run, attempt, job)` in services/actions/environment_gate.go that, when the flag is on and `job.EnvironmentName != ""`: resolves the environment through one `resolveEnvironment` function (repository only for now; US8 adds the org fallback there); fails the job with summary "Environment `X` is not defined for this repository" via `upsertJobErrorSummary` when unresolved, without a deployment row; for fork PR runs that are not `pull_request_target` records a `policy_failed` deployment and fails the job (R6); otherwise inserts the `ActionDeployment` snapshot (data-model.md `ActionDeployment.TriggerUserID` from `ActionRunAttempt.TriggerUserID`, `ActionDeployment.IsRerun` when attempt > 1, `ActionDeployment.Ref` from `run.Ref`) once per job (re-entry finds the existing row via `GetDeploymentByJobID`); and evaluates a pure `isReleasable(env, deployment, now, approvalCount) bool` implementing the data-model.md "Release rule" (environment without rules → released immediately). Returns whether the job may move to Waiting. Leave hooks (`checkRefPolicy`, reviewer count, timer, gate state) as small separate functions that later stories fill in
- [X] T019 Call `evaluateEnvironmentGate` from `jobStatusResolver.resolve()` in services/actions/job_emitter.go after the runs-on/concurrency failure checks and before `PrepareToStartJobWithConcurrency`; keep the job Blocked when held, and mark the job Failure/Cancelled when the deployment reached a terminal state, inside the existing transaction (R1)
- [X] T020 Create a notifier implementing `WorkflowJobStatusUpdate` in services/actions/deployment_notifier.go and register it in services/actions/init.go: when a job with a deployment reaches a done status, set `released` → `succeeded`/`failed`/`cancelled` and `awaiting` → `cancelled` through `TransitionDeployment`, setting `Stopped` (R20)
- [X] T021 [P] Add locale keys for the job error summaries (undefined environment, fork PR, policy failure, rejected, expired, environment missing, gate delivery failed) under `actions.environments.*` in options/locale/locale_en-US.json
- [X] T022 [P] Add `TestEnvironmentReleaseRule` (table test of `isReleasable` for no rules, approvals below/at N, timer pending/elapsed, gate pending/approved) in services/actions/environment_gate_test.go

**Checkpoint**: Environment jobs are held and released by the emitter; no story-specific behavior yet

---

## Phase 3: User Story 1 - Environment-scoped secrets (Priority: P1) 🎯 MVP

**Goal**: Repository admins manage environments with write-only secrets and variables; only the job targeting an environment receives them, with precedence over repository/org values. Undefined environments and fork PRs fail.

**Independent Test**: quickstart.md scenario 1 — two environments with differently valued `DB_PASSWORD`, one job per environment plus one without; each gets only its own value; `prodution` fails; fork PR fails; values never shown.

### Tests for User Story 1

- [X] T023 [P] [US1] Create `TestActionsEnvironment` in tests/integration/actions_environment_test.go using the mock runner, with subtests: secret isolation and precedence (env value overrides repo secret of same name; job without environment gets none), undefined environment fails with the name in the summary, fork PR job fails without secrets, flag off runs the job with repository secrets only; enable the flag with `test.MockVariableValue(&setting.Actions.EnableEnvironments, true)`
- [X] T024 [P] [US1] Add `TestAPIActionsEnvironment` in tests/integration/api_actions_environment_test.go covering environment PUT/GET/DELETE, secret PUT/list (no data field returned), variable CRUD, 403 for a non-admin writer, and 404 when the flag is off

### Implementation for User Story 1

- [X] T025 [US1] Merge the released environment's secrets over `GetSecretsOfTask` and its variables over a per-job copy of `GetVariablesOfRun` in `buildRunnerTask` in services/actions/task.go; when the job has `EnvironmentName` and the flag is on but no `released` deployment exists, refuse the task and fail the job (R1 defense in depth, R4)
- [X] T026 [US1] Create services/actions/environment.go with `CreateEnvironment`, `UpdateEnvironment` (name, URL), `DeleteEnvironment` and secret/variable create/update/delete, validating data-model.md `ActionEnvironment.Name` (allowed characters and length; case-insensitive uniqueness via `ActionEnvironment.LowerName`), `ActionEnvironment.URL`, `ActionEnvironment.OwnerID`/`ActionEnvironment.RepoID` (exactly one set), `ActionEnvironmentSecret.Name` and `ActionEnvironmentVariable.Name` (reuse services/secrets validation), `ActionEnvironmentSecret.Data`, `ActionEnvironmentSecret.Description`; `DeleteEnvironment` cascades reviewers, secrets and variables in one `db.WithTx` and moves awaiting deployments to `error` with `ActionDeployment.FailureReason` `environment_missing`, then emits the affected runs
- [X] T027 [P] [US1] Create API structs `Environment`, `EnvironmentList`, `CreateOrUpdateEnvironmentOption`, `EnvironmentProtectionRule`, `EnvironmentReviewer`, `DeploymentBranchPolicy`, `ExternalGateOption`, `Deployment`, `DeploymentDecision`, `PendingDeployment`, `ReviewPendingDeploymentsOption`, `ReviewDeploymentOption`, `BatchReviewDeploymentsOption`, `BatchReviewResult` and `BreakGlassOption` in modules/structs/action_environment.go matching contracts/rest-api.md (all shapes defined now; stories wire their fields)
- [X] T028 [P] [US1] Create `ToEnvironment` (never including the gate secret) in services/convert/action_environment.go; reuse existing secret and variable converters for environment secrets/variables
- [X] T029 [US1] Implement repository environment, environment-secret and environment-variable handlers in routers/api/v1/repo/action_environment.go per contracts/rest-api.md (PUT returns 200; secret PUT 201/204), with swagger comments
- [X] T030 [US1] Register the routes from T029 under `/repos/{owner}/{repo}/environments` in routers/api/v1/api.go only when `setting.Actions.EnableEnvironments` is on, with repo-admin checks for writes and Actions-unit read for reads; add option/response swagger types in routers/api/v1/swagger/options.go and routers/api/v1/swagger/action.go; run `make generate-swagger`
- [X] T031 [US1] Create shared settings handlers (list, new, edit-general, delete, secret add/delete, variable add/edit/delete) for repository scope in routers/web/shared/actions/environments.go, following routers/web/shared/actions/variables.go
- [X] T032 [P] [US1] Create templates/shared/actions/environment_list.tmpl and templates/shared/actions/environment_edit.tmpl with the General, Secrets (reusing the `templates/shared/secrets/add_list.tmpl` pattern), Variables (reusing `templates/shared/variables/variable_list.tmpl`) and Danger zone sections per contracts/web-ui.md; include them from templates/repo/settings/actions.tmpl by `PageType`
- [X] T033 [US1] Register `/{owner}/{repo}/settings/actions/environments[/{name}]` routes in routers/web/web.go next to secrets/variables, only when the flag is on, and add the navbar entry inside the Actions `<details>` block of templates/repo/settings/navbar.tmpl
- [X] T034 [P] [US1] Add settings UI locale keys under `repo.settings.environments.*` in options/locale/locale_en-US.json

**Checkpoint**: US1 is fully functional — environments with secrets/variables, isolation, precedence, undefined and fork failures

---

## Phase 4: User Story 2 - Required-reviewer approval (Priority: P1)

**Goal**: Environments can require N approvals from users/teams; eligible reviewers are mailed and approve or reject from the run page, the environment page (batch) or the API.

**Independent Test**: quickstart.md scenario 2 — N=1 from `release-approvers`; self-approval and non-reviewer approval refused; reviewer approval releases the job; batch approval records each and skips ineligible.

### Tests for User Story 2

- [X] T035 [P] [US2] Add `TestEnvironmentReviewerEligibility` in services/actions/deployment_review_test.go (configured user, via team, trigger user refused, writer-not-reviewer refused, inactive/blocked refused, duplicate approval counts once, removed reviewer no longer counts)
- [X] T036 [P] [US2] Add an approval subtest to `TestActionsEnvironment` in tests/integration/actions_environment_test.go: job held and not fetchable by the runner, trigger-user approval refused, reviewer approval releases, rejection fails the job and its dependents, batch review from the environment page reports a skipped run
- [X] T037 [P] [US2] Add pending-deployments subtests to `TestAPIActionsEnvironment` in tests/integration/api_actions_environment_test.go: `GET/POST .../actions/runs/{run}/pending_deployments` (403 for the trigger user), `POST .../actions/deployments/{id}/review`, `POST .../actions/deployments/review` returning reviewed/skipped
- [X] T038 [P] [US2] Create tests/e2e/actions-environment.test.ts: a reviewer opens a held run, sees the "Deployments awaiting review" panel and approves it, using semantic locators

### Implementation for User Story 2

- [X] T039 [US2] Add reviewer rule validation to `UpdateEnvironment` in services/actions/environment.go per data-model.md `ActionEnvironment.RequiredApprovals` and `ActionEnvironmentReviewer.UserID`/`ActionEnvironmentReviewer.TeamID` (at most 20 entries; teams only from the owning organisation; user-owned repositories allow only user reviewers, R7)
- [X] T040 [US2] Create services/actions/deployment_review.go with `IsEligibleReviewer(ctx, env, deployment, user)` (R7), `CountEligibleApprovals`, `NoEligibleReviewerLeft`, `ReviewDeployment(ctx, doer, deployment, approve bool, comment)` returning typed errors for trigger user, not a reviewer and not awaiting (R8: approve inserts the decision then emits the run; reject uses `TransitionDeployment` awaiting→rejected and fails the job), and `ReviewDeployments(ctx, doer, ids, approve, comment) (reviewed, skipped)` checking and recording each individually (FR-019); store comments per data-model.md `ActionDeploymentDecision.Comment`
- [X] T041 [US2] Fill the reviewer condition in `isReleasable` and pass `CountEligibleApprovals` from `evaluateEnvironmentGate` in services/actions/environment_gate.go, reading the environment's current `ActionEnvironment.RequiredApprovals` (data-model.md) at release time
- [X] T042 [P] [US2] Create services/mailer/mail_deployment.go with `SendDeploymentReviewMail` following `SendRepoTransferNotifyMail` (one render per language, `IsMailable()`, Actions email preference, eligible reviewers only, trigger user excluded), plus templates/mail/repo/actions/deployment_review.tmpl and templates/mail/repo/actions/deployment_review.devtest.yml (R15)
- [X] T043 [US2] Send the review mail after the transaction when `evaluateEnvironmentGate` first creates an `awaiting` deployment with reviewers, in services/actions/environment_gate.go (call through the existing notify/mailer indirection used by services/actions to keep the dependency direction)
- [X] T044 [US2] Add the Required reviewers section (user/team dropdown search reused from collaborators/teams, required count N) to templates/shared/actions/environment_edit.tmpl and its POST handler in routers/web/shared/actions/environments.go
- [X] T045 [US2] Wire `reviewers`/`required_approvals` into the PUT handler in routers/api/v1/repo/action_environment.go and the `required_reviewers` protection rule into `ToEnvironment` in services/convert/action_environment.go; add `ToDeployment` and `ToPendingDeployments` to services/convert/action_environment.go
- [X] T046 [US2] Implement `GET/POST /repos/{o}/{r}/actions/runs/{run}/pending_deployments`, `POST .../actions/deployments/{id}/review` and `POST .../actions/deployments/review` in routers/api/v1/repo/action_environment.go with the error semantics in contracts/rest-api.md; register routes in routers/api/v1/api.go; run `make generate-swagger`
- [X] T047 [US2] Add `Deployments []*ViewDeployment` (fields per contracts/web-ui.md, excluding rerun/rollback and break-glass fields added later) to the view response and a `POST {run}/deployments/review` handler in routers/web/repo/actions/view.go, including `previousDeployment {sha, compareLink}` from `GetLastSucceededDeployment` (R16); register the route in routers/web/web.go
- [X] T048 [P] [US2] Add `ViewDeployment` types in web_src/js/modules/gitea-actions.ts
- [X] T049 [US2] Create web_src/js/components/ActionRunDeployments.vue (per-environment panel with commit, workflow, trigger user, approvals x/N, compare link or "no previous deployment", Approve/Reject with comment, `reviewBlockedReason`, `noEligibleReviewerLeft` notice) posting through `fetch-action.ts`; mount it above the job list in web_src/js/components/RepoActionView.vue and show "Waiting for deployment approval to `X`" for Blocked jobs with an awaiting deployment
- [X] T050 [US2] Create routers/web/repo/actions/environments.go (list with latest state; per-environment page with pending deployments, viewer eligibility per row, batch review POST reporting reviewed/skipped in a flash, paginated history) and register `/{owner}/{repo}/actions/environments[/{name}]` in routers/web/web.go when the flag is on
- [X] T051 [P] [US2] Create templates/repo/actions/environments.tmpl and templates/repo/actions/environment.tmpl (batch confirmation lists each deployment's own commit) and add an "Environments" link on the Actions list page template in templates/repo/actions/
- [X] T052 [US2] Show the number of held deployments that will fail in the delete confirmation in templates/shared/actions/environment_edit.tmpl
- [X] T053 [P] [US2] Add locale keys for the review panel, environment pages and mail under `actions.environments.*` and `mail.actions.deployment_*` in options/locale/locale_en-US.json

**Checkpoint**: US1 and US2 work independently; the P1 deployment flow is complete except audit

---

## Phase 5: User Story 3 - Audit trail for deployments (Priority: P1)

**Goal**: Every environment and deployment event writes exactly one `actions:environment:*` audit entry with actor, scope and deployment fields, never secret values or tokens.

**Independent Test**: quickstart.md scenario 3 — full lifecycle plus a rejection; filter by `actions:environment` and `run_id`; entries for request, approve, complete; secret entries contain names only.

### Tests for User Story 3

- [X] T054 [P] [US3] Add `TestEnvironmentAudit` in services/actions/environment_audit_test.go asserting one entry per event for create, secret add, request, approve, reject and complete, with the deployment metadata keys from contracts/audit-events.md and no secret value in any field

### Implementation for User Story 3

- [X] T055 [US3] Define every action in contracts/audit-events.md (`actions:environment:create` … `actions:environment:deployment:complete`) with message templates using only the listed metadata keys in models/audit/action.go
- [X] T056 [US3] Create services/actions/environment_audit.go with `recordEnvironmentEvent(ctx, doer, env, action, extra)` and `recordDeploymentEvent(ctx, actor, deployment, action, extra)` using `audit.RecordScopedByID`, filling the "Deployment fields" metadata from contracts/audit-events.md and the scope rules there (R14)
- [X] T057 [US3] Record create/update/delete/protection:update and secret/variable add/update/remove events (names only) in services/actions/environment.go
- [X] T058 [US3] Record `deployment:request` (including `policy_failed`) in services/actions/environment_gate.go, `deployment:approve`/`deployment:reject` in services/actions/deployment_review.go (only when a decision row was inserted or a transition succeeded), and `deployment:complete` with result and reason in services/actions/deployment_notifier.go and wherever the gate moves a deployment to a terminal state (actor `user_model.NewActionsUser()` for system transitions)
- [X] T059 [P] [US3] Add a note on the environment list page in templates/shared/actions/environment_list.tmpl that deployment audit needs `[audit] RECORD_OUTPUT` and sufficient `RETENTION_DAYS`, with its locale key in options/locale/locale_en-US.json

**Checkpoint**: P1 slice (US1–US3) complete and shippable behind the flag

---

## Phase 6: User Story 4 - Wait timers and branch policies (Priority: P2)

**Goal**: Environments restrict deployments to branch/tag patterns and can impose a wait timer running in parallel with reviewers; held deployments can be cancelled and expire after 30 days.

**Independent Test**: quickstart.md scenario 4 — `feature/x` fails at once with nobody mailed; a `main` run approved at minute 0 starts no earlier than the timer; cancelling a held run marks the deployment `cancelled`.

### Tests for User Story 4

- [X] T060 [P] [US4] Add `TestEnvironmentRefPolicy` in services/actions/environment_gate_test.go (branch glob match, tag match, `refs/pull/N/head` matches neither, policy enabled with empty tag list rejects tags, policy disabled allows all)
- [X] T061 [P] [US4] Add a timer/policy subtest to `TestActionsEnvironment` in tests/integration/actions_environment_test.go: disallowed ref fails with `policy_failed`; with an approval, the job stays held until `WaitUntil` is moved into the past in the DB and the timer sweep runs (no sleeping); cancelling the run marks the deployment `cancelled`; an abandoned-jobs sweep does not cancel a held job

### Implementation for User Story 4

- [X] T062 [US4] Implement `checkRefPolicy` with `modules/glob` in services/actions/environment_gate.go per data-model.md `ActionEnvironment.BranchPatterns`, `ActionEnvironment.TagPatterns` and `ActionEnvironment.RefPolicyEnabled`; on mismatch record `policy_failed`, fail the job with a summary naming the policy, and notify nobody (R10)
- [X] T063 [US4] Set data-model.md `ActionDeployment.WaitUntil` from `ActionEnvironment.WaitTimerMinutes` when the deployment is created and fill the timer condition in `isReleasable` in services/actions/environment_gate.go
- [X] T064 [US4] Create services/actions/deployment_timers.go with `ProcessEnvironmentTimers(ctx)`: emit runs whose awaiting deployments have `WaitUntil <= now`; move awaiting deployments older than 30 days (data-model.md `ActionDeployment.Created`) to `expired` via `TransitionDeployment` and fail the job; reconcile deployments whose job is done but state is still `released`/`awaiting` (R9, R20)
- [X] T065 [US4] Register `actions_environment_timers` `@every 15s` calling `ProcessEnvironmentTimers` in services/cron/tasks_actions.go, only when the flag is on (R9)
- [X] T066 [P] [US4] Exclude jobs with an `awaiting` deployment from `CancelAbandonedJobs` in services/actions/clear_tasks.go (R9)
- [X] T067 [US4] Add `CancelDeployment(ctx, doer, deployment)` (awaiting→cancelled, job Cancelled, emit run) in services/actions/deployment_review.go; expose `POST /repos/{o}/{r}/actions/deployments/{id}/cancel` in routers/api/v1/repo/action_environment.go (route in routers/api/v1/api.go, `make generate-swagger`) and `canCancel` plus a cancel action in routers/web/repo/actions/view.go and web_src/js/components/ActionRunDeployments.vue
- [X] T068 [US4] Validate `ActionEnvironment.WaitTimerMinutes` and the ref patterns (data-model.md) in `UpdateEnvironment` in services/actions/environment.go; add the Wait timer and Deployment refs sections (toggle, branch patterns, tag patterns, branch-protection help note) to templates/shared/actions/environment_edit.tmpl and routers/web/shared/actions/environments.go; wire `wait_timer` and `deployment_branch_policy` into the PUT handler in routers/api/v1/repo/action_environment.go and the `wait_timer` rule into `ToEnvironment` in services/convert/action_environment.go
- [X] T069 [P] [US4] Show "timer remaining" in the review panel (`waitUntil`) in web_src/js/components/ActionRunDeployments.vue and on the pending list in templates/repo/actions/environment.tmpl; add locale keys in options/locale/locale_en-US.json

**Checkpoint**: US4 works independently of US5–US8

---

## Phase 7: User Story 5 - Re-running a deployment (Priority: P2)

**Goal**: A re-run is a new deployment attempt that re-evaluates every rule; reviewers see it is a re-run, who requested it, the original approvers, and a rollback diff when re-deploying an older commit.

**Independent Test**: quickstart.md scenario 5 — approve and fail a deployment, re-run as `dana`; it is held again, shows "re-run requested by dana" and the original approvers, and `dana` cannot approve.

### Tests for User Story 5

- [X] T070 [P] [US5] Add a rerun subtest to `TestActionsEnvironment` in tests/integration/actions_environment_test.go: after an approved, failed deployment, rerunning the job creates a new held deployment with no approvals, its `TriggerUserID` is the rerun requester, and that user's approval is refused

### Implementation for User Story 5

- [X] T071 [US5] Add `GetPreviousAttemptDeployment(ctx, runID, workflowJobID, attempt)` in models/actions/deployment.go returning the most recent earlier-attempt deployment of the same workflow job
- [X] T072 [US5] Fill `isRerun`, `rerunRequestedBy` and `originalApprovers` from `GetPreviousAttemptDeployment` and its decisions, and set `previousDeployment.isRollback` with the reverse compare link when the deployed commit is an ancestor-older commit than the last successful one, in routers/web/repo/actions/view.go (R16)
- [X] T073 [US5] Render the re-run banner, original approvers and rollback label in web_src/js/components/ActionRunDeployments.vue, extend types in web_src/js/modules/gitea-actions.ts, and add locale keys in options/locale/locale_en-US.json

**Checkpoint**: P2 slice (US4–US5) complete

---

## Phase 8: User Story 6 - External change-management gate (Priority: P3)

**Goal**: An environment can notify an external service with a signed request carrying a one-time callback token; the service approves or rejects via an unauthenticated, token-checked callback.

**Independent Test**: quickstart.md scenario 6 — forged/reused tokens get 404 and `gate_refused`; the issued token with `approved` releases the job; a metadata-IP gate URL is refused on save; an unreachable URL fails after 3 attempts.

### Tests for User Story 6

- [X] T074 [P] [US6] Add `TestEnvironmentGatePayload` in services/actions/deployment_gate_delivery_test.go checking the payload shape from contracts/gate-webhook.md (no secret or variable values) and the `X-Gitea-Signature-256` HMAC
- [X] T075 [P] [US6] Add a gate subtest to `TestAPIActionsEnvironment` in tests/integration/api_actions_environment_test.go with an `httptest` receiver allowed via `setting.Webhook` allowed hosts: callback with missing/wrong token → 404 and `gate_refused` audit; issued token `approved` → released; reuse → 404; a gate URL forbidden by the egress policy → 422 on PUT

### Implementation for User Story 6

- [X] T076 [P] [US6] Add `EnvironmentGateUserID int64 = -6`, `NewEnvironmentGateUser()` and its ID/name mapping next to `NewAuthSourceUser` in models/user/user_system.go (R14)
- [X] T077 [US6] Add gate token helpers in models/actions/deployment.go: generate with `generateSaltedToken()` and store per data-model.md `ActionDeployment.GateTokenHash`, `ActionDeployment.GateTokenSalt`, `ActionDeployment.GateTokenLastEight`; `GetAwaitingDeploymentByGateToken` (lookup by last eight, constant-time hash compare like `GetRunningTaskByToken`); and a conditional update that sets `ActionDeployment.GateTokenUsed` and `ActionDeployment.GateState` only `WHERE gate_token_used = false AND status = awaiting` (R12)
- [X] T078 [US6] Validate data-model.md `ActionEnvironment.GateURL` (http(s), `policy.CheckHostIPs` must allow it, message naming the policy) and store `ActionEnvironment.GateSecretEncrypted` (required on first set, omitted keeps the current one) in `UpdateEnvironment` in services/actions/environment.go (R11, FR-028)
- [X] T079 [US6] Create services/actions/deployment_gate_delivery.go: unique queue `actions_environment_gate` initialised in services/actions/init.go; build the JSON body from contracts/gate-webhook.md; sign with HMAC-SHA256; POST through `egress.NewWebhookPolicy().NewHTTPTransport()` with `[webhook] DELIVER_TIMEOUT`; 3 attempts with 10s and 60s backoff; on final failure or egress denial transition to `error` with `ActionDeployment.FailureReason` `gate_delivery_failed`, set `ActionDeployment.GateState` `delivery_failed`, fail the job, and audit `deployment:gate_request` with result `delivered`/`failed`/`denied` (R11)
- [X] T080 [US6] In services/actions/environment_gate.go set `GateState=pending`, issue the token and enqueue delivery after the transaction when an awaiting deployment's environment has a gate; fill the gate condition in `isReleasable`
- [X] T081 [US6] Add `HandleGateCallback(ctx, token, state, comment)` in services/actions/deployment_gate_delivery.go: on a valid token record a `gate_approve`/`gate_reject` decision by the gate system user, emit the run on approve or reject the deployment and fail the job, audit `deployment:gate_result`; every refusal audits `deployment:gate_refused` (repo-scoped only when the token matched) and returns one not-found error (R12)
- [X] T082 [US6] Create routers/api/v1/actions/deployment_gate.go handling `POST /api/v1/actions/deployment-gates/callback` (204 / 404 / 422 per contracts/rest-api.md) and register it in routers/api/v1/api.go outside user authentication and repository middleware, only when the flag is on; run `make generate-swagger`
- [X] T083 [US6] Add the External gate section (URL, write-only secret, inline egress error) to templates/shared/actions/environment_edit.tmpl and routers/web/shared/actions/environments.go; wire `external_gate` into the PUT handler in routers/api/v1/repo/action_environment.go and the `external_gate` rule (URL only) into `ToEnvironment` in services/convert/action_environment.go; show `gateState` in web_src/js/components/ActionRunDeployments.vue and templates/repo/actions/environment.tmpl; add locale keys in options/locale/locale_en-US.json

**Checkpoint**: US6 works independently of US7–US8

---

## Phase 9: User Story 7 - Break-glass during an incident (Priority: P3)

**Goal**: Site administrators release a held deployment with a mandatory justification; branch policy is never bypassed; reviewers are notified and the event is audited.

**Independent Test**: quickstart.md scenario 7 — repo admin gets 403; site admin without justification gets 422; with justification the job runs, reviewers are mailed, `break_glass` audit has the justification; policy-failed deployments offer no break-glass.

### Tests for User Story 7

- [X] T084 [P] [US7] Add a break-glass subtest to `TestAPIActionsEnvironment` in tests/integration/api_actions_environment_test.go: repo admin 403, site admin without justification 422, with justification 200 and job released, on a `policy_failed` deployment 409

### Implementation for User Story 7

- [X] T085 [US7] Add `BreakGlassDeployment(ctx, doer, deployment, justification)` in services/actions/deployment_review.go: require `doer.IsAdmin`, validate data-model.md `ActionDeploymentDecision.Comment` for break-glass, transition awaiting→released with `ActionDeployment.ReleaseReason` `break_glass` via `TransitionDeployment`, insert the decision, audit `deployment:break_glass` with the justification, emit the run, and send the break-glass mail variant (R13)
- [X] T086 [P] [US7] Add the break-glass variant (admin name and justification) to services/mailer/mail_deployment.go and templates/mail/repo/actions/deployment_review.tmpl, with a second case in templates/mail/repo/actions/deployment_review.devtest.yml
- [X] T087 [US7] Expose `POST /repos/{o}/{r}/actions/deployments/{id}/break-glass` in routers/api/v1/repo/action_environment.go (route in routers/api/v1/api.go, `make generate-swagger`) and `POST {run}/deployments/{id}/break-glass` plus `canBreakGlass` in routers/web/repo/actions/view.go (route in routers/web/web.go)
- [X] T088 [US7] Add the Break-glass button and modal with a required justification to web_src/js/components/ActionRunDeployments.vue, show break-glass actors in history in templates/repo/actions/environment.tmpl, and add locale keys in options/locale/locale_en-US.json

**Checkpoint**: US7 works independently of US8

---

## Phase 10: User Story 8 - Organisation-shared environments and API (Priority: P3)

**Goal**: Organisation owners define environments shared by all repositories; repository environments take precedence; automation reads deployment history via the API.

**Independent Test**: quickstart.md scenario 8 — org `production` used by two repositories; a repo-level `production` overrides it without exposing org secrets; `GET .../actions/deployments` lists full history; `dana` gets 403 on pending_deployments POST.

### Tests for User Story 8

- [X] T089 [P] [US8] Add org subtests to `TestAPIActionsEnvironment` in tests/integration/api_actions_environment_test.go: org environment PUT by owner (403 for member), repository job resolves the org environment, repository environment of the same name wins, `GET /repos/{o}/{r}/actions/deployments` returns the FR-035 fields, `GET /orgs/{org}/environments/{env}/deployments` filters to readable repositories

### Implementation for User Story 8

- [X] T090 [US8] Add `GetOrgEnvironmentByName(ctx, orgID, name)` in models/actions/environment.go and extend `resolveEnvironment` in services/actions/environment_gate.go to fall back to the repository owner's org environment only when no repository environment exists; set data-model.md `ActionDeployment.EnvironmentOwnerID` accordingly (R19)
- [X] T091 [US8] Allow organisation scope in services/actions/environment.go (`ActionEnvironment.OwnerID` set, `ActionEnvironment.RepoID` 0, per data-model.md; teams from that org) and use the organisation audit scope for management events in services/actions/environment_audit.go
- [X] T092 [US8] Implement organisation environment, secret, variable and history (`GET /orgs/{org}/environments/{env}/deployments`) handlers in routers/api/v1/org/action_environment.go and register them in routers/api/v1/api.go with org-owner writes and member reads
- [X] T093 [US8] Implement `GET /repos/{o}/{r}/actions/deployments` (filters `environment`, `status`; paginated, `X-Total-Count`) and `GET /repos/{o}/{r}/actions/deployments/{id}` in routers/api/v1/repo/action_environment.go with decisions batch-loaded via `GetDecisionsByDeploymentIDs`; register routes in routers/api/v1/api.go; run `make generate-swagger`
- [X] T094 [US8] Add organisation scope to the settings handlers in routers/web/shared/actions/environments.go, register `/org/{org}/settings/actions/environments[/{name}]` in routers/web/web.go, include the shared templates from templates/org/settings/actions.tmpl and add the navbar entry in templates/org/settings/navbar.tmpl
- [X] T095 [US8] List inherited org environments read-only with a "Defined by organisation" badge in templates/shared/actions/environment_list.tmpl, and include org environments in the repository Actions → Environments list in routers/web/repo/actions/environments.go; add locale keys in options/locale/locale_en-US.json

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T096 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates` and fix the causes of any findings in the files touched above
- [X] T097 Run `make generate-swagger` and `make swagger-validate` and commit the regenerated templates/swagger/v1_json.tmpl
- [X] T098 Run `make test-migration` and the automated checks listed in specs/001-deployment-environments/quickstart.md, keeping each integration test under 2s and the e2e test under 4s
- [X] T099 Walk through the manual scenarios in specs/001-deployment-environments/quickstart.md, including scenario 9 (flag off: pages and API 404, jobs run with repository/org secrets only), and grep an audit export to confirm no secret value, gate secret or token appears
- [X] T100 Draft the docs-repo companion PR text (user-facing, concise) for `ENABLE_ENVIRONMENTS` and environments usage, as required by docs/development.md for new config options

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup (T003/T004 provide the parsed name). BLOCKS all stories
- **US1 (Phase 3)**: After Foundational
- **US2 (Phase 4)**: After Foundational; reuses US1's `services/actions/environment.go`, structs and settings templates (T026–T032), so in practice after US1
- **US3 (Phase 5)**: After Foundational; its wiring task T058 touches US2's `deployment_review.go`, so after US2 for full coverage (the environment/secret events only need US1)
- **US4 (Phase 6)**: After US1 (settings/API surfaces); cancel UI in T067 needs US2's review panel
- **US5 (Phase 7)**: After US2 (review panel and `view.go` deployments)
- **US6 (Phase 8)**: After US1; UI state display needs US2's panel; audit calls need US3's helpers
- **US7 (Phase 9)**: After US2 (review service and panel) and US3 (audit helpers)
- **US8 (Phase 10)**: After US1; history API reuses US2's `ToDeployment`
- **Polish (Phase 11)**: After all desired stories

### Story completion order

```text
Setup → Foundational → US1 → US2 → US3 ─┬─> US4 → US5
                                         ├─> US6
                                         ├─> US7
                                         └─> US8
```

### Within each story

- Tests first (they should fail until the story is implemented)
- Models → services → routers/API → templates/Vue → locale
- Tasks touching the same file (e.g. services/actions/environment.go, routers/api/v1/repo/action_environment.go, templates/shared/actions/environment_edit.tmpl) run sequentially

### Parallel Opportunities

- Phase 1: T002, T003, T005 in parallel (T004 after T003)
- Phase 2: T006–T010 in parallel; T012, T013 after T011 starts; T015, T016, T017 in parallel with T014; T021, T022 in parallel
- After US3, US4, US6, US7 and US8 touch largely different code and can be staffed in parallel, coordinating on shared files (environment.go, action_environment.go, environment_edit.tmpl, ActionRunDeployments.vue)

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T023 TestActionsEnvironment in tests/integration/actions_environment_test.go"
Task: "T024 TestAPIActionsEnvironment in tests/integration/api_actions_environment_test.go"

# Independent files together:
Task: "T027 API structs in modules/structs/action_environment.go"
Task: "T028 ToEnvironment in services/convert/action_environment.go"
Task: "T032 templates/shared/actions/environment_list.tmpl and environment_edit.tmpl"
Task: "T034 settings locale keys in options/locale/locale_en-US.json"
```

## Parallel Example: User Story 2

```bash
Task: "T035 TestEnvironmentReviewerEligibility in services/actions/deployment_review_test.go"
Task: "T038 e2e in tests/e2e/actions-environment.test.ts"
Task: "T042 services/mailer/mail_deployment.go + mail template"
Task: "T048 ViewDeployment types in web_src/js/modules/gitea-actions.ts"
Task: "T051 templates/repo/actions/environments.tmpl and environment.tmpl"
```

## Parallel Example: P3 stories after US3

```bash
Task: "T076 gate system user in models/user/user_system.go"          # US6
Task: "T086 break-glass mail variant in services/mailer/mail_deployment.go"   # US7
Task: "T090 org fallback in models/actions/environment.go"            # US8
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup and Phase 2 Foundational
2. Phase 3 US1: environment secrets isolation, undefined/fork failures, settings UI and API CRUD
3. **STOP and VALIDATE** with quickstart.md scenario 1 and scenario 9

### Incremental Delivery (matches plan.md delivery slices)

1. **P1 (1.28)**: US1 → US2 → US3 — validate quickstart scenarios 1–3
2. **P2 (1.28)**: US4 → US5 — scenarios 4–5
3. **P3 (1.29)**: US6, US7, US8 in any order — scenarios 6–8
4. Each slice ships behind `ENABLE_ENVIRONMENTS` and must not change behavior for jobs without `environment:` or when the flag is off

---

## Notes

- Decision (no one available to confirm): tests are included because plan.md and quickstart.md name the test files; they are limited to the files listed there, extended per story via subtests
- Decision: the gate core (resolution, undefined environment, fork PR, deployment row, release rule skeleton) is Foundational rather than US1, because every story depends on the single emitter check point (R1)
- Decision: the environment page with history UI is in US2 (plan P1 slice), while the history REST endpoints are in US8 (plan P3 "history API completeness")
- Decision: expiry (30 days) is delivered with the timer cron in US4, since both live in the same sweep (R9)
- Commit after each task or logical group, using Conventional Commits with an `Assisted-by` trailer per `AGENTS.md`

## Implementation decisions (made during /speckit-implement, nobody available to confirm)

- Environment routes (web and API) are always registered and return 404 through a middleware while `ENABLE_ENVIRONMENTS` is off, instead of being registered conditionally, so the flag can be toggled in tests; the gate queue and completion notifier are always set up and ignore jobs while the flag is off. The timer cron is still only registered when the flag is on.
- The gate system user is named `gitea:environment-gate` (like `gitea:cli` and `gitea:auth-source`) instead of `gitea-environment-gate`, since a colon cannot appear in real user names, so no existing account can collide with it.
- `CreateOrUpdateEnvironmentOption.deployment_branch_policy` and `external_gate` distinguish "absent" from `null` with `optional.Option`; swagger shows them as plain objects.
- Job error summaries are stored as English Markdown, like the existing `upsertJobErrorSummary` ones; the `actions.environments.failure.*` locale keys label failure reasons in the history UI (T021).
- Fork pull request handling (T023) is covered by the unit test `TestEnvironmentForkPullRequest` rather than an integration test, as setting up a fork PR run with the mock runner would add several seconds for the same check.
- The settings page takes reviewers as comma-separated user and team names instead of a dropdown search (T044); the API takes IDs as on GitHub.
- Break-glass on the run page uses an inline form with a required justification instead of a modal dialog (T088); the mail preview `.devtest.yml` holds one case only (the review variant), since the preview loads a single mock file per template (T086).
- The run-page review panel is mounted at the top of the right-hand panel, where it is visible on every job page (T049).
- `GateTokenHash` is not unique-indexed: an empty hash is shared by every deployment without a gate, and lookups go through the indexed last eight characters.
- The callback endpoint is unauthenticated but, like every API route, it is refused for anonymous callers when `[service] REQUIRE_SIGNIN_VIEW = true`; instances with that setting cannot use external gates until the callback is exempted, which is left for a follow-up.

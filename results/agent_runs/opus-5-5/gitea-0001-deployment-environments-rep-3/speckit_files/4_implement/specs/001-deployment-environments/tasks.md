---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, audit-events.md, gate-protocol.md, web-ui.md, workflow-and-config.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Testing, gate G11) and quickstart.md name specific unit, integration and e2e tests, and `AGENTS.md` / `docs/testing.md` require tests. Following G11, rule logic gets unit tests, each story adds one subtest to a shared integration test, and there is one e2e test. Keep integration tests under 2 s: never wait for real timers; set `WaitUntil`/`GateDeadline`/`Created` in the database and call the sweep function directly.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own. Each increment ships behind `[actions] ENABLE_ENVIRONMENTS` (default off).

**Before coding** (AGENTS.md): read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`. New `.go` files get a `2026` copyright header. Run `make fmt` after Go edits and `make generate-swagger` after API changes. Edit only `options/locale/locale_en-US.json` among the locales.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US9 from spec.md)
- Field citations such as `data-model.md ActionDeployment.Status` refer to the canonical definitions (type, XORM tags, range, defaults) in [data-model.md](data-model.md); implement them as defined there

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature switch and configuration documentation

- [X] T001 Add `EnableEnvironments bool` (`ini:"ENABLE_ENVIRONMENTS"`, default false) to the `Actions` settings struct in modules/setting/actions.go (research D1)
- [X] T002 [P] Document `[actions] ENABLE_ENVIRONMENTS` and the `[cron.actions_deployment_protection]` section exactly as in contracts/workflow-and-config.md "Configuration" in custom/conf/app.example.ini

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Workflow parsing, all seven tables and models, the migration, audit action definitions and the shared audit helper. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Add `RawEnvironment yaml.Node` (`yaml:"environment,omitempty"`) to `Job`, copy it in `Clone()`, and add `func (j *Job) EnvironmentName() (string, bool)` that returns the literal name for the scalar and `{name, url}` forms in modules/actions/jobparser/model.go (research D4, data-model.md "Changes to existing structures")
- [X] T004 Add `TestParseEnvironment` to modules/actions/jobparser/model_test.go covering the scalar form, the mapping form, an expression name (returned as not literal), and a round trip through `Job.Marshal` that keeps the key in the stored payload
- [X] T005 [P] Create models/actions/environment.go: the `ActionEnvironment` struct with the fields of data-model.md `ActionEnvironment.OwnerID`, `ActionEnvironment.RepoID`, `ActionEnvironment.Name`, `ActionEnvironment.LowerName`, `ActionEnvironment.URL`, `ActionEnvironment.RequiredApprovals`, `ActionEnvironment.PreventSelfReview`, `ActionEnvironment.WaitTimerMinutes`, `ActionEnvironment.RefPolicies`, `ActionEnvironment.GateURL`, `ActionEnvironment.GateSecret`, `ActionEnvironment.GateTimeoutMinutes`, `ActionEnvironment.CreatedUnix`, `ActionEnvironment.UpdatedUnix`; the `RefPolicy{Type, Pattern}` type; `HasProtectionRules()` as defined in data-model.md "Derived"; the `ActionEnvironmentReviewer` struct with data-model.md `ActionEnvironmentReviewer.EnvironmentID`, `ActionEnvironmentReviewer.ReviewerType`, `ActionEnvironmentReviewer.ReviewerID`; `db.RegisterModel` for both; finders `GetEnvironmentByID`, `FindEnvironments` (by owner or repo), `ResolveEnvironment(ctx, repo, name)` (case-insensitive on `LowerName`, repository first, then the owner if it is an organisation, per FR-006), and reviewer list/replace helpers
- [X] T006 [P] Create models/actions/environment_secret.go: the `ActionEnvironmentSecret` struct with data-model.md `ActionEnvironmentSecret.EnvironmentID`, `ActionEnvironmentSecret.Name`, `ActionEnvironmentSecret.Data`, `ActionEnvironmentSecret.Description`, `ActionEnvironmentSecret.CreatedUnix`, `ActionEnvironmentSecret.UpdatedUnix`; encrypt and decrypt `Data` with `secret_module` and `setting.SecretKey` as models/secret/secret.go does; insert/update/delete/list-names helpers (the list never loads `Data`) and `GetEnvironmentSecretsMap(ctx, envID)` for task building
- [X] T007 [P] Create models/actions/environment_variable.go: the `ActionEnvironmentVariable` struct with data-model.md `ActionEnvironmentVariable.EnvironmentID`, `ActionEnvironmentVariable.Name`, `ActionEnvironmentVariable.Data`, `ActionEnvironmentVariable.Description`, `ActionEnvironmentVariable.CreatedUnix`, `ActionEnvironmentVariable.UpdatedUnix`; CRUD helpers modelled on models/actions/variable.go and `GetEnvironmentVariablesMap(ctx, envID)`
- [X] T008 [P] Create models/actions/deployment.go: the `ActionDeployment` struct with data-model.md `ActionDeployment.RepoID`, `ActionDeployment.OwnerID`, `ActionDeployment.EnvironmentID`, `ActionDeployment.EnvironmentName`, `ActionDeployment.EnvironmentOwnerID`, `ActionDeployment.RunID`, `ActionDeployment.RunAttemptID`, `ActionDeployment.JobID`, `ActionDeployment.CommitSHA`, `ActionDeployment.Ref`, `ActionDeployment.WorkflowID`, `ActionDeployment.TriggerUserID`, `ActionDeployment.AttemptTriggerUserID`, `ActionDeployment.Status`, `ActionDeployment.ReleaseKind`, `ActionDeployment.Reason`, `ActionDeployment.WaitUntil`, `ActionDeployment.GateDeadline`, `ActionDeployment.Created`, `ActionDeployment.Decided`, `ActionDeployment.Stopped`, `ActionDeployment.Updated`; the `DeploymentStatus` type with the values from data-model.md "DeploymentStatus state machine" and a `String()` matching the API `state` names in contracts/api.md; release-kind and reason constants; `UpdateDeploymentStatus(ctx, d, from, to DeploymentStatus, cols ...string) (bool, error)` as a conditional `UPDATE … WHERE id = ? AND status = ?` that reports whether one row changed; finders `GetDeploymentByJobID`, `FindWaitingDeploymentsByRun`, `GetLastSuccessfulDeployment(ctx, repoID, envID)`, and `FindDeploymentsOptions` (repo, environment name, sha, ref, status; ordered by id desc)
- [X] T009 [P] Create models/actions/deployment_decision.go: the `ActionDeploymentDecision` struct with data-model.md `ActionDeploymentDecision.DeploymentID`, `ActionDeploymentDecision.Kind`, `ActionDeploymentDecision.ActorID`, `ActionDeploymentDecision.State`, `ActionDeploymentDecision.Comment`, `ActionDeploymentDecision.BypassedRules`, `ActionDeploymentDecision.Created`; an insert helper that returns a typed "already decided" error on an existing `(deployment_id, kind, actor_id)` row, so the unique index decides concurrent inserts; finders by deployment ID(s) and `FindApprovalsForCommit(ctx, repoID, envID, sha)` for re-runs. Provide no update or delete helpers (the table is append-only)
- [X] T010 [P] Create models/actions/deployment_gate.go: the `ActionDeploymentGate` struct with data-model.md `ActionDeploymentGate.DeploymentID`, `ActionDeploymentGate.TokenHash`, `ActionDeploymentGate.TokenSalt`, `ActionDeploymentGate.TokenLastEight`, `ActionDeploymentGate.Used`, `ActionDeploymentGate.ExpiresUnix`, `ActionDeploymentGate.DeliveryStatus`, `ActionDeploymentGate.Attempts`, `ActionDeploymentGate.NextAttemptUnix`, `ActionDeploymentGate.LastResponseCode`; a token generator that returns the 64-hex plaintext once and fills hash, salt and last eight characters the same way `ActionTask` `GenerateAndFillToken` does in models/actions/task.go; `GetGateByToken` (lookup by last eight, constant-time hash comparison); `ConsumeGateToken` (conditional `used = false → true`, reports whether a row changed); `MarkGateUsedByDeployment`; `FindDueGateDeliveries(ctx, now)`
- [X] T011 Create modelmigration/v29/v370.go ("Add Actions deployment environment tables") that syncs migration-local copies of the seven structs from T005–T010 with identical columns and indexes, register `newMigration(370, …)` in modelmigration/migrations.go, and add modelmigration/v29/v370_test.go following v369_test.go
- [X] T012 [P] Define every `actions:environment:*` action and its message template from contracts/audit-events.md with `define(...)` next to the existing `actions:workflow:*` entries in models/audit/action.go
- [X] T013 [P] Add fixtures models/fixtures/action_environment.yml, action_environment_reviewer.yml, action_environment_secret.yml, action_deployment.yml and action_deployment_decision.yml (one repository environment on repo 1 with a reviewer, one without rules), and add them to the fixture list of every `main_test.go` that loads `action_run.yml` explicitly (e.g. models/actions/main_test.go)
- [X] T014 Create services/actions/environment_audit.go with one helper that records a deployment audit event through `services/audit` (the way the `actions:workflow:dispatch` event is recorded), with the repository as scope and the common metadata from contracts/audit-events.md (`environment`, `environment_id`, `deployment_id`, `run_id`, `job_id`, `commit_sha`, `ref`, `workflow`) plus extras. Use the Gitea Actions system user (ID −2) with `ActorCredential` `system` or `deployment-gate:<environment id>` for non-user actors (research D13)

**Checkpoint**: `make test-migration` passes, `go test ./models/actions/ ./modules/actions/jobparser/` passes, and nothing changes with the feature off

---

## Phase 3: User Story 1 - Environment-scoped secrets (Priority: P1) 🎯 MVP

**Goal**: Repo admins create environments with write-only secrets and variables. A job that declares `environment:` receives only that environment's values, on top of the repository and organisation ones. Unknown names fail the job, and fork PRs never receive them.

**Independent Test**: Two environments with different `DB_PASSWORD` values, one job per environment plus one with no environment. Each job sees only its expected value. `environment: nope` fails with "Environment "nope" not found" (quickstart scenario 1).

### Tests for User Story 1

- [X] T015 [P] [US1] Add `TestValidateEnvironment` to services/actions/environment_test.go covering the name rules (empty, more than 255 characters, `/`, control characters, case-insensitive duplicates within one repository) and the `http`/`https`-only URL rule
- [X] T016 [P] [US1] Create tests/integration/actions_environment_test.go with `TestActionsEnvironment` and a `SecretIsolation` subtest using `mockRunner`: staging and production secrets with the same name, an environment-less job, environment-over-repository precedence, environment variables, not found (no environment created), a fork pull-request run receiving no environment secrets, and the feature-off case (key ignored)

### Implementation for User Story 1

- [X] T017 [US1] Create services/actions/environment.go: `CreateEnvironment`, `UpdateEnvironment` (URL only for now) and `DeleteEnvironment` for repository environments, with validation of data-model.md `ActionEnvironment.Name`, `ActionEnvironment.LowerName`, `ActionEnvironment.URL`, `ActionEnvironment.OwnerID`/`ActionEnvironment.RepoID` (exactly one non-zero) per data-model.md "Validation", and the `actions:environment:create`/`update`/`delete` audit events. Deleting also removes the environment's reviewer, secret and variable rows (data-model.md "Cleanup hooks")
- [X] T018 [US1] Add environment secret and variable services to services/actions/environment.go: create-or-update and delete secrets, validating data-model.md `ActionEnvironmentSecret.Name` with `services/secrets.ValidateName` and `ActionEnvironmentSecret.Description`; create, update and delete variables, validating `ActionEnvironmentVariable.Name` and `ActionEnvironmentVariable.Description` with the same rules as repository variables. Emit `actions:environment:secret:*` and `actions:environment:variable:*` audit events with names only (FR-004)
- [X] T019 [US1] Create services/actions/environment_gate.go with `gateJobEnvironment(ctx, run, attempt, job) (proceed bool, err error)`. It does nothing when `setting.Actions.EnableEnvironments` is false or the job has no `environment`. Otherwise it resolves the name once, using the expression context of `EvaluateJobConcurrencyFillModel` in services/actions/concurrency.go (research D4), and calls `ResolveEnvironment`. For an empty or unknown name, the job is set to `Failure` with the summary `Environment "<name>" not found` and no deployment or environment is created. Otherwise it inserts one `ActionDeployment` per job, filling data-model.md `ActionDeployment.EnvironmentName`, `ActionDeployment.EnvironmentOwnerID`, `ActionDeployment.RunAttemptID`, `ActionDeployment.CommitSHA`, `ActionDeployment.Ref`, `ActionDeployment.WorkflowID`, `ActionDeployment.TriggerUserID` and `ActionDeployment.AttemptTriggerUserID` from the run and attempt. When `HasProtectionRules()` is false, the row is created as `approved` with release kind "no rules" and the job proceeds (FR-010). Make it idempotent on `ActionDeployment.JobID`
- [X] T020 [US1] Call `gateJobEnvironment` in the job emitter resolver in services/actions/job_emitter.go right before `PrepareToStartJobWithConcurrency`, so a job that is not released stays `Blocked`
- [X] T021 [US1] Make the other start paths keep environment jobs `Blocked` (or `Pending` while needs are unfinished) and request the post-commit emit, so the emitter is the only gating path (research D3): run insert in services/actions/run.go (`needPostCommitEmit`), rerun in services/actions/rerun.go, fork-run approval in services/actions/approve.go. Skip this when the feature is off
- [X] T022 [US1] In `claimJobForRunner` in models/actions/task.go, refuse to claim a job whose payload declares an environment unless its `ActionDeployment` is `approved` (feature on only), and move that deployment `approved → running` in the same transaction with `UpdateDeploymentStatus`
- [X] T023 [US1] In `buildRunnerTask` in services/actions/task.go, load the job's deployment. Only when it is `running`/`approved` and `run.IsForkPullRequest` is false, merge `GetEnvironmentSecretsMap` over `GetSecretsOfTask` and `GetEnvironmentVariablesMap` over `GetVariablesOfRun`, with environment values winning (FR-008, FR-009, research D8, D9)
- [X] T024 [US1] Update the deployment when the job finishes (`running → success|failure|cancelled`, set `ActionDeployment.Stopped`) in the job-finished path in services/actions/notify.go
- [X] T025 [P] [US1] Add the API structs `ActionEnvironment`, `ActionEnvironmentList` and `CreateOrUpdateActionEnvironmentOption` (only `url` for now) in a new modules/structs/repo_actions_environment.go, and the converters in a new services/convert/action_environment.go (no secret values, ever)
- [X] T026 [US1] Create routers/api/v1/repo/action_environment.go with list/get/PUT/DELETE environments and the environment secret and variable endpoints from contracts/api.md ("Environments", "Environment secrets and variables"). Secret and variable endpoints are repo-admin only, and a repository path that resolves to an organisation environment returns 404
- [X] T027 [US1] Register the US1 routes in routers/api/v1/api.go behind a middleware that returns 404 when `setting.Actions.EnableEnvironments` is false or Actions is disabled for the repository. Add swagger registrations in routers/api/v1/swagger/repo.go and routers/api/v1/swagger/options.go, then run `make generate-swagger`
- [X] T028 [US1] Create routers/web/shared/actions/environments.go with the list, create, edit (URL), delete, secret and variable handlers from contracts/web-ui.md "Repository settings", modelled on routers/web/shared/actions/variables.go, and a `MustEnableEnvironments` middleware that returns 404 when the feature is off. Register the routes under `/{owner}/{repo}/settings/actions/environments` (reqRepoAdmin) in routers/web/web.go
- [X] T029 [P] [US1] Create templates/shared/actions/environment_list.tmpl and templates/shared/actions/environment_edit.tmpl (URL, secrets with names only and replace/delete, variables, delete modal). Show a warning when an environment has secrets but no protection rules, and a note when audit recording is disabled. Add an "Environments" entry to the Actions section of templates/repo/settings/navbar.tmpl
- [X] T030 [P] [US1] Add the `actions.environments.*` locale keys used by the US1 templates and handlers, including the "not found" summary, to options/locale/locale_en-US.json

**Checkpoint**: Quickstart scenario 1 passes and `TestActionsEnvironment/SecretIsolation` is green. This is the MVP.

---

## Phase 4: User Story 2 - Required-reviewer approval (Priority: P1)

**Goal**: Environments with reviewers hold jobs in "awaiting approval" until N distinct eligible reviewers approve. Self-approval is prevented, reviewers are notified by email and review from the run page or in batch, and every decision is recorded.

**Independent Test**: One required reviewer. A deployment triggered by another user stays held with no task claimed until the reviewer approves, then the approval record exists (quickstart scenario 2).

### Tests for User Story 2

- [X] T031 [P] [US2] Add `TestDeploymentReviewEligibility` to services/actions/deployment_review_test.go: only listed users and members of listed teams count, read access is enough, write access alone is not, the triggering user and the re-run user are excluded when self-review prevention is on, a removed or disabled reviewer's approval stops counting at release (FR-012, FR-016, FR-017)
- [X] T032 [P] [US2] Add `TestReleaseDeploymentOnce` to services/actions/environment_gate_test.go: concurrent approvals from two reviewers record two decisions and move the job `Blocked → Waiting` exactly once (FR-011)
- [X] T033 [P] [US2] Extend `TestValidateEnvironment` in services/actions/environment_test.go: the required count is greater than the potential reviewers, a team from another organisation, more than 20 reviewer entries
- [X] T034 [US2] Add a `RequiredReviewers` subtest to tests/integration/actions_environment_test.go: the job is held and not claimable by `mockRunner`, self-approval is refused, a writer who is not a reviewer is refused, a read-only reviewer approves and the job runs with secrets, a rejection fails the job and skips dependents, a count of 2 stays held after 1 approval, batch review skips ineligible items, and cancelling the run cancels the deployment

### Implementation for User Story 2

- [X] T035 [US2] Extend services/actions/environment.go: save reviewers and validate data-model.md `ActionEnvironment.RequiredApprovals`, `ActionEnvironment.PreventSelfReview`, `ActionEnvironmentReviewer.ReviewerType` and `ActionEnvironmentReviewer.ReviewerID` per data-model.md "Validation" (potential reviewers de-duplicated across users and active team members, teams of the owning organisation, at most 20 entries) (FR-015). Record `actions:environment:protection:update`, including `prevent_self_review` changes (FR-017). Make `DeleteEnvironment` reject its waiting deployments with reason `environment_deleted`
- [X] T036 [US2] In services/actions/environment_gate.go, when an environment has rules, create the deployment as `waiting`, leave the job `Blocked`, and record `actions:environment:deployment:hold`. Add `evaluateDeployment` (the release condition from data-model.md, with eligibility recomputed now, FR-012), `releaseDeployment` (one transaction: deployment `waiting → approved`, set `ActionDeployment.Decided` and `ActionDeployment.ReleaseKind`, job `Blocked → Waiting`, continue only if both conditional updates changed a row) and `rejectDeployment(ctx, d, reason, summary)` (`waiting → rejected`/`expired`/`cancelled` per `ActionDeployment.Reason`, job set to `Failure` with the summary or to `Cancelled`, `MarkGateUsedByDeployment`, then emit so dependents are skipped, FR-013)
- [X] T037 [US2] Create services/actions/deployment_review.go: `IsEligibleReviewer`/`CannotReviewReason` (research D6: listed or active team member, `CanRead(unit.TypeActions)`, not blocked or prohibited from login, self-review exclusion of `TriggerUserID` and `AttemptTriggerUserID`), and `ReviewDeployments(ctx, doer, deploymentIDs, state, comment)`. It checks each deployment on its own, inserts a reviewer decision (data-model.md `ActionDeploymentDecision.Comment` limit), returns per-item results with reasons `not_reviewer`/`self_review`/`not_waiting`/`already_decided` (contracts/api.md), rejects on any eligible rejection (FR-020) or calls `evaluateDeployment`, and records one `approve`/`reject` audit event per deployment (FR-021)
- [X] T038 [US2] When a run is cancelled, move its waiting deployments to `cancelled` with `rejectDeployment` in services/actions/cancel.go, so later decisions are refused as `not_waiting`
- [X] T039 [P] [US2] Create services/mailer/mail_deployment_review.go, templates/mail/repo/actions/deployment_review.tmpl and deployment_review.devtest.yml (subject and body from contracts/web-ui.md "Email"). Send to every eligible reviewer except the triggering user, unless they turned off Actions emails (research D14). Call it from the hold path in services/actions/environment_gate.go
- [X] T040 [US2] Extend `ViewResponse` in routers/web/repo/actions/view.go with `deployments` for the current attempt (fields from contracts/web-ui.md, including `canReview`, `cannotReviewReason`, `lastSuccessSha`, `compareLink` and `workflowLink` from `GetLastSuccessfulDeployment`, FR-019). Add the `POST /runs/{run}/deployments/review` handler in a new routers/web/repo/actions/deployments.go calling `ReviewDeployments`, and register it (reqRepoActionsReader) in routers/web/web.go
- [X] T041 [US2] Add the review panel to web_src/js/components/RepoActionView.vue and its types in web_src/js/components/ActionRunView.ts: commit, ref, triggering user, "View workflow file", "Changes since last deployment" or "No previous successful deployment", Approve and Reject with an optional comment, the ineligibility reason, and the job label "Waiting for review: <env>" instead of "Blocked"
- [X] T042 [US2] Add the read-only environment page `GET /{owner}/{repo}/actions/environments/{id}` and batch `POST /{owner}/{repo}/actions/environments/{id}/review` (reqRepoActionsReader) to routers/web/repo/actions/deployments.go and routers/web/web.go, with a new templates/repo/actions/environment.tmpl that lists pending deployments with checkboxes and history. The flash lists recorded and skipped items with reasons
- [X] T043 [US2] Add the reviewer section (user/team search dropdowns, required count, "Prevent self-review" checked by default) and the pending-deployment list to templates/shared/actions/environment_edit.tmpl and the edit handler in routers/web/shared/actions/environments.go
- [X] T044 [US2] Add the API structs `PendingDeployment`, `ReviewPendingDeploymentsOption`, `DeploymentReviewResult` and `DeploymentDecision` to modules/structs/repo_actions_environment.go and their converters to services/convert/action_environment.go. Add `required_approvals`, `prevent_self_review` and `reviewers` to `CreateOrUpdateActionEnvironmentOption` and the `required_reviewers` protection rule to the `ActionEnvironment` output
- [X] T045 [US2] Add `GET`/`POST /repos/{o}/{r}/actions/runs/{run}/pending_deployments` (with GitHub's `environment_ids` too), `GET …/runs/{run}/approvals` and `POST /repos/{o}/{r}/environments/{env}/pending_deployments/review` to routers/api/v1/repo/action_environment.go, all through `ReviewDeployments` (FR-038, 422 rule from contracts/api.md). Register them in routers/api/v1/api.go and swagger, then run `make generate-swagger`
- [X] T046 [P] [US2] Add the review panel, reviewer settings, batch review and email locale keys to options/locale/locale_en-US.json (`actions.environments.*`, `mail.actions.deployment_review.*`)
- [X] T047 [US2] Create tests/e2e/actions-environments.test.ts: a reviewer opens a held run and approves it in 2 clicks from the review panel (SC-006), using semantic locators and waiting on the label change, not on `sleep`

**Checkpoint**: Quickstart scenario 2 passes. US1 and US2 work together and alone.

---

## Phase 5: User Story 3 - Branch policies and wait timers (Priority: P2)

**Goal**: Only allowed branches and tags can deploy (PR refs never match), and protected jobs wait at least the configured timer.

**Independent Test**: Policy `branch: main` and a timer. A `feature/x` push fails at once with no secrets. A `main` push starts only after the timer, even if approved earlier (quickstart scenario 3).

### Tests for User Story 3

- [X] T048 [P] [US3] Add `TestEnvironmentRefPolicy` to services/actions/environment_gate_test.go: branch and tag globs, `refs/pull/*` and every pull-request-family event never match, an empty list allows all (FR-022, FR-023, research D7)
- [X] T049 [P] [US3] Extend `TestValidateEnvironment` in services/actions/environment_test.go for the ref-policy pattern rules, more than 50 policies, and the wait-timer range
- [X] T050 [US3] Add a `BranchPolicyAndTimer` subtest to tests/integration/actions_environment_test.go: a disallowed branch is refused (job `Failure`, no deployment secrets, refusal audited); on `main` an approval before `WaitUntil` keeps the job held; after `WaitUntil` is moved into the past in the database and the sweep function is called directly, the job is released; a deployment whose `Created` is more than 30 days old expires

### Implementation for User Story 3

- [X] T051 [US3] Validate and save data-model.md `ActionEnvironment.RefPolicies` (patterns compile with `modules/glob`) and `ActionEnvironment.WaitTimerMinutes` in services/actions/environment.go, and add both to the `protection:update` audit metadata
- [X] T052 [US3] In services/actions/environment_gate.go, check the ref policy before holding. On no match, create the deployment as `refused` (reason `branch_policy`), fail the job with `Branch or tag <ref> is not allowed to deploy to environment "<name>"` (contracts/workflow-and-config.md), and record `actions:environment:deployment:refuse`. Set data-model.md `ActionDeployment.WaitUntil` from the timer. When a deployment is released with only a wait timer (no reviewers or gate), record a system decision (Kind system, approved) so FR-036 holds
- [X] T053 [US3] Create services/actions/deployment_sweep.go with `SweepDeploymentProtection(ctx)`: evaluate and emit waiting deployments whose `WaitUntil` has passed, and expire waiting deployments older than 30 days (`expired`, `actions:environment:deployment:expire`, FR-014). Use the indexed queries from research D10
- [X] T054 [US3] Register the `actions_deployment_protection` cron task (`@every 15s`, run at start, calls `SweepDeploymentProtection` only when the feature is on) in services/cron/tasks_actions.go, and add its locale name to options/locale/locale_en-US.json
- [X] T055 [US3] Add the wait-timer and branch/tag policy fields to templates/shared/actions/environment_edit.tmpl and routers/web/shared/actions/environments.go, `wait_timer` and `deployment_branch_policy` to the API option and output in modules/structs/repo_actions_environment.go and services/convert/action_environment.go, and the remaining wait time (`waitUntil`) to the review panel in web_src/js/components/RepoActionView.vue. Add the locale keys and run `make generate-swagger`

**Checkpoint**: Quickstart scenario 3 passes.

---

## Phase 6: User Story 4 - Complete audit trail (Priority: P2)

**Goal**: The `actions:environment` filter shows the full deployment lifecycle with actor, environment, repository, run, job, commit and time. Entries can't be edited or deleted through the product.

**Independent Test**: Create an environment, add a secret, trigger, approve and complete. The `actions:environment` family filter returns exactly these events with the full metadata and no secret values (quickstart scenario 5).

### Tests for User Story 4

- [X] T056 [US4] Create tests/integration/actions_environment_audit_test.go with `TestActionsEnvironmentAudit` (`[audit] RECORD_OUTPUT = database`): run the full lifecycle and assert that the `actions:environment` filter returns create, `secret:add`, hold, approve, start and complete with the common metadata from contracts/audit-events.md, and that no secret value appears anywhere in the stored entries

### Implementation for User Story 4

- [X] T057 [US4] Record `actions:environment:deployment:start` (with `release_kind`) when the deployment moves `approved → running` in models/actions/task.go's claim path. Record it from the caller in services/actions/task.go if models must not import services. Record `actions:environment:deployment:complete` (with `result`) in services/actions/notify.go
- [X] T058 [US4] Check every transition in services/actions/environment_gate.go, deployment_review.go, cancel.go and deployment_sweep.go against the action list in contracts/audit-events.md and FR-033/FR-034, and add any missing event. Confirm that no route or service edits or deletes audit rows (FR-035)

**Checkpoint**: Quickstart scenario 5 passes.

---

## Phase 7: User Story 8 - Re-running a failed deployment (Priority: P3, first release)

**Goal**: A re-run creates a new deployment gated under the current rules, and the reviewer sees earlier approvals for the same commit.

**Independent Test**: Approve a deployment, let it fail, re-run it. It is held again and the panel lists the earlier approval (quickstart scenario 4).

- [X] T059 [US8] Add a `Rerun` subtest to tests/integration/actions_environment_test.go: after an approved failure, a re-run creates a new `waiting` deployment for the new job row, uses rules changed since the first approval (FR-025, US8.2), refuses approval by the user who triggered the re-run, and `pending_deployments` lists `previous_approvals_same_commit`
- [X] T060 [US8] Check that rerun in services/actions/rerun.go fills data-model.md `ActionDeployment.AttemptTriggerUserID` from the new attempt (through `gateJobEnvironment`) and never copies decisions from the earlier deployment
- [X] T061 [US8] Fill `previousApprovalsSameCommit` from `FindApprovalsForCommit` in routers/web/repo/actions/view.go and `previous_approvals_same_commit` in the `PendingDeployment` converter in services/convert/action_environment.go, then list them in the review panel in web_src/js/components/RepoActionView.vue

**Checkpoint**: First release (US1–US4, US8) is complete.

---

## Phase 8: User Story 5 - External change-management gate (Priority: P3)

**Goal**: Environments can call an external change-management system that approves or rejects through a single-use, deployment-bound token. Egress follows the webhook policy and the gate fails closed.

**Independent Test**: An `httptest` receiver is allowed by `ALLOWED_HOST_LIST = loopback`. The request has no secrets. Wrong, replayed and other-deployment tokens get 404 and change nothing. The real token releases the job (quickstart scenario 6).

### Tests for User Story 5

- [X] T062 [P] [US5] Add `TestDeploymentGateDecision` to services/actions/deployment_gate_test.go: missing, wrong, used, expired and other-deployment tokens, and a deployment no longer `waiting`, are all refused with the same error and audited; a valid token is consumed exactly once; `approved` satisfies only the gate rule
- [X] T063 [P] [US5] Create tests/integration/actions_deployment_gate_test.go with `TestActionsDeploymentGate`: request payload and HMAC signature, no secret values, bearer-token decision → 204 and release, replay → 404, a disallowed gate host refused on save, delivery failure retries then `gate_delivery` rejection, and the timeout rejects (drive the sweep directly with deadlines in the past)

### Implementation for User Story 5

- [X] T064 [US5] Validate and save data-model.md `ActionEnvironment.GateURL` (`http`/`https`, `egress.NewWebhookPolicy().CheckHostIPs` at save time, FR-029), `ActionEnvironment.GateSecret` (encrypted, write-only, never returned) and `ActionEnvironment.GateTimeoutMinutes` in services/actions/environment.go. Audit `gate_url` as the host only
- [X] T065 [US5] In services/actions/environment_gate.go, when the environment has a gate URL and the deployment enters `waiting`, set data-model.md `ActionDeployment.GateDeadline`, create the `ActionDeploymentGate` row with `ActionDeploymentGate.ExpiresUnix` = the deadline, and enqueue delivery. Add "gate decision approved" to the release condition
- [X] T066 [US5] Create services/actions/deployment_gate.go: a `modules/queue` delivery queue, the `DeploymentGatePayload` body and headers from contracts/gate-protocol.md, HMAC-SHA256 signing with the decrypted gate secret, sending through `egress.NewWebhookPolicy().NewHTTPTransport()` with `[webhook] DELIVER_TIMEOUT`, and an `X-Gitea-Delivery` UUID derived deterministically from the gate row ID so retries reuse it (no extra column). Update data-model.md `ActionDeploymentGate.DeliveryStatus`, `ActionDeploymentGate.Attempts`, `ActionDeploymentGate.NextAttemptUnix` and `ActionDeploymentGate.LastResponseCode` with backoff of 1, 2, 4, 8 and 16 minutes. An egress refusal rejects at once ("gate host not allowed"), and the final failure rejects with `gate_delivery`. Record `actions:environment:gate:request` for each attempt
- [X] T067 [US5] Add `HandleGateDecision(ctx, token, state, comment, clientIP)` to services/actions/deployment_gate.go: consume the token, record a gate decision (system actor, credential `deployment-gate:<env id>`), then reject or call `evaluateDeployment`. Record `actions:environment:gate:decision` on success. Every other case returns one generic not-found error and records `gate:decision:refused` with `token_last_eight`, the reason and the client IP
- [X] T068 [US5] Extend `SweepDeploymentProtection` in services/actions/deployment_sweep.go with due gate retries (`FindDueGateDeliveries`) and gate timeouts (reject with `gate_timeout`, record `actions:environment:gate:timeout`)
- [X] T069 [US5] Create routers/api/v1/actions/deployment_gate.go for `POST /api/v1/actions/deployment-gates/decision` (no user auth, the bearer decision token, `DeploymentGateDecisionOption` with 422 on a malformed body without consuming the token, 404 otherwise). Register it in routers/api/v1/api.go behind the feature middleware and the existing rate limiter, add `DeploymentGateDecisionOption` and the `external_gate` option and output fields to modules/structs/repo_actions_environment.go and services/convert/action_environment.go (gate URL only for environment admins), and run `make generate-swagger`
- [X] T070 [US5] Add the external gate fields (URL, secret, timeout) and a "no signing secret" warning to templates/shared/actions/environment_edit.tmpl and routers/web/shared/actions/environments.go, with locale keys in options/locale/locale_en-US.json

**Checkpoint**: Quickstart scenario 6 passes.

---

## Phase 9: User Story 6 - Organisation shared environments (Priority: P3)

**Goal**: Organisation owners define environments that every organisation repository can target. A same-named repository environment wins, and repo admins see inherited environments read-only.

**Independent Test**: An organisation `production` environment is targeted from two repositories and its rules and secrets apply. A same-named repository environment takes over for that repository.

- [X] T071 [US6] Add an `OrgEnvironments` subtest to tests/integration/actions_environment_test.go: inheritance, repository precedence (FR-003), and a repo admin who is not an org owner can view but not change the inherited environment through the web or API
- [X] T072 [US6] Support organisation environments in services/actions/environment.go: `OwnerID` must be an organisation (data-model.md `ActionEnvironment.OwnerID`), names are unique per organisation, team reviewers must belong to that organisation, and audit events use the organisation as scope
- [X] T073 [US6] Register `/org/{org}/settings/actions/environments` routes (org owner) for the shared handlers in routers/web/web.go, adapt routers/web/shared/actions/environments.go to the org context (no pending-deployment batch view), add the Environments entry to templates/org/settings/navbar.tmpl, and list inherited, unshadowed organisation environments read-only with an "Organization" label on the repository list in templates/shared/actions/environment_list.tmpl
- [X] T074 [US6] Create routers/api/v1/org/action_environment.go with `GET|PUT|DELETE /orgs/{org}/actions/environments[/{env}]` and their secret and variable endpoints (contracts/api.md). Add `owner_type` and inherited organisation environments to the repository list output in services/convert/action_environment.go and routers/api/v1/repo/action_environment.go. Register the routes and swagger, then run `make generate-swagger`

**Checkpoint**: US6 acceptance scenarios pass.

---

## Phase 10: User Story 7 - Break-glass during an incident (Priority: P3)

**Goal**: Instance admins release a held deployment with a required reason. This bypasses reviewers, timer and gate but never a branch policy, and is shown and audited prominently.

**Independent Test**: A deployment held by a reviewer and a timer is bypassed by an admin with a reason and proceeds. A non-admin gets 404 and an empty reason is refused (quickstart scenario 7).

- [X] T075 [US7] Add a `BreakGlass` subtest to tests/integration/actions_environment_test.go: an admin with a reason releases the deployment and the decision and audit entry list `bypassed_rules`; an empty reason is refused; a repo admin or reviewer gets 404; a `refused` (branch-policy) deployment cannot be bypassed
- [X] T076 [US7] Add `BreakGlass(ctx, doer, deploymentID, reason)` to services/actions/deployment_review.go: require `doer.IsAdmin` and a reason of 1–1024 characters, only for `waiting` deployments; record a break-glass decision with data-model.md `ActionDeploymentDecision.BypassedRules` holding the rules still pending; release with release kind "break-glass"; record `actions:environment:deployment:bypass` (research D12)
- [X] T077 [US7] Add `POST /runs/{run}/deployments/{deployment_id}/bypass` (reqSignIn, 404 unless `ctx.Doer.IsAdmin`) to routers/web/repo/actions/deployments.go and routers/web/web.go, and fill `canBypass` in routers/web/repo/actions/view.go
- [X] T078 [US7] Add the admin-only red "Bypass protection rules" button and required-reason modal, plus the permanent "Protection rules bypassed by <admin>" label, to web_src/js/components/RepoActionView.vue and web_src/js/components/ActionRunView.ts, with locale keys in options/locale/locale_en-US.json

**Checkpoint**: Quickstart scenario 7 passes.

---

## Phase 11: User Story 9 - Environments API (Priority: P3)

**Goal**: Automation and auditors can do everything through the API: list environments and rules, see pending deployments, approve or reject with the same rules as the UI, and read deployment history.

**Independent Test**: Through the API only, create an environment with a reviewer, trigger a deployment, approve it as the reviewer, and read the history.

- [X] T079 [US9] Create tests/integration/api_actions_environment_test.go with `TestAPIActionsEnvironment`: the API-only flow, a read user sees rules but no secrets or gate secret, a token without `write:repository` gets 403, a non-reviewer or the triggering user is skipped and gets 422, and the history shows the commit, environment, creator, decisions and state (FR-037, FR-038)
- [X] T080 [US9] Add the `Deployment` struct (contracts/api.md "Deployment history") to modules/structs/repo_actions_environment.go and its converter to services/convert/action_environment.go
- [X] T081 [US9] Add `GET /repos/{o}/{r}/deployments` (filters `environment`, `sha`, `ref`, `state`; `page`/`limit`; `X-Total-Count`) and `GET /repos/{o}/{r}/deployments/{id}` using `FindDeploymentsOptions` to routers/api/v1/repo/action_environment.go. Register them in routers/api/v1/api.go and swagger, then run `make generate-swagger`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Cleanup hooks, documentation, linting and validation across stories

- [X] T082 [P] Add the cleanup hooks from data-model.md "Cleanup hooks": environment and deployment beans on repository deletion in services/repository/delete.go, organisation environments in services/org/org.go, reviewer rows on user deletion in services/user/delete.go and on team deletion in services/org/team.go (`DeleteTeam`), and deployments, decisions and gates with their run in `DeleteRun` in services/actions/cleanup.go (and the run retention path there)
- [X] T083 [P] Draft the companion docs PR content (config cheat sheet for `ENABLE_ENVIRONMENTS` and the cron section, a user guide for environments) and a release note saying that existing `environment:` keys will fail with "not found" once the feature is enabled (research "Outstanding risks")
- [X] T084 Re-check SC-003: search for every place that sets an `ActionRunJob` to `StatusWaiting` or hands one to a runner (services/actions/*.go, models/actions/task.go), and confirm that each one passes through `gateJobEnvironment` or the claim-time check
- [X] T085 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates`, `make generate-swagger swagger-check` and `make test-migration`, and fix the causes of any findings
- [X] T086 Run the automated commands and the manual scenarios 1–8 in specs/001-deployment-environments/quickstart.md, including scenario 8 (feature off: pages and API return 404, jobs run without environment secrets)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on T001. Blocks every user story
- **US1 (Phase 3)**: Depends on Phase 2. This is the base of every later story (it adds the gate chokepoint, secret injection, the CRUD services and the API/web skeleton)
- **US2 (Phase 4)**: Depends on US1 (it extends `gateJobEnvironment` with holding and release)
- **US3 (Phase 5)**: Depends on US2's hold, release and reject helpers (T036)
- **US4 (Phase 6)**: Depends on US1–US3 producing events; T057 needs only US1
- **US8 (Phase 7)**: Depends on US2
- **US5 (Phase 8)**: Depends on US2 (release condition) and US3 (sweep)
- **US6 (Phase 9)**: Depends on US1; reviewer validation reuses US2
- **US7 (Phase 10)**: Depends on US2
- **US9 (Phase 11)**: Depends on US1 and US2 (API endpoints and review)
- **Polish (Phase 12)**: After the desired stories

### User Story Dependency Graph

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US3 ─┬─► US4
                            │        │        └─► US5 (also needs US2)
                            │        ├─► US8
                            │        ├─► US7
                            │        └─► US9
                            └─► US6 (reviewer parts after US2)
```

### Within Each User Story

- Tests first (unit tests marked [P], then the integration subtest)
- Model/service changes → handlers/API → templates/Vue → locale
- Shared files (services/actions/environment.go, environment_gate.go, modules/structs/repo_actions_environment.go, tests/integration/actions_environment_test.go) are edited sequentially across tasks

### Parallel Opportunities

- Phase 2: T005–T010 (six model files), T012 and T013 run in parallel; T011 waits for T005–T010
- US1: T015 ∥ T016; T025, T029 and T030 run in parallel with the service work
- US2: T031 ∥ T032 ∥ T033; T039 (mailer) and T046 (locale) run in parallel with the router/Vue work
- US3: T048 ∥ T049
- US5: T062 ∥ T063
- After US2, US3, US6, US7, US8 and US9 can be done by different developers, coordinating on the shared files above

---

## Parallel Example: Foundational phase

```bash
Task: "Create models/actions/environment.go (ActionEnvironment, ActionEnvironmentReviewer, finders)"
Task: "Create models/actions/environment_secret.go"
Task: "Create models/actions/environment_variable.go"
Task: "Create models/actions/deployment.go (ActionDeployment, DeploymentStatus, conditional transitions)"
Task: "Create models/actions/deployment_decision.go"
Task: "Create models/actions/deployment_gate.go"
Task: "Define actions:environment:* audit actions in models/audit/action.go"
```

## Parallel Example: User Story 1

```bash
Task: "TestValidateEnvironment in services/actions/environment_test.go"
Task: "TestActionsEnvironment/SecretIsolation in tests/integration/actions_environment_test.go"
Task: "API structs in modules/structs/repo_actions_environment.go + converters"
Task: "Templates environment_list.tmpl / environment_edit.tmpl + navbar entry"
```

## Parallel Example: User Story 2

```bash
Task: "TestDeploymentReviewEligibility in services/actions/deployment_review_test.go"
Task: "TestReleaseDeploymentOnce in services/actions/environment_gate_test.go"
Task: "Reviewer email in services/mailer/mail_deployment_review.go + template"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup and Phase 2 Foundational
2. Phase 3 (US1): environment-scoped secrets with the gate chokepoint and claim-time check
3. **STOP and VALIDATE**: quickstart scenario 1 and `TestActionsEnvironment/SecretIsolation`
4. It can ship behind `ENABLE_ENVIRONMENTS` (default off)

### Incremental Delivery (matches plan.md "Delivery increments")

1. Foundation → US1 → US2 (P1: secrets plus required reviewers)
2. US3 → US4 → US8 (P2 plus re-runs: completes the first release from spec Assumptions)
3. US5, US6, US7, US9 (second release)

Each increment is tested on its own and ships behind the feature switch.

---

## Notes

- Decision (no one available to ask): test tasks are included because plan.md and quickstart.md define them and AGENTS.md requires tests. The spec does not ask for TDD.
- Decision: the P3 stories are ordered US8 first because spec Assumptions put US8 in the first release. The others follow in spec order.
- Decision: repository environment CRUD and the secret/variable API are in US1, and the pending/approve API is in US2, following plan.md increment 2. US9 adds only the history API and the API-only parity test.
- Decision: the gate `X-Gitea-Delivery` UUID is derived from the gate row ID (T066). data-model.md has no column for it, and contracts/gate-protocol.md requires the same value on every retry.
- Decision: a release with only a wait timer records a system decision (T052) so every protected deployment has a matching record (FR-036).
- Commit after each task or logical group, using Conventional Commits with an `Assisted-by` trailer (AGENTS.md).

## Implementation notes

Decisions made during `/speckit-implement` (no one available to ask):

- Release (T036): `releaseDeployment` moves only the deployment `waiting → approved` (conditional update, once) and re-emits the run; the job emitter then moves the job `Blocked → Waiting` through `PrepareToStartJobWithConcurrency`. Moving the job directly would bypass job concurrency and `max-parallel`. Exactly-once still holds through the two conditional updates.
- Gate token (T010, T066): the plaintext token is derived as HMAC(`SECRET_KEY`, deployment ID + random salt), so retries resend the same token without storing it; only hash, salt and last eight characters are stored.
- Gate delivery (T066): gate rows started inside the emitter transaction are enqueued after it commits (an immediate queue would otherwise deliver while the transaction holds the database); rows started in other transactions are delivered by the 15-second sweep.
- External gate removal through the API (T069): send `"external_gate": {"url": ""}`; `null` keeps the current gate, because the option struct cannot tell `null` from a missing field.
- The gate decision route (T069) skips user authentication only for that exact route; Gitea has no API rate limiter to put it behind.
- `TestReleaseDeploymentOnce` (T032) runs the two approvals sequentially and asserts the second release is a no-op: unit tests use SQLite, where concurrent writers fail with "database is locked" rather than exercising the race.
- The fork pull-request case of T016 is covered by the `TestOverlayEnvironmentValues` unit test instead of an integration test, which would need a fork, a pull request and a `pull_request_target` workflow.
- Break-glass (T078) uses an inline reason form in the review panel instead of a separate modal.
- Job error summaries such as `Environment "nope" not found` are stored as job summary content, like other job errors, so they are English and need no locale key.
- `make swagger-check` reports the regenerated spec as uncommitted; the spec itself was regenerated with `make generate-swagger`.
- The companion docs PR content and the release note (T083) are in [docs-companion.md](docs-companion.md).

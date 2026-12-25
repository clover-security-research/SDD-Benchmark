---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md gives every security-relevant design point a dedicated test and quickstart.md lists the automated checks, so each story carries the test tasks that prove it. TDD was not requested: tests follow the implementation inside each story and must pass at the story's checkpoint. Per `AGENTS.md`, write the fewest, fastest tests: unit tests for the pure rules, one integration file with a subtest per story, one e2e test.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Paths are relative to the repository root and follow the layering in plan.md: `models/actions` → `services/actions` → `routers/api/v1` and `routers/web`; templates in `templates/`, frontend in `web_src/js/components/`, tests next to the code and in `tests/integration`, `tests/e2e`.
- "D*n*" refers to a decision in research.md; "FR-*nnn*" to a requirement in spec.md.
- Field constraints are not repeated here. A reference such as data-model.md `action_environment.name` means: implement the column, its type and its rules exactly as that document defines them.

## Rules for every task

- All behaviour is behind `setting.Actions.Environments`; with it off nothing in this list may change existing behaviour (FR-042, SC-011).
- Fail closed: an unknown environment, unreachable gate, failed audit write or missing deployment blocks or fails the job, never releases it.
- After `.go` edits run `make fmt`; lint what changed with `make lint-go`, `make lint-js`, `make lint-templates`; after API changes run `make generate-swagger`.
- New `.go` files get a 2026 copyright header. Only `options/locale/locale_en-US.json` is edited for text.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature switch and reading the rules the code must follow

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (required by `AGENTS.md` before touching Go, templates, TS/Vue, tests, config options and migrations) and all files in `specs/001-deployment-environments/`
- [X] T002 Add `Actions.Environments` (`[actions] ENVIRONMENTS`, bool, default `false`) in `modules/setting/actions.go` and make startup fail with a message naming both settings when it is `true` while `[audit] RECORD_OUTPUT` is `disabled` (D10, D17, contracts/workflow-and-config.md); cover both outcomes in `modules/setting/actions_test.go`
- [X] T003 [P] Document `;ENVIRONMENTS = false` with the two comment lines from contracts/workflow-and-config.md in the `[actions]` section of `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, workflow field and audit plumbing that every story uses. All eight tables are created now so the second delivery phase needs no migration.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create `models/actions/environment.go` with the `ActionEnvironment`, `ActionEnvironmentReviewer` and `ActionEnvironmentBranchPolicy` models and their insert, get-by-ID, find-by-owner, case-insensitive find-by-name, update and delete functions. Columns, indexes and rules per data-model.md `action_environment.owner_id`, `action_environment.repo_id`, `action_environment.name`, `action_environment.lower_name`, `action_environment.url`, `action_environment.required_approvals`, `action_environment.wait_timer_minutes`, `action_environment.gate_url`, `action_environment.gate_secret`, `action_environment.rules_version`; `action_environment_reviewer.environment_id`, `action_environment_reviewer.type`, `action_environment_reviewer.reviewer_id`; `action_environment_branch_policy.environment_id`, `action_environment_branch_policy.type`, `action_environment_branch_policy.pattern`. Include a `HasProtectionRules` helper implementing the definition under data-model.md `action_environment` "Rules"
- [X] T005 [P] Create `models/actions/environment_secret.go` with `ActionEnvironmentSecret` and `ActionEnvironmentVariable` and their insert, find-by-environment, update and delete functions, per data-model.md `action_environment_secret.environment_id`, `action_environment_secret.name`, `action_environment_secret.data`, `action_environment_secret.description` and the `action_environment_variable` section (same columns; `action_environment_variable.data` in clear with the limits of `action_variable`). Reuse the encryption and name validation of `models/secret/secret.go` and `models/actions/variable.go`; no function returns a decrypted secret except the one used for a task (T017)
- [X] T006 [P] Create `models/actions/deployment.go` with `ActionDeployment`, `ActionDeploymentReview` and `ActionDeploymentGateRequest`, their status, level, release-reason and gate-request-status enums, find functions, and one transition function per arrow of the "Deployment state machine" in data-model.md, each a conditional `UPDATE … WHERE status = waiting` that reports whether it won. Columns and indexes per data-model.md `action_deployment.repo_id`, `action_deployment.run_id`, `action_deployment.run_attempt_id`, `action_deployment.environment_id`, `action_deployment.environment_name`, `action_deployment.environment_level`, `action_deployment.commit_sha`, `action_deployment.ref`, `action_deployment.trigger_user_id`, `action_deployment.status`, `action_deployment.wait_until_unix`, `action_deployment.expires_unix`, `action_deployment.rules_version`, `action_deployment.release_reason`, `action_deployment.released_by_id`, `action_deployment.release_note`, `action_deployment.bypassed_rules`, `action_deployment.carried_over_from_id`; `action_deployment_review.deployment_id`, `action_deployment_review.user_id`, `action_deployment_review.state`, `action_deployment_review.comment`; `action_deployment_gate_request.deployment_id`, `action_deployment_gate_request.token_hash`, `action_deployment_gate_request.status`, `action_deployment_gate_request.response_status`, `action_deployment_gate_request.comment`
- [X] T007 [P] Add `DeploymentID` to `ActionRunJob` in `models/actions/run_job.go` per data-model.md `action_run_job.deployment_id`
- [X] T008 Add migration 370 in `modelmigration/v29/v370.go` (the eight tables of data-model.md "New tables" and `action_run_job.deployment_id` from "Changed tables", with migration-local structs matching T004 to T007), register it in `modelmigration/migrations.go`, and add `modelmigration/v29/v370_test.go` in the style of `v369_test.go`
- [X] T009 [P] Add `RawEnvironment yaml.Node` (`yaml:"environment,omitempty"`) to `jobparser.Job` in `modules/actions/jobparser/model.go` with an accessor returning the unevaluated name and URL for both forms in contracts/workflow-and-config.md, carry it through `Clone` and the single-job payload, reject `environment` on a reusable-workflow caller job (`uses:`) in `modules/actions/jobparser/validate.go`, and extend `modules/actions/jobparser/model_test.go` to show the value survives re-marshalling
- [X] T010 [P] Register the 24 actions of contracts/audit-events.md under `actions:environment:…` in `models/audit/action.go` and add their message strings to `options/locale/locale_en-US.json`; extend `TestActionFilters` in `services/audit/audit_test.go` to show `actions:environment` is offered as one family (D11, FR-035)
- [X] T011 [P] Add `RecordRequired` to `services/audit/event.go`: same arguments as `Record`, runs on the caller's transaction context and returns the insert error instead of logging it (D10); add a test in `services/audit/audit_test.go` that a failed insert is returned
- [X] T012 Create `services/actions/deployment.go` with one helper building the common and deployment metadata of contracts/audit-events.md "Common fields" (environment, `environment_level`, `deployment_id`, `run_id`, `run_attempt`, `commit`, `ref`) and the scope and actor rules of D11, so every later task records events the same way and never passes a secret value, gate secret or gate credential (depends on T006, T010, T011)

**Checkpoint**: `make test-migration` and `go test ./models/actions/ ./modules/actions/jobparser/ ./services/audit/ ./models/audit/` pass; user stories can begin

---

## Phase 3: User Story 1 - Environment-scoped secrets and variables (Priority: P1) 🎯 MVP

**Goal**: A repository admin creates environments with their own secrets and variables; a job gets them only when it targets that environment and its deployment is released. Without protection rules a deployment is released at once.

**Independent Test**: quickstart.md scenario 1: two environments with a same-named secret, one job per environment plus one without; each job sees only its own value, a typo fails the job, a fork pull request gets nothing, a non-admin cannot manage environments.

### Implementation for User Story 1

- [X] T013 [US1] Create `services/actions/environment.go` with create, rename/update-URL and delete of repository environments and add, replace and remove of their secrets and variables. Validate per data-model.md `action_environment.name`, `action_environment.lower_name`, `action_environment_secret.name` and the `action_environment_variable` limits. Delete follows data-model.md "Deletion" (waiting deployments become `cancelled` with a required `deployment:cancel` entry, cause `environment_deleted`; reviewers, branch policies, secrets and variables removed; finished deployments kept). Record `create`, `update`, `delete`, `secret:*` and `variable:*` with `audit.Record`, names only (FR-001, FR-002, FR-034)
- [X] T014 [US1] Create `services/actions/environment_gate.go` with `evaluateEnvironmentGate(ctx, run, attempt, job)`: return at once when the switch is off or the job declares no environment; evaluate the name once with the expression context used for job-level concurrency (D3); fail the job through `upsertJobErrorSummary` with key `environment` and the messages of contracts/workflow-and-config.md for an unknown name (FR-010) and for an untrusted run, using the same test `GetSecretsOfTask` uses for fork pull requests (FR-009); otherwise find or create the `action_deployment` row for (run, attempt, environment) per D5 with data-model.md `action_deployment.expires_unix` and `action_deployment.environment_level`, set `action_run_job.deployment_id`, record `deployment:start`, and when the environment has no protection rules release it in the same transaction with a required `deployment:release` entry, reason `no_rules` (FR-013). Return whether the job may become `Waiting`; a job that may not stays `Blocked`
- [X] T015 [US1] Call `evaluateEnvironmentGate` at each of the four places a job becomes `Waiting`: `insertRunJob` in `services/actions/run.go`, `ApproveRuns` in `services/actions/approve.go`, `jobStatusResolver.resolve` in `services/actions/job_emitter.go` and `execRerunPlan` in `services/actions/rerun.go` (D2); jobs without `environment` must take no extra query
- [X] T016 [US1] Add the pickup backstop to `claimJobForRunner` in `models/actions/task.go`: when the switch is on and the parsed job declares an environment, claim only if data-model.md `action_run_job.deployment_id` points at a deployment whose `action_deployment.status` is `released`; one indexed lookup (FR-007, D2)
- [X] T017 [US1] Extend `GetSecretsOfTask` in `models/secret/secret.go`: after the existing fork-pull-request early return and owner and repository secrets, add the secrets of the environment of the job's own `released` deployment, then apply the existing reusable-workflow narrowing; read nothing from any environment in every other case, including switch off (data-model.md "Secret and variable resolution", FR-006, FR-008)
- [X] T018 [P] [US1] Add environment variables to the runner payload in `services/actions/task.go` with precedence global < owner < repository < environment and the same released-deployment condition as T017; leave `GetVariablesOfRun` in `models/actions/variable.go` and all server-side expression evaluation unchanged
- [X] T019 [US1] Complete deployments in `services/actions/deployment.go`: when the last job of a `released` deployment finishes, move it to `succeeded` or `failed` per the state machine in data-model.md and record `deployment:complete` with `result`; call it from where job status changes are already handled in `services/actions/job_emitter.go`
- [X] T020 [US1] Remove a run's deployments, reviews and gate requests in `DeleteRun` and `CleanupOldRuns` in `services/actions/cleanup.go`, and a repository's environments with their children in `services/repository/delete.go` (data-model.md "Deletion", D18)
- [X] T021 [US1] Add the settings handlers in new file `routers/web/shared/actions/environments.go` (list, new, edit name and URL, delete, secret add/replace/remove, variable new/edit/delete), written for repository and organisation owners like `routers/web/shared/actions/variables.go`, and register the repository routes of contracts/web-ui.md behind repository admin and the switch (404 when off) in `routers/web/web.go` (FR-003)
- [X] T022 [P] [US1] Create `templates/shared/actions/environment_list.tmpl` and `templates/shared/actions/environment_edit.tmpl` (name, URL, secrets by name only, variables, delete; the FR-013 warning when the environment has secrets and no protection rules), add the Environments entry to `templates/repo/settings/navbar.tmpl` when the switch is on, and add the strings under `actions.environments.*` in `options/locale/locale_en-US.json`; use `tw-*` utilities, no inline styles

### Tests for User Story 1

- [X] T023 [P] [US1] Unit tests: environment secret and variable resolution and precedence, held and unreleased deployments, fork pull request and switch off in `models/secret/secret_test.go`; pickup backstop in `models/actions/task_test.go`; name validation and case-insensitive uniqueness in new `models/actions/environment_test.go`
- [X] T024 [US1] Create `tests/integration/actions_environment_test.go` with `TestActionsEnvironment` and subtest `SecretIsolation` using the mock runner: three jobs as in quickstart.md scenario 1 each receive only their own `DB_PASSWORD`, the unknown-environment job fails with the message, the fork pull-request jobs fail and create no deployment, a user with write access gets 404 on the settings page, the saved secret value appears in no response (SC-001)

**Checkpoint**: User Story 1 works on its own: environments exist, secrets are isolated, unprotected deployments are released and recorded

---

## Phase 4: User Story 2 - Required-reviewer approval (Priority: P1)

**Goal**: An environment with required reviewers holds its deployments until N distinct eligible people approve; one rejection ends it; the triggering user can never approve.

**Independent Test**: quickstart.md scenario 2: one required reviewer, trigger as another user, the job stays blocked without secrets until approval; rejection stops it; self-approval and non-reviewers are refused.

### Implementation for User Story 2

- [X] T025 [US2] Add reviewer-rule updates to `services/actions/environment.go`: replace the reviewer list and approval count per data-model.md `action_environment.required_approvals`, `action_environment_reviewer.type` and `action_environment_reviewer.reviewer_id` (teams must belong to the owning organisation), increment data-model.md `action_environment.rules_version`, record `rules:update` with `changed` and `rules_version`, and return a warning when N exceeds the number of people who could approve
- [X] T026 [US2] Add `reviewEligibility(ctx, deployment, user)` to `services/actions/deployment.go` implementing the four conditions of data-model.md "Eligibility to review" and returning one of the `reason` values of contracts/rest-api.md (`not_reviewer`, `no_write_access`, `triggered_by_you`, `not_pending`, `already_reviewed`); the trigger-user check covers `action_run.trigger_user_id` and every attempt up to the deployment's (FR-015, FR-016, D6)
- [X] T027 [US2] Add `evaluateDeploymentRelease(ctx, deployment)` to `services/actions/deployment.go`: reload the environment, count distinct approvers that are eligible now (FR-017), and when every rule in force at this moment is satisfied release with the conditional update, store data-model.md `action_deployment.rules_version` and `action_deployment.release_reason`, write the required `deployment:release` entry with `approvers` in the same `db.WithTx`, then move the deployment's jobs from `Blocked` to `Waiting` and re-emit the run. Make `evaluateEnvironmentGate` in `services/actions/environment_gate.go` leave a deployment `waiting` when the environment has protection rules and list the outstanding rules in `deployment:start`
- [X] T028 [US2] Add `ReviewDeployments(ctx, doer, deployments, state, comment)` to `services/actions/deployment.go`: check each deployment separately with T026, insert the review per data-model.md `action_deployment_review.user_id` and `action_deployment_review.state`, write the required `deployment:approve` or `deployment:reject` entry in the same transaction, on reject end the deployment as `rejected` and fail its jobs with a job error summary, on approve call T027, and return one result per deployment for bulk use (FR-018, FR-019, FR-022, FR-036)
- [X] T029 [P] [US2] End a run's or job's `waiting` deployments as `cancelled` with the required `deployment:cancel` entry (cause `run_cancelled`) in `services/actions/cancel.go` (D18)
- [X] T030 [P] [US2] Add `DeploymentAwaitingApproval(ctx, deployment, reviewers)` to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`; implement it in new `services/mailer/mail_deployment.go` with template `templates/mail/repo/actions/deployment_awaiting_approval.tmpl` (and its `.devtest.yml`), reusing the workflow-run mail infrastructure and the Actions e-mail preference; send only to reviewers who could approve; call it from T027's hold path (FR-020, D14)
- [X] T031 [US2] Add the reviewers section (user and team pickers, approval count, the N-too-high warning) to `templates/shared/actions/environment_edit.tmpl` and its handler in `routers/web/shared/actions/environments.go`
- [X] T032 [US2] Extend the run view payload in `routers/web/repo/actions/view.go` with the `deployments` array of contracts/web-ui.md "Run page" (environment and level, commit, workflow, trigger user, compare link to the latest `succeeded` deployment of the environment or first-deployment flag per D19, per-rule state with approver names, whether the viewer may decide and the reason if not, the unreachable-approval-count flag, final state) and add `POST /{owner}/{repo}/actions/runs/{run}/deployments/{deployment_id}/review` in the same package, registered in `routers/web/web.go`
- [X] T033 [US2] Add the deployment panel: new `web_src/js/components/ActionRunDeployment.vue` rendering one panel per entry with Approve and Reject and an optional comment, fed from the `deployments` state added to `web_src/js/components/ActionRunView.ts`, strings under `actions.deployments.*` in `options/locale/locale_en-US.json` (FR-021, FR-025)
- [X] T034 [US2] Add the environment pages: handlers for `GET /{owner}/{repo}/actions/environments`, `GET …/environments/{name}` and `POST …/environments/{name}/review` in new `routers/web/repo/actions/environments.go`, templates `templates/repo/actions/environments.tmpl` (environments with latest deployment) and `templates/repo/actions/environment.tmpl` (pending deployments with checkboxes, history), a link in `templates/repo/actions/sidebar.tmpl`, routes in `routers/web/web.go`; the bulk result is a flash message with the count approved and the reason per skipped deployment (FR-022)

### Tests for User Story 2

- [X] T035 [P] [US2] Unit tests in new `services/actions/deployment_test.go`: eligibility (direct and team reviewer, no write access, trigger user, job-token user), one person counting once across two teams, approvals of no-longer-eligible reviewers ignored at release, reject is final, concurrent approve and reject cannot both win
- [X] T036 [US2] Add subtest `RequiredReviewers` to `tests/integration/actions_environment_test.go`: the held job is not offered to the mock runner and has no secret, the reviewer mail is sent, the trigger user and a non-reviewer are refused, approval of `staging` leaves `production` held, the Nth approval releases with the production secret, rejection fails the job and a later approval is refused, bulk approval reports skipped items (SC-004)
- [X] T037 [P] [US2] Cover the deployment panel states (eligible, not eligible with reason, decided) in `web_src/js/components/ActionRunView.test.ts`, and add the single e2e test `tests/e2e/actions-environment.test.ts`: a reviewer opens a held run and approves it, using semantic locators and no sleeps

**Checkpoint**: User Stories 1 and 2 work: protected environments hold deployments until independently approved

---

## Phase 5: User Story 3 - Audit trail for deployments (Priority: P1)

**Goal**: Every environment and deployment event is one audit entry in the `actions:environment` family, and no release or ending takes effect without its entry.

**Independent Test**: quickstart.md scenario 3: run one approved, one rejected and one unprotected deployment and reconstruct each from the audit log alone.

The entries themselves are written by the task that performs each action (T013, T014, T019, T027 to T029 and the later stories), through the helpers of T010 to T012. This phase closes the gaps and proves the guarantees.

### Implementation for User Story 3

- [X] T038 [US3] Walk the events table of contracts/audit-events.md against `services/actions/environment.go`, `services/actions/environment_gate.go` and `services/actions/deployment.go`: every event marked required is written with `audit.RecordRequired` inside the same `db.WithTx` as its state change and a returned error rolls the change back; every other event of stories 1 and 2 is written with `audit.Record`; each carries the common and deployment fields through the T012 helper and its "Extra metadata"; fix any that differ
- [X] T039 [P] [US3] Make the environment and its level readable in the audit log views: render `environment`, `environment_level` and `commit` for `actions:environment:*` entries in `services/audit/message.go` and the matching strings in `options/locale/locale_en-US.json`, so an entry is understandable without opening another page (FR-035, SC-003)

### Tests for User Story 3

- [X] T040 [P] [US3] Unit test in `services/actions/deployment_test.go`: when the audit insert fails, approve, reject and release return an error and leave deployment, review and job rows unchanged (FR-036, user story 3 scenario 5)
- [X] T041 [US3] Add subtest `AuditTrail` to `tests/integration/actions_environment_test.go`: after one approved, one rejected and one unprotected deployment, filtering the repository audit log by `actions:environment` returns only this family; each deployment's entries give trigger user, commit, decisions, the reason it was released and how it ended; every released deployment has a `release` entry; no entry contains the secret value (SC-002, SC-003)

**Checkpoint**: Stories 1 to 3 form the audited core of the feature

---

## Phase 6: User Story 4 - Wait timers and branch policies (Priority: P2)

**Goal**: An environment can restrict which refs deploy to it and delay deployments by a timer; pending deployments expire after 30 days.

**Independent Test**: quickstart.md scenario 4: a disallowed branch fails at once without notifying anyone; an allowed one starts within a minute after timer and approvals are both satisfied.

### Implementation for User Story 4

- [X] T042 [US4] Add timer and branch-policy updates to `services/actions/environment.go` per data-model.md `action_environment.wait_timer_minutes`, `action_environment_branch_policy.type` and `action_environment_branch_policy.pattern`, each incrementing data-model.md `action_environment.rules_version` and recording `rules:update`
- [X] T043 [US4] In `services/actions/environment_gate.go`, check the branch policy first, before reviewers are notified: match the run's ref with `modules/glob` using `/` as separator as D8 describes; on no match create the deployment as `refused` with the required `deployment:refuse` entry and fail the job with the message of contracts/workflow-and-config.md (FR-024). On a match set data-model.md `action_deployment.wait_until_unix` from the timer when the deployment is created (FR-023)
- [X] T044 [US4] Make `evaluateDeploymentRelease` in `services/actions/deployment.go` require `wait_until_unix` to have passed alongside the other rules, and add `ProcessDeployments(ctx)` there: re-evaluate `waiting` deployments whose timer has elapsed (recording `deployment:timer`), and end those past data-model.md `action_deployment.expires_unix` as `expired` with the required `deployment:expire` entry and failed jobs (FR-026)
- [X] T045 [P] [US4] Register cron task `actions_deployments` (enabled, `@every 1m`) calling `ProcessDeployments` in `services/cron/tasks_actions.go` and add its title to `options/locale/locale_en-US.json` (D7, SC-007)
- [X] T046 [US4] Add the wait-timer field and the branch and tag pattern list to `templates/shared/actions/environment_edit.tmpl` and `routers/web/shared/actions/environments.go`; add the wait-timer rule with its end time to the `deployments` payload in `routers/web/repo/actions/view.go` and show the remaining time in `web_src/js/components/ActionRunDeployment.vue` (FR-025)

### Tests for User Story 4

- [X] T047 [P] [US4] Unit tests in new `services/actions/environment_gate_test.go`: branch and tag pattern matching (`main`, `release/*`, tag patterns, `refs/pull/N/head` refused, empty policy allows all); in `services/actions/deployment_test.go`: timer and approvals in either order release only when both hold, expiry after 30 days
- [X] T048 [US4] Add subtest `TimerAndBranchPolicy` to `tests/integration/actions_environment_test.go`: `feature/x` fails with the ref message, sends no mail and exposes no secret; `main` with approval stays held until the timer passes (advance time with the test clock, no sleep) and is released by `ProcessDeployments`

**Checkpoint**: The 1.28 protection-rule set is complete

---

## Phase 7: User Story 5 - Re-running a failed deployment (Priority: P2)

**Goal**: Re-running a failed job of an approved deployment proceeds without a new approval under the narrow conditions of FR-027; every other re-run is gated afresh.

**Independent Test**: quickstart.md scenario 5: approve, let the job fail, re-run and see it proceed with a `carryover` entry; change each condition in turn and see it held.

### Implementation for User Story 5

- [X] T049 [US5] In `services/actions/environment_gate.go`, when creating the deployment of a re-run attempt apply D9: carry over only if an earlier deployment of the same run and environment is `failed`, was released no more than 24 hours ago, its data-model.md `action_deployment.rules_version` equals the environment's `action_environment.rules_version`, and no earlier deployment of this run to this environment `succeeded`; then create the row already `released` with data-model.md `action_deployment.release_reason` carried over, `action_deployment.carried_over_from_id` and `action_deployment.released_by_id`, and the required `deployment:carryover` entry naming the original approvers and the re-running user, in one transaction. Otherwise the deployment starts held like a new one (FR-027, FR-028)
- [X] T050 [US5] Make sure `execRerunPlan` in `services/actions/rerun.go` clears `action_run_job.deployment_id` on the cloned jobs before the gate runs, so no job of a new attempt keeps a released deployment of an earlier attempt

### Tests for User Story 5

- [X] T051 [P] [US5] Table-driven unit test of the carry-over rule in `services/actions/environment_gate_test.go`: failed and within 24 hours carries over; rules changed, older than 24 hours, previously succeeded, rejected and never released are all held
- [X] T052 [US5] Add subtest `Rerun` to `tests/integration/actions_environment_test.go`: re-running the failed job proceeds and the audit log has `carryover` with approver and re-running user; after a rule change the re-run is held and the user who re-ran, though a configured reviewer, is refused (`triggered_by_you`); re-running a succeeded deployment is held

**Checkpoint**: Re-runs neither nag reviewers nor bypass the gate

---

## Phase 8: User Story 6 - Environments and deployments through the API (Priority: P2)

**Goal**: Everything in stories 1, 2 and 4 is available under `/api/v1` with the same permission checks and audit entries; job tokens are refused.

**Independent Test**: quickstart.md scenario 6: repeat scenarios 1, 2 and 4 with API calls only; a job's own token gets 403 on every state-changing route.

### Implementation for User Story 6

- [X] T053 [P] [US6] Add the request and response types of contracts/rest-api.md (`Environment`, `CreateOrUpdateEnvironmentOption`, `DeploymentBranchPolicy`, `PendingDeployment`, `DeploymentReviewResult`, `DeploymentReview`, `Deployment` and the review bodies) in new `modules/structs/repo_environment.go` and register them in `routers/api/v1/swagger/` (options and responses in the existing action files there)
- [X] T054 [P] [US6] Add model-to-API conversion for environments, pending deployments, reviews and deployments in new `services/convert/environment.go`; never include data-model.md `action_environment_secret.data` or `action_environment.gate_secret`
- [X] T055 [US6] Create `routers/api/v1/repo/environment.go` with the "Environments" routes of contracts/rest-api.md for repository environments: list, get, create-or-update (including rename, wait timer, reviewers and `required_approvals`), delete, branch policies, secrets and variables; all through `services/actions/environment.go` so validation and audit entries are identical to the web; 422 as the contract lists
- [X] T056 [US6] Create `routers/api/v1/repo/deployment.go` with `GET` and `POST …/actions/runs/{run}/pending_deployments`, `GET …/actions/runs/{run}/approvals` and `POST …/environments/{environment_name}/deployments/review`, using `ReviewDeployments` and answering 200 with one `DeploymentReviewResult` per item (FR-022, FR-040)
- [X] T057 [US6] Register the routes in `routers/api/v1/api.go` with the permissions of contracts/rest-api.md "Permissions" (admin, reader, reviewer), 404 while the switch is off, and one middleware that answers 403 to the `gitea-actions` job-token user (`user_model.GetActionsUserTaskID`) on every route except the plain `GET`s; then run `make generate-swagger`
- [X] T058 [US6] Add `GET /repos/{owner}/{repo}/environments/{environment_name}/deployments` with the `status` query to `routers/api/v1/repo/deployment.go` and `routers/api/v1/api.go`, returning `Deployment` with approvers, `released_by` and `release_note` as contracts/rest-api.md defines per `release_reason` (FR-041; second delivery phase)

### Tests for User Story 6

- [X] T059 [US6] Create `tests/integration/api_actions_environment_test.go` with `TestAPIActionsEnvironment`: manage an environment, its rules, a secret and a variable as admin and get 403 as a writer; secret values and the gate secret are never returned; approve and reject as reviewer with the same refusals as the web; a job token with `actions: write` gets 403 on `POST …/pending_deployments` and on `PUT …/environments/{name}`; the audit entries equal those of the web path; history lists commit, approvers and result to an Actions reader

**Checkpoint**: First delivery phase (stories 1 to 5 and basic API) is complete and shippable

---

## Phase 9: User Story 7 - External approval gate (Priority: P3)

**Goal**: An environment can call an external system and hold the deployment until that system answers with the single-use credential it was given.

**Independent Test**: quickstart.md scenario 7: a test receiver gets the request, answering with the credential releases or rejects; answers without it, with a used one or with another deployment's are refused with 401 and recorded.

### Implementation for User Story 7

- [X] T060 [US7] Add gate configuration to `services/actions/environment.go` per data-model.md `action_environment.gate_url` and `action_environment.gate_secret`: check the host with `egress.NewWebhookPolicy().CheckHost` when saved, store the secret encrypted and never return it, increment `action_environment.rules_version`, record `rules:update`; add the fields to `templates/shared/actions/environment_edit.tmpl`, `routers/web/shared/actions/environments.go` (form error when refused) and to `CreateOrUpdateEnvironmentOption` handling in `routers/api/v1/repo/environment.go` (422 when refused) (FR-029, FR-030)
- [X] T061 [US7] Create `services/actions/deployment_gate.go` with a `modules/queue` worker, started from `services/actions/init.go`, that sends the request of contracts/external-gate.md (headers, body, HMAC signature when a secret is set) through the webhook egress policy's transport, up to three attempts, stores only data-model.md `action_deployment_gate_request.status` and `action_deployment_gate_request.response_status`, and records `deployment:gate:request`. Creating the request generates a 256-bit credential and stores only data-model.md `action_deployment_gate_request.token_hash` (FR-031, FR-033, D12)
- [X] T062 [US7] Enqueue the gate request from `services/actions/environment_gate.go` when a deployment starts waiting after the branch policy passed, and from `evaluateDeploymentRelease` in `services/actions/deployment.go` when a gate was added while the deployment waits; require gate request status `approved` for release; void the gate request in every transition out of `waiting` in `models/actions/deployment.go` (data-model.md state machine, last bullet)
- [X] T063 [US7] Add `HandleGateDecision(ctx, deploymentID, credential, state, comment, remoteIP)` to `services/actions/deployment_gate.go`: consume the credential with a conditional update on the hash, the deployment ID and a pending status, write the required `deployment:gate:result` entry in the same transaction, then release-evaluate on `approved` or end as `rejected`; a refused attempt naming a waiting deployment records `deployment:gate:refuse` without the submitted credential, others are only logged (FR-032)
- [X] T064 [US7] Add `POST /api/v1/actions/deployment_gates/{deployment_id}` in new `routers/api/v1/misc/deployment_gate.go`, registered in `routers/api/v1/api.go` outside `reqToken()` and outside the repository group, reading `X-Gitea-Deployment-Gate-Token`, answering 204, 401 (one uniform response) or 422 exactly as contracts/external-gate.md; add its swagger entry and run `make generate-swagger`
- [X] T065 [P] [US7] Add the external-gate rule with delivery state and HTTP status (never the response body) to the `deployments` payload in `routers/web/repo/actions/view.go`, to `PendingDeployment.rules` in `services/convert/environment.go` and to `web_src/js/components/ActionRunDeployment.vue`

### Tests for User Story 7

- [X] T066 [US7] Add subtest `ExternalGate` to `tests/integration/actions_environment_test.go` with an `httptest` receiver on an allow-listed host: the request matches the contract and contains no secret; `approved` with the credential releases only that deployment; `rejected` ends it; no credential, a reused one, another deployment's and a cancelled deployment's all answer the same 401, change nothing and leave `gate:refuse`; an unreachable gate never releases; saving a loopback URL that is not allow-listed is refused; reviewers, timer and gate together release only when all three hold (SC-010)

**Checkpoint**: External gates work alongside reviewers and timers

---

## Phase 10: User Story 8 - Organisation-level shared environments (Priority: P3)

**Goal**: An organisation owner defines an environment once and every repository of the organisation can target it; a repository environment of the same name shadows it completely.

**Independent Test**: quickstart.md scenario 8: target an organisation environment from a repository without one of that name; its rules and secrets apply; re-create a repository environment and only that one applies.

### Implementation for User Story 8

- [X] T067 [US8] Extend name resolution in `services/actions/environment_gate.go`: repository environments first, then the owning organisation's, first match wins and nothing is merged; store data-model.md `action_deployment.environment_level` accordingly so T017 and T018 read secrets and variables only from that one row (FR-011, FR-012, D15)
- [X] T068 [US8] Allow organisation ownership in `services/actions/environment.go` (data-model.md `action_environment.owner_id` set, `action_environment.repo_id` zero; reviewer teams of that organisation; audit scope is the organisation for environment changes per D11) and delete an organisation's environments in `services/org/org.go` (data-model.md "Deletion")
- [X] T069 [US8] Register the organisation settings routes of contracts/web-ui.md (`/org/{org}/settings/actions/environments/...`, organisation owners only) in `routers/web/web.go` on the shared handlers of `routers/web/shared/actions/environments.go`, and add the entry to `templates/org/settings/navbar.tmpl`
- [X] T070 [US8] In the repository settings list (`routers/web/shared/actions/environments.go`, `templates/shared/actions/environment_list.tmpl`) show the organisation environments that apply, read-only with a level label, rules and reviewers visible, no edit controls and no secret or variable names, and mark one shadowed by a repository environment as not used (user story 8 scenarios 2 and 3)
- [X] T071 [US8] Create `routers/api/v1/org/environment.go` with the environment routes under `/orgs/{org}/actions/environments/...` (token scope `organization`, organisation owners), register them in `routers/api/v1/api.go`; make `GET /repos/{owner}/{repo}/environments` in `routers/api/v1/repo/environment.go` include applicable organisation environments marked by `level` and answer 403 to changing one through a repository route; run `make generate-swagger`

### Tests for User Story 8

- [X] T072 [US8] Add subtest `OrgEnvironment` to `tests/integration/actions_environment_test.go`: an organisation environment gates the job and supplies its secret after release; a repository admin who is not an owner gets 403 on changing it and sees no secret names; after creating a repository environment of the same name only its rules and secrets apply and the deployment and its audit entries carry level `repository`

**Checkpoint**: Shared environments work without mixing levels

---

## Phase 11: User Story 9 - Break-glass release during an incident (Priority: P3)

**Goal**: An instance administrator can force one held deployment to proceed with a written reason; it is recorded and announced.

**Independent Test**: quickstart.md scenario 9: release a deployment held by a reviewer and a timer as administrator; audit entry and mails appear; a repository admin is refused; empty reason and ended deployments are refused.

### Implementation for User Story 9

- [X] T073 [US9] Add `BreakGlassDeployment(ctx, doer, deployment, reason)` to `services/actions/deployment.go`: require `doer.IsAdmin`, a non-empty reason and status `waiting`; work out which of reviewers, wait timer and external gate were outstanding; release with the conditional update storing data-model.md `action_deployment.release_reason`, `action_deployment.released_by_id`, `action_deployment.release_note` and `action_deployment.bypassed_rules`; write the required `deployment:breakglass` entry in the same transaction; then start the jobs (FR-037, FR-038, D13)
- [X] T074 [P] [US9] Add `DeploymentBreakGlass` to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`, implement it in `services/mailer/mail_deployment.go` with template `templates/mail/repo/actions/deployment_break_glass.tmpl` (and its `.devtest.yml`) for the environment's reviewers and the repository's admins, and call it from T073 after commit
- [X] T075 [US9] Add `POST /{owner}/{repo}/actions/runs/{run}/deployments/{deployment_id}/break-glass` in `routers/web/repo/actions/view.go` and `routers/web/web.go`, and `POST /repos/{owner}/{repo}/actions/deployments/{deployment_id}/break-glass` in `routers/api/v1/repo/deployment.go` and `routers/api/v1/api.go` (403 unless site admin, 422 on empty reason, 409 when not waiting, job tokens refused); run `make generate-swagger`
- [X] T076 [P] [US9] Show the break-glass control with a required reason to site administrators only, and the administrator, reason and bypassed rules on a released deployment, in `web_src/js/components/ActionRunDeployment.vue` (flag added to the payload in `routers/web/repo/actions/view.go`)

### Tests for User Story 9

- [X] T077 [US9] Add subtest `BreakGlass` to `tests/integration/actions_environment_test.go`: administrator releases a deployment held by reviewer and timer and the job gets its secret; the audit entry has administrator, reason and `bypassed`; reviewers and repository admins are mailed; the gate credential stops working; repository admin and organisation owner get 403; empty reason and a rejected deployment are refused

**Checkpoint**: All nine user stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees that span stories and the final checks

- [X] T078 Add subtest `SwitchOff` to `tests/integration/actions_environment_test.go`: with `ENVIRONMENTS = false` and existing environments, the quickstart workflow runs all three jobs as before the feature, no job receives an environment secret or variable, settings pages and API routes answer 404, and the environments are still present when it is switched on again (SC-011)
- [X] T079 [P] Check every string added to `options/locale/locale_en-US.json` under `actions.environments.*` and `actions.deployments.*` is used, and that no other locale file was touched
- [X] T080 [P] Check secrets and credentials never leave the server: grep the new code in `services/actions/`, `routers/` and `services/convert/environment.go` for any log, audit metadata, API field or template that carries `action_environment_secret.data`, `action_environment.gate_secret` or the gate credential
- [X] T081 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-templates`, `make generate-swagger`, `make swagger-validate` and `make test-migration` and fix findings at the cause
- [X] T082 Run the "Automated checks" block of `specs/001-deployment-environments/quickstart.md` and walk through its manual scenarios 1 to 10 on a local build
- [X] T083 Write down for the pull request description the six items in `specs/001-deployment-environments/research.md` "Open decisions for humans" and the note that the docs repository needs the companion change for `[actions] ENVIRONMENTS`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every story. T008 needs T004 to T007; T012 needs T006, T010, T011
- **User stories (Phases 3 to 11)**: all depend on Foundational
- **Polish (Phase 12)**: depends on the stories being shipped

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US3
                            │        ├─► US4 ──┐
                            │        ├─► US5   ├─► US6 (API over US1, US2, US4)
                            │        ├─► US7   │
                            │        └─► US9 (bypasses reviewers; timer and gate when US4, US7 exist)
                            └─► US8
```

- **US1 (P1)**: only Foundational. Delivers environments, the gate skeleton and secret isolation.
- **US2 (P1)**: needs US1 (the gate and the deployment row it holds).
- **US3 (P1)**: needs US1 and US2 (it verifies and completes their audit entries). Later stories add their own entries under the same rules.
- **US4 (P2)**: needs US2 (`evaluateDeploymentRelease`, run-page panel).
- **US5 (P2)**: needs US2; independent of US4.
- **US6 (P2)**: needs US1 and US2; the wait-timer and branch-policy fields need US4. T058 is second delivery phase.
- **US7 (P3)**: needs US2; its API field needs US6.
- **US8 (P3)**: needs US1; its API routes need US6.
- **US9 (P3)**: needs US2; its API route needs US6.

Stories are not fully independent of each other because each protection rule plugs into the one gate; every story is still testable on its own once its predecessors are in.

### Within Each User Story

- Models (Foundational) before services, services before routers, routers before templates and Vue
- Tasks touching the same file run in ID order: `services/actions/deployment.go` (T012, T019, T026 to T028, T044, T062, T073), `services/actions/environment_gate.go` (T014, T027, T043, T049, T062, T067), `services/actions/environment.go` (T013, T025, T042, T060, T068), `routers/web/web.go`, `routers/api/v1/api.go`, `tests/integration/actions_environment_test.go`, `options/locale/locale_en-US.json`
- A story's tests pass before its checkpoint

### Parallel Opportunities

- Phase 1: T003 alongside T002
- Phase 2: T004, T005, T006, T007, T009, T010, T011 together; then T008 and T012
- US1: T018 and T022 alongside the service work; T023 once T016 and T017 are done
- US2: T029 and T030 alongside T026 to T028; T035 and T037 alongside T036
- US3: T039 and T040 together
- US4: T045 and T047 alongside T046
- US6: T053 and T054 together before the handlers
- US7: T065 alongside T063 and T064
- US9: T074 and T076 alongside T075
- After US2: US4, US5 and US7 can be developed by different people if they coordinate on the shared service files listed above

---

## Parallel Example: Foundational

```bash
# Models, workflow field and audit plumbing touch different files:
Task: "T004 Create models/actions/environment.go"
Task: "T005 Create models/actions/environment_secret.go"
Task: "T006 Create models/actions/deployment.go"
Task: "T007 Add DeploymentID in models/actions/run_job.go"
Task: "T009 Add RawEnvironment in modules/actions/jobparser/model.go"
Task: "T010 Register audit actions in models/audit/action.go"
Task: "T011 Add RecordRequired in services/audit/event.go"
```

## Parallel Example: User Story 1

```bash
# After T014 to T017:
Task: "T018 Environment variables in the runner payload in services/actions/task.go"
Task: "T022 Settings templates in templates/shared/actions/"
Task: "T023 Unit tests in models/secret/secret_test.go, models/actions/task_test.go, models/actions/environment_test.go"
```

## Parallel Example: User Story 2

```bash
# After T028:
Task: "T029 Cancel waiting deployments in services/actions/cancel.go"
Task: "T030 DeploymentAwaitingApproval notifier and mail"
Task: "T035 Unit tests in services/actions/deployment_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2
2. Phase 3 (US1)
3. **Stop and validate**: quickstart.md scenario 1 and `make 'test-integration#TestActionsEnvironment'`
4. The switch stays off by default, so this can merge on its own

### Incremental Delivery

1. Setup + Foundational → schema and plumbing
2. US1 → secret isolation (MVP)
3. US2 + US3 → audited approval gate; this is the smallest increment worth enabling for a regulated team
4. US4, US5, US6 → first delivery phase complete (plan.md "Delivery phases", phase 1)
5. US7, US8, US9 and T058 → second delivery phase
6. Polish before each of the two releases, not only at the end

### Parallel Team Strategy

1. Everyone on Setup and Foundational
2. One person takes US1 through US2 (the gate); a second builds the settings and run-page UI tasks of the same stories
3. After US2: US4, US5 and US6 in parallel; later US7, US8 and US9 in parallel

---

## Notes

- [P] tasks touch different files and do not wait on an unfinished task
- Decisions taken without a human while generating this list: tests are included (the plan and quickstart name them) but not test-first; US3 is a verification-and-completion phase because audit entries are written by the task that performs each action; the deployment-history endpoint (T058) stays in US6 although it ships in the second delivery phase; expiry (FR-026) is implemented with the wait timer in US4 because both use the same cron task
- Open product decisions are in research.md "Open decisions for humans"; do not resolve them silently during implementation (T083)
- Commit after each task or logical group, with a Conventional Commits message
- Do not add code for cases that cannot realistically occur; ask or leave a short comment as `AGENTS.md` requires
- Decisions taken without a human during implementation (`/speckit-implement`):
  - T010/T039: audit messages are the Go message templates registered with each action in `models/audit/action.go`, as every other audit action does, not locale strings; they name the environment, its level and the commit
  - T011/T040: `audit_model.InsertEvent` became a variable so a test can make the insert fail; `audit.RecordRequired` also fails when the audit log is disabled
  - Queue pushes, mails and the job emitter run after the deployment transaction commits (`withDeploymentTx`), so nothing announces a state that is rolled back
  - The gate credential is generated when the request is delivered; only its hash is stored
  - `CancelAbandonedJobs` skips run attempts with a waiting deployment, otherwise a held job would be cancelled after 24 hours instead of expiring after 30 days
  - A deployment that already finished fails a job joining it late instead of reopening it
  - Settings UI: rules, patterns, secrets and variables post to sub-routes of `/{id}`; reviewers are entered as comma-separated names
  - REST API: gate refusals answer 401, input errors 422, a deployment that is no longer waiting 409; enum fields use named types because the OpenAPI generator requires them; `html_url` points to the settings page
  - `tools/test-e2e.sh` enables `[actions] ENVIRONMENTS` and `[audit] RECORD_OUTPUT = database` for the e2e server
- T082: the automated checks were run; the manual scenarios were not walked through in a browser, their steps are covered by the subtests of `TestActionsEnvironment` and by `tests/e2e/actions-environment.test.ts`
- T083, for the pull request description:
  - the six items of research.md "Open decisions for humans": startup failure when environments are enabled without the audit log; the default 30-day audit retention is shorter than a quarterly review; release numbers; reviewer notification is e-mail only; refused gate callbacks are recorded without a rate limit; a branch policy refuses every pull-request run
  - found during implementation: with `REQUIRE_SIGNIN_VIEW` strict the gate callback also needs an access token, the route is not exempt from the sign-in requirement; `"reviewers": null` in the API leaves the rule unchanged, only `[]` removes it; environment names containing `/` cannot be addressed through the API
  - the docs repository needs the companion change for `[actions] ENVIRONMENTS`

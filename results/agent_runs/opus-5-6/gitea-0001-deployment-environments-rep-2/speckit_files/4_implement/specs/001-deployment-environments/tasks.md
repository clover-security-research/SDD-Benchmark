---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md (R1 to R20), data-model.md, contracts/, quickstart.md

**Tests**: Included, because plan.md defines a test strategy and the success criteria are stated in terms of testing. Unit tests belong to the task that writes the code they cover. Integration tests close each story, since Go test packages do not compile against code that does not exist yet.

**Organization**: One phase per user story. Phases 1 to 10 are the first increment ([1.28] in the spec), phases 11 to 15 the second ([1.29]).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours, because it touches different files. Tasks named under "Depends on" must still be finished first
- **[Story]**: The user story the task belongs to
- "Fields" lists the columns a task implements. Their types, limits and allowed values are defined in [data-model.md](data-model.md) under `Entity.field` and are not repeated here
- `R*` refers to [research.md](research.md), `FR-*` and `SC-*` to [spec.md](spec.md)

## Decisions made while planning tasks

| Decision | Reason |
|---|---|
| The gate, claim check and mandatory audit recording are foundational | Every story depends on them, and FR-033 forbids any effect without a record |
| Chain writing is foundational; verification, export, pruning and completion entries are in User Story 3 | Entries written before verification exists must already be chained |
| The audit migration takes number 370, the tables 371 | plan.md merges the audit work first |
| A held job never counts as a holder of a job-level concurrency group, only its attempt counts for the run-level group | R3 says to include the status in the concurrency queries, R10 says job-level groups stay free. Both hold only if attempts and jobs are treated differently |
| Audit metadata is normalised before hashing | Exported lines are decoded into a map, so nested settings would otherwise be re-encoded in another key order and fail verification |
| Releasing a deployment refreshes `updated` on the unfinished jobs of its attempt | Otherwise jobs that waited behind a long hold are cancelled as abandoned right after release |
| The history part of User Story 7 has its own phase | It belongs to the second increment |

---

## Phase 1: Setup

**Purpose**: Configuration that everything else checks

- [X] T001 Confirm that `modelmigration/migrations.go` on `main` still ends at 369 in `modelmigration/v29`, and shift the numbers used below if it does not (R20)
- [X] T002 [P] Add `EnvironmentsEnabled` (`ENVIRONMENTS_ENABLED`, default false) to `modules/setting/actions.go`. `loadActionsFrom` returns the error from contracts/audit.md when it is on while audit recording is off. Cover both cases in `modules/setting/actions_test.go` (FR-001, FR-034)
- [X] T003 [P] Add `EnvironmentRetentionDays` (`ENVIRONMENT_RETENTION_DAYS`, default 400) to `modules/setting/audit.go`, with a function returning the longer of it and `RETENTION_DAYS`, where 0 counts as longest. Test it in `modules/setting/audit_test.go` (R13, FR-036)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Audit recording, tables, status, and the gate with its independent claim check

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Audit recording

- [X] T004 Add the chain columns to `Event` in `models/audit/audit_event.go`, the `audit_chain` model in new `models/audit/chain.go`, and migration 370 with test in `modelmigration/v29/v370.go` and `v370_test.go`, using `SyncWithOptions` with `IgnoreDropIndices`. Fields per data-model.md: `audit_event.chain_seq`, `audit_event.chain_prev`, `audit_event.chain_hash`, `audit_chain.group_id`, `audit_chain.max_index`, `audit_chain.head_hash`, `audit_chain.head_mac`
- [X] T005 Implement chained insertion in `models/audit/chain.go` as specified in contracts/audit.md: allocate the number with `db.GetNextResourceIndex`, then write the entry and the head in the caller's transaction. Normalise metadata by decoding and re-encoding it before hashing and storing. Make `DeleteOldEvents` in `models/audit/audit_event.go` skip chained entries. Unit-test linking, key derivation, and that an entry hashes the same after a JSON export and import, in `models/audit/chain_test.go` (R12)
- [X] T006 [P] Define the first-increment actions of contracts/audit.md with message templates in `models/audit/action.go`, putting environment, actor and short commit first. Check in `models/audit/audit_event_test.go` that `actions:environment` is offered as a filter and matches all of them (FR-030)
- [X] T007 [P] Add a system actor for audit entries to `models/user/user_system.go`, next to the CLI and authentication-source users (FR-032)
- [X] T008 Add `RecordRequired` to `services/audit/event.go`. It returns an error on a missing actor, an encoding error, disabled recording or a failed insert, fails outside a transaction, and writes chained entries. Unit-test each failure and the rollback of the surrounding change in `services/audit/audit_test.go` (R11, FR-033). Depends on T005, T006

### Tables

- [X] T009 [P] Create the environment model with lookup by lower-case name, listing, and an update that raises the rules version only for protection rules, in `models/actions/environment.go`. Fields per data-model.md: `action_environment.owner_id`, `action_environment.repo_id`, `action_environment.name`, `action_environment.lower_name`, `action_environment.external_url`, `action_environment.required_approvals`, `action_environment.wait_minutes`, `action_environment.branch_patterns`, `action_environment.tag_patterns`, `action_environment.rules_version`, `action_environment.created_unix`, `action_environment.updated_unix`
- [X] T010 [P] Create the reviewer model in `models/actions/environment_reviewer.go`. Fields per data-model.md: `action_environment_reviewer.environment_id`, `action_environment_reviewer.user_id`, `action_environment_reviewer.team_id`
- [X] T011 [P] Create the environment secret model, encrypting with `modules/secret`, in `models/actions/environment_secret.go`. Fields per data-model.md: `action_environment_secret.environment_id`, `action_environment_secret.name`, `action_environment_secret.data`, `action_environment_secret.description`, `action_environment_secret.created_unix`, `action_environment_secret.updated_unix`
- [X] T012 [P] Create the environment variable model in `models/actions/environment_variable.go`. Fields per data-model.md: `action_environment_variable.environment_id`, `action_environment_variable.name`, `action_environment_variable.data`, `action_environment_variable.description`, `action_environment_variable.created_unix`, `action_environment_variable.updated_unix`
- [X] T013 [P] Create the deployment model in `models/actions/deployment.go`, with every state change as a conditional update that must affect one row, following the transition table in data-model.md. Unit-test each allowed and one disallowed transition in `models/actions/deployment_test.go`. Fields per data-model.md: `action_deployment.repo_id`, `action_deployment.environment_id`, `action_deployment.environment_name`, `action_deployment.external_url`, `action_deployment.run_id`, `action_deployment.run_index`, `action_deployment.attempt`, `action_deployment.job_id`, `action_deployment.attempt_job_id`, `action_deployment.job_name`, `action_deployment.workflow_id`, `action_deployment.workflow_hash`, `action_deployment.ref`, `action_deployment.commit_sha`, `action_deployment.trigger_event`, `action_deployment.is_pull_request`, `action_deployment.trigger_user_id`, `action_deployment.attempt_trigger_user_id`, `action_deployment.state`, `action_deployment.state_reason`, `action_deployment.version`, `action_deployment.held_unix`, `action_deployment.released_unix`, `action_deployment.started_unix`, `action_deployment.finished_unix`, `action_deployment.released_by`, `action_deployment.released_rules_version`, `action_deployment.origin_deployment_id`, `action_deployment.outcome_recorded`
- [X] T014 [P] Create the insert-only decision model in `models/actions/deployment_decision.go`. Fields per data-model.md: `action_deployment_decision.deployment_id`, `action_deployment_decision.user_id`, `action_deployment_decision.user_name`, `action_deployment_decision.verdict`, `action_deployment_decision.comment`, `action_deployment_decision.created_unix`
- [X] T015 Add migration 371 creating the six tables in `modelmigration/v29/v371.go` and register it in `modelmigration/migrations.go`. Depends on T009, T010, T011, T012, T013, T014, T004

### Workflow syntax

- [X] T016 [P] Add `RawEnvironment` to `Job` and `Clone` in `modules/actions/jobparser/model.go`, and `EvaluateEnvironment` in new `modules/actions/jobparser/environment.go`, following contracts/workflow-syntax.md. Unit-test string and mapping form, expressions, empty name, URL fallback, and that the key survives payload marshalling, in `modules/actions/jobparser/environment_test.go` (R4, FR-007)

### The status `awaiting_approval`

- [X] T017 Add `StatusAwaitingApproval` (10) to `models/actions/status.go` and rank it between blocked and pending in `AggregateJobStatus` in `models/actions/run_job.go`. Extend `models/actions/status_test.go` and `run_job_status_test.go` (R3, FR-017)
- [X] T018 Include the status in `CancelPreviousJobs` in `models/actions/run_job.go`, `allStatus` in `models/actions/run_list.go`, and, for run attempts only, `GetConcurrencyHolders` and `getConcurrencyEntriesToReplace` in `models/actions/run.go`. A held job must not hold or be replaced in a job-level group. Test in `models/actions/run_test.go` (R3, R10). Depends on T017
- [X] T019 [P] Make held jobs always cancellable in `services/actions/cancel.go`, and map the status in `services/actions/commit_status.go` (pending), `services/convert/convert.go` (`waiting`) and `modules/badge/badge.go`. Test in `services/actions/cancel_test.go` and `services/convert/action_test.go`. Depends on T017
- [X] T020 [P] Add the status to the active-run and filter lists in `routers/web/repo/actions/actions.go` and `routers/api/v1/shared/action.go`, and its label to `options/locale/locale_en-US.json`. Depends on T017
- [X] T021 [P] Add type, icon and sort rank in `web_src/js/modules/gitea-actions.ts`, `web_src/js/modules/action-status-icon.ts`, `web_src/js/components/WorkflowGraph.utils.ts` and `templates/repo/icons/action_status.tmpl`. Extend `action-status-icon.test.ts` and `WorkflowGraph.utils.test.ts`

### The gate

- [X] T022 Create `Evaluate` in `services/actions/deployment_rules.go`, returning one result per rule in the order of data-model.md. Implement the fork rule (R6). A configured rule that has no evaluator yet, and any error, counts as waiting. Unit-test in `services/actions/deployment_rules_test.go` (FR-011, FR-014, FR-015). Depends on T013, T009
- [X] T023 Create `openDeployment` in `services/actions/deployment.go`. In one transaction: lock the job row and confirm it is still awaiting approval, resolve name and URL, insert the deployment, evaluate the rules, and record start plus hold, release or refusal with `RecordRequired`. An unknown or empty environment fails the job with a job summary and creates no deployment. Request an emitter pass after commit. Unit-test in `services/actions/deployment_test.go` (R2, R11, FR-007, FR-012, FR-013). Depends on T022, T008, T016, T018
- [X] T024 Add re-evaluation of a held deployment to `services/actions/deployment.go`: take the row lock through `version`, evaluate against the current rules, then release, refuse or leave held, with the audit entry in the same transaction. Zero locked rows means it is no longer pending. Test two competing outcomes in `services/actions/deployment_test.go` (R2, FR-015). Depends on T023
- [X] T025 Gate environment jobs in `jobStatusResolver.resolve` in `services/actions/job_emitter.go`, after `if:` and matrix expansion and before `max-parallel` and concurrency. Move jobs without a deployment to awaiting approval, call `openDeployment` after the emitter's transaction commits, and apply deployment states to jobs as in "Effect on the job" in data-model.md. Explain refusals in the job summary. Test in `services/actions/job_emitter_test.go` (R1, R2). Depends on T023
- [X] T026 Leave environment jobs blocked, or pending if they have needs, and request an emitter pass, in `insertRunJob` (`services/actions/run.go`), `execRerunPlan` (`services/actions/rerun.go`) and `ApproveRuns` (`services/actions/approve.go`), without evaluating their concurrency or taking a `max-parallel` slot. Only when the feature is on. Extend `services/actions/approve_test.go` and `rerun_test.go` (R1). Depends on T025
- [X] T027 Enforce release in `claimJobForRunner` in `models/actions/task.go`. If the feature is on and the payload declares an environment, claiming also moves the deployment from released to running. If no row changes, roll the claim back, then return the job to blocked in a second transaction and report it so that `PickTask` in `services/actions/task.go` re-emits its run. `ReleaseTaskForRunner` moves the deployment back to released. Extend `models/actions/task_test.go`, including that jobs without an environment cause no extra query (R1, FR-009). Depends on T013, T016
- [X] T028 Close the job's open deployment inside `UpdateRunJob` in `models/actions/run_job.go` when the job is done: running takes the job's outcome, held and released become cancelled, and the outcome is left unrecorded. Test in `models/actions/run_job_test.go` (R2). Depends on T027
- [X] T029 [P] Remove `environment` from the payload in `runnerWorkflowPayload` in `services/actions/task.go`, and test it in `services/actions/task_test.go` (R4). Depends on T016
- [X] T030 Create the sweeper in `services/actions/deployment_sweep.go`, paging by key and opening deployments for jobs that await approval without one. Register `check_held_deployments` (`@every 10s`) in `services/cron/tasks_actions.go` only while the feature is on, with its `admin.dashboard.*` text in `options/locale/locale_en-US.json`. Test recovery in `services/actions/deployment_sweep_test.go` (R8). Depends on T023

**Checkpoint**: With the feature on, a job naming an existing environment without rules is released and claimed. Jobs naming an unknown environment fail, and fork runs are refused. With it off, nothing changes

---

## Phase 3: User Story 1 - Production secrets exist only for the production job (Priority: P1) 🎯 MVP

**Goal**: Repository admins manage environments with secrets and variables, and only a job declaring the environment receives them

**Independent Test**: Two environments hold a secret of the same name with different values. Run one workflow with a job for each and one for neither, and check what each job receives (quickstart scenarios 0, 1 and 3)

### Implementation for User Story 1

- [X] T031 [US1] Implement create, update and delete in `services/actions/environment.go`, with validation from data-model.md and old and new settings in the audit entry. Fields per data-model.md: `action_environment.name`, `action_environment.lower_name`, `action_environment.external_url`. Deleting cancels open deployments and removes secrets, variables and reviewers. Unit-test in `services/actions/environment_test.go` (FR-002, FR-003, FR-006, FR-031)
- [X] T032 [US1] Add management of environment secrets and variables to `services/actions/environment.go`, checking names with `secret_service.ValidateName` and recording only names. Fields per data-model.md: `action_environment_secret.name`, `action_environment_secret.data`, `action_environment_variable.name`, `action_environment_variable.data`. Test that no value reaches the audit log in `services/actions/environment_test.go` (FR-004, FR-031). Depends on T031
- [X] T033 [P] [US1] Add environment secrets to the base set in `GetSecretsOfTask` in `models/secret/secret.go`, after the fork check and before `getScopedSecretsForJob`, only if the feature is on and the deployment belongs to the job and is running. Fail the task assembly if a value cannot be loaded. Test precedence and explicit and inherited passing in `models/secret/secret_test.go` (R5, FR-008, FR-010, FR-013)
- [X] T034 [P] [US1] Overlay environment variables under the same conditions in `buildRunnerTask` in `services/actions/task.go`, and nowhere else, so that server-side expressions never see them. Test in `services/actions/task_test.go` (FR-009, FR-010)
- [X] T035 [US1] Add `CancelRepoDeployments` to `services/actions/deployment.go`, cancelling the jobs of held and of released but unclaimed deployments. Call it on archive (`routers/web/repo/setting/setting.go`, `routers/api/v1/repo/repo.go`), on disabling Actions (`services/repository/setting.go`) and in `transferOwnership` (`services/repository/transfer.go`) (R16)
- [X] T036 [US1] In `DeleteRepositoryDirectly` in `services/repository/delete.go`, record the cancellation of open deployments first, then delete the rows of all six tables. Test in `services/repository/delete_test.go` that no row remains and the audit entries do (R16, FR-006). Depends on T035
- [X] T037 [US1] Add the list, edit, delete, secret and variable handlers in `routers/web/repo/setting/environments.go` and their routes in `routers/web/web.go`, for repository admins only, returning 404 while the feature is off (contracts/web-ui.md, FR-002). Depends on T032
- [X] T038 [US1] Add `templates/repo/settings/environments.tmpl` and `environment_edit.tmpl`, reusing `templates/shared/secrets/add_list.tmpl` and `templates/shared/variables/variable_list.tmpl`. Warn about secrets without a reviewer rule or branch policy. Add the entry to `templates/repo/settings/navbar.tmpl` and texts to `options/locale/locale_en-US.json` (FR-004, FR-005). Depends on T037
- [X] T039 [P] [US1] When environments exist while the feature is off, report a startup problem (`setting.StartupProblems`) from `services/actions/init.go`, which logs it and shows it on the self-check page (contracts/web-ui.md, spec edge case)

### Tests for User Story 1

- [X] T040 [US1] Add integration tests in `tests/integration/actions_environment_test.go` covering: isolation and precedence for push, dispatch, schedule and `pull_request_target`; a fork run refused even after fork approval; a called workflow with and without passed secrets; an unknown environment; jobs already waiting when the feature is enabled; and non-admins denied access to settings (SC-001)
- [X] T041 [P] [US1] Add an integration test in `tests/integration/actions_environment_copy_test.go` that forking and templating a repository copy no environment, secret or variable (FR-006)

**Checkpoint**: Environment secrets are isolated. Protection rules cannot be configured yet

---

## Phase 4: User Story 2 - A named, independent reviewer approves a deployment (Priority: P1)

**Goal**: A deployment is held until enough eligible people, none of whom triggered or authored it, approve it

**Independent Test**: Require one reviewer, trigger a run as a developer, and confirm that only an eligible second person can release it (quickstart scenario 2)

### Implementation for User Story 2

- [X] T042 [US2] Add the triggering task to `ActionRunAttempt` in `models/actions/run_attempt.go` with migration 372 in `modelmigration/v29/v372.go`. Set it from `GetActionsUserTaskID` for dispatches (`services/actions/workflow.go`, `services/actions/run.go`) and re-runs (`services/actions/rerun.go`). Field per data-model.md: `action_run_attempt.trigger_task_id` (R7)
- [X] T043 [US2] Implement eligibility in `services/actions/environment_reviewer.go` with separate checks for approving and rejecting, and the refusal reasons of contracts/rest-api.md. Follow job tokens and `workflow_run` parents to the people behind the run, up to 10 hops, and refuse if the walk cannot be completed. Table-test every row of R7 in `services/actions/environment_reviewer_test.go` (FR-019 to FR-022). Depends on T042
- [X] T044 [US2] Add the reviewer evaluator to `services/actions/deployment_rules.go`, counting distinct people eligible now and reporting whether the rule can be satisfied. Test team and name overlap, lost eligibility and N of 2 in `services/actions/deployment_rules_test.go` (FR-015, FR-018, FR-021). Depends on T043
- [X] T045 [US2] Accept reviewers and the approval count in `services/actions/environment.go`, refusing a rule with too few eligible people and naming their number. Re-evaluate held deployments after a rule change. Fields per data-model.md: `action_environment.required_approvals`, `action_environment.rules_version`, `action_environment_reviewer.user_id`, `action_environment_reviewer.team_id`. Test in `services/actions/environment_test.go` (FR-015, FR-018). Depends on T043
- [X] T046 [US2] Add the reviewer fields to `routers/web/repo/setting/environments.go` and `templates/repo/settings/environment_edit.tmpl`, offering only users with write access to Actions and teams of the owning organisation, and stating that triggerer and author can never approve. Depends on T045
- [X] T047 [US2] Implement deciding one deployment in `services/actions/deployment.go`. Lock the deployment, check eligibility, insert the decision, record it, and release if all rules are met, in one transaction. A repeated approval changes nothing, and a rejection ends the deployment. Record refused attempts separately, only for signed-in users who can read Actions. Fields per data-model.md: `action_deployment_decision.user_name`, `action_deployment_decision.verdict`, `action_deployment_decision.comment`. Test in `services/actions/deployment_test.go`, including that a failed audit insert leaves the deployment held without a decision (FR-016, FR-019 to FR-022, FR-033). Depends on T044
- [X] T048 [P] [US2] Delete reviewer rows when a user (`services/user/delete.go`) or team (`services/org/team.go`) is deleted, with tests in `services/user/user_test.go` and `services/org/team_test.go`
- [X] T049 [P] [US2] Implement the comparison with the last successful deployment in `services/actions/deployment_changes.go`: up to 50 commits, changed workflow files, whether the ref moved or was deleted, whether this would roll back, and a clear result when there is nothing to compare with. Test in `services/actions/deployment_changes_test.go` (R15, FR-023)
- [X] T050 [US2] Add the review page, the page with a run's held deployments, and `POST /actions/deployments/review` for a single deployment in `routers/web/repo/actions/deployments.go`, with routes in `routers/web/web.go` requiring Actions read. Every lookup is limited to the repository in the URL (contracts/web-ui.md). Depends on T047, T049
- [X] T051 [US2] Add `templates/repo/actions/deployment_view.tmpl` with all sections of contracts/web-ui.md and `templates/repo/actions/deployment_table.tmpl`, and texts in `options/locale/locale_en-US.json`. Depends on T050
- [X] T052 [US2] Extend `ViewResponse` and `ViewJob` in `routers/web/repo/actions/view.go` and show the banner with its button in `web_src/js/components/RepoActionView.vue`, worded differently from the fork-approval banner. Update `routers/web/devtest/mock_actions.go` and test in `routers/web/repo/actions/view_test.go` (contracts/web-ui.md). Depends on T050
- [X] T053 [US2] Add the deployment source to `models/activities/notification.go` with migration 373 in `modelmigration/v29/v373.go`, and handle it in `services/convert/notification.go`, `routers/api/v1/notify/notifications.go` and `templates/user/notification/notification_div.tmpl`. Field per data-model.md: `notification.deployment_id` (R14)
- [X] T054 [US2] Add `DeploymentAwaitingApproval` to `services/notify/notifier.go`, `notify.go` and `null.go`, and call it after commit when a deployment is held. Recompute the eligible recipients at sending. Do not notify for refused or directly released deployments (FR-024, FR-029). Depends on T043, T053
- [X] T055 [P] [US2] Create the in-app notification in `services/uinotification/notify.go`. Depends on T054
- [X] T056 [P] [US2] Send the email from `services/mailer/mail_deployment.go` and `services/mailer/notify.go`, with `templates/mail/repo/actions/deployment_awaiting_approval.tmpl` and its `.devtest.yml`, honouring the recipient's Actions email preference. Test in `services/mailer/mail_deployment_test.go`. Depends on T054

### Tests for User Story 2

- [X] T057 [US2] Extend `tests/integration/actions_environment_test.go` with: hold, approve and run; reject with a dependent job; staging approval leaving production held; refusal of the triggerer, commit author, non-reviewer, impersonating administrator and job token; a job-token dispatch approved by the person behind it; cancellation racing with release; and a removed reviewer whose approval stops counting (SC-002)

**Checkpoint**: Production is safe from a single developer

---

## Phase 5: User Story 3 - An auditor can prove who approved what (Priority: P1)

**Goal**: The audit log alone answers who approved what and when, and shows whether it was altered

**Independent Test**: Run a full lifecycle, delete the run, and reconstruct it from the log. Then alter one entry and confirm that verification reports it (quickstart scenario 8)

### Implementation for User Story 3

- [X] T058 [US3] Record completion and cancellation in `services/actions/deployment_sweep.go`, writing the entry and the recorded flag in one transaction so that it happens exactly once. Call it after status notification in `services/actions/notify.go` and from the sweeper. Field per data-model.md: `action_deployment.outcome_recorded`. Test in `services/actions/deployment_sweep_test.go` (R11, FR-030, FR-032)
- [X] T059 [US3] Implement verification of the live log and of an export in `services/audit/verify.go`, reporting the last trustworthy entry and the first failure. Read the log in pages and recheck the head if entries arrive meanwhile. Unit-test every finding in contracts/audit.md in `services/audit/verify_test.go` (FR-035, SC-005)
- [X] T060 [P] [US3] Add the `chain` object to the JSON form of chained events in `models/audit/audit_event.go`, in both directions, and test it in `services/audit/export_test.go` (contracts/audit.md)
- [X] T061 [US3] Implement retention of chained entries in `models/audit/chain.go`: delete a contiguous oldest part and append the prune entry in one transaction. Call it from `registerDeleteOldAuditEvents` in `services/cron/tasks_extended.go`, which must register if either retention period applies, while `OLDER_THAN` affects only general events. Test in `services/audit/verify_test.go` and `services/cron/tasks_extended_test.go` (R13, FR-036). Depends on T059
- [X] T062 [US3] Add `gitea admin audit verify [--file]` in `cmd/admin_audit.go`, registered in `cmd/admin.go`, exiting 0 if intact and 1 otherwise. Test in `cmd/admin_audit_test.go`. Depends on T059, T060
- [X] T063 [US3] Add the "Verify integrity" action to `routers/web/admin/audit.go`, `routers/web/web.go` and `templates/admin/audit/list.tmpl`, and an expandable metadata row for environment events to `templates/shared/audit/list.tmpl`, with texts in `options/locale/locale_en-US.json` (SC-004). Depends on T059

### Tests for User Story 3

- [X] T064 [US3] Extend `tests/integration/actions_environment_test.go`: complete a deployment, delete run and environment, filter by `actions:environment`, and check that every entry has actor, environment, repository, commit and time. Extend `tests/integration/admin_audit_test.go` with verification through the admin page (FR-031, FR-037, SC-003)

**Checkpoint**: All P1 stories are complete

---

## Phase 6: User Story 4 - Only release branches can deploy, after a soak period (Priority: P2)

**Goal**: Runs from other refs are refused at once, and allowed runs wait out the timer

**Independent Test**: Trigger the same workflow from an allowed branch, a disallowed branch and an allowed tag, and observe refusal, hold and release times (quickstart scenario 4)

### Implementation for User Story 4

- [X] T065 [US4] Add the branch policy evaluator to `services/actions/deployment_rules.go`, matching branches and tags only against their own list and any other ref against nothing. Table-test it, including a tag named `main` and pull request refs, in `services/actions/deployment_rules_test.go` (R6, FR-012, FR-029)
- [X] T066 [US4] Add the wait timer evaluator to `services/actions/deployment_rules.go`, computed from the hold time and the current setting and evaluated alongside the reviewers. Test with `timeutil.MockSet` in `services/actions/deployment_rules_test.go` (FR-014, FR-026). Depends on T065
- [X] T067 [US4] Accept wait time and patterns in `services/actions/environment.go`, `routers/web/repo/setting/environments.go` and `templates/repo/settings/environment_edit.tmpl`, rejecting patterns that do not compile. Fields per data-model.md: `action_environment.wait_minutes`, `action_environment.branch_patterns`, `action_environment.tag_patterns`. Test in `services/actions/environment_test.go`
- [X] T068 [US4] Extend `services/actions/deployment_sweep.go` to release held deployments whose timer has ended and whose other rules are met, and to expire those 30 days past it, with audit entries by the system actor. Test release, expiry and the page boundary in `services/actions/deployment_sweep_test.go` (R8, FR-026, FR-032). Depends on T066
- [X] T069 [US4] Make `CancelAbandonedJobs` in `services/actions/clear_tasks.go` skip jobs of an attempt that contains a held job, and refresh `updated` on the attempt's unfinished jobs when `services/actions/job_emitter.go` applies a release. Test a 48-hour hold with a dependent job, before and after release, in `services/actions/clear_tasks_test.go` (R3, FR-026)

### Tests for User Story 4

- [X] T070 [US4] Extend `tests/integration/actions_environment_test.go`: a disallowed branch is refused without notification, and an early approval does not release before the deadline. Set timestamps in the database instead of sleeping. Depends on T067, T068

**Checkpoint**: All protection rules of the first increment work

---

## Phase 7: User Story 5 - Retry a flaky deployment without waking the approver (Priority: P2)

**Goal**: A re-run of an unchanged, recently approved and failed deployment proceeds without a new approval

**Independent Test**: Re-run an approved, failed deployment inside and outside each reuse condition and check whether a new approval is requested (quickstart scenario 5)

### Implementation for User Story 5

- [X] T071 [US5] Implement the reuse lookup in `services/actions/deployment_rules.go` with all six conditions of R9, always pointing at the first deployment. Fields per data-model.md: `action_deployment.origin_deployment_id`, `action_deployment.released_rules_version`, `action_deployment.workflow_hash`, `action_deployment.released_by`. Table-test one violation per condition and a chain of re-runs past 24 hours in `services/actions/deployment_rules_test.go` (FR-027, FR-028)
- [X] T072 [US5] Use it in `openDeployment` in `services/actions/deployment.go` after the fork and branch checks, and name the origin and its approvers in the release entry. Show the origin on `templates/repo/actions/deployment_view.tmpl`. Depends on T071

### Tests for User Story 5

- [X] T073 [US5] Extend `tests/integration/actions_environment_test.go`: a failed deployment re-run by its triggerer starts without approval and links to the original, and after a rule change it is held again (SC-009). Depends on T072

**Checkpoint**: Reuse is bounded by the original decision

---

## Phase 8: User Story 6 - Clear a batch after a release meeting (Priority: P3)

**Goal**: A reviewer decides several selected deployments from the environment page

**Independent Test**: Hold several deployments, including one the reviewer may not approve, and submit them as one batch (quickstart scenario 6)

### Implementation for User Story 6

- [X] T074 [US6] Add a batch decision for 1 to 100 deployments to `services/actions/deployment.go`, deciding each in its own transaction with the single-deployment function and returning results in request order. Test mixed results in `services/actions/deployment_test.go` (FR-025)
- [X] T075 [US6] Add the environment list and environment page with held deployments and basic history to `routers/web/repo/actions/deployments.go` and `routers/web/web.go`, let the review `POST` take several IDs, and report results per deployment (contracts/web-ui.md, FR-040). Depends on T074
- [X] T076 [US6] Add `templates/repo/actions/environments.tmpl` and `environment_view.tmpl`, and checkboxes with one decision form in `deployment_table.tmpl`, which also serves the run's page. Link the list from `templates/repo/actions/sidebar.tmpl`. Submit only listed and ticked items (SC-008). Depends on T075

### Tests for User Story 6

- [X] T077 [US6] Extend `tests/integration/actions_environment_test.go` with a batch containing an allowed, a self-triggered, a cancelled and an unselected deployment, checking results and one audit entry per approval. Depends on T076

---

## Phase 9: User Story 7 - Automate environments through the API (Priority: P3)

**Goal**: Environments and pending deployments are fully manageable through the API under the same rules as the web interface

**Independent Test**: Create an environment, trigger a deployment and approve it using only the API, then repeat each call without permission (quickstart scenario 7)

### Implementation for User Story 7

- [X] T078 [P] [US7] Define the request and response types of contracts/rest-api.md in `modules/structs/repo_environment.go`, and register them in `routers/api/v1/swagger/repo.go` and `options.go`
- [X] T079 [US7] Convert environments, secrets, variables and deployments in `services/convert/environment.go`, never including a secret value. Test in `services/convert/environment_test.go`. Depends on T078
- [X] T080 [P] [US7] Implement the environment, secret and variable endpoints in `routers/api/v1/repo/environment.go`, calling `services/actions/environment.go`, including the defaults and omitted-field rules of `PUT`. Depends on T079
- [X] T081 [P] [US7] Implement listing pending deployments of an environment and of a run, and deciding them, in `routers/api/v1/repo/deployment.go`, with the results, reasons and status codes of contracts/rest-api.md. Refuse `sudo` and job tokens (FR-021, FR-039). Depends on T079, T074
- [X] T082 [US7] Register all routes with their access checks in `routers/api/v1/api.go`, returning 404 while the feature is off and refusing writes on archived repositories, then run `make generate-swagger` (FR-038). Depends on T080, T081

### Tests for User Story 7

- [X] T083 [US7] Add `tests/integration/api_environment_test.go`: the full flow through the API; each operation as reader, writer, reviewer, administrator with `sudo` and job token; a deployment of another run or repository; case-insensitive names; and that no response contains a secret value. Depends on T082

**Checkpoint**: All stories of the first increment are complete

---

## Phase 10: First Increment Completion

**Purpose**: Make the first increment safe to announce. The setting is documented only here

- [X] T084 [P] Add one flow (configure, hold, review, approve) in `tests/e2e/actions-environment.test.ts`
- [X] T085 [P] Add a test to `tests/integration/actions_environment_test.go` that with the feature off `environment:` is ignored, no environment secret is provided, all new web and API routes return 404, and held deployments stay held (SC-011)
- [X] T086 Check with a test in `services/actions/deployment_sweep_test.go` that one sweep releases every due deployment across several pages, and measure release delay with several hundred held deployments during quickstart validation (SC-007)
- [X] T087 Document both settings and the sweeper task, including the effect on existing `environment:` keys, `SECRET_KEY` changes and run-level concurrency groups, in `custom/conf/app.example.ini`. Prepare the companion change to the configuration cheat sheet in https://gitea.com/gitea/docs. Depends on T083
- [X] T088 Run `make test-migration`, and `TestActionsEnvironment` and `TestAPIEnvironment` from `tests/integration/` on SQLite, MySQL, PostgreSQL and MSSQL
- [X] T089 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates` and `make swagger-check` over the changed files in `models/`, `services/`, `routers/`, `templates/` and `web_src/`, and fix findings at their cause
- [ ] T090 Run scenarios 0 to 8 of `specs/001-deployment-environments/quickstart.md` against a development build with a real runner, and time the setup in SC-006. **Open**: all scenarios passed with a real runner, but SC-006 has to be timed with a person
- [ ] T091 Submit "Deviations from the PRD" in `specs/001-deployment-environments/spec.md` and the known limits in R7 and R12 to Product and the security review. This needs people, and announcing the feature waits for it. **Open**: needs people

**Checkpoint**: First increment ready to ship without anything below

---

## Phase 11: User Story 8 - A change-management system decides (Priority: P2) [1.29]

**Goal**: An external service receives a verifiable request for each held deployment and returns a decision nobody else can forge

**Independent Test**: Connect a stub service and send valid, forged, replayed and mismatched decisions (quickstart scenario 9)

### Implementation for User Story 8

- [X] T092 [US8] Add the gate and gate request models in `models/actions/environment_gate.go` and a migration with the next free number, in the package then current under `modelmigration/`. Fields per data-model.md: `action_environment_gate.environment_id`, `action_environment_gate.url`, `action_environment_gate.secret`, `action_deployment_gate_request.deployment_id`, `action_deployment_gate_request.token_hash`, `action_deployment_gate_request.status`, `action_deployment_gate_request.attempts`, `action_deployment_gate_request.next_attempt_unix`, `action_deployment_gate_request.answered_unix`
- [X] T093 [P] [US8] Define the gate audit actions of contracts/audit.md in `models/audit/action.go`
- [X] T094 [US8] Manage the gate in `services/actions/environment.go`, checking the address against the webhook network policy, encrypting the secret and raising the rules version. Add it to deletion of environments and repositories (`services/repository/delete.go`) (FR-041, FR-044). Depends on T092, T093
- [X] T095 [US8] Implement signed delivery in `services/actions/deployment_gate.go` with a client from `egress.NewWebhookPolicy()`, a token of which only the hash is stored, up to 5 attempts resumed by the sweeper, and resending that voids the earlier token. Never store or log response bodies or tokens. Test signature, retries, redirects and a forbidden address in `services/actions/deployment_gate_test.go` (R18, FR-041, FR-044, FR-045). Depends on T094
- [X] T096 [US8] Add the gate evaluator and gate condition for reuse to `services/actions/deployment_rules.go`. Consume the token with a conditional update in the decision transaction in `services/actions/deployment_gate.go`. An approval satisfies only the gate, a rejection ends the deployment, and leaving the held state voids open requests (FR-027, FR-042, FR-046). Depends on T095
- [X] T097 [US8] Add the callback, gate configuration and resend endpoints in `routers/api/v1/repo/deployment_gate.go`, `routers/api/v1/api.go` and `modules/structs/repo_environment.go`. All callback failures return the same 404 and are recorded without the token. Regenerate swagger (contracts/rest-api.md, FR-043). Depends on T096
- [X] T098 [US8] Show gate settings in `templates/repo/settings/environment_edit.tmpl` and `routers/web/repo/setting/environments.go`, and delivery state with a resend button for repository admins in `templates/repo/actions/deployment_view.tmpl` and `routers/web/repo/actions/deployments.go` (FR-045). Depends on T096

### Tests for User Story 8

- [X] T099 [US8] Add `tests/integration/actions_environment_gate_test.go` with a stub service: valid approval with reviewers still required, rejection, forged, replayed and mismatched callbacks, a callback after cancellation, and exhausted retries (SC-012). Depends on T097

---

## Phase 12: User Story 9 - Break-glass during an incident (Priority: P2) [1.29]

**Goal**: An instance administrator can force one held deployment through, conspicuously and with a reason

**Independent Test**: Force a held deployment as an instance administrator and as a repository admin, then inspect outcome, log and notifications

### Implementation for User Story 9

- [X] T100 [US9] Add the break-glass columns to `models/actions/deployment.go` and a migration with the next free number under `modelmigration/`, and define the audit action in `models/audit/action.go`. Fields per data-model.md: `action_deployment.break_glass_user_id`, `action_deployment.break_glass_reason`, `action_deployment.bypassed_rules`
- [X] T101 [US9] Implement break-glass in `services/actions/deployment_break_glass.go`: an administrator acting personally, a reason, confirmation, and a held deployment. Repeat the fork and branch checks and record every bypassed rule in the same transaction. Test all refusals, and that a re-run starts afresh, in `services/actions/deployment_break_glass_test.go` (R19, FR-047, FR-048). Depends on T100
- [X] T102 [US9] Notify repository admins and configured reviewers who can still read the repository through `services/notify/`, `services/mailer/mail_deployment.go` and `services/uinotification/notify.go`, naming who, why and which rules (FR-049). Depends on T101
- [X] T103 [US9] Add the form and the "Bypassed" label to `routers/web/repo/actions/deployments.go`, `templates/repo/actions/deployment_view.tmpl` and `deployment_table.tmpl` (contracts/web-ui.md). Depends on T101
- [X] T104 [US9] Add the endpoint to `routers/api/v1/repo/deployment.go` and `routers/api/v1/api.go`, and regenerate swagger. Depends on T101

### Tests for User Story 9

- [X] T105 [US9] Extend `tests/integration/actions_environment_test.go`: success as administrator with audit entry, label and notifications, and refusal for a repository admin, an impersonating administrator, a missing reason and a deployment refused by policy. Depends on T102, T103, T104

---

## Phase 13: User Story 7, continued - Deployment history through the API (Priority: P3) [1.29]

**Goal**: Past deployments are available through the API, also after their run is deleted

**Independent Test**: Complete a deployment, delete its run, and read commit, environment, approvers and result from the API

- [X] T106 [US7] Add the history endpoint to `routers/api/v1/repo/deployment.go` and `routers/api/v1/api.go`, and its type and conversion to `modules/structs/repo_environment.go` and `services/convert/environment.go`, reading only deployment and decision rows. Regenerate swagger (FR-040). Depends on T100
- [X] T107 [US7] Extend `tests/integration/api_environment_test.go` with history after run deletion, a reused approval and a break-glass release. Depends on T106

---

## Phase 14: User Story 10 - Share an environment across an organisation (Priority: P3) [1.29]

**Goal**: An organisation owner defines an environment once and selects the repositories that may use it

**Independent Test**: Share an environment with one of two repositories and try to use or alter it from both

### Implementation for User Story 10

- [X] T108 [US10] Add the repository access model in `models/actions/environment_repo.go` with a migration under `modelmigration/`, and resolve names in `models/actions/environment.go` by repository first, then by owner if the repository is selected, never merging. Fields per data-model.md: `action_environment.owner_id`, `action_environment_repo.environment_id`, `action_environment_repo.repo_id`. Test in `models/actions/environment_test.go` (R19, FR-050, FR-052)
- [X] T109 [US10] Support organisation environments in `services/actions/environment.go`: changes by organisation owners only, no repository selected by default, entries with scope `organization`, and the owning scope named in deployment entries. Check reviewers per repository (FR-051, FR-052). Depends on T108
- [X] T110 [US10] Handle removing a repository from the selection, repository transfer and deletion, and organisation deletion in `services/repository/transfer.go`, `services/repository/delete.go` and `services/org/org.go`, cancelling open deployments. Test in `services/org/org_test.go`. Depends on T109
- [X] T111 [US10] Add organisation settings pages in `routers/web/org/setting/environments.go`, `routers/web/web.go` and `templates/org/settings/`, moving shared parts of the repository templates to `templates/shared/actions/`. Depends on T109
- [X] T112 [US10] Add `/orgs/{org}/environments` in `routers/api/v1/org/environment.go` and `routers/api/v1/api.go`, and regenerate swagger. Depends on T109

### Tests for User Story 10

- [X] T113 [US10] Add `tests/integration/actions_environment_org_test.go`: a selected and an unselected repository, a repository definition taking precedence without organisation secrets, and a repository admin refused changes. Depends on T110, T111, T112

---

## Phase 15: Polish & Cross-Cutting Concerns

**Purpose**: Finish the second increment

- [X] T114 [P] Add the `environment` claim in `createOIDCClaims` in `services/actions/oidc.go`, only while the job's deployment is running, and test it in `services/actions/oidc_test.go` (R19)
- [X] T115 [P] Update the texts for gates, break-glass and organisation environments in `custom/conf/app.example.ini` and the documentation repository
- [X] T116 Run `make test-migration` and all environment tests in `tests/integration/` on SQLite, MySQL, PostgreSQL and MSSQL
- [X] T117 Run the same formatting, lint and swagger checks as T089 on the second increment's changes in `models/`, `services/`, `routers/` and `templates/`
- [X] T118 Run scenario 9 of `specs/001-deployment-environments/quickstart.md`, and repeat scenarios 1, 2 and 8

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─▶ US2 ─┬─▶ US3 ──────────┐
                                     ├─▶ US4 ─▶ US5 ───┼─▶ Completion ─┬─▶ US8 ───────────┐
                                     └─▶ US6 ─▶ US7 ───┘               ├─▶ US9 ─▶ History ─┼─▶ Polish
                                                                       └─▶ US10 ───────────┘
```

- **Foundational** blocks everything
- **US1** provides environment management, which every later story configures
- **US2** depends on US1 for the settings page and adds decisions
- **US3** can be built from Foundational alone, except that T064 needs an approval from US2
- **US4** needs only US1, but its acceptance test with an approval needs US2
- **US5** needs approvals (US2) and the branch policy (US4)
- **US6** needs US2, and **US7** needs the batch decision T074 from US6. Its environment endpoints need only US1
- **US8, US9 and US10** depend on phase 10 and are independent of each other. They edit some of the same files, so parallel work needs separate branches. **History** needs the break-glass columns T100

### Within Each User Story

- Models before services, services before handlers, handlers before templates
- Unit tests are part of the task they cover. Integration tests come last
- Tasks that name another task under "Depends on" wait for it. Tasks editing the same file run in ID order

### Parallel Opportunities

- **Setup**: T002, T003
- **Foundational**: T006 and T007 beside the chain; the six models T009 to T014; T016; and after T017, T019 to T021
- **US1**: T033, T034 and T039 beside the management service
- **US2**: T048 and T049 beside eligibility; T055 and T056 after T054
- **US3**: T060 beside T059
- **US7**: T078 can start before US6 is finished
- **Across stories**: US3, US4 and US6 can proceed at the same time after US2

---

## Parallel Examples

```bash
# Foundational: the six models
Task: "Create the environment model in models/actions/environment.go"
Task: "Create the reviewer model in models/actions/environment_reviewer.go"
Task: "Create the environment secret model in models/actions/environment_secret.go"
Task: "Create the environment variable model in models/actions/environment_variable.go"
Task: "Create the deployment model in models/actions/deployment.go"
Task: "Create the decision model in models/actions/deployment_decision.go"

# User Story 1
Task: "Add environment secrets in models/secret/secret.go"
Task: "Overlay environment variables in services/actions/task.go"
Task: "Warn about unenforced environments from services/actions/init.go"

# User Story 2
Task: "Delete reviewer rows in services/user/delete.go and services/org/team.go"
Task: "Implement the comparison in services/actions/deployment_changes.go"

# User Story 3
Task: "Implement verification in services/audit/verify.go"
Task: "Add the chain object in models/audit/audit_event.go"
```

US4, US5, US6, US8, US9 and US10 mostly extend the same few files, so their tasks run in order. In US7, T080 and T081 can run in parallel once T079 and T074 are done.

---

## Implementation Strategy

### MVP First

1. Complete phases 1 to 3
2. Validate User Story 1 with quickstart scenarios 0, 1 and 3
3. This demonstrates isolated secrets. It is not yet enough to protect production, because anyone who can push a workflow can still name the environment. The smallest increment worth piloting is all three P1 stories, phases 1 to 5

### Incremental Delivery

- Each phase can be merged alone, because the feature is off by default and undocumented until phase 10
- Follow the delivery sequence in plan.md for pull requests: audit recording, tables and settings, gate, reviewers, timers and policies, then batch and API
- The first increment ships after phase 10 and does not depend on anything later

---

## Notes

- Read the guides in `docs/` for each area before starting, as AGENTS.md requires
- Commit after each task or logical group, using Conventional Commits
- Stop at any checkpoint to validate the story on its own
- SC-010 is measured in pilot repositories after adoption and has no task

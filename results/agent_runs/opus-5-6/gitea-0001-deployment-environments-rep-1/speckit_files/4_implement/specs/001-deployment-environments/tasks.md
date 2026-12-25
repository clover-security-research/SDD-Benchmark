---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The success criteria ask for isolation, tamper and forgery tests (SC-001, SC-004, SC-008), and plan.md has a test strategy. Test-first was not requested, so tests follow the code they cover. Extend a listed test file instead of adding another one.

**Organization**: Tasks are grouped by user story. Phases 1 to 8 are the first release [1.28], phases 9 to 14 the second [1.29].

## Format: `[ID] [P?] [Story] Description`

- **[P]**: different files, and no dependency on an unfinished task of the same phase
- **[Story]**: user story from spec.md; absent in setup, foundation and polish phases
- "R3" and similar refer to research.md, "FR-…" to spec.md
- "Constraints: data-model.md `Table.field`" means that data-model.md defines the limits of exactly that field. Look them up there; they are not repeated here.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here:

1. **API tasks sit with the story they expose.** Following the delivery phases in plan.md, the management API is in US1 and the decision API in US2. Together they deliver the [1.28] part of US9. The US9 phase contains only the [1.29] history API.
2. **Rules that cannot be enforced yet cannot be saved.** US1 refuses to save any protection rule. US2 allows reviewers, and US4 allows timers and branch policies. A partly delivered feature therefore never shows a rule that does nothing.
3. **All tables of the first release are created in the foundation phase**, except the notification column (US2), so stories do not compete for migration numbers.
4. **Strict audit entries are written with the transition they describe**, not later in US3, because FR-041 applies from the first release step. US3 adds completion, cancellation, recovery and history.
5. **The [1.29] migration is a small phase of its own**, because US6 and US7 both need it.
6. **User documentation lives in another repository.** The text is drafted in `specs/001-deployment-environments/user-docs.md`; a person opens the companion PR.

## Rules for every task

- Read the `docs/` guides for the areas touched, as `AGENTS.md` requires.
- Lock in this order: deployment row, job row, audit chain head. The chain append is the last step before commit. Notifications, mail, network calls and `EmitJobsIfReadyByRun` come after commit.
- If a rule or the audit log cannot be evaluated, nothing is released.
- Run `make fmt` and the matching linter after each task, and `make generate-swagger` after API changes. Edit only `locale_en-US.json` in `options/locale`.

---

## Phase 1: Setup

**Purpose**: Configuration switches that all later work reads

- [X] T001 Add `ENVIRONMENT_RETENTION_DAYS` (default 365, negative values become 0 = forever) with a period helper next to `AuditRetentionPeriod` in `modules/setting/audit.go`, and document it in `custom/conf/app.example.ini`
- [X] T002 Add `ENVIRONMENTS` (default false) to `modules/setting/actions.go`, with one helper for the effective value: it is off when audit recording is off, and `loadActionsFrom` then logs an error naming both settings (R4, FR-042, FR-053). Document it in `custom/conf/app.example.ini` and cover on, off and audit-disabled in `modules/setting/actions_test.go`
- [X] T003 Show on the admin configuration page whether environments are active, and the reason if they are configured but inactive, in `routers/web/admin/config.go`, `templates/admin/config.tmpl` and `options/locale/locale_en-US.json` (depends on T002)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tamper-evident audit (plan delivery phase 1), and the tables every story uses

**⚠️ CRITICAL**: No user story can begin until this phase is complete

### Audit foundation

- [X] T004 Add the chain columns to `Event` in `models/audit/audit_event.go` and the `audit_chain` model in new `models/audit/chain.go`. Include `chain_seq` and `chain_mac` in the JSONL export for chained entries only. Constraints: data-model.md `audit_event.chain_seq`, `audit_event.chain_mac`, `audit_chain.name`, `audit_chain.state_mac`
- [X] T005 Add migration 370 for `audit_chain` and the `audit_event` columns in `modelmigration/v29/v370.go`, using `SyncWithOptions` as in `v369.go`, and register it in `modelmigration/migrations.go`. Test it on a populated `audit_event` in `modelmigration/v29/v370_test.go` (depends on T004)
- [X] T006 Implement append, verify and prune in `models/audit/chain.go` as described in R8: update the head row first to lock it, cut strings to column length before computing the HMAC, derive the key from `SECRET_KEY` with a purpose label, refuse to append when the head is missing but chained entries exist, and prune only the oldest contiguous part past retention. Verify reports the first altered, missing, duplicate or reordered sequence, a damaged head, or a checkpoint mismatch (depends on T004)
- [X] T007 Exclude the `actions:environment` family from `DeleteOldEvents` in `models/audit/audit_event.go`, and extend its test in `models/audit/audit_event_test.go` (depends on T004)
- [X] T008 Unit-test the chain in `models/audit/chain_test.go`: altered, middle-deleted, newest-deleted, swapped and duplicated entries are each detected with their position; normal pruning still verifies; a wrong checkpoint fails (SC-004) (depends on T006, T007)
- [X] T009 [P] Define all [1.28] actions from [contracts/audit-events.md](./contracts/audit-events.md) with message templates in `models/audit/action.go`. Confirm that `ActionFilters` offers `actions:environment` as a family
- [X] T010 Add `RecordStrict` in `services/audit/strict.go`: it writes to the chain in the caller's transaction, returns every error, and fails when recording is disabled or no transaction is open. Metadata encoding errors must be returned, not logged as `EncodeMetadata` does today. Cover success, rollback and disabled recording in `services/audit/strict_test.go` (depends on T006, T009)
- [X] T011 Add `gitea admin audit verify [--checkpoint <seq>:<mac>]` in `cmd/admin_audit.go`, registered in `cmd/admin.go`, with the output and exit codes 0, 1 and 2 from contracts/audit-events.md. Test the exit codes in `cmd/admin_audit_test.go` (depends on T006)
- [X] T012 Register `delete_old_environment_audit_events` and `verify_environment_audit_events` in `services/cron/tasks_extended.go`. The daily verification logs the checkpoint and creates an admin notice on failure. Add the cron names to `options/locale/locale_en-US.json` and the sections to `custom/conf/app.example.ini` (depends on T006, T001)

### Environment and deployment tables

- [X] T013 [P] Create the `Environment` model in `models/actions/environment.go` with case-insensitive lookup by repository and name, paged listing, and an update that raises `rules_version` on every rule change. Keep lookup in one function so US8 can extend it to owners (R14). Constraints: data-model.md `action_environment.id`, `action_environment.owner_id`, `action_environment.repo_id`, `action_environment.name`, `action_environment.lower_name`, `action_environment.url`, `action_environment.reviewer_user_ids`, `action_environment.reviewer_team_ids`, `action_environment.required_approvals`, `action_environment.wait_timer_minutes`, `action_environment.branch_policy`, `action_environment.branch_patterns`, `action_environment.tag_patterns`, `action_environment.rules_version`
- [X] T014 [P] Create the `EnvironmentVariable` model with CRUD in `models/actions/environment_variable.go`. Constraints: data-model.md `action_environment_variable.environment_id`, `action_environment_variable.name`, `action_environment_variable.data`
- [X] T015 [P] Create the `EnvironmentSecret` model with CRUD in `models/secret/environment_secret.go`, using the existing encryption and size limits (R15). Constraints: data-model.md `action_environment_secret.environment_id`, `action_environment_secret.name`, `action_environment_secret.data`
- [X] T016 [P] Create the `Deployment` model in `models/actions/deployment.go` with its state constants, the version-bumping lock (`UPDATE … SET version = version + 1 WHERE id = ? AND state = ?`, R5) and one guarded function per allowed transition in data-model.md "Deployment states". Constraints: data-model.md `action_deployment.repo_id`, `action_deployment.environment_id`, `action_deployment.job_id`, `action_deployment.job_name`, `action_deployment.run_title`, `action_deployment.pull_request_index`, `action_deployment.is_fork_pull_request`, `action_deployment.initiators`, `action_deployment.state`, `action_deployment.state_reason`, `action_deployment.audited_state`, `action_deployment.next_check_unix`, `action_deployment.release_kind`
- [X] T017 [P] Create the `DeploymentDecision` model in `models/actions/deployment_decision.go`. Constraints: data-model.md `action_deployment_decision.deployment_id`, `action_deployment_decision.user_id`, `action_deployment_decision.decision`, `action_deployment_decision.comment`
- [X] T018 [P] Add the new job and run columns to `models/actions/run_job.go` and `models/actions/run.go`. Constraints: data-model.md `action_run_job.raw_environment`, `action_run_job.deployment_id`, `action_run_job.previous_deployment_id`, `action_run.inherited_initiator_ids`
- [X] T019 Add migration 371 for the environment, secret, variable, deployment and decision tables and the job and run columns in `modelmigration/v29/v371.go`, registered in `modelmigration/migrations.go`. Test it on a populated `action_run_job` in `modelmigration/v29/v371_test.go` (depends on T005, T013, T014, T015, T016, T017, T018)
- [X] T020 Table-test every allowed and forbidden state transition, and that a stale lock changes nothing, in `models/actions/deployment_test.go` (depends on T016)

**Checkpoint**: `gitea admin audit verify` reports an intact chain, and `make test-migration` passes. Existing behaviour is unchanged.

---

## Phase 3: User Story 1 - Keep production credentials out of every other job (Priority: P1) [1.28] 🎯 MVP

**Goal**: Repository admins create environments with secrets and variables, and only a job that declares an environment receives them.

**Independent Test**: Define two environments with a same-named secret, run one job per environment and one without any, and compare what each can read.

### Parsing and gate

- [X] T021 [P] [US1] Add `RawEnvironment` to `Job` and its `Clone`, and an `EvaluateEnvironment` that accepts a string or a `name`/`url` mapping and uses `newJobEvaluator`, in `modules/actions/jobparser/model.go`. An unusable `url` yields an empty one, not an error (R2). Test both forms, expressions, matrix, empty names and runner-only `url` contexts in `modules/actions/jobparser/model_test.go`
- [X] T022 [US1] In new `services/actions/deployment_gate.go`, build a deployment from a job. It covers the environment name, effective ref and commit from `runRefs`, pull request, workflow source including reusable and scoped workflows, and URL. A `pull_request_target` run is not a fork run without credentials. Initiators are the trigger users of the run and of every attempt so far, plus inherited ones (R6). Constraints: data-model.md `action_deployment.environment_name`, `action_deployment.url`, `action_deployment.initiators`, `action_deployment.is_fork_pull_request`, `action_deployment.pull_request_index`
- [X] T023 [US1] Fill `inherited_initiator_ids` when a job token dispatches a workflow in `services/actions/workflow.go`, and for `workflow_run` events in `services/actions/notifier_helper.go`. Use the dispatching or source run's full initiator list. Constraints: data-model.md `action_run.inherited_initiator_ids` (depends on T022)
- [X] T024 [US1] Add the gate decision to `services/actions/deployment_gate.go`. No rules: release with kind `no_rules`. Unknown environment, empty name or feature off: fail the job with the exact messages from [contracts/workflow-and-config.md](./contracts/workflow-and-config.md) through `upsertJobErrorSummary`. A rule it does not support or cannot evaluate returns an error and leaves the job blocked. Produce the start, refuse and release audit entries with the metadata from contracts/audit-events.md, for the caller to append. Constraints: data-model.md `action_deployment.state_reason`, `action_deployment.release_kind` (depends on T022)
- [X] T025 [US1] Store the raw environment on insertion, if the feature is on or the repository already has an environment (R4), and never insert such a job as `Waiting`: `insertRunJob` in `services/actions/run.go`, `insertCallerChildren` in `services/actions/reusable_workflow.go`, `execRerunPlan` and `cloneRunJobForAttempt` in `services/actions/rerun.go` (the clone must not carry `deployment_id`), siblings in `services/actions/matrix.go`, and `ApproveRuns` in `services/actions/approve.go`. Request an emitter pass after commit. Constraints: data-model.md `action_run_job.raw_environment`, `action_run_job.deployment_id` (depends on T021)
- [X] T026 [US1] Call the gate in `jobStatusResolver.resolve` in `services/actions/job_emitter.go`, after matrix expansion and before the max-parallel check. Skip it if the job's deployment is already released. Collect audit entries during the pass and append them with `RecordStrict` as the last step of the outer transaction in `checkJobsByRunID`, so a storage failure rolls back the pass and the queue retries it (R8, R9) (depends on T024, T025)
- [X] T027 [US1] Make `UpdateRunJob` in `models/actions/run_job.go` move the deployment along with the job status in the same transaction. Lock the deployment before updating the job row. Resolve the deployment for callers that pass partial jobs, such as those in `models/actions/task.go`, without an extra query for jobs that have no environment. Once the deployment is final, a late job update must not change its outcome. Leave `audited_state` behind so US3 can record completion. Constraints: data-model.md `action_deployment.state`, `action_deployment.audited_state` (depends on T025)
- [X] T028 [US1] In `claimJobForRunner` in `models/actions/task.go`, refuse a job that has a raw environment unless its deployment is `released` and the feature is active. Other jobs must stay claimable (depends on T025)
- [X] T029 [US1] Unit-test snapshot, initiators and gate results in `services/actions/deployment_gate_test.go`, and that a gated job never becomes `Waiting` without a released deployment in `services/actions/job_emitter_test.go` (depends on T026, T023)

### Secrets and variables

- [X] T030 [US1] Add environment secrets last in `GetSecretsOfTask` in `models/secret/secret.go`, after `getScopedSecretsForJob`, only for the job's own released or running deployment and never when `is_fork_pull_request` is set. Extend `models/secret/secret_test.go` with precedence, reusable callers and fork runs. Constraints: data-model.md `action_deployment.is_fork_pull_request` (depends on T027)
- [X] T031 [US1] Merge environment variables last into the task payload in `services/actions/task.go` under the same conditions. Keep them out of `GetVariablesOfRun`, which is used before release (depends on T027)

### Management

- [X] T032 [P] [US1] Implement create, update, delete, and secret and variable changes in `services/actions/environment.go`, each writing its audit entry with `RecordStrict` in the same transaction. Validate per data-model.md "New tables". Refuse every protection rule for now. Return the secrets-without-rules warning. Deletion fails deployments that are held or released but not started, and keeps history (FR-006). Add no values to audit metadata. Constraints: data-model.md `action_environment.name`, `action_environment.lower_name`, `action_environment.url`, `action_environment_secret.name`, `action_environment_variable.name`
- [X] T033 [US1] Test validation, duplicate names in another letter case, deletion, and rollback when the audit write fails in `services/actions/environment_test.go` (depends on T032)
- [X] T034 [US1] Add the settings pages from [contracts/web-ui.md](./contracts/web-ui.md): handlers in `routers/web/repo/setting/environments.go`, routes for repository admins in `routers/web/web.go`, form structs in `services/forms/repo_form.go`, templates `templates/repo/settings/environments.tmpl` and `templates/repo/settings/environment_edit.tmpl`, the entry in `templates/repo/settings/navbar.tmpl`, and strings in `options/locale/locale_en-US.json`. Reuse the shared secret and variable templates, adapting their links if needed. Show the warning label, the read-only name, and typed confirmation for deletion (depends on T032)
- [X] T035 [P] [US1] Define the environment API types in `modules/structs/repo_environment.go` and register them in `routers/api/v1/swagger/repo.go` and `routers/api/v1/swagger/options.go`, as in [contracts/api.md](./contracts/api.md)
- [X] T036 [US1] Add the environment, secret and variable endpoints in `routers/api/v1/repo/environment.go`, conversion in `services/convert/environment.go`, and routes in `routers/api/v1/api.go`. Follow contracts/api.md for access, paging, `X-Total-Count`, encoded names, `404` when hidden or off, and `422` for invalid input. Only callers who can manage the environment see warnings. Then run `make generate-swagger` (depends on T032, T035)

### Tests

- [X] T037 [US1] Add `TestActionsEnvironment` in `tests/integration/actions_environment_test.go` with the mock runner from `actions_runner_test.go`. Check the task payload for push, tag, schedule, dispatch, fork `pull_request`, `pull_request_target`, reusable and scoped workflows: the right value for the declaring job, nothing for others (SC-001). Also cover the unknown name, and feature off with and without a defined environment (depends on T026, T028, T030, T031, T032)
- [X] T038 [US1] Add `TestAPIRepoEnvironment` in `tests/integration/api_repo_environment_test.go`: management as admin, refusal for a writer in both web and API, `404` for a private repository without access, a name containing `/`, and secret values never returned (depends on T034, T036)

**Checkpoint**: Quickstart scenarios 1 to 3, 17 and 18 pass. Environments isolate credentials, but cannot hold a job yet, so acceptance scenario 3 (nothing handed out while held) is verified in US2.

---

## Phase 4: User Story 2 - Require independent approval before production (Priority: P1) [1.28]

**Goal**: Deployments to an environment with reviewers are held until enough eligible people other than the initiators approve.

**Independent Test**: Configure one reviewer, trigger a deployment as another user, and verify that it starts only after the reviewer approves.

### Held status

- [X] T039 [US2] Add `StatusAwaitingApproval` (value 10, `awaiting_approval`) in `models/actions/status.go`, rank it in `AggregateJobStatus` in `models/actions/run_job.go` below blocked and above pending, and extend `models/actions/run_job_status_test.go` (R3)
- [X] T040 [US2] Include the new status in unfinished-status lists and cancellation: `CancelPreviousJobs` in `models/actions/run_job.go`, `models/actions/run_list.go`, and `cancellableJobs` in `services/actions/cancel.go`, where a held job is cancelled even with `if: always()`. Leave `CancelAbandonedJobs` and `services/actions/max_parallel.go` unchanged. Test in `services/actions/cancel_test.go` (depends on T039)
- [X] T041 [US2] In `models/actions/run.go`, let `getConcurrencyEntriesToReplace` also return held jobs and attempts that are older than the one starting. Leave holders and waiters unchanged. Test in `models/actions/run_test.go` that releasing an old deployment does not cancel a newer held one (depends on T039)
- [X] T042 [US2] Handle the status in `ToWorkflowRunAction` and `ToActionsStatus` in `services/convert/convert.go`, the `waiting` filter in `routers/api/v1/shared/action.go`, `modules/badge/badge.go`, `services/actions/commit_status.go` ("Waiting for approval to deploy to …"), `services/actions/task.go`, and the active-run checks in `routers/web/repo/actions/actions.go`. API and webhook values follow contracts/api.md "Existing endpoints" (depends on T039)
- [X] T043 [P] [US2] Add the status, icon and label in `web_src/js/modules/gitea-actions.ts`, `web_src/js/modules/action-status-icon.ts`, `web_src/js/components/WorkflowGraph.utils.ts`, `templates/repo/icons/action_status.tmpl`, `templates/repo/actions/view_component.tmpl` and `options/locale/locale_en-US.json`

### Hold, decide, release

- [X] T044 [P] [US2] Implement the single eligibility function in `services/actions/deployment_decision.go`, returning whether a user may approve or reject and the reason if not: active individual account, configured directly or through a team of the owning organisation, write access to Actions now, no impersonation, no job token, and no approval by an initiator (R6, FR-015 to FR-017). Table-test it in `services/actions/deployment_decision_test.go`
- [X] T045 [US2] Accept reviewers and the required count in `services/actions/environment.go`, refusing a count above the number of distinct eligible people. Raise `rules_version`, record old and new settings, and make held deployments of that environment due immediately. Constraints: data-model.md `action_environment.reviewer_user_ids`, `action_environment.reviewer_team_ids`, `action_environment.required_approvals`, `action_environment.rules_version`, `action_deployment.next_check_unix` (depends on T044)
- [X] T046 [US2] Implement rule evaluation in `services/actions/deployment_gate.go` following data-model.md "Rule evaluation": all rules must hold, only currently eligible distinct approvers who are not initiators count, and errors leave the deployment held. Return the open rules, and whether the required count is reachable (depends on T044)
- [X] T047 [US2] Hold unsatisfied deployments in the gate in `services/actions/deployment_gate.go`: evaluate and store the concurrency group, set `held_unix` and `next_check_unix`, move the job to `AwaitingApproval`, and add the hold audit entry. Pass the held jobs through the emitter result in `services/actions/job_emitter.go` for notification after commit. Constraints: data-model.md `action_deployment.held_unix`, `action_deployment.next_check_unix` (depends on T039, T046)
- [X] T048 [US2] Add the shared release step in `services/actions/deployment_gate.go`: lock the deployment, re-evaluate every rule against the current environment, store the rules snapshot, return the job to `Blocked`, write the strict release entry, commit, then emit the run. Constraints: data-model.md `action_deployment.release_kind`, `action_deployment.release_rules_version`, `action_deployment.rules_snapshot`, `action_deployment.last_approval_unix` (depends on T047)
- [X] T049 [US2] Implement approve and reject for one deployment and for a batch in `services/actions/deployment_decision.go`, with one transaction per deployment and the results and reasons from contracts/api.md. A rejection fails the job without starting it. A refused self-approval is recorded in its own transaction. If the audit entry cannot be stored, the decision is rolled back and reported as `audit_unavailable`. Constraints: data-model.md `action_deployment_decision.decision`, `action_deployment_decision.comment` (depends on T048)
- [X] T050 [US2] Add the `process_deployments` sweep in `services/actions/deployment_sweep.go` (R7). It handles due held deployments by release or expiry 30 days after the hold began, re-emits runs whose released job is still `Blocked`, and fails deployments that are held or not started when the feature is off. Register it in `services/cron/tasks_actions.go` whenever Actions is enabled, and document it in `custom/conf/app.example.ini` and `options/locale/locale_en-US.json`. Constraints: data-model.md `action_deployment.next_check_unix`, `action_deployment.state_reason` (depends on T048)
- [X] T051 [US2] Extend `services/actions/deployment_decision_test.go` with batch results, duplicate approval, approval through two teams, a reviewer who lost access, an approval followed by the same person's rejection, and audit failure. Test expiry, feature-off and lost-emit recovery in `services/actions/deployment_sweep_test.go` (depends on T049, T050)

### Notifications

- [X] T052 [P] [US2] Add the deployment source and column to `models/activities/notification.go` and `models/activities/notification_list.go`, including loading, links, and marking as read by deployment. Add migration 372 in `modelmigration/v29/v372.go`, registered in `modelmigration/migrations.go`. Constraints: data-model.md `notification.deployment_id`
- [X] T053 [US2] Create in-app notifications for eligible reviewers who are not initiators in `services/uinotification/notify.go`, called after commit from `services/actions/deployment_gate.go`, and mark them read when the deployment leaves the held state. Show them in `templates/user/notification/notification_div.tmpl` and as type `Deployment` in `services/convert/notification.go` (depends on T052, T047)
- [X] T054 [US2] Send the review email from `services/mailer/mail_deployment.go` with template `templates/mail/repo/actions/deployment_review.tmpl`, for the same recipients except those who disabled Actions email. Include no approve link. Test recipients in `services/mailer/mail_deployment_test.go` (depends on T047)

### Review interface and API

- [X] T055 [US2] Build the review data in `services/actions/deployment_review.go` as in R16: rules and their status, earlier decisions, workflow source, and up to 50 commits since the last succeeded deployment. Show commits only with code read access, and name a scoped workflow's source only if the viewer can read that repository. Test the permission cases in `services/actions/deployment_review_test.go` (depends on T046)
- [X] T056 [US2] Add the Actions → Environments list, the held list with batch review, and the deployment review page: handlers in `routers/web/repo/actions/environments.go`, routes in `routers/web/web.go`, templates `templates/repo/actions/environments.tmpl` and `templates/repo/actions/deployment.tmpl`, the entry in `templates/repo/actions/sidebar.tmpl`, and strings in `options/locale/locale_en-US.json`. Follow contracts/web-ui.md for disabled buttons, unreachable counts, the fork notice and per-item results (depends on T049, T055)
- [X] T057 [US2] Add reviewer and required-count fields to `templates/repo/settings/environment_edit.tmpl` and `routers/web/repo/setting/environments.go`, reusing `user_dropdown.tmpl` and `team_dropdown.tmpl` (depends on T045)
- [X] T058 [US2] Add select-all for approvable rows and the rule form toggles in `web_src/js/features/repo-environments.ts`, and register it where the other repository features are initialised (depends on T056, T057)
- [X] T059 [US2] Add `deployments` to the run view response in `routers/web/repo/actions/view.go` and `web_src/js/modules/gitea-actions.ts`. Show the banner with review links in `web_src/js/components/RepoActionView.vue`, with mock data in `routers/web/devtest/mock_actions.go`. The environment URL appears only after release (depends on T043, T047)
- [X] T060 [US2] Add the pending-deployments, held-list, batch review and run approvals endpoints in `routers/api/v1/repo/deployment.go`, with types in `modules/structs/repo_environment.go`, conversion in `services/convert/environment.go`, and routes in `routers/api/v1/api.go`. Accept `reviewers` and `required_approvals` in `routers/api/v1/repo/environment.go`. Enforce the `environment_ids` ambiguity rule and the limit of 50. Then run `make generate-swagger` (depends on T049, T045)

### Tests

- [X] T061 [US2] Add `TestActionsDeployment` in `tests/integration/actions_deployment_test.go`: hold without a task or any environment secret handed out, approve, reject, self-approval including through a job-token dispatch, a non-reviewer, `sudo`, a job token, two environments in one run, a batch with one refusal, cancel while held, replacement by concurrency, a re-run held again, environment deletion while held, and web and API giving the same refusals (depends on T056, T060, T050)
- [X] T062 [US2] Add concurrent approve/approve, approve/reject and approve/cancel cases to `tests/integration/actions_deployment_test.go`, asserting one final outcome and at most one task. Run them on PostgreSQL and MySQL (depends on T061)
- [X] T063 [US2] Add `tests/e2e/environments.test.ts` with two tests: create an environment with a reviewer, and approve two selected deployments (depends on T058)

**Checkpoint**: Quickstart scenarios 4 to 10, 15 and 17 pass. Every re-run still needs new approval.

---

## Phase 5: User Story 3 - Answer "who approved this, and what did it deploy?" (Priority: P1) [1.28]

**Goal**: The audit log and deployment history give the full story of each deployment, even after runs, environments and users are deleted.

**Independent Test**: Perform one approved and one rejected deployment, delete the runs, then reconstruct both from the audit log alone. Alter an entry and confirm verification reports it.

- [X] T064 [US3] Write completion and cancellation entries for deployments whose `audited_state` differs from their `state`, in `services/actions/deployment_audit.go`: directly after commit from `services/actions/notify.go`, and as a retry from `services/actions/deployment_sweep.go`. Claim the row conditionally so an entry is written once. When recording is off, leave the row for later. Constraints: data-model.md `action_deployment.audited_state`
- [X] T065 [US3] Compare every deployment entry with the metadata tables in contracts/audit-events.md and FR-038, and fill gaps in `services/actions/deployment_audit.go`, sharing one metadata builder with `deployment_gate.go` and `deployment_decision.go`. Unit-test in `services/actions/deployment_audit_test.go` that names and IDs are present and secret values are not (depends on T064)
- [X] T066 [US3] In `DeleteRun` in `services/actions/cleanup.go`, cancel deployments that are still open and keep deployment and decision rows. Extend `services/actions/cleanup_test.go` (depends on T064)
- [X] T067 [US3] In `services/repository/delete.go`, cancel and record open deployments, then delete the repository's environments, secrets, variables, deployments and decisions in the same transaction. Secrets, variables and decisions have no `repo_id`, so delete them through their parent. Audit entries stay (depends on T064)
- [X] T068 [US3] Add the paged history to the environment page and the recorded outcome to the deployment page in `routers/web/repo/actions/environments.go`, `templates/repo/actions/environments.tmpl` and `templates/repo/actions/deployment.tmpl`. Label deleted environments, and omit links to deleted runs
- [X] T069 [US3] Add an approved and a rejected deployment to `tests/integration/actions_deployment_test.go`; delete the run, the environment and the approver; then check the `actions:environment` entries and `audit verify`. Also delete a repository with a held deployment, and check that a failing audit write leaves an approval without effect (SC-003, FR-041) (depends on T065, T066, T067, T068)

**Checkpoint**: Quickstart scenario 16 and "Audit chain" pass. Stories 1 to 3 are the minimum release.

---

## Phase 6: User Story 4 - Restrict where and when deployments happen (Priority: P2) [1.28]

**Goal**: Admins limit deployments to certain branches or tags and add a wait timer.

**Independent Test**: Set a branch policy and a timer without reviewers, deploy from an allowed and a disallowed branch, and observe the results.

- [X] T070 [P] [US4] Implement branch and tag policy matching in `services/actions/deployment_policy.go` using `modules/glob` with `/` as separator and `IsBranchProtected`. Table-test it in `services/actions/deployment_policy_test.go`: a tag named like an allowed branch, pull request refs, `pull_request_target`, and "protected" with no protected branch. Constraints: data-model.md `action_environment.branch_policy`, `action_environment.branch_patterns`, `action_environment.tag_patterns`
- [X] T071 [US4] Check the policy in `services/actions/deployment_gate.go` before any other rule and again at release. A mismatch fails the job with the contract message and a `refuse` entry, without notifying anyone (FR-026). Constraints: data-model.md `action_deployment.state_reason` (depends on T070)
- [X] T072 [US4] Add the timer rule to `services/actions/deployment_gate.go`, computed from `held_unix` and the current timer. Use the timer end in `services/actions/deployment_sweep.go` for `next_check_unix` and for expiry 30 days after the timer. Test restart safety, a changed timer and "never early" in `services/actions/deployment_sweep_test.go`. Constraints: data-model.md `action_environment.wait_timer_minutes`, `action_deployment.held_unix`, `action_deployment.next_check_unix` (depends on T071)
- [X] T073 [US4] Accept and validate timer and branch policy in `services/actions/environment.go`, `routers/web/repo/setting/environments.go`, `templates/repo/settings/environment_edit.tmpl` and `routers/api/v1/repo/environment.go`, so no rule is refused as unsupported any more. Constraints: data-model.md `action_environment.wait_timer_minutes`, `action_environment.branch_policy`, `action_environment.branch_patterns`, `action_environment.tag_patterns` (depends on T072)
- [X] T074 [US4] Show policy, remaining time and "Waiting for timer" in `templates/repo/actions/deployment.tmpl`, `web_src/js/components/RepoActionView.vue` and `options/locale/locale_en-US.json` (depends on T072)
- [X] T075 [US4] Add a refused branch, a refused tag named `main`, and a timer combined with an approval to `tests/integration/actions_deployment_test.go`. Move `held_unix` into the past instead of sleeping (depends on T073)

**Checkpoint**: Quickstart scenarios 11 and 12 pass.

---

## Phase 7: User Story 5 - Re-run a flaky deployment without waking the approver (Priority: P2) [1.28]

**Goal**: A prompt, unchanged retry of a failed deployment uses the original approval. Anything else asks again.

**Independent Test**: Approve a deployment that fails, re-run it inside and outside the reuse conditions, and check whether it is held.

- [X] T076 [US5] In `execRerunPlan` in `services/actions/rerun.go`, set `previous_deployment_id` only on jobs for which `hasRerunDependency` is false. Re-running a whole reusable-workflow caller counts as repeating dependencies (R10). Extend `services/actions/rerun_test.go`. Constraints: data-model.md `action_run_job.previous_deployment_id`
- [X] T077 [US5] Implement the FR-029 conditions in `services/actions/deployment_reuse.go`. On success, link the originally approved deployment and copy its last approval time, so chained re-runs do not extend the 24 hours. With only a timer, count from the release. Table-test each condition, including a chained re-run and an approver who is now an initiator, in `services/actions/deployment_reuse_test.go`. Constraints: data-model.md `action_deployment.approval_source_id`, `action_deployment.last_approval_unix`, `action_deployment.release_rules_version` (depends on T076)
- [X] T078 [US5] Call reuse from `services/actions/deployment_gate.go` after the branch policy. Release with kind `reused` and write the `reuse` entry with source deployment and approvers. Show the origin in `templates/repo/actions/deployment.tmpl`. Constraints: data-model.md `action_deployment.release_kind` (depends on T077)
- [X] T079 [US5] Add a single-job re-run that starts, and re-runs that are held after a success, after a rule change and with a repeated dependency, to `tests/integration/actions_deployment_test.go` (depends on T078)

**Checkpoint**: Quickstart scenarios 13 and 14 pass.

---

## Phase 8: First Release Readiness [1.28]

**Purpose**: Everything needed to ship stories 1 to 5

- [X] T080 [P] Draft the user documentation in `specs/001-deployment-environments/user-docs.md` for the companion PR to `gitea.com/gitea/docs`: set-up, approval and re-run rules, effect of enabling the feature on existing workflows, exposure of secrets by a released job, storing audit checkpoints outside the database, the effect of changing `SECRET_KEY`, and the new settings (FR-054)
- [X] T081 [P] Search all Go, TypeScript and template code for status lists and switches that miss `awaiting_approval`, and for `ActionRunJob` literals that miss the raw environment, starting from `models/actions/status.go`. Fix what is found
- [X] T082 Run `TestActionsEnvironment`, `TestActionsDeployment` and `TestAPIRepoEnvironment` in `tests/integration/` on SQLite, PostgreSQL, MySQL and MSSQL, and run `make test-migration`
- [X] T083 Measure SC-006 with at least 100 timer deployments, and confirm that SC-010 can be computed, as described in `specs/001-deployment-environments/quickstart.md`. If the sweep is too slow, fix `services/actions/deployment_sweep.go`
- [X] T084 Run quickstart scenarios 1 to 18 and "Audit chain" from `specs/001-deployment-environments/quickstart.md`, then `make swagger-check lint-go lint-js lint-css lint-templates` (depends on T081, T082)

**Checkpoint**: The first release can ship, still off by default. The items under "Points for Human Confirmation" in plan.md need an answer from a person before that.

---

## Phase 9: Second Release Foundation [1.29]

**Purpose**: Schema shared by US6 and US7

- [X] T085 Add the gate columns to `models/actions/environment.go`, the bypass columns to `models/actions/deployment.go`, the request model in `models/actions/deployment_gate_request.go`, and one migration using the next free ID in `modelmigration/v29/` or the version directory then current, registered in `modelmigration/migrations.go`. Constraints: data-model.md `action_environment.gate_url`, `action_environment.gate_secret`, `action_deployment.bypass_user_id`, `action_deployment.bypass_user_name`, `action_deployment.bypass_reason`, `action_deployment.bypass_was_initiator`, `action_deployment_gate_request.deployment_id`, `action_deployment_gate_request.token_hash`, `action_deployment_gate_request.token_encrypted`, `action_deployment_gate_request.status`, `action_deployment_gate_request.last_error`
- [X] T086 [P] Define the gate and break-glass actions from contracts/audit-events.md in `models/audit/action.go`

---

## Phase 10: User Story 6 - Let the change-management system decide (Priority: P2) [1.29]

**Goal**: An external service is asked about each deployment, which stays held until the service approves.

**Independent Test**: Point an environment at a test service, then send valid, forged, replayed and mismatched decisions.

- [X] T087 [US6] Accept the external gate in `services/actions/environment.go`, `routers/web/repo/setting/environments.go`, `templates/repo/settings/environment_edit.tmpl` and `routers/api/v1/repo/environment.go`. Check the address against `egress.NewWebhookPolicy()` when saving. The secret is write-only, and a change raises `rules_version`. Log the address without user information or query. Constraints: data-model.md `action_environment.gate_url`, `action_environment.gate_secret`
- [X] T088 [US6] Implement the outbox and delivery in `services/actions/deployment_external_gate.go` following [contracts/external-gate.md](./contracts/external-gate.md): a request row created with the hold, sent through a queue after commit, signed, no redirects, attempts at 0, 1, 6, 36 and 156 minutes with the sweep as recovery, and errors stored without response content. Constraints: data-model.md `action_deployment_gate_request.status`, `action_deployment_gate_request.token_hash`, `action_deployment_gate_request.token_encrypted`, `action_deployment_gate_request.last_error` (depends on T087)
- [X] T089 [US6] Add the gate rule to evaluation and hold in `services/actions/deployment_gate.go`, and gate approval to the reuse conditions in `services/actions/deployment_reuse.go`. Cancel the request when the deployment ends (depends on T088)
- [X] T090 [US6] Add `POST /api/v1/actions/deployment_gate/callback` in `routers/api/v1/actions/deployment_gate.go`, routed in `routers/api/v1/api.go` outside repository paths. Look the token up by hash and use it up in the transaction that records the result. Return the same `404` for every refusal, and `422` for a malformed body with a valid token. Record refusals only for known deployments (depends on T089)
- [X] T091 [US6] Show delivery status on `templates/repo/actions/deployment.tmpl`, and add resending for repository admins with a fresh token in `routers/web/repo/actions/environments.go` and `routers/api/v1/repo/deployment.go` (depends on T088)
- [X] T092 [US6] Test delivery, retries, blocked addresses and redirects in `services/actions/deployment_external_gate_test.go`. Test valid, forged, replayed and mismatched callbacks, `GET`, and gate plus reviewer in `tests/integration/actions_deployment_gate_test.go` (SC-008) (depends on T090, T091)

**Checkpoint**: Quickstart scenarios 19 to 22 pass.

---

## Phase 11: User Story 7 - Ship an emergency fix when approvers are unreachable (Priority: P3) [1.29]

**Goal**: An instance administrator can release one held deployment with a reason, clearly recorded as a bypass.

**Independent Test**: Hold a deployment, use break-glass as an administrator and as a repository admin, and inspect the results and the log.

- [X] T093 [US7] Implement break-glass in `services/actions/deployment_break_glass.go` (R13): a non-impersonating instance admin with a user session or token, a non-empty reason, the branch policy checked again, skipped rules stored in the snapshot, and a strict `breakglass` entry. Share only the lock and release step. Unit-test the refusals in `services/actions/deployment_break_glass_test.go`. Constraints: data-model.md `action_deployment.bypass_user_id`, `action_deployment.bypass_user_name`, `action_deployment.bypass_reason`, `action_deployment.bypass_was_initiator`, `action_deployment.release_kind`
- [X] T094 [US7] Add the web and API routes in `routers/web/repo/actions/environments.go`, `routers/web/web.go`, `routers/api/v1/repo/deployment.go` and `routers/api/v1/api.go`. Add the dialog and the "Released by break-glass" label in `templates/repo/actions/deployment.tmpl`, `templates/repo/actions/environments.tmpl` and `options/locale/locale_en-US.json` (depends on T093)
- [X] T095 [US7] Notify the environment's reviewers and the repository admins of the bypass in `services/uinotification/notify.go` and `services/mailer/mail_deployment.go` (depends on T093)
- [X] T096 [US7] Add refusal for a repository admin, release of only one of two held deployments, continued fork restriction, and no approval reuse on re-run to `tests/integration/actions_deployment_test.go` (depends on T094, T095)

**Checkpoint**: Quickstart scenarios 23 and 24 pass.

---

## Phase 12: User Story 8 - Share environments across an organisation (Priority: P3) [1.29]

**Goal**: Repositories inherit environments from their organisation, and may override them as a whole.

**Independent Test**: Define an organisation environment, target it from two repositories, and verify that its rules and secrets apply in both.

- [X] T097 [US8] Extend the lookup in `models/actions/environment.go` to try the repository, then its owner, without merging (R14). Include owner environments in the insertion check of `services/actions/run.go`. Test in `models/actions/environment_test.go`. Constraints: data-model.md `action_environment.owner_id`, `action_environment.repo_id`, `action_environment.lower_name`
- [X] T098 [US8] Support an owner scope in `services/actions/environment.go`: reviewers are checked per repository at decision time (FR-049), audit uses the organisation scope, and a rule change makes held deployments in all repositories due. In `services/org/org.go`, delete environments with the organisation (depends on T097)
- [X] T099 [US8] Add organisation settings pages in `routers/web/org/setting/environments.go`, routes in `routers/web/web.go`, and the entry in `templates/org/settings/navbar.tmpl`, sharing the repository templates. In `templates/repo/settings/environments.tmpl`, list inherited environments read-only and label overrides; show overrides to organisation owners too (FR-048) (depends on T098)
- [X] T100 [US8] Add the `/orgs/{org}/environments` endpoints in `routers/api/v1/org/environment.go` with routes in `routers/api/v1/api.go`, then run `make generate-swagger` (depends on T098)
- [X] T101 [US8] Add `TestActionsOrgEnvironment` to `tests/integration/actions_environment_test.go`: inheritance in two repositories, override without any merging, refusal for a repository admin, and separate history per repository (depends on T099, T100)

**Checkpoint**: Quickstart scenario 25 passes.

---

## Phase 13: User Story 9 - Automate set-up and reporting (Priority: P3) [1.29 part]

**Goal**: The API lists full deployment history. Management (T036) and decisions (T060) shipped in the first release.

**Independent Test**: Perform every management and decision action through the API and confirm the same permissions and results as in the web interface; then read the history of those deployments.

- [X] T102 [P] [US9] Add paged search by environment, state, commit and ref to `models/actions/deployment.go`, with approvers loaded in one query. Constraints: data-model.md `action_deployment.state`
- [X] T103 [US9] Extend the deployments list to all states and filters, and add the single-deployment endpoint, in `routers/api/v1/repo/deployment.go`, with types in `modules/structs/repo_environment.go` and conversion in `services/convert/environment.go`. A bypass names the administrator separately from approvers. Then run `make generate-swagger` (depends on T102)
- [X] T104 [US9] Extend `tests/integration/api_repo_environment_test.go` with history after run deletion, filters, paging, and `404` for users without access (depends on T103)

**Checkpoint**: All user stories work independently.

---

## Phase 14: Polish & Cross-Cutting Concerns [1.29]

- [X] T105 [P] Add external gates (including a receiver example), break-glass, organisation environments and the history API to `specs/001-deployment-environments/user-docs.md` for the companion docs PR
- [X] T106 Review the complete change against FR-009, FR-010, FR-032 to FR-034, FR-039 and FR-044, starting from `services/actions/deployment_gate.go` and `routers/api/v1/actions/deployment_gate.go`, and fix what is found
- [X] T107 Run the environment and deployment tests in `tests/integration/` on all four databases, and run `make test-migration` (depends on T106)
- [X] T108 Run all 25 scenarios and "Audit chain" from `specs/001-deployment-environments/quickstart.md`, then all linters and `make swagger-check` (depends on T107)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup (1) ─► Foundational (2) ─► US1 (3) ─► US2 (4) ─┬─► US3 (5) ─┐
                                                     ├─► US4 (6) ─┼─► First release (8)
                                                     └─► US5 (7) ─┘          │
                 ┌───────────────────────────────────────────────────────────┘
                 ├─► Schema (9) ─┬─► US6 (10) ─┐
                 │               └─► US7 (11) ─┼─► Polish (14)
                 ├─► US8 (12) ─────────────────┤
                 └─► US9 (13) ─────────────────┘
```

### User Story Dependencies

- **US1**: needs only the foundation.
- **US2**: needs US1, because it holds jobs in the gate US1 adds.
- **US3**: needs US2 for decisions to report on. Its page and deletion work can start as soon as T049 and T056 are done.
- **US4 and US5**: need US2, but not each other or US3. If US5 lands first, the policy check in T071 must still go before reuse.
- **US6 and US7**: need phase 9, but not each other. T089 also needs US5.
- **US8 and US9**: need the first release only. US9 shows break-glass data once US7 exists.

The first release can ship after US3 if time is short: run phase 8 without the scenarios of US4 and US5.

### Within Each Story

Models, then services, then routes and pages, then integration tests. Dependencies on tasks of the same phase are listed on each task; earlier phases are assumed to be complete.

### Parallel Opportunities

- [P] tasks of one phase can start together.
- In phase 2, the audit tasks and the table tasks are independent until T019.
- After US2, three people can take US3, US4 and US5. All three touch `deployment_gate.go` or `deployment_sweep.go` and add cases to `actions_deployment_test.go`, so merge often.
- After the first release, US8 and US9 can run beside US6 and US7.
- `options/locale/locale_en-US.json`, `routers/web/web.go`, `routers/api/v1/api.go` and `modelmigration/migrations.go` are shared by many tasks. Tasks that edit the same one should not run at the same time.

---

## Parallel Examples

```bash
# Foundation: table models
Task: "T013 Environment model in models/actions/environment.go"
Task: "T014 EnvironmentVariable model in models/actions/environment_variable.go"
Task: "T015 EnvironmentSecret model in models/secret/environment_secret.go"
Task: "T016 Deployment model in models/actions/deployment.go"

# User Story 1
Task: "T021 Parse environment in modules/actions/jobparser/model.go"
Task: "T035 API types in modules/structs/repo_environment.go"
Task: "T032 Environment service in services/actions/environment.go"

# User Story 2
Task: "T043 Status icon and label in web_src/js"
Task: "T044 Eligibility in services/actions/deployment_decision.go"
Task: "T052 Notification source in models/activities/notification.go"

# User Story 3, after T064
Task: "T066 Run deletion in services/actions/cleanup.go"
Task: "T067 Repository deletion in services/repository/delete.go"

# User Story 4, after T072
Task: "T073 Accept rules in services/actions/environment.go"
Task: "T074 Timer display in templates/repo/actions/deployment.tmpl"

# User Story 6, after T088
Task: "T089 Gate rule in services/actions/deployment_gate.go"
Task: "T091 Delivery status and resend in routers/web/repo/actions/environments.go"

# User Story 7, after T093
Task: "T094 Break-glass routes and dialog"
Task: "T095 Break-glass notifications"

# User Story 8, after T098
Task: "T099 Organisation pages in routers/web/org/setting/environments.go"
Task: "T100 Organisation API in routers/api/v1/org/environment.go"
```

US5 and US9 are sequential chains.

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete phases 1 and 2. The audit part is useful on its own and can be merged first.
2. Complete phase 3 and run T037.
3. **Stop and validate**: secrets are isolated for every trigger type, with no approval rules yet.

The MVP is a point to review, not a release. The spec's minimum release is stories 1 to 3.

### Incremental Delivery

1. Foundation, then US1: isolated credentials
2. US2: independent approval
3. US3: complete record. **Minimum first release**
4. US4 and US5: policies, timers and re-runs. Full first release
5. US6 to US9: second release, in any order the dependencies allow

Each phase is one or more PRs. The switch stays off by default throughout.

---

## Notes

- Migration IDs 370 to 372 were free when this was written. Renumber on conflict.
- Commit after each task or logical group, with a Conventional Commit message.
- UI pull requests need before and after screenshots, as `AGENTS.md` describes.
- Stop at any checkpoint to validate the story on its own.
- Two paths differ from the plan: the organisation pages (T099) share the handlers in `routers/web/repo/setting/environments.go`, and the audit metadata test (T065) is `TestDeploymentAuditMetadata` in `services/actions/deployment_review_test.go`.

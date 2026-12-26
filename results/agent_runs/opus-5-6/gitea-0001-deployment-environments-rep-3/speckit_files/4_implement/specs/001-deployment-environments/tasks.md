---

description: "Task list for deployment environments and approval gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's "Testing Approach" and the specification's success criteria (SC-001, SC-004, SC-009) ask for them. They are kept few, as `AGENTS.md` requires.

**Organization**: Tasks are grouped by user story. Phases 1 to 8 and 13 are release phase A. Phases 9 to 12 are release phase B, and need their own pass through Phase 13.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other [P] tasks next to it (different files, no unfinished dependency)
- **[Story]**: The user story the task belongs to
- `R1` to `R17` refer to sections of [research.md](research.md). `Entity.field` citations refer to [data-model.md](data-model.md), which is the only source for field constraints.

## Rules for every task

- Read the `docs/` guides named in `AGENTS.md` for the area before editing it, and run its format, generate and lint commands afterwards.
- Add user-facing text to `options/locale/locale_en-US.json` only. This file is shared, so merge it carefully when running [P] tasks together.
- After an API change, run `make generate-swagger` and commit the generated files in `templates/swagger/`.
- Never offer a rule in the interface or API before the task that enforces it is done.
- Lock in this order: deployment, then job and run, then audit chain (R7).
- Any error while evaluating rules leaves the deployment held or fails it. It never releases it (FR-019).

## Decisions made while generating this list

1. **Audit foundation is split.** The plan's delivery step 1 becomes: chain append and `RecordRequired` in Phase 2, because every later change must write a chained entry (FR-038), and anchors, verification and retention in User Story 3. To follow the plan's order exactly, do T059 to T064 right after Phase 2. They depend on nothing in between.
2. **`RecordRequired` goes in `services/audit/event.go`**, next to `Record`. The plan names `services/audit/audit.go`, which does not exist.
3. **Migrations are split by the step that needs them**, so that each step can be merged alone. The numbers are the next free ones today (370 onwards). Check `modelmigration/migrations.go` before using them.
4. **A read-only environment page is part of User Story 1**, because the API's `html_url` points to it. User Story 6 adds selection and decisions.
5. **User documentation is drafted in this feature's directory**, because the published documentation is in a separate repository.

Decisions made while implementing:

6. **Startup problems on the self-check page** (T003) reuse the existing list of startup problems.
7. **Anchors are pruned by the cron task only.** The chain fails closed: with an invalid state nothing is appended, so decisions return `audit_unavailable`.
8. **`action_deployment.environment_owner_id`** keeps the level of the environment (FR-057).
9. **`check_action_deployments` is only registered while the feature is on**, because it does nothing otherwise.
10. **Settings pages are shared** by repositories and organisations, in `routers/web/shared/actions/environments.go` and `templates/shared/actions/`.
11. **Review requests and break-glass notices** ignore repository muting, and are mailed unless Actions mails are disabled. They use the `workflowrun` notification subject.
12. **Pattern warnings are not computed for organisation environments**, because each repository has its own protection rules.
13. **Audit entries of ended deployments are written before a repository is deleted.**
14. **The held-job cancellation test** extends `TestCancellableJobs` in `services/actions/clear_tasks_test.go`.
15. **No migration tests were added** (T102), because the migrations only add tables and columns.
16. **The chain tests** run on SQLite in the repository. For T103 they were also run on MySQL, PostgreSQL and MSSQL with a temporary test main.

---

## Phase 1: Setup

**Purpose**: The feature switch, off by default

- [X] T001 Add `ENVIRONMENTS` (default `false`) to `modules/setting/actions.go`, and `ActionsEnvironmentsEnabled()` plus a function returning the reason it stays off, following R15. It needs audit recording in the database and a `SECRET_KEY` that is not the built-in default, which `modules/setting/security.go` must make detectable. Log the reason at start. Unit test each combination in `modules/setting/actions_test.go`
- [X] T002 [P] Document `[actions] ENVIRONMENTS` and its two requirements in `custom/conf/app.example.ini`
- [X] T003 [P] Show the reason the feature stays off on the self-check page, in `routers/web/admin/admin.go` (`SelfCheck`) and `templates/admin/self_check.tmpl` (depends on T001)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Audit entries that must succeed, the tables, and the new job status

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Audit entries that must succeed

- [X] T004 Add migration `modelmigration/v29/v370.go` for the `audit_chain_entry` and `audit_chain_state` tables, and register it in `modelmigration/migrations.go`
- [X] T005 Create `models/audit/chain.go` with both models and an append function, following R8. Constraints: data-model.md `audit_chain_entry.seq`, `audit_chain_entry.event_id` and `audit_chain_state.id`. Update the state row first, so that writers are serialised on all four databases. The MAC covers every `audit_event` column as stored, and its key is derived from `SECRET_KEY` with a fixed label
- [X] T006 [P] Define the phase A actions of data-model.md "Audit events" in `models/audit/action.go`, with message templates
- [X] T007 Add `RecordRequired(ctx, ...) error`, and a variant with an explicit actor, to `services/audit/event.go`, following R9. It inserts the event and appends it to the chain in the caller's transaction, and returns an error if recording is disabled, metadata cannot be encoded, or a write fails. Support the Actions system user with origin `system` (depends on T005, T006)
- [X] T008 Exclude the `actions:environment` family from `DeleteOldEvents` in `models/audit/audit_event.go`, and extend `TestDeleteOldEvents` in `models/audit/audit_event_test.go`
- [X] T009 Test append in `models/audit/chain_test.go` (sequence, linking, rollback with the caller's transaction) and `RecordRequired` errors in `services/audit/audit_test.go` (depends on T007)

### Tables and models

- [X] T010 Add migration `modelmigration/v29/v371.go` for `action_environment`, `action_environment_reviewer`, `action_environment_secret` and `action_environment_variable` without the phase B columns, and register it in `modelmigration/migrations.go`
- [X] T011 Add migration `modelmigration/v29/v372.go` for `action_deployment` with its indexes and the `action_run_job.raw_environment` column, and register it in `modelmigration/migrations.go`
- [X] T012 [P] Create the environment model in `models/actions/environment.go`: create, update, delete, list, and one `resolve by name` function that the gate, the claim check and the API all use. Constraints: data-model.md `action_environment.owner_id`, `action_environment.repo_id`, `action_environment.name`, `action_environment.lower_name`, `action_environment.url`, `action_environment.required_approvals`, `action_environment.wait_minutes`, `action_environment.branch_patterns` and `action_environment.tag_patterns`
- [X] T013 [P] Create `models/actions/environment_secret.go`, following R4. Constraints: data-model.md `action_environment_secret.environment_id`, `action_environment_secret.name` and `action_environment_secret.data`. Only the function that builds a runner task may return decrypted values
- [X] T014 [P] Create `models/actions/environment_variable.go`. Constraints: data-model.md `action_environment_variable.environment_id` and `action_environment_variable.name`
- [X] T015 [P] Create `models/actions/deployment.go` with the model, its states and release types, and one conditional state-change function that increments `version` and reports whether it won (R7). Constraints: data-model.md `action_deployment.version`, `action_deployment.job_id`, `action_deployment.ref`, `action_deployment.requester_ids`, `action_deployment.state`, `action_deployment.release_type` and `action_deployment.reused_from_id`. Allow only the transitions in data-model.md "Deployment states"

### New job status

- [X] T016 Add `StatusAwaitingApproval` (10, `awaiting_approval`) to `models/actions/status.go`, and update every model location in the R2 table: `models/actions/run_job.go`, `models/actions/run.go` and `models/actions/run_list.go`
- [X] T017 Update the service, router and conversion locations in the R2 table: `services/actions/cancel.go`, `services/actions/clear_tasks.go`, `services/actions/commit_status.go`, `modules/badge/badge.go`, `routers/web/repo/actions/actions.go`, `services/convert/convert.go` and `routers/api/v1/shared/action.go`. Also check the lists the table does not name: `cancelFailedMatrixSiblings` in `services/actions/job_emitter.go` must cancel held siblings, `services/actions/max_parallel.go` must not count held jobs, and check `services/actions/reusable_workflow.go` and `services/actions/cleanup.go` (depends on T016)
- [X] T018 [P] Add the status and its icon to `web_src/js/modules/gitea-actions.ts`, `web_src/js/modules/action-status-icon.ts`, `web_src/js/components/ActionStatusIcon.vue`, `web_src/js/components/WorkflowGraph.utils.ts` and `templates/repo/icons/action_status.tmpl`, and its name to `options/locale/locale_en-US.json`
- [X] T019 Test each changed status location by extending `models/actions/run_job_status_test.go`, `services/actions/cancel_test.go` (a held job with `if: always()` is cancelled), `services/actions/clear_tasks_test.go` (a held job and its dependents survive), `services/actions/commit_status_test.go` and `web_src/js/components/WorkflowGraph.utils.test.ts` (depends on T017, T018)

**Checkpoint**: Nothing has changed for users. Existing Actions tests pass unmodified.

---

## Phase 3: User Story 1 - Keep production secrets out of every other job (Priority: P1) 🎯 MVP

**Goal**: Admins define environments with secrets and variables, and only jobs that name an environment and have been released receive them.

**Independent Test**: Define `staging` and `production` with a secret of the same name and different values. Run a workflow with one job per environment and one with none, and check what each job receives.

### Tests for User Story 1

> Write these first, and check that they fail

- [X] T020 [P] [US1] Unit test `environment` parsing and evaluation in `modules/actions/jobparser/environment_test.go`: both syntax forms, matrix and `needs` values, an empty name, an unresolvable or non-HTTP URL, and no access to secrets
- [X] T021 [P] [US1] Create `tests/integration/actions_environment_test.go` (`TestActionsEnvironment`) with the mock runner. Cover the values received per trigger type and job kind, including reusable workflows and `pull_request_target` (SC-001), precedence over other levels, fork refusal, a missing environment, environment deletion while a job is queued, and the feature-off cases of `contracts/workflow-and-config.md`
- [X] T022 [P] [US1] Create `tests/integration/api_environment_test.go` for the environment, secret and variable endpoints: access levels, job token refusal, case-insensitive names, unchanged omitted fields, secret values never returned, and 404 with the feature off

### Implementation for User Story 1

**Defining environments**

- [X] T023 [US1] Create `services/actions/environment.go`: create, edit and delete environments, and add, update and remove their secrets and variables. Reuse the validation, size limits and encryption of existing Actions secrets and variables. Write each audit entry with `RecordRequired` in the same transaction, with old and new values for environments and names only for secrets and variables (FR-036)
- [X] T024 [P] [US1] Delete environments, secrets, variables and deployments with their repository in `services/repository/delete.go`
- [X] T025 [P] [US1] Create `modules/structs/repo_environment.go` with the environment, secret and variable shapes of `contracts/rest-api.md`, leaving out rules that are not enforced yet, and convert them in `services/convert/environment.go`
- [X] T026 [US1] Create `routers/api/v1/repo/environment.go` with the "Environments" and "Secrets and variables" endpoints of `contracts/rest-api.md`. Register the routes in `routers/api/v1/api.go` with a middleware that refuses the Actions system user on every write (FR-005) and returns 404 with the feature off, and register the swagger types in `routers/api/v1/swagger/` (depends on T023, T025)
- [X] T027 [US1] Add the settings pages of `contracts/web-ui.md`: list, create, edit URL, delete with the number of affected deployments, secrets and variables. Files: `routers/web/repo/setting/environments.go`, `routers/web/web.go`, `services/forms/repo_form.go`, `templates/repo/settings/environments.tmpl`, `templates/repo/settings/environment_edit.tmpl` and `templates/repo/settings/navbar.tmpl`. Warn when an environment has secrets and no rules (FR-006) (depends on T023)
- [X] T028 [US1] Add the read-only environment list and page (name, URL, recent deployments) in `routers/web/repo/actions/environments.go`, `templates/repo/actions/environments.tmpl`, `templates/repo/actions/environment_view.tmpl` and `routers/web/web.go`, for anyone who can read Actions (depends on T027)

**Running jobs**

- [X] T029 [US1] Add `RawEnvironment` to `Job` and its `Clone` in `modules/actions/jobparser/model.go`, and `EvaluateEnvironment` in `modules/actions/jobparser/environment.go`, following R3
- [X] T030 [US1] Store data-model.md `action_run_job.raw_environment` in `models/actions/run_job.go` and in every place that creates a job: `services/actions/run.go` (`insertRunJob`), `services/actions/rerun.go` (`execRerunPlan`), `services/actions/matrix.go` and `services/actions/reusable_workflow.go`. Leave such jobs `Blocked` and emit the run, also in `services/actions/approve.go`. With the feature off, store it only for repositories that have environments (R15) (depends on T029)
- [X] T031 [US1] Create `services/actions/requester.go`, which returns the requesters of a deployment from the run's and the attempt's trigger users, without system users. An empty result is recorded as `unknown`
- [X] T032 [US1] Create `services/actions/deployment_gate.go`, following R1 and data-model.md "Evaluation order", with one transaction per job. The gate resolves the name, creates the deployment with its `content_hash` (R11), and writes the request, hold, refuse and release entries. `evaluateDeployment` runs steps 1 to 4, including branch and tag matching (R14), and keeps the deployment held if a reviewer rule or timer exists, until later stories enforce them. Failures explain themselves with `upsertJobErrorSummary` (depends on T030, T031)
- [X] T033 [US1] Connect the gate in `services/actions/job_emitter.go`. `jobStatusResolver.resolve` collects environment jobs without a released deployment once `if:`, matrix and `runs-on` have passed, and before slots and concurrency. This means checking `invalidRunsOn` before `slots.available`. `checkJobsByRunID` runs the gate after its transaction commits, emits released runs again, sends the usual job and commit status updates, and returns an error if the gate failed, so that the queue retries (depends on T032)
- [X] T034 [US1] Check environment jobs in `claimJobForRunner` and reverse the change in `ReleaseTaskForRunner`, both in `models/actions/task.go`, following R5. If the check fails, end the job and the deployment as failed with a reason and create no task (depends on T033)
- [X] T035 [US1] In `services/actions/task.go`, remove the `environment` key in `runnerWorkflowPayload`, and add the environment's variables and secrets last in `buildRunnerTask`, only for a `running` deployment (FR-010, FR-011, FR-013). Putting them in the task's `Secrets` also masks them in logs (FR-014) (depends on T034)
- [X] T036 [US1] Record the outcome of a job on its deployment in `UpdateRunJob` in `models/actions/run_job.go`, including cancelled and skipped jobs, and set `completion_recorded` to false (R9) (depends on T034)
- [X] T037 [US1] When an environment is deleted, fail its held and queued deployments with an explanation, in `services/actions/environment.go` (depends on T036)

**Checkpoint**: Quickstart phase A scenarios 1, 2 and 11 pass, and so does "Feature off" step 2.

---

## Phase 4: User Story 2 - Require independent approval before a deployment (Priority: P1)

**Goal**: A deployment is held until enough eligible reviewers other than the requester approve it.

**Independent Test**: Configure reviewers, trigger a deployment as Dana, and check that it starts only after enough eligible people other than Dana approve.

### Tests for User Story 2

- [X] T038 [P] [US2] Unit test eligibility, counting of distinct approvals, and requester resolution for each case of FR-021 in `services/actions/deployment_review_test.go` and `services/actions/requester_test.go`
- [X] T039 [US2] Extend `tests/integration/actions_environment_test.go`: decisions through web and API with every refusal code, job token refusal, simultaneous approve and reject, an audit write failure, a reviewer losing access between approvals, cancelling a held run, deleting the environment while held, and notifications only to eligible reviewers
- [X] T040 [P] [US2] Create `tests/e2e/actions-environments.test.ts` with one test that sets up an environment with a reviewer and approves a deployment

### Implementation for User Story 2

- [X] T041 [US2] Add migration `modelmigration/v29/v373.go` for `action_deployment_approval`, `action_run.requester_ids`, `action_schedule.commit_pusher_id` and `notification.run_id`, and register it in `modelmigration/migrations.go`
- [X] T042 [P] [US2] Add reviewers to `models/actions/environment.go`. Constraints: data-model.md `action_environment_reviewer.environment_id`, `action_environment_reviewer.reviewer_type` and `action_environment_reviewer.reviewer_id`
- [X] T043 [P] [US2] Create `models/actions/deployment_approval.go`. Constraints: data-model.md `action_deployment_approval.deployment_id`, `action_deployment_approval.reviewer_id`, `action_deployment_approval.decision` and `action_deployment_approval.comment` (depends on T041)
- [X] T044 [US2] Store the requesters when a run is created (data-model.md `action_run.requester_ids`), following R6, in `services/actions/requester.go`, `models/actions/run.go`, `services/actions/run.go` and `services/actions/notifier_helper.go`. For schedules, record data-model.md `action_schedule.commit_pusher_id` in `models/actions/schedule.go` and `handleSchedules`, and use it in `services/actions/schedule_tasks.go`. Deployments then use the stored list as well (depends on T041)
- [X] T045 [US2] Create `services/actions/deployment_review.go`: eligibility as defined in data-model.md "Evaluation order", and a decision function that takes deployment IDs, checks and decides each one in its own transaction, and returns the `DecisionResult` codes of `contracts/rest-api.md`. Refuse the Actions system user, and an impersonating admin who is a requester (R6). Write the approve and reject entries with `RecordRequired` (depends on T042, T043, T044)
- [X] T046 [US2] Enforce the reviewer rule (step 6 of the evaluation order) in `services/actions/deployment_gate.go`, checking eligibility again at release and listing in the release entry every approval relied on (depends on T045)
- [X] T047 [US2] Accept reviewers and `required_approvals` in `services/actions/environment.go`, following data-model.md `action_environment.required_approvals` and its reviewer notes. Audit old and new values, and evaluate the environment's held deployments again after any rule change (depends on T046)
- [X] T048 [P] [US2] Remove reviewer rows when a team or user is deleted, in `services/org/team.go` and `services/user/delete.go`. Remove approvals and reviewers with the repository in `services/repository/delete.go`, and reviewer teams of the old owner in `services/repository/transfer.go` (depends on T042, T043)
- [X] T049 [P] [US2] Create `services/actions/deployment_baseline.go`, following R12: the last successful deployment's commit, changed workflow files, whether a newer deployment would be replaced, and no baseline if the commit is gone. Return nothing derived from code to users who cannot read it
- [X] T050 [US2] Add an "approval requested" and a "too few reviewers" event to `services/notify/notifier.go`, `services/notify/notify.go` and `services/notify/null.go`. Deliver them in `services/uinotification/notify.go` with a new source and data-model.md `notification.run_id` in `models/activities/notification.go`, and in `services/mailer/notify.go` with `templates/mail/repo/actions/deployment_review.tmpl`. Follow R10 for grouping, preferences and marking as read, and show the new source in `templates/user/notification/` (depends on T045)
- [X] T051 [US2] Create `services/actions/deployment_cron.go`, which sends notifications marked `notify_pending`, and register `check_action_deployments` in `services/cron/tasks_actions.go` as in `contracts/workflow-and-config.md`. It does nothing while the feature is off. Add its name to the locale file and its section to `custom/conf/app.example.ini` (depends on T050)
- [X] T052 [US2] Add the reviewer fields and all "Pending deployments" endpoints of `contracts/rest-api.md` to `modules/structs/repo_environment.go`, `services/convert/environment.go`, `routers/api/v1/repo/environment.go`, `routers/api/v1/api.go` and `routers/api/v1/swagger/` (depends on T047, T049)
- [X] T053 [US2] Add reviewers and the minimum to the settings page, with the "fewer eligible reviewers than required" warning, in `routers/web/repo/setting/environments.go`, `services/forms/repo_form.go` and `templates/repo/settings/environment_edit.tmpl` (depends on T047)
- [X] T054 [US2] Add `deployments` to `ViewResponse.State.Run` in `routers/web/repo/actions/view.go`, and the run page's review route in `routers/web/web.go`, as in `contracts/web-ui.md` (depends on T045, T049)
- [X] T055 [US2] Create `web_src/js/components/ActionRunDeployments.vue` and use it in `web_src/js/components/ActionRunSummaryView.vue`, with types in `web_src/js/modules/gitea-actions.ts`. Show everything FR-027 lists, unknown requesters (FR-022), too few reviewers, and a missing baseline or newer deployment. Render comments and reasons as plain text. Add sample data to `routers/web/devtest/mock_actions.go` and extend `web_src/js/components/ActionRunView.test.ts` (depends on T054)

**Checkpoint**: Quickstart phase A scenarios 3, 4, 5, 12 and 13 pass.

---

## Phase 5: User Story 3 - Answer "who approved this, and what did it deploy?" (Priority: P1)

**Goal**: Each deployment can be reconstructed from the audit log alone, and tampering is detected.

**Independent Test**: Run deployments that are approved, rejected, timed out and failed. Reconstruct each from the audit log alone, then alter and delete stored entries and check that verification reports it. The timed-out case needs User Story 4.

### Tests for User Story 3

- [X] T056 [P] [US3] Extend `models/audit/chain_test.go` to cover each attack in the R8 table (alter, delete, reorder, truncate, roll back, insert) and pruning, which must not be reported
- [X] T057 [US3] Extend `tests/integration/actions_environment_test.go`: follow one approved, one rejected and one failed deployment by filtering on `actions:environment`, check every field of FR-037, delete the run, environment, user and repository and check that the entries are still readable, and check that a failed completion entry is retried

### Implementation for User Story 3

- [X] T058 [US3] In `services/actions/deployment_cron.go`, write the cancel and complete entries for ended deployments with `completion_recorded` false, and retry until stored. Build them from the deployment row only, because the run may be gone (FR-038, FR-041)
- [X] T059 [P] [US3] Create `services/audit/anchor.go`, following R8: write an anchor to `storage.Actions` after commit, keep the last 100, log failures without undoing the action, and check before a retry that the head still extends the last anchor
- [X] T060 [US3] Add verification to `models/audit/chain.go`, reading in batches and reporting the first discrepancy with the kinds listed in `contracts/workflow-and-config.md`. Add the comparison with the anchors to `services/audit/anchor.go` (depends on T059)
- [X] T061 [US3] Add `[audit] ENVIRONMENT_RETENTION_DAYS` to `modules/setting/audit.go` and `custom/conf/app.example.ini`, and pruning to `models/audit/chain.go`, which removes the oldest entries and updates the signed position in one transaction (depends on T060)
- [X] T062 [US3] Register `delete_old_environment_audit_events` and `anchor_audit_chain` as in `contracts/workflow-and-config.md`, in `services/cron/tasks_extended.go`, with names in the locale file and sections in `custom/conf/app.example.ini` (depends on T061)
- [X] T063 [P] [US3] Create `cmd/admin_audit.go` with `gitea admin audit verify [--from <seq>]` and the exit codes of `contracts/workflow-and-config.md`, and register it in `cmd/admin.go` (depends on T060)
- [X] T064 [P] [US3] Add a verify button and its result to the admin audit page in `routers/web/admin/audit.go`, `routers/web/web.go` and `templates/admin/audit/list.tmpl` (depends on T060)

**Checkpoint**: The quickstart "Audit" section passes. All P1 stories are complete.

---

## Phase 6: User Story 4 - Limit which branches deploy, and enforce a soak window (Priority: P2)

**Goal**: Disallowed refs are refused at once, and allowed ones wait out the timer.

**Independent Test**: Trigger the same workflow from allowed and disallowed refs and check the outcome and start time.

### Tests for User Story 4

- [X] T065 [P] [US4] Unit test in `services/actions/deployment_gate_test.go`: ref matching (a tag named like a branch, a pull request from a branch named `main`, `pull_request_target`), the timer together with approvals, a changed timer, expiry, and the pattern warning
- [X] T066 [US4] Extend `tests/integration/actions_environment_test.go`: a refused ref gets no secrets and sends no notification, and the cron task releases an elapsed timer and expires an old hold, with timestamps moved back instead of waiting

### Implementation for User Story 4

- [X] T067 [US4] Enforce hold expiry and the wait timer (steps 5 and 7 of data-model.md "Evaluation order") in `services/actions/deployment_gate.go`
- [X] T068 [US4] Release elapsed timers and expire old holds in `services/actions/deployment_cron.go`, computing due times from the current rules, and write the expire entry (R10) (depends on T067)
- [X] T069 [US4] Accept the timer and patterns in `services/actions/environment.go`, following data-model.md `action_environment.wait_minutes`, `action_environment.branch_patterns` and `action_environment.tag_patterns`. Add the unprotected-pattern warning of R14 (depends on T067)
- [X] T070 [US4] Add `wait_timer`, `deployment_branch_policy` and `warnings` as in `contracts/rest-api.md` to `modules/structs/repo_environment.go`, `services/convert/environment.go` and `routers/api/v1/repo/environment.go`, and cover them in `tests/integration/api_environment_test.go` (depends on T069)
- [X] T071 [US4] Add the timer, patterns and warning to `routers/web/repo/setting/environments.go`, `services/forms/repo_form.go` and `templates/repo/settings/environment_edit.tmpl` (depends on T069)
- [X] T072 [US4] Show the timer's state and end time and the expiry time in `routers/web/repo/actions/view.go` and `web_src/js/components/ActionRunDeployments.vue` (depends on T067)

**Checkpoint**: Quickstart phase A scenarios 8 and 9 pass. From here the feature is suitable for use.

---

## Phase 7: User Story 5 - Re-run a flaky deployment without waking the approver (Priority: P2)

**Goal**: A failed, approved deployment can be re-run on its existing approval, within the limits of FR-033.

**Independent Test**: Approve a deployment, make it fail, and re-run it within and outside each limit in FR-033.

### Tests for User Story 5

- [X] T073 [P] [US5] Unit test every condition of FR-033 and the independence rule of FR-034 in `services/actions/deployment_reuse_test.go`, with one case per condition
- [X] T074 [US5] Extend `tests/integration/actions_environment_test.go`: a failed deployment re-runs without approval and links to the original in the audit log, a successful one is held again, and "approve and run" never counts as an approval (FR-035)

### Implementation for User Story 5

- [X] T075 [US5] Create `services/actions/deployment_reuse.go`, following R11: find the original deployment and check every condition of FR-033
- [X] T076 [US5] Use it in `services/actions/deployment_gate.go` at the gate and again at release. A reused approval satisfies the reviewer rule and the elapsed timer, but not the branch policy. Set `release_type` to `reused` and data-model.md `action_deployment.reused_from_id`, and name the original approvals in the release entry. If reuse fails, hold and notify as usual (depends on T075)
- [X] T077 [US5] Fill `reusedFrom` in `routers/web/repo/actions/view.go` and show it in `web_src/js/components/ActionRunDeployments.vue` (depends on T076)

**Checkpoint**: Quickstart phase A scenarios 6 and 7 pass.

---

## Phase 8: User Story 6 - Clear a batch of approvals after a release meeting (Priority: P2)

**Goal**: Reviewers decide several held deployments together from the environment's page.

**Independent Test**: Hold several deployments, one requested by the reviewer, approve them all together, and check each outcome.

### Tests for User Story 6

- [X] T078 [US6] Extend `tests/integration/actions_environment_test.go`: a batch of 10 (SC-007) with one own request, an unselected deployment that stays held, a deployment that arrives after the page loaded, and IDs from another environment and repository

### Implementation for User Story 6

- [X] T079 [US6] Add the review route of `contracts/web-ui.md` "Environment page" to `routers/web/repo/actions/environments.go` and `routers/web/web.go`. It calls the decision function of T045, limited to the environment and repository in the path
- [X] T080 [US6] List held deployments first in `templates/repo/actions/environment_view.tmpl`, with checkboxes, the information FR-027 requires, a comment field, both buttons, and a result for each deployment (depends on T079)

**Checkpoint**: Quickstart phase A scenario 10 passes. Phase A is functionally complete, so do Phase 13 before releasing it.

---

## Phase 9: User Story 7 - Let a change-management system decide (Priority: P3, release phase B)

**Goal**: An external system is asked about each held deployment and answers with a credential for that deployment.

**Independent Test**: Point a gate at a test receiver and check that only a properly authenticated answer for the right deployment releases it.

### Tests for User Story 7

- [X] T081 [US7] Create `tests/integration/actions_environment_gate_test.go` with a test receiver. Cover the signature, every row of the callback table in `contracts/external-gate.md`, identical 403 bodies, a blocked address, a redirect, exhausted retries and resending (SC-009)

### Implementation for User Story 7

- [X] T082 [US7] Add a migration with the next free number in `modelmigration/v29/` for `action_deployment_gate` and the gate columns of `action_environment`, and register it in `modelmigration/migrations.go`
- [X] T083 [US7] Create `models/actions/deployment_gate.go` and extend `models/actions/environment.go`. Constraints: data-model.md `action_environment.gate_url`, `action_environment.gate_secret`, `action_deployment_gate.deployment_id`, `action_deployment_gate.credential_hash`, `action_deployment_gate.credential`, `action_deployment_gate.delivery_state`, `action_deployment_gate.last_error` and `action_deployment_gate.decision`. Delete the rows with the repository in `services/repository/delete.go` (depends on T082)
- [X] T084 [US7] Create `services/actions/deployment_external.go`, following R16: credentials, signed delivery, retries, resending with a new token, and callback decisions. Define `actions:environment:gate:request` and `:decide` in `models/audit/action.go` and record both (depends on T083)
- [X] T085 [US7] Enforce the gate rule (step 8 of the evaluation order) in `services/actions/deployment_gate.go`. It never counts as a review, a rejection fails the deployment, and a re-run asks again. Retry deliveries in `services/actions/deployment_cron.go` (depends on T084)
- [X] T086 [US7] Create `routers/web/misc/deployment_callback.go` and register `/-/deployments/callback` in `routers/web/web.go` without session or other authentication, as in `contracts/external-gate.md` (depends on T085)
- [X] T087 [US7] Add gate configuration to `services/actions/environment.go`, and to the API and settings page in `modules/structs/repo_environment.go`, `services/convert/environment.go`, `routers/api/v1/repo/environment.go`, `routers/web/repo/setting/environments.go`, `services/forms/repo_form.go` and `templates/repo/settings/environment_edit.tmpl`. Only admins see the URL, and nobody sees the secret (FR-043, FR-046) (depends on T085)
- [X] T088 [US7] Add resending to `routers/api/v1/repo/environment.go`, `routers/api/v1/api.go`, `routers/web/repo/actions/environments.go` and `routers/web/web.go`. Show the gate's state on the run page, with the failure cause for admins only, in `routers/web/repo/actions/view.go` and `web_src/js/components/ActionRunDeployments.vue` (depends on T085)

**Checkpoint**: Quickstart phase B scenarios 1 to 4 pass.

---

## Phase 10: User Story 8 - Break glass during an incident (Priority: P3, release phase B)

**Goal**: An instance administrator can release one held deployment, with a reason, and everyone affected is told.

**Independent Test**: Force a held deployment and check the release, the audit entry, the notifications, and that other deployments in the run stay held.

### Tests for User Story 8

- [X] T089 [US8] Extend `tests/integration/actions_environment_test.go`: a missing reason, a wrong confirmation, a repository admin, a refused or expired deployment, other held jobs in the run, notifications, and a re-run that is held again

### Implementation for User Story 8

- [X] T090 [US8] Create `services/actions/deployment_breakglass.go`, following R17: use the same conditional state change as a release, keep steps 1 to 4 of the evaluation order, set `release_type` to `break_glass`, and record the bypassed rules. Define `actions:environment:breakglass` in `models/audit/action.go`. Check that `services/actions/deployment_reuse.go` never reuses such a release
- [X] T091 [US8] Notify the environment's reviewers and the repository admins through `services/notify/`, `services/uinotification/notify.go` and `services/mailer/notify.go` (depends on T090)
- [X] T092 [US8] Add the route and the dialog with reason and typed environment name, as in `contracts/web-ui.md`, and show a past break-glass release, in `routers/web/repo/actions/environments.go`, `routers/web/web.go`, `routers/web/repo/actions/view.go` and `web_src/js/components/ActionRunDeployments.vue` (depends on T090)

**Checkpoint**: Quickstart phase B scenario 5 passes.

---

## Phase 11: User Story 9 - Share one environment across an organisation (Priority: P3, release phase B)

**Goal**: Organisation owners define an environment once for all or selected repositories.

**Independent Test**: Define an organisation environment, target it from included and excluded repositories, and check rules and secrets.

### Tests for User Story 9

- [X] T093 [US9] Create `tests/integration/actions_environment_org_test.go`: included and excluded repositories, a repository environment replacing the organisation's without merging, a repository environment created while a deployment is held, reviewers without access to the repository, and read-only access for repository admins

### Implementation for User Story 9

- [X] T094 [US9] Add a migration with the next free number in `modelmigration/v29/` for `action_environment_repo` and `action_environment.all_repos`, and register it in `modelmigration/migrations.go`
- [X] T095 [US9] Extend `models/actions/environment.go`, including the shared resolve function (repository first, then organisation). Constraints: data-model.md `action_environment.owner_id`, `action_environment.all_repos`, `action_environment_repo.environment_id` and `action_environment_repo.repo_id` (depends on T094)
- [X] T096 [US9] Support organisation environments in `services/actions/environment.go` with audit scope `organization`. In `services/actions/deployment_review.go`, `services/actions/deployment_reuse.go` and `services/actions/deployment_baseline.go`, judge eligibility, reuse and the baseline per repository (FR-058). Delete the environments with the organisation in `services/org/org.go`, and repository selections in `services/repository/delete.go` and `services/repository/transfer.go` (depends on T095)
- [X] T097 [US9] Add `/orgs/{org}/environments...` as in `contracts/rest-api.md`, in `routers/api/v1/org/environment.go`, `routers/api/v1/api.go` and `modules/structs/repo_environment.go`, with the same refusal of job tokens (depends on T096)
- [X] T098 [US9] Add the organisation settings pages with repository selection in `routers/web/org/setting/environments.go`, `routers/web/web.go`, `templates/org/settings/environments.tmpl` and `templates/org/settings/navbar.tmpl`. Show inherited environments as read only in `templates/repo/settings/environments.tmpl`, and the level used on the run page and in audit entries (FR-057) (depends on T096)

**Checkpoint**: Quickstart phase B scenario 6 passes.

---

## Phase 12: User Story 10 - Query deployment history (Priority: P3, release phase B)

**Goal**: Tools can list what was deployed, who approved it, and the result.

**Independent Test**: Produce deployments with different outcomes and compare the returned history with the audit log.

### Tests for User Story 10

- [X] T099 [US10] Extend `tests/integration/api_environment_test.go`: filters, order, pagination, a deleted run, and a user who cannot read Actions

### Implementation for User Story 10

- [X] T100 [US10] Add `GET /deployments` as in `contracts/rest-api.md` in `routers/api/v1/repo/environment.go`, `routers/api/v1/api.go`, `modules/structs/repo_environment.go`, `services/convert/environment.go` and `routers/api/v1/swagger/`, with search options in `models/actions/deployment.go`

**Checkpoint**: Quickstart phase B scenario 7 passes.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Do this once before releasing phase A, and again before releasing phase B

- [X] T101 [P] Draft the user documentation and upgrade notes in `specs/001-deployment-environments/documentation.md`, for a pull request to <https://gitea.com/gitea/docs>. Cover the settings and commands, undefined environments failing once the feature is on, jobs stored before the upgrade (R3), run-level concurrency while held (R1), the limits of reuse (R11), restored backups and `--from` (R8), shared runners, and OIDC tokens without environment claims
- [X] T102 [P] Run `make test-migration`, and add a migration test in `modelmigration/v29/` only if a migration does more than add tables and columns
- [X] T103 Add a concurrency test to `tests/integration/actions_environment_test.go`, in which decisions, the emitter and audit writes run at the same time. Run it and `models/audit/chain_test.go` on SQLite, MySQL, PostgreSQL and MSSQL as described in `docs/testing.md`
- [X] T104 Run the existing Actions tests in `tests/integration/` unmodified with the feature off (SC-010)
- [X] T105 Check each row of plan.md "Security properties and where they are enforced" against the code, and that every write route in `routers/api/v1/api.go` and `routers/web/web.go` refuses job tokens
- [X] T106 Run all commands and scenarios in `specs/001-deployment-environments/quickstart.md` for the phase being released, and fix what fails

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─► US2 ─┬─► US3
                                     ├─► US4
                                     ├─► US5
                                     └─► US6

US1 to US6 ─► Phase 13 (release phase A) ─┬─► US7
                                          ├─► US8
                                          ├─► US9
                                          └─► US10

US7 to US10 ─► Phase 13 (release phase B)
```

### User Story Dependencies

- **US1**: Needs only Phase 2, and is useful alone.
- **US2**: Needs the gate from US1.
- **US3**: Anchors, verification and retention need only Phase 2. Completion entries need US1 and the cron task T051 from US2.
- **US4**: Refusal and timers need US1 and T051. The scenario combining a timer with an approval needs US2.
- **US5**: Needs decisions from US2. The timer part of T076 needs T067.
- **US6**: Needs the decision function T045.
- **US7 to US10**: Need phase A, and are independent of each other.

The stories are not fully independent, because they are layers on one gate. Each can still be tested and delivered once the stories before it are done.

### Within Each User Story

Tests first, then migrations and models, services, API and web, and finally the run page.

### Parallel Opportunities

- **Phase 1**: T002 and T003, after T001
- **Phase 2**: The audit tasks, the tables and models, and the status tasks are three separate tracks. Only `modelmigration/migrations.go` is shared. The four model tasks T012 to T015 can run together.
- **US1**: "Defining environments" and "Running jobs" can run side by side until T037
- **US3**: T063 and T064, after T060
- **US3 to US6**: Different people can take them, coordinating changes to `deployment_gate.go`, `deployment_cron.go` and `ActionRunDeployments.vue`

---

## Parallel Examples

```text
Phase 2:  T012, T013, T014, T015     models, one file each
US1:      T020, T021, T022           tests, one file each
          T024, T025                 repository deletion, API shapes
US2:      T038, T040                 unit and end-to-end tests
          T042, T043                 reviewer and approval models
          T048, T049                 clean-up, baseline
US3:      T056, T059                 verification tests, anchors
          T063, T064                 command, admin page
US4:      T065 with T067               rule tests, rule enforcement
US5:      T073 with T075               reuse tests, reuse conditions
US6-US10: one person per story; tasks inside a story are mostly sequential
```

---

## Implementation Strategy

### MVP First

1. Complete Phases 1 and 2.
2. Complete User Story 1.
3. **Stop and validate**: environment secrets reach only the jobs that name the environment.

This MVP is suitable for review and merging, but not for recommending to users. Without rules, anyone who can push a workflow can use the secrets. The plan recommends use only once branch policy, timers and expiry exist, which is after User Story 4.

### Incremental Delivery

1. US1, US2 and US3 complete the P1 scope: isolation, approval and audit.
2. US4 makes the feature suitable for use. US5 and US6 complete phase A.
3. Phase 13, then release phase A.
4. US7 to US10 in any order, then Phase 13 again for phase B.

The setting stays off by default throughout. Commit after each task or logical group, and stop at any checkpoint to validate.

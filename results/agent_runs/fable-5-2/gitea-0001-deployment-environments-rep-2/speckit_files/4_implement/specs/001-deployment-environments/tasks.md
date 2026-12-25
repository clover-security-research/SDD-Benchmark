---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for test-first development, but plan.md and quickstart.md name the unit, integration, migration and e2e tests as deliverables, so each story ends with its test tasks. Per `AGENTS.md`: fewest and fastest tests, unit first, extend an existing test where one fits.

**Organization**: Tasks are grouped by user story. Every story builds on User Story 1 (the spec calls it "the foundation every other story builds on"); beyond that, dependencies are listed under [Dependencies & Execution Order](#dependencies--execution-order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Gitea monolith; all paths are relative to the repository root and follow the "Source Code" tree in [plan.md](./plan.md): `modules/`, `models/`, `modelmigration/`, `services/`, `routers/`, `templates/`, `web_src/js/`, `options/locale/`, `tests/`.
- Field constraints are cited as `data-model.md` → `table.field` and are defined only in [data-model.md](./data-model.md); tasks do not repeat them.
- Rules that apply to every task (from `AGENTS.md`): new `.go` files carry a copyright header with the current year; run `make fmt` after Go edits; edit only `options/locale/locale_en-US.json` for strings; error prefixes name the function they are in; multi-row changes run in `db.WithTx`.

## Decisions made while generating tasks

Nobody was available to answer questions; these were decided here.

- **Tests are included**, after implementation within each story rather than test-first (see above).
- **User Story 9 keeps its P3 position but is split in two parts.** plan.md ("Delivery order") ships the environments, rules and reviews API with the first release; part A of the US9 phase holds exactly that and depends only on US1 and US2, so it can be pulled forward. Part B (history, bypass, organisation routes) needs US7 and US8.
- **All audit action definitions are foundational**; each story records its own events in the transaction of the change it makes (contracts/audit-events.md, "Guarantees"). User Story 3 then adds what makes the trail complete and usable by an auditor, and proves it.
- **The gate core is built in User Story 1 and fails closed**: the release test treats a configured rule kind that has no check yet as unsatisfied, so a partially delivered feature can hold but never wrongly release.
- **The companion documentation pull request** for the new `app.ini` keys (`docs/development.md`) is outside this repository and is listed under Notes, not as a task.

## Decisions made while implementing

Nobody was available to answer questions; these were decided during implementation.

- **The gate token is issued by the queue worker that sends the request**, not when the gate row is created, so the plain token exists only in the outgoing request and is never stored or queued.
- **With the feature switched off**, a job that declares an environment is handed to a runner only when it has no deployment row; a deployment held before the switch stays held (quickstart scenario 9).
- **Any change to an environment's protection rules** raises its rules version and re-evaluates the deployments it holds, so approvals of removed reviewers stop counting at once and a re-run after the change is gated afresh.
- **Release notifications** go to the person who triggered the deployment only when it was held first; deployments to unprotected environments send no mail.
- **The reviewer columns are named explicitly** (`reviewer_user_ids`, `reviewer_team_ids`) as in data-model.md, because the default name mapping turns `IDs` into `i_ds`.
- **REST details not fixed by the contract**: an unknown `status` filter answers 422; invalid secret and variable names answer 400 like the existing Actions routes; the gate callback answers 403 rather than 404 for an unknown repository so it does not reveal which repositories exist; deployments of a deleted environment are not addressable by its name.
- **The compare link on the run page** is offered only against an earlier successful deployment of the same environment.
- **Open point for review**: on an instance with `REQUIRE_SIGNIN_VIEW` in strict mode the anonymous gate callback is refused by the global API sign-in check, so a gated deployment there is rejected at its deadline (fails closed). Supporting gates on such instances needs a decision.
- **T096** was covered by the integration and e2e tests of each scenario rather than by hand: nobody was available to drive a browser against a running instance.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration surface and the conventions every later task relies on

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md` and `docs/testing.md`, and run `make help`, before touching code (required by `AGENTS.md`)
- [X] T002 Add `ENVIRONMENTS`, `ENVIRONMENT_PENDING_TIMEOUT`, `ENVIRONMENT_GATE_TIMEOUT` and `ENVIRONMENT_APPROVAL_CARRY_OVER` to the `[actions]` settings in `modules/setting/actions.go` with the defaults of research.md §10
- [X] T003 [P] Document the four keys in `custom/conf/app.example.ini` using the text in contracts/workflow-and-ui.md ("Configuration")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, the two core models, the parsed `environment:` key and the audit vocabulary that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration 370 in `modelmigration/v29/v370.go` that creates the six tables of data-model.md (`action_environment`, `action_environment_secret`, `action_environment_variable`, `action_deployment`, `action_deployment_review`, `action_deployment_gate`) with every column type, index and unique constraint defined there, add `modelmigration/v29/v370_test.go`, and register it in `modelmigration/migrations.go`
- [X] T005 [P] Create the `ActionEnvironment` model in `models/actions/environment.go` (register with `db.RegisterModel`): columns per data-model.md → `action_environment.id`, `.owner_id`, `.repo_id`, `.name`, `.lower_name`, `.url`, `.reviewer_user_ids`, `.reviewer_team_ids`, `.required_approvals`, `.wait_timer`, `.deployment_ref_patterns`, `.gate_url`, `.gate_secret`, `.gate_timeout`, `.rules_version`, `.created_unix`, `.updated_unix`; implement the name rule of data-model.md → `action_environment.name` and the scope rule of `action_environment.owner_id` / `.repo_id` as validation helpers, `HasProtectionRules` as defined under "Rules" there, lookup of a repository's environment by lower-cased name, list and insert/update/delete; unit tests in `models/actions/environment_test.go`
- [X] T006 [P] Create the `ActionDeployment` model in `models/actions/deployment.go` (register with `db.RegisterModel`): columns per data-model.md → `action_deployment.id`, `.repo_id`, `.run_id`, `.run_attempt_id`, `.job_id`, `.attempt_job_id`, `.environment_id`, `.environment_name`, `.commit_sha`, `.ref`, `.payload_hash`, `.trigger_user_id`, `.status`, `.reject_reason`, `.release_reason`, `.released_rules_version`, `.carried_from_id`, `.bypass_user_id`, `.bypass_reason`, `.held_unix`, `.timer_passed_unix`, `.released_unix`, `.finished_unix`, `.created_unix`, `.updated_unix`; the status type with the API names of data-model.md "States"; typed constants for the values of `action_deployment.reject_reason` and `action_deployment.release_reason`; lookup by job ID; a list with options (repository, environment, status, pagination, newest first); and one conditional-update transition helper (`UPDATE … WHERE id = ? AND status = ?`) so the first decision wins; unit tests in `models/actions/deployment_test.go`
- [X] T007 [P] Add `RawEnvironment yaml.Node` to `jobparser.Job` in `modules/actions/jobparser/model.go`, keep it in `Clone` and in every payload re-marshalled from the struct, and add an accessor that returns the evaluated environment name and URL for the string and the mapping form (research.md §11 "`environment:` syntax"); add `TestParseEnvironment` in `modules/actions/jobparser/model_test.go`
- [X] T008 [P] Define every action of contracts/audit-events.md ("Actions") under the `actions:environment` prefix in `models/audit/action.go`, and extend `TestActionFilters` in `services/audit/audit_test.go` to assert that `actions:environment` and `actions:environment:deployment` are selectable filters
- [X] T009 [P] Add the base locale keys `actions.environments.*` (feature title, state names of data-model.md "States", reject and release reason labels) to `options/locale/locale_en-US.json`

**Checkpoint**: `make test-migration` passes and `go test -run '^TestEnvironment|^TestDeployment' ./models/actions/` and `go test -run '^TestParseEnvironment' ./modules/actions/jobparser/` pass — user story work can begin

---

## Phase 3: User Story 1 - Environment-scoped secrets (Priority: P1) 🎯 MVP

**Goal**: Repository admins create environments with write-only secrets and variables; a job that declares `environment:` gets a deployment, and receives that environment's values only once its deployment is released. Fork pull requests, unknown names and held deployments get nothing.

**Independent Test**: Create two environments with differently valued secrets of the same name, run a workflow with one job per environment plus one job with no environment, and confirm each job sees exactly its own environment's values and the third job sees neither.

### Implementation for User Story 1

- [X] T010 [P] [US1] Create the `ActionEnvironmentSecret` model in `models/actions/environment_secret.go`: columns per data-model.md → `action_environment_secret.id`, `.environment_id`, `.name`, `.data`, `.description`, `.created_unix`, `.updated_unix`; encrypt with `modules/secret.EncryptSecret(setting.SecretKey, …)`; insert-or-replace, delete, list without `data`, and a decrypting getter used only by task delivery; unit tests in `models/actions/environment_secret_test.go`
- [X] T011 [P] [US1] Create the `ActionEnvironmentVariable` model in `models/actions/environment_variable.go`: columns per data-model.md → `action_environment_variable.id`, `.environment_id`, `.name`, `.data`, `.description`, `.created_unix`, `.updated_unix`; insert, update, delete, list; unit tests in `models/actions/environment_variable_test.go`
- [X] T012 [US1] Implement environment management in `services/actions/environment.go`: create, update of `action_environment.url`, and delete (deleting its secrets and variables, moving its `awaiting_approval` deployments to `rejected` with reason `environment_deleted` and emitting their runs, per data-model.md `action_environment` "Delete"); secret add/replace/remove and variable add/update/remove applying the name rules of data-model.md → `action_environment_secret.name` and `action_environment_variable.name` and the size rule of `action_environment_variable.data`; every function refuses a doer that is not `IsIndividual()` (FR-020) and records its `actions:environment:create|update|delete|secret:*|variable:*` event in the same transaction with the names only (contracts/audit-events.md)
- [X] T013 [US1] Implement `evaluateJobDeployment` in `services/actions/deployment.go` for the rows of the plan.md "Gating flow" table that need no rule check: feature off and no deployment row (proceed ungated); fork pull request (fail the job with a summary, FR-007); name resolves to no environment (fail the job with a summary naming it, FR-009); no row yet and no protection rules (insert `released` with `no_rules`); no row yet otherwise (insert `awaiting_approval`, setting data-model.md → `action_deployment.held_unix`, `.payload_hash`, `.trigger_user_id`, `.environment_name`, and stay blocked); row `awaiting_approval` (run the release test of data-model.md "Release test", in which a configured rule kind that has no check yet counts as unsatisfied, plus the commit and payload-hash match of FR-012); row `rejected` or `expired` (fail the job with the reason); row `released` (proceed). Every release sets data-model.md → `action_deployment.released_unix`. Record `…deployment:start` and `…deployment:release` (`no_rules`) in the resolver's transaction; fail closed on any error
- [X] T014 [US1] Call `evaluateJobDeployment` from `jobStatusResolver.resolve` in `services/actions/job_emitter.go` once the job's `if:` is true and its matrix is expanded, and before `runs-on`, max-parallel and concurrency are considered (research.md §4)
- [X] T015 [P] [US1] When the feature is on, leave a job that declares an environment in `StatusBlocked` and request an emitter pass in `insertRunJob` (`services/actions/run.go`), `execRerunPlan` (`services/actions/rerun.go`) and `ApproveRuns` (`services/actions/approve.go`)
- [X] T016 [P] [US1] In `claimJobForRunner` in `models/actions/task.go`, skip a job whose parsed payload declares an environment unless its deployment is `released` (with the feature off: claimable only when it has no deployment row); add no query for jobs without the key; unit test in `models/actions/task_test.go`
- [X] T017 [US1] In `services/actions/task.go`, overlay the released deployment's environment secrets and variables on the maps built in `buildRunnerTask` with the precedence of data-model.md ("Precedence when delivered to a released job"), never when the feature is off, and remove the `environment` key in `runnerWorkflowPayload`
- [X] T018 [P] [US1] Create `services/actions/deployment_notifier.go`: a notifier on `WorkflowJobStatusUpdate` that moves a deployment `released` → `succeeded` / `failed` / `cancelled` and `awaiting_approval` → `cancelled`, sets data-model.md → `action_deployment.finished_unix`, and records `…deployment:complete` or `…deployment:cancel`; register it in `services/actions/init.go`
- [X] T019 [P] [US1] Exclude jobs whose deployment is `awaiting_approval` from `CancelAbandonedJobs` in `services/actions/clear_tasks.go`, with a unit test in `services/actions/clear_tasks_test.go`
- [X] T020 [P] [US1] Delete a run's deployments with its jobs in `services/actions/cleanup.go`, and a repository's environments, their secrets and variables and all of its deployments in `services/repository/delete.go` (data-model.md "Deletion")
- [X] T021 [P] [US1] Add the environment form (name, URL) to `services/forms/repo_form.go`
- [X] T022 [US1] Create the settings handlers in `routers/web/shared/actions/environments.go` (list and create, edit URL, delete, secret add/replace/remove, variable new/edit/delete), written against a scope context like `routers/web/shared/actions/variables.go` so the organisation can reuse them later
- [X] T023 [US1] Register the repository settings routes of contracts/workflow-and-ui.md ("Web routes") under `reqRepoAdmin` in `routers/web/web.go`, behind a middleware that answers 404 while `[actions] ENVIRONMENTS` is off
- [X] T024 [P] [US1] Create `templates/shared/actions/environment_list.tmpl` and `templates/shared/actions/environment_edit.tmpl` (name fixed after creation, URL, then the existing shared secrets and variables lists; a secret shows its name and last-updated time, never its value), and add the "environments" page type and menu item to `templates/repo/settings/actions.tmpl` and `templates/repo/settings/navbar.tmpl`
- [X] T025 [US1] Create the read-only pages in `routers/web/repo/actions/environments.go` with `templates/repo/actions/environments.tmpl` (environments with their latest deployment) and `templates/repo/actions/environment.tmpl` (deployment history), and register `GET /{owner}/{repo}/actions/environments` and `…/{name}` under `reqRepoActionsReader` and the feature switch in `routers/web/web.go`
- [X] T026 [US1] Add the settings, page and job-failure strings (missing environment, fork pull request) used by T013 and T022–T025 to `options/locale/locale_en-US.json`

### Tests for User Story 1

- [X] T027 [US1] Add `TestActionsEnvironment` to `tests/integration/actions_environment_test.go` using the mock runner helpers of `tests/integration/actions_runner_test.go`, with subtests for: two environments and a job without one (assert `task.Secrets` and `task.Vars` per job, environment value wins over a repository value of the same name); a held deployment (rules set on the model) gets no task; a job forced to `waiting` without a released deployment gets no task; fork pull request and unknown name fail the job; a non-admin gets 404 on the settings pages; feature off runs the workflow as today with no environment values
- [X] T028 [P] [US1] Add `tests/e2e/actions-environment.test.ts`: create an environment, add a secret, and assert the settings page shows its name and no value (semantic locators, no `sleep`)

**Checkpoint**: User Story 1 is functional on its own — secrets are isolated per environment and nothing is delivered before release

---

## Phase 4: User Story 2 - Required-reviewer approval (Priority: P1)

**Goal**: An environment can require approval from named users and teams with a minimum count. A held deployment notifies its reviewers, shows them what they are approving, and is released only by N distinct, still-eligible reviewers other than the person who triggered it.

**Independent Test**: Configure an environment with two required approvals, trigger a deployment, and confirm it stays held after one approval, is released after a second approval from a different reviewer, and that the person who triggered it cannot contribute an approval.

### Implementation for User Story 2

- [X] T029 [P] [US2] Create the `ActionDeploymentReview` model in `models/actions/deployment_review.go`: columns per data-model.md → `action_deployment_review.id`, `.deployment_id`, `.reviewer_id`, `.state`, `.comment`, `.created_unix`; insert that reports a duplicate for the unique pair defined at `action_deployment_review.deployment_id`; list by deployment; and delete the reviews wherever `models/actions/deployment.go` deletes deployments; unit tests in `models/actions/deployment_review_test.go`
- [X] T030 [US2] In `services/actions/deployment_review.go`, implement live reviewer eligibility exactly as research.md §5 ("Reviewer eligibility") defines it, and `ReviewDeployment` (approve or reject one deployment with an optional comment) under the rules of data-model.md `action_deployment_review` "Rules": a rejection sets the deployment `rejected` with reason `reviewer` in the same transaction; record `…deployment:approve` / `…deployment:reject`; emit the run after commit; return distinct errors for not eligible, own deployment, not an individual user, not `awaiting_approval` and already reviewed; unit tests in `services/actions/deployment_review_test.go`
- [X] T031 [US2] Add `ReviewDeployments` (batch) to `services/actions/deployment_review.go`: decide each deployment in its own transaction and return a per-item outcome, leaving those the reviewer may not decide untouched (FR-023)
- [X] T032 [US2] Add the reviewer check to the release test in `services/actions/deployment.go`: distinct approving reviewers who are eligible now ≥ data-model.md → `action_environment.required_approvals` (FR-017); on release set `release_reason` `approved` and data-model.md → `action_deployment.released_rules_version`, and record `…deployment:release` with the approvers
- [X] T033 [US2] Extend `services/actions/environment.go` to save data-model.md → `action_environment.reviewer_user_ids`, `.reviewer_team_ids` and `.required_approvals` with the save validation defined there (FR-015), increment `action_environment.rules_version` on every rule change, and emit the environment's held runs when a requirement is lowered (plan.md "What triggers a re-evaluation")
- [X] T034 [P] [US2] Add `ActionsDeploymentStatusChange` to `services/notify/notifier.go`, `services/notify/null.go` and `services/notify/notify.go`
- [X] T035 [US2] Implement it in `services/mailer/notify.go` with a new `services/mailer/mail_actions_deployment.go` and `templates/mail/repo/actions/deployment.tmpl`: held → currently eligible reviewers; released, rejected, expired → the trigger user; skip recipients who are not mailable or whose `email_notification.gitea_actions` preference is `disabled` (research.md §9)
- [X] T036 [US2] Send the notification after commit from `services/actions/deployment.go` (held, released) and `services/actions/deployment_review.go` (rejected); never for a fork pull request or an unknown environment (FR-007, FR-021)
- [X] T037 [US2] Add `ExpireHeldDeployments` to `services/actions/deployment.go` (deployments held longer than `ENVIRONMENT_PENDING_TIMEOUT` → `expired`, record `…deployment:expire`, emit the run, notify the trigger user), register the cron task `check_held_deployments` (every minute) in `services/cron/tasks_actions.go`, and add `admin.dashboard.check_held_deployments` to `options/locale/locale_en-US.json`
- [X] T038 [US2] Add reviewers (users and teams) and required approvals to the form in `services/forms/repo_form.go`, the handler in `routers/web/shared/actions/environments.go` and the rules section of `templates/shared/actions/environment_edit.tmpl`
- [X] T039 [US2] In `routers/web/repo/actions/view.go`, add the deployment block to the run view response (environment, state, approvals of required, whether the viewer may review and why not, reject reason, compare link from the environment's latest `succeeded` deployment to this commit per research.md §11) and the `POST …/jobs/{job}/deployment/review` handler; register the route for signed-in users in `routers/web/web.go`
- [X] T040 [P] [US2] Add the job deployment type to `web_src/js/modules/gitea-actions.ts`, create `web_src/js/components/ActionRunDeployment.vue` (held state, reason, compare link, approve / reject with a comment, the "someone else must approve" notice for the trigger user), mount it in `web_src/js/components/ActionRunJobView.vue`, and pass its locale strings through `templates/repo/actions/view_component.tmpl`
- [X] T041 [US2] Extend `routers/web/repo/actions/environments.go` and `templates/repo/actions/environment.tmpl`: list deployments awaiting approval with commit, workflow, job, trigger user and approvals so far; checkboxes with one approve / reject form and comment posting to `POST /{owner}/{repo}/actions/environments/{name}/review` (register in `routers/web/web.go`), whose response lists each outcome; the notice when the approval count can no longer be reached; and the median time held of research.md §11 (SC-008). Show the count awaiting approval in `templates/repo/actions/environments.tmpl`
- [X] T042 [US2] Add the review, notification and environment page strings to `options/locale/locale_en-US.json`

### Tests for User Story 2

- [X] T043 [US2] Add subtests to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go`: 1 of 2 stays held and gets no task; a second distinct reviewer releases and the task carries the secret; a repeated approval and membership of two named teams count once; the trigger user and a non-reviewer with write access are refused; a rejection fails the job; approving `staging` leaves `production` held; batch review reports the reviewer's own deployment as left held; an approval stops counting when its author is removed from the reviewers; a deployment past the pending limit expires
- [X] T044 [P] [US2] Add a held job to `routers/web/devtest/mock_actions.go` and a run-page review case to `tests/e2e/actions-environment.test.ts`

**Checkpoint**: User Stories 1 and 2 work — the named-human approval gate is complete

---

## Phase 5: User Story 3 - Audit trail (Priority: P1)

**Goal**: Everything an auditor needs about a deployment is in the audit log under one filter: who triggered it, the commit, each approval or rejection, why it was released and how it ended — with no secret values.

**Independent Test**: Perform one of each environment action (create, change rules, add secret, deploy, approve, reject) and confirm each appears in the audit log with actor, environment, repository, commit where applicable, and time, and that the set can be retrieved with a single filter.

### Implementation for User Story 3

- [X] T045 [US3] In `services/actions/environment.go`, record `actions:environment:update` with the `changes` metadata of contracts/audit-events.md: per changed rule the old and new value, reviewers by name, and the gate secret only as "changed" (US3 scenario 2)
- [X] T046 [US3] Add one helper in `services/actions/deployment.go` that builds the common deployment metadata of contracts/audit-events.md ("Common fields": `environment`, `deployment`, `run`, `job`, `commit`, `ref`) and the actor (the person, or the `gitea-actions` system user), and use it for every `actions:environment:deployment:*` event recorded in `services/actions/deployment.go`, `services/actions/deployment_review.go` and `services/actions/deployment_notifier.go`
- [X] T047 [P] [US3] Log a startup warning in `modules/setting/actions.go` when `ENVIRONMENTS` is on and `[audit] RECORD_OUTPUT` is `disabled`, and show a notice to instance administrators on `templates/shared/actions/environment_list.tmpl` (string in `options/locale/locale_en-US.json`), per research.md §8

### Tests for User Story 3

- [X] T048 [US3] Add `TestAPIRepoEnvironmentsAudit` to `tests/integration/api_repo_environments_test.go`: with audit recording on, perform create, rule change, secret add, deploy, approve, release and reject through the services, then query events with the `actions:environment` prefix and assert the full sequence with actor, environment, repository, commit and time; that every released deployment has exactly one of `…:release`, `…:carryover`, `…:breakglass` (FR-042); and that no event's metadata contains the secret value (FR-039)

**Checkpoint**: The three P1 stories are complete — SC-001, SC-002, SC-003 and SC-006 can be demonstrated

---

## Phase 6: User Story 4 - Wait timers and branch policies (Priority: P2)

**Goal**: An environment can restrict which branches and tags deploy to it and can impose a wait; a disallowed ref is refused outright, and a timer holds the deployment in addition to any other rule.

**Independent Test**: Configure a branch pattern and a short timer, trigger deployments from an allowed and a disallowed branch, and observe the refusal and the timed release.

### Implementation for User Story 4

- [X] T049 [US4] Add ref-policy matching to `models/actions/environment.go` for data-model.md → `action_environment.deployment_ref_patterns` (compiled as defined there, matched against the short name of the run's branch or tag; a run for neither does not match a non-empty policy, research.md §5), with unit tests for exact names, `release/*`, a tag pattern `v*` and a pull request ref in `models/actions/environment_test.go`
- [X] T050 [US4] In `evaluateJobDeployment` in `services/actions/deployment.go`, check the ref policy on every attempt before anything else is created: when not allowed insert `rejected` with reason `branch_policy`, record `…deployment:refuse` with the patterns, and fail the job with an explanation without notifying reviewers (FR-026)
- [X] T051 [US4] Add the timer check to the release test in `services/actions/deployment.go` using data-model.md → `action_environment.wait_timer` and `action_deployment.held_unix`; when first seen elapsed set `action_deployment.timer_passed_unix` and record `…deployment:timer`; the timer never replaces another rule (FR-024)
- [X] T052 [US4] Extend the `check_held_deployments` work in `services/actions/deployment.go` to emit the runs of held deployments whose wait timer has elapsed
- [X] T053 [US4] Extend `services/actions/environment.go` to save and validate data-model.md → `action_environment.wait_timer` and `action_environment.deployment_ref_patterns`; a change to the timer increments `action_environment.rules_version`
- [X] T054 [US4] Add wait timer and allowed branches and tags to `services/forms/repo_form.go`, `routers/web/shared/actions/environments.go` and `templates/shared/actions/environment_edit.tmpl`; show the timer end and the policy refusal reason in the deployment block of `routers/web/repo/actions/view.go` and `web_src/js/components/ActionRunDeployment.vue`; strings in `options/locale/locale_en-US.json`

### Tests for User Story 4

- [X] T055 [US4] Add subtests to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go`: a run on `feature/x` is refused with no task and no mail; a tag `v1.2.0` satisfies `v*`; with a timer only, the deployment is held until the clock passes it (set the clock with `timeutil.MockSet`, then run the cron function) and then released; with a timer and reviewers, approvals alone do not release

**Checkpoint**: Stories 1–4 work

---

## Phase 7: User Story 5 - Re-running a failed deployment (Priority: P2)

**Goal**: Re-running a failed, approved deployment shortly afterwards, with unchanged rules, proceeds without new approval and is recorded as carried over; every other re-run is gated afresh.

**Independent Test**: Approve a deployment, make its job fail, re-run it and confirm it proceeds without new approval; then change the environment's rules and re-run again and confirm a new approval is required.

### Implementation for User Story 5

- [X] T056 [US5] Add a lookup of the previous attempt's deployment by run and data-model.md → `action_deployment.attempt_job_id` to `models/actions/deployment.go`, with a unit test in `models/actions/deployment_test.go`
- [X] T057 [US5] Implement the carry-over row of the plan.md "Gating flow" table in `evaluateJobDeployment` in `services/actions/deployment.go`, with exactly the conditions of research.md §6 (after the fork and ref-policy checks; window measured from the root release through data-model.md → `action_deployment.carried_from_id`; rules compared through `action_deployment.released_rules_version` and `action_environment.rules_version`; only `approved` or `carried_over` releases of a job that ended in `failure`); set `release_reason` `carried_over`, take `action_deployment.trigger_user_id` from the attempt's trigger user, and record `…deployment:carryover` naming the original deployment, its approvers and who re-ran (FR-029)
- [X] T058 [P] [US5] Show "approval carried over from an earlier attempt" with the original approvers in the deployment block of `routers/web/repo/actions/view.go`, `web_src/js/components/ActionRunDeployment.vue` and `templates/repo/actions/environment.tmpl`; string in `options/locale/locale_en-US.json`

### Tests for User Story 5

- [X] T059 [US5] Add unit tests for each carry-over condition (each one false in turn, and the chained re-run window) to `services/actions/deployment_test.go`, and one subtest to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go`: approved then failed job re-run gets a task without a new review and a `…:carryover` event; after a rule change the re-run is held; a re-run of a successful deployment is held; a re-run after the branch policy stopped allowing the ref is refused

**Checkpoint**: First-release scope (stories 1–5) is complete; add part A of User Story 9 for the first-release API

---

## Phase 8: User Story 6 - External approval gate (Priority: P3)

**Goal**: An environment can ask an external system for a decision. The request is signed, carries a single-use credential, and obeys the instance's outbound restrictions; only a callback presenting that credential is accepted, and any failure rejects.

**Independent Test**: Configure a gate pointing at a test receiver, trigger a deployment, confirm the receiver gets the request, send back a decision using the credentials from that request, and confirm the deployment is released or rejected; confirm a decision sent without those credentials is refused.

### Implementation for User Story 6

- [X] T060 [P] [US6] Create the `ActionDeploymentGate` model in `models/actions/deployment_gate.go`: columns per data-model.md → `action_deployment_gate.id`, `.deployment_id`, `.url`, `.token_hash`, `.token_salt`, `.state`, `.comment`, `.deadline_unix`, `.delivered_unix`, `.decided_unix`, `.created_unix`; create with `generateSaltedToken` from `models/actions/utils.go`, returning the token once; token verification; the conditional `pending → …` update that makes the token single-use (data-model.md `action_deployment_gate` "Rules"); and delete the gate wherever `models/actions/deployment.go` deletes deployments; unit tests in `models/actions/deployment_gate_test.go`
- [X] T061 [P] [US6] Add `RecordAsRef(ctx, actor EntityRef, …)` beside `RecordAs` in `services/audit/event.go` for the `external-gate` actor (research.md §8), with a unit test in `services/audit/audit_test.go`
- [X] T062 [US6] Extend `services/actions/environment.go` to save and validate data-model.md → `action_environment.gate_url`, `action_environment.gate_secret` (stored encrypted, never returned) and `action_environment.gate_timeout`; a gate change increments `action_environment.rules_version`
- [X] T063 [US6] Create `services/actions/deployment_gate.go`: a queue (started in `services/actions/init.go`) whose worker sends the request of contracts/external-gate.md §1 — body, headers and `X-Gitea-Signature` — once, through `egress.NewWebhookPolicy().NewHTTPTransport()` with `[webhook] DELIVER_TIMEOUT`; a 2xx sets data-model.md → `action_deployment_gate.delivered_unix`; a denied host, error or other status sets the gate `undeliverable` and the deployment `rejected` with reason `gate_undeliverable`; record `…deployment:gate:request` with the host and result, never the token or secret
- [X] T064 [US6] In `services/actions/deployment.go`: when a deployment becomes held for an environment with a gate, create the gate row with data-model.md → `action_deployment_gate.deadline_unix` as defined there and enqueue the request after commit (never for a ref-policy refusal or a carried-over release); add the gate check to the release test (FR-033)
- [X] T065 [US6] Add `DecideDeploymentGate` to `services/actions/deployment_gate.go` implementing contracts/external-gate.md §2: accept only the matching, pending, unexpired token for the deployment the path names; `approved` satisfies the gate rule only, `rejected` rejects the deployment with reason `external_gate`; record `…gate:result` as `external-gate`, and `…gate:refuse` (without the presented token) for a refused call that addresses an existing gate; emit the run
- [X] T066 [US6] Extend the `check_held_deployments` work in `services/actions/deployment.go` to reject deployments whose gate deadline has passed with reason `gate_timeout` and record `…gate:result`
- [X] T067 [US6] Add `GateDecisionOption` to `modules/structs/repo_actions_environment.go`, the callback handler to `routers/api/v1/repo/environment.go` with the status codes of contracts/external-gate.md §2, and register `POST /repos/{owner}/{repo}/environments/{environment_name}/deployments/{id}/gate` outside the repository auth group in `routers/api/v1/api.go` (as the signed artifact download route is), behind the feature switch; register the option in `routers/api/v1/swagger/options.go`
- [X] T068 [US6] Add the external gate fields (URL, secret, timeout) to `services/forms/repo_form.go`, `routers/web/shared/actions/environments.go` and `templates/shared/actions/environment_edit.tmpl` (the secret is never rendered back), and the gate state and comment to the deployment block of `routers/web/repo/actions/view.go`, `web_src/js/components/ActionRunDeployment.vue` and `templates/repo/actions/environment.tmpl`; strings in `options/locale/locale_en-US.json`

### Tests for User Story 6

- [X] T069 [US6] Add `TestActionsEnvironmentGate` to `tests/integration/actions_environment_gate_test.go` against an `httptest` receiver: the request body, signature and absence of secret values; callback without a token, with another deployment's token, after use and after the deadline → 403 and a `…gate:refuse` event; `approved` → 204 and release only once the reviewers have approved too; `rejected` fails the job; a malformed body → 422 and the token still works; a host the outbound policy forbids → nothing sent and `gate_undeliverable`; no answer by the deadline → `gate_timeout`

**Checkpoint**: External gates work and fail closed

---

## Phase 9: User Story 7 - Organisation-level shared environments (Priority: P3)

**Goal**: An organisation owner defines an environment once; repositories of the organisation without an environment of that name deploy to it under its rules and with its secrets.

**Independent Test**: Define an organisation environment with a reviewer, target it from a repository that has no environment of that name, and confirm the organisation's rules and secrets apply.

### Implementation for User Story 7

- [X] T070 [US7] Add name resolution to `models/actions/environment.go` as data-model.md `action_environment` "Resolution" defines it (repository first, then the owner when it is an organisation), and use it in `evaluateJobDeployment` in `services/actions/deployment.go`; unit tests in `models/actions/environment_test.go` including a repository environment shadowing the organisation's
- [X] T071 [US7] Extend `services/actions/environment.go` for organisation scope: data-model.md → `action_environment.owner_id` set and `action_environment.repo_id` zero, organisations only; `action_environment.reviewer_team_ids` restricted as defined there; the organisation variant of the approval-count validation (research.md §5 "Save validation"); audit scope is the organisation
- [X] T072 [P] [US7] Delete an organisation's environments with their secrets and variables in `deleteOrganization` in `services/org/org.go` (data-model.md "Deletion")
- [X] T073 [US7] Register `/org/{org}/settings/actions/environments…` under organisation-owner access and the feature switch in `routers/web/web.go`, reusing `routers/web/shared/actions/environments.go`, and add the "environments" page type and menu item to `templates/org/settings/actions.tmpl` and `templates/org/settings/navbar.tmpl`
- [X] T074 [US7] Show a shared environment read-only in `routers/web/repo/actions/environments.go`, `templates/repo/actions/environments.tmpl` and `templates/repo/actions/environment.tmpl` (marked as the organisation's, with this repository's deployments only); strings in `options/locale/locale_en-US.json`

### Tests for User Story 7

- [X] T075 [US7] Add a subtest to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go`: a repository job is gated by the organisation environment and receives its secret after release; a repository admin who is not an owner gets 404 on the organisation settings; after the repository defines its own environment of that name the job receives none of the organisation environment's secrets or variables

**Checkpoint**: Shared environments work

---

## Phase 10: User Story 8 - Break-glass during an incident (Priority: P3)

**Goal**: An instance administrator can force one held deployment through with a reason; it is recorded distinctly and the reviewers and repository admins are told.

**Independent Test**: Hold a deployment, have an instance administrator force it with a reason, and confirm it proceeds, that a distinct audit entry exists, and that a repository admin cannot do the same.

### Implementation for User Story 8

- [X] T076 [US8] Add `BypassDeployment` to `services/actions/deployment_review.go`: require `doer.IsAdmin`, an individual user and a non-empty reason; accept only `awaiting_approval` (data-model.md `action_deployment` "Break-glass"); set data-model.md → `action_deployment.bypass_user_id` and `action_deployment.bypass_reason` by conditional update; emit the run
- [X] T077 [US8] Implement the break-glass row of the plan.md "Gating flow" table in `evaluateJobDeployment` in `services/actions/deployment.go`: release with reason `break_glass` and record `…deployment:breakglass` with the administrator, the reason and the gates still pending at that moment (FR-045)
- [X] T078 [US8] Send the break-glass notification to the eligible reviewers and the repository admins from `services/mailer/mail_actions_deployment.go` and `templates/mail/repo/actions/deployment.tmpl`
- [X] T079 [US8] Add the `POST …/jobs/{job}/deployment/bypass` handler to `routers/web/repo/actions/view.go` and its route in `routers/web/web.go`; expose "viewer may bypass" in the deployment block; add the "Bypass protection rules" control with a required reason to `web_src/js/components/ActionRunDeployment.vue` (instance administrators only) and show who bypassed and why on `templates/repo/actions/environment.tmpl`; strings in `options/locale/locale_en-US.json`

### Tests for User Story 8

- [X] T080 [US8] Add a subtest to `TestActionsEnvironment` in `tests/integration/actions_environment_test.go`: an instance administrator bypasses one of two held deployments of a run with a reason → that job gets a task, the other stays held, and a `…:breakglass` event names the bypassed gates; a repository admin and an organisation owner are refused; an empty reason and a rejected deployment are refused

**Checkpoint**: Break-glass works

---

## Phase 11: User Story 9 - Automation through the API (Priority: P3)

**Goal**: Environments, rules, secrets, variables, pending deployments, reviews and deployment history are available under the repository's `environments` API resource with the same permissions and rules as the web interface, and never return secret values.

**Independent Test**: Using the API alone, create an environment with rules, list pending deployments, approve one as an eligible reviewer, and read the deployment history.

### Part A — environments, rules and reviews (first release; needs US1 and US2 only)

- [X] T081 [P] [US9] Add `Environment`, `EnvironmentReviewer`, `CreateOrUpdateEnvironmentOption`, `Deployment`, `DeploymentReview` and `CreateDeploymentReviewOption` to `modules/structs/repo_actions_environment.go` with the fields of contracts/rest-api.md, and register them in `routers/api/v1/swagger/action.go` and `routers/api/v1/swagger/options.go`
- [X] T082 [P] [US9] Add model → API conversion for environments, deployments and reviews (including `counted` and `current_user_can_review`) in `services/convert/environment.go`; no secret value, gate secret or gate token is ever copied (FR-047)
- [X] T083 [US9] Implement list, get, create-or-update (PUT) and delete of environments in `routers/api/v1/repo/environment.go` on top of `services/actions/environment.go`, with swagger annotations and the `422` cases of contracts/rest-api.md
- [X] T084 [P] [US9] Create `routers/api/v1/shared/environment.go` with the environment secrets and variables handlers of contracts/rest-api.md ("Environment secrets and variables"), reusing the shapes of `modules/structs/secret.go` and `modules/structs/variable.go`
- [X] T085 [US9] Add the deployments list (`status`, `page`, `limit`, `X-Total-Count`, newest first), get, and `POST …/deployments/{id}/reviews` handlers to `routers/api/v1/repo/environment.go`, mapping the service errors of T030 to `403` and `409` as in contracts/rest-api.md
- [X] T086 [US9] Register `/repos/{owner}/{repo}/environments…` in `routers/api/v1/api.go` with the access column of contracts/rest-api.md (`reqRepoReader(unit.TypeActions)`, `reqRepoAdmin()`, `reqToken()`), a feature-switch 404, and a check on every mutating route that the doer is an individual user (FR-020)

### Part B — history, bypass and organisations (second release; needs US6, US7 and US8)

- [X] T087 [US9] Complete `Deployment` in `modules/structs/repo_actions_environment.go` and `services/convert/environment.go` with `gate_state`, `carried_over_from`, `bypassed_by`, `bypass_reason`, `wait_timer_ends_at` and `expires_at`, the `gate` object on `Environment` (URL and timeout only), and add `BypassDeploymentOption`
- [X] T088 [US9] Add `POST …/deployments/{id}/bypass` to `routers/api/v1/repo/environment.go` and register it under `reqSiteAdmin()` in `routers/api/v1/api.go`
- [X] T089 [US9] Create `routers/api/v1/org/environment.go` and register `/orgs/{org}/environments…` with its secrets and variables in `routers/api/v1/api.go` (`reqOrgOwnership()`; GET for members), reusing `routers/api/v1/shared/environment.go`
- [X] T090 [US9] Run `make generate-swagger` to refresh `templates/swagger/v1-swagger.generated.json` and confirm `make swagger-check` passes

### Tests for User Story 9

- [X] T091 [US9] Add `TestAPIRepoEnvironments` to `tests/integration/api_repo_environments_test.go`: create an environment with rules by PUT and read it back; a write-access token gets 403 on PUT; `required_approvals` above the eligible count → 422; secrets list returns names only; list `status=awaiting_approval`, approve as an eligible reviewer (201), as the trigger user (403), twice (409); a job token (`ActionsUser`) gets 403 on reviews and PUT; a user without Actions read access gets 404/403 on environments and deployments; bypass as a repository admin → 403 and as an instance administrator → 200; every route → 404 with the feature off

**Checkpoint**: All user stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories

- [X] T092 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates` and fix what they report in the files this feature touched (no suppressions)
- [X] T093 [P] Run `make test-migration` and the unit tests `go test -run '^TestEnvironment|^TestDeployment' ./models/actions/ ./services/actions/` and `go test -run '^TestParseEnvironment' ./modules/actions/jobparser/`
- [X] T094 [P] Run `make 'test-integration#TestActionsEnvironment'`, `make 'test-integration#TestAPIRepoEnvironments'` and `GITEA_TEST_E2E_FLAGS='tests/e2e/actions-environment.test.ts' make test-e2e`; keep each integration test under 2 s and each e2e test under 4 s
- [X] T095 Confirm that runner polls for jobs without `environment:` issue no additional query (plan.md "Performance Goals") by reading the final `claimJobForRunner` in `models/actions/task.go` and `buildRunnerTask` in `services/actions/task.go`
- [X] T096 Walk through the nine manual scenarios of `specs/001-deployment-environments/quickstart.md`, including scenario 9 (feature switch off: a previously held deployment is still not handed to a runner)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: depends on Foundational — BLOCKS every other story (it builds the gate, the claim check and secret delivery)
- **User Stories 2–9**: see below
- **Polish (Phase 12)**: depends on the stories being delivered

### User Story Dependencies

```text
Foundational ──► US1 ──┬─► US2 ──┬─► US3
                       │         ├─► US5
                       │         ├─► US8 ──┐
                       │         └─► US9 part A
                       ├─► US4             │
                       ├─► US6 ────────────┼─► US9 part B
                       └─► US7 ────────────┘
```

- **US1 (P1)**: Foundational only.
- **US2 (P1)**: US1. Adds the first real rule, notifications, the cron task and the run-page component.
- **US3 (P1)**: US1 and US2 (it completes and verifies the events they record). Later stories record their own events.
- **US4 (P2)**: US1. Its timer cron step (T052) extends the cron task of US2 (T037); without US2, register the task in T052.
- **US5 (P2)**: US2 (carry-over reuses an approval). The branch-policy re-check in T059 needs US4.
- **US6 (P3)**: US1; the "other rules still apply" test in T069 needs US2. T066 extends the cron task of T037.
- **US7 (P3)**: US1; the reviewer validation of T071 needs US2.
- **US8 (P3)**: US2 (same service file, notifier and run-page component).
- **US9 (P3)**: part A needs US1 and US2; part B needs US6, US7 and US8.

Stories are sequenced rather than fully independent because they extend the same files — above all `services/actions/deployment.go`, `services/actions/environment.go`, `templates/shared/actions/environment_edit.tmpl`, `routers/web/web.go` and `options/locale/locale_en-US.json`. Two stories that both edit one of these must not run at the same time.

### Within Each User Story

- Models before services, services before routes and pages, implementation before that story's tests
- `options/locale/locale_en-US.json`, `routers/web/web.go` and `routers/api/v1/api.go` are edited by many tasks: never in parallel
- Each story ends at its checkpoint; validate there before starting the next

### Parallel Opportunities

- Phase 1: T003 alongside T002
- Phase 2: T005–T009 alongside each other once T004 fixes the column definitions
- US1: T010 and T011 together; after T013, T015, T016, T018, T019, T020 and T021 touch different files; T024 alongside T022; T028 alongside T027
- US2: T029 and T034 together; T040 alongside T039 once the response shape is agreed; T044 alongside T043
- US6: T060 and T061 together
- US9: T081, T082 and T084 together
- After US2: US4, US6 and US7 can be staffed in parallel only if the shared files above are coordinated; otherwise run them in priority order

---

## Parallel Example: User Story 1

```bash
# Models for User Story 1 together:
Task: "Create the ActionEnvironmentSecret model in models/actions/environment_secret.go"
Task: "Create the ActionEnvironmentVariable model in models/actions/environment_variable.go"

# After evaluateJobDeployment (T013) exists, these touch different files:
Task: "Leave environment jobs blocked in services/actions/run.go, rerun.go and approve.go"
Task: "Require a released deployment in claimJobForRunner in models/actions/task.go"
Task: "Create services/actions/deployment_notifier.go"
Task: "Exclude held deployments in CancelAbandonedJobs in services/actions/clear_tasks.go"
Task: "Delete deployments with their run and repository in services/actions/cleanup.go and services/repository/delete.go"
```

## Parallel Example: User Story 2

```bash
Task: "Create the ActionDeploymentReview model in models/actions/deployment_review.go"
Task: "Add ActionsDeploymentStatusChange to services/notify/notifier.go, null.go and notify.go"

# Once the deployment block of the run view response is defined (T039):
Task: "Create web_src/js/components/ActionRunDeployment.vue and mount it"
```

## Parallel Example: User Story 9

```bash
Task: "Add the API structs to modules/structs/repo_actions_environment.go"
Task: "Add conversion in services/convert/environment.go"
Task: "Create routers/api/v1/shared/environment.go for environment secrets and variables"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `make 'test-integration#TestActionsEnvironment'` and quickstart scenario 1 — secrets are isolated per environment, nothing is delivered before release, and the feature switch off means today's behaviour

At this point protection rules cannot yet be configured from the interface; an environment is a scoped set of secrets and variables with a deployment record.

### Incremental Delivery

1. Setup + Foundational → tables and models ready
2. US1 → secret isolation (MVP)
3. US2 → reviewer approval; US3 → audit trail proven. The three P1 stories are the smallest release that answers "who approved this deploy"
4. US4 → timers and branch policies; US5 → re-run carry-over
5. US9 part A → **first release** (plan.md "Delivery order": stories 1–5 plus the environments, rules and reviews API)
6. US6, US7, US8, then US9 part B → **second release**; no further migration is needed
7. Polish after each release

### Parallel Team Strategy

1. One developer (or pair) takes Setup, Foundational and US1 — the gate core should have one owner
2. After US1: developer A takes US2 then US3, developer B takes US4 (coordinating on `services/actions/deployment.go`)
3. After US2: US5, US6, US7, US8 and US9 part A can be split, one story per developer, with the shared files listed above merged in priority order

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Field constraints live in data-model.md; a task that names `table.field` must implement the definition found there, not a paraphrase
- The service layer is authoritative for permissions (plan.md "Permissions"); route middleware is only the first line, so every permission is tested at the service or API level
- Fail closed: an error in gate evaluation, gate delivery or an audit write inside the transaction never releases a deployment
- Commit after each task or logical group (Conventional Commits, `Assisted-by` trailer per `AGENTS.md`)
- Outside this repository: the `app.example.ini` change needs a companion pull request to the documentation repository (`docs/development.md`)
- Open product and security points are listed in research.md "Decisions needing human review" and spec.md "Deliberate departures from the PRD text"; none blocks a task here, but each should be reviewed before the first release

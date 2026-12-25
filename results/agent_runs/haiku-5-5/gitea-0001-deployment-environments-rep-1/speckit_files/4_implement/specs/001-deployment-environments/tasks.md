# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `specs/001-deployment-environments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Scope**: Release 1.28 only (spec FR-039). Covers FR-001 to FR-022, FR-031 to FR-033, FR-035 to FR-037 (basic history), and FR-038. User Stories 6 and 8 (external gate, break-glass) are 1.29 and have no tasks.

**Tests**: Included. The plan and quickstart name test files and the AGENTS.md rules require tests for behavior. Each story writes its tests first and they must fail before the implementation task that makes them pass.

**Organization**: Tasks are grouped by user story. Phases follow spec priority order (P1 stories first, then P2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US5, US7). Setup, Foundational and Polish tasks have no story label.
- Paths are repository-relative. Constrained fields cite `data-model.md` by `Entity.field`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration switch and shared API types used by every later phase

- [X] T001 Add `Environments` with `Enabled bool` (`ENVIRONMENTS_ENABLED`, default `false`) under `Actions` in modules/setting/actions.go and document it in custom/conf/app.example.ini (contracts/config.md, FR-038)
- [X] T002 [P] Add request and response types for environments, protection rules, reviewers, deployments, decisions and batch results in modules/structs/environment.go (contracts/api.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the workflow key and audit action IDs. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create modelmigration/v29/v370.go creating `action_environment`, `action_environment_reviewer`, `action_environment_secret`, `action_environment_variable`, `action_deployment` and `action_deployment_decision` with the keys and indexes in data-model.md, and register `newMigration(370, "Add deployment environments", ...)` in modelmigration/migrations.go
- [X] T004 [P] Implement ActionEnvironment with CRUD and lookup by repository and name in models/actions/environment.go. Validate `Environment.name` (unique per repository, no rename), `Environment.url` (up to 2048 characters), `Environment.wait_minutes` (0 to 43200), `Environment.required_reviewer_count` (at least 1 when reviewers exist, never above the eligible count), and `Environment.branch_patterns` and `Environment.tag_patterns` (JSON arrays that must compile with modules/glob; empty means unrestricted). See data-model.md `Environment`.
- [X] T005 [P] Implement ActionEnvironmentReviewer in models/actions/environment_reviewer.go. Exactly one of `Environment reviewer.user_id` or `Environment reviewer.team_id` is non-zero. A reviewer is unique per environment. At most 10 reviewers per environment (data-model.md `Environment` Validation; research.md item 6).
- [X] T006 [P] Implement ActionEnvironmentSecret in models/actions/environment_secret.go. Encrypt the value with modules/secret. Limit `Environment secret.data` to 65536 and `Environment secret.description` to 4096. Keep `Environment secret.name` unique per environment. Never return the value.
- [X] T007 [P] Implement ActionEnvironmentVariable in models/actions/environment_variable.go. Keep `Environment variable.name` unique per environment. `Environment variable.data` is readable by repository readers.
- [X] T008 [P] Implement ActionDeployment with status constants (`waiting_reviewers`, `approved`, `rejected`, `completed`, `cancelled`) in models/actions/deployment.go. Require `Deployment.environment_id`, copy `Deployment.wait_minutes`, keep `Deployment.wait_until` nullable, store `Deployment.commit_sha` and `Deployment.workflow_hash` (64 characters each), use `Deployment.version` as the optimistic lock, and add the re-run index from data-model.md.
- [X] T009 [P] Implement ActionDeploymentDecision in models/actions/deployment_decision.go. `Deployment decision.decision` is approved or rejected. The pair `Deployment decision.deployment_id` and `Deployment decision.decider_user_id` is unique. Copy `Deployment decision.commit_sha` from the deployment.
- [X] T010 Add model tests in models/actions/environment_test.go covering name uniqueness, wait range, pattern validation, the exactly-one reviewer rule and decision uniqueness. Extend existing tests where possible. Depends on T004 to T009.
- [X] T011 [P] Add `Environment` to `Job` in modules/actions/jobparser/model.go. Accept a string or a mapping with `name` and `url`. Reject other types and any value containing `${{` with a message that names the job. Expose it from modules/actions/jobparser/jobparser.go and cover it in TestParseJobEnvironment in modules/actions/jobparser/jobparser_test.go (contracts/config.md workflow key)
- [X] T012 [P] Define the `actions:environment` actions in models/audit/action.go with messages: create, update, delete, secret:add, secret:remove, deployment:start, deployment:approve, deployment:reject, deployment:complete (contracts/audit-events.md). Add a unit test in models/audit/ that the family filter matches them.
- [X] T013 Implement the switch-off path in services/actions/run.go insertRunJob. When `Actions.Environments.Enabled` is false, ignore `environment:`, write one run-log line that environments are disabled on this instance, and create no deployment (FR-038, contracts/config.md)

**Checkpoint**: Schema, models, parser and audit IDs exist. Switch-off behavior is in place.

---

## Phase 3: User Story 1 - Keep production secrets out of other jobs (Priority: P1) 🎯 MVP

**Goal**: A job declaring an environment receives that environment's secrets and variables only after its gates pass. Jobs for other environments or none receive none.

**Independent Test**: Create `production` and `staging` with different `DB_PASSWORD` values. Run a job per environment and one with no environment. Each job sees only its own value, or none.

### Tests for User Story 1 ⚠️

- [X] T014 [P] [US1] Add TestEnvironmentSecretInjection in models/secret/secret_test.go: a job without an environment gets no environment value; a job with an approved deployment gets its environment value in place of a repository or owner value of the same name; a fork pull request gets none (FR-006, FR-007, FR-018)
- [X] T015 [P] [US1] Add TestActionsEnvironmentSecretIsolation in tests/integration/actions_environment_test.go covering spec US1 scenarios 1 to 4 (production, staging, no environment, pending reviewer). Keep it under 2 s.

### Implementation for User Story 1

- [X] T016 [US1] Implement environment resolution in services/actions/environment.go: look up the name in the repository, then in the owning organization (no organization environments exist in 1.28). If neither matches, fail the job with `environment "<name>" not found` (FR-005, contracts/config.md)
- [X] T017 [US1] Implement create, replace and delete for environment secrets and variables in services/actions/environment.go using models/actions/environment_secret.go and environment_variable.go. Secret values are write-only (FR-003). Variables are readable (FR-004).
- [X] T018 [US1] Overlay environment secrets in models/secret/secret.go `GetSecretsOfTask` only when the job has a deployment in status `approved`. Environment values take precedence over repository and owner values (FR-006, FR-007). Keep the fork pull request early return before any lookup (FR-018).
- [X] T019 [US1] Overlay environment variables in models/actions/variable.go `GetVariablesOfRun` with the same approved-only rule as T018 (FR-006, FR-007)
- [X] T020 [US1] In services/actions/task.go, fail the job at pickup with a clear reason if its environment was deleted or its deployment is not approved. Return no values (FR-005, spec edge case)
- [X] T021 [US1] Add environment list, create, edit and delete handlers in routers/web/repo/setting/environment.go and shared handlers in routers/web/shared/actions/environment.go, with templates/repo/settings/environments.tmpl and templates/repo/settings/environment_edit.tmpl. Wire routes in routers/web/web.go (FR-001).
- [X] T022 [US1] Add an Environments entry to templates/repo/settings/navbar.tmpl, shown only when `Actions.Environments.Enabled` is true (FR-038)
- [X] T023 [US1] Add secrets and variables sections to templates/repo/settings/environment_edit.tmpl, reusing the repository secrets and variables handler patterns in routers/web/shared/actions/ (FR-003, FR-004)
- [X] T024 [US1] Record environment create, update and delete, and secret add and remove (names only), in services/actions/environment.go in the same transaction as the change (contracts/audit-events.md, FR-031)
- [X] T025 [US1] Add environment API routes in routers/api/v1/repo/environment.go and register them in routers/api/v1/api.go: list and get (repository read), PUT and DELETE (repository admin), variables, and secret names only (contracts/api.md, FR-001, FR-035)

**Checkpoint**: Secret and variable isolation works end to end without approval rules. This is the MVP.

---

## Phase 4: User Story 2 - Require named approval before production deploys (Priority: P1)

**Goal**: A job that targets an environment with reviewers waits for N distinct eligible approvals. The triggering user never counts. A rejection ends the run.

**Independent Test**: Configure `production` with one reviewer, trigger a run, and approve as the reviewer. The job starts only after approval, and the approval is recorded against the run.

### Tests for User Story 2 ⚠️

- [X] T026 [P] [US2] Add TestGateEnvironmentApproval in services/actions/environment_approve_test.go covering: N distinct eligible approvals required; trigger user refused; no write access refused; team reviewer counts only with current membership; repeat approval is a no-op; an eligible rejection ends the deployment; fewer eligible reviewers than N keeps it waiting (FR-009 to FR-014)
- [ ] T027 [P] [US2] Add TestActionsEnvironmentApproval in tests/integration/actions_environment_test.go covering spec US2 scenarios 1 to 6: blocked until approval, self-approval refused, N=2 needs two approvals, rejection fails the job with a reason naming the rejecter, environment and commit. Keep it under 2 s.

### Implementation for User Story 2

- [X] T028 [US2] In services/actions/run.go insertRunJob, when the switch is on and the job declares an environment, create an ActionDeployment. Copy `Deployment.wait_minutes` from the environment and set `Deployment.workflow_hash` to the SHA-256 of the job's WorkflowPayload. Set the job to `StatusBlocked` when the environment has reviewers (data-model.md state machine)
- [X] T029 [US2] Implement EvaluateDeployment in services/actions/environment.go inside `db.WithTx`. Count distinct approvals from eligible deciders: repository write access, listed user or current team member (models/organization/team_user.go `IsTeamMember`), and not the trigger user (FR-011, FR-012). Compare against `Environment.required_reviewer_count` (FR-009).
- [X] T030 [US2] Implement Approve and Reject in services/actions/environment_approve.go. Check FR-011 to FR-013 at decision time, refuse fork pull request runs with reason `fork_pull_request` (research.md item 9), insert the ActionDeploymentDecision (a duplicate is a no-op), bump `Deployment.version`, write the audit event, and release the job through the existing release helper in services/actions/approve.go once N is met. The stored decision carries decider, decision, environment, commit and time (FR-014).
- [X] T031 [US2] On an eligible rejection, set the deployment to `rejected` and the job to `StatusFailure` with a reason naming the rejecter, environment and commit. No secrets are injected (spec US2 scenario 5).
- [X] T032 [US2] Call EvaluateDeployment from services/actions/job_emitter.go when a job's needs are met (data-model.md state machine)
- [X] T033 [US2] In the release path in services/actions/approve.go, re-run EvaluateDeployment before moving a job to `StatusWaiting`. Eligibility is checked at start, not only at request time (spec edge case, open question 3)
- [X] T034 [US2] In services/actions/cancel.go, when a held job or run is cancelled, set the deployment to `cancelled`, keep the job from starting, and record the cancellation (spec edge case, FR-031)
- [X] T035 [US2] When a deployment enters `waiting_reviewers`, notify each configured reviewer through the existing notification path. Locate the user notification function in services/notify (research.md item 14) and call it from services/actions/environment.go.
- [X] T036 [US2] Add run page approve and reject handlers in routers/web/repo/actions/actions.go, requiring repository write access and returning the refusal reasons from T030
- [X] T037 [P] [US2] Add approve and reject controls and a waiting-for-reviewers status to the job in web_src/js/components/ActionRunView.ts, and cover them in web_src/js/components/ActionRunView.test.ts
- [X] T038 [US2] Add POST `/actions/deployments/{id}/approve` and `/reject` in routers/api/v1/repo/environment.go and register them in routers/api/v1/api.go, sharing the service from T030. Return 403 with `trigger_user` or `fork_pull_request`, and 409 when the deployment is not waiting (contracts/api.md, FR-036)

**Checkpoint**: Approval gates work from the UI and API. Separation of duties holds in every tested path.

---

## Phase 5: User Story 7 - Audit trail for auditors (Priority: P1)

**Goal**: An auditor can filter `actions:environment` and reconstruct every production deployment: who triggered it, who approved or rejected it, the commit, and the time. Each deployment's history is visible.

**Independent Test**: Run a full deployment through an approval gate, filter the audit log by `actions:environment`, and confirm start, approval and completion entries each carry the required fields.

### Tests for User Story 7 ⚠️

- [X] T039 [P] [US7] Extend tests/integration/admin_audit_test.go with a filter on `actions:environment`. Check create, update, secret add and remove (names only), deployment start, approve and complete, each with actor, environment, repository, commit and time (contracts/audit-events.md)

### Implementation for User Story 7

- [X] T040 [US7] Record `actions:environment:deployment:start` when a deployment enters waiting, and `actions:environment:deployment:complete` when the job reaches a terminal result. Both are written in the same transaction as the state change (contracts/audit-events.md rules)
- [X] T041 [US7] Add a deployment history list in services/actions/environment.go with commit, environment, approvers or rejecters, and final result (FR-037 basic). Filter by environment and status (`waiting_reviewers`, `approved`, `rejected`, `completed`, `cancelled`).
- [X] T042 [US7] Expose the history through GET `/actions/deployments` and `/actions/deployments/{id}` in routers/api/v1/repo/environment.go and routers/api/v1/api.go (repository read, FR-035), and show it on the environment page in templates/repo/settings/environment_edit.tmpl

**Checkpoint**: Auditors can answer "who approved this deploy and when" from the audit log in one filtered search (SC-004).

---

## Phase 6: User Story 3 - Batch-approve pending deployments (Priority: P2)

**Goal**: A reviewer approves or rejects several waiting runs for one environment in one action. Each run gets its own decision. Ineligible runs are skipped with a reason.

**Independent Test**: Create three pending runs for `production`, approve two from the environment page, and confirm each is approved individually and the third stays pending.

### Tests for User Story 3 ⚠️

- [X] T043 [P] [US3] Add batch cases to services/actions/environment_approve_test.go: each approved run records its own decision, a run the reviewer triggered is skipped with reason `trigger_user`, and the third run stays waiting (FR-016)

### Implementation for User Story 3

- [X] T044 [US3] Implement BatchApprove and BatchReject in services/actions/environment_approve.go. Apply the same FR-011 to FR-013 checks to each deployment, return approved and skipped lists with reasons, and write one audit entry per deployment (FR-016)
- [X] T045 [US3] Show the diff since the last successful deployment for each waiting deployment in services/actions/environment.go. Compare with the commit of the last `completed` deployment to the same environment, or with the run's commit if none exists (FR-015)
- [X] T046 [US3] Add the environment deployments page in routers/web/repo/setting/environment.go, with a new template templates/repo/settings/environment_deployments.tmpl. Show commit, workflow file and the diff from T045 for each waiting deployment.
- [X] T047 [P] [US3] Create web_src/js/components/ActionDeploymentReview.vue with row selection and batch approve and reject. It calls the batch endpoint and shows skipped rows with reasons. Mount it on the page from T046.
- [X] T048 [P] [US3] Add web_src/js/components/ActionDeploymentReview.test.ts (Vitest): selecting two of three rows sends two IDs, and skipped results are shown
- [X] T049 [US3] Add POST `/environments/{name}/deployments/approve` to routers/api/v1/repo/environment.go and routers/api/v1/api.go. Body `deployment_ids`; response lists `approved` and `skipped` with reasons (contracts/api.md, FR-016)

**Checkpoint**: Batch approval works from the page and the API, and every run keeps its own decision.

---

## Phase 7: User Story 4 - Soak windows and branch restrictions (Priority: P2)

**Goal**: A wait timer delays the job by the configured time after its gates pass. A branch and tag policy blocks runs from disallowed refs.

**Independent Test**: Configure a 10-minute timer and a branch policy. Run from an allowed branch and a disallowed branch. The timer is honored, and the disallowed run never reaches the job.

### Tests for User Story 4 ⚠️

- [X] T050 [P] [US4] Add services/actions/environment_timer_test.go: `wait_until` is set when reviewers are satisfied; promotion happens only after the wait elapses; a later edit to `Environment.wait_minutes` does not change a deployment that already exists (spec edge case, FR-017). Use a controlled clock, not sleep.
- [X] T051 [P] [US4] Add branch and tag policy cases to services/actions/environment_test.go: branch patterns match the branch name, tag patterns match the tag name, an empty list means unrestricted, and a mismatch fails the job with a reason and approves nothing (FR-019)
- [X] T052 [US4] Add TestActionsEnvironmentWaitAndBranchPolicy in tests/integration/actions_environment_test.go: a disallowed branch fails at the job with no secret injected, and an allowed branch is held for the timer. Keep it under 2 s.

### Implementation for User Story 4

- [X] T053 [US4] Implement the wait timer in services/actions/environment_timer.go. When gates pass and `Deployment.wait_minutes` is above 0, set `Deployment.wait_until`. PromoteElapsedDeployments approves elapsed deployments and releases their jobs (FR-017, data-model.md `Deployment.wait_until`)
- [X] T054 [US4] Register `actions_environment_timers` with `@every 1m` in services/cron/tasks_actions.go, calling PromoteElapsedDeployments (research.md item 7)
- [X] T055 [US4] Evaluate the branch and tag policy in services/actions/environment.go using modules/glob against `Environment.branch_patterns` and `Environment.tag_patterns`. A mismatch fails the job with a clear reason and approves nothing. Apply it on each transition to `approved` and on each re-run (FR-019, FR-020)
- [X] T056 [US4] Add wait minutes and branch and tag pattern fields to templates/repo/settings/environment_edit.tmpl and the handler in routers/web/repo/setting/environment.go. Reuse the model validation from T004 (data-model.md `Environment.wait_minutes`, `Environment.branch_patterns`, `Environment.tag_patterns`).

**Checkpoint**: Timer and branch policy work for new deployments and are enforced on every run.

---

## Phase 8: User Story 5 - Re-run a failed deployment without re-approval (Priority: P2)

**Goal**: A failed deployment job re-run at the same commit and workflow starts without a new approval. A changed commit or workflow needs approval again. The branch policy and timer still apply.

**Independent Test**: Approve a run, force the deploy job to fail, re-run it, and confirm it starts without a new approval request.

### Tests for User Story 5 ⚠️

- [X] T057 [P] [US5] Add TestEnvironmentRerunApproval in services/actions/rerun_test.go: same environment, commit and workflow hash starts approved with `approved_from_id` set and no decision rows; a changed workflow hash or commit waits for approval; a branch policy that now excludes the branch still fails (FR-021, FR-022)
- [X] T058 [P] [US5] Add TestActionsEnvironmentRerun in tests/integration/actions_environment_test.go: a re-run of a failed approved job at the same commit starts without an approval request (spec US5 scenario 1). Keep it under 2 s.

### Implementation for User Story 5

- [X] T059 [US5] Add FindApprovedDeployment in models/actions/deployment.go, matching `Deployment.environment_id`, `Deployment.commit_sha` and `Deployment.workflow_hash` with status `approved` or `completed` (data-model.md index)
- [X] T060 [US5] In services/actions/rerun.go, when a re-run matches an approved deployment, create the new deployment with `Deployment.approved_from_id` set, status `approved` and no decision rows. Then apply the branch policy (T055) and the wait timer (T053) (FR-021, data-model.md `Deployment.approved_from_id`)
- [X] T061 [US5] In services/actions/rerun.go, when the commit or workflow hash changed, create a new deployment in `waiting_reviewers` that needs approval again (FR-022)

**Checkpoint**: Re-runs of approved deployments avoid re-approval only for the same commit and workflow (SC-005).

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, lint, locale strings and end-to-end checks

- [X] T062 Run `make generate-swagger` after the API changes in T025, T038, T042 and T049, and commit the regenerated files under templates/swagger/
- [X] T063 [P] Add all new UI strings only to options/locale/locale_en-US.json (other locales sync automatically)
- [X] T064 Run `make fmt`, then `make lint-go`, `make lint-js`, `make lint-templates`, and `make lint-css` if CSS changed. Fix causes; do not disable linters.
- [ ] T065 [P] Add the environment setup smoke path to tests/e2e/repo-settings.test.ts: create a protected `production` environment with a secret, one reviewer and a branch policy. Keep it under 4 s and use semantic locators.
- [ ] T066 [P] Prepare the `ENVIRONMENTS_ENABLED` entry for the configuration cheat sheet as a separate docs change, as docs/development.md requires. Keep the wording user-facing.
- [ ] T067 Run the checks in quickstart.md against the implementation, adjusting the placeholder test names to the names written in the tasks above

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational. First MVP increment.
- **US2 (Phase 4)**: Depends on Foundational and on the environment CRUD from US1 (T016, T021, T025)
- **US7 (Phase 5)**: Depends on US2 (events are emitted from the approval path)
- **US3 (Phase 6)**: Depends on US2 (approval service) and US7 (history for the diff)
- **US4 (Phase 7)**: Depends on US2 (gate evaluation). Independent of US3 and US7.
- **US5 (Phase 8)**: Depends on US2 and US4 (the timer and branch policy must apply to re-runs)
- **Polish (Phase 9)**: Depends on all stories being complete

### User Story Dependencies

- **US1 (P1)**: No dependency on other stories. Delivers value without approval rules.
- **US2 (P1)**: Needs US1's environment CRUD and resolution.
- **US7 (P1)**: Needs US2's approval events.
- **US3 (P2)**: Needs US2 approval service and US7 history.
- **US4 (P2)**: Needs US2 gate evaluation. Can run in parallel with US3.
- **US5 (P2)**: Needs US2, US4.

### Within Each User Story

- Tests are written first and must fail before implementation
- Models before services; services before handlers; backend before UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Phase 1: T001 and T002 can run in parallel
- Phase 2: T004 to T009, T011 and T012 can run in parallel (different files). T010 waits for them.
- US1: T014 and T015 in parallel
- US2: T026 and T027 in parallel; T037 runs alongside the backend tasks
- US3 and US4 can run in parallel once US2 and US7 are done

---

## Parallel Example: Phase 2 (Foundational)

```bash
# Models in separate files:
Task: "Implement ActionEnvironment in models/actions/environment.go"
Task: "Implement ActionEnvironmentReviewer in models/actions/environment_reviewer.go"
Task: "Implement ActionEnvironmentSecret in models/actions/environment_secret.go"
Task: "Implement ActionEnvironmentVariable in models/actions/environment_variable.go"
Task: "Implement ActionDeployment in models/actions/deployment.go"
Task: "Implement ActionDeploymentDecision in models/actions/deployment_decision.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: secret isolation with no approval rules (SC-001)
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: secret isolation (MVP)
3. US2 + US7: approval gates with audit (the core 1.28 value)
4. US3, US4 in parallel: batch approval, timer and branch policy
5. US5: re-run without re-approval
6. Polish: swagger, lint, locales, e2e, docs

### Out of Scope for 1.28

- User Story 6 (external gate, FR-023 to FR-027) and User Story 8 (break-glass, FR-028 to FR-030): 1.29
- Shared organization environments (FR-002): 1.29
- Full deployment history view (FR-037 full): 1.29
- FR-034 (instance admins see waiting time): not assigned to 1.28 or 1.29 by FR-039. Recorded as an open item below.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Tests must fail before the implementation task that makes them pass
- Commit after each task or logical group

### Decisions Made Without a Reviewer

- **Tests included**: the plan names test files and AGENTS.md requires behavior tests. Tests are written first in each story.
- **FR-034 left unassigned**: FR-039 lists FR-034 under neither 1.28 nor 1.29. No task implements it. The product owner should decide its release.
- **Environments settings template**: the plan lists only `environments.tmpl` and `environment_edit.tmpl`. T046 adds `environment_deployments.tmpl` for the batch page, which the plan's `ActionDeploymentReview.vue` needs.
- **Reviewer cap of 10**: taken from the plan and data-model.md. research.md item 6 asks the product owner to confirm it.
- **Re-run wait timer**: a re-run that carries an approval still applies the timer (T060), as FR-021 requires.
- **Switch-off message in the job summary**: no run log is written at job creation, so the one line goes to the job summary (`UpsertActionRunJobSummary`), the same channel used for other creation-time messages (T013).
- **Environment key removed from the payload when the switch is off**: the stored payload then matches what runners received before this feature (T013).
- **Expressions in `environment:` fail the workflow parse even with the switch off**: T011 requires the parser to reject `${{`, but FR-038 says a disabled instance ignores `environment:`. GitHub-style workflows that use an expression there would fail to parse after upgrade. Needs a product decision (T011, T013).
- **`wait_until` zero means not set**: the column is nullable, but the value is stored as a timestamp with 0 for unset (T004 to T009).
- **Secret and variable names are stored upper-case**: matches repository secrets and variables, so environment values override them by name (T006, T007).
- **Environment name rule**: 1 to 255 characters after trimming, case-sensitive. No existing repository secret-name rule was found in the code to reuse (T004).
- **Reviewer count checked against reviewer rows at save**: eligibility is checked at decision time (T029), so `required_reviewer_count` is validated against the number of listed reviewers here (T004, T005).
- **Swagger registration deferred**: the new request and response structs are registered in `routers/api/v1/swagger` with the routes that use them (T025, T038, T042, T049).
- **Carried-over approval with a wait stays waiting**: T060 says `approved`, but a wait timer must still apply (FR-021). With a wait, the re-run deployment stays `waiting_reviewers` with `wait_until` set and no reviewer notice, and the timer approves it. Without a wait it is `approved` at creation (T060, T053).
- **Carried-over approval source**: `FindApprovedDeployment` matches the newest approved or completed deployment of the environment, commit and workflow hash across runs, as research.md item 5 describes (T059).
- **Re-run lookup only for waiting deployments**: an environment without reviewers and wait is already approved at creation, so `approved_from_id` stays 0 there (T060).
- **E2E turns environments on**: `tools/test-e2e.sh` writes `[actions] ENVIRONMENTS_ENABLED = true` into the e2e server config, otherwise the environment pages and API return 404 (T065).
- **Reviewers set through the API**: the web edit page has no reviewer field, so the e2e smoke path sets the reviewer with `PUT .../environments/{name}` and reads the environment back, because PUT returns no body (T065).
- **Deployment locale attributes read**: the run page's deployment approve, reject and waiting labels were emitted by `view_component.tmpl` but never read in `repo-actions.ts`, so they would render as `undefined`. Fixed in T063.
- **Cheat sheet entry is outside this repo**: the configuration cheat sheet lives in the gitea/docs repository. The verbatim text is `ENVIRONMENTS_ENABLED` in `custom/conf/app.example.ini`, ready for that companion PR (T066).
- **Quickstart test names matched to the code**: `TestGateEnvironment` became `TestGateEnvironmentApproval`. `TestAPIRepoEnvironments` was removed because no such test exists in tasks or code (T067).

- **Deployments created at job insert, approved without reviewers**: `insertRunJob` and the re-run clone create the deployment (T016, T028 insert part). It is `approved` when the environment has no reviewers and no wait, and `waiting_reviewers` with the job `StatusBlocked` otherwise. The wait is held until the timer exists (T053); the approval path is US2.
- **Gated jobs fail at pickup for now (superseded by US2, gated jobs now wait in Blocked)**: the job emitter releases a Blocked job with no needs (it treats Blocked as a run-level hold), so a gated job reaches pickup and fails with `deployment to environment ... is waiting_reviewers`. No secret or variable is returned. T032 and T033 must make the emitter respect waiting deployments. T015 asserts the US1 behavior (failure, no secrets) and must change to Blocked when they land.
- **Pickup fails closed on missing deployments**: a job whose payload declares an environment but has no deployment row fails at pickup. Matrix siblings (`services/actions/matrix.go`) and reusable-workflow children (`services/actions/reusable_workflow.go`) are inserted outside `insertRunJob`, so they need deployment creation under US2.
- **Variable overlay is per job, not in GetVariablesOfRun (T019)**: `GetVariablesOfRun` takes only the run and feeds expression evaluation for every job, so an overlay there would give one job's environment variables to the whole run. The overlay is applied per task in `buildRunnerTask` (`environmentVariablesOfTask`).
- **Environment values never reach fork pull requests (FR-018)**: the secret and variable overlays skip every fork pull request run, including `pull_request_target`. Repository secrets keep the existing `pull_request_target` exception.
- **Environment lookup is repository-only**: no organization environments exist in 1.28, so no organization fallback code was added (T016).
- **Undefined environment fails the job at insert**: the reason is `environment "<name>" not found`, recorded in the job summary the way other insert-time errors are.
- **Audit scope in US1**: create, update, delete, and secret add and remove are recorded in the same transaction. Secret updates are not audited, because the contract's `secret:add` means created. Update events do not yet list changed fields.
- **Web edit page changes only the URL in US1**: reviewers, wait and branch policy are not editable in the UI yet (US2, US4). Saving the URL keeps the existing reviewers and rules.
- **Environment variables have their own template section**: the shared variable list reads a description that environment variables do not store, so `environment_edit.tmpl` renders them itself. Secrets reuse `shared/secrets/add_list`.
- **API secret and variable writes follow repository secrets**: PUT returns 201 when created and 204 when updated. Secret list returns names and metadata only.
- **Swagger annotations and registrations are in, output is not regenerated**: regeneration stays with T062.
- **Gated jobs wait in Blocked (US2)**: the emitter's resolver holds a job whose deployment waits, after matrix expansion and before the slot and concurrency checks, so expansion still precedes approval as in the existing design. `ApproveRuns` applies the same gate (T033). Held jobs take no slot and join no concurrency group until released.
- **Approval releases through the gate**: a decision that completes the approvals sets the deployment approved and re-runs the job emitter for the run. The release is the gate in `services/actions/approve.go` (`deploymentHoldsJob`), which re-evaluates the approvals and wait before a job leaves Blocked. The job's `if:` and concurrency checks still apply at release.
- **Decision refusals**: a refused decision returns 403 with the reason as the message (`trigger_user`, `fork_pull_request`, `no_write_access`, `not_reviewer`). A decision on a deployment that is not waiting returns 409. A repeated decision by the same user returns the current deployment and changes nothing, whatever the deployment's state.
- **Approvals counted at evaluation**: stored approvals are recounted against the current listed reviewers, team membership and write access each time the gate runs, so a reviewer who lost access no longer counts (FR-009, T033).
- **Wait-only environments hold until the timer exists**: an environment with a wait and no reviewers keeps its deployment waiting until `wait_until` is set and has passed. Nothing sets `wait_until` yet (T053), so such jobs stay Blocked until then, as they did before this change.
- **Approval accepted before needs are met**: a reviewer may approve a deployment while its job is still Pending. The gate checks the approvals when the job's needs are met.
- **Reviewer notification**: the reviewers (listed users and current members of listed teams, excluding the trigger user) get one repository-sourced notification row each, written in the same transaction as the deployment. The notification carries no per-deployment link, because the existing notification sources have none for deployments.
- **Cancel records the deployment as complete**: a held job that is cancelled ends its deployment as `cancelled` and records `actions:environment:deployment:complete` with result `cancelled`. The audit contract has no separate cancel event.
- **Matrix siblings and reusable children get their own deployment**: each sibling and child that declares the environment gets one deployment row, created when it is inserted. The placeholder's stored workflow hash is updated to its first combination. Siblings are now inserted one row at a time, so each row's ID is set for its deployment.
- **Run page shows the decision only for held jobs**: the job view includes deployment data only for blocked or pending jobs, to limit the lookups made on every poll. The approve and reject buttons appear in the job pane, not in the job list. ActionRunView.ts holds the logic and RepoActionView.vue the markup, since ActionRunView.ts has no template.
- **API deployment response**: approvals and rejections list the deciders' names only. Swagger annotations are added for the two new routes; the generated output is not regenerated here (T062).
- **T027 timing**: TestActionsEnvironmentApproval passes but takes about 2.2 s, over the 2 s target. About 0.6 s is login and repo creation and about 1.1 s is environment, collaborator, runner and workflow setup, the same setup TestActionsEnvironmentSecretIsolation uses (about 1.9 s). T027 stays open until the team decides whether to share setup or relax the target.
- **Frontend tests not run in browser mode**: vitest browser mode needs Chromium system libraries that are not installed in this environment. The ActionRunView tests were run under happy-dom with a temporary config instead, and the project's browser-mode run is still to do.

- **Deployment completion hook in models**: job terminal transitions go through many models-layer paths (runner results, stops, cancels, needs-based skips), and the audit log lives in services. `UpdateRunJob` ends the job's deployment in the same transaction through `actions_model.OnDeploymentCompleted`, which services/actions sets in `init`. This keeps each completion to one write, whichever path ended the job (T040).
- **Completion for every deployment that ends**: `actions:environment:deployment:complete` is recorded once per deployment when its job reaches a final status, including deployments approved without reviewers, which have no start event because start is only recorded when a deployment waits (T040). A rejected deployment also gets one complete event, with result `failure`, and keeps status `rejected` (T040).
- **Final deployment status**: an approved deployment becomes `completed` when its job ends. A held deployment, or one whose job is cancelled, ends as `cancelled`. The old cancel-only recording in services/actions/cancel.go is replaced by the hook, so the cancel path still records one event with result `cancelled` (T040).
- **Start actor is the trigger user**: a push or re-run has no request user in context, so the start event names the run's trigger user as actor (T040).
- **Environment-level events omit commit**: create, update and secret events have no commit, so the audit test checks commit only on deployment events (T039).
- **History page without filters**: the environment page lists the latest 20 deployments for that environment, with no status filter or pagination. The API supports `environment`, `status` and paging (T041, T042).
- **Unknown status in the API returns 400**: the filter accepts only the five statuses in contracts/api.md (T042).
- **Swagger output not regenerated**: the new list and get routes have swagger annotations and a `DeploymentList` response, and the generated output stays with T062 (T042).

- **Batch skip reasons**: a batch reports `not_found` and `wrong_environment` for IDs it cannot resolve to the environment, `not_waiting` when the deployment is no longer waiting, and the FR-011 to FR-013 refusal codes (`trigger_user`, `no_write_access`, `not_reviewer`, `fork_pull_request`) (T044, T049).
- **Batch is not one transaction**: each deployment goes through the single-deployment decision, so each commits, audits and emits on its own. An unexpected error part way fails the request, and the decisions made before it stay recorded (T044).
- **Repeated decision in a batch counts as approved**: a reviewer's earlier decision on the same deployment is a no-op, as for single decisions, and is listed in `approved` (T044).
- **Web batch uses the same result shape for reject**: the reject response reuses `approved` for the rejected IDs, and the page works out which rows were applied from `skipped` (T046, T047).
- **Previous successful deployment**: the base commit is the newest `completed` deployment of the environment whose job succeeded. A `completed` deployment can also end with a failed job, which is not a successful deployment (T045).
- **Changes shown as a file list**: the diff lists the changed file paths between the two commits, not patch text, to keep the review page short (T045).
- **Deployments page reachable by write-access reviewers**: the page and its batch POSTs sit under the repository actions routes, which require write access for POST. The settings routes require admin, and FR-011 lets write-access reviewers decide (T046).
- **Template path**: the page template stays at `templates/repo/settings/environment_deployments.tmpl` as T046 names it, but it renders with the repository header, not the settings layout (T046).
- **Swagger regenerated now**: AGENTS.md requires `make generate-swagger` after API changes, so the generated output includes the batch route and the earlier routes from Phases 2 to 5. This brings forward the regeneration planned in T062 (T049).
- **Wait-only decision supersedes the note above**: T053 sets `wait_until` when the job is inserted, so a wait-only job no longer waits for the timer to exist (T053).
- **Wait starts at creation when no reviewers are needed**: a Blocked job does not kick the job emitter after commit, so `insertDeployment` evaluates a waiting deployment once. With reviewers the evaluation returns early because the approvals are not in yet (T053).
- **Branch policy at creation and pickup, not in the approval path**: `jobDeploymentFor` refuses a disallowed ref when the job is inserted, which covers every run and re-run (insert, matrix, rerun). The pickup check refuses a run whose policy changed while it waited, before any secret is read. A check inside the approval transition could not fail the job cleanly, because that path runs in the emitter and in decisions (T055).
- **Refs that are neither branch nor tag**: a pull request ref (`refs/pull/N/merge`) is refused when either pattern list is set, and allowed when both are empty (T055).
- **Tag runs and branch-only policies**: an empty `tag_patterns` allows any tag even when `branch_patterns` is set, following the data model's per-list rule. The spec edge case "Tags are matched by the same rule as branches" could instead require a tag-triggered run to pass the branch list. This needs a product decision (T055).
- **Matrix siblings fail alone**: a sibling whose environment is missing or refuses its ref is inserted as failed with the reason. Before, the error aborted the whole expansion, which the emitter retries (T055).
- **Failed pickup ends the deployment as completed**: the job failure ends an approved deployment through the existing completion path, as `completed` with result `failure`. No status is added (T055).
- **Web edit form**: wait minutes is a number input. Patterns are one per line and blank lines are dropped. Invalid values fail the model check and return 400. Reviewers are not editable in the web form, and saving keeps them (T056).
- **Integration test changes policy instead of adding a second branch**: a second branch needs a second workflow write, which took the test past 2 s on the loaded machine. The disallowed run is a push on the default branch under a policy that excludes it. The policy is then widened and the workflow dispatched on the same ref (T052).
- **Timer task label**: `admin.dashboard.actions_environment_timers` is added to en-US for the admin dashboard (T054).

### Open Items Outside the Tasks

- Security review of FR-012 (no self-approval) and FR-018 (fork pull requests) must complete before the 22 January 2027 feature freeze (spec Assumptions). This is a human review, not a task.
- The tracking issue in the PRD (go-gitea/gitea#19700) must be confirmed by the product owner (spec Assumptions).

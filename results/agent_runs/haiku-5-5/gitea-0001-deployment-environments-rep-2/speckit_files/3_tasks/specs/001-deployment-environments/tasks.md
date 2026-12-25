---

description: "Task list for Deployment Environments & Approval Gates"

---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included, as plan.md's Testing section and project structure require (unit tests beside code, `tests/integration/actions_environment_test.go`, `tests/e2e/actions-environment.test.e2e.ts`, migration test). The spec does not request TDD, so no test-first ordering is enforced.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. Stories marked 1.28 (US1 to US6) form the first release. Stories marked 1.29 (US7 to US9) follow in the next release.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Include exact file paths in descriptions
- Constrained fields cite `data-model.md` and `Table.field`

## Path Conventions

Single Go server with a Vue/TypeScript frontend, at repository root: `models/`, `modelmigration/`, `modules/`, `services/`, `routers/`, `templates/`, `web_src/`, `options/locale/`, `tests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag and audit vocabulary that every later phase uses

- [ ] T001 Add an `ENVIRONMENTS` bool (default `false`) to the `Actions` struct and its loader in modules/setting/actions.go, and document `[actions] ENVIRONMENTS` in custom/conf/app.example.ini (FR-043, research D14)
- [ ] T002 [P] Register the 15 `actions:environment:*` audit events in models/audit/action.go with the messages in specs/001-deployment-environments/contracts/audit-events.md (FR-036, FR-038, D10)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, shared structs, and the pure rule function that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Create migration modelmigration/v29/v370.go (the next number after v369 in the existing v29 directory): tables `action_environment`, `action_environment_reviewer`, `action_deployment`, `action_deployment_approval`, `action_gate_result` (1.29 columns included so no second migration is needed, D15), and `environment_id BIGINT NOT NULL DEFAULT 0` on `action_secret` and `action_variable` with the updated unique keys (data-model.md, Existing tables changed and New tables)
- [ ] T004 [P] Add migration test modelmigration/v29/v370_test.go covering the new tables, the `environment_id` columns, and existing rows defaulting to `0`; run `make test-migration` (data-model.md, Existing tables changed)
- [ ] T005 [P] Create models/actions/environment.go with the `ActionEnvironment` struct, registered with `db.RegisterModel`, and CRUD helpers. Enforce `action_environment.name` (non-empty, no leading or trailing whitespace, unique per `repo_id`), `action_environment.required_approvals` (≥ 1), `action_environment.wait_timer_minutes` (0 to 43200), and `action_environment.branch_policy` (non-empty entries, each valid for `path.Match`) (data-model.md, Validation rules)
- [ ] T006 [P] Create models/actions/environment_reviewer.go with `ActionEnvironmentReviewer` and insert, list and delete helpers. Enforce that exactly one of `action_environment_reviewer.user_id` and `team_id` is set, and that each user and team appears once per environment (data-model.md, action_environment_reviewer)
- [ ] T007 [P] Create models/actions/deployment.go with `ActionDeployment` and the status constants `awaiting_approval`, `rejected`, `cancelled`, `running`, `succeeded`, `failed`, `released`, stored as int. Add lookups by job and by (`environment_id`, `commit_sha`, status) for the re-run rule. Enforce `action_deployment.status` and `action_deployment.commit_sha` (data-model.md, action_deployment)
- [ ] T008 [P] Create models/actions/deployment_approval.go with `ActionDeploymentApproval`. Enforce unique (`deployment_id`, `reviewer_id`) and `action_deployment_approval.revoked` defaulting to false. A duplicate insert returns the existing row (data-model.md, action_deployment_approval; FR-014)
- [ ] T009 [P] Add `environment_id` to the `Secret` struct in models/secret/secret.go, with per-environment name uniqueness and environment-aware find and insert helpers. Enforce `action_secret.environment_id` default `0` (data-model.md, action_secret)
- [ ] T010 [P] Add `environment_id` to `ActionVariable` in models/actions/variable.go with the same uniqueness rule and environment-aware find helpers. Enforce `action_variable.environment_id` default `0` (data-model.md, action_variable)
- [ ] T011 [P] Create shared API structs in modules/structs/actions_environment.go: `Environment`, `EnvironmentReviewer`, `CreateEnvironmentOption`, `EditEnvironmentOption`, `ApproveDeploymentsOption`, `DeploymentApprovalResult`, and the deployment history item, following contracts/rest-api.md. No struct may carry a secret value. Register the option structs in routers/api/v1/swagger/options.go
- [ ] T012 Create the pure rule evaluation in services/actions/deployment.go. It takes the deployment state and returns the next state, checking in order: environment exists, fork refusal, branch policy, distinct eligible approvals ≥ N, wait timer elapsed. It has no database access (plan.md Constraints; research D5)
- [ ] T013 Add unit tests in services/actions/deployment_test.go for T012: quorum counts distinct reviewers only, zero timer releases immediately, empty branch policy allows all, and a disallowed branch is refused (FR-014, FR-019, FR-020)
- [ ] T014 Gate the environment route group on `[actions] ENVIRONMENTS` in routers/api/v1/api.go and routers/web/web.go so it returns 404 when the flag is off (contracts/rest-api.md, D14, FR-043)

**Checkpoint**: Foundation ready. Schema, models, and the rule function exist. User story work can begin.

---

## Phase 3: User Story 1 - Environment-scoped secrets (Priority: P1, Release: 1.28) 🎯 MVP

**Goal**: A repository admin creates environments with their own secrets and variables. Only a job targeting an environment receives its values, and the environment value overrides a repository value of the same name.

**Independent Test**: Create two environments that each hold `DB_PASSWORD` with different values. Run a job per environment and a job with no environment. Each job sees only the value for its own environment, or none.

### Tests for User Story 1

- [ ] T015 [P] [US1] Add unit tests in models/secret/secret_test.go for `GetSecretsOfTask`: the environment value overrides the repository value (FR-006), a job without an environment gets no environment secret (FR-005), and a job targeting another environment gets none of its secrets (FR-005)
- [ ] T016 [P] [US1] Add an integration test in tests/integration/actions_environment_test.go: two environments with the same secret name, plus a job per environment and a job with none, each seeing only its own value (SC-001 scope; under 2s)

### Implementation for User Story 1

- [ ] T017 [US1] Implement environment create, update and delete in services/actions/environment.go, admin-only (FR-044). Reject a duplicate name (FR-002) and audit create, update and delete (contracts/audit-events.md; FR-001)
- [ ] T018 [US1] Implement environment secret and variable add and remove in services/actions/environment.go. Audit each with the name only, never the value (FR-003, FR-037; contracts/audit-events.md)
- [ ] T019 [US1] Overlay environment secrets in `GetSecretsOfTask` in models/secret/secret.go. Load them only for the job's environment and apply them last so they win (research D4; FR-004, FR-005, FR-006)
- [ ] T020 [US1] Overlay environment variables in `GetVariablesOfRun` in models/actions/variable.go the same way (research D4; FR-005, FR-006)
- [ ] T021 [US1] Read the job's `environment:` key from `ActionRunJob.WorkflowPayload` in services/actions/job_emitter.go. Fail the job before any step starts if the environment does not exist (FR-007) or the feature flag is off (FR-043). Pass the environment ID into secret and variable lookup
- [ ] T022 [US1] Add admin-only REST routes in routers/api/v1/repo/environment.go for environment CRUD and for environment secret and variable write and delete. List secret names only and never return a value (contracts/rest-api.md; FR-003, FR-040, FR-044). Register the routes in routers/api/v1/api.go
- [ ] T023 [US1] Add the environment settings list and edit form in routers/web/repo/setting/environments.go and templates/repo/settings/environments/. Show secret names only. Register the routes in routers/web/web.go and add English strings to options/locale/locale_en-US.json. Read docs/guidelines-frontend.md and docs/guidelines-refactoring.md first, if the frontend is touched beyond templates
- [ ] T024 [P] [US1] Add an e2e test in tests/e2e/actions-environment.test.e2e.ts: create an environment, add a secret name, and confirm the value is never shown. Under 4s; use semantic locators

**Checkpoint**: User Story 1 works on its own. Environment secrets are isolated per environment and never shown after save.

---

## Phase 4: User Story 2 - Required-reviewer approval (Priority: P1, Release: 1.28)

**Goal**: An environment requires N distinct eligible reviewers to approve a held run. The trigger user cannot approve, and approvals from users without write access are refused.

**Independent Test**: Configure an environment with two required approvers and a count of two. Trigger a run. Confirm it waits, that approvals from two distinct eligible reviewers let it proceed, and that a single approver does not.

### Tests for User Story 2

- [ ] T025 [P] [US2] Add unit tests in services/actions/deployment_test.go for `CheckDeploymentApproval`: trigger user refused, user without write refused, approval after rejection or cancellation refused, duplicate approval counted once (FR-012, FR-013, FR-014)
- [ ] T026 [P] [US2] Add an integration test in tests/integration/actions_environment_test.go: a count of two needs two distinct approvers, a single approval does not release, self-approval is refused, and a read-only reviewer is refused (SC-005; under 2s)
- [ ] T027 [P] [US2] Add an e2e test in tests/e2e/actions-environment.test.e2e.ts: a held job shows an approve action on the run page, and approving releases it (SC-003; under 4s)

### Implementation for User Story 2

- [ ] T028 [US2] Implement reviewer eligibility in services/actions/environment.go: users with write access, and team members only when they have write access. Refuse a save when `action_environment.required_approvals` exceeds the eligible count (FR-009, FR-010, FR-012; data-model.md, action_environment.required_approvals)
- [ ] T029 [US2] Hold the job in services/actions/job_emitter.go when it reaches an environment whose rules are not met. Create or reuse the `ActionDeployment` row, keep `ActionRunJob` as `StatusBlocked`, bind `commit_sha` to the run's commit, set `awaiting_approval`, write `actions:environment:deployment:start`, and notify each reviewer through the existing Actions notification path (research D1, D2, D5; FR-011)
- [ ] T030 [US2] Implement `CheckDeploymentApproval` in services/actions/deployment.go, the only path that counts an approval. It refuses the trigger user (FR-013), users without write access (FR-012), and deployments not in `awaiting_approval`. It records an `ActionDeploymentApproval` with reviewer, decision, time and commit (FR-016), and writes `actions:environment:approval:approve` (research D7)
- [ ] T031 [US2] Implement rejection in services/actions/deployment.go: an eligible reviewer's rejection ends the deployment as `rejected`, the run ends rejected, the job never starts, and `actions:environment:approval:reject` is written (FR-015)
- [ ] T032 [US2] Make release run once in services/actions/deployment.go with a conditional update from `awaiting_approval` to `released`, and check the affected row count. Two simultaneous approvals must release the run exactly once (spec US2 scenario 6)
- [ ] T033 [US2] Revoke approvals from reviewers who are no longer eligible when the deployment is evaluated, and write `actions:environment:approval:revoke`. Set `action_deployment_approval.revoked` (data-model.md, action_deployment_approval.revoked; FR-036; spec edge case)
- [ ] T034 [US2] Cancel held deployments in services/actions/deployment.go when the run is cancelled, and when the environment is deleted. Discard pending approvals, end the deployment as `cancelled`, write `actions:environment:cancel`, and never deliver its secrets (spec edge cases; FR-036)
- [ ] T035 [US2] Compute the review material for a pending deployment in services/actions/deployment.go: the run's commit, the workflow, and the changes since the last successful deployment to that environment. If there is none, use the commits in the run (FR-017)
- [ ] T036 [US2] Route run approve and reject in routers/web/repo/actions/view.go and routers/web/web.go through `CheckDeploymentApproval`. Add the run-page approval panel in templates/repo/actions/ showing the material from T035 (FR-017, SC-003). Add English strings to options/locale/locale_en-US.json
- [ ] T037 [US2] Route API approve and reject through the same check in routers/api/v1/repo/actions_run.go, returning 403 with code `deployment_self_approval` for self-approval (contracts/rest-api.md; FR-041)
- [ ] T038 [US2] Make `ApproveRuns` in services/actions/approve.go call `CheckDeploymentApproval` for runs that hold an environment deployment, and leave the existing non-environment path unchanged (research, Findings; FR-045)

**Checkpoint**: User Stories 1 and 2 work. A held run waits for N approvals, and the approver is recorded.

---

## Phase 5: User Story 3 - Complete audit trail (Priority: P1, Release: 1.28)

**Goal**: An auditor can filter to `actions:environment` and find the start, every approval and rejection, and the completion of each deployment. Each entry names the actor, environment, repository, commit SHA and time. No entry can be edited or deleted through the product.

**Independent Test**: Run one approved deployment end to end. Confirm the audit log, filtered to the environment family, contains every FR-036 event for that run, each with the five required fields.

### Tests for User Story 3

- [ ] T039 [P] [US3] Add an integration test in tests/integration/actions_environment_test.go: after one approved deployment, the `actions:environment` filter returns start, approval and completion, each with actor, environment, repository, commit SHA and time (SC-002, SC-008; under 2s)
- [ ] T040 [P] [US3] Add an integration test in tests/integration/actions_environment_test.go: `PATCH` and `DELETE` on an audit entry are not routed in any product or API path (FR-039)

### Implementation for User Story 3

- [ ] T041 [US3] Write `actions:environment:deployment:complete` with the result, and set `action_deployment.finished_unix` and status `succeeded` or `failed`, when a deployment job finishes, in services/actions/task.go (FR-036, FR-042)
- [ ] T042 [US3] Add the environment scope to models/audit/scopes.go and services/audit so every environment event carries environment, repository, commit SHA and actor (FR-037; research D10)
- [ ] T043 [US3] Include the `actions:environment` family in the audit filter in routers/web/repo/setting/audit.go and templates/repo/settings/audit_logs.tmpl (FR-038)
- [ ] T044 [US3] Add the deployment history routes in routers/api/v1/repo/deployment.go: `GET /repos/{owner}/{repo}/deployments` and `GET /repos/{owner}/{repo}/actions/runs/{run_id}/deployments`. Each item lists commit, environment, approvers and result. Read access follows the repository read permission. Register in routers/api/v1/api.go (contracts/rest-api.md; FR-040, FR-042)
- [ ] T045 [US3] Verify that no audit entry is editable or deletable through any product or API route, and remove any route that would allow it (FR-039)

**Checkpoint**: User Stories 1 to 3 work. An auditor can answer "who approved this and what did it deploy" from the log.

---

## Phase 6: User Story 4 - Wait timers and branch policies (Priority: P2, Release: 1.28)

**Goal**: An environment can hold a run for a wait timer after it arrives, even after approval. It can also restrict deployments to matching branches or tags. A disallowed branch fails before any step starts.

**Independent Test**: Configure a 10-minute timer on an environment with an approval. Confirm the run does not start before the timer elapses even once approved. Configure a branch policy and confirm a run from a disallowed branch is refused.

### Tests for User Story 4

- [ ] T046 [P] [US4] Add unit tests in services/actions/deployment_test.go: a run with an approval still waits for the timer (FR-019), a zero timer releases at once (spec edge case), an exact name and a glob match, and a disallowed ref is refused (FR-020, FR-021)
- [ ] T047 [P] [US4] Add an integration test in tests/integration/actions_environment_test.go: the run does not release before the timer elapses, using a controlled clock and not `sleep`, and a disallowed branch fails before any step (under 2s)

### Implementation for User Story 4

- [ ] T048 [US4] Store `action_deployment.wait_until_unix` when the deployment enters `awaiting_approval` in services/actions/deployment.go (research D9; FR-019)
- [ ] T049 [US4] Add a timer release task in services/cron/tasks_actions.go, run every minute. It releases deployments whose deadline has passed and whose approvals and branch policy are satisfied, using the shared evaluation in services/actions/deployment.go (research D9; SC-007)
- [ ] T050 [US4] Enforce the branch and tag policy in services/actions/deployment.go before the deployment waits. A disallowed ref fails the job before any step, with a message naming the ref and the policy. Empty `action_environment.branch_policy` allows all (FR-020, FR-021; data-model.md, action_environment.branch_policy)
- [ ] T051 [US4] Accept `wait_timer_minutes` and `branch_policy` in routers/api/v1/repo/environment.go and the web form in routers/web/repo/setting/environments.go. Return 400 for an out-of-range timer or invalid glob. Validate against `action_environment.wait_timer_minutes` and `action_environment.branch_policy` (contracts/rest-api.md; FR-019, FR-020)

**Checkpoint**: User Stories 1 to 4 work. Timers hold runs and branch policies refuse them early.

---

## Phase 7: User Story 5 - Re-runs and batch approval (Priority: P2, Release: 1.28)

**Goal**: A failed deployment job can be re-run without a new approval for the same environment and commit, but the current branch policy still applies. Reviewers can approve several pending runs in one action.

**Independent Test**: Approve a run, let its job fail, and re-run the job. Confirm it starts without a new approval request. Separately, create five pending runs, approve them in one action, and confirm five approval records exist.

### Tests for User Story 5

- [ ] T052 [P] [US5] Add unit tests in services/actions/rerun_test.go: a re-run of an approved failed deployment for the same commit skips approval and timer, a re-run after the branch policy excludes the branch is refused, and a rejected or cancelled deployment never becomes approved (FR-022, FR-023, FR-024)
- [ ] T053 [P] [US5] Add an integration test in tests/integration/actions_environment_test.go: a failed approved job re-runs without a new request (SC-006), and a batch of five runs writes five approval records while skipping one the approver triggered (FR-018; under 2s)

### Implementation for User Story 5

- [ ] T054 [US5] Apply the re-run rule in services/actions/rerun.go and services/actions/job_emitter.go. An approved deployment for the same `environment_id` and `commit_sha` moves straight to `released`. The branch policy is still evaluated. Rejected and cancelled deployments are never released (research D8; FR-022, FR-023, FR-024; data-model.md, action_deployment.commit_sha)
- [ ] T055 [US5] Implement batch approval in services/actions/deployment.go: run each requested run through `CheckDeploymentApproval`, and return per run `approved`, `skipped` with `triggered_by_approver`, or `refused` with its reason (FR-018; contracts/rest-api.md)
- [ ] T056 [US5] Add `POST /repos/{owner}/{repo}/environments/{name}/deployments/approve` in routers/api/v1/repo/environment.go. Return per-run results as in contracts/rest-api.md (FR-018, FR-041)
- [ ] T057 [US5] Add the environment page in routers/web/repo/setting/environments.go and templates/repo/settings/environments/. It lists pending deployments with their commit and changes, and approves several in one action by calling the service in T055 (FR-017, FR-018; SC-004). Add English strings to options/locale/locale_en-US.json

**Checkpoint**: User Stories 1 to 5 work. Re-runs keep approval, and batch approval works.

---

## Phase 8: User Story 6 - No access for fork contributors (Priority: P2, Release: 1.28)

**Goal**: A job from a fork pull request that declares an environment fails before any step starts, and receives no environment secret. An approval granted through the fork-approval step does not grant environment access.

**Independent Test**: Open a pull request from a fork whose workflow targets an environment holding a known secret. Confirm the job fails before any step starts and the secret is never delivered.

### Tests for User Story 6

- [ ] T058 [P] [US6] Add a unit test in services/actions/job_emitter_test.go: a job with an environment in a fork pull request run fails before any step, including under `pull_request_target` (FR-025; research D6)
- [ ] T059 [P] [US6] Add an integration test in tests/integration/actions_environment_test.go: a fork run with an environment job gets no environment secret, and the fork-approval step does not release it (FR-025, FR-026, SC-005; under 2s)

### Implementation for User Story 6

- [ ] T060 [US6] Fail any job with an environment in a fork pull request run before any step, regardless of event, in services/actions/job_emitter.go (FR-025; research D6)
- [ ] T061 [US6] Skip environment overlay for fork runs in `GetSecretsOfTask` in models/secret/secret.go, so only the base tokens are delivered (FR-025)
- [ ] T062 [US6] Keep the existing fork-approval release in services/actions/approve.go from releasing environment deployments, and keep it from satisfying `CheckDeploymentApproval` (FR-026)

**Checkpoint**: User Stories 1 to 6 work. This completes the 1.28 scope.

---

## Phase 9: User Story 7 - External change-management gate (Priority: P3, Release: 1.29)

**Goal**: An environment can send a request to an external gate URL and hold the run until the gate calls back with an authenticated decision.

**Independent Test**: Point an environment's gate at a test receiver. Confirm the POST arrives with the expected fields. Send an authenticated approved callback and confirm the run proceeds. Repeat with a rejected decision and an unauthenticated callback.

### Tests for User Story 7

- [ ] T063 [P] [US7] Add unit tests in services/actions/gate_test.go: a credential is compared in constant time, a wrong or missing credential is refused, an unknown decision is refused, and a repeated identical callback changes nothing (FR-030, FR-031; research D13)
- [ ] T064 [P] [US7] Add an integration test in tests/integration/actions_environment_test.go: the gate receives one request, an approved callback releases the run, a rejected callback ends it, and an unauthenticated callback is refused, all within 10s of arrival (FR-028, FR-029, SC-010)

### Implementation for User Story 7

- [ ] T065 [US7] Add `PUT /repos/{owner}/{repo}/environments/{name}/gate` in routers/api/v1/repo/environment.go. Store `action_environment.gate_url`, and store `action_environment.gate_credential` encrypted with `secret_module.EncryptSecret`. Never return the credential (research D13; FR-027; data-model.md, action_environment.gate_credential)
- [ ] T066 [US7] Implement the outbound gate request in services/actions/gate.go: one POST with the Bearer header and the body in contracts/gate-callback.md, a 10-second timeout, and no retry. Check the host against `[webhook] ALLOWED_HOST_LIST` (research D12; FR-032). Record `action_gate_result.outcome` and write `actions:environment:gate:request` and `actions:environment:gate:result`, with `host_refused` for a refused host (FR-028, FR-032, FR-033)
- [ ] T067 [US7] Add the callback handler at `POST /-/deployments/callback` in routers/web/repo/actions/deployment_callback.go, registered in routers/web/web.go. It checks the credential in constant time, accepts `approved` or `rejected` only for a deployment in `awaiting_approval` on an external gate, and returns 204, 401, 404 or 409 as contracts/gate-callback.md specifies. It re-evaluates through `CheckDeploymentApproval` (research D7; FR-029, FR-030, FR-031; SC-010)
- [ ] T068 [US7] Let a repository admin or reviewer re-send a failed gate request, reject the run, or use break-glass, in routers/web/repo/actions/view.go and routers/api/v1/repo/actions_run.go (FR-033)

**Checkpoint**: User Story 7 works. External gates hold and release runs.

---

## Phase 10: User Story 8 - Break-glass during an incident (Priority: P3, Release: 1.29)

**Goal**: An instance administrator can force a held run to proceed with a stated reason. The action is audited.

**Independent Test**: Hold a run with a reviewer requirement and a wait timer. As an instance administrator, use break-glass with a reason. Confirm the run starts and the audit log holds the break-glass record with the reason. As a repository admin who is not an instance administrator, confirm the control is not offered.

### Tests for User Story 8

- [ ] T069 [P] [US8] Add unit tests in services/actions/deployment_test.go: an empty reason is refused (`action_deployment.break_glass_reason`), and a forced release bypasses the remaining gates, including the branch policy (FR-035)
- [ ] T070 [P] [US8] Add an integration test in tests/integration/actions_environment_test.go: an instance administrator with a reason proceeds, a non-administrator is refused, and an empty reason is refused (FR-034; under 2s)

### Implementation for User Story 8

- [ ] T071 [US8] Implement `BreakGlass` in services/actions/deployment.go. It requires an instance administrator (FR-034) and a non-empty reason, sets `action_deployment.break_glass_by` and `action_deployment.break_glass_reason`, releases the deployment, and writes `actions:environment:breakglass` with the reason (FR-035; data-model.md, action_deployment.break_glass_reason)
- [ ] T072 [US8] Show the break-glass control on a held run in routers/web/repo/actions/view.go and templates/repo/actions/, offered only to instance administrators, with a reason field. Register the route in routers/web/web.go and add English strings to options/locale/locale_en-US.json

**Checkpoint**: User Story 8 works. Break-glass is limited to instance administrators and is audited.

---

## Phase 11: User Story 9 - Shared environments (Priority: P3, Release: 1.29)

**Goal**: An organisation admin defines an environment once, and each repository in the organisation can target it. A repository's own environment with the same name takes precedence.

**Independent Test**: Define a shared environment at organisation level and confirm a repository in that organisation can target it. Trigger approved deployments and confirm the history lists each one with the required fields (the history itself is delivered in T044).

### Tests for User Story 9

- [ ] T073 [P] [US9] Add an integration test in tests/integration/actions_environment_test.go: a repository targets an organisation environment, and a repository environment with the same name takes precedence (FR-046; under 2s)

### Implementation for User Story 9

- [ ] T074 [US9] Support organisation-owned environments in models/actions/environment.go and services/actions/environment.go, using `action_environment.owner_id`. Resolve a repository environment first, then the shared one (FR-046; data-model.md, action_environment.owner_id)
- [ ] T075 [US9] Add organisation-admin routes for shared environments in routers/web/org/setting/ and routers/api/v1/org/org.go, limited to organisation admins (FR-046)

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, linting, documentation, and validation across all stories

- [ ] T076 Run `make generate-swagger` after the API changes in routers/api/v1/ and modules/structs/ (AGENTS.md)
- [ ] T077 [P] Write concise user-facing documentation for environments, approvals, and the `[actions] ENVIRONMENTS` setting in the existing Actions documentation under docs/. Skip implementation details (AGENTS.md)
- [ ] T078 [P] Run `make fmt`, then `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates` on the changed files. Fix causes rather than disabling linters (AGENTS.md)
- [ ] T079 Check every FR-036 event in contracts/audit-events.md is emitted by at least one code path and covered by a test (SC-008)
- [ ] T080 Run the 1.28 steps of specs/001-deployment-environments/quickstart.md (steps 1 to 6) on a local instance and record the outcome. Do not claim success for a step that was not run

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3+)**: All depend on Foundational
  - US1 delivers environment CRUD, the job hook, and secret delivery. US2 to US6 build on it, so they follow US1 in priority order.
  - US7 depends on US2 (held deployments and `CheckDeploymentApproval`).
  - US8 depends on US2 (held runs) and T049 (wait timer).
  - US9 depends on US1 (environment model) and is independent of US2 to US8.
- **Polish (Phase 12)**: Depends on the stories in scope for the release

### User Story Dependencies

- **US1 (P1, 1.28)**: After Foundational. The MVP.
- **US2 (P1, 1.28)**: After US1. Needs held runs and environment CRUD.
- **US3 (P1, 1.28)**: After US2. Its audit events come from US1 and US2 paths.
- **US4 (P2, 1.28)**: After US2. Timers and branch checks run in the same evaluation.
- **US5 (P2, 1.28)**: After US2 and US4. Re-run and batch use the approval and timer paths.
- **US6 (P2, 1.28)**: After US2. Fork refusal sits in the job emitter from US1 and US2.
- **US7 (P3, 1.29)**: After US2.
- **US8 (P3, 1.29)**: After US2 and US4.
- **US9 (P3, 1.29)**: After US1.

### Within Each User Story

- Tests first where listed. Models before services. Services before routes and UI. Story complete before the next priority.

### Parallel Opportunities

- Setup: T001 and T002 touch different files and run in parallel.
- Foundational: T004 to T011 are different files and run in parallel after T003.
- Each story's tests run in parallel.
- After US2, US4 and US6 can proceed in parallel, since they touch different functions.
- US7, US8 and US9 can proceed in parallel after their dependencies.

---

## Parallel Example: User Story 2

```bash
# Tests for User Story 2 together:
Task: "Unit tests for CheckDeploymentApproval in services/actions/deployment_test.go" (T025)
Task: "Integration test for quorum and refusals in tests/integration/actions_environment_test.go" (T026)
Task: "E2E approve test in tests/e2e/actions-environment.test.e2e.ts" (T027)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: confirm secret isolation (T015, T016, T024)

US1 alone gives secret isolation but no approval gate. The gate-relevant MVP for the 1.28 pilot is US1 to US3 (the three P1 stories).

### Incremental Delivery (1.28)

1. Setup + Foundational
2. US1 → secret isolation
3. US2 → approval gate
4. US3 → audit trail
5. US4 to US6 → timers, branch policy, re-run and batch approval, fork refusal
6. Polish

### Release 1.29

US7 → US8 → US9 once 1.28 is stable.

---

## Notes

- Scope risk: the spec and plan both flag that US1 to US6 is large for the freeze on 22 January 2027. Suggested cut, from plan.md: move US5 batch approval and the history panel out first. Do not cut without a product decision.
- Tracking issue: the spec cites go-gitea/gitea#19700, which plan.md records as an unrelated closed issue. The product owner must supply the correct URL before any PR references it.
- Retention: `DeleteOldEvents` can remove audit rows past the retention age (research D11). This needs security review sign-off and has no task here.
- Migration number: plan.md assumed a new `v30` directory. The repo's latest migration is `modelmigration/v29/v369.go`, so this plan uses `modelmigration/v29/v370.go` (T003).
- Decision recorded during task generation: history API (FR-042) is placed in US3 (T044) because research D15 and plan.md item 10 put it in 1.28. The spec lists it under US9 as well, and US9 only verifies it.
- Decision recorded during task generation: fork `pull_request_target` runs are refused for environment jobs (T060), following research D6.
- Each task that writes a constrained field cites `data-model.md` and its `Table.field` in the task description.

---

description: "Task list for Deployment Environments & Approval Gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, external-gate.md, audit-events.md), quickstart.md

**Tests**: The plan (Testing, R18) and quickstart call for unit and integration tests, so they are included. Per `AGENTS.md` they are kept few and fast: unit tests for isolated logic, integration tests for the SC-002 unauthorised-attempt matrix and for secret isolation. Extend existing test files where possible.

**Organization**: Tasks are grouped by user story. Priorities follow spec.md (P1: US1–US3, P2: US4–US6, P3: US7–US10).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US10)
- Paths are relative to the repository root. All new `.go` files get a 2026 copyright header. Run `make fmt` after `.go` edits.
- "data-model.md `Entity.field`" means the task implements the constraints of that field as defined there. They are not repeated here.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature switch and scaffolding

- [ ] T001 Add the `ENVIRONMENTS_ENABLED` setting (default false, FR-007) to the `[actions]` section in `modules/setting/actions.go`, and document it in `custom/conf/app.example.ini` or the config cheat sheet if the other `[actions]` keys are listed there
- [ ] T002 [P] Create the empty package `services/actions/environment/` with a `doc`-level file `environment.go` (2026 header) that exposes `Enabled()` reading the setting from T001
- [ ] T003 [P] Add locale keys for environments, deployments, approval states and error messages to `options/locale/locale_en-US.json` (only this locale file). Extend the file as later tasks need keys.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, job parsing, audit actions and the gate-evaluator skeleton. No user story can start before this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Write migration `modelmigration/v29/v370.go` (number 370) creating `action_environment`, `action_environment_reviewer`, `action_deployment`, `action_deployment_decision`, `action_deployment_override` and `action_deployment_gate`, and adding indexed `environment_id` (default 0) to `secret` and `action_variable` with the unique key (`owner_id`, `repo_id`, `environment_id`, `name`). Fields and constraints per data-model.md; register the migration in the v29 list. Add `modelmigration/v29/v370_test.go` following `v369_test.go`.
- [ ] T005 [P] Create `models/actions/environment.go` with `Environment` (data-model.md `Environment.RepoID`, `Environment.OwnerID`, `Environment.Name`, `Environment.LowerName`, `Environment.URL`, `Environment.RequiredApprovals`, `Environment.WaitTimerMinutes`, `Environment.RefPolicies`, `Environment.GateURL`) and `EnvironmentReviewer` (data-model.md `EnvironmentReviewer.UserID`, `EnvironmentReviewer.TeamID`), registered with `db.RegisterModel`. Include name validation (data-model.md Validation rules), CRUD, case-insensitive lookup by scope, and `Resolve(repo, name)` (repository first, then owner organisation, R3).
- [ ] T006 [P] Create `models/actions/deployment.go` with `Deployment` (data-model.md `Deployment.Status`, `Deployment.TimerEndsUnix`, `Deployment.ReusedFromID`, `Deployment.WorkflowHash`, `Deployment.CommitSHA`), `DeploymentDecision` (data-model.md `DeploymentDecision.Kind`, `DeploymentDecision.Counted`), `DeploymentOverride` (data-model.md `DeploymentOverride.Reason`, `DeploymentOverride.BypassedGates`) and `GateRequest` (data-model.md `GateRequest.TokenHash`, `GateRequest.Decision`), with status constants, finders and the state-transition helper enforcing the data-model.md transitions.
- [ ] T007 [P] Add `environment:*` audit actions from `contracts/audit-events.md` with `define(...)` in `models/audit/action.go`, and add `models/audit/scopes.go` helpers only if org scope needs one.
- [ ] T008 [P] Scope secrets by environment: add `EnvironmentID` to `models/secret/secret.go` and make every existing finder, lister and the `GetSecretsOfTask` merge filter `environment_id = 0` (R2 note). Add a unit test in `models/secret/secret_test.go` proving environment rows never appear in repo or org lists.
- [ ] T009 [P] Scope variables by environment: add `EnvironmentID` to `models/actions/variable.go` with the same `environment_id = 0` filtering of existing finders. Add a unit test next to it.
- [ ] T010 [P] Parse the job `environment:` key (string or `{name, url}` map) in `modules/actions/jobparser/`, with a unit test. The URL must be `http`/`https` (data-model.md `Environment.URL`).
- [ ] T011 Store the evaluated environment name and URL on `ActionRunJob` when jobs are created (add columns in `modelmigration/v29/v370.go` and the model in `models/actions/run_job.go`), using the `github`/`inputs`/`vars` evaluator (R4).
- [ ] T012 Create the gate evaluator skeleton in `services/actions/environment/evaluate.go`: `Evaluate(ctx, job) (Result, error)` returning released, held (with unsatisfied rules) or failed (unresolved name, feature disabled, refused). Creates the `Deployment` row on first evaluation and writes `environment:deployment:start`. Includes unit tests as a pure function over loaded structs (R18).
- [ ] T013 Hook the evaluator into `services/actions/job_emitter.go`: a blocked job with an environment is promoted to waiting only when `Evaluate` returns released; unresolved environment or disabled feature fails the job with a message and creates no task (FR-006, FR-007, R1, R3). Jobs without an environment follow the unchanged path (SC-009).
- [ ] T014 Add reusable audit-writing helpers in `services/actions/environment/audit.go` that copy names, SHAs and user names at write time and never include secret values or credentials (R12, FR-043).

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Environment-scoped secrets (Priority: P1) 🎯 MVP

**Goal**: Environments with secrets and variables, delivered only to jobs that declare them, with unprotected environments starting at once.

**Independent Test**: Two environments with distinct secrets, one job per environment plus one without; each sees only its own values. An undefined environment name fails the job.

### Tests for User Story 1

- [ ] T015 [P] [US1] Integration test `tests/integration/actions_environment_test.go` (`TestActionsEnvironment`): secret isolation across `staging`, `production` and no environment, environment-over-repository precedence, unresolved name failing the job, feature-disabled failure, and values never readable back (SC-001, US1.1–US1.6)

### Implementation for User Story 1

- [ ] T016 [US1] Extend `GetSecretsOfTask` in `models/secret/secret.go` and the variable loader to merge environment secrets/variables last, only when the job's deployment is `released` or `released_override`, never for other jobs of the run (FR-004, FR-005, R2)
- [ ] T017 [P] [US1] Add service functions in `services/actions/environment/manage.go` to create, update and delete an environment and to set, remove and list secrets and variables. Enforce the data-model.md `Environment.Name` and `Environment.URL` rules, immutable names, and the org-name reservation (FR-001, FR-002, FR-003). Delete cancels pending deployments first (R13). Write the matching `environment:create|update|delete|secret:*|variable:*` audit entries.
- [ ] T018 [P] [US1] Add the settings form in `services/forms/` for environment name, URL, secrets and variables
- [ ] T019 [US1] Add `routers/web/repo/setting/environments.go` (list, create, edit, delete, secret and variable endpoints) and register the routes behind the `ENVIRONMENTS_ENABLED` check and repo-admin permission in `routers/web/web.go`
- [ ] T020 [P] [US1] Add `templates/repo/settings/environments.tmpl` and `environments_edit.tmpl` showing secret names and last-updated times only, plus the sidebar link in `templates/repo/settings/navbar.tmpl`
- [ ] T021 [US1] Show the environment name and URL on the run and job page in `templates/repo/actions/` and `routers/web/repo/actions/view.go`

**Checkpoint**: US1 works alone. Unprotected environments deliver secrets, undefined ones fail.

---

## Phase 4: User Story 2 - Required-reviewer approval (Priority: P1)

**Goal**: Reviewers (users and teams) with a required count approve or reject a held deployment. Self-approval and duplicates are refused. Batch approval and notifications work.

**Independent Test**: One reviewer, another user triggers, reviewer approves and the job starts. The trigger user cannot approve.

### Tests for User Story 2

- [ ] T022 [P] [US2] Unit tests in `services/actions/environment/eligibility_test.go` for `EligibleReviewer`: team and direct dedupe, trigger user excluded, lost write access, existing decision, and threshold evaluation flagging `Counted=false`
- [ ] T023 [P] [US2] Extend `tests/integration/actions_environment_test.go` with the approval matrix: approve, reject, count 2 with one approval, self-approval, non-writer, double approval, batch with a skipped run, cancel or supersede closing the request (US2.1–US2.9, SC-002)

### Implementation for User Story 2

- [ ] T024 [US2] Implement `EligibleReviewer` and the threshold evaluation (re-check eligibility, flag ineligible decisions, write `environment:deployment:approval:ineligible`) in `services/actions/environment/eligibility.go` (R6, FR-021–FR-024). Validate data-model.md `Environment.RequiredApprovals` against distinct reviewer users on save in `services/actions/environment/manage.go`.
- [ ] T025 [US2] Implement `Approve`, `Reject` and `ApproveBatch` in `services/actions/environment/decision.go`. Each decision stores the commit SHA and workflow hash (data-model.md `DeploymentDecision.CommitSHA`, `DeploymentDecision.WorkflowHash`) and counts only if both match (FR-028, R7). Writes `environment:deployment:approve|reject`, and after a release re-queues the job emitter.
- [ ] T026 [US2] Extend `Evaluate` in `services/actions/environment/evaluate.go` with the required-approvals rule and a single eligible rejection ending the deployment as rejected
- [ ] T027 [P] [US2] Notify eligible reviewers via the existing notifier and mail path when a deployment becomes `awaiting` (FR-026, R16) in `services/notify` and `services/mailer`
- [ ] T028 [US2] Close pending deployments on run cancel and on supersession by hooking `CancelRun` and `CancelPreviousJobs` (`services/actions/`), writing `environment:deployment:cancel` (R13)
- [ ] T029 [US2] Add reviewer management (users and teams, count) to `routers/web/repo/setting/environments.go` and the edit template, writing `environment:reviewer:add|remove` and `environment:rule:update`
- [ ] T030 [US2] Add the web approve/reject endpoints `/{o}/{r}/actions/runs/{run}/deployments/{id}/approve|reject` and the environment-page batch approve in `routers/web/repo/actions/view.go`, calling the service from T025 (FR-027)
- [ ] T031 [P] [US2] Add the approval panel in `templates/repo/actions/` showing commit, workflow, diff since the last successful deployment (or the full commit) and the decision buttons, plus the batch-select view on the environment page (FR-025, SC-005, SC-006)
- [ ] T032 [US2] Add the run-page notice for an unreachable required count with admin actions (edge case "reviewer removed mid-approval") in `routers/web/repo/actions/view.go` and its template

**Checkpoint**: US1 and US2 both work. Reviewer-gated deployments run.

---

## Phase 5: User Story 3 - Complete, tamper-evident audit trail (Priority: P1)

**Goal**: Every FR-040 event is in the audit log, filterable as the `environment` family, readable after referenced objects change, with no edit path.

**Independent Test**: Run one deployment through approval and completion and reconstruct who, what, when and outcome from the log alone.

### Tests for User Story 3

- [ ] T033 [P] [US3] Extend `tests/integration/actions_environment_test.go` to follow one deployment through the `environment` filter, delete the environment and a reviewer afterwards and confirm old entries are unchanged, and check no entry contains a secret value (US3.1–US3.5)

### Implementation for User Story 3

- [ ] T034 [US3] Write `environment:deployment:complete` when the job result is known, mirroring the status into the deployment (`in_progress`, `succeeded`, `failed`) from the job-status update path in `services/actions/`
- [ ] T035 [US3] Audit-review pass: confirm every action in `contracts/audit-events.md` is emitted by a service function with actor, environment, repository, commit SHA, outcome and copied names, and that deletion of the environment, user or repository does not alter entries. Fix gaps in `services/actions/environment/`.
- [ ] T036 [US3] Confirm no edit or delete path exists for environment events in `routers/` and `services/audit`. Add a code comment documenting the operator-level retention cron as the only exception (R12).

**Checkpoint**: P1 complete (first-release core except timers and policies).

---

## Phase 6: User Story 4 - Wait timers and branch policies (Priority: P2)

**Goal**: Ref policy refuses disallowed refs before approval. A wait timer runs in parallel with the other rules.

**Independent Test**: A short timer and a branch pattern. An allowed ref waits for the timer. A disallowed ref is refused immediately.

### Tests for User Story 4

- [ ] T037 [P] [US4] Unit tests in `services/actions/environment/policy_test.go` for exact and glob branch and tag matching, empty policy meaning any ref, and timer satisfaction
- [ ] T038 [P] [US4] Extend `tests/integration/actions_environment_test.go`: refused deployment never reaches approval, timer plus approval in either order, feature-branch workflow naming `production` still bound by policy (US4.1–US4.5)

### Implementation for User Story 4

- [ ] T039 [US4] Implement ref-policy matching in `services/actions/environment/policy.go` against `run.Ref` using the existing protected-branch glob library, validating `Environment.RefPolicies` as in data-model.md (FR-013, R5)
- [ ] T040 [US4] In `Evaluate`, run the policy check first: a violation creates the deployment as `refused` with the policy name in `StatusReason`, fails the job, and writes `environment:deployment:refused` (FR-013). Set `TimerEndsUnix` at creation from data-model.md `Environment.WaitTimerMinutes` and treat the timer as a rule alongside approvals (FR-014).
- [ ] T041 [US4] Add the cron task in `services/cron/tasks_actions.go` (every minute) that re-queues the emitter for deployments whose timer has just ended (R8, SC-008)
- [ ] T042 [US4] Add timer and ref-policy fields to the settings form, handler and template (`services/forms/`, `routers/web/repo/setting/environments.go`, `templates/repo/settings/environments_edit.tmpl`), writing `environment:rule:update`

**Checkpoint**: Policies and timers enforced.

---

## Phase 7: User Story 5 - Untrusted triggers cannot use protected environments (Priority: P2)

**Goal**: Fork pull requests and actors without write access never receive environment secrets. Branch pushes by writers still go through the gates.

**Independent Test**: A fork pull request whose workflow names an environment with secrets gets no secret and the job does not run.

### Tests for User Story 5

- [ ] T043 [P] [US5] Extend `tests/integration/actions_environment_test.go`: fork PR (including `pull_request_target`) refused with no secret, writer pushing a workflow naming `production` blocked by gates and unable to self-approve, unprotected environment starting, first-time-contributor approval not counting (US5.1–US5.4)

### Implementation for User Story 5

- [ ] T044 [US5] In `Evaluate`, refuse deployments where `Run.IsForkPullRequest` or the trigger actor lacks write access, as `refused` with `environment:deployment:refused` (FR-020)
- [ ] T045 [US5] In the secret and variable merge (`models/secret/secret.go`, `models/actions/variable.go`), skip environment values for fork pull requests with no `pull_request_target` exception, and for actors without write access (R2)
- [ ] T046 [US5] Ensure the first-time-contributor run approval in `services/actions/` and `routers/web/repo/actions/view.go` creates no decision and that the environment gates run afterwards

**Checkpoint**: SC-002 untrusted-trigger cases pass.

---

## Phase 8: User Story 6 - Re-running a failed deployment (Priority: P2)

**Goal**: Safe reuse of approvals on re-run, with a new cycle whenever anything relevant changed.

**Independent Test**: Approve, fail, re-run unchanged (proceeds), then re-run with a new commit or changed workflow (needs approval).

### Tests for User Story 6

- [ ] T047 [P] [US6] Unit tests in `services/actions/environment/reuse_test.go` for reuse conditions: same commit and hash, 24 h cutoff from decision time, rejected or expired previous deployment, ineligible reused approver
- [ ] T048 [P] [US6] Extend `tests/integration/actions_environment_test.go` with the re-run scenarios (US6.1–US6.6)

### Implementation for User Story 6

- [ ] T049 [US6] Implement approval reuse in `services/actions/environment/reuse.go` (R9): find the latest released deployment of the same run and environment, reuse its counting decisions per FR-031 (set data-model.md `Deployment.ReusedFromID`, `DeploymentDecision.ReusedInto`), and write `environment:deployment:approval:reuse` naming the approvers
- [ ] T050 [US6] Hook reuse into `services/actions/rerun.go` and `Evaluate` so branch policy, reviewer eligibility, timer and gate are re-evaluated on every re-run (FR-032), and a re-run of a rejected or expired deployment always starts a fresh cycle
- [ ] T051 [US6] Ensure the re-running actor cannot supply approvals (self-approval rule uses the run's trigger user, US6.6) and show reuse on the run page in `templates/repo/actions/`

**Checkpoint**: P1 and P2 stories complete: the first release scope.

---

## Phase 9: User Story 7 - External approval gates (Priority: P3)

**Goal**: One notification to an external system and a single-use credential for its decision.

**Independent Test**: Configure a gate to a test receiver, trigger a run, report a decision with the credential, and see release or rejection.

### Tests for User Story 7

- [ ] T052 [P] [US7] Unit tests in `services/actions/environment/gate_test.go` for credential issue and hashing, single use, expiry, and a blocked address refused on save and on send
- [ ] T053 [P] [US7] Integration test in `tests/integration/actions_environment_gate_test.go`: valid approve and reject, missing, wrong, other-run, expired and replayed credentials all returning 404, send failure holding the run, and a flip after decision refused (US7.1–US7.8)

### Implementation for User Story 7

- [ ] T054 [US7] Implement send in `services/actions/environment/gate.go`: validate data-model.md `Environment.GateURL` on save, issue a 32-byte token stored only as a hash (data-model.md `GateRequest.TokenHash`), POST once with a 10 s timeout through `egress.NewWebhookPolicy().NewHTTPTransport()`, record `SendError`, and write `environment:gate:request` and `environment:gate:result` (FR-035–FR-039, R10, contracts/external-gate.md)
- [ ] T055 [US7] Add the callback handler `routers/api/actions/gate.go` and route `POST /api/actions/gate/{deployment_id}/decision`: Bearer credential, uniform 404 on every failure, 204 on success, first valid decision wins, failed attempts counted and audited without logging the credential
- [ ] T056 [US7] Extend `Evaluate` with the gate rule (approved only satisfies the gate, rejected ends the deployment) and run the send when a deployment reaches `awaiting`
- [ ] T057 [US7] Add an admin resend action (new credential, old one invalidated) and a gate status display on the run page in `routers/web/repo/actions/view.go` and `templates/repo/actions/`, plus the gate URL field in the settings form and template
- [ ] T058 [US7] Extend the cron expiry/gate handling in `services/cron/tasks_actions.go` so an unanswered gate leaves the deployment held until the 30-day expiry (US7.7)

**Checkpoint**: External gates work.

---

## Phase 10: User Story 8 - Shared organisation environments (Priority: P3)

**Goal**: Organisation owners define environments for all repositories of the organisation, which repository admins cannot weaken.

**Independent Test**: Define an organisation environment and check that a repository job inherits it, and that a repository environment of the same name is refused.

### Tests for User Story 8

- [ ] T059 [P] [US8] Integration test in `tests/integration/actions_environment_org_test.go`: inheritance of secrets and rules, same-name refusal in both directions, org change applying to pending runs, reviewer without write access on one repository refused (US8.1–US8.4)

### Implementation for User Story 8

- [ ] T060 [US8] Extend `services/actions/environment/manage.go` and `models/actions/environment.go` for owner-scoped environments, with the reservation check in both directions (FR-055), and org-scoped audit entries
- [ ] T061 [US8] Make `Resolve` and the secret/variable merge in `models/secret/secret.go` and `models/actions/variable.go` use org environment rows for member repositories, with reviewer write access checked per repository (R17)
- [ ] T062 [P] [US8] Add `routers/web/org/setting/environments.go`, its routes in `routers/web/web.go`, and org settings templates `templates/org/settings/environments*.tmpl` plus the navbar link
- [ ] T063 [US8] Show inherited org environments read-only in the repository environments page (`templates/repo/settings/environments.tmpl`)

**Checkpoint**: Org environments work.

---

## Phase 11: User Story 9 - Admin break-glass (Priority: P3)

**Goal**: Instance administrators can release one held run with a mandatory reason, recorded as an override and never as an approval.

**Independent Test**: Hold a run behind a reviewer, override as site admin, and check the job starts and the audit shows actor, reason and bypassed gates.

### Tests for User Story 9

- [ ] T064 [P] [US9] Extend `tests/integration/actions_environment_test.go`: override by site admin, refused for repo admin and org owner, empty reason refused, refused on a `refused` deployment or untrusted run, never counted for later runs, notification sent (US9.1–US9.6)

### Implementation for User Story 9

- [ ] T065 [US9] Implement `Override` in `services/actions/environment/override.go`: `IsAdmin` only, non-empty data-model.md `DeploymentOverride.Reason`, record `BypassedGates` (reviewer, timer and gate only), set `released_override`, store no decision, write `environment:deployment:override` (FR-050, FR-051, R11)
- [ ] T066 [US9] Notify repository admins and the run owner of an override through the existing notifier path in `services/notify` and `services/mailer`
- [ ] T067 [US9] Add the web endpoint and run-page control for break-glass (shown only to site admins) in `routers/web/repo/actions/view.go` and `templates/repo/actions/`, displaying "released by administrator override" in the run and history views

**Checkpoint**: Break-glass works.

---

## Phase 12: User Story 10 - Programmatic access (Priority: P3)

**Goal**: The REST API from `contracts/rest-api.md`, with the same permissions, rules and audit entries as the web UI.

**Independent Test**: List pending deployments, approve as an eligible reviewer, read history, then repeat as an ineligible user and a read-scope token.

### Tests for User Story 10

- [ ] T068 [P] [US10] Integration test `tests/integration/api_actions_environment_test.go` (`TestAPIActionsEnvironment`): environment CRUD parity and audit, approve/reject eligibility, read-scope token 403, non-reader 404, 409 for non-pending, history content, admin override and org endpoints (US10.1–US10.5)

### Implementation for User Story 10

- [ ] T069 [P] [US10] Add API structs in `modules/structs/environment.go` (environment, reviewer, ref policy, secret and variable names, deployment history, decision, batch result). Secrets are never serialised (data-model.md Validation rules).
- [ ] T070 [US10] Add `routers/api/v1/repo/environment.go` for environment, secret and variable endpoints calling the T017 services, with swagger comments
- [ ] T071 [US10] Add deployment history, pending list, approve, reject and batch approve handlers in `routers/api/v1/repo/deployment.go`, calling the T025 services and mapping errors to 403/404/409/422 (FR-060, FR-061)
- [ ] T072 [P] [US10] Add the org handlers in `routers/api/v1/org/environment.go` and the admin override handler in `routers/api/v1/admin/deployment.go` (`write:admin` scope)
- [ ] T073 [US10] Register all routes with token scopes and permission checks in `routers/api/v1/api.go`
- [ ] T074 [US10] Run `make generate-swagger` to update `templates/swagger/v1_json.tmpl`

**Checkpoint**: All user stories complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

- [ ] T075 [P] Add a SC-002 matrix test in `tests/integration/actions_environment_test.go` that runs every listed unauthorised attempt and asserts that no job starts, and a regression check that workflows without `environment:` behave unchanged (SC-009)
- [ ] T076 [P] Add user-facing docs for the setting, environments, reviewers and break-glass in the repository docs location only if user docs for Actions live in this repository, kept concise per `AGENTS.md`
- [ ] T077 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js` (if TS was touched) and fix findings without disabling linters
- [ ] T078 Run the quickstart.md manual scenarios and the automated checks, including `go test -run 'Environment|Deployment' ./models/actions/ ./models/secret/ ./services/actions/... ./modules/actions/jobparser/`, `make test-sqlite#TestActionsEnvironment` and `make test-sqlite#TestAPIActionsEnvironment`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup. Blocks all stories.
- **User Stories (Phase 3+)**: after Foundational.
- **Polish (Phase 13)**: after the desired stories.

### User Story Dependencies

- **US1 (P1)**: after Foundational. No story dependency.
- **US2 (P1)**: after Foundational. Uses US1's manage service and settings page (T017, T019) for reviewer management.
- **US3 (P1)**: after Foundational. Verifies events from US1/US2, so schedule it after them.
- **US4 (P2)**, **US5 (P2)**: after Foundational. Extend `Evaluate`, so merge after US2's T026.
- **US6 (P2)**: after US2 (needs decisions).
- **US7 (P3)**: after US2 (evaluator rules, run page).
- **US8 (P3)**: after US1 (manage service, settings UI).
- **US9 (P3)**: after US2.
- **US10 (P3)**: after the services it wraps (T017, T025, T065, and T060 for org routes).

### Within Each Story

- Tests are written first and must fail before implementation
- Models, then services, then handlers, then templates

### Parallel Opportunities

- Setup: T002 and T003
- Foundational: T005–T010 touch different files and run in parallel after T004
- Once Foundational is done, US1 and US4/US5 test and policy work (T037, T039, T044) can proceed in parallel. Tasks that edit `evaluate.go`, `routers/web/repo/actions/view.go` or `routers/web/repo/setting/environments.go` must be serialised.
- API structs (T069) can be written while earlier stories are in progress

## Parallel Example: Foundational

```text
Task: "T005 Create models/actions/environment.go"
Task: "T006 Create models/actions/deployment.go"
Task: "T007 Add audit actions in models/audit/action.go"
Task: "T008 Scope secrets in models/secret/secret.go"
Task: "T009 Scope variables in models/actions/variable.go"
Task: "T010 Parse environment key in modules/actions/jobparser/"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 and Phase 2
2. Phase 3 (US1), then stop and validate with T015
3. Because FR-007 keeps the feature off by default, this can be merged behind the setting

### Incremental Delivery

1. Setup and Foundational
2. US1 (secrets), then US2 (reviewers), then US3 (audit check): the P1 core
3. US4, US5, US6 complete the first release (P2)
4. US7, US8, US9, US10 follow as the P3 release, each independently testable
5. Polish last

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks
- Every secret or variable write records names only, never values
- Commit after each task or logical group using Conventional Commits and the trailer rules in `AGENTS.md`

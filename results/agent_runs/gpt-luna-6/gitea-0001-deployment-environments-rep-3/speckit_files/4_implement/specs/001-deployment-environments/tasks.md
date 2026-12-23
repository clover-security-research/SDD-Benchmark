---

description: "Task list for deployment environments and approval gates"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/actions-environments-api.md

**Tests**: No test tasks are included because the feature specification does not explicitly request them. Story phases include independent acceptance criteria.

**Organization**: Tasks are grouped by user story to enable incremental implementation and review.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because files and dependencies do not overlap
- **[Story]**: User story label from spec.md
- Tasks name the implementation paths from plan.md

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature switch that controls availability of the feature.

- [X] T001 Add the disabled-by-default `ENABLE_ENVIRONMENTS` setting to `modules/setting/actions.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define durable Actions environment and deployment records and register their schema before story work begins.

- [X] T002 [P] Add environment, reviewer, branch policy, secret, and variable models in `models/actions/environment.go`; implement the definitions and uniqueness rules for `ActionEnvironment.Name`, `ActionEnvironment.RepoID`, `ActionEnvironment.MinimumApprovalCount`, `ActionEnvironment.WaitDuration`, `ActionEnvironmentReviewer.EnvironmentID`, `ActionEnvironmentReviewer.PrincipalType`, `ActionEnvironmentReviewer.PrincipalID`, `ActionEnvironmentBranchPolicy.RefType`, `ActionEnvironmentBranchPolicy.Pattern`, `ActionEnvironmentSecret.EnvironmentID`, `ActionEnvironmentSecret.Name`, `ActionEnvironmentVariable.EnvironmentID`, and `ActionEnvironmentVariable.Name` from `data-model.md`
- [X] T003 [P] Add deployment attempt, review decision, and audit integrity state models in `models/actions/environment_deployment.go`; implement the identity and uniqueness rules for `ActionEnvironmentDeployment.RunJobID`, `ActionEnvironmentDeployment.RunAttemptID`, `ActionEnvironmentDeployment.EnvironmentID`, `ActionEnvironmentReview.DeploymentID`, `ActionEnvironmentReview.ReviewerID`, and `Environment audit integrity state.RepositoryID`, `Environment audit integrity state.EnvironmentID`, `Environment audit integrity state.SequenceNumber`, and `Environment audit integrity state.LatestEventDigest` in `data-model.md`
- [X] T004 Register all new Actions environment models and indexes in `modelmigration/v29/` and `modelmigration/migrations.go`, preserving deployment attempts and audit-chain state when an environment is deleted

**Checkpoint**: Feature configuration and persisted records are available; story implementation can begin.

---

## Phase 3: User Story 1 - Configure an environment (Priority: P1) 🎯 MVP

**Goal**: Repository administrators can manage repository environments, protection settings, secrets, and variables through the UI or authorized API clients.

**Independent Test**: With Actions and environments enabled, create and edit an environment through the UI and API, verify case-insensitive duplicate names are rejected, confirm protection settings and variable values persist, confirm secret listings expose metadata only, and verify non-admin configuration requests are denied.

### Implementation for User Story 1

- [X] T005 [US1] Implement environment and protection configuration validation and persistence in `services/actions/environment.go`, including non-empty, case-insensitively unique `ActionEnvironment.Name`, `ActionEnvironmentReviewer.PrincipalType` and `ActionEnvironmentReviewer.PrincipalID` resolution, positive `ActionEnvironment.MinimumApprovalCount` when reviewer protection is enabled, bounded whole-minute `ActionEnvironment.WaitDuration`, typed `ActionEnvironmentBranchPolicy.RefType` and `ActionEnvironmentBranchPolicy.Pattern` matching, and normalized unique `ActionEnvironmentSecret.Name` and `ActionEnvironmentVariable.Name` as defined in `data-model.md`
- [X] T006 [US1] Implement encrypted write-only secret CRUD and environment variable CRUD in `models/actions/environment.go` and `services/actions/environment.go`; implement `ActionEnvironmentSecret.EncryptedValue` and `ActionEnvironmentVariable.Value` from `data-model.md`; return secret metadata only and record only the secret name and operation, never its value
- [X] T007 [P] [US1] Add repository-admin REST handlers and route registration for environment configuration and secret/variable operations in `routers/api/v1/repo/action.go` and `routers/api/v1/api.go`, following `contracts/actions-environments-api.md` and keeping secret values out of all responses and errors
- [X] T008 [P] [US1] Add repository Actions environment settings handlers and templates for environment CRUD, protection rules, secret metadata, and variable editing in `routers/web/repo/setting/actions.go` and `templates/repo/settings/`
- [X] T009 [US1] Add environment settings interactions in `web_src/js/features/` for creating, editing, and deleting environments and managing values without displaying saved secret values
- [X] T010 [US1] Document `[actions] ENABLE_ENVIRONMENTS` and its default in `docs/content/administration/config-cheat-sheet.en-us.md`
- [X] T011 [US1] Add API schema annotations for environment configuration and value routes in `routers/api/v1/repo/action.go` and regenerate the API schema under `routers/api/v1/swagger/`

**Checkpoint**: Administrators can configure environments and values via supported interfaces, with secrets remaining write-only.

---

## Phase 4: User Story 2 - Gate a deployment job (Priority: P1)

**Goal**: A targeted job stays out of the runner queue and cannot receive environment values until its captured branch/tag, wait, and reviewer conditions pass.

**Independent Test**: Run a job targeting an open environment and a protected environment. Confirm open jobs proceed with scoped values, protected jobs remain pending without a runner task or environment values until every rule passes, and missing, disabled, deleted, rejected, or disallowed-ref targets fail closed. Confirm an approved failed-job rerun on the same commit and environment reuses its approval.

### Implementation for User Story 2

- [X] T012 [US2] Parse and persist the job-level environment name and optional workflow URL in `modules/actions/jobparser/model.go` and the Actions job model in `models/actions/run_job.go`, keeping environment values out of workflow-wide expression evaluation
- [X] T013 [US2] Implement durable deployment-attempt creation and immutable protection-policy snapshots in `services/actions/environment_deployment.go`, including `ActionEnvironmentDeployment.RunJobID`, `ActionEnvironmentDeployment.RunAttemptID`, `ActionEnvironmentDeployment.EnvironmentID`, `ActionEnvironmentDeployment.CommitSHA`, `ActionEnvironmentDeployment.SourceRef`, `ActionEnvironmentDeployment.RequestedAt`, `ActionEnvironmentDeployment.EligibleAt`, `ActionEnvironmentDeployment.PolicySnapshot`, and `ActionEnvironmentDeployment.Outcome` from `data-model.md`
- [X] T014 [US2] Evaluate environment existence, feature availability, typed branch/tag rules, wait duration, and required distinct approvals in `services/actions/environment_deployment.go`; reject missing, disabled, deleted, or disallowed targets before runner assignment and keep pending attempts persisted for scheduler re-evaluation
- [X] T015 [US2] Integrate gate evaluation with job readiness and Actions scheduling in `services/actions/job_emitter.go` and `models/actions/run_job_queue.go`, ensuring pending gates consume neither a runner nor an Actions concurrency slot
- [X] T016 [US2] Merge decrypted environment secrets and environment variables into the runner task only after gate release in `services/actions/task.go` and `models/actions/environment.go`; preserve environment-over-repository/org/instance variable precedence and existing fork pull request secret restrictions
- [X] T017 [US2] Finalize deployment outcomes and associate a same-commit, same-environment failed-job rerun with its prior approved attempt in `services/actions/environment_deployment.go`, preserving the captured policy and decisions

**Checkpoint**: Jobs receive environment values only after the server-side gate passes; fail-closed outcomes remain visible to the developer.

---

## Phase 5: User Story 3 - Review a pending deployment (Priority: P2)

**Goal**: Eligible reviewers can inspect deployment context and approve or reject individual or batched pending deployments through the run and environment views or authorized automation.

**Independent Test**: Queue multiple deployments and inspect commit, workflow, and changes since the last successful deployment (or the no-baseline state). Confirm eligible non-initiators with write access can approve distinct deployments once each, while initiators, non-reviewers, removed team members, and users without write access are refused; verify rejection blocks execution and decisions identify the authenticated actor.

### Implementation for User Story 3

- [X] T018 [US3] Implement review decision authorization and persistence in `services/actions/environment_deployment.go`, enforcing captured reviewer eligibility, current team membership, repository write access, initiator exclusion, `ActionEnvironmentReview.DeploymentID` plus `ActionEnvironmentReview.ReviewerID` uniqueness, and `ActionEnvironmentReview.Decision`, `ActionEnvironmentReview.DecisionTimestamp`, and `ActionEnvironmentReview.ReviewerUserID` from `data-model.md`
- [X] T019 [P] [US3] Add run-scoped pending deployment GET/POST handlers and routes in `routers/api/v1/repo/action.go` and `routers/api/v1/api.go`, supporting per-deployment decisions and per-item results for batched requests as specified in `contracts/actions-environments-api.md`
- [X] T020 [P] [US3] Add deployment review context retrieval in `services/actions/environment_deployment.go` for commit, workflow, and changes since the latest successful deployment to the environment, including the no-prior-success response
- [X] T021 [P] [US3] Add run-page review controls and pending deployment details in `routers/web/repo/actions/` and `templates/repo/actions/`
- [X] T022 [P] [US3] Add the environment-page pending deployment list and batch approval/rejection interactions in `routers/web/repo/setting/actions.go`, `templates/repo/settings/`, and `web_src/js/features/`

**Checkpoint**: Reviewers can make attributable decisions with the required context; rejected jobs remain blocked.

---

## Phase 6: User Story 4 - Verify deployment decisions (Priority: P2)

**Goal**: Operators can trace environment configuration and deployment outcomes through filterable, tamper-evident `actions:environment` audit records that never contain secret values.

**Independent Test**: Create and update an environment, change secret metadata, start and complete deployments, evaluate rules, and approve or reject attempts. Filter the repository audit log by `actions:environment` and verify actor/system, environment, repository, commit when applicable, timestamp, decision/result, and integrity; confirm secret values are absent and modified, missing, reordered, or truncated events are detected.

### Implementation for User Story 4

- [X] T023 [US4] Define `actions:environment` audit actions and canonical event fields in `models/audit/action.go`, including environment configuration, secret metadata, deployment start/completion, rule evaluation, approval, and rejection events
- [X] T024 [US4] Implement durable HMAC-SHA256 event chaining, atomic event/head persistence, chain verification, and retention protection in `services/audit/scoped.go` and `models/audit/`, implementing `Environment audit integrity state.RepositoryID`, `Environment audit integrity state.EnvironmentID`, `Environment audit integrity state.SequenceNumber`, and `Environment audit integrity state.LatestEventDigest` from `data-model.md`
- [X] T025 [US4] Record environment configuration and secret metadata events from `services/actions/environment.go` and `routers/api/v1/repo/action.go`, including `Audit record.Actor`, `Audit record.Repository`, `Audit record.Environment`, and `Audit record.Timestamp` from `data-model.md`, while excluding secret values and ciphertext
- [X] T026 [US4] Record deployment start, completion, each protection-rule decision, and approval/rejection events from `services/actions/environment_deployment.go`, retaining `Audit record.Actor`, `Audit record.Repository`, `Audit record.Environment`, `Audit record.CommitSHA`, `Audit record.Timestamp`, and `Audit record.Outcome` from `data-model.md`
- [X] T027 [US4] Expose environment audit events through the existing repository audit filters and views in `routers/web/shared/audit/`, including chain verification results without adding a complete deployment-history endpoint

**Checkpoint**: Environment events are searchable and tampering with their ordered audit chain is detectable.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Keep the feature documentation aligned with the delivered behavior and provide a repeatable acceptance walkthrough.

- [X] T028 Update `specs/001-deployment-environments/quickstart.md` to match the implemented settings, review flow, API routes, and audit verification behavior

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the disabled-by-default feature switch.
- **Foundational (Phase 2)**: T002 and T003 define persisted records; T004 registers their schema. All user stories depend on this phase.
- **User Stories**: US1 and US2 can proceed independently after Phase 2. US3 depends on US2 deployment attempts and gate state. US4 depends on the environment and deployment operations from US1, US2, and US3 so it can record their events.
- **Polish (Phase 7)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on other stories.
- **User Story 2 (P1)**: Starts after Phase 2; uses configured environments but can be validated with a seeded environment independently of US1 UI work.
- **User Story 3 (P2)**: Depends on US2's durable deployment attempts and pending gate state.
- **User Story 4 (P2)**: Integrates events emitted by US1, US2, and US3; audit chain implementation can proceed alongside story work after the shared audit action definitions are agreed.

### Parallel Opportunities

- T002 and T003 can be implemented in parallel; T004 follows both.
- After Phase 2, US1 and US2 can be implemented in parallel.
- Within US1, T007 and T008 can proceed in parallel after T005/T006; T009 follows the settings handlers/templates.
- Within US3, T019, T020, and T021 can proceed in parallel after T018; T022 can proceed with UI work once the pending deployment service contract is available.
- Within US4, T025 and T026 can proceed in parallel after T023/T024 because they instrument separate environment and deployment operations.

---

## Parallel Example: User Story 1

```text
After T005 and T006 are complete:
Task: T007 — Add repository-admin environment REST handlers in routers/api/v1/repo/action.go and routers/api/v1/api.go
Task: T008 — Add environment settings handlers and templates in routers/web/repo/setting/actions.go and templates/repo/settings/
```

## Parallel Example: User Story 3

```text
After T018 is complete:
Task: T019 — Add run-scoped pending deployment API handlers in routers/api/v1/repo/action.go and routers/api/v1/api.go
Task: T020 — Add review context retrieval in services/actions/environment_deployment.go
Task: T021 — Add run-page review controls in routers/web/repo/actions/ and templates/repo/actions/
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 to configure environments, values, and protection settings.
3. Verify US1's independent acceptance criteria through the UI and API.

### Incremental Delivery

1. Complete the feature switch and persistence foundation.
2. Deliver US1 so administrators can configure environments.
3. Deliver US2 so jobs enforce policies before runner assignment and receive values only after release.
4. Deliver US3 for informed review and batch decisions.
5. Deliver US4 for verifiable audit evidence across environment operations.
6. Update the quickstart after the desired stories are complete.

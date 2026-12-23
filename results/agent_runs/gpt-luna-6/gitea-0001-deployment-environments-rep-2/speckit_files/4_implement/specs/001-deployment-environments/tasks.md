---

description: "Task list for feature implementation"
---

# Tasks: Deployment Environments & Approval Gates

**Input**: Design documents from `/specs/001-deployment-environments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/environments-api.md

**Tests**: No test tasks are included because the feature specification does not explicitly request test tasks. Each story below defines an independent verification criterion.

**Organization**: Tasks are grouped by user story to enable independent implementation and review of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches separate files and has no dependency on incomplete tasks
- **[Story]**: User story identifier from spec.md
- Tasks name the implementation paths from plan.md and repository conventions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the separately controlled, disabled-by-default Actions environment feature setting.

- [X] T001 [P] Add `Actions.EnvironmentsEnabled` with a false default in `modules/setting/actions.go` and document `[actions] ENVIRONMENTS_ENABLED` in `custom/conf/app.example.ini`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Define shared persistence records and migrate the schema before story implementation.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [X] T002 [P] Define the environment, reviewer, ref-rule, secret, variable, deployment, review, job-target, and audit-integrity persistence records in `models/actions/environment.go`, `models/actions/run_job.go`, and `models/audit/environment_integrity.go`; align constrained fields with `data-model.md` citations for `ActionEnvironment.Name`, `ActionEnvironment.NormalizedName`, `ActionEnvironment.URL`, `ActionEnvironment.WaitDuration`, `ActionEnvironment.RequiredApprovals`, `ActionEnvironment.PolicyRevision`, `ActionEnvironmentReviewer.SubjectType`, `ActionEnvironmentReviewer.SubjectID`, `ActionEnvironmentRefRule.RefType`, `ActionEnvironmentRefRule.Pattern`, `ActionEnvironmentSecret.Name`, `ActionEnvironmentSecret.EncryptedData`, `ActionEnvironmentVariable.Name`, `ActionEnvironmentVariable.Data`, `ActionEnvironmentVariable.Description`, `ActionRunJob.EnvironmentName`, `ActionRunJob.Status`, `ActionEnvironmentDeployment.EnvironmentNameSnapshot`, `ActionEnvironmentDeployment.RunID`, `ActionEnvironmentDeployment.RunAttemptID`, `ActionEnvironmentDeployment.RunJobID`, `ActionEnvironmentDeployment.CommitSHA`, `ActionEnvironmentDeployment.RefType`, `ActionEnvironmentDeployment.FullRef`, `ActionEnvironmentDeployment.InitiatorID`, `ActionEnvironmentDeployment.PolicyRevision`, `ActionEnvironmentDeployment.WaitStartedUnix`, `ActionEnvironmentDeployment.WaitUntilUnix`, `ActionEnvironmentDeployment.State`, `ActionEnvironmentDeployment.ReusedFromDeploymentID`, `ActionEnvironmentReview.ActorID`, `ActionEnvironmentReview.Decision`, `Environment audit integrity state.next sequence`, `Environment audit integrity state.current digest`, and `Environment audit integrity state.HMAC signature`.
- [X] T003 Add migration `modelmigration/v29/v370.go` for the environment, reviewer, ref-rule, scoped-value, deployment, review, job-target, and repository audit-integrity tables and indexes; preserve deployment and audit history when an environment is deleted, as defined in `data-model.md`.

**Checkpoint**: Shared records and schema exist; story implementation can begin.

---

## Phase 3: User Story 1 - Scope deployment configuration and secrets (Priority: P1) 🎯 MVP

**Goal**: Administrators can configure repository environments and scoped values; environment-targeted jobs are denied or held until safe to dispatch.

**Independent Test**: Create staging and production environments with distinct values, target jobs at each, and verify that each receives only its own values after all gates pass. Verify unknown or disabled targets fail before runner task creation and receive no values; jobs without a target retain existing behavior.

### Implementation for User Story 1

- [X] T004 [US1] Parse job `environment` declarations as a string or an object with a name, evaluate supported name expressions before policy lookup, and persist the resolved target through `modules/actions/jobparser/model.go`, `modules/actions/jobparser/jobparser.go`, and `models/actions/run_job.go` (see `data-model.md: ActionRunJob.EnvironmentName`).
- [X] T005 [P] [US1] Implement repository environment create, read, update, and delete operations with case-insensitive name lookup, URL handling, and fail-closed deletion of pending attempts in `services/actions/environment.go` (see `data-model.md: ActionEnvironment.Name`, `ActionEnvironment.NormalizedName`, and `ActionEnvironment.URL`).
- [X] T006 [P] [US1] Implement environment-scoped secret encryption, write-only management, variable CRUD, and job-only value resolution in `models/secret/environment.go` and `services/actions/environment_values.go` (see `data-model.md: ActionEnvironmentSecret.Name`, `ActionEnvironmentSecret.EncryptedData`, `ActionEnvironmentVariable.Name`, `ActionEnvironmentVariable.Data`, and `ActionEnvironmentVariable.Description`).
- [X] T007 [US1] Gate runner task creation on the feature setting and configured environment, then release environment values only after authorization succeeds in `models/actions/task.go` and `services/actions/task.go`; preserve existing Actions and fork protections and existing behavior for jobs without a target.
- [X] T008 [US1] Implement repository environment and nested secret/variable REST handlers, request/response structs, authorization, pagination, and API route registration in `routers/api/v1/repo/environment.go`, `modules/structs/action_environment.go`, and `routers/api/v1/api.go`, following `contracts/environments-api.md`.
- [X] T009 [US1] Add repository environment settings and management forms in `routers/web/repo/setting/actions.go`, `routers/web/web.go`, and `templates/repo/settings/actions.tmpl`; call the same services and permission checks as the REST handlers.
- [X] T010 [US1] Add user-facing environment setting, secret, variable, and target-denial text to `options/locale/locale_en-US.json`.

**Checkpoint**: Environment CRUD and scoped value release work independently of reviewer, timer, or ref restrictions.

---

## Phase 4: User Story 2 - Review a protected deployment (Priority: P1)

**Goal**: Eligible reviewers can inspect, approve, reject, and batch-review pending deployments; only distinct current eligible approvals satisfy the configured quorum.

**Independent Test**: Configure two eligible reviewers, trigger a deployment, and verify it stays held after one approval, proceeds after a second distinct approval and all other gates, refuses self-approval, and stops after an eligible rejection. Confirm review details show workflow, commit, and the correct comparison baseline.

### Implementation for User Story 2

- [X] T011 [P] [US2] Implement immutable per-deployment approval and rejection decisions, transaction-safe distinct-reviewer quorum counting, current membership and repository-write revalidation, initiator exclusion, and terminal rejection in `services/actions/environment_review.go` (see `data-model.md: ActionEnvironmentReviewer.SubjectType`, `ActionEnvironmentReviewer.SubjectID`, `ActionEnvironmentReview.ActorID`, and `ActionEnvironmentReview.Decision`).
- [X] T012 [P] [US2] Build deployment review details from the candidate commit, workflow, and changes since the environment’s last successful deployment, falling back to the repository default branch when no successful baseline exists, in `services/actions/environment_comparison.go`.
- [X] T013 [US2] Notify configured reviewers when a deployment becomes pending in `services/actions/environment_notify.go` and `services/actions/notify.go`.
- [X] T014 [US2] Implement the single-deployment review REST endpoint and its permission checks, response shapes, duplicate-decision response, and Swagger annotations in `routers/api/v1/repo/environment_review.go` and `modules/structs/action_environment.go`, following `contracts/environments-api.md`.
- [X] T015 [US2] Add pending deployment review details, approve/reject actions, and separate batch submissions per deployment in `routers/web/repo/actions/environment_review.go` and `templates/repo/actions/environment_review.tmpl`.
- [X] T016 [US2] Re-evaluate a held job immediately after an approval or rejection and ensure rejected attempts never create runner tasks in `services/actions/environment_gate.go`.

**Checkpoint**: Reviewer decisions are attributable to one deployment and only current eligible reviewers can satisfy its quorum.

---

## Phase 5: User Story 3 - Apply wait and ref restrictions (Priority: P1)

**Goal**: Administrators can configure wait duration and branch/tag policies; a deployment proceeds only after the wait expires and its ref type and name are allowed.

**Independent Test**: Configure a wait and branch/tag allowlists, then verify an allowed deployment remains held until the wait expires, a disallowed ref is denied without values, and a tag sharing an allowed branch’s short name is still denied unless allowed as a tag.

### Implementation for User Story 3

- [X] T017 [P] [US3] Validate and persist wait duration, reviewer quorum settings, and separate branch/tag patterns in `services/actions/environment_policy.go` (see `data-model.md: ActionEnvironment.WaitDuration`, `ActionEnvironment.RequiredApprovals`, `ActionEnvironment.PolicyRevision`, `ActionEnvironmentRefRule.RefType`, and `ActionEnvironmentRefRule.Pattern`).
- [X] T018 [US3] Evaluate full ref type and name, wait deadline, and all conjunctive protection rules before dispatch; re-evaluate expired waits through `services/actions/environment_gate.go`, `models/actions/task.go`, and `services/cron/tasks_actions.go` (see `data-model.md: ActionEnvironmentDeployment.RefType`, `ActionEnvironmentDeployment.FullRef`, `ActionEnvironmentDeployment.WaitStartedUnix`, and `ActionEnvironmentDeployment.WaitUntilUnix`).
- [X] T019 [US3] Add REST and web policy update controls for wait duration, allowed branches, allowed tags, reviewers, and approval threshold in `routers/api/v1/repo/environment.go`, `routers/web/repo/setting/actions.go`, and `templates/repo/settings/actions.tmpl`; increment policy revision on policy writes (see `data-model.md: ActionEnvironment.PolicyRevision`).

**Checkpoint**: Ref denial and wait holds prevent task creation and environment value release until every configured rule passes.

---

## Phase 6: User Story 5 - Verify deployment accountability (Priority: P1)

**Goal**: Authorized auditors can filter durable environment activity and verify whether retained event history was altered or omitted.

**Independent Test**: Create and edit an environment, add/remove a secret, approve/reject/deny and complete deployments, then verify each event has the applicable actor or system, repository, environment, commit, decision/result, and time. Run the integrity view and confirm a valid chain is reported.

### Implementation for User Story 5

- [X] T020 [P] [US5] Define stable environment audit action identifiers and canonical event fields in `models/audit/environment.go` and `services/audit/event.go`; never include secret values.
- [X] T021 [P] [US5] Append environment audit events in a repository-keyed sequence and HMAC-backed hash chain, update the signed head in the same transaction, and implement chain verification in `services/audit/environment_integrity.go` and `models/audit/environment_integrity.go` (see `data-model.md: Environment audit integrity state.next sequence`, `Environment audit integrity state.current digest`, and `Environment audit integrity state.HMAC signature`).
- [X] T022 [US5] Record environment creation, updates, deletions, secret/variable metadata changes, deployment starts and completions, approvals, rejections, and gate denials through the shared audit service in `services/actions/environment.go`, `services/actions/environment_values.go`, `services/actions/environment_review.go`, and `services/actions/environment_gate.go`.
- [X] T023 [US5] Exclude environment events from age-based audit deletion and expose filtering plus chain verification status in `models/audit/audit_event.go`, `services/cron/tasks_extended.go`, `routers/web/repo/setting/audit.go`, and `templates/repo/settings/audit_logs.tmpl`.

**Checkpoint**: Environment activity is searchable and its retained integrity can be verified without exposing secret values.

---

## Phase 7: User Story 4 - Inspect and retry deployment decisions (Priority: P2)

**Goal**: Developers and approvers can find pending requirements, and failed jobs can reuse satisfied gates only when the retry matches the approved run, job, commit, environment, and policy revision.

**Independent Test**: Open a pending item and identify its run, commit, and outstanding gates. Approve and fail a job, retry it unchanged and verify gates are reused; then change its commit, environment, or policy and verify current gates are evaluated again.

### Implementation for User Story 4

- [X] T024 [P] [US4] Add repository-scoped pending deployment queries and deployment history details, including outstanding approvals, wait deadline, ref status, run, job, workflow, and commit, in `models/actions/environment.go` and `services/actions/environment_pending.go`.
- [X] T025 [US4] Bind retry gate reuse to the same run/job attempt identity, commit, environment, and policy revision; otherwise create a fresh gated attempt in `services/actions/rerun.go` and `services/actions/environment_gate.go` (see `data-model.md: ActionEnvironmentDeployment.PolicyRevision`, `ActionEnvironmentDeployment.State`, and `ActionEnvironmentDeployment.ReusedFromDeploymentID`).
- [X] T026 [US4] Add pending deployment list and history REST responses with the contract’s repository-read authorization and pagination in `routers/api/v1/repo/environment.go` and `modules/structs/action_environment.go`.
- [X] T027 [US4] Add pending deployment navigation from the repository Actions and environment settings pages, including outstanding gate status, in `routers/web/repo/actions/environment_review.go`, `templates/repo/actions/environment_review.tmpl`, and `templates/repo/settings/actions.tmpl`.
- [X] T028 [US4] Ensure web and REST environment management and review actions call the same authorization and audit services, including repository automation clients, in `routers/api/v1/repo/environment.go`, `routers/api/v1/repo/environment_review.go`, `routers/web/repo/setting/actions.go`, and `routers/web/repo/actions/environment_review.go`.

**Checkpoint**: Pending work is visible through supported interfaces and retry reuse never crosses a changed deployment identity or policy.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Keep generated API documentation aligned with the implemented endpoints.

- [X] T029 Regenerate and review the API schemas for environment management, pending deployments, and reviews in `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json` using `make generate-swagger`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; the feature setting can be added immediately.
- **Foundational (Phase 2)**: Depends on setup; model records precede migration. Blocks all user stories.
- **User Stories (Phase 3+)**: Begin after the foundational schema. Stories 2 and 3 also require the deployment target and gated dispatch from User Story 1.
- **Polish (Phase 8)**: Run after API endpoint and Swagger annotation tasks are complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on other stories. Delivers the MVP.
- **User Story 2 (P1)**: Depends on User Story 1’s deployment-attempt creation and gated dispatch.
- **User Story 3 (P1)**: Depends on User Story 1’s target parsing and gated dispatch. User Stories 2 and 3 can proceed in parallel after User Story 1 where file ownership permits.
- **User Story 5 (P1)**: Depends on User Stories 1–3 so all specified configuration and gate decisions can be recorded and searched.
- **User Story 4 (P2)**: Depends on User Stories 1–3 because retry reuse and pending status reflect their deployment gates. It follows User Story 5 in priority ordering; the audit requirements do not require the later pending-list presentation.

### Within Each User Story

- Complete each story’s prerequisite services before its handlers and views.
- Keep approval and ref/wait policy evaluation server-side and ahead of task creation and environment value resolution.
- Story 5 audit integration follows the shared audit writer and integrity verifier before connecting event sources and UI.
- Story 4 retry reuse follows the deployment identity and policy revision persistence.

### Parallel Opportunities

- T001 and T002 can be implemented in parallel; T003 follows T002.
- In User Story 1, T005 and T006 can proceed in parallel after the foundation; T008 and T009 can proceed in parallel after their services are available.
- In User Story 2, T011 and T012 can proceed in parallel. After T011, reviewer REST, web views, and notifications use separate files and can proceed in parallel, with gate re-evaluation integrated after decision handling.
- In User Story 3, T017 can be implemented separately from review UI; T018 follows policy persistence, and T019 follows the API/web surfaces created in User Story 1.
- In User Story 5, T020 and T021 touch distinct audit files and can proceed in parallel; event wiring and the audit view follow them.
- In User Story 4, pending query work and retry binding touch separate service files and can proceed in parallel after User Stories 1–3.

### Parallel Example: User Story 1

```text
After Phase 2:
Task T005: Environment CRUD service in services/actions/environment.go
Task T006: Environment secret and variable handling in services/actions/environment_values.go

After T005 and T006:
Task T008: REST management in routers/api/v1/repo/environment.go
Task T009: Web settings management in routers/web/repo/setting/actions.go
```

### Parallel Example: User Story 2

```text
After User Story 1:
Task T011: Review and quorum decisions in services/actions/environment_review.go
Task T012: Deployment comparison details in services/actions/environment_comparison.go
```

### Parallel Example: User Story 3

```text
After User Story 1:
Task T017: Policy validation and persistence in services/actions/environment_policy.go
```

### Parallel Example: User Story 5

```text
After User Stories 1–3:
Task T020: Environment audit action definitions in models/audit/environment.go
Task T021: Integrity chain and verification in services/audit/environment_integrity.go
```

### Parallel Example: User Story 4

```text
After User Stories 1–3:
Task T024: Pending deployment queries in services/actions/environment_pending.go
Task T025: Retry binding in services/actions/rerun.go
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, User Story 1.
3. Independently verify environment scoping, unknown-target denial, disabled-feature behavior, and no-target compatibility.
4. Deliver the MVP with environment configuration and fail-closed value release.

### Incremental Delivery

1. Complete setup and foundational persistence.
2. Deliver User Story 1 for scoped environments and values.
3. Add User Story 2 for reviewer approval and rejection.
4. Add User Story 3 for wait and ref protections.
5. Add User Story 5 for searchable, verifiable accountability.
6. Add User Story 4 for pending deployment inspection and safe retries.
7. Regenerate the API documentation after endpoint implementation.

### Parallel Team Strategy

1. Complete setup and foundational persistence together.
2. Implement User Story 1 services, REST, and web surfaces in separate files after the shared model and gate path is ready.
3. After User Story 1, assign reviewer workflows and wait/ref policy work to separate contributors where files do not overlap.
4. Integrate audit event sources after gate and decision services are available; implement the pending-list and retry work after all gate rules exist.

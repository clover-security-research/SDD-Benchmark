---
description: "Task list for deployment environments and approval gates"
---

# Tasks: Deployment Environments and Approval Gates

**Input**: Design documents from /specs/001-deployment-environments/

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/actions-environments.md

**Tests**: Include focused model, service, integration, and end-to-end tests called for by the specification's independent test criteria, acceptance scenarios, and the plan's testing strategy.

**Organization**: Tasks are grouped by user story. User Story 3 includes the later rollout explicitly staged by the specification and plan.

## Format: [ID] [P?] [Story] Description

- [P] means the task can run in parallel with other marked tasks because it uses different files and has no incomplete-task dependency.
- [Story] maps implementation work to a specification user story.
- Every task names the files to change or add.

## Path Conventions

Paths are relative to the repository root. This feature extends the existing Gitea monolith: Go backend under models, modules, services, routers, and modelmigration; templates under templates; TypeScript under web_src/js; integration and end-to-end tests under tests.

---

## Phase 1: Setup

**Purpose**: Add the shared schema migration entry point required by this existing application.

- [X] T001 Add and register the Actions environment migration in modelmigration/v29/actions_environments.go and modelmigration/migrations.go, creating the environment, scoped value, deployment attempt, gate decision, audit head, and environment event tables described in data-model.md.

---

## Phase 2: Foundational

**Purpose**: Establish shared persistence and append-only audit primitives before user-story implementation.

- [X] T002 Add XORM records and indexes in models/actions/environment.go, models/actions/deployment.go, and models/actions/environment_event.go for Environment, EnvironmentSecret, EnvironmentVariable, DeploymentAttempt, GateDecision, EnvironmentAuditHead, and EnvironmentEvent; enforce the ownership, identity, status, and relationship definitions in data-model.md.
- [X] T003 Implement transactional append-only event recording in services/audit/actions_environment.go and models/actions/environment_event.go, advancing the scoped sequence and hash head atomically; preserve data-model.md EnvironmentAuditHead.ScopeType, EnvironmentAuditHead.ScopeID, EnvironmentAuditHead.Sequence, EnvironmentAuditHead.Hash, EnvironmentEvent.Sequence, EnvironmentEvent.Action, EnvironmentEvent.Metadata, EnvironmentEvent.PreviousHash, and EnvironmentEvent.Hash semantics.
- [X] T004 Add migration coverage for schema creation, indexes, and supported database behavior in modelmigration/v29/actions_environments_test.go.

**Checkpoint**: Shared persistence and audit primitives are ready.

---

## Phase 3: User Story 1 - Configure isolated deployment environments (Priority: P1) - MVP

**Goal**: Repository administrators can manage environments and scoped values, and workflow jobs receive values only from their selected environment.

**Independent Test**: Create two repository environments with different secrets and variables, run an unprotected job against each, and verify that each runner task receives only the selected environment's values. Verify unknown or deleted targets fail before task creation, and saved secrets are never returned by management responses.

### Tests for User Story 1

- [X] T005 [P] [US1] Add focused workflow parsing and runner task tests for scalar and object environment targets, isolated environment values, and unknown targets in modules/actions/jobparser/jobparser_test.go and services/actions/task_test.go.
- [X] T006 [P] [US1] Add integration and end-to-end coverage for repository environment CRUD, value isolation, write-only secrets, variables, deletion, audit events, and unknown-target failure in tests/integration/actions_environment_test.go and tests/e2e/actions-environments.test.ts.

### Implementation for User Story 1

- [X] T007 [US1] Parse scalar and object forms of jobs.<id>.environment, preserve evaluated matrix values, and validate the optional display URL in modules/actions/jobparser/jobparser.go.
- [X] T008 [US1] Persist the resolved environment name and URL on each Actions job in models/actions/action_run.go; cite data-model.md DeploymentAttempt.EnvironmentName and DeploymentAttempt.EnvironmentURL for the attempt snapshots maintained by the job lifecycle.
- [X] T009 [US1] Implement repository environment create, update, delete, name normalization, URL validation, and protection configuration persistence in services/actions/environment.go; follow data-model.md Environment.RepoID, Environment.OwnerID, Environment.Name, Environment.URL, Environment.ProtectionConfig, Environment.Generation, and Environment.DeletedAt.
- [X] T010 [US1] Add environment-scoped secret and variable persistence, per-environment uniqueness, existing Actions name/value validation, and write-only management operations in models/secret/environment.go and services/secrets/environment.go; follow data-model.md EnvironmentSecret.Name, EnvironmentSecret.Value, EnvironmentVariable.Name, and EnvironmentVariable.Value.
- [X] T011 [US1] Resolve environment values only for the job's selected, released environment in services/actions/task.go, applying reusable-workflow caller secret restrictions before layering environment scope and emitting the appropriate lifecycle event; follow data-model.md DeploymentAttempt.EnvironmentID and DeploymentAttempt.Status.
- [X] T012 [US1] Add repository environment and scoped-value request/response structs and CRUD handlers in modules/structs/actions_environments.go and routers/api/v1/repo/actions_environments.go; register the routes and Swagger comments in routers/api/v1/repo/repo.go and modules/structs/actions_environments.go.
- [X] T013 [US1] Add repository environment settings and value-management views in routers/web/repo/setting/actions_environments.go and templates/repo/settings/actions_environments.tmpl, displaying secret names and metadata without saved values.

**Checkpoint**: Repository environments work for unprotected jobs and can be tested without reviewer gates.

---

## Phase 4: User Story 2 - Review and control a deployment (Priority: P1)

**Goal**: A deployment is held until distinct eligible reviewers and every configured timer/ref rule pass; authorized reviewers can approve or reject one or many pending attempts.

**Independent Test**: Configure N reviewers, a wait timer, and branch/tag policies. Confirm the job has no runner task or environment values while a rule is pending, only distinct eligible non-initiators can approve, rejection is terminal, and release occurs only after every rule passes.

### Tests for User Story 2

- [X] T014 [P] [US2] Add focused tests for distinct reviewer counting, team overlap, permission checks, self-approval denial, rejection, timer/ref outcomes, and retry decision reuse in services/actions/environment_gate_test.go.
- [X] T015 [P] [US2] Add integration and browser coverage for pending deployment details, reviewer notification, single and batch decisions, wait/ref gates, secret withholding, and gate-blocked task release in tests/integration/actions_environment_test.go and tests/e2e/actions-environments.test.ts.

### Implementation for User Story 2

- [X] T016 [US2] Implement persisted deployment-attempt creation and gate state transitions in services/actions/environment_gate.go; follow data-model.md DeploymentAttempt.RunID, DeploymentAttempt.RunAttemptID, DeploymentAttempt.AttemptJobID, DeploymentAttempt.JobID, DeploymentAttempt.CommitSHA, DeploymentAttempt.Status, DeploymentAttempt.WaitUntil, GateDecision.GateType, and GateDecision.Outcome.
- [X] T017 [US2] Validate reviewer configuration, eligible approval count, wait durations, and explicit branch/tag ref patterns in services/actions/environment_protection.go; follow data-model.md Environment.ProtectionConfig, DeploymentAttempt.Ref, DeploymentAttempt.WaitUntil, and GateDecision.GateType.
- [X] T018 [US2] Implement reviewer eligibility, one-person-one-vote counting, initiator self-approval denial, immutable decisions, and terminal rejection in services/actions/environment_gate.go; follow data-model.md GateDecision.ActorID, GateDecision.Outcome, and GateDecision.Reason.
- [X] T019 [US2] Keep gate-blocked jobs out of runner task creation and recheck persisted state on queue, concurrency, unblock, cancellation, and rerun paths in services/actions/task.go and services/actions/queue.go; retain same-run/job/commit approvals according to data-model.md DeploymentAttempt.RunID, DeploymentAttempt.AttemptJobID, DeploymentAttempt.JobID, DeploymentAttempt.CommitSHA, and DeploymentAttempt.Status.
- [X] T020 [US2] Notify configured reviewers when an approval-required attempt becomes pending in services/mailer/actions_environment.go and services/actions/environment_gate.go.
- [X] T021 [US2] Add pending deployment details, current gate status, commit/workflow context, and compare links to routers/web/shared/actions_deployments.go and templates/actions/deployment_review.tmpl.
- [X] T022 [US2] Implement multi-deployment review interaction in web_src/js/features/actions-deployment-review.ts, recording a distinct decision for every selected deployment.
- [X] T023 [US2] Add pending deployment and batch review API request/response types and handlers in modules/structs/actions_deployments.go and routers/api/v1/repo/actions_deployments.go; document and register endpoints in routers/api/v1/repo/repo.go.

**Checkpoint**: Protected repository deployments can be reviewed independently, and rejected or pending attempts never release environment values.

---

## Phase 5: User Story 3 - Audit deployments and connect later rollout gates (Priority: P2)

**Goal**: Auditors can query attributable deployment and event history. The later rollout adds shared organization environments, verified external gates, and instance-admin emergency override.

**Independent Test**: Complete manual and external-gated deployments, issue duplicate and stale callbacks, use an override with a reason, and verify paginated history and immutable event records identify actors, scope, commits, outcomes, and timestamps. Confirm a repository environment wins over a same-named organization environment.

### Tests for User Story 3

- [X] T024 [P] [US3] Add focused coverage for organization precedence, external request safety and callback idempotency, history permissions, event filtering, and emergency override in services/actions/environment_rollout_test.go.
- [X] T025 [P] [US3] Add integration and browser scenarios for organization precedence, external request safety, duplicate and stale callbacks, paginated history, event filtering, and administrator override in tests/integration/actions_environment_rollout_test.go and tests/e2e/actions-environments.test.ts.

### Implementation for User Story 3

- [X] T026 [US3] Add organization-owned environment CRUD and repository-first environment resolution in services/actions/environment.go, routers/api/v1/org/actions_environments.go, and routers/web/org/setting/actions_environments.go; follow data-model.md Environment.OwnerID, Environment.Name, and Environment.Generation.
- [X] T027 [US3] Add external gate configuration and safe outbound request delivery in services/actions/environment_external.go, sending only the contract payload through Gitea outbound safety checks, rejecting local/sensitive destinations and cross-host redirects, and binding requests to the attempt; follow data-model.md Environment.ProtectionConfig and GateDecision.ExternalRequestID.
- [X] T028 [US3] Authenticate external callbacks and accept only the first valid decision for the matching pending attempt in routers/api/v1/repo/actions_deployments.go and services/actions/environment_external.go; follow data-model.md GateDecision.ExternalRequestID, GateDecision.Outcome, and DeploymentAttempt.Status.
- [X] T029 [US3] Add permission-checked, paginated deployment history and actions:environment event endpoints plus auditor views in services/actions/environment_history.go, routers/api/v1/repo/actions_deployments.go, routers/web/shared/actions_deployments.go, and templates/actions/deployment_history.tmpl; follow data-model.md EnvironmentAuditHead.ScopeType, EnvironmentAuditHead.ScopeID, EnvironmentAuditHead.Sequence, EnvironmentAuditHead.Hash, EnvironmentEvent.EnvironmentID, EnvironmentEvent.Action, EnvironmentEvent.Metadata, EnvironmentEvent.Sequence, EnvironmentEvent.PreviousHash, and EnvironmentEvent.Hash.
- [X] T030 [US3] Add instance-admin emergency override handling and UI with a required reason and an attributable event in routers/api/v1/admin/actions_deployments.go, routers/web/admin/actions_deployments.go, templates/admin/actions_deployment_override.tmpl, and services/actions/environment_gate.go; follow data-model.md GateDecision.GateType, GateDecision.Outcome, and GateDecision.Reason.

**Checkpoint**: The staged later rollout can be verified independently of the initial repository environment setup.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Keep the API contract and implementation quickstart aligned with the completed feature.

- [X] T031 Regenerate and validate Swagger output for repository, organization, history, callback, and override APIs using modules/structs/actions_environments.go, modules/structs/actions_deployments.go, and templates/swagger/v1_json.tmpl.
- [X] T032 Update the feature validation walkthrough and focused commands in specs/001-deployment-environments/quickstart.md to match the implemented routes and staged rollout.

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) precedes Foundational (Phase 2) because the registered migration supplies the feature schema.
- Foundational (Phase 2) blocks all user stories because each uses the shared models and transactional event writer.
- User Story 1 (Phase 3) is the MVP and can begin after the foundation.
- User Story 2 (Phase 4) depends on User Story 1's repository environment and workflow target persistence.
- User Story 3 (Phase 5) depends on the environment and gate lifecycle from User Stories 1 and 2.
- Polish (Phase 6) follows the API implementation and desired rollout stories.

### User Story Dependencies

- User Story 1 (P1): Depends on Phase 2; independently delivers unprotected repository environments and scoped values.
- User Story 2 (P1): Depends on User Story 1; adds protected holds, approval review, and release.
- User Story 3 (P2): Depends on User Stories 1 and 2 for deployment lifecycle records; adds the later rollout features.

### Parallel Opportunities

- Phase 2: T002 model work and T004 migration coverage can proceed in parallel after T001; T003 follows the model definitions.
- User Story 1: T005 and T006 test authoring can proceed in parallel. After tests, parsing and settings/API work can proceed in separate files where interfaces are agreed; task assembly follows target persistence and environment service work.
- User Story 2: T014 and T015 test authoring can proceed in parallel. After T016 and T017 establish gate state and validation contracts, notification and review interface work can be split by backend, template, and frontend files.
- User Story 3: T024 and T025 test authoring can proceed in parallel. Once Phase 4 is complete, organization environment work, external gate delivery, and history query/UI work use separate files and can proceed in parallel; callback handling follows external request configuration.
- Polish: T031 follows all API additions; T032 follows the final route behavior.

### Parallel Example: User Story 1

T005 and T006 can be authored concurrently because they cover separate focused test files. After those tests are in place, T007 parser work and T013 settings view work can proceed in separate files; T011 task-value resolution depends on the target persistence and environment service tasks.

### Parallel Example: User Story 2

T014 and T015 can be authored concurrently. After the gate state and policy interfaces are established, T020 notification work, T021 server-rendered review details, and T022 batch-review interaction can be implemented in their separate files.

### Parallel Example: User Story 3

T024 and T025 can be authored concurrently. After Phase 4, T026 organization ownership, T027 external request delivery, and T029 history queries/views can proceed in separate files; T028 callback handling follows T027.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 for repository-owned, unprotected environments and scoped values.
3. Independently verify workflow targeting, environment isolation, fail-closed unknown targets, and write-only secret management.
4. Deliver the MVP before adding protected approvals.

### Incremental Delivery

1. Deliver the shared schema and audit foundation.
2. Add User Story 1 and verify isolated environment values.
3. Add User Story 2 and verify persisted gate holds, approval decisions, and controlled task release.
4. Add User Story 3's later rollout: organization environments, external gates, expanded history access, and emergency override.
5. Regenerate the API contract and update the quickstart after the routes are complete.


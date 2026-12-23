---
description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pool-enrollment/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/enrollment-api.md, quickstart.md

**Tests**: No separate test-writing tasks are included; the feature specification defines independent acceptance checks, while the quickstart provides implementation verification scenarios.

**Organization**: Tasks are grouped by user story to enable incremental implementation and verification.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the phase because it edits separate files and has no incomplete-task dependency.
- **[Story]**: User story label for traceability to `spec.md`.
- Every task names its implementation file path.

## Path Conventions

This feature is implemented in Jenkins core. Java sources are under `core/src/main/java/jenkins/agents/pools/`, Jelly and message resources are under `core/src/main/resources/jenkins/agents/pools/`, and CLI commands are under `core/src/main/java/jenkins/agents/pools/cli/`.

---

## Phase 1: Setup

**Purpose**: Add the only new dependency required by the implementation plan.

- [X] T001 Add Micrometer Core from the existing dependency family to `core/pom.xml` for feature counters and timers.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish feature availability, shared authorization, and credential primitives used across the stories.

- [X] T002 Implement the instance-wide disabled-feature check and shared availability guard in `core/src/main/java/jenkins/agents/pools/AgentPoolFeature.java`, honoring `jenkins.agents.pools.disabled` at UI, API, CLI, scheduler, and enrollment entry points.
- [X] T003 [P] Implement administrator-or-maintainer authorization and stable USER/GROUP principal matching in `core/src/main/java/jenkins/agents/pools/AgentPoolAuthorization.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `PrincipalRef.kind`, `PrincipalRef.id`).
- [X] T004 [P] Implement enrollment-token generation, keyed digest storage, constant-time validation, metadata, and state transitions in `core/src/main/java/jenkins/agents/pools/AgentPoolToken.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `EnrollmentToken.id`, `EnrollmentToken.secretDigest`, `EnrollmentToken.displayPrefix`, `EnrollmentToken.poolId`, `EnrollmentToken.note`, `EnrollmentToken.createdBy`, `EnrollmentToken.createdAt`, `EnrollmentToken.expiresAt`, `EnrollmentToken.maximumUses`, `EnrollmentToken.uses`, `EnrollmentToken.revokedAt`, `EnrollmentToken.isDefault`).

**Checkpoint**: Shared feature gating, authorization, and secret handling are available to story implementations.

---

## Phase 3: User Story 1 - Create and share an agent pool (Priority: P1) 🎯 MVP

**Goal**: Let administrators create and delete pools, delegate pool management, and expose safe pool summaries to readers.

**Independent Test**: Create a pool with a non-admin maintainer; verify the maintainer can manage it, a read-only user can see its labels and capacity summary, and a non-maintainer cannot change it. Delete the pool and confirm its agents and tokens are removed or invalidated.

### Implementation for User Story 1

- [X] T005 [US1] Implement the persisted pool model and field validation in `core/src/main/java/jenkins/agents/pools/AgentPool.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `AgentPool.id`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.defaultExecutors`, `AgentPool.linuxWorkDirectory`, `AgentPool.windowsWorkDirectory`, `AgentPool.maximumAgents`, `AgentPool.offlineRetention`, `AgentPool.maintainers`, `AgentPool.admission`, `AgentPool.createdAt`, `AgentPool.updatedAt`, `AgentPool.tokens`, `AgentPool.activityStore`).
- [X] T006 [US1] Implement `GlobalConfiguration` persistence and pool create, update, lookup, and delete operations in `core/src/main/java/jenkins/agents/pools/AgentPoolConfiguration.java`; enforce unique URL-safe IDs, reject a reduced ceiling below current membership, and create each pool's initial default enrollment token.
- [X] T007 [P] [US1] Add the read-visible Agent Pools navigation entry and route links from Manage Jenkins, Nodes, and dashboard navigation in `core/src/main/java/jenkins/agents/pools/AgentPoolManagementLink.java`.
- [X] T008 [US1] Implement pool overview and settings views, including descriptions, offered labels, current online/maximum counts, and maintainer-editable settings in `core/src/main/resources/jenkins/agents/pools/index.jelly` and `core/src/main/resources/jenkins/agents/pools/configure.jelly`.
- [X] T009 [US1] Implement authenticated POST handlers for pool creation, updates, maintainer assignment, administrator-only ceiling changes, and deletion in `core/src/main/java/jenkins/agents/pools/AgentPoolAction.java`; delegate all authorization and deletion cleanup to shared services.
- [X] T010 [P] [US1] Implement the `Overall/Read` pool-summary JSON export with permission-filtered fields in `core/src/main/java/jenkins/agents/pools/AgentPoolApi.java`.
- [X] T011 [US1] Implement pool deletion cleanup in `core/src/main/java/jenkins/agents/pools/AgentPoolConfiguration.java` so membership-owned agents are disconnected and removed and all pool tokens are invalidated before the pool record is deleted.
- [X] T012 [US1] Add localized labels and permission/error messages for navigation, overview, and settings in `core/src/main/resources/jenkins/agents/pools/Messages.properties`.

**Checkpoint**: An administrator can establish a pool and delegate it; authorized readers and maintainers see only their permitted data.

---

## Phase 4: User Story 2 - Enroll a machine using a token (Priority: P1)

**Goal**: Enroll a machine without a Jenkins user session and return standard inbound WebSocket agent connection details while enforcing token and pool capacity rules.

**Independent Test**: With a pool and valid token, submit a machine enrollment; verify an ordinary inbound agent is created with the returned connection data and can accept a matching-label job. Verify invalid credentials and capacity failures return contract errors without consuming uses or slots.

### Implementation for User Story 2

- [X] T013 [US2] Implement bounded parsing and normalized transient enrollment-request values in `core/src/main/java/jenkins/agents/pools/MachineEnrollmentRequest.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `MachineEnrollmentRequest.requestedName`, `MachineEnrollmentRequest.hostname`, `MachineEnrollmentRequest.os`, `MachineEnrollmentRequest.architecture`, `MachineEnrollmentRequest.labels`, `MachineEnrollmentRequest.executors`, `MachineEnrollmentRequest.facts`, `MachineEnrollmentRequest.poolId`).
- [X] T014 [US2] Implement initial request validation and token/pool ownership checks in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java`; map malformed requests and authentication, token-state, and capacity failures to the status codes and machine-readable codes in `specs/001-agent-pool-enrollment/contracts/enrollment-api.md`.
- [X] T015 [US2] Implement persisted membership on ordinary inbound agents in `core/src/main/java/jenkins/agents/pools/AgentPoolMembership.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `PoolAgentMembership.poolId`, `PoolAgentMembership.tokenId`, `PoolAgentMembership.enrolledAt`, `PoolAgentMembership.lastEnrolledAt`, `PoolAgentMembership.reportedFacts`, `PoolAgentMembership.keepOffline`, `PoolAgentMembership.offlineSince`, `PoolAgentMembership.firstBuildAt`).
- [X] T016 [US2] Implement the public `POST /agentPools/{poolId}/enroll` endpoint, bearer-token extraction, request-size limit, and exact-path crumb exclusion in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentAction.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentCrumbExclusion.java`.
- [X] T017 [US2] Implement creation of a normal `Slave` with `JNLPLauncher` WebSocket mode, selected work directory, effective labels, and returned agent connection secret in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java`.
- [X] T018 [US2] Implement effective-label union and executor selection in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java`, combining pool, machine, OS, architecture, and later admission labels while using the requested executor count when present and otherwise the pool default (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `MachineEnrollmentRequest.executors`, `AgentPool.defaultExecutors`).
- [X] T019 [US2] Implement the short serialized commit for capacity checks, token-use consumption, node ownership validation, membership persistence, and activity outcome handoff in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `AgentPool.maximumAgents`, `EnrollmentToken.maximumUses`, `EnrollmentToken.uses`); keep all external admission work outside locks.
- [X] T020 [US2] Implement success and error JSON response serialization without enrollment-token disclosure in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentAction.java`, including 201 for new agents, 200 for refreshed agents, and the contract error envelope.
- [X] T021 [US2] Add localized enrollment result and refusal messages in `core/src/main/resources/jenkins/agents/pools/Messages.properties`.

**Checkpoint**: A valid token can create a schedulable ordinary inbound agent, while malformed, unauthorized, and over-capacity requests fail safely.

---

## Phase 5: User Story 3 - Bootstrap and operate a fleet (Priority: P2)

**Goal**: Provide ready-to-copy bootstrap examples and operational visibility into agents, activity, and 24-hour utilization, with token rotation and offline cleanup.

**Independent Test**: Copy each supported bootstrap example and enroll a test machine; inspect the pool Agents and Activity views, verify utilization history, automatic token rotation, and removal of expired offline agents except those marked to keep.

### Implementation for User Story 3

- [X] T022 [US3] Implement bounded per-pool activity event records and the 5,000-event retention store in `core/src/main/java/jenkins/agents/pools/AgentPoolActivity.java`; wire producers for pool changes, token lifecycle, accepted/refused enrollments, admission calls, agent removal, and pool moves with the relevant actor, machine, token, source, outcome, and bounded diagnostic details (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `PoolActivityEvent.eventId`, `PoolActivityEvent.occurredAt`, `PoolActivityEvent.type`, `PoolActivityEvent.actor`, `PoolActivityEvent.agentName`, `PoolActivityEvent.tokenId`, `PoolActivityEvent.tokenNote`, `PoolActivityEvent.sourceAddress`, `PoolActivityEvent.reportedFacts`, `PoolActivityEvent.outcome`, `PoolActivityEvent.reason`, `PoolActivityEvent.admissionStatus`, `PoolActivityEvent.admissionLatency`, `PoolActivityEvent.responseExcerpt`, `PoolActivityEvent.destinationPoolId`).
- [X] T023 [US3] Implement independently persisted utilization samples and 24-hour retention in `core/src/main/java/jenkins/agents/pools/AgentPoolUtilization.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `PoolUtilizationSample.sampledAt`, `PoolUtilizationSample.agentCount`, `PoolUtilizationSample.onlineAgentCount`, `PoolUtilizationSample.executorCount`, `PoolUtilizationSample.busyExecutorCount`).
- [X] T024 [US3] Implement scheduled five-minute utilization capture, default-token rotation one day before expiry, and offline-agent cleanup honoring `keepOffline` in `core/src/main/java/jenkins/agents/pools/AgentPoolRetentionWork.java`.
- [X] T025 [US3] Implement the Bootstrap view with current controller URL, pool ID, current default token, and copyable cloud-init, Kubernetes DaemonSet, Linux service, and Windows service examples that start the standard client from enrollment response data in `core/src/main/resources/jenkins/agents/pools/bootstrap.jelly` and `core/src/main/java/jenkins/agents/pools/AgentPoolBootstrap.java`.
- [X] T026 [US3] Implement the Agents view with status, labels, executors, enrollment time, token note, reported image fact, last build, and maintainer disconnect/remove actions in `core/src/main/resources/jenkins/agents/pools/agents.jelly` and `core/src/main/java/jenkins/agents/pools/AgentPoolAction.java`.
- [X] T027 [US3] Implement the Activity view and permission-filtered event listing in `core/src/main/resources/jenkins/agents/pools/activity.jelly` and `core/src/main/java/jenkins/agents/pools/AgentPoolAction.java`.
- [X] T028 [US3] Render prior-24-hour online-agent, executor, and busy-executor utilization samples on the pool overview in `core/src/main/resources/jenkins/agents/pools/index.jelly`.
- [X] T029 [US3] Implement low-cardinality enrollment/refusal counters, admission latency meters, agents-per-pool gauges, and enrollment-to-first-build measurement in `core/src/main/java/jenkins/agents/pools/AgentPoolMetrics.java`.
- [X] T030 [US3] Add localized Bootstrap, Agents, Activity, retention, and utilization messages in `core/src/main/resources/jenkins/agents/pools/Messages.properties`.

**Checkpoint**: Maintainers can bootstrap and inspect a fleet, while rotation, utilization sampling, and offline retention run without manual intervention.

---

## Phase 6: User Story 4 - Re-enroll and promote machines (Priority: P2)

**Goal**: Refresh an existing pool agent in place, preserve its Jenkins history, safely resolve machine names, and move it between pools without duplication.

**Independent Test**: Enroll an agent, capture its identity/history, re-enroll with the same resolved name and verify refreshed settings with preserved history; then move it using a destination-pool token and verify both pool activity records and no duplicate node. Verify a manual-name collision is unchanged.

### Implementation for User Story 4

- [X] T031 [US4] Implement requested-name then hostname then unique pool-based name resolution and invalid-character normalization in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `MachineEnrollmentRequest.requestedName`, `MachineEnrollmentRequest.hostname`).
- [X] T032 [US4] Implement safe in-place refresh of an existing membership-owned node, preserving the existing node identity and build history while refreshing labels, executors, facts, token, and last-enrollment time in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java`.
- [X] T033 [US4] Implement keyed node-name locking and refusal of same-name nodes without pool membership before any Jenkins node replacement in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java`.
- [X] T034 [US4] Implement deterministic source/destination pool lock ordering and atomic membership reassignment for cross-pool moves in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java`.
- [X] T035 [US4] Record pool-move events in both source and destination activity stores without duplicating the agent in `core/src/main/java/jenkins/agents/pools/AgentPoolActivity.java`.

**Checkpoint**: Rebuilt machines retain their agent identity and history; pool promotion changes ownership safely and visibly.

---

## Phase 7: User Story 5 - Control admission and manage credentials (Priority: P2)

**Goal**: Let maintainers configure and test admission checks, manage scoped credentials, and use authenticated CLI/API automation with the same permissions as the UI.

**Independent Test**: Configure allow, refusal, and unreachable admission responses and verify labels, messages, status codes, and activity records; create, inspect, rotate, and revoke tokens and verify one-time disclosure and immediate revocation. Repeat management operations through CLI/API with permitted and denied principals.

### Implementation for User Story 5

- [X] T036 [US5] Implement admission service configuration and transient decision models in `core/src/main/java/jenkins/agents/pools/AgentPoolAdmission.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `AdmissionServiceConfig.url`, `AdmissionServiceConfig.sharedSecret`, `AdmissionServiceConfig.unreachablePolicy`, `AdmissionDecision.allow`, `AdmissionDecision.reason`, `AdmissionDecision.additionalLabels`, `AdmissionDecision.httpStatus`, `AdmissionDecision.latency`, `AdmissionDecision.diagnosticExcerpt`).
- [X] T037 [US5] Implement the admission HTTP client with a 10-second timeout, redirect handling, cross-origin/downgrade secret protection, and bounded response diagnostics in `core/src/main/java/jenkins/agents/pools/AgentPoolAdmissionClient.java`.
- [X] T038 [US5] Run admission calls outside locks before final enrollment commit; apply allow/refuse/unreachable policy, merge returned labels, and record status and latency in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollment.java`.
- [X] T039 [US5] Implement maintainer admission settings and sample-request test actions, returning status, headers, and body only to the authorized caller in `core/src/main/java/jenkins/agents/pools/AgentPoolAction.java`.
- [X] T040 [US5] Implement token create/list/revoke and remove-agents-by-token actions, with full secret disclosure only in the create response and prefix-only later views in `core/src/main/java/jenkins/agents/pools/AgentPoolAction.java` and `core/src/main/resources/jenkins/agents/pools/tokens.jelly`.
- [X] T041 [US5] Implement token expiry choice and maximum-use validation for UI and automation in `core/src/main/java/jenkins/agents/pools/AgentPoolToken.java` (canonical fields: `specs/001-agent-pool-enrollment/data-model.md` `EnrollmentToken.expiresAt`, `EnrollmentToken.maximumUses`).
- [X] T042 [P] [US5] Implement `agent-pool-list` with table and JSON output and visibility filtering in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolListCommand.java`.
- [X] T043 [P] [US5] Implement `agent-pool-token-create` with note, permitted TTL, max-use validation, and one-time secret output in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolTokenCreateCommand.java`.
- [X] T044 [P] [US5] Implement `agent-pool-token-revoke` with shared pool authorization and no secret output in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolTokenRevokeCommand.java`.
- [X] T045 [P] [US5] Implement `agent-pool-agent-remove` with pool-membership validation and shared authorization in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolAgentRemoveCommand.java`.
- [X] T046 [US5] Implement detailed pool JSON fields for authorized agents, tokens, bootstrap data, activity, and configuration while preserving read-only summary filtering in `core/src/main/java/jenkins/agents/pools/AgentPoolApi.java`.
- [X] T047 [US5] Add localized token, admission, CLI validation, and authorization messages in `core/src/main/resources/jenkins/agents/pools/Messages.properties`.

**Checkpoint**: Admission and credential workflows are manageable without administrator accounts, and CLI/API enforce the same field-level permissions as the UI.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete feature-wide navigation, runtime checks, and operator documentation.

- [X] T048 [P] Update `specs/001-agent-pool-enrollment/quickstart.md` with final implementation-specific startup examples, CLI output, API routes, and focused verification commands.
- [X] T049 Review disabled-feature behavior in `core/src/main/java/jenkins/agents/pools/AgentPoolFeature.java`, `AgentPoolManagementLink.java`, `AgentPoolEnrollmentAction.java`, `AgentPoolRetentionWork.java`, and the `core/src/main/java/jenkins/agents/pools/cli/AgentPoolListCommand.java`, `AgentPoolTokenCreateCommand.java`, `AgentPoolTokenRevokeCommand.java`, and `AgentPoolAgentRemoveCommand.java` entry points; ensure unavailable responses and no reachable pool pages or enrollment service.
- [X] T050 Review secret handling in `core/src/main/java/jenkins/agents/pools/AgentPoolToken.java`, `AgentPoolEnrollmentAction.java`, `AgentPoolAdmissionClient.java`, `AgentPoolApi.java`, and the `core/src/main/java/jenkins/agents/pools/cli/AgentPoolTokenCreateCommand.java` and `AgentPoolTokenRevokeCommand.java` output paths; ensure no enrollment token or shared secret is logged or exposed to unauthorized callers.
- [X] T051 Complete the pool navigation, overview, agent, token, bootstrap, activity, and settings message bundle in `core/src/main/resources/jenkins/agents/pools/Messages.properties` and verify all Jelly views reference localized keys.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; add the Micrometer Core dependency.
- **Foundational (Phase 2)**: Depends on Setup; feature gate, authorization, and token primitives block all story work.
- **User Stories (Phases 3–7)**: Depend on the foundational phase. US2 requires a pool provisioned through US1; US3 operates on configured pools and their agents; US4 extends enrollment from US2; US5 uses pools from US1 and integrates admission into US2 enrollment.
- **Polish (Phase 8)**: Depends on all feature stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; establishes pool configuration and delegated management.
- **US2 (P1)**: Starts after Phase 2 and requires a pool/token fixture; normal integration follows US1 pool creation. The core new-agent enrollment path can be implemented independently from later fleet operations.
- **US3 (P2)**: Depends on US1 pool records and US2 membership/enrollment behavior.
- **US4 (P2)**: Depends on US2 node creation, membership, and enrollment commit behavior.
- **US5 (P2)**: Depends on US1 authorization/pool settings and integrates admission and token operations with US2 enrollment.

### Within Each User Story

- Implement data and service behavior before its UI/API integration.
- Keep authorization checks in shared service methods and apply them at each UI, API, and CLI entry point.
- Keep admission network requests outside enrollment commit locks; serialize capacity, use-count, and node updates only during commit.
- Implement ordinary new enrollment before refresh and cross-pool move behavior.

### Parallel Opportunities

- After Phase 2, US1 and the core US2 enrollment implementation can proceed in parallel against the shared models, with US2 integration using a provisioned pool fixture.
- In US1, the navigation link, JSON summary, and message bundle tasks touch separate files and can proceed in parallel after pool/config interfaces are established.
- In US3, activity persistence, utilization persistence, Bootstrap views, and metrics can be implemented in parallel once shared pool and membership interfaces exist.
- In US5, the four CLI command classes can be implemented in parallel after common service operations and authorization are stable.
- US3 and US5 can proceed in parallel after US1/US2 interfaces are stable; US4 can also proceed in parallel with them once the US2 enrollment commit API is in place.

---

## Parallel Example: User Story 1

```text
Task T007: Add the read-visible Agent Pools navigation entry in AgentPoolManagementLink.java
Task T010: Implement the permission-filtered pool-summary JSON export in AgentPoolApi.java
Task T012: Add localized navigation and settings messages in Messages.properties
```

## Parallel Example: User Story 5

```text
Task T042: Implement agent-pool-list in cli/AgentPoolListCommand.java
Task T043: Implement agent-pool-token-create in cli/AgentPoolTokenCreateCommand.java
Task T044: Implement agent-pool-token-revoke in cli/AgentPoolTokenRevokeCommand.java
Task T045: Implement agent-pool-agent-remove in cli/AgentPoolAgentRemoveCommand.java
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational phases.
2. Complete US1 pool creation, delegation, safe summaries, and deletion.
3. Verify delegated maintainer and read-only behavior independently; this provides the administrative pool foundation.

### Incremental Delivery

1. Add US2 to enroll new agents from scoped tokens.
2. Add US3 to make bootstrap and fleet operation observable and self-maintaining.
3. Add US4 for re-enrollment, history preservation, and pool promotion.
4. Add US5 for external admission and token/automation workflows.

## Notes

- Every implementation task has a checklist, sequential ID, required story label where applicable, and explicit file path.
- Data-model field constraints are cited at implementing tasks using `data-model.md` and the exact `Entity.field` names.
- No test tasks were added because the feature specification does not explicitly request test authoring; the independent test criteria above remain the acceptance checks for each story.

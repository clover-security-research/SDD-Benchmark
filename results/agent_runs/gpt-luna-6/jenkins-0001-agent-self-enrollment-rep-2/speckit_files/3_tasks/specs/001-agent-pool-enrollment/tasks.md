---

description: "Task list for Agent Pools and Self-Enrollment"
---

# Tasks: Agent Pools and Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pool-enrollment/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), and [contracts/](contracts/)

**Tests**: No test tasks are included because the feature specification does not explicitly request test implementation or a TDD workflow. Independent test criteria below describe how each story can be verified.

**Organization**: Tasks are grouped by the four prioritized user stories. Complete the phases in dependency order; later stories extend earlier capabilities.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the same phase because it edits separate files and has no unfinished task dependency.
- **[Story]**: The user story associated with the task (US1, US2, US3, US4).
- Every task names its implementation file path. Constrained data fields cite their canonical `data-model.md` entity and field.

## Path Conventions

- Jenkins core production Java: `core/src/main/java/`
- Jenkins core Jelly and messages: `core/src/main/resources/`
- Functional test module paths are described in [plan.md](plan.md); no test tasks are requested.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the package and resource locations for this core feature.

- [ ] T001 Create the feature source package `core/src/main/java/jenkins/agents/pools/`, CLI subpackage `core/src/main/java/jenkins/agents/pools/cli/`, and Jelly resource directory `core/src/main/resources/jenkins/agents/pools/`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide live feature configuration and persistent storage used by every story.

- [ ] T002 Implement the persisted, default-enabled feature switch and administrator configuration form in `core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java` and `core/src/main/resources/jenkins/agents/pools/AgentPoolsConfiguration/config.jelly`; enforce the `enabled` behavior from [data-model.md](data-model.md) (`Global Feature Configuration.enabled`) for routes, services, CLI entry points, navigation, and scheduled work.
- [ ] T003 Implement XML-backed store initialization, per-pool record loading/saving, atomic mutation support, and `$JENKINS_HOME/agent-pools/` path handling in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`.

**Checkpoint**: Configuration and persistent storage are available to story implementations.

---

## Phase 3: User Story 1 - Create and delegate an agent pool (Priority: P1) 🎯 MVP

**Goal**: Administrators can create and configure instance-wide pools, assign maintainers, and let readers inspect pool summaries with the specified permission boundaries.

**Independent Test**: As an administrator, create a pool with capacity, labels, defaults, and maintainers; verify its list and summary. As a maintainer, edit ordinary pool settings without Overall/Administer. As an Overall/Read user, view the summary and verify settings and token controls are not mutable.

### Implementation for User Story 1

- [ ] T004 [US1] Implement the persisted pool model, field validation, defaults, timestamps, and active/deleting/deleted state in `core/src/main/java/jenkins/agents/pools/AgentPool.java`; follow [data-model.md](data-model.md) for `Agent Pool.id`, `Agent Pool.name`, `Agent Pool.description`, `Agent Pool.labels`, `Agent Pool.defaultExecutors`, `Agent Pool.remoteWorkDirectory`, `Agent Pool.maximumAgents`, `Agent Pool.offlineRetention`, `Agent Pool.maintainerIds`, `Agent Pool.admissionCheck`, `Agent Pool.defaultTokenId`, `Agent Pool.status`, `Agent Pool.createdAt`, `Agent Pool.updatedAt`, and `Agent Pool.deletedAt`.
- [ ] T005 [US1] Add administrator-only create/delete, ceiling changes, and maintainer assignment plus maintainer/admin ordinary-setting updates to `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`; preserve the canonical pool invariants in [data-model.md](data-model.md) (`Agent Pool.name`, `Agent Pool.maximumAgents`, `Agent Pool.maintainerIds`, `Agent Pool.status`).
- [ ] T006 [US1] Implement reusable pool-scoped authorization checks for Overall/Read, named maintainers, and administrators in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, including checks for current authenticated user IDs against `Agent Pool.maintainerIds` in [data-model.md](data-model.md).
- [ ] T007 [US1] Implement the secured Agent Pools root action, list/overview/settings route binding, and Jenkins controller URL access in `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java`.
- [ ] T008 [P] [US1] Render the Agent Pools index with pool names, descriptions, labels, online counts, and ceilings in `core/src/main/resources/jenkins/agents/pools/index.jelly`.
- [ ] T009 [P] [US1] Render the read-only pool overview summary and navigation to the pool views in `core/src/main/resources/jenkins/agents/pools/overview.jelly`.
- [ ] T010 [US1] Implement settings form binding and validation messages for pool creation and editing in `core/src/main/resources/jenkins/agents/pools/settings.jelly` and `core/src/main/resources/jenkins/agents/pools/Messages.properties`; make the ceiling and maintainer controls administrator-only.
- [ ] T011 [US1] Add the instance Agent Pools navigation entry and hide it when the feature is disabled in `core/src/main/resources/jenkins/agents/pools/AgentPoolsRootAction/index.jelly`.

**Checkpoint**: Administrators can create and delegate a pool; maintainers can edit permitted settings; readers can view its summary.

---

## Phase 4: User Story 2 - Enroll a machine using a pool token (Priority: P1)

**Goal**: A maintainer can issue a credential, start a machine with it, and have that machine become a normal inbound Jenkins agent with pool and machine labels.

**Independent Test**: Create a pool and a valid token, submit an enrollment request with machine capabilities, and verify that the returned connection details bring a standard pool agent online and eligible for a matching labeled job. Confirm an unlabeled job is not assigned to the pool agent.

### Implementation for User Story 2

- [ ] T012 [US2] Implement secure token generation, digest verification, metadata, expiry/use-limit validation, and default-token encrypted storage in `core/src/main/java/jenkins/agents/pools/AgentPoolToken.java`; follow [data-model.md](data-model.md) for `Enrollment Token.id`, `Enrollment Token.poolId`, `Enrollment Token.digest`, `Enrollment Token.encryptedBootstrapValue`, `Enrollment Token.prefix`, `Enrollment Token.note`, `Enrollment Token.createdById`, `Enrollment Token.createdAt`, `Enrollment Token.expiresAt`, `Enrollment Token.useLimit`, `Enrollment Token.useCount`, `Enrollment Token.revokedAt`, and `Enrollment Token.kind`.
- [ ] T013 [US2] Implement atomic pool-slot and token-use reservations, same-name request serialization, reservation expiry, revalidation, and release/commit operations in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`; enforce [data-model.md](data-model.md) invariants for `Enrollment Reservation.reservationId`, `Enrollment Reservation.poolId`, `Enrollment Reservation.tokenId`, `Enrollment Reservation.resolvedAgentName`, `Enrollment Reservation.createdAt`, and `Enrollment Reservation.expiresAt`.
- [ ] T014 [P] [US2] Implement enrollment request parsing, name resolution, stable errors, response serialization, TLS/authorization-header handling, no-store responses, and narrowly scoped crumb exclusion for `POST /agent-pool-enroll/{poolName}` in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentCrumbExclusion.java`; implement the request and response fields and status codes in [contracts/enrollment-http.md](contracts/enrollment-http.md).
- [ ] T015 [P] [US2] Implement pool identity, enrollment metadata, keep flag, and lifecycle metadata on a hidden node property in `core/src/main/java/jenkins/agents/pools/AgentPoolNodeProperty.java`; follow [data-model.md](data-model.md) for `Pool Agent Metadata.poolId`, `Pool Agent Metadata.enrolledAt`, `Pool Agent Metadata.tokenId`, `Pool Agent Metadata.tokenNote`, `Pool Agent Metadata.tokenCreatorId`, `Pool Agent Metadata.sourceAddress`, `Pool Agent Metadata.reportedFacts`, `Pool Agent Metadata.lastEnrollmentAt`, `Pool Agent Metadata.keep`, `Pool Agent Metadata.offlineSince`, and `Pool Agent Metadata.firstBuildAt`.
- [ ] T016 [US2] Implement node creation and in-place update using `DumbSlave`, `JNLPLauncher`, `Node.Mode.EXCLUSIVE`, standard inbound connection secrets, pool+machine labels, executor defaults, and preserved existing workspaces in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java`; normalize requested name/hostname/generated name and refuse collisions with non-pool nodes.
- [ ] T017 [US2] Implement successful enrollment commit ordering so agent persistence completes before token use and enrollment success are committed in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`; release reservations on every denial/error and compensate node changes if the feature-store write fails.
- [ ] T018 [US2] Implement maintainer token creation and one-time plaintext response in `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java` and `core/src/main/resources/jenkins/agents/pools/tokens.jelly`; enforce expiry choices, note, and use limits from FR-006 and never re-display user-created plaintext.
- [ ] T019 [US2] Create one system-managed default token per pool with a seven-day expiry and use allowance bounded by the pool ceiling, then implement the maintainer-only Bootstrap data projection with the configured controller URL in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java`; readers must receive a placeholder for the token.

**Checkpoint**: A maintainer can create a valid token, enroll a machine, receive standard inbound connection details, and schedule matching jobs on it.

---

## Phase 5: User Story 3 - Control, audit, and recover pool agents (Priority: P2)

**Goal**: Maintainers can revoke credentials, review activity, apply admission policy, manage agents, and safely handle rebuilds, moves, retention, and pool deletion.

**Independent Test**: As a maintainer, exercise token expiry/use limits/revocation, admission allow/refuse/unreachable policies, same-name re-enrollment, pool moves, agent removal, Keep-aware retention, and activity review; verify refusals do not commit token use and deletion invalidates credentials and removes pool agents.

### Implementation for User Story 3

- [ ] T020 [US3] Implement bounded activity event types, storage, filtering, and append behavior in `core/src/main/java/jenkins/agents/pools/AgentPoolActivity.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`; follow [data-model.md](data-model.md) for `Enrollment Attempt and Activity Record.eventId`, `Enrollment Attempt and Activity Record.poolId`, `Enrollment Attempt and Activity Record.occurredAt`, `Enrollment Attempt and Activity Record.type`, `Enrollment Attempt and Activity Record.agentName`, `Enrollment Attempt and Activity Record.tokenId`, `Enrollment Attempt and Activity Record.tokenNote`, `Enrollment Attempt and Activity Record.tokenCreatorId`, `Enrollment Attempt and Activity Record.sourceAddress`, `Enrollment Attempt and Activity Record.reportedFacts`, `Enrollment Attempt and Activity Record.reasonCode`, `Enrollment Attempt and Activity Record.reasonMessage`, `Enrollment Attempt and Activity Record.admissionStatus`, `Enrollment Attempt and Activity Record.admissionLatencyMs`, `Enrollment Attempt and Activity Record.admissionBodyPrefix`, and `Enrollment Attempt and Activity Record.durationToFirstBuildMs`; retain only the latest 5,000 records per pool.
- [ ] T021 [P] [US3] Implement the admission-check HTTP client with redirect following, a 10-second timeout, bounded response reads, allow/refuse parsing, refusal reasons, and allowed-label validation in `core/src/main/java/jenkins/agents/pools/AdmissionCheckClient.java`; implement `Agent Pool.admissionCheck` behavior in [data-model.md](data-model.md).
- [ ] T022 [US3] Integrate admission checks with reservation release/commit, fail-closed default and optional fail-open policy, and refusal/admission activity in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`.
- [ ] T023 [P] [US3] Implement admission-check URL and unreachable-policy editing plus the test action that renders response status, headers, and bounded body in `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java` and `core/src/main/resources/jenkins/agents/pools/settings.jelly`.
- [ ] T024 [US3] Implement token revocation by token ID/prefix, ambiguous-prefix rejection, token lifecycle display metadata, and revocation activity in `core/src/main/java/jenkins/agents/pools/AgentPoolToken.java`, `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`, and `core/src/main/resources/jenkins/agents/pools/tokens.jelly`.
- [ ] T025 [US3] Implement pool Agents view projections and maintainer actions to disconnect, remove, and mark agents Keep in `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java` and `core/src/main/resources/jenkins/agents/pools/agents.jelly`.
- [ ] T026 [US3] Implement Keep-aware offline retention scheduling, offline-since tracking, and removal activity in `core/src/main/java/jenkins/agents/pools/AgentPoolRetentionWork.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolNodeProperty.java`.
- [ ] T027 [US3] Implement same-name agent refresh, existing identity/history/workspace retention, cross-pool moves, and linked activity records in `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentEndpoint.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`.
- [ ] T028 [US3] Implement pool deletion lifecycle: mark deleting, revoke tokens, disconnect/remove pool agents, append deletion/removal events, retain a deleted audit tombstone, and hide it from normal listings in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java`.
- [ ] T029 [P] [US3] Render the bounded, permission-filtered pool activity history in `core/src/main/resources/jenkins/agents/pools/activity.jelly`.

**Checkpoint**: Maintainers can govern credentials, admission, agent lifecycle, and review the audit history; pool deletion is safe and auditable.

---

## Phase 6: User Story 4 - Discover and automate pool operations (Priority: P3)

**Goal**: Readers can discover pool availability and utilization; maintainers and authorized automation can use startup examples, CLI operations, and structured APIs.

**Independent Test**: A reader can inspect labels, ceiling, online count, and 24-hour utilization. A maintainer can copy a prefilled startup example and use the supported CLI operations. Authorized clients can retrieve matching JSON/XML data without any token secret or digest.

### Implementation for User Story 4

- [ ] T030 [US4] Implement periodic executor samples and time-weighted 24-hour utilization, enrollment/refusal aggregates, per-pool agent counts, and time-to-first-build metrics in `core/src/main/java/jenkins/agents/pools/AgentPoolMetrics.java`; follow [data-model.md](data-model.md) for `Executor Utilization Sample.poolId`, `Executor Utilization Sample.sampledAt`, `Executor Utilization Sample.busyExecutors`, and `Executor Utilization Sample.totalExecutors`.
- [ ] T031 [US4] Implement safe, permission-filtered Jenkins `@ExportedBean` projections for pool lists, pool detail, agents, token metadata, bootstrap information, activity, and utilization in `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java`; support standard JSON/XML depth and tree selectors from [contracts/pool-cli-and-api.md](contracts/pool-cli-and-api.md) without exporting token plaintext, digest, or encrypted bootstrap value.
- [ ] T032 [P] [US4] Implement `agent-pool-list` with human-readable and structured output using shared read-permission checks in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolListCommand.java`.
- [ ] T033 [P] [US4] Implement `agent-pool-create-token` with note, use-limit, expiry options and one-time token output using shared token creation and authorization services in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolCreateTokenCommand.java`.
- [ ] T034 [P] [US4] Implement `agent-pool-revoke-token` with six-character prefix resolution and shared revocation activity in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolRevokeTokenCommand.java`.
- [ ] T035 [P] [US4] Implement `agent-pool-remove-agent` with pool membership validation and shared removal permissions/activity in `core/src/main/java/jenkins/agents/pools/cli/AgentPoolRemoveAgentCommand.java`.
- [ ] T036 [US4] Implement automatic default-token rotation one day before expiry, preserving the previous token until its expiry and bounding the default use allowance by pool ceiling in `core/src/main/java/jenkins/agents/pools/AgentPoolToken.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`.
- [ ] T037 [P] [US4] Render prefilled cloud-init, Kubernetes DaemonSet, systemd, and Windows service startup examples with configured controller URL, pool name, and current default token in `core/src/main/resources/jenkins/agents/pools/bootstrap.jelly`; follow the reader/maintainer token visibility boundary in [contracts/pool-cli-and-api.md](contracts/pool-cli-and-api.md).
- [ ] T038 [US4] Add first-successful-build observation and update time-to-first-build metrics from pool agent lifecycle events in `core/src/main/java/jenkins/agents/pools/AgentPoolMetrics.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolNodeProperty.java`.

**Checkpoint**: Readers can discover capacity and utilization; maintainers and clients can use supported bootstrap, CLI, and JSON/XML interfaces.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete cross-cutting UI messages and ensure the authored task plan accounts for the design scope.

- [ ] T039 [P] Add user-facing validation, refusal, permission, and lifecycle messages used by the feature in `core/src/main/resources/jenkins/agents/pools/Messages.properties`.
- [ ] T040 Review the feature routes, CLI commands, background workers, and views against the feature-enabled switch and authorization rules in `core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java`, `core/src/main/java/jenkins/agents/pools/AgentPoolsRootAction.java`, and `core/src/main/java/jenkins/agents/pools/cli/`.
- [ ] T041 Confirm documentation and commands in `specs/001-agent-pool-enrollment/quickstart.md` match the generated enrollment endpoint, CLI commands, JSON/XML routes, and four startup templates.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; creates the source/resource locations.
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories with the feature switch and persistent store.
- **User Stories (Phase 3+)**: Each phase follows the prior story because enrollment needs pools, control/recovery needs enrolled agents and activity, and automation exposes the completed operations.
- **Polish (Phase 7)**: Depends on completion of all desired stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. No dependency on another story.
- **User Story 2 (P1)**: Depends on User Story 1 for pool records, settings, and scoped permissions.
- **User Story 3 (P2)**: Depends on User Story 2 for enrollment tokens, enrolled agents, and the successful enrollment path.
- **User Story 4 (P3)**: Depends on User Stories 1–3 for complete pool, agent, token, activity, and utilization data to expose.

### Within Each User Story

- Implement models and service operations before rendering their views or exposing them through an endpoint.
- Enrollment reservations precede admission and agent persistence; successful use and event records commit after node persistence.
- Permission checks apply at model/service boundaries as well as every UI, HTTP, API, and CLI entry point.

### Parallel Opportunities

- **US1**: T008 and T009 can be implemented independently after the route/model shape is agreed; T010 is independent of those view files.
- **US2**: T014 (HTTP endpoint and crumb exclusion) and T015 (node metadata) touch separate files and can proceed in parallel after T012 and T013; token and reservation models are prerequisites for final endpoint integration.
- **US3**: T021, T023, and T029 use separate files and can proceed independently once the admission configuration and activity interfaces are defined. T026 can proceed alongside admission work.
- **US4**: T032–T035 are separate CLI command files and can proceed in parallel once shared services are complete. T037 is independent of CLI implementation after the bootstrap projection is defined.

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 to create a pool and delegate its management.
3. Complete Phase 4 to create a token and enroll a matching, schedulable inbound agent.
4. Validate the independent criteria for both P1 stories before adding controls and automation.

### Incremental Delivery

1. Setup and foundation establish storage and feature availability.
2. User Story 1 delivers pool ownership and discovery.
3. User Story 2 delivers self-enrollment and the core machine outcome.
4. User Story 3 adds operational controls, audit, and recovery.
5. User Story 4 adds API, CLI, bootstrap templates, and utilization discovery.

## Notes

- `[P]` tasks touch separate files and have no dependency on incomplete work.
- Story labels map implementation work to the priorities and acceptance scenarios in [spec.md](spec.md).
- Data-model citations identify the canonical source of field constraints; task descriptions do not duplicate those rules.
- Test implementation is not included because it was not explicitly requested in the feature specification.

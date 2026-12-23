---

description: "Actionable task list for Agent Pools and Self-Enrollment"
---

# Tasks: Agent Pools and Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-self-enrollment/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/enrollment-api.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request test implementation. Each story below states an independent verification criterion.

**Organization**: Tasks are grouped by user story to enable independent implementation and verification of each increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the same phase because they change separate files and have no unfinished dependencies.
- **[Story]**: Maps a task to a user story in `spec.md`.
- Every task description names its implementation file path.

## Path Conventions

- Core implementation: `core/src/main/java/` and `core/src/main/resources/`
- JenkinsRule integration source set, if later requested: `test/src/test/java/`

## Phase 1: Setup

**Purpose**: Project initialization.

The existing Jenkins core Maven module, Java toolchain, UI resources, and test source sets already satisfy the plan. No module or dependency setup task is needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persisted domain models, feature-wide configuration, and storage required by every story.

- [ ] T001 [P] Implement the pool configuration model, validation, and defaults in `core/src/main/java/jenkins/agents/pools/AgentPool.java`; apply the canonical definitions in `data-model.md` for `Agent pool.id`, `Agent pool.description`, `Agent pool.labels`, `Agent pool.defaultExecutors`, `Agent pool.linuxRemoteDirectory`, `Agent pool.windowsRemoteDirectory`, `Agent pool.agentCeiling`, `Agent pool.offlineRetention`, `Agent pool.maintainerIds`, `Agent pool.admission`, `Agent pool.tokens`, `Agent pool.agents`, `Agent pool.activity`, `Agent pool.createdAt`, and `Agent pool.updatedAt`.
- [ ] T002 [P] Implement enrollment-token generation, digest storage, lifecycle state, and safe metadata accessors in `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java`; apply the canonical definitions in `data-model.md` for `Enrollment token.id`, `Enrollment token.digest`, `Enrollment token.prefix`, `Enrollment token.note`, `Enrollment token.creatorId`, `Enrollment token.createdAt`, `Enrollment token.expiresAt`, `Enrollment token.useLimit`, `Enrollment token.successfulUses`, `Enrollment token.revokedAt`, and `Enrollment token.isBootstrapDefault`.
- [ ] T003 [P] Implement pool-agent metadata and reconciliation fields in `core/src/main/java/jenkins/agents/pools/PoolAgentMetadata.java`; apply the canonical definitions in `data-model.md` for `Pool agent metadata.nodeName`, `Pool agent metadata.poolId`, `Pool agent metadata.tokenId`, `Pool agent metadata.enrolledAt`, `Pool agent metadata.lastEnrolledAt`, `Pool agent metadata.facts`, `Pool agent metadata.reportedLabels`, `Pool agent metadata.image`, `Pool agent metadata.keep`, and `Pool agent metadata.enrollmentToFirstBuildMillis`.
- [ ] T004 [P] Implement secret-free, serializable activity records in `core/src/main/java/jenkins/agents/pools/PoolActivityEntry.java`; apply the canonical definitions in `data-model.md` for `Pool activity entry.timestamp`, `Pool activity entry.eventType`, `Pool activity entry.actorId`, `Pool activity entry.nodeName`, `Pool activity entry.hostname`, `Pool activity entry.tokenId`, `Pool activity entry.tokenPrefix`, `Pool activity entry.tokenNote`, `Pool activity entry.tokenCreatorId`, `Pool activity entry.sourceAddress`, `Pool activity entry.facts`, `Pool activity entry.reason`, `Pool activity entry.admission`, and `Pool activity entry.durationMillis`.
- [ ] T005 [P] Add persisted instance-wide feature enablement, defaulting to enabled, in `core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java`; expose an administrator-only setting and a shared enabled-state check for UI and enrollment handlers.
- [ ] T006 Implement Jenkins `Saveable`/`XmlFile` pool loading, saving, lookup, uniqueness checks, activity retention capped at 5,000 entries, and node-metadata reconciliation in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`.
- [ ] T007 Implement pool-specific read/manage permission checks and the administrator-only gates for pool creation/deletion, ceiling changes, and maintainer assignment in `core/src/main/java/jenkins/agents/pools/AgentPool.java`; preserve applicable Jenkins `Computer` permissions for agent actions.

**Checkpoint**: The pool domain can be loaded and saved independently of native Jenkins nodes, with shared permission and feature-enabled state available to all stories.

---

## Phase 3: User Story 1 - Create and manage a team pool (Priority: P1)

**Goal**: Administrators create and own pools; maintainers manage permitted settings and credentials; readers see a safe overview.

**Independent Test**: Create a pool as an administrator, assign a maintainer, update allowed settings and create/revoke a token as that maintainer, then verify an Overall/Read user can see capacity and labels but cannot mutate the pool or view token values.

### Implementation for User Story 1

- [ ] T008 [US1] Implement pool list, overview, create/edit/delete, settings, and token management routes with explicit POST and pool authorization checks in `core/src/main/java/jenkins/agents/pools/PoolRootAction.java`; initialize each new pool's seven-day Bootstrap token, accept supported note and expiry choices with a positive use limit no greater than the pool ceiling, disclose each new token value only in its creation response, and on deletion remove member nodes and invalidate tokens before deleting pool data.
- [ ] T009 [P] [US1] Add the pool navigation entry for Overall/Read users and contextual dashboard and Nodes links in `core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java` and `core/src/main/java/jenkins/agents/pools/PoolNavigationActionFactory.java`.
- [ ] T010 [P] [US1] Build Overview, Agents, Tokens, Bootstrap, Activity, and Settings Jelly pages with safe overview counts, labels, 24-hour executor utilization, and token metadata in `core/src/main/resources/jenkins/agents/pools/PoolRootAction/index.jelly` and the story-specific page Jelly files under `core/src/main/resources/jenkins/agents/pools/PoolRootAction/`.
- [ ] T011 [US1] Enforce instance disablement by hiding Agent Pools navigation and rejecting pool UI actions when the persisted setting is disabled in `core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java` and `core/src/main/java/jenkins/agents/pools/PoolRootAction.java`.

**Checkpoint**: An administrator and maintainer can manage a pool through the UI, while a read-only user can see the overview without seeing credentials.

---

## Phase 4: User Story 2 - Enroll a machine and connect it as an agent (Priority: P1)

**Goal**: A machine authenticates with a pool token, reserves quota, becomes a native exclusive inbound agent, and receives connection details or a clear machine-readable error.

**Independent Test**: Enroll without a Jenkins user session using a valid token, connect the returned inbound agent, and verify matching-label jobs run while unlabelled jobs do not; verify invalid credentials and quota conflicts return distinct error codes.

### Implementation for User Story 2

- [ ] T012 [US2] Implement the userless HTTPS bearer-token enrollment route, JSON parsing and validation, 64 KiB body limit, name-selection order, normalization, feature-disabled rejection, and structured error responses in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java`; apply the canonical definitions in `data-model.md` for `Machine report.name`, `Machine report.hostname`, `Machine report.operatingSystem`, `Machine report.architecture`, `Machine report.javaVersion`, `Machine report.labels`, `Machine report.executors`, and `Machine report.facts`.
- [ ] T013 [US2] Add atomic pool-slot and token-use reservation, commit, and rollback operations that count in-flight attempts in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`; apply the canonical limits in `data-model.md` for `Agent pool.agentCeiling`, `Enrollment token.useLimit`, and `Enrollment token.successfulUses`.
- [ ] T014 [US2] Create ordinary exclusive-mode `DumbSlave` nodes with `JNLPLauncher`, configured root URL, merged initial pool/machine labels, executor defaults, OS-specific remote work directories, and native inbound connection details in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java`.
- [ ] T015 [US2] Record successful enrollment and refusal events without token cleartext, and return the contract's status codes and response fields from `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`.

**Checkpoint**: A valid enrollment creates a normal Jenkins agent and returns its connection details; invalid token, conflict, capacity, and disabled-feature outcomes are distinguishable.

---

## Phase 5: User Story 3 - Reuse machines and route work by reported capabilities (Priority: P2)

**Goal**: Re-enrollment refreshes recognized pool agents without losing node identity, and pool moves update both pools and label sets.

**Independent Test**: Re-enroll the same managed agent with changed facts and labels and confirm history/workspace persist while stale labels disappear; move it with another pool's token and confirm both pools show the move. A same-named manually managed node must remain unchanged and produce a conflict.

### Implementation for User Story 3

- [ ] T016 [US3] Refresh only recognized pool-owned native nodes on repeat enrollment, updating executor count, facts, reported labels, token metadata, and last-enrollment time while retaining node identity and build history in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java` and `core/src/main/java/jenkins/agents/pools/PoolAgentMetadata.java`; apply the canonical refresh rules in `data-model.md` for `Pool agent metadata.nodeName`, `Pool agent metadata.tokenId`, `Pool agent metadata.lastEnrolledAt`, `Pool agent metadata.facts`, and `Pool agent metadata.reportedLabels`.
- [ ] T017 [US3] Refuse name collisions with non-pool nodes and implement pool-to-pool membership moves with activity entries in both source and destination pools in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java`.
- [ ] T018 [US3] Rebuild the complete label set on each successful enrollment from current pool labels, reported labels, OS, architecture, and approved labels, removing stale values in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java`.

**Checkpoint**: Refresh and move preserve the node's Jenkins identity, prevent takeover of manually managed nodes, and leave each pool's membership and labels current.

---

## Phase 6: User Story 4 - Bootstrap fleets and govern enrollment (Priority: P2)

**Goal**: Maintainers can bootstrap common environments, apply optional admission decisions, rotate default credentials, and inspect bounded activity.

**Independent Test**: Use each Bootstrap example with the current default token; exercise admission allow, refusal, timeout, malformed response, and redirect; verify fail-open/closed behavior and safe activity records without creating an agent through Test Hook.

### Implementation for User Story 4

- [ ] T019 [P] [US4] Implement the bounded admission HTTP client, encrypted shared-secret handling, 10-second timeout, no-redirect policy, fail-open/closed decision, response sanitization, and latency measurement in `core/src/main/java/jenkins/agents/pools/AdmissionClient.java`; apply the canonical definitions in `data-model.md` for `Agent pool.admission`, `Admission result.outcome`, `Admission result.reason`, `Admission result.labels`, `Admission result.status`, `Admission result.headers`, `Admission result.bodyPreview`, and `Admission result.latencyMillis`.
- [ ] T020 [US4] Invoke admission between quota reservation and node commit without holding pool locks across HTTP, apply labels only from approvals, and release reservations on refusal/failure in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java`.
- [ ] T021 [P] [US4] Implement cloud-init, Kubernetes DaemonSet, systemd, and Windows service Bootstrap templates using the configured controller root URL, pool ID, current default token, and returned agent connection fields in `core/src/main/resources/jenkins/agents/pools/PoolRootAction/Bootstrap/index.jelly`.
- [ ] T022 [US4] Add a Test Hook action that invokes the configured admission client without creating an agent and displays sanitized status, safe headers, and bounded body output in `core/src/main/java/jenkins/agents/pools/PoolRootAction.java` and `core/src/main/resources/jenkins/agents/pools/PoolRootAction/Admission/index.jelly`.
- [ ] T023 [US4] Implement scheduled default-token rotation one day before expiry while preserving the previous token until its expiry in `core/src/main/java/jenkins/agents/pools/PoolRetentionWork.java`; apply the canonical lifecycle definitions in `data-model.md` for `Enrollment token.expiresAt` and `Enrollment token.isBootstrapDefault`.
- [ ] T024 [US4] Append admission outcomes, enrollment outcomes, token changes, removals, and pool moves to bounded activity and render authorized activity details in `core/src/main/java/jenkins/agents/pools/AgentPoolStore.java` and `core/src/main/resources/jenkins/agents/pools/PoolRootAction/Activity/index.jelly`.

**Checkpoint**: Bootstrap uses the current credential, admission outcomes are enforced without holding quota locks during HTTP, and activity is bounded and secret-free.

---

## Phase 7: User Story 5 - Observe, retain, and administer pool agents (Priority: P3)

**Goal**: Maintainers inspect agent status and workload, disconnect/remove agents, mark Keep, and clean up stale offline agents.

**Independent Test**: Inspect multiple enrolled agents and their reported details, disconnect/remove one, then verify an offline agent is removed after its pool retention interval unless Keep is set; token-based removal affects only agents enrolled with that token.

### Implementation for User Story 5

- [ ] T025 [US5] Populate the Agents view with native status, labels, executors, enrollment time, token note, image fact, and most recent build in `core/src/main/java/jenkins/agents/pools/PoolRootAction.java` and `core/src/main/resources/jenkins/agents/pools/PoolRootAction/Agents/index.jelly`.
- [ ] T026 [US5] Add authorized disconnect, remove, Keep, and unkeep POST actions that honor pool and Jenkins Computer permissions and append actor-attributed activity in `core/src/main/java/jenkins/agents/pools/PoolRootAction.java` and `core/src/main/java/jenkins/agents/pools/PoolAgentMetadata.java`.
- [ ] T027 [US5] Add token-prefix agent removal that selects only pool agents whose latest enrollment token matches the selected token and applies normal Computer permissions in `core/src/main/java/jenkins/agents/pools/PoolRootAction.java`.
- [ ] T028 [P] [US5] Implement scheduled offline-agent retention cleanup using each pool's current duration, preserving Keep agents and recording removals in `core/src/main/java/jenkins/agents/pools/PoolRetentionWork.java`; apply the canonical definitions in `data-model.md` for `Agent pool.offlineRetention` and `Pool agent metadata.keep`.

**Checkpoint**: Pool agents remain ordinary Jenkins nodes, all actions honor both permission layers, and retention respects Keep.

---

## Phase 8: User Story 6 - Manage pools through automation and command-line tools (Priority: P3)

**Goal**: Authorized users automate pool/token/agent operations and retrieve caller-authorized JSON/XML data and metrics.

**Independent Test**: Run list, token create/revoke, and agent removal CLI commands with authorized and unauthorized users; request JSON/XML and expanded data and verify caller visibility and absence of token values and secrets.

### Implementation for User Story 6

- [ ] T029 [P] [US6] Implement `agent-pool-list` with caller-filtered output and pool read authorization in `core/src/main/java/hudson/cli/AgentPoolListCommand.java`.
- [ ] T030 [P] [US6] Implement `agent-pool-token-create` with note, use count, `1h`, `24h`, `7d`, and CLI-only `0` lifetime options in `core/src/main/java/hudson/cli/AgentPoolTokenCreateCommand.java`; apply the canonical definitions in `data-model.md` for `Enrollment token.note`, `Enrollment token.useLimit`, and `Enrollment token.expiresAt`.
- [ ] T031 [P] [US6] Implement token revocation by prefix with immediate enrollment invalidation in `core/src/main/java/hudson/cli/AgentPoolTokenRevokeCommand.java`.
- [ ] T032 [P] [US6] Implement pool-agent removal with pool and Computer permission checks in `core/src/main/java/hudson/cli/AgentPoolAgentRemoveCommand.java`.
- [ ] T033 [US6] Add caller-authorized standard JSON/XML exports and expanded agent, token metadata, Bootstrap, and activity data while excluding token digests, cleartext values, shared secrets, and enrollment agent secrets in `core/src/main/java/jenkins/agents/pools/PoolRootAction.java`.
- [ ] T034 [US6] Implement read-only JSON/XML pool metrics for five-minute enrollment/refusal rates and admission latency, current agent counts, and enrollment-to-first-build duration in `core/src/main/java/jenkins/agents/pools/PoolMetrics.java` and expose them through `core/src/main/java/jenkins/agents/pools/PoolRootAction.java`.

**Checkpoint**: CLI and data interfaces perform the same authorization checks as the UI and return no credential material after its one-time disclosure.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Ensure the feature-wide integration points and documented contracts agree.

- [ ] T035 Confirm all user-facing actions use the configured Jenkins root URL, apply pool edits without restart, and preserve native node/job/computer behavior in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java`, `core/src/main/java/jenkins/agents/pools/PoolRootAction.java`, and `core/src/main/resources/jenkins/agents/pools/PoolRootAction/index.jelly`.
- [ ] T036 Reconcile route names, status codes, error codes, JSON/XML fields, CLI options, and authorization rules with `specs/001-agent-pools-self-enrollment/contracts/enrollment-api.md` in `core/src/main/java/jenkins/agents/pools/AgentEnrollmentAction.java`, `core/src/main/java/jenkins/agents/pools/PoolRootAction.java`, and `core/src/main/java/hudson/cli/AgentPoolListCommand.java`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No build or dependency changes are needed because the plan uses existing Jenkins core infrastructure.
- **Foundational (Phase 2)**: Must complete before story implementation; T001-T005 use separate files and can run in parallel. T006 follows the models, then T007 applies the permission integration in `AgentPool.java` after T001.
- **User Stories (Phases 3-8)**: Begin after Phase 2. US1 establishes pool management and token creation. US2 depends on configured pools/tokens from US1. US3 depends on US2 enrollment. US4 depends on the US2 enrollment reservation flow and adds the admission/bootstrap/audit path. US5 depends on enrolled agents and token metadata from US2/US3. US6 depends on the pool domain and authorization from Phase 2; commands and metrics can proceed independently of one another after the foundation.
- **Polish (Phase 9)**: Depends on all selected stories being complete.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no other story dependency.
- **US2 (P1)**: Uses pools and tokens managed by US1.
- **US3 (P2)**: Extends successful enrollment from US2.
- **US4 (P2)**: Adds admission and Bootstrap behavior to the US2 flow; activity also records US1 and US3 actions.
- **US5 (P3)**: Uses agent metadata from US2/US3 and retention configuration from US1.
- **US6 (P3)**: Uses the shared pool store and permissions; its CLI and export tasks can be delivered independently after Phase 2, while expanded agent data depends on US2/US3 and token metadata depends on US1.

### Parallel Opportunities

- Phase 2 model tasks T001-T005 touch different files and can run in parallel; T006-T007 follow the models.
- US1 navigation T009 and Jelly resources T010 can run in parallel after the root action routes in T008 are agreed.
- US2 quota reservation T013 can be implemented separately from request parsing in T012; native node creation T014 follows both.
- US3 refresh/move T016-T017 and label refresh T018 touch shared enrollment behavior; coordinate integration before merging.
- US4 admission client T019 and Bootstrap templates T021 use separate files and can run in parallel; activity view T024 can proceed separately after the record model exists.
- US5 agent display T025, action handlers T026-T027, and retention work T028 can be split across view, action, and scheduler files, integrating through the shared store.
- US6 CLI tasks T029-T032 each use separate command classes and can run in parallel; API export T033 and metrics T034 can proceed in parallel after the root action API shape is defined.

## Parallel Example: User Story 1

```text
After T008 defines the view/action model:
Task: T009 navigation links in AgentPoolsLink.java and PoolNavigationActionFactory.java
Task: T010 Jelly views in core/src/main/resources/jenkins/agents/pools/PoolRootAction/
```

## Parallel Example: User Story 2

```text
Task: T012 request parsing and enrollment route in AgentEnrollmentAction.java
Task: T013 reservation primitives in AgentPoolStore.java
Integrate both before T014 creates or refreshes a native node.
```

## Parallel Example: User Story 3

```text
Task: T016 recognized-node refresh in AgentEnrollmentAction.java and PoolAgentMetadata.java
Task: T017 pool move recording in AgentPoolStore.java
Coordinate the shared enrollment integration before completion.
```

## Parallel Example: User Story 4

```text
Task: T019 admission transport and response handling in AdmissionClient.java
Task: T021 Bootstrap examples in core/src/main/resources/jenkins/agents/pools/PoolRootAction/Bootstrap/
Integrate the admission client into enrollment through T020.
```

## Parallel Example: User Story 5

```text
Task: T025 Agents view in PoolRootAction.java and the Agents Jelly resources
Task: T028 retention scheduler in PoolRetentionWork.java
Integrate both with the shared pool store and permissions.
```

## Parallel Example: User Story 6

```text
Task: T029-T032 CLI commands in their separate core/src/main/java/hudson/cli/ files
Task: T034 metrics implementation in PoolMetrics.java
T033 API exports can proceed alongside these after the exported data shape is agreed.
```

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete the foundational models, persistence, and authorization.
2. Complete US1 pool management and one-time token creation.
3. Complete US2 userless enrollment and native inbound-agent connection.
4. Verify the US1 and US2 independent criteria before broad rollout.

### Incremental Delivery

1. Deliver US1 and US2 as the first usable self-enrollment increment.
2. Add US3 stable refresh and pool moves.
3. Add US4 Bootstrap, admission checks, rotation, and activity.
4. Add US5 fleet operations and retention.
5. Add US6 CLI, expanded exports, and metrics.

### Parallel Team Strategy

1. Complete the shared models and store foundations first.
2. Split independent UI, admission client, retention scheduler, CLI commands, and metrics work by their separate files.
3. Integrate work through the pool store and `PoolRootAction` contracts at each story checkpoint.

## Notes

- Tasks marked `[P]` use separate files and have no unfinished task dependency.
- User-story labels trace implementation work to `spec.md`.
- Model constraints are referenced at the implementing task through `data-model.md` and exact `Entity.field` names.
- Automated test tasks are omitted unless test implementation is explicitly requested by the feature specification.

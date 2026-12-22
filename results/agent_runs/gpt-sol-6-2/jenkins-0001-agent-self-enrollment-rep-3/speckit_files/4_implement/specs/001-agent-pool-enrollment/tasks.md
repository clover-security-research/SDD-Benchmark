---
description: "Implementation tasks for Agent Pools & Self-Enrollment"
---

# Tasks for Agent Pools & Self-Enrollment

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

**Format** — Each task has an ID and repository-relative file paths. [P] identifies work that can proceed alongside the tasks listed in the parallel examples. [US1] through [US4] map to the specification.

Field citations use the model's entity names and prose field names because the model has no Java identifiers. The validation tasks cover the specification's acceptance scenarios and the plan's harness coverage. Proposed new files follow the packages in the plan.

## Phase 1 — Setup

- [X] T001 Establish the Java 21 Maven baseline for core and controller harness modules using `pom.xml`, `core/pom.xml` and `test/pom.xml`. Use existing reactor dependencies and the commands in [quickstart.md](quickstart.md).

## Phase 2 — Foundation

- [X] T002 [P] Define validated pool configuration in `core/src/main/java/jenkins/agentpools/Pool.java` using [data-model.md](data-model.md) for `Pool.internal ID`, `Pool.slug`, `Pool.creator`, `Pool.description`, `Pool.user/group SIDs`, `Pool.membership ceiling`, `Pool.label defaults`, `Pool.allowed atoms`, `Pool.default executor count`, `Pool.maximum executor count`, `Pool.OS-specific roots`, `Pool.retention` and `Pool.admission policy`. Enforce slug uniqueness and capacity-sensitive edits in the registry transaction.
- [X] T003 [P] Define private member state in `core/src/main/java/jenkins/agentpools/PoolMember.java` using [data-model.md](data-model.md) for `Member.node generation ID`, `Member.Jenkins node name`, `Member.pool ID`, `Member.host public key`, `Member.inbound connection credential`, `Member.latest token ID`, `Member.attribution`, `Member.enrollment timestamp`, `Member.approved labels`, `Member.executor count`, `Member.facts`, `Member.Keep flag`, `Member.offline-since` and `Member.first-build timestamp`.
- [X] T004 [P] Centralize the default-on feature switch and operation-level read, pool operator and administrator checks in `core/src/main/java/jenkins/agentpools/AgentPoolFeature.java` and `core/src/main/java/jenkins/agentpools/PoolAuthorization.java`, including user/group delegation and existing Computer permissions.
- [X] T005 [P] Define bounded audit storage and the role-filtered projection in `core/src/main/java/jenkins/agentpools/PoolActivity.java` using [data-model.md](data-model.md) for `Activity and utilization.activity records`, `Activity and utilization.timestamp`, `Activity and utilization.event type`, `Activity and utilization.safe reason`, `Activity and utilization.related member/token IDs`, `Activity and utilization.attribution`, `Activity and utilization.source IP`, `Activity and utilization.facts`, `Activity and utilization.hook status`, `Activity and utilization.hook latency` and `Activity and utilization.hook diagnostics`.
- [X] T006 Implement private XML persistence, staged node changes, atomic state publication and idempotent startup recovery in `core/src/main/java/jenkins/agentpools/PoolRegistry.java`, `core/src/main/java/jenkins/agentpools/PoolJournal.java` and `core/src/main/java/jenkins/model/Nodes.java`. Coordinate all name mutations under one ownership guard and recover before publishing pooled connections or eligibility.
- [X] T007 Wire node ownership and pool authorization into native configuration, disconnect, removal and replacement paths in `core/src/main/java/hudson/model/Computer.java`, `core/src/main/java/hudson/model/Node.java` and `core/src/main/java/jenkins/model/Nodes.java`. Enforce pool membership and trust bounds across native mutations.
- [X] T008 Implement administrator lifecycle services in `core/src/main/java/jenkins/agentpools/PoolAdministration.java`, including atomic pool creation with initial default issuance via the token service interface, hot configuration, gated retirement on deletion and generation checks for deletion and recreation.

## Phase 3 — US1 Bring a machine online from a launch template (P1)

**Goal** — Boot externally provisioned hosts into a pool and run matching jobs.

**Independent test** — Create a pool as administrator, boot from Bootstrap with a matching job queued, and verify the node goes online and starts that job within 60 seconds. Exercise Freestyle, Pipeline and unlabelled placement, plus the concurrency scenario in the quickstart.

- [X] T009 [P] [US1] Add initial-enrollment contract, boot and placement coverage in `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java`, including malformed requests, missing or invalid proof, token errors, normalized collisions, labelled Freestyle and Pipeline placement and unlabelled flyweights.
- [X] T010 [P] [US1] Add quota, last-use, concurrent normalized-name, revoked-token and deletion race coverage, plus restart recovery around persistence failures, in `test/src/test/java/jenkins/agentpools/AgentPoolConcurrencyTest.java`.
- [X] T011 [US1] Define token records and credential services in `core/src/main/java/jenkins/agentpools/PoolToken.java` and `core/src/main/java/jenkins/agentpools/PoolTokens.java` using [data-model.md](data-model.md) for `Token.internal ID`, `Token.pool ID`, `Token.kind`, `Token.display prefix`, `Token.note`, `Token.creator`, `Token.issued instant`, `Token.expiry instant`, `Token.use cap`, `Token.successful use count`, `Token.revocation instant`, `Token.credential digest` and `Token.retrievable encrypted value`. Implement initial issuance, validation, rotation with predecessor overlap and active-default replacement, then connect issuance to `core/src/main/java/jenkins/agentpools/PoolAdministration.java`.
- [X] T012 [US1] Implement bounded single-use challenges and canonical request signature validation in `core/src/main/java/jenkins/agentpools/HostProof.java`. Bind the proof to the pool and request, pin the host key for the initial generation, and wire challenge consumption independently of seat and token accounting.
- [X] T013 [US1] Implement initial enrollment in `core/src/main/java/jenkins/agentpools/PoolEnrollment.java` and `core/src/main/java/jenkins/agentpools/PoolNames.java`, including name precedence and normalization, all-node collision checks, bounded inputs, effective labels and executor validation. Recheck mutable state under the commit guard and publish the node, use count and success activity together after durable commit. Record safe refusals separately.
- [X] T014 [US1] Implement the two HTTPS POST contracts, scoped crumb exclusion, JSON error mapping and non-cacheable response using the configured context-aware controller URL in `core/src/main/java/jenkins/agentpools/PoolEnrollmentAction.java` and `core/src/main/java/jenkins/agentpools/PoolEnrollmentCrumbExclusion.java`.
- [X] T015 [US1] Integrate per-generation inbound credential resolution with `core/src/main/java/jenkins/agents/WebSocketAgents.java` and `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`. Gate native pooled connections on durable membership and generation, including pool deletion and name reuse.
- [X] T016 [US1] Enforce exclusive labelled placement at final scheduling admission and filter all effective label sources, including self and dynamic labels, in `core/src/main/java/hudson/model/Node.java` and `core/src/main/java/hudson/model/Queue.java`. Include implicit-name authorization and flyweight placement.
- [X] T017 [US1] Implement basic pool list, create and Bootstrap views in `core/src/main/java/jenkins/agentpools/AgentPoolsAction.java`, `core/src/main/resources/jenkins/agentpools/AgentPoolsAction/index.jelly` and `core/src/main/resources/jenkins/agentpools/PoolPage/bootstrap.jelly`. Add localized shell enrollment and WebSocket launch templates in `core/src/main/resources/jenkins/agentpools/bootstrap/cloud-init.yml`, `core/src/main/resources/jenkins/agentpools/bootstrap/daemonset.yml`, `core/src/main/resources/jenkins/agentpools/bootstrap/jenkins-agent.service` and `core/src/main/resources/jenkins/agentpools/bootstrap/jenkins-agent.ps1` with host proof, platform-specific roots and role-controlled disclosure.
- [ ] T018 [US1] Verify the initial service, credential and controller integration with `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java` and `test/src/test/java/jenkins/agentpools/AgentPoolConcurrencyTest.java` and exercise all four Bootstrap formats in [quickstart.md](quickstart.md).

## Phase 4 — US2 Delegate pool operations (P1)

**Goal** — Delegate one pool's day-to-day operations while protecting capacity, trust settings and credentials.

**Independent test** — Give a group access to one of two pools. Verify scoped settings, token, bootstrap and agent actions as a member, inspect both pools as a reader, and verify revocation blocks new enrollment while an existing member stays connected.

- [X] T019 [P] [US2] Add delegation and revocation coverage in `test/src/test/java/jenkins/agentpools/AgentPoolAuthorizationTest.java` for role boundaries, native Computer checks, admin-only fields and same-pool management.
- [X] T020 [P] [US2] Add JSON/XML projection coverage in `test/src/test/java/jenkins/agentpools/AgentPoolApiTest.java` for depth one, deeper exports, XML selection, role filtering and absence of credential values.
- [X] T021 [US2] Extend `core/src/main/java/jenkins/agentpools/PoolTokens.java` and `core/src/main/java/jenkins/agentpools/PoolAdministration.java` with ordinary issuance, one-time disclosure, scoped revocation, metadata, token-to-member lookup and separate removal of associated members. Apply administrator-only ceiling, trust bounds and delegation checks on updates.
- [X] T022 [US2] Implement role-filtered read projections and tabs in `core/src/main/java/jenkins/agentpools/PoolReadView.java`, `core/src/main/java/jenkins/agentpools/PoolPage.java`, `core/src/main/resources/jenkins/agentpools/PoolPage/overview.jelly`, `core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly`, `core/src/main/resources/jenkins/agentpools/PoolPage/tokens.jelly`, `core/src/main/resources/jenkins/agentpools/PoolPage/activity.jelly` and `core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly`. Provide CSRF-protected mutations, localized text, non-cacheable credential views and placeholder templates for readers.
- [X] T023 [US2] Connect Manage Jenkins, Nodes and dashboard navigation using `core/src/main/java/jenkins/management/AgentPoolsLink.java`, `core/src/main/resources/hudson/model/ComputerSet/index.jelly` and `core/src/main/resources/jenkins/model/Jenkins/sidepanel.jelly`. Apply feature and read gates throughout.
- [X] T024 [US2] Verify two-pool delegation, revocation and JSON/XML access with `test/src/test/java/jenkins/agentpools/AgentPoolAuthorizationTest.java` and `test/src/test/java/jenkins/agentpools/AgentPoolApiTest.java`.

## Phase 5 — US3 Admit, rebuild and promote hosts (P2)

**Goal** — Check host inventory and preserve a verified node's identity through rebuild or transfer.

**Independent test** — Use approved mock inventory and an existing enrolled member to validate allow, deny and fallback. Refresh at full capacity with the retained key, then transfer with source approval and verify both audit streams. Check that failed moves preserve source membership and that unauthorized claims cannot gain labels or credentials.

- [X] T025 [P] [US3] Add admission contract and controller policy tests in `test/src/test/java/jenkins/agentpools/AgentPoolAdmissionTest.java` for allow, deny, unavailable, destination and redirect checks, secret forwarding, shared deadline and filtered labels.
- [X] T026 [P] [US3] Add refresh and transfer coverage in `test/src/test/java/jenkins/agentpools/AgentPoolIdentityTest.java` for retained identity and workspace, single-use proof and approval, full-pool refresh, failed move rollback and stale connection credentials.
- [X] T027 [P] [US3] Implement the inventory client and result in `core/src/main/java/jenkins/agentpools/AdmissionPolicy.java` and `core/src/main/java/jenkins/agentpools/PoolAdmissionClient.java`. Use [data-model.md](data-model.md) for `Admission policy and result.endpoint`, `Admission policy and result.controller destination policy`, `Admission policy and result.secret`, `Admission policy and result.unavailable behavior`, `Admission policy and result.outcome`, `Admission policy and result.eligible labels`, `Admission policy and result.safe reason`, `Admission policy and result.elapsed time` and `Admission policy and result.diagnostics`. Enforce effective destination and proxy policy at connection time, the end-to-end deadline and sanitized bounded diagnostics.
- [X] T028 [P] [US3] Implement source approvals in `core/src/main/java/jenkins/agentpools/MoveApproval.java` and `core/src/main/java/jenkins/agentpools/PoolMoveApprovals.java` following [data-model.md](data-model.md) for `Move approval.digest`, `Move approval.issuing operator`, `Move approval.source pool`, `Move approval.node generation`, `Move approval.destination pool`, `Move approval.expiry` and `Move approval.consumed state`. Check current source authority at issuance and commit.
- [X] T029 [US3] Integrate inventory into `core/src/main/java/jenkins/agentpools/PoolEnrollment.java` by evaluating the versioned snapshot outside state and queue locks. Enforce explicit denial and fallback, reject stale policy at commit and persist only sanitized hook activity. Map denial and unavailability to the contract responses.
- [X] T030 [US3] Extend `core/src/main/java/jenkins/agentpools/PoolEnrollment.java` and `core/src/main/java/jenkins/agentpools/PoolJournal.java` to authenticate the returning generation with its pinned key, preserve node and workspace on refresh or move, refresh authorized labels and executors, and atomically commit destination capacity, token use, approval consumption and both move audit entries.
- [X] T031 [US3] Expose admission settings and source approval issuance in `core/src/main/java/jenkins/agentpools/PoolPage.java`, `core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly` and `core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly`. Exercise `test/src/test/java/jenkins/agentpools/AgentPoolAdmissionTest.java` and `test/src/test/java/jenkins/agentpools/AgentPoolIdentityTest.java`, including a stalled check while other enrollments complete.

## Phase 6 — US4 Operate and observe the fleet (P2)

**Goal** — Manage credentials from the CLI, retire offline agents and inspect fleet health and activity.

**Independent test** — Issue and revoke through the CLI, disconnect two members and check that only the continuously offline member without Keep is removed. Verify safe admission diagnostics and deletion of a populated pool.

- [X] T032 [P] [US4] Add CLI contract coverage in `test/src/test/java/jenkins/agentpools/AgentPoolCliTest.java` for commands, defaults, prefix ambiguity, access boundaries and disabled invocations.
- [X] T033 [P] [US4] Add controllable-clock lifecycle and observability coverage in `test/src/test/java/jenkins/agentpools/AgentPoolLifecycleTest.java` for rotation, retention, Keep, reconnect, deletion, telemetry and feature-off behavior.
- [X] T034 [P] [US4] Implement list, create token, revoke token and remove member in `core/src/main/java/hudson/cli/ListAgentPoolsCommand.java`, `core/src/main/java/hudson/cli/CreateAgentPoolTokenCommand.java`, `core/src/main/java/hudson/cli/RevokeAgentPoolTokenCommand.java` and `core/src/main/java/hudson/cli/RemoveAgentPoolAgentCommand.java` using the common authorization and mutation services.
- [X] T035 [P] [US4] Implement periodic rotation, offline transitions and retirement in `core/src/main/java/jenkins/agentpools/PoolHousekeeping.java` and `core/src/main/java/jenkins/agentpools/PoolComputerListener.java`. Recheck generation, continuous offline status and Keep under the mutation guard and audit successful removal.
- [X] T036 [P] [US4] Implement telemetry and utilization in `core/src/main/java/jenkins/agentpools/PoolMetrics.java` and `core/src/main/java/jenkins/agentpools/PoolExecutorListener.java` using [data-model.md](data-model.md) for `Activity and utilization.online executor capacity` and `Activity and utilization.busy executor time`. Persist rolling deltas, exclude controller downtime and record first-build latency once per completed enrollment generation. Export aggregate counters and timing with current pool counts and no secrets.
- [X] T037 [US4] Finish agent and Overview projections in `core/src/main/java/jenkins/agentpools/PoolReadView.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/overview.jelly` and `core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly`. Include last build, image fact, token note, utilization empty state and authorized Keep controls. Wire a side-effect-free Settings admission test to `core/src/main/java/jenkins/agentpools/PoolPage.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly` with sanitized status, headers and bounded response content.
- [X] T038 [US4] Verify the CLI, offline lifecycle, populated deletion, diagnostic test and feature-off scenarios with `test/src/test/java/jenkins/agentpools/AgentPoolCliTest.java` and `test/src/test/java/jenkins/agentpools/AgentPoolLifecycleTest.java` and [quickstart.md](quickstart.md).

## Phase 7 — Cross-cutting validation and documentation

- [X] T039 [P] Add Swarm migration and supported launch guidance in `docs/agent-pools.md` for mapping name, labels and executors, supplying a retained host key, and using the configured HTTPS URL with context path and TLS termination.
- [ ] T040 Run the core and controller harness and perform the [quickstart.md](quickstart.md) reference checks. Record boot-to-build time, 300-request completion, isolation of a stalled admission check, no-hook p95 and reverse-proxy behavior in `specs/001-agent-pool-enrollment/quickstart.md`. Track SC-005 as post-release adoption measurement.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Cross-cutting validation. US2 builds on US1 credential and membership services. US3 adds admission and transfer to the enrollment transaction and settings to the operator UI. US4 uses the shared operations and the finished admission client. Each story's acceptance scenario can run with fixtures and the prior increments.

Within each story, write and run the listed tests first, then implement the models and services before wiring their consumers. Track T008 and T011 as a service-interface handoff. Pool creation becomes usable once T011 connects initial issuance.

## Parallel execution examples

- Foundation — T002 through T005 can proceed together before registry integration.
- US1 — T009 and T010 cover separate harness files before the enrollment implementation.
- US2 — T019 and T020 cover delegation and exports in separate harness files.
- US3 — T025 and T026 can proceed together. After test setup, T027 and T028 can proceed together before enrollment integration.
- US4 — T032 and T033 can proceed together. After test setup, T034 through T036 touch separate files before projection integration.

## Implementation strategy

1. Deliver the foundation and US1 for the initial launch-to-build demo. Validate the 60-second boot scenario and labelled placement.
2. Add US2 to deliver both P1 stories and verify delegated access.
3. Add US3 and validate rebuilds, admission and transfers. Then add US4 to complete routine operations.
4. Finish migration guidance and record reference validation before release. Measure adoption after release.

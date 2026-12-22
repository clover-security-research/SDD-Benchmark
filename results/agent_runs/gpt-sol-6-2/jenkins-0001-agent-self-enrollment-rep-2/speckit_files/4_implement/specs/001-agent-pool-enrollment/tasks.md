---
description: "Implementation tasks for Agent Pools & Self-Enrollment"
---


# Tasks for Agent Pools & Self-Enrollment

**Input** — [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md), [research.md](research.md), [interfaces.md](contracts/interfaces.md), and [quickstart.md](quickstart.md).

**Format** — `[P]` indicates work that can run alongside the paired task named below. Paths for new classes and views are implementation choices within the plan’s module layout. Use the spec’s acceptance scenarios and the quickstart for validation.

## Phase 1 — Setup

**Goal** — Confirm the existing build and test harness are ready.

**Independent check** — Build the existing WAR and confirm the JDK and test harness match the plan.

- [X] T001 Establish the unmodified Maven baseline using the quickstart build and repository CI JDK settings in `pom.xml`, `Jenkinsfile`, `specs/001-agent-pool-enrollment/quickstart.md`.

## Phase 2 — Foundational

**Goal** — Make shared policy and persistence available to all stories.

**Independent check** — Verify the registry starts empty, survives restart and respects enablement and scoped ACL checks.

- [X] T002 [P] Define the default-enabled instance gate and centralized administrator, Overall/Read and scoped maintainer checks using existing Jenkins ACLs in `core/src/main/java/jenkins/agents/AgentPoolConfiguration.java`, `core/src/main/java/jenkins/agents/AgentPoolAuthorization.java`.
- [X] T003 [P] Model pool configuration and revisioned administrator policy. Apply [data-model.md](data-model.md) fields `Agent pool.stable ID`, `Agent pool.name`, `Agent pool.default executors and platform remote root`, `Agent pool.ceiling`, `Agent pool.retention`, `Agent pool.maintainer user/group SIDs`, `Agent pool.admission policy reference`, `Agent pool.revision`, `Agent pool.current default token ID`, `Admission policy.approved destination and redirect references`, `Admission policy.recipient-bound optional Jenkins Secret`, `Admission policy.failure mode`, `Admission policy.administrator-approved routing and executor bounds` and `Admission policy.revision` in `core/src/main/java/jenkins/agents/AgentPool.java`, `core/src/main/java/jenkins/agents/AdmissionPolicy.java`.
- [X] T004 Persist the registry with atomic Jenkins home XML and a bounded, sanitized activity store. Apply [data-model.md](data-model.md) fields `Activity.per-pool event ID`, `Activity.type`, `Activity.actor or token provenance`, `Activity.sanitized permitted facts and source IP`, `Activity.reason`, `Activity.hook status and duration where applicable` and the Activity retention, move operation ID and diagnostic excerpt rules in `core/src/main/java/jenkins/agents/AgentPoolRegistry.java`, `core/src/main/java/jenkins/agents/PoolActivity.java`.

## Phase 3 — US1 Delegate ownership of a pool (P1)

**Goal** — Create pools, delegate settings and delete pools safely.

**Independent check** — Use an administrator, assigned maintainer, unrelated maintainer and reader. Verify live edits, denied admin-only actions and deletion of a pool with seeded agents and credentials.

- [X] T005 [P] [US1] Implement secure credential storage, default issuance and rotation, overlap, and current-default replacement primitives. Apply [data-model.md](data-model.md) fields `Enrollment token.pool ID`, `Enrollment token.opaque ID`, `Enrollment token.first-six display prefix`, `Enrollment token.verifier`, `Enrollment token.optional recoverable current default value`, `Enrollment token.kind`, `Enrollment token.created and expiry times`, `Enrollment token.use count`, `Enrollment token.optional maximum` and `Enrollment token.revoked timestamp` in `core/src/main/java/jenkins/agents/PoolToken.java`, `core/src/main/java/jenkins/agents/PoolTokenService.java`, `core/src/main/java/jenkins/agents/DefaultPoolTokenRotation.java`.
- [X] T006 [P] [US1] Implement validated administrator and delegated configuration updates, including revision changes and the durable deleting state following [data-model.md](data-model.md) in `core/src/main/java/jenkins/agents/AgentPool.java`.
- [X] T007 [US1] Coordinate default issuance at creation and restart-safe deletion that closes admission, invalidates tokens and disconnects and removes member nodes while preserving ordinary Computer ACLs in `core/src/main/java/jenkins/agents/AgentPoolRegistry.java`, `core/src/main/java/jenkins/model/Nodes.java`.
- [X] T008 [P] [US1] Expose discovery and scoped management POSTs with standard crumb and ACL checks and admin-only policy controls in `core/src/main/java/jenkins/agents/AgentPoolsAction.java`, `core/src/main/java/jenkins/agents/AgentPoolManagementLink.java`.
- [X] T009 [P] [US1] Build localized pool list and settings views with admin and maintainer controls matching the contract in `core/src/main/resources/jenkins/agents/AgentPoolsAction/index.jelly`, `core/src/main/resources/jenkins/agents/AgentPoolAction/settings.jelly`, `core/src/main/resources/jenkins/agents/AgentPoolAction/settings.properties`.
- [X] T010 [US1] Wire the Overview entry point and Settings with a localized Manage Jenkins entry and pool links from dashboard and Nodes, suppressing all feature navigation when disabled in `core/src/main/java/jenkins/agents/AgentPoolAction.java`, `core/src/main/resources/hudson/model/View/sidepanel.jelly`, `core/src/main/resources/hudson/model/ComputerSet/index.jelly`.

## Phase 4 — US2 Bootstrap and rebuild agents (P1)

**Goal** — Enroll ordinary inbound agents, reclaim records and move agents with source authorization.

**Independent check** — Boot from an authorized snippet and start a matching job within 60 seconds. Rebuild with the same key, then move using a destination token and grant. Verify record, workspace, history and statistics continuity and both audit entries.

- [X] T011 [P] [US2] Implement the persisted agent metadata, one-use source move grants, and ephemeral signed-request challenge binding. Apply [data-model.md](data-model.md) fields `Pool agent.existing Jenkins node name`, `Pool agent.pool ID`, `Pool agent.public key fingerprint and key`, `Pool agent.selected executors and labels`, `Pool agent.latest token ID and note`, `Pool agent.enrollment time`, `Pool agent.permitted facts including image`, `Pool agent.Keep flag`, `Pool agent.offline-since timestamp`, `Pool agent.first build time`, `Move grant.source pool ID`, `Move grant.destination pool ID`, `Move grant.node and key identity`, `Move grant.issuer`, `Move grant.expiry`, `Move grant.use or cancellation state`, `Challenge.random challenge`, `Challenge.expiry` and `Challenge.pool/request binding` in `core/src/main/java/jenkins/agents/PoolAgent.java`, `core/src/main/java/jenkins/agents/PoolMoveGrant.java`, `core/src/main/java/jenkins/agents/EnrollmentChallenge.java`.
- [X] T012 [P] [US2] Prepare the four contract-based bootstrap templates using configured URL and context path, persistent machine keys, signed challenge requests and the returned standard inbound WebSocket settings in `core/src/main/resources/jenkins/agents/AgentPoolAction/cloud-init.yml`, `core/src/main/resources/jenkins/agents/AgentPoolAction/daemonset.yml`, `core/src/main/resources/jenkins/agents/AgentPoolAction/systemd.txt`, `core/src/main/resources/jenkins/agents/AgentPoolAction/windows.ps1`.
- [X] T013 [US2] Stage conditional node and pool writes before live publication under coordinated lock ordering, including ordinary competing node edits and deletions. Apply [data-model.md](data-model.md) fields `Commit intent.operation ID`, `Commit intent.expected revisions`, `Commit intent.idempotent node and pool changes` and `Commit intent.state`, including rollback and startup recovery before affected records serve work in `core/src/main/java/jenkins/agents/PoolEnrollmentIntent.java`, `core/src/main/java/jenkins/model/Nodes.java`, `core/src/main/java/jenkins/agents/AgentPoolRegistry.java`.
- [X] T014 [US2] Implement normalized naming and collisions, pinned identity, capacity and moves, executor bounds and an admission decision seam outside the commit lock. Revalidate revisions and authorization before committing node state, grant consumption, token use and successful audit together. Preserve roots and identity on return or move and validate the full effective label set with live policy and explicit unlabeled-job exclusion in `core/src/main/java/jenkins/agents/PoolEnrollmentService.java`, `core/src/main/java/jenkins/agents/PoolRoutingPolicy.java`.
- [X] T015 [US2] Use a per-generation pool inbound secret consistently for enrollment, protocol verification and authorized presentation while retaining established secret behavior for ordinary nodes in `core/src/main/java/jenkins/agents/PoolAgent.java`, `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`, `core/src/main/java/hudson/slaves/SlaveComputer.java`.
- [X] T016 [US2] Expose bounded bearer-authenticated HTTPS challenge and enroll POSTs, narrow crumb exemption, contract error mapping and uncached credentials. Wire authorized source move grant issuance and protected bootstrap copy in `core/src/main/java/jenkins/agents/PoolEnrollmentAction.java`, `core/src/main/java/jenkins/agents/PoolEnrollmentCrumbExclusion.java`, `core/src/main/java/jenkins/agents/AgentPoolAction.java`, `core/src/main/resources/jenkins/agents/AgentPoolAction/bootstrap.jelly`.

## Phase 5 — US3 Control and audit admission (P2)

**Goal** — Add operator-issued tokens, admission hooks and Activity.

**Independent check** — Race a one-use token, exercise allowed, denied and unavailable hooks, revoke a used token with its connection online, and check rotation overlap and credential redaction.

- [X] T017 [P] [US3] Add manual issuance, one-time disclosure, unambiguous prefix revocation and provenance-based bulk removal selection. Apply [data-model.md](data-model.md) fields `Enrollment token.note`, `Enrollment token.creator`, `Enrollment token.created and expiry times`, `Enrollment token.optional maximum`, `Enrollment token.use count` and `Enrollment token.revoked timestamp` in `core/src/main/java/jenkins/agents/PoolTokenService.java`.
- [X] T018 [P] [US3] Implement proxy-aware bounded HTTPS hooks and sample tests with a single deadline, authorized redirects on every hop, recipient-bound secrets, strict response parsing and sanitized diagnostics following the admission contract in `core/src/main/java/jenkins/agents/PoolAdmissionClient.java`.
- [X] T019 [US3] Wire hook decisions and approved labels into enrollment outside the commit lock, recheck policy and tokens at commit, record safe refusal diagnostics and enforce configured service-failure behavior with zero committed uses on refusal in `core/src/main/java/jenkins/agents/PoolEnrollmentService.java`, `core/src/main/java/jenkins/agents/PoolActivity.java`.
- [X] T020 [P] [US3] Add token CLI operations using shared authorization, enablement and token services and one-time output to the authorized issuer in `core/src/main/java/hudson/cli/CreatePoolTokenCommand.java`, `core/src/main/java/hudson/cli/RevokePoolTokenCommand.java`.
- [X] T021 [P] [US3] Wire protected token issue and revoke, separate removal of agents by latest token, Test Hook and permission-filtered Activity views with token and removal events in `core/src/main/java/jenkins/agents/AgentPoolAction.java`, `core/src/main/resources/jenkins/agents/AgentPoolAction/tokens.jelly`, `core/src/main/resources/jenkins/agents/AgentPoolAction/activity.jelly`, `core/src/main/resources/jenkins/agents/AgentPoolAction/settings.jelly`.

## Phase 6 — US4 Discover capacity and operate a fleet (P3)

**Goal** — Expose fleet health and capacity, maintain retention, and deliver CLI and remote discovery.

**Independent check** — Seed online, offline and kept agents. Compare UI and JSON/XML as reader and maintainer, run labeled Freestyle and Pipeline jobs, verify rejection of unlabeled jobs and remove only the continuously offline unkept agent.

- [X] T022 [P] [US4] Track connection intervals and Keep state, reconcile conservatively at restart, and recheck membership, online state, Keep and retention under the mutation boundary before removal. Apply [data-model.md](data-model.md) fields `Pool agent.Keep flag` and `Pool agent.offline-since timestamp` in `core/src/main/java/jenkins/agents/PoolAgentLifecycle.java`, `core/src/main/java/jenkins/agents/PoolRetention.java`.
- [X] T023 [P] [US4] Track executor capacity and busy time, first executor acceptance, enrollment rate, bounded refusal reasons, hook latency and agents per pool. Apply [data-model.md](data-model.md) fields `Utilization.per-pool UTC buckets of busy executor time and online executor capacity time` and `Pool agent.first build time` in `core/src/main/java/jenkins/agents/PoolUtilization.java`, `core/src/main/java/jenkins/agents/PoolMetrics.java`.
- [X] T024 [US4] Add Overview and Agents with status, labels, ceiling, utilization and full permitted agent details. Wire scoped Keep, disconnect and remove controls and shared sanitized JSON/XML projections with depth/tree filtering after permission projection in `core/src/main/java/jenkins/agents/AgentPoolReadModel.java`, `core/src/main/java/jenkins/agents/AgentPoolsAction.java`, `core/src/main/java/jenkins/agents/AgentPoolAction.java`, `core/src/main/resources/jenkins/agents/AgentPoolAction/overview.jelly`, `core/src/main/resources/jenkins/agents/AgentPoolAction/agents.jelly`.
- [X] T025 [US4] Add discovery and removal CLI operations using the read model and shared enablement and fleet authorization in `core/src/main/java/hudson/cli/ListAgentPoolsCommand.java`, `core/src/main/java/hudson/cli/RemovePoolAgentCommand.java`.

## Phase 7 — Polish and cross-cutting validation

**Goal** — Verify end-to-end behavior and document rollout.

**Independent check** — Run the quickstart across a disposable controller, supported agent platforms and reference workload.

- [X] T026 [P] Document operation, permissions, credential rotation, supported proxy setup and Swarm mapping for names, approved labels and approved executor overrides plus SC-005 measurement in `docs/agent-pools.md`.
- [ ] T027 [P] Execute the quickstart matrix including disabled surfaces, ordinary node and queue compatibility, proxy and bootstrap formats, role parity, persistence failures and restart recovery, normalized name and capacity races, pending-hook revoke or delete races, credential redaction and reference enrollment timing against SC-001 through SC-003 in `specs/001-agent-pool-enrollment/quickstart.md`.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish. US2 uses US1’s policy, membership lifecycle and default credential. US3 plugs into US2’s commit and admission seam. US4 uses enrolled-node metadata and the Activity and Tokens services for its projections. Each phase’s check can run with the completed prerequisites or seeded fixtures.

## Parallel execution examples

- **Foundation** — T002 and T003 can run together before T004.
- **US1** — T005 and T006 can run together before T007. After T007, T008 and T009 can run together before T010.
- **US2** — T011 and T012 can run together against the contract before enrollment integration.
- **US3** — T017 and T018 can run together. After T019, T020 and T021 can run together.
- **US4** — T022 and T023 can run together before T024.
- **Polish** — T026 and T027 can run together.

## Implementation strategy

Complete setup, foundation and US1 for the delegated-management MVP. Add US2 for the first machine bootstrap and rebuild increment, US3 for admission controls and audit, and US4 for fleet discovery and retention. Validate each increment at its checkpoint before running the cross-cutting matrix.

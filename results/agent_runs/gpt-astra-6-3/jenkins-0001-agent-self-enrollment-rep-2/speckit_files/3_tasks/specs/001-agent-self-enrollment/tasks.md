# Tasks: Agent Pools & Self-Enrollment

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] identifies independent work within the indicated batch. Model citations use record names and literal field phrases from the model table, including grouped phrases where no property identifier exists. Use Java 21, existing core APIs and localized escaped Jelly. Write the specified acceptance checks first and confirm they fail before implementing each increment.


## Phase 1: Setup

- [ ] T001 Verify Java 21 and the quickstart Maven baseline using existing dependencies declared in `core/src/main/java/jenkins/agents/pools/pom.xml.java`, `core/pom.xml`, `test/pom.xml`.
- [ ] T002 Define the startup SystemProperties switch jenkins.agentpools.enabled, enabled by default, and injectable UTC clock in `core/src/main/java/jenkins/agents/pools/AgentPools.java`.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Implement UUID-keyed versioned XmlFile storage under JENKINS_HOME/agent-pools with atomic replacement, rebuildable indexes and immutable snapshots in `core/src/main/java/jenkins/agents/pools/PoolStore.java`.
- [ ] T004 [P] Resolve Read, Administer and current realm user/group membership on every operation with explicit writable field lists and unchanged Computer ACLs in `core/src/main/java/jenkins/agents/pools/PoolAccess.java`.
- [ ] T005 [P] Centralize safe messages and masking of credentials, proofs, cookies and sensitive fields for logs, views and diagnostics, suppressing unsafe content in `core/src/main/java/jenkins/agents/pools/PoolRedactor.java`.
- [ ] T006 Implement canonical-name then sorted pool locks, prepared before/after images including node XML, atomic commit, conditional rollback, quarantine and QueueTaskDispatcher gating in `core/src/main/java/jenkins/agents/pools/PoolJournal.java`, `core/src/main/java/jenkins/agents/pools/PoolDispatcher.java`.
- [ ] T007 Persist segmented, sanitized events, trim on append and deduplicate by transaction and pool in `core/src/main/java/jenkins/agents/pools/ActivityStore.java` per [data-model.md](data-model.md) `Activity.Pool sequence`, `Activity.transaction ID`, `Activity.timestamp`, `Activity.actor`, `Activity.event`, `Activity.outcome/reason`, `Activity.node`, `Activity.source/destination`, `Activity.token ID`, `Activity.note and issuer snapshot`, `Activity.restricted address`, `Activity.facts and hook diagnostic fields`.
- [ ] T008 Replay committed and undo prepared changes before scheduling or admission, reconcile on re-enable and gate all routes, commands, listeners and timers while disabled without disturbing ordinary Nodes in `core/src/main/java/jenkins/agents/pools/AgentPools.java`, `core/src/main/java/jenkins/agents/pools/PoolStore.java`.

## Phase 3: User Story 1 - Delegate a fleet (Priority: P1)

**Goal** An administrator gives Helix build leads responsibility for their GPU fleet while retaining control of its size and ownership.

**Independent test** Create two pools with different groups and compare what each lead can change. Verify immediate scoped edits, denial of privileged changes and isolated deletion using seeded members.

### Acceptance tests

- [ ] T009 [P] [US1] Cover protected routes, crumbs, group changes, cross-pool edits, role-specific fields and disabled restart in `test/src/test/java/jenkins/agents/pools/AgentPoolDelegationTest.java`.
- [ ] T010 [P] [US1] Seed two occupied pools and interrupt deletion to verify isolated cleanup and revocation on restart in `test/src/test/java/jenkins/agents/pools/AgentPoolDeletionTest.java`.

### Implementation

- [ ] T011 [P] [US1] Implement validated configuration and next-enrollment defaults with non-evicting ceiling changes in `core/src/main/java/jenkins/agents/pools/Pool.java` per [data-model.md](data-model.md) `Pool.ID`, `Pool.immutable unique lowercase URL slug`, `Pool.creator`, `Pool.description`, `Pool.typed user/group IDs`, `Pool.positive ceiling`, `Pool.configuration revision`, `Pool.current default ID`, `Pool.active/deleting state`, `Pool.space-separated label atoms`, `Pool.positive executors`, `Pool.optional absolute root`, `Pool.nonnegative retention minutes`, `Pool.optional approved hook URL`, `Pool.encrypted shared secret`, `Pool.fail-open flag`.
- [ ] T012 [P] [US1] Add revisioned administrator-only GlobalConfiguration for claim and inventory policy in `core/src/main/java/jenkins/agents/pools/ControllerPolicy.java`, `core/src/main/resources/jenkins/agents/pools/ControllerPolicy/config.jelly` per [data-model.md](data-model.md) `Controller policy.Reserved node names and label atoms with permitted pool IDs`, `Controller policy.permitted inventory origins and paths with network ranges and explicit local exceptions`.
- [ ] T013 [P] [US1] Implement SecureRandom generation, indexed SHA-256 digest lookup, constant-time verification, status derivation and Secret-backed default creation in `core/src/main/java/jenkins/agents/pools/Token.java`, `core/src/main/java/jenkins/agents/pools/TokenStore.java` per [data-model.md](data-model.md) `Token.ID`, `Token.pool ID`, `Token.digest`, `Token.six-character prefix`, `Token.note`, `Token.issuer`, `Token.creation`, `Token.exclusive expiry`, `Token.successful use count`, `Token.optional limit`, `Token.revoked time`, `Token.kind`, `Token.encrypted current value`.
- [ ] T014 [P] [US1] Implement generation-aware membership persistence, stable node marker, unique ownership index and live Computer lookup in `core/src/main/java/jenkins/agents/pools/Membership.java` per [data-model.md](data-model.md) `Membership.Stable ID and node marker`, `Membership.canonical name`, `Membership.original identity`, `Membership.pool and latest token IDs`, `Membership.generation`, `Membership.enrollment time`, `Membership.hostname`, `Membership.OS`, `Membership.architecture`, `Membership.Java version`, `Membership.bounded string facts including cloud/instanceType/image`, `Membership.effective labels`, `Membership.executors`, `Membership.root`, `Membership.Keep`, `Membership.offlineSince`, `Membership.firstBuildAt`.
- [ ] T015 [US1] Serialize slug uniqueness and pool mutations, create pool and default together, audit issuance and apply scoped edits immediately under pool locks in `core/src/main/java/jenkins/agents/pools/PoolRegistry.java`.
- [ ] T016 [US1] Mark deleting, block admissions, revoke all tokens and resume idempotent scoped disconnect, conditional removal and audit before dropping pool records in `core/src/main/java/jenkins/agents/pools/PoolRemoval.java`.
- [ ] T017 [US1] Wire dashboard RootAction, Manage Jenkins and Nodes navigation, Read-scoped routing, disabled 404s and crumb-protected POST handlers for registry operations in `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java`, `core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java`, `core/src/main/java/jenkins/agents/pools/PoolPage.java`, `core/src/main/resources/hudson/model/ComputerSet/index.jelly`.
- [ ] T018 [US1] Render empty/list/create, basic Overview, role-filtered Settings and admin deletion with localized validation in `core/src/main/resources/jenkins/agents/pools/AgentPoolsAction/index.jelly`, `core/src/main/resources/jenkins/agents/pools/PoolPage/index.jelly`, `core/src/main/resources/jenkins/agents/pools/PoolPage/settings.jelly`, `core/src/main/resources/jenkins/agents/pools/Messages.properties`.

## Phase 4: User Story 2 - Start building at boot (Priority: P1)

**Goal** A maintainer copies a launch template for a fleet or issues a single-use credential for a Windows installer.

**Independent test** Boot a machine from each supported snippet with a matching build waiting. Require matching work within 60 seconds, no unrestricted jobs and exactly one winner for each last-use or last-slot race.

### Acceptance tests

- [ ] T019 [P] [US2] Exercise limits, lifetime defaults, invalid durations, overlap, expiry, old/current revocation and rotation attribution with fake time in `core/src/test/java/jenkins/agents/pools/AgentPoolTokenTest.java`.
- [ ] T020 [P] [US2] Cover exact POST exemption, proxy context, strict schema, all applicable interface error codes, races, journal faults and restart accounting in `test/src/test/java/jenkins/agents/pools/AgentPoolEnrollmentTest.java`.
- [ ] T021 [P] [US2] Check four rendered copies, reader placeholders, one-time disclosure, live inbound routing, revocation survival and targeted removal in `test/src/test/java/jenkins/agents/pools/AgentPoolBootstrapTest.java`.

### Implementation

- [ ] T022 [US2] Implement ordinary issuance and one-time reveal, scoped metadata and revocation, scheduled and copy-time rotation with restart catch-up, old digest overlap, key erasure and SYSTEM/creator audit in `core/src/main/java/jenkins/agents/pools/TokenService.java`, `core/src/main/java/jenkins/agents/pools/TokenRotation.java`.
- [ ] T023 [US2] Parse only contract fields and types, isolate continuity proof and project sanitized attempts to Activity in `core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java`, `core/src/main/java/jenkins/agents/pools/AdmissionDecision.java` per [data-model.md](data-model.md) `Admission decision.Attempt ID`, `Admission decision.pool/policy revisions`, `Admission decision.verified token ID`, `Admission decision.sanitized submission`, `Admission decision.decision`, `Admission decision.reason`, `Admission decision.supplemental labels`, `Admission decision.hook status`, `Admission decision.elapsed time`, `Admission decision.redacted failure excerpt`.
- [ ] T024 [US2] Implement name precedence, normalization, Jenkins and filesystem validation, generated collision retries, ownership conflicts and reservation checks across self and all effective label atoms in `core/src/main/java/jenkins/agents/pools/AgentIdentity.java`.
- [ ] T025 [US2] Preflight enabled state, token scope/status and capacity, support an unlocked decision stage and revalidate revisions, claims, ownership and limits under journal locks. Refuse configured inventory until US4 and audit failures without spending uses in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`.
- [ ] T026 [US2] Conditionally add marked EXCLUSIVE DumbSlave via JNLPLauncher with union labels, requested/default executors and platform root. Commit membership, use and success together before releasing scheduling and returning SlaveComputer details in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`, `core/src/main/java/jenkins/agents/pools/InboundNodes.java`.
- [ ] T027 [US2] Expose only contract HTTPS bearer POST via UnprotectedRootAction and exact crumb exclusion, ignore sessions, honor trusted proxy and configured HTTPS context root, map safe JSON errors and no-store WebSocket responses in `core/src/main/java/jenkins/agents/pools/EnrollmentAction.java`, `core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java`.
- [ ] T028 [US2] Expose scoped issue, metadata, revoke and separate bulk removal with latest-token and ownership rechecks per member in `core/src/main/java/jenkins/agents/pools/PoolPage.java`, `core/src/main/java/jenkins/agents/pools/PoolRemoval.java`, `core/src/main/resources/jenkins/agents/pools/PoolPage/tokens.jelly`, `core/src/main/resources/jenkins/agents/pools/PoolPage/agents.jelly`.
- [ ] T029 [US2] Provide individual no-store Copy actions with role-specific substitutions, context-safe quoting, configured root and current default or placeholders. Include issued-token substitution and Swarm flag mapping in `core/src/main/java/jenkins/agents/pools/Bootstrap.java`, `core/src/main/resources/jenkins/agents/pools/PoolPage/bootstrap.jelly`.
- [ ] T030 [P] [US2] Implement Linux boot enrollment and agent.jar WebSocket launch with prerequisites, protected temporary files, tracing disabled and cleanup in `core/src/main/resources/jenkins/agents/pools/PoolPage/cloud-init.txt`, `core/src/main/resources/jenkins/agents/pools/PoolPage/systemd.txt`.
- [ ] T031 [P] [US2] Implement per-worker Kubernetes enrollment and WebSocket launch with protected secret mounts, unique host identity and temporary file cleanup in `core/src/main/resources/jenkins/agents/pools/PoolPage/daemonset.txt`.
- [ ] T032 [P] [US2] Implement Windows service installation, enrollment and WebSocket launch with restricted files, suppressed tracing and cleanup in `core/src/main/resources/jenkins/agents/pools/PoolPage/powershell.txt`.

## Phase 5: User Story 3 - Rebuild and promote machines (Priority: P1)

**Goal** An operator rebuilds build-17 with CUDA support and later promotes it from staging to production.

**Independent test** Record a build, rebuild from a fresh disk and compare the node before and after promotion. Verify history, workspace and statistics survive, stale labels disappear and only the destination counts a successful move.

### Acceptance tests

- [ ] T033 [P] [US3] Exercise offline rebuild above ceiling, online proof, normalized collisions, protected claims and manual/cloud ownership in `test/src/test/java/jenkins/agents/pools/AgentPoolReturnTest.java`.
- [ ] T034 [P] [US3] Cover missing, cancelled and stale grants, full destination, interrupted commits, dual audit and latest-token removal after return in `test/src/test/java/jenkins/agents/pools/AgentPoolMoveTest.java`.

### Implementation

- [ ] T035 [US3] Bind source operator or administrator approval and cancellation to the target and invalidate grants on replacement or deletion in `core/src/main/java/jenkins/agents/pools/TransferGrant.java`, `core/src/main/java/jenkins/agents/pools/PoolPage.java`, `core/src/main/resources/jenkins/agents/pools/PoolPage/settings.jelly` per [data-model.md](data-model.md) `Transfer grant.Source pool`, `Transfer grant.membership ID and generation`, `Transfer grant.destination ID`, `Transfer grant.approving principal`.
- [ ] T036 [US3] Classify exact-original returns before inventory, recheck online inbound continuity, grant and slot deltas at commit and reject conflicts without disclosing node details in `core/src/main/java/jenkins/agents/pools/AgentIdentity.java`, `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`.
- [ ] T037 [US3] Use expected-instance replaceNode, refresh settings, facts, labels, token and timing, preserve return root and Keep, apply destination root and clear Keep on move. Atomically consume grant and record both pool events with recovery in `core/src/main/java/jenkins/agents/pools/InboundNodes.java`, `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`.

## Phase 6: User Story 4 - Admit and retire hosts (Priority: P2)

**Goal** A regulated team checks inventory before admission and investigates failed attempts.

**Independent test** Exercise approval, denial and timeout against a sample inventory service and disconnect two accepted machines. Check supplemental labels, zero use on refusal, masked diagnostics and retirement of only continuously offline unkept members.

### Acceptance tests

- [ ] T038 [P] [US4] Exercise live and synthetic contracts against approved local fixtures including proxy, redirects, destination enforcement, masking, explicit denial, malformed replies, deadline and stale approvals in `test/src/test/java/jenkins/agents/pools/AgentPoolInventoryTest.java`.
- [ ] T039 [P] [US4] Cover initial offline time, reconnect, Keep toggles, changed retention, restart, external Node changes and generation races in `test/src/test/java/jenkins/agents/pools/AgentPoolRetentionTest.java`.

### Implementation

- [ ] T040 [P] [US4] Validate approved scheme, origin, path and all addresses per hop, reject userinfo and require controlled DNS or enforcing proxy at connection, failing closed in `core/src/main/java/jenkins/agents/pools/InventoryDestination.java`.
- [ ] T041 [P] [US4] Record Computer connectivity and reconcile external Node changes outside Nodes locks, preserve offline time and deduplicate callbacks by generation in `core/src/main/java/jenkins/agents/pools/PoolLifecycle.java`.
- [ ] T042 [US4] Use ProxyConfiguration HTTP client with bounded asynchronous calls, shared ten-second deadline including reads, manual 307/308 checks, contract payload and permanent credential stripping on origin change in `core/src/main/java/jenkins/agents/pools/InventoryClient.java`.
- [ ] T043 [US4] Apply response schema and denial precedence, fail-open only on eligible failures, validate supplemental claims and audit status, duration and masked 2 KiB failure excerpts outside network locks in `core/src/main/java/jenkins/agents/pools/InventoryClient.java`, `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`.
- [ ] T044 [US4] Expose approved hook settings with encrypted secret and synthetic Test hook using the same client and masked bounded status, headers and body without enrollment in `core/src/main/java/jenkins/agents/pools/PoolPage.java`, `core/src/main/resources/jenkins/agents/pools/PoolPage/settings.jelly`.
- [ ] T045 [US4] Render contract Agents columns and scoped disconnect, remove and Keep controls. Schedule AsyncPeriodicWork retirement with locked generation, connectivity, retention and Keep rechecks and audit in `core/src/main/java/jenkins/agents/pools/PoolRemoval.java`, `core/src/main/java/jenkins/agents/pools/PoolPage.java`, `core/src/main/resources/jenkins/agents/pools/PoolPage/agents.jelly`.

## Phase 7: User Story 5 - Find capacity and automate operations (Priority: P2)

**Goal** A developer chooses labels from available capacity and an operator reconciles fleet records with dashboards.

**Independent test** Compare a reader's dashboard, exported records and command-line listing with a maintainer's view. Verify 12/30, weighted utilization, safe depth-one JSON/XML and CLI issue-to-removal attribution.

### Acceptance tests

- [ ] T046 [P] [US5] Check both API roots, role filtering, deeper field selection, escaped submitted values, log masking and disabled surfaces in `test/src/test/java/jenkins/agents/pools/AgentPoolExportTest.java`.
- [ ] T047 [P] [US5] Check all four commands, defaults, ambiguous and missing prefixes, permissions, disabled mode, stdout and sanitized failure exits in `test/src/test/java/jenkins/agents/pools/AgentPoolCliTest.java`.
- [ ] T048 [P] [US5] Verify rolling windows, no-data handling, restart, first real build per generation and attribution after 5,001 events in `test/src/test/java/jenkins/agents/pools/AgentPoolMetricsTest.java`.

### Implementation

- [ ] T049 [US5] Persist minute samples via AsyncPeriodicWork, derive weighted utilization and committed counts, instrument outcomes and latency and use ExecutorListener for first non-maintenance build in `core/src/main/java/jenkins/agents/pools/PoolMetrics.java` per [data-model.md](data-model.md) `Measurements.Minute buckets of busy and online executor-seconds`, `Measurements.rolling minute successes`, `Measurements.reason counts`, `Measurements.hook and total admission durations`, `Measurements.first-build delay`.
- [ ] T050 [US5] Build prefiltered ExportedBean snapshots and Api routes for list and detail JSON/XML including summary, agents, sanitized Bootstrap, Activity and metrics with operator-only metadata, facts, addresses and diagnostics in `core/src/main/java/jenkins/agents/pools/PoolSnapshot.java`, `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java`, `core/src/main/java/jenkins/agents/pools/PoolPage.java`.
- [ ] T051 [P] [US5] Render offered labels, online/ceiling, weighted utilization or no data and scoped Activity from projections in `core/src/main/resources/jenkins/agents/pools/PoolPage/index.jelly`, `core/src/main/resources/jenkins/agents/pools/PoolPage/activity.jelly`, `core/src/main/resources/jenkins/agents/pools/AgentPoolsAction/index.jelly`.
- [ ] T052 [P] [US5] List names, online counts and ceilings through scoped services using authenticated args4j CLICommand and safe failure exits in `core/src/main/java/hudson/cli/ListAgentPoolsCommand.java`.
- [ ] T053 [P] [US5] Parse uses, lifetime and note and print only the issued value through scoped services using authenticated args4j CLICommand and safe failure exits in `core/src/main/java/hudson/cli/CreateEnrollmentTokenCommand.java`.
- [ ] T054 [P] [US5] Require a unique pool-local prefix before revocation through scoped services using authenticated args4j CLICommand and safe failure exits in `core/src/main/java/hudson/cli/RevokeEnrollmentTokenCommand.java`.
- [ ] T055 [P] [US5] Remove by name after rechecking current ownership through scoped services using authenticated args4j CLICommand and safe failure exits in `core/src/main/java/hudson/cli/RemovePoolAgentCommand.java`.
- [ ] T056 [US5] Localize command descriptions, new page labels and safe error messages across stories in `core/src/main/resources/hudson/cli/Messages.properties`, `core/src/main/resources/jenkins/agents/pools/Messages.properties`.

## Phase 8: Polish & cross-cutting concerns

- [ ] T057 Document prepared-image prerequisites, unchanged inbound permissions and name-based secret reuse risks before transfers or name reuse in `core/src/main/resources/jenkins/agents/pools/PoolPage/bootstrap.jelly`.
- [ ] T058 Run Maven harness and four real boot trials including Freestyle and Pipeline, restart, disabled mode and isolation checks from `specs/001-agent-self-enrollment/quickstart.md`.
- [ ] T059 Measure SC-002 through SC-004 on eight vCPUs with 300 joins, require completion within 60 seconds and no-hook p95 below 500 ms, verify independent progress during delayed approval and audit race winners following `specs/001-agent-self-enrollment/quickstart.md`.
- [ ] T060 Prepare beta timing and baseline ticket and Swarm cohort records for SC-005 and SC-006 follow-up at the milestones in `specs/001-agent-self-enrollment/quickstart.md`.
## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish
```

US1 supplies ownership and pool records. US2 adds the join transaction used by US3 and US4. Integrate US3 before US4 so delayed decisions recheck transfer authority. US5 projections consume the completed lifecycle and inventory records. CLI work can start after US2 using seeded members. Serialize changes to shared services, views and message bundles.

Within each story, complete the acceptance test batch first, then follow task order except for the parallel batches below. Run that story's tests and verify its independent criteria before advancing.

## Parallel examples by user story

- **US1** Run T009–T010 together, then develop T011–T014 in separate files.
- **US2** Run T019–T021 together. Split T030–T032 by platform after T029.
- **US3** Develop T033 and T034 concurrently using separate controller fixtures.
- **US4** Pair T038 with T039, then T040 with T041.
- **US5** Split T046–T048 by interface and metrics. After T050, work on T051–T055 concurrently and merge localization in T056.

## Implementation Strategy

Deliver T001–T018 as the delegation MVP using seeded occupied pools for deletion checks. Add US2 for the first boot-to-build demonstration and US3 to complete P1. Deliver inventory and retirement next, followed by reporting and automation. Keep future partner and LTS measurements separate from implementation acceptance.

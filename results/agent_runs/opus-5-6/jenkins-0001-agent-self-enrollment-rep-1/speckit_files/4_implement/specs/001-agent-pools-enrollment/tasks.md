---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-enrollment/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan makes automated tests a gate ("Changes come with automated tests") and lists the risks to cover under *Test Focus*. In each phase, write the tests first and see them fail.

**Organization**: Grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story in spec.md that the task serves

## Path Conventions

| Short form | Full path |
|---|---|
| `POOLS/` | `core/src/main/java/jenkins/agents/pools/` |
| `VIEWS/` | `core/src/main/resources/jenkins/agents/pools/` |
| `UNIT/` | `core/src/test/java/jenkins/agents/pools/` |
| `IT/` | `test/src/test/java/jenkins/agents/pools/` |

All other paths are relative to the repository root.

## Rules for every task

- New types are `@Restricted(NoExternalUse.class)`. Add no dependency and no new extension point.
- Permission checks go in `AgentPoolService` (or the domain object), never only in a view (research R9).
- Never log a token value, connection secret or hook secret, and never put one in an exception message (FR-019).
- User-visible text goes in `Messages.properties` or view `.properties` files, in English only. Views start with `<?jelly escape-by-default='true'?>` and contain no inline script.
- "Per data-model.md" makes that file the definition of the listed fields; its rules are not repeated here.
- Before ticking a task, run its tests and `mvn spotless:check`; also run `yarn lint` if JS, SCSS or Jelly-loaded scripts changed. To run tests in the `test` module: `mvn -am -pl test test -Dtest='<Class>' -Dsurefire.failIfNoSpecifiedTests=false`.

---

## Phase 1: Setup

**Purpose**: Create the package and settle the technical assumptions that could change the design ([research.md, "To prove first"](research.md#to-prove-first)).

- [X] T001 Record a baseline: build, then run the existing `NodesTest`, `NodesRestartTest`, `WebSocketAgentsTest`, `JNLPLauncherTest`, `JnlpAccessWithSecuredHudsonTest`, `SlaveTest`, `SlaveComputerTest`, `ComputerSetTest` and `Security3430Test` under `test/src/test/java/`. Note any existing failure in `specs/001-agent-pools-enrollment/research.md` so it is not later blamed on this feature
- [X] T002 Create the package: `POOLS/package-info.java`, `VIEWS/Messages.properties`, and `POOLS/AgentPoolsFeature.java` with `isEnabled()` reading `jenkins.agentpools.enabled` (default `true`) through `SystemProperties`
- [X] T003 [P] Prove servlet async through the real filter chain in `IT/AsyncEnrollmentProofTest.java`: a `@TestExtension` `UnprotectedRootAction` parks 300 requests with `startAsync()` and completes them from another thread, while an ordinary page still loads — *Note: proven by the final tests instead of a separate one, see "Results" in research.md*
- [X] T004 [P] Prove in `IT/TcpSecretProofTest.java` whether `JnlpConnectionState.SECRET_KEY` is present in `JnlpAgentReceiver.afterProperties` for an agent connecting over TCP (`JNLP4-connect`), and that it is present over WebSocket — *Note: proven by the final tests instead of a separate one, see "Results" in research.md*
- [X] T005 [P] Prove in `IT/AddNodeBurstProofTest.java` how long 300 concurrent `Nodes.addNodeIfAbsent` calls take; print the 95th percentile and total time without asserting a machine-dependent limit — *Note: proven by the final tests instead of a separate one, see "Results" in research.md*
- [X] T006 Record the results of T003–T005 in the "To prove first" table of `specs/001-agent-pools-enrollment/research.md`. Where an assumption failed, adopt that row's "If it fails" column and adjust T015, T090 or T115 before starting them

**Checkpoint**: The design is confirmed, or its documented fallback has been chosen.

---

## Phase 2: Foundational (Core Changes)

**Purpose**: Tie membership and connection secrets to the node *object* in existing core classes (research R1, R2). These changes carry the most risk; submit them for review separately from the new package.

**⚠️ CRITICAL**: No user story may start before this phase is complete.

### Tests

- [X] T007 [P] Write `IT/MembershipLifecycleTest.java`: membership survives restart, reload from disk, config form save, `config.xml` POST, `update-node` and rename; it is gone after `addNode` over the same name, `setNodes` with a different instance, and remove-then-recreate by UI and `create-node`. It never appears in `config.xml` or `get-node` output, and posting one in `config.xml` has no effect (FR-010). Startup deletes an `agent-pool.xml` that has no `config.xml` beside it
- [X] T008 [P] Write `IT/ConnectionSecretTest.java`: a pool agent connects with its membership secret over WebSocket and TCP, and not with the name-derived one. After re-enrollment, removal, or recreation of the name by any route, each older secret is refused. A corrupt `agent-pool.xml` refuses every secret. Non-pool agents keep the secret `SLAVE_SECRET.mac(name)`. The encrypted JNLP file decrypts with the current secret (FR-032)
- [X] T009 [P] Write `IT/ConnectionSecretRaceTest.java`: pause a connection between the secret check and `SlaveComputer.setChannel`, replace or remove the membership, resume, and assert that the old holder never ends up online. Also cover replacement between `preOnline` and `onOnline`

### Implementation

- [X] T010 Create immutable `POOLS/PoolMembership.java` with `XmlFile` load and save, per data-model.md: `PoolMembership.poolId`, `PoolMembership.poolName`, `PoolMembership.enrollmentId`, `PoolMembership.secret`, `PoolMembership.tokenId`, `PoolMembership.tokenNote`, `PoolMembership.tokenPrefix`, `PoolMembership.tokenCreator`, `PoolMembership.sourceAddress`, `PoolMembership.enrolledAt`, `PoolMembership.os`, `PoolMembership.arch`, `PoolMembership.java`, `PoolMembership.facts`, `PoolMembership.reportedLabels`, `PoolMembership.hookLabels`, `PoolMembership.keep`, `PoolMembership.firstBuildAt`, `PoolMembership.lastBuildId`. Generate the secret with `SecureRandom`. Provide an "unreadable" instance whose secret is random, so a failed load refuses everyone
- [X] T011 Add to `core/src/main/java/hudson/model/Slave.java` a transient membership field marked `@XStreamNotDeserializable`, with `@Restricted(NoExternalUse.class)` accessors (depends on T010)
- [X] T012 Attach, carry over and drop membership in `core/src/main/java/jenkins/model/Nodes.java` following the table in research R1 (depends on T011):
  - All three `load` variants attach it before the node becomes visible, and use the "unreadable" instance if the file exists but cannot be read.
  - `replaceNode` carries the old membership inside its Queue-locked block **only if the new instance has none**, so a membership newly issued by enrollment is kept. A rename also moves the file.
  - `handleAddedNode` and `setNodes`: if the node has a membership, write the file immediately before `node.save()`; otherwise delete any leftover file before `node.save()`. Writing it only once the name is held in `nodes` means it can never land in another node's directory.
  - The existing rollback after a failed save also restores or deletes the membership file.
- [X] T013 Make `JnlpAgentReceiver.DATABASE.getSecretOf` in `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` return the membership secret when the node has one, and `SLAVE_SECRET.mac(name)` otherwise (depends on T011)
- [X] T014 Read the secret through that method in `getJnlpMac()` in `core/src/main/java/hudson/slaves/SlaveComputer.java` and in the non-`SlaveComputer` branch of `core/src/main/java/jenkins/slaves/EncryptedSlaveAgentJnlpFile.java`. That branch uses raw MAC bytes, so hex-decode the returned value (depends on T013)
- [X] T015 In `core/src/main/java/jenkins/slaves/DefaultJnlpSlaveReceiver.java`, for nodes with a membership: `afterProperties` compares the presented secret in constant time against one membership snapshot and keeps that snapshot's `enrollmentId` in `State`; `beforeChannel` stores the id as a channel property beside the cookie (depends on T013; use the T006 fallback if TCP does not supply the secret)
- [X] T016 Create `POOLS/PoolChannelGuard.java`, a `ComputerListener` that compares the channel's enrollment id with the node's current one: throw in `preOnline`; in `onOnline` close the channel explicitly, because `SlaveComputer.setChannel` only logs exceptions thrown there. Add a static `closeOutdated(Computer)` for enrollment to call (depends on T015)
- [X] T017 Create `POOLS/AgentPoolsExtensionFilter.java`: when the feature is off, reject every extension whose class is in `jenkins.agents.pools` except `PoolChannelGuard`, plus an explicit list of `hudson.cli` commands filled in by T109. Test it in `IT/AgentPoolsDisabledTest.java`, including that membership secrets are still enforced (FR-052)
- [X] T018 Re-run every test listed in T001, unmodified, together with T007–T009, and fix regressions in `core/src/main/java/hudson/model/Slave.java`, `core/src/main/java/jenkins/model/Nodes.java`, `core/src/main/java/hudson/slaves/SlaveComputer.java` and `core/src/main/java/jenkins/slaves/`

**Checkpoint**: Nodes without a membership behave exactly as before. A node with one accepts only its current secret.

---

## Phase 3: User Story 1 - A machine enrolls itself and runs builds (Priority: P1) 🎯 MVP

**Goal**: An administrator creates a pool, a maintainer creates a token, and a machine enrolls with one `POST`, connects and builds. Label filtering and name protection are included because enrollment is unsafe without them; so is the return of a disconnected agent of the same pool.

**Independent Test**: Create a pool and token, enroll with `curl`, connect `agent.jar`, and run one Freestyle and one Pipeline job restricted to a pool label ([quickstart](quickstart.md) scenarios 1 and 3).

### Tests for User Story 1

- [X] T019 [P] [US1] Write `UNIT/StrictJsonTest.java`: strings such as `"[a]"` and `"null"` survive a round trip; duplicate keys, trailing data, excessive depth, bad escapes and wrong types are rejected
- [X] T020 [P] [US1] Write `UNIT/AgentNamesTest.java` and `UNIT/PoolLabelsTest.java`: normalisation, empty, `.`/`..`, reserved and over-long names, generated fallback; `*` patterns, case sensitivity, labels with spaces or operators dropped and reported, OS/architecture mapping
- [X] T021 [P] [US1] Write `UNIT/TokenStoreTest.java`: hash, prefix and expiry; precedence of expired and revoked over used up; reserve, release and commit of uses; group commit writes far fewer times than it has callers; plain values absent from `tokens.xml`; a failed write fails every waiting caller
- [X] T022 [P] [US1] Write `IT/EnrollmentEndpointTest.java` against [enrollment-api.md](contracts/enrollment-api.md): success body and headers; every error code reachable without a hook; byte-identical 401 bodies; `GET` gives 405; a session cookie is ignored; no crumb is needed for this exact path but is for others under `/agent-pools/`; `url` ignores the `Host` header; 401 comes before 413 and 400; throttling never blocks a valid token
- [X] T023 [P] [US1] Write `IT/EnrollmentRaceTest.java`: many threads against the ceiling (39 of 40 plus ten), a single-use token, and one name, including names differing only by case. Assert exact success counts and that failures give back uses and places
- [X] T024 [P] [US1] Write `IT/EnrollmentFailureTest.java`: fail each write in the commit in turn, for new and returning agents; assert a 500 and that use, place, node, membership and old secret are restored
- [X] T025 [P] [US1] Write `IT/EnrollmentBuildTest.java`: an enrolled agent runs a Freestyle and a Pipeline job with a matching label, and never a job without a label (FR-037)

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement `POOLS/StrictJson.java`, a small package-private reader and writer with a depth limit (research R5)
- [X] T027 [P] [US1] Create `POOLS/PoolMaintainer.java` with typed `USER`/`GROUP` entries, matched as described in research R9, per data-model.md `AgentPool.maintainers`
- [X] T028 [US1] Create `POOLS/AgentPool.java` with validation and `isMaintainer(Authentication)`, per data-model.md: `AgentPool.id`, `AgentPool.name`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.executors`, `AgentPool.remoteRoot`, `AgentPool.ceiling`, `AgentPool.allowedLabels`, `AgentPool.retentionMinutes`, `AgentPool.maintainers`, `AgentPool.createdBy`, `AgentPool.deleting`. `AgentPool.hook` and `AgentPool.moveTargets` follow in T086 and T079 (depends on T027)
- [X] T029 [US1] Create `POOLS/PoolLabels.java`: `compute(pool, membership)` returning kept and dropped labels, pattern matching, and the "Recognised OS and architecture labels" table in data-model.md (depends on T028; FR-033, 034)
- [X] T030 [US1] Create `POOLS/EnrollmentToken.java`, per data-model.md: `EnrollmentToken.id`, `EnrollmentToken.hash`, `EnrollmentToken.prefix`, `EnrollmentToken.note`, `EnrollmentToken.createdBy`, `EnrollmentToken.createdAt`, `EnrollmentToken.expiresAt`, `EnrollmentToken.maxUses`, `EnrollmentToken.uses`, `EnrollmentToken.revokedAt`, `EnrollmentToken.revokedBy`. The default-token fields follow in T064
- [X] T031 [US1] Create `POOLS/TokenStore.java`: create, constant-time match, reserve/release/commit of uses, revoke, group commit to `tokens.xml` (research R4, R10). Matching for an unknown pool does equivalent work against a dummy (depends on T030)
- [X] T032 [P] [US1] Create `POOLS/ActivityEntry.java` and `POOLS/ActivityLog.java` (append to `activity.jsonl`, load, tolerate a truncated last line), per data-model.md: `ActivityEntry.time`, `ActivityEntry.type`, `ActivityEntry.agent`, `ActivityEntry.actor`, `ActivityEntry.count`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenPrefix`, `ActivityEntry.tokenCreator`, `ActivityEntry.sourceAddress`, `ActivityEntry.facts`, `ActivityEntry.droppedLabels`, `ActivityEntry.reason`, `ActivityEntry.hookStatus`, `ActivityEntry.hookLatencyMs`, `ActivityEntry.hookBody`, `ActivityEntry.changes`. Escape control characters so hostile text cannot forge a record
- [X] T033 [US1] Create `POOLS/AgentPoolManager.java`: load pools at startup before enrollment is accepted, store them, case-insensitive lookup, per-pool read/write lock, and the reservation table from data-model.md "Reservation" (one global in-memory lock; occupied places counted as the union in research R3). Never take a pool lock while holding the `Queue` lock (depends on T028, T031, T032)
- [X] T034 [US1] Create `POOLS/AgentNames.java`: normalisation, reserved names, and the conflict check against nodes, computers, reservations, labels of other nodes and pools, and clouds, probed as in research R7. Cloud probes call plugin code, so never run them under the in-memory reservation lock (depends on T033; FR-027, 028, 031)
- [X] T035 [US1] Create `POOLS/AgentPoolService.java` with `createPool` (Administer) and `createToken` and `revokeToken` (maintainer), each recording Activity (depends on T033; FR-003, 008, 012–014, 016)
- [X] T036 [US1] Create `POOLS/EnrollmentService.java` with separate `reserve` and `commit` steps, so that a hook can later run between them with no lock held (depends on T016, T034, T029, T033; FR-025–032, 036, 037):
  - Validate field limits per data-model.md "Validation at enrollment".
  - New agents: `DumbSlave` as in research R1, saved through `Nodes.addNodeIfAbsent`. Returning agents: accepted only when disconnected and in the same pool, saved through `Nodes.replaceNode` with a newly issued membership.
  - `commit` holds the pool's read lock, repeats every check, runs as `ACL.SYSTEM2`, and persists in the order given in research R4.
  - On any failure undo partial writes and release the reservation. On success call `PoolChannelGuard.closeOutdated`.
  - Record `ENROLLED`, `RETURNED` or, for callers with a valid token, `REFUSED` in Activity.
- [X] T037 [US1] When `core/src/main/java/jenkins/model/Nodes.java` `replaceNode` carries a membership over, reset labels from `PoolLabels`, `Mode.EXCLUSIVE` and the inbound WebSocket launcher. Compute labels from a pool snapshot before entering the Queue lock; skip the reset when the feature is off (depends on T029, T033)
- [X] T038 [P] [US1] Create `POOLS/FailureThrottle.java`: bounded per-address counter, 20 failures per minute, supplying `Retry-After`; unit test in `UNIT/FailureThrottleTest.java`
- [X] T039 [US1] Create `POOLS/EnrollmentEndpoint.java` following the order of checks in research R5 and the error table in the contract. Cap the bytes actually read, since `Content-Length` may be absent or wrong (depends on T026, T036, T038; FR-023, 024, 038, 039, 046)
- [X] T040 [US1] Create `POOLS/EnrollmentCrumbExclusion.java`, matching only `^/agent-pools/[^/]+/enroll$`, with the same path decoding as Stapler's routing so that no other action is exempt (FR-011)
- [X] T041 [US1] Create `POOLS/AgentPoolsRootAction.java` (`UnprotectedRootAction` at `agent-pools`; `getDynamic` serves the endpoint for exactly `/enroll`, and otherwise requires Overall/Read before resolving a pool) and `POOLS/AgentPoolsLink.java` (`ManagementLink`, as in research R13) (depends on T039)
- [X] T042 [US1] Add the pool list and creation form: `VIEWS/AgentPoolsRootAction/index.jelly` (names only for now), `VIEWS/AgentPoolsRootAction/new.jelly`, field help, and `doCreate` with `@POST` in `POOLS/AgentPoolsRootAction.java`. Require allowed labels and pre-fill them from the pool's labels (depends on T035, T041; FR-001, 035)
- [X] T043 [US1] Create `POOLS/AgentPoolPage.java` with a shared side panel `VIEWS/AgentPoolPage/sidepanel.jelly`, a basic `VIEWS/AgentPoolPage/index.jelly` (Overview: labels, online/ceiling), and the Tokens tab `VIEWS/AgentPoolPage/tokens.jelly` with `createToken` and `revokeToken`. Show the new value once in a `no-store` response, never through a redirect or URL (depends on T042; FR-014, 015)
- [X] T044 [US1] Run T019–T025 and quickstart scenarios 1 and 3 (the CLI row excepted); fix what fails in `POOLS/`

**Checkpoint**: A machine can enroll and build. Suitable for a demo, but not for release: see the [release gate](#release-gate).

---

## Phase 4: User Story 2 - A team runs its own pool without Administer (Priority: P1)

**Goal**: Maintainers run their pool alone, and cannot exceed the administrator's limits or touch anything else.

**Independent Test**: As maintainer of pool A, try every action on pool A, pool B and a manual node ([quickstart](quickstart.md) scenario 4).

### Tests for User Story 2

- [X] T045 [P] [US2] Write `IT/PoolPermissionTest.java`, a table of every page and form action in [web-and-read-api.md](contracts/web-and-read-api.md) × anonymous, reader, maintainer of A, maintainer of B, administrator, and a user and group of the same name. Also check that `GET` and a missing crumb are refused, and that a removed maintainer loses access at once. T063, T084 and T101 extend this table
- [X] T046 [P] [US2] Write `IT/PoolSettingsTest.java`: `configSubmit` with any administrator-only field gives 403 and changes nothing; `limitsSubmit` as maintainer gives 403; an invalid setting leaves the pool unchanged; executor and remote root changes apply at the next enrollment (FR-003, 004, 007)
- [X] T047 [P] [US2] Write `IT/PoolDeletionTest.java`: deletion during concurrent enrollments leaves no agent behind; a crash after `deleting` is set is completed at startup; a recreated pool of the same name adopts nothing (FR-006)
- [X] T048 [P] [US2] Write `UNIT/ActivityLogTest.java`: condensing by pool, reason and token; eviction order; the 5,000 limit; reload; hostile text stays inside one record (FR-044, 045)
- [X] T049 [P] [US2] Write `IT/PoolAgentActionsTest.java`: disconnect, remove, *Keep* and "remove agents enrolled with this token" act only on current members. An agent last enrolled with another token is left alone, and a revoked token's agents stay connected until removed

### Implementation for User Story 2

- [X] T050 [US2] Add to `POOLS/AgentPoolService.java`: `updateSettings` (maintainer) and `updateLimits` (administrator) under the pool's write lock, recording `SETTINGS_CHANGED` with field names only. Apply the joint allowed-label rule stated below the `AgentPool` table in data-model.md
- [X] T051 [US2] Add to `POOLS/AgentPoolService.java`: `disconnectAgent`, `removeAgent`, `keepAgent` and `removeAgentsOfToken`, checking pool rights plus current membership and holding the agent's name reservation; `keepAgent` maintains data-model.md `PoolMembership.keep` (FR-008, 009, 016)
- [X] T052 [US2] Implement deletion in `POOLS/AgentPoolManager.java` and `POOLS/AgentPoolService.java` in the order given in data-model.md "Deletion", with completion at startup driven by data-model.md `AgentPool.deleting`
- [X] T053 [US2] Add condensing, eviction and background compaction to `POOLS/ActivityLog.java` (research R11). Count failures without a valid token instead of recording them (FR-045)
- [X] T054 [US2] Add the Settings tab: `VIEWS/AgentPoolPage/settings.jelly` with help files, and `configSubmit` and `limitsSubmit` in `POOLS/AgentPoolPage.java`. Maintainers see administrator-only fields read-only, and those fields are not submitted (depends on T050)
- [X] T055 [US2] When `limitsSubmit` removes a maintainer, offer to revoke the tokens that person created (Assumptions in spec.md), in `POOLS/AgentPoolPage.java` and `VIEWS/AgentPoolPage/settings.jelly`; T068 adds rotation of the default token. Add the optional form field to `specs/001-agent-pools-enrollment/contracts/web-and-read-api.md` (depends on T054)
- [X] T056 [US2] Add the Agents tab `VIEWS/AgentPoolPage/agents.jelly` with its actions in `POOLS/AgentPoolPage.java`. Show token note and image fact to maintainers only; last build follows in T097 (depends on T051; FR-047)
- [X] T057 [US2] Add the Activity tab `VIEWS/AgentPoolPage/activity.jelly`, with one filter for sensitive fields in `POOLS/ActivityEntry.java` that the API will reuse (depends on T053; FR-044)
- [X] T058 [US2] Add `VIEWS/AgentPoolPage/delete.jelly` and `doDelete` in `POOLS/AgentPoolPage.java`: show the number of agents affected and require the pool name to be repeated (depends on T052)
- [X] T059 [US2] Add "remove agents enrolled with this token" to `VIEWS/AgentPoolPage/tokens.jelly`, with a confirmation (depends on T051)
- [X] T060 [US2] Run T045–T049 and quickstart scenario 4 (the Bootstrap and API rows wait for T070 and T101); fix what fails in `POOLS/`

**Checkpoint**: Delegation works and its limits are enforced on the server.

---

## Phase 5: User Story 3 - Copy a bootstrap snippet into a launch template (Priority: P1)

**Goal**: A maintainer copies a ready-made snippet that enrolls and starts machines, using a default token that rotates by itself.

**Independent Test**: Paste each snippet unmodified on a matching machine and see it join; open the tab as a reader and find no token ([quickstart](quickstart.md) scenario 7).

### Tests for User Story 3

- [X] T061 [P] [US3] Write `UNIT/BootstrapSnippetsTest.java`: hostile URL, pool name and remote root values are escaped for shell, YAML and PowerShell; the YAML parses; no snippet puts a token or secret on a command line or disables certificate checks; retry and fallback rules follow the "Client should" column of the enrollment contract
- [X] T062 [P] [US3] Write `IT/DefaultTokenTest.java`: created with the pool; no use limit; replaced one day before expiry while the old one keeps working; replaced at once when revoked; replaced when Bootstrap is opened after days of downtime; manual rotation with and without revoking previous ones; attribution as in data-model.md; value encrypted on disk
- [X] T063 [P] [US3] Write `IT/BootstrapPageTest.java`: maintainers and administrators see the token, readers see `<ENROLLMENT_TOKEN>`; `no-store` is set; warnings appear for a non-HTTPS and for a missing controller address. Extend `IT/PoolPermissionTest.java` with `bootstrap` and `rotateDefaultToken`

### Implementation for User Story 3

- [X] T064 [US3] Add default tokens to `POOLS/EnrollmentToken.java` and `POOLS/TokenStore.java`, per data-model.md `EnrollmentToken.value` and `EnrollmentToken.isDefault`: create with the pool, replace, rotate, and replace on revocation in one write (FR-014, 017)
- [X] T065 [US3] Add `rotateDefaultToken(revokePrevious)` to `POOLS/AgentPoolService.java`, and create the default token in `createPool`. Give pools stored without one a default token at load (depends on T064)
- [X] T066 [US3] Create `POOLS/PoolMaintenanceWork.java`, a one-minute `AsyncPeriodicWork` that rotates default tokens and deletes tokens 30 days after expiry or revocation unless an agent still refers to them (depends on T065; research R10)
- [X] T067 [P] [US3] Write four templates in `VIEWS/BootstrapSnippets/`: `cloud-init.yaml`, `kubernetes-daemonset.yaml`, `systemd.sh` and `windows-service.ps1`, as described in research R15 and FR-020, 021. Check on a test cluster that the `jenkins/inbound-agent` image has what the DaemonSet needs; otherwise use an init container and record that in `specs/001-agent-pools-enrollment/research.md`
- [X] T068 [US3] Extend T055: offer default token rotation when a maintainer is removed, in `POOLS/AgentPoolPage.java` and `VIEWS/AgentPoolPage/settings.jelly` (depends on T065)
- [X] T069 [US3] Create `POOLS/BootstrapSnippets.java`, filling in the templates with escaping specific to each format (depends on T067)
- [X] T070 [US3] Add the Bootstrap tab `VIEWS/AgentPoolPage/bootstrap.jelly` with `l:copyButton`, the warnings of FR-022, and the *Rotate* action in `POOLS/AgentPoolPage.java` (depends on T065, T069; FR-018, 020)
- [X] T071 [US3] Run T061–T063; fix what fails in `POOLS/`. Trying the snippets on real hosts is T118

**Checkpoint**: All P1 stories work.

---

## Phase 6: User Story 4 - Labels follow the image, within limits the administrator set (Priority: P2)

**Goal**: Label changes reach existing agents at once, and administrators are warned about risky allowed labels. Filtering at enrollment already exists (T029, T036).

**Independent Test**: Enroll a machine reporting one allowed and one disallowed label, then narrow and widen the allowed list and check which jobs it can run.

### Tests for User Story 4

- [X] T072 [P] [US4] Write `IT/PoolLabelPolicyTest.java`: `cuda12` applied and `release-signing` dropped, listed in the response and Activity; a maintainer saving a disallowed label gets a field error; narrowing removes labels from existing agents at once and widening restores them; node form, `config.xml` and `update-node` cannot add a label; settings changed on disk apply after restart
- [X] T073 [P] [US4] Write `IT/AllowedLabelWarningTest.java`: creating or editing a pool warns when an exact entry or a pattern matches a label carried by a node outside the pool

### Implementation for User Story 4

- [X] T074 [US4] Relabel existing agents when pool labels or allowed labels change, and at startup, in `POOLS/AgentPoolManager.java`: update only agents whose labels differ, and trim labels once per change rather than once per agent (FR-007, 033)
- [X] T075 [US4] Add form validation for labels and allowed labels, including the administrator warning, in `POOLS/AgentPoolPage.java` and `POOLS/AgentPoolsRootAction.java`. The check methods need the same permission as the form, because the warning reveals other nodes' labels (FR-033, 035)
- [X] T076 [US4] Run T072 and T073; fix what fails in `POOLS/`

**Checkpoint**: Every route to a pool agent's labels obeys the administrator's limit.

---

## Phase 7: User Story 5 - A rebuilt machine comes back, or moves pool, as the same agent (Priority: P2)

**Goal**: Permitted moves between pools, with takeover by name ruled out. Same-pool return already exists (T036).

**Independent Test**: Re-enroll a disconnected hostname; then try a connected agent, a manual node, and an agent of another pool with and without permission ([quickstart](quickstart.md) scenario 2).

### Tests for User Story 5

- [X] T077 [P] [US5] Write `IT/AgentReturnTest.java`: return keeps history and *Keep*, refreshes labels, executors and facts, issues a new secret, and works in a full pool. Refused without any change for a connected agent, a manual node, a cloud node and the built-in node, in any letter case, and for a name equal to a label of another node, a pool or a cloud; a catch-all cloud does not block. All conflict responses are identical
- [X] T078 [P] [US5] Write `IT/AgentMoveTest.java`: refused without permission; when permitted, the agent takes only the new pool's settings, loses *Keep*, counts against the new ceiling, and appears in both pools' Activity. Cover opposite moves at the same time (no deadlock), permission withdrawn between reserve and commit, and a full target pool

### Implementation for User Story 5

- [X] T079 [US5] Add move targets to `POOLS/AgentPool.java`, `POOLS/AgentPoolService.java` and `VIEWS/AgentPoolPage/settings.jelly`, per data-model.md `AgentPool.moveTargets`; remove a deleted pool from other pools' lists (FR-002, 004)
- [X] T080 [US5] Support moves in `POOLS/EnrollmentService.java`: check the permission in both `reserve` and `commit`, take both pools' read locks in pool-id order, build the membership from scratch, and record `MOVED_IN` and `MOVED_OUT` (depends on T079; FR-030)
- [X] T081 [US5] Run T077 and T078 and quickstart scenario 2; fix what fails in `POOLS/`

**Checkpoint**: Rebuilt and promoted machines keep their identity, and no one else's can be taken.

---

## Phase 8: User Story 6 - Check machines against an inventory before they join (Priority: P2)

**Goal**: An optional hook, limited to approved destinations, that never holds up anyone else.

**Independent Test**: Use a stub that allows, refuses, times out, redirects and returns malformed answers ([quickstart](quickstart.md) scenario 5).

### Tests for User Story 6

- [X] T082 [P] [US6] Write `UNIT/HookAddressTest.java`: destination comparison with default ports and letter case; loopback, link-local, unspecified, multicast and metadata addresses refused, including IPv6 and IPv4-mapped forms and host names with several addresses; a listed literal address is allowed
- [X] T083 [P] [US6] Write `IT/AdmissionHookTest.java` against every row of the outcomes table in [admission-hook.md](contracts/admission-hook.md): 307/308 followed and others not; the secret not sent to another destination; the machine cannot override `pool`, `tokenNote` or `test`; an oversized or slow body; proxy settings used; `ALLOW` on unavailable, but never for an unapproved destination
- [X] T084 [P] [US6] Write `IT/HookSettingsTest.java`: an unapproved address is refused on save and on test with no request sent; the secret is never returned and is cleared when the destination changes; a warning appears for a secret over `http://`; **Test hook** creates no agent and uses no token. Extend `IT/PoolPermissionTest.java` with `testHook` and the approved-destinations setting
- [X] T085 [P] [US6] Write `IT/EnrollmentDuringHookTest.java`: while the hook waits, revoke or expire the token, lower the ceiling, delete the pool, narrow the labels, or create the name by hand; each is honoured at commit. Repeat the T023 races with a hook released all at once. With 300 waiting hooks, enrollment elsewhere and page loads continue; over the limits gives 503; a client that disconnects leaks no reservation

### Implementation for User Story 6

- [X] T086 [US6] Create `POOLS/AdmissionHook.java`, per data-model.md `AdmissionHook.url`, `AdmissionHook.secret` and `AdmissionHook.onUnavailable`, and add data-model.md `AgentPool.hook` to `POOLS/AgentPool.java`
- [X] T087 [P] [US6] Create `POOLS/ApprovedHookDestinations.java`, a `GlobalConfiguration` in the security category with `VIEWS/ApprovedHookDestinations/config.jelly` and help, requiring Administer; entries per data-model.md "ApprovedDestination" (FR-041)
- [X] T088 [US6] Create `POOLS/AdmissionHookClient.java`: approval and address check before every request, our own redirect handling, one deadline for the whole exchange, a capped body, and distinct outcomes for allow, refuse, unavailable and unapproved, all without blocking the calling thread (depends on T026, T086, T087; research R8)
- [X] T089 [US6] Run the hook between `reserve` and `commit` in `POOLS/EnrollmentService.java`; commit on a small dedicated executor; record `HOOK_CALL` and `HOOK_SKIPPED`; pass hook labels through `PoolLabels` (depends on T088; FR-025, 026, 042, 044)
- [X] T090 [US6] Use servlet async in `POOLS/EnrollmentEndpoint.java` for pools with a hook, with the limits and non-async fallback of research R8. Make completion and reservation release happen exactly once across success, timeout, error and client disconnect (depends on T089; FR-055)
- [X] T091 [US6] Add hook settings to `VIEWS/AgentPoolPage/settings.jelly`, and `testHook` with `VIEWS/AgentPoolPage/testHook.jelly` to `POOLS/AgentPoolPage.java`, showing the answer as plain text to the caller only (depends on T088; FR-040, 043) — *Note: the view is named `testResult.jelly`*
- [X] T092 [US6] Run T082–T085 and quickstart scenario 5; fix what fails in `POOLS/`

**Checkpoint**: Regulated teams can vet machines, and slow hooks affect no one else.

---

## Phase 9: User Story 7 - Find out what a pool offers (Priority: P3)

**Goal**: Anyone with Overall/Read can see what pools exist, what they offer and how busy they are, on pages and through the API.

**Independent Test**: Sign in with only Overall/Read and view the list, each open tab and the API.

### Tests for User Story 7

- [X] T093 [P] [US7] Write `UNIT/PoolStatisticsTest.java`: 24-hour utilization buckets, enrollment rate, refusals by reason, hook latency and time to first build, using a controllable clock
- [X] T094 [P] [US7] Write `IT/PoolReaderPagesTest.java`: a reader reaches the list from the dashboard, Nodes page and Manage Jenkins URL, and opens Overview, Agents, Bootstrap and Activity. A last build in a job they cannot see is not disclosed by page or API, and hostile text in every displayed field appears as plain text
- [X] T095 [P] [US7] Write `IT/PoolApiTest.java`: every field in the read API table of [web-and-read-api.md](contracts/web-and-read-api.md) at depths 0–3 in JSON and XML, as reader, maintainer and administrator, including `tree=` requests naming hidden fields. Hidden fields are absent, and no known token, connection secret or hook secret appears

### Implementation for User Story 7

- [X] T096 [US7] Create `POOLS/PoolStatistics.java`, fed by `POOLS/EnrollmentService.java` and sampled each minute by `POOLS/PoolMaintenanceWork.java` (research R11; FR-051)
- [X] T097 [US7] Create `POOLS/PoolExecutorListener.java`, maintaining data-model.md `PoolMembership.firstBuildAt` and `PoolMembership.lastBuildId`, including for Pipeline `node` blocks; add last build to `VIEWS/AgentPoolPage/agents.jelly`, resolved with the viewer's permissions (depends on T096; FR-047)
- [X] T098 [US7] Complete `VIEWS/AgentPoolsRootAction/index.jelly` (labels, online/ceiling, utilization) and `VIEWS/AgentPoolPage/index.jelly` (24-hour utilization and statistics). Show refusals and hook latency to maintainers only (depends on T096; FR-005)
- [X] T099 [P] [US7] Add an **Agent Pools** button to `core/src/main/resources/hudson/model/ComputerSet/index.jelly`, shown only when the feature is on
- [X] T100 [US7] Export the read API with `@ExportedBean`/`@Exported` in `POOLS/AgentPoolsRootAction.java` and `POOLS/AgentPoolPage.java`, reusing the T057 filter. Bootstrap always contains the placeholder, even for administrators (depends on T096, T097; FR-050)
- [X] T101 [US7] Extend `IT/PoolPermissionTest.java` with the API and run T093, T094 and T095; fix what fails in `POOLS/`

**Checkpoint**: Developers can find pools and write label expressions without asking anyone.

---

## Phase 10: User Story 8 - Clean up, audit and automate (Priority: P3)

**Goal**: Dead agents disappear by themselves, enrollments can be traced, and pools can be scripted.

**Independent Test**: Let an agent exceed its retention time, trace its enrollment in Activity, and repeat the maintainer actions through the CLI ([quickstart](quickstart.md) scenario 6).

### Tests for User Story 8

- [X] T102 [P] [US8] Write `IT/PoolRetentionTest.java` with a controllable clock: removed after the retention time, also when never connected; kept if marked *Keep*, building, or connected but marked offline; the count restarts at controller start; an agent returning at the same moment is not removed (FR-048)
- [X] T103 [P] [US8] Write `IT/ActivityTraceTest.java`: every enrollment, before and after restart and after many refusals, gives its token, creator, source address and time; `X-Forwarded-For` does not change the recorded address (FR-044–046)
- [X] T104 [P] [US8] Write `test/src/test/java/hudson/cli/ListAgentPoolsCommandTest.java` against [cli.md](contracts/cli.md)
- [X] T105 [P] [US8] Write `test/src/test/java/hudson/cli/CreateEnrollmentTokenCommandTest.java` against [cli.md](contracts/cli.md): `--ttl 0` exits 2 and creates nothing; the token alone is on standard output
- [X] T106 [P] [US8] Write `test/src/test/java/hudson/cli/RevokeEnrollmentTokenCommandTest.java` against [cli.md](contracts/cli.md): an ambiguous prefix lists matches and revokes nothing; a full token is refused and not echoed
- [X] T107 [P] [US8] Write `test/src/test/java/hudson/cli/RemovePoolAgentCommandTest.java` against [cli.md](contracts/cli.md): a manual node and an agent of another pool exit 3 and stay

### Implementation for User Story 8

- [X] T108 [US8] Add retention to `POOLS/PoolMaintenanceWork.java` as in research R12, with a listener for observed disconnects, holding the name reservation during removal and recording `AGENT_REMOVED`; the limit is data-model.md `AgentPool.retentionMinutes`
- [X] T109 [US8] Create `ListAgentPoolsCommand.java`, `CreateEnrollmentTokenCommand.java`, `RevokeEnrollmentTokenCommand.java` and `RemovePoolAgentCommand.java` in `core/src/main/java/hudson/cli/`, all calling `AgentPoolService`. Add descriptions to `core/src/main/resources/hudson/cli/Messages.properties` and list the classes in `POOLS/AgentPoolsExtensionFilter.java` (FR-049)
- [X] T110 [US8] Run T102–T107 and quickstart scenario 6, plus the CLI row of scenario 3; fix what fails in `POOLS/` and `core/src/main/java/hudson/cli/`

**Checkpoint**: All stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T111 [P] Write `IT/SecretLeakTest.java`: after enrollments, failures and hook calls with known secret values, search all pool pages, the API, logs at `FINEST`, Activity, error responses and every file in `$JENKINS_HOME`. A connection secret may appear only in the enrollment response and, as today, on the agent page for people with Computer/Connect (FR-019; SC-006)
- [X] T112 [P] Complete `IT/AgentPoolsDisabledTest.java` with `RealJenkinsExtension`: when switched off after use, pages, API, enrollment, CLI, rotation and retention are gone, agents still connect with their enrollment secrets only, and switching it on again restores the pools (FR-052)
- [X] T113 [P] Write `IT/AgentPoolRestartTest.java`: pools, tokens, use counts, memberships and Activity survive a restart, and an enrollment interrupted by a crash leaves no usable half-agent and never gives back a persisted use
- [X] T114 [P] Write `docs/agent-pools-swarm-migration.adoc`: the Swarm option mapping, deletion of existing nodes first, the 7-day token limit, reverse proxy and WebSocket needs, and the downgrade warning from research "Assumptions made without stakeholders" (FR-053)
- [X] T115 Write `IT/AgentPoolLoadTest.java` with both cases of the quickstart load check, disabled unless `-Djenkins.agentpools.loadTest=true`. Run it on an 8 vCPU controller and record results in `specs/001-agent-pools-enrollment/research.md`; if FR-054 is missed, profile `Queue` lock use and label trimming in `core/src/main/java/jenkins/model/Nodes.java` — *Note: measured on 8 cores of a shared machine, not on a dedicated controller; see research.md*
- [X] T116 Check accessibility and appearance of all views in `VIEWS/`: keyboard use, labels, table headers, status not shown by colour alone, dark theme, narrow screens, and no Content Security Policy violations
- [X] T117 Review the finished code against the five "Security points for review" in `specs/001-agent-pools-enrollment/plan.md` and SC-005; add a regression test in `IT/` for each problem found
- [X] T118 Run all of `specs/001-agent-pools-enrollment/quickstart.md`, including the snippets on real Linux, Windows and Kubernetes hosts with an HTTPS controller and `ps -ef` checks. Record any scenario that could not be run — *Note: Windows and HTTPS could not be run; see research.md*
- [X] T119 Remove the proof tests `IT/AsyncEnrollmentProofTest.java`, `IT/TcpSecretProofTest.java` and `IT/AddNodeBurstProofTest.java` where later tests cover them. Then run the full `jenkins.agents.pools` tests, the T001 list, `mvn spotless:check`, Checkstyle, SpotBugs and `yarn lint`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup (1) ──> Foundational (2) ──> US1 (3) ──> US2 (4) ──┬──> US4 (6)
                                    │                    ├──> US5 (7)
                                    │                    ├──> US6 (8)
                                    └──> US3 (5) ────────┴──> US7 (9), US8 (10) ──> Polish (11)
```

| Story | Needs | Why |
|---|---|---|
| US1 | Phase 2 | Membership and secrets |
| US2 | US1 | Pools, tokens and enrolled agents to manage |
| US3 | US1; T068 also needs T055 | Token store and enrollment. The rest can run beside US2 |
| US4, US5, US6 | US1, US2 | Settings tab, `updateSettings` and `updateLimits`. Independent of each other |
| US7 | US1, US2, US3 | Shows the Agents, Activity and Bootstrap tabs; sampling runs in T066's periodic work. Hook latency has data only once US6 is done |
| US8 | US1, US2, US3 | Shares `removeAgent` (T051) and the periodic work (T066). Independent of US7 |

Each story can still be *tested* on its own once what it needs is in place.

### Within each story

- Tests first, then domain classes, service, endpoint or pages, and finally the run-and-fix task.
- `AgentPoolService.java`, `AgentPoolPage.java`, `EnrollmentService.java`, `settings.jelly` and `PoolPermissionTest.java` are changed by several stories. People working on stories in parallel should agree on the order in which those changes are merged.

### Release gate

Do not release US1 alone. The first release needs Phases 1–5 plus the tasks below, because without them pools fill up with dead agents, withdrawn labels stay on existing agents, secrets are not proven safe, and the feature is not proven removable:

- T108 with its test T102 (retention)
- T074 with its test T072 (relabelling when allowed labels change)
- T111 (secret leaks)
- T112 (switching off)

## Parallel Opportunities

- **Setup**: T003, T004 and T005.
- **Tests**: within each phase, all test tasks marked [P].
- **Stories**: US2 with US3 after US1; US4, US5 and US6 after US2; US7 with US8 after US3.
- **Polish**: T111, T112, T113 and T114.

### Examples

```text
Phase 2:  T007, T008, T009                               (tests)
US1:      T019–T025 (tests); then T026, T027, T032, T038
US2:      T045–T049 (tests)
US3:      T061, T062, T063 (tests); then T067 beside T064–T066
US4:      T072, T073 (tests)
US5:      T077, T078 (tests)
US6:      T082, T083, T084, T085 (tests); then T086 beside T087
US7:      T093, T094, T095 (tests); then T099 beside T096
US8:      T102–T107 (tests); then T108 beside T109
```

---

## Implementation Strategy

### MVP first

1. Phases 1 and 2. Have the core changes reviewed on their own.
2. Phase 3 (US1). Stop and validate with quickstart scenarios 1 and 3. This is the demo.

### Incremental delivery

1. **First release**: add US2 and US3 and pass the [release gate](#release-gate).
2. **Second**: US4, US5 and US6, in any order. Until US5, a machine cannot move pool: the attempt gets a name conflict. The label warnings of US4 also arrive here; its relabelling is already in the first release.
3. **Third**: US7 and US8, then the rest of Polish.

## Decisions made while generating these tasks

- **Tests are included** although spec.md does not ask for them, because plan.md does.
- **Return to the same pool is in US1**, not US5: snippets (US3) and rebuilt machines need it, and it shares the commit code. US5 adds moves and the full set of takeover tests.
- **Activity storage is in US1**, so that every story can record events. Its tab, condensing and eviction are in US2.
- **Default tokens are in US3**, their only user. T065 adds one to pools created before it.
- **Retention stays in US8 and relabelling in US4**, as in the spec, but both are part of the release gate: the plan advises it for retention, and withdrawing a label is a security control.
- **Revoking a removed maintainer's tokens** is in the spec's assumptions but missing from the page contract; T055 adds it there.

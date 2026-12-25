# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md (Constitution Check, Testing, Project Structure) requires tests for new behaviour and names the test classes. Write each test with its story; it should fail before the matching implementation task and pass after it.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US8)
- Every task names an exact file path under the source layout in plan.md
- Field constraints cite `data-model.md` as `Entity.field`. Only the task-specific narrowing is stated in the task text.

## Decisions recorded at generation time

No user was available to answer questions, so these choices were made here and should be confirmed in review:

1. **Tests included** (see the note above). Test classes follow plan.md. `BootstrapSnippetsTest.java` (T080) is an addition not named in plan.md; it covers US6 rendering.
2. **Utilisation (FR-005, US7)**: plan.md does not say how the 24-hour executor utilisation is measured. T096 samples busy executors once a minute into an in-memory 24-hour window per pool. It is not persisted, so the value restarts after a controller restart.
3. **Retention and rotation (FR-040, FR-010)** cut across stories, so they are in the Polish phase (T106 to T109), not in a user-story phase.
4. **Metrics (FR-047)** are in-process only, per research.md R11 (T110). Wiring to an external system is an open item and is not a task here.
5. **Pool default token (FR-010)** is created when the pool is created. This belongs to US2 (T041), because US1 needs a default token to exist.
6. **Executor upper bound** is 64 (research.md R19), kept in one constant.

## Path Conventions

- Main code: `core/src/main/java/jenkins/agentpools/` (package layout from plan.md)
- Resources: `core/src/main/resources/jenkins/agentpools/`
- Unit tests: `core/src/test/java/jenkins/agentpools/`
- Integration tests (`JenkinsRule`): `test/src/test/java/jenkins/agentpools/`
- Build and format: `mvn -pl core test -Dtest='jenkins.agentpools.**'`, `mvn -pl test -Dtest='jenkins.agentpools.**' test`, `mvn spotless:apply`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project skeleton and a build baseline. No new dependencies (research.md R20).

- [X] T001 Create the package descriptor `core/src/main/java/jenkins/agentpools/package-info.java` with a Javadoc that states the package is internal to core (feature summary from plan.md Summary)
- [X] T002 Create the `cli` subpackage marker `core/src/main/java/jenkins/agentpools/cli/package-info.java`
- [X] T003 [P] Create the localisation base `core/src/main/resources/jenkins/agentpools/Messages.properties` with an initial key for each error code (`unauthorized`, `forbidden`, `conflict`, `invalid_request`, `service_unavailable`) and the pool page titles (Overview, Agents, Tokens, Bootstrap, Activity, Settings)
- [X] T004 Confirm the core build compiles before changes with `mvn -am -pl core -Pquick-build compile` (quickstart Setup). Record any failure in the PR notes and stop before Phase 2

**Checkpoint**: Skeleton builds. Phase 2 can start.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared model, validation, persistence and root actions that every user story uses. No user story work starts until this is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Implement the feature switch in `core/src/main/java/jenkins/agentpools/AgentPoolsFeature.java`: `isEnabled()` reads `jenkins.agentpools.enabled` with `SystemProperties.getBoolean(name, true)` (research.md R15, FR-053, FR-054)
- [X] T006 [P] Implement name and label validation in `core/src/main/java/jenkins/agentpools/PoolNames.java`. Pool names follow `data-model.md` `AgentPool.name` (URL-safe `[a-z0-9][a-z0-9-]{0,62}`). Labels follow `data-model.md` `AgentPool.labels` and research.md R13: reject empty, whitespace and label operators `& | ! ( )`. Add node-name normalisation (invalid characters become `-`, then `Jenkins.checkGoodName`) for `EnrollmentRequest.name` and `EnrollmentRequest.hostname` (FR-021)
- [X] T007 [P] Write `core/src/test/java/jenkins/agentpools/PoolNamesTest.java` covering pool-name rules, label rejection (space, operators, empty), name normalisation and the collision case where two hostnames normalise to one name (spec edge case). Depends on T006
- [X] T008 [P] Implement `core/src/main/java/jenkins/agentpools/EnrollmentToken.java`: 32 bytes from `SecureRandom`, base64url without padding, SHA-256 `digest`, UUID `id`, `displayPrefix` (first 6 characters), expiry from 1h/24h/7d, `maxUses`, `useCount`, `revoked` (set once), `isDefault`, `creator`, `note` (max 200). Field rules per `data-model.md` `EnrollmentToken.*`. Store the digest only (FR-013, research.md R5)
- [X] T009 [P] Write `core/src/test/java/jenkins/agentpools/EnrollmentTokenTest.java` covering digest verification, prefix, expiry checks, revoke-once and use counting up to `EnrollmentToken.maxUses`. Depends on T008
- [X] T010 [P] Implement `core/src/main/java/jenkins/agentpools/PoolAgentProperty.java` as a `NodeProperty` with the fields in `data-model.md` `PoolAgentProperty.*`: `poolName`, `tokenId`, `hostname`, `sourceAddress`, `facts`, `reportedLabels`, `hookLabels`, `enrolledAt`, `offlineSince`, `keep`, `firstBuildAt`. The derived label set is computed as in `data-model.md` (FR-027). Mark `@Restricted(NoExternalUse.class)` (plan.md Constitution Check)
- [X] T011 Implement the `AgentPool` model in `core/src/main/java/jenkins/agentpools/AgentPool.java` as a `Saveable`, persisted with `XmlFile` at `$JENKINS_HOME/agent-pools/<name>/config.xml` (research.md R1). Fields follow `data-model.md` `AgentPool.*` (`name`, `description`, `labels`, `executorsPerAgent`, `remoteDirectory`, `agentCeiling`, `retentionMinutes`, `admissionHook`, `maintainers`, `defaultTokenId`, `tokens`). `name` is immutable after creation. Depends on T006, T008
- [X] T012 Add the per-pool lock and the digest-to-token index to `core/src/main/java/jenkins/agentpools/AgentPool.java`: one `ReentrantLock` per pool (research.md R6) and an in-memory `digest` index rebuilt when the pool loads (data-model.md EnrollmentToken Lookup). Depends on T011
- [X] T013 Implement `core/src/main/java/jenkins/agentpools/AgentPools.java` as a `RootAction` at `/agent-pools` and a startup loader that reads every `$JENKINS_HOME/agent-pools/*/config.xml` into the pool index (research.md R1, R9). Return 404 when `AgentPoolsFeature` is disabled. Depends on T005, T011
- [X] T014 Implement `core/src/main/java/jenkins/agentpools/AgentPoolEnrollment.java` as an `UnprotectedRootAction` at `/agent-enroll` that accepts only `POST /agent-enroll/{pool}`. Other methods return 405. Feature disabled returns 404 with no other information. Reject bodies over 64 KB as `invalid_request` (contracts/enrollment-endpoint.md). Depends on T005
- [X] T015 [P] Implement `core/src/main/java/jenkins/agentpools/AgentPoolCrumbExclusion.java` exempting the POST path `/agent-enroll/*` from the crumb check (research.md R9, FR-017)
- [X] T016 [P] Implement `core/src/main/java/jenkins/agentpools/PoolAccess.java` with `canRead` (`Jenkins.READ`), `canAdminister` (`Jenkins.ADMINISTER`) and `canManage(user)` (administrator, or a user id or granted authority in `AgentPool.maintainers`) (research.md R8, FR-048 to FR-050)
- [X] T017 [P] Implement `core/src/main/java/jenkins/agentpools/PoolActivityLog.java`: a capped log of 5,000 entries persisted to `activity.xml` in the pool directory. Entries follow `data-model.md` `ActivityEntry.*`, including the `type` enum. The write path rejects any value equal to a token value or connection secret held in memory (FR-045, FR-046, research.md R14, data-model.md Redaction)
- [X] T018 [P] Write `core/src/test/java/jenkins/agentpools/PoolActivityLogTest.java` covering the 5,000-entry cap, the redaction check that rejects a token value or secret, and that `details.bodyPreview` is limited to 2 KB. Depends on T017
- [X] T019 [P] Implement `core/src/main/java/jenkins/agentpools/EnrollmentException.java` with the error codes from FR-030 plus `invalid_request` (contracts/enrollment-endpoint.md): `unauthorized` (401), `forbidden` (403), `conflict` (409), `invalid_request` (400), `service_unavailable` (503, `retryable` true). Include `message`, which must never hold a token value, secret, other pool name or non-pool node name
- [X] T020 [P] Implement `core/src/main/java/jenkins/agentpools/EnrollmentRequest.java` with parsing and validation of the body in contracts/enrollment-endpoint.md. Field rules follow `data-model.md` `EnrollmentRequest.*`: `name`, `hostname`, `os`, `arch`, `javaVersion`, `labels` (each passes `PoolNames`, any failure refuses the whole request), `executors` (1 to 64, R19) and `facts` (string values only; drop keys matching `secret`, `token`, `password`, case-insensitive). Depends on T006
- [X] T021 [P] Implement `core/src/main/java/jenkins/agentpools/EnrollmentResult.java` with the success response fields in `data-model.md` `EnrollmentResult.*` (`agentName`, `secret`, `jenkinsUrl`, `webSocket`, `workDir`, `outcome` as `CREATED`, `RETURNED` or `MOVED`) and the JSON shape in contracts/enrollment-endpoint.md

**Checkpoint**: Foundation ready. User story implementation can now begin in parallel.

---

## Phase 3: User Story 1 - A machine joins a pool on its own at boot (Priority: P1) 🎯 MVP

**Goal**: A machine presents a valid bearer token to `POST /agent-enroll/{pool}` and gets a new agent with a connection secret back, with no administrator action.

**Independent Test**: Create a pool with a default token. A machine with no existing node calls the endpoint with that token and connects. The agent appears online in the node list, and a job restricted to a pool label runs on it (spec US1 Independent Test).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T022 [P] [US1] Write the enrollment integration test class `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java` (JenkinsRule). First cases: new machine with a valid token gets `CREATED` and a secret; unknown, expired, revoked and wrong-pool tokens get 401 `unauthorized` and create no agent (US1 scenarios 1 and 2)
- [X] T023 [P] [US1] Add a case to `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java` for a request with no name and no hostname: the agent is named `<pool>-<8 hex>` and the response includes all fields from `EnrollmentResult` (US1 scenario 3)
- [ ] T024 [P] [US1] Add a case to `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java` that calls the endpoint with no Jenkins user, no session and no crumb, and only the bearer token. Expect success (US1 scenario 4, FR-017) _(Not complete: HTTP-level endpoint case not written: the JenkinsRule harness returned 404 for all root actions in this environment (see implementation notes).)_

### Implementation for User Story 1

- [X] T025 [US1] Implement token verification in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: read the bearer header (the only accepted credential form), compute the digest, look it up in the pool index, and refuse as `unauthorized` when the token is unknown, expired, revoked or from another pool (FR-018, contracts/enrollment-endpoint.md). Depends on T012, T014, T019
- [X] T026 [US1] Implement pool resolution in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: an unknown pool name returns `unauthorized`, not 404, so pool names cannot be probed (contracts/enrollment-endpoint.md). Depends on T025
- [X] T027 [US1] Implement name resolution in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: requested `name`, otherwise `hostname`, otherwise a generated `<pool>-<8 random hex>`. Normalise with `PoolNames` (FR-021). Depends on T006, T025
- [X] T028 [US1] Implement the ceiling and use-count checks for a new machine in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`, under the pool lock: refuse `conflict` when the pool is at `AgentPool.agentCeiling` (FR-019), and refuse `conflict` when the token is used up (`EnrollmentToken.useCount` reaching `EnrollmentToken.maxUses`, A-6). Increment `useCount` only on a first enrollment. Depends on T012, T025
- [X] T029 [US1] Create the agent in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: a `DumbSlave` with `Node.Mode.EXCLUSIVE` (FR-004), a `PoolAgentProperty` (research.md R2), a WebSocket-capable JNLP launcher, and the executors count from the request or `AgentPool.executorsPerAgent` (FR-029). Add it with `Jenkins.addNode` while holding the pool lock (research.md R6). Remote directory defaults to `/home/jenkins/agent` or `C:\jenkins\agent` by OS when `AgentPool.remoteDirectory` is unset (A-18). Depends on T010, T028
- [X] T030 [US1] Compute the connection secret in `core/src/main/java/jenkins/agentpools/EnrollmentService.java` after the commit and outside the lock, from `JnlpAgentReceiver.DATABASE.getSecretOf(name)`, for the final name only (research.md R3). Depends on T029
- [X] T031 [US1] Build the success response in `core/src/main/java/jenkins/agentpools/AgentPoolEnrollment.java`: `agentName`, `secret`, `jenkinsUrl` from the configured root URL (FR-055), `webSocket: true`, `workDir`, `outcome`. Send `Cache-Control: no-store` (contracts/enrollment-endpoint.md). Depends on T021, T030
- [X] T032 [US1] Map every `EnrollmentException` to the structured error body `{error, message, retryable}` and the HTTP status in contracts/enrollment-endpoint.md, in `core/src/main/java/jenkins/agentpools/AgentPoolEnrollment.java`. Depends on T019, T031
- [X] T033 [US1] Write one activity entry per attempt in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: `ENROLLED` on success, `REFUSED` with the reason code on failure. Record the token note, never the value (FR-045). Depends on T017, T028

**Checkpoint**: US1 works alone. A machine with a valid token gets an agent and a secret. Run the US1 tests.

---

## Phase 4: User Story 2 - Team ownership without administrator rights (Priority: P1)

**Goal**: An administrator creates and deletes pools and sets the ceiling and maintainers. Maintainers create and revoke tokens and edit labels, executors, retention and the hook without administrator rights.

**Independent Test**: As administrator, create a pool and name a non-admin user as maintainer. As that user, create a token, change labels and revoke the token. Confirm the user cannot change the ceiling or maintainers (spec US2 Independent Test).

### Tests for User Story 2 ⚠️

- [X] T034 [P] [US2] Write `test/src/test/java/jenkins/agentpools/AgentPoolPermissionsTest.java` (JenkinsRule) covering: a maintainer creates and revokes a token; a maintainer cannot change `AgentPool.agentCeiling` or `AgentPool.maintainers`; a non-maintainer cannot create a token or remove an agent (US2 scenarios 1 to 4, FR-003, FR-049, FR-050)
- [X] T035 [P] [US2] Add a case to `test/src/test/java/jenkins/agentpools/AgentPoolPermissionsTest.java` that a revoked token stops enrollment immediately while agents already enrolled with it stay connected (FR-011, US2 scenario 4)

### Implementation for User Story 2

- [X] T036 [US2] Implement pool create, edit and delete in `core/src/main/java/jenkins/agentpools/AgentPools.java`. Create and delete require `Jenkins.ADMINISTER` (FR-001, FR-049). Depends on T013, T016
- [X] T037 [US2] Implement the admin-only fields in `core/src/main/java/jenkins/agentpools/AgentPool.java` and `AgentPools.java`: `agentCeiling` (≥ 1 and not below the current agent count, per `data-model.md` AgentPool Validation) and `maintainers` (FR-003). Other fields (labels, executors, remote directory, retention, hook) use `PoolAccess.canManage` (FR-050). Depends on T016, T036
- [X] T038 [P] [US2] Create the pool form views `core/src/main/resources/jenkins/agentpools/AgentPools/index.jelly` (pool list placeholder) and `core/src/main/resources/jenkins/agentpools/AgentPools/newPool.jelly` (create form, admin only, fields per FR-002). Depends on T036
- [X] T039 [P] [US2] Create the pool tab shell `core/src/main/resources/jenkins/agentpools/AgentPool/index.jelly` with tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings (FR-005)
- [X] T040 [US2] Implement pool deletion in `core/src/main/java/jenkins/agentpools/AgentPool.java` following the sequence in `data-model.md` "Pool deletion sequence": set `deleting` under the lock, revoke all tokens (log `TOKEN_REVOKED`), interrupt builds on pool agents, disconnect and remove agents, delete the directory and remove it from the index (FR-006). Depends on T012, T017
- [X] T041 [US2] Create the default token when a pool is created in `core/src/main/java/jenkins/agentpools/AgentPool.java`: `isDefault` true, `creator` `system`, 7-day expiry, `AgentPool.defaultTokenId` set (FR-010, `data-model.md` EnrollmentToken.isDefault). Depends on T008, T036
- [X] T042 [US2] Implement token creation in `core/src/main/java/jenkins/agentpools/AgentPool.java` under the lock. Expiry is 1 hour, 24 hours or 7 days, default 24 hours (FR-007). `maxUses` is between 1 and `AgentPool.agentCeiling`. Note is at most 200 characters. Returns the full value once and stores only the digest (FR-008, FR-013). Depends on T008, T012, T016
- [X] T043 [US2] Implement token revocation in `core/src/main/java/jenkins/agentpools/AgentPool.java`: set `EnrollmentToken.revoked` (set once, FR-011), log `TOKEN_REVOKED`. Depends on T012, T017
- [X] T044 [US2] Implement "remove all agents enrolled with this token" in `core/src/main/java/jenkins/agentpools/AgentPool.java`, matching agents by `PoolAgentProperty.tokenId` (FR-012). Depends on T010, T043
- [X] T045 [US2] Create `core/src/main/resources/jenkins/agentpools/AgentPool/tokens.jelly`: list with note, `displayPrefix`, creator, created and expiry times, `useCount` of `maxUses`, and a Revoke action. Show the full value only in the one-time creation response, and show the Tokens tab only to maintainers and administrators (FR-008, FR-050). Depends on T042, T043
- [X] T046 [P] [US2] Create `core/src/main/resources/jenkins/agentpools/AgentPool/settings.jelly` for maintainers and administrators: labels, executors, remote directory, retention and hook fields. Admin-only fields are read-only for maintainers (FR-002, FR-003, FR-050). Depends on T037
- [X] T047 [P] [US2] Create the help files `core/src/main/resources/jenkins/agentpools/help-agentCeiling.html`, `help-maintainers.html`, `help-labels.html`, `help-executorsPerAgent.html` and `help-retentionMinutes.html`, each describing its field in the spec's words (FR-002)

**Checkpoint**: US2 works alone. Maintainers manage tokens and settings, and administrator-only fields are refused for them.

---

## Phase 5: User Story 3 - Pool agents behave like any other agent and match existing label expressions (Priority: P1)

**Goal**: Pool agents carry the union of pool labels, reported labels, hook labels and OS/architecture labels. They run jobs whose label expression matches them and never take unlabelled jobs.

**Independent Test**: Enroll a machine that reports `cuda12` and `docker` into a pool labelled `linux`. A job restricted to `linux && cuda12` runs on it. Re-enroll it reporting `cuda13` instead of `cuda12`, and the `cuda12` job no longer matches (spec US3 Independent Test).

### Tests for User Story 3 ⚠️

- [X] T048 [P] [US3] Add label cases to `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java`: the agent carries the pool label, the reported labels and the OS and architecture labels (US3 scenario 1); a job restricted to `docker && cuda12` is eligible (scenario 2); a job with no label expression never runs on the agent (FR-004, scenario 3)
- [X] T049 [P] [US3] Add to `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java` the re-enroll case: `cuda12` is replaced by `cuda13` after re-enrollment (scenario 4), and a request asking for two executors gets two when the pool default is one (scenario 5)
- [X] T050 [P] [US3] Add to `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java` the invalid-label case: `bad label` returns 400 `invalid_request` and no other label from that request is applied (FR-028, spec edge case "Invalid label in the request")

### Implementation for User Story 3

- [X] T051 [US3] Implement the label union in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: `AgentPool.labels` ∪ `PoolAgentProperty.reportedLabels` ∪ `PoolAgentProperty.hookLabels` ∪ OS and architecture labels (FR-027, `data-model.md` PoolAgentProperty Derived). Depends on T010, T020, T029
- [X] T052 [US3] Refresh labels on every successful enrollment in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: store the new `reportedLabels`, remove labels from the previous enrollment that are not in the new union, and apply them to the node (FR-027, contracts/enrollment-endpoint.md behaviour notes). Depends on T051
- [X] T053 [US3] Validate every label in `core/src/main/java/jenkins/agentpools/EnrollmentRequest.java` and `EnrollmentService.java` before applying anything. One invalid label refuses the whole request with `invalid_request` and a clear message (FR-028). Depends on T020, T051
- [X] T054 [US3] Resolve the executor count in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: the request value if present, otherwise `AgentPool.executorsPerAgent`. Refuse values outside 1 to 64 as `invalid_request` (FR-029, research.md R19, `data-model.md` EnrollmentRequest.executors). Depends on T020, T029
- [X] T055 [US3] Write the matching metadata for OS and architecture labels in `core/src/main/java/jenkins/agentpools/PoolAgentProperty.java` (the derived label string) so the node label expression matches normal nodes (SC-009). Depends on T010, T051

**Checkpoint**: US3 works alone. Pool agents route jobs through existing label expressions.

---

## Phase 6: User Story 4 - A returning machine keeps its identity and history (Priority: P2)

**Goal**: A machine that enrolls with the name of an existing pool agent returns as that agent. A machine moving between pools is moved with both logs updated. Names of non-pool nodes and names of connected agents are refused.

**Independent Test**: Enroll `build-17`, run a build on it, then enroll a second machine with the same name. One `build-17` agent remains with its history and the new labels (spec US4 Independent Test).

### Tests for User Story 4 ⚠️

- [X] T056 [P] [US4] Write `test/src/test/java/jenkins/agentpools/AgentPoolReturningMachineTest.java` (JenkinsRule): a returning machine with the same name and hostname keeps the agent, its build history and workspace, gets refreshed labels and executors, and no duplicate is created (US4 scenario 1, FR-023, SC-006)
- [X] T057 [P] [US4] Add to `test/src/test/java/jenkins/agentpools/AgentPoolReturningMachineTest.java` the move case: an agent in pool A enrolls with a valid token for pool B and both activity logs record `POOL_MOVE_OUT` and `POOL_MOVE_IN` (US4 scenario 2, FR-026)
- [X] T058 [P] [US4] Add to `test/src/test/java/jenkins/agentpools/AgentPoolReturningMachineTest.java` the non-pool node case: a hand-made node named `signing-mac` refuses enrollment with `conflict`. The node is unchanged and its secret is not computed or returned. Test with `JnlpAgentReceiver` not called (US4 scenario 3, FR-024, SC-008)
- [ ] T059 [P] [US4] Add to `test/src/test/java/jenkins/agentpools/AgentPoolReturningMachineTest.java` the online conflict case: a connected agent refuses a different machine with `conflict`, and the same machine (same hostname and source address) is accepted (US4 scenario 4, FR-025, R18) _(Not complete: online-conflict case not written: needs a connected agent in the test harness.)_
- [X] T060 [P] [US4] Add to `test/src/test/java/jenkins/agentpools/AgentPoolReturningMachineTest.java` the token-use cases: a default token reused on every reboot does not consume a use (FR-020, A-6); a single-use token is reused by the same machine but refused for a different machine with `conflict` (A-7); a returning machine is accepted at a full ceiling (FR-019)

### Implementation for User Story 4

- [X] T061 [US4] Implement the identity match in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: a machine is returning when a node with the resolved name exists and has `PoolAgentProperty.poolName` equal to this pool. Same machine means the same name and the same stored `PoolAgentProperty.hostname` (or the same name when no hostname was sent) (R17). Depends on T010, T027
- [X] T062 [US4] Implement the returning path in `core/src/main/java/jenkins/agentpools/EnrollmentService.java` under the pool lock: keep the agent, update labels, executors and `PoolAgentProperty.enrolledAt` and `tokenId`, and return `outcome` `RETURNED`. Returning machines skip the ceiling check (FR-023, FR-019). Depends on T051, T054, T061
- [X] T063 [US4] Implement the name-owned-by-non-pool-node refusal in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: `conflict` with a message that does not name the node, before any secret is read (FR-024, research.md R3). Depends on T061
- [X] T064 [US4] Implement the online-conflict check in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: a connected agent with the resolved name refuses a different machine with `conflict` until it goes offline. Compare `PoolAgentProperty.hostname` and `PoolAgentProperty.sourceAddress` (FR-025, research.md R18). Depends on T061
- [X] T065 [US4] Implement the cross-pool move in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: the token belongs to pool B, the agent belongs to pool A. Move `PoolAgentProperty.poolName` and `tokenId`, consume one use of the new token (A-6), and write `POOL_MOVE_OUT` to pool A's log and `POOL_MOVE_IN` to pool B's log (FR-026). Depends on T062
- [X] T066 [US4] Implement the single-use and default-token re-enrollment rules in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: a token use is consumed only on first enrollment or cross-pool move (A-6, FR-020); a single-use token may be reused only by the same machine (A-7). Depends on T028, T061
- [X] T067 [US4] Implement name normalisation collision in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`: two hostnames that normalise to the same name resolve to the same agent (spec edge case). Depends on T027, T061

**Checkpoint**: US4 works alone. Rebuilt machines return as the same agent, and name and move rules are enforced.

---

## Phase 7: User Story 5 - Admission check before a machine joins (Priority: P2)

**Goal**: A pool can consult an external admission hook before admitting a machine. Deny refuses with the reason, allow applies returned labels, and an unreachable hook follows the pool setting. Maintainers can test the hook from Settings.

**Independent Test**: Point a pool at a test hook that allows only `allowed-01` and returns `rack-b4`. Enroll `allowed-01` (accepted with `rack-b4`) and `other-02` (refused with the reason). The Test hook button shows status, headers and body (spec US5 Independent Test).

### Tests for User Story 5 ⚠️

- [X] T068 [P] [US5] Write `core/src/test/java/jenkins/agentpools/AdmissionHookClientTest.java` covering: the shared secret header is withheld on a redirect to another host, scheme or port; 301, 302 and 303 become GET without body, 307 and 308 keep the body; more than 3 hops counts as unreachable; a redirect loop counts as unreachable (contracts/admission-hook.md, FR-035, A-11)
- [X] T069 [P] [US5] Write `test/src/test/java/jenkins/agentpools/AgentPoolHookTest.java` (JenkinsRule) covering US5 scenarios 1 to 5: allow with labels; deny with reason (403 `forbidden`, activity `REFUSED`); unreachable with the default setting (503 `service_unavailable`); unreachable with "allow" (admitted, no hook labels); Test hook shows status, headers (without `Set-Cookie`) and body, and creates no agent and consumes no use (FR-037)
- [X] T070 [P] [US5] Add to `test/src/test/java/jenkins/agentpools/AgentPoolHookTest.java` the no-secret check: the hook request contains no token value, token id, connection secret or agent secret (FR-033, A-10), and the shared secret is not shown again after save (FR-032)

### Implementation for User Story 5

- [X] T071 [US5] Implement `core/src/main/java/jenkins/agentpools/AdmissionDecision.java` with `allow`, `reason` (max 500, truncated), `labels` (validated per R13 before use) and `source` (`HOOK`, `NO_HOOK`, `UNREACHABLE_ALLOWED`) per `data-model.md` `AdmissionDecision.*`
- [X] T072 [US5] Add the hook settings to `core/src/main/java/jenkins/agentpools/AgentPool.java`: `AdmissionHook.url` (HTTP or HTTPS, required when present), `AdmissionHook.sharedSecret` (`hudson.util.Secret`, write-only, blank on save keeps the stored value), and `AdmissionHook.refuseWhenUnreachable` (default `true`). Field rules per `data-model.md` AdmissionHook (FR-032, FR-036, A-12)
- [X] T073 [US5] Implement `core/src/main/java/jenkins/agentpools/AdmissionHookClient.java` (research.md R7): `HttpURLConnection` with `ProxyConfiguration.createProxy(host)` (FR-038), connect and read timeouts of 10 seconds, `setInstanceFollowRedirects(false)` with manual redirects up to 3 hops, and the shared secret header sent only when scheme, host and port equal the configured URL. Decrypt the secret just before sending and never log it (FR-035). Depends on T072
- [X] T074 [US5] Build the hook request body in `core/src/main/java/jenkins/agentpools/AdmissionHookClient.java`: `{"pool", "tokenNote", "request"}` per research.md R12 and contracts/admission-hook.md. Never include the token value, token id, connection secret or agent secret (FR-033, A-10). Depends on T020, T073
- [X] T075 [US5] Map hook results to `AdmissionDecision` in `core/src/main/java/jenkins/agentpools/AdmissionHookClient.java` using the outcome table in contracts/admission-hook.md. Deny gives `forbidden` with the reason. Timeouts, connection errors, non-2xx and unparseable bodies follow `AdmissionHook.refuseWhenUnreachable`. Depends on T071, T073
- [X] T076 [US5] Call the hook from `core/src/main/java/jenkins/agentpools/EnrollmentService.java` outside the pool lock, then take the lock again and re-check token, use count and ceiling before commit (research.md R6, FR-031). Depends on T028, T075
- [X] T077 [US5] Record every hook call in the activity log from `core/src/main/java/jenkins/agentpools/EnrollmentService.java` as `HOOK_CALL` with status code (or error type), latency, and for non-2xx or unparseable answers the first 2 KB of the body in `details.bodyPreview` (FR-045). Depends on T017, T075
- [X] T078 [US5] Implement the Test hook action in `core/src/main/java/jenkins/agentpools/AgentPool.java`: send the sample body in contracts/admission-hook.md, return status, headers (without `Set-Cookie`) and body, and do not create an agent, consume a use or apply labels (FR-037). Depends on T073
- [X] T079 [US5] Create `core/src/main/resources/jenkins/agentpools/AgentPool/settings.jelly` hook fields and the Test hook button for the Settings tab, and add `help-admissionHook.html` and `help-refuseWhenUnreachable.html` (FR-032, FR-036). Depends on T046, T078

**Checkpoint**: US5 works alone. The hook gates enrollment and can be tested without enrolling a machine.

---

## Phase 8: User Story 6 - Ready-to-paste bootstrap snippets (Priority: P2)

**Goal**: The Bootstrap tab shows copy-ready cloud-init, Kubernetes DaemonSet, systemd and Windows service snippets, pre-filled with the root URL, pool name and current default token.

**Independent Test**: Open the Bootstrap tab, copy the cloud-init snippet, and run it on a clean machine. It enrolls and connects with no other edits (spec US6 Independent Test).

### Tests for User Story 6 ⚠️

- [X] T080 [P] [US6] Write `core/src/test/java/jenkins/agentpools/BootstrapSnippetsTest.java` (addition not named in plan.md; covers US6). Test each snippet contains the root URL, pool name and current default token, and none contains the hook secret or another pool's token (FR-014, US6 scenario 1)
- [ ] T081 [P] [US6] Add to `test/src/test/java/jenkins/agentpools/AgentPoolPermissionsTest.java` that the Bootstrap page is refused to read-only users who are not maintainers or administrators, because it contains the token value (contracts/cli-and-data-interface.md Secrets) _(Not complete: Bootstrap read-only refusal case not added to the permissions test.)_

### Implementation for User Story 6

- [X] T082 [US6] Implement `core/src/main/java/jenkins/agentpools/BootstrapSnippets.java` with four templates: cloud-init (`runcmd` that writes the enrollment body, calls `POST /agent-enroll/{pool}` and starts the standard agent), Kubernetes DaemonSet (token in a Secret reference), systemd unit (`ExecStartPre` enrollment, `ExecStart` agent), and Windows service in PowerShell using `Invoke-RestMethod` with the bearer header (FR-014, FR-015, contracts/cli-and-data-interface.md Bootstrap snippets)
- [X] T083 [US6] Pre-fill each snippet in `core/src/main/java/jenkins/agentpools/BootstrapSnippets.java` with the root URL from `Jenkins.getRootUrl`, `AgentPool.name` and the current default token value at render time, so rotation changes the output (US6 scenario 3). Depends on T082
- [X] T084 [US6] Create `core/src/main/resources/jenkins/agentpools/AgentPool/bootstrap.jelly` for maintainers and administrators: one section per snippet, each with a Copy action that copies the full text (US6 scenario 2, FR-014). Depends on T082
- [X] T085 [P] [US6] Add the Bootstrap tab rendering to `core/src/main/java/jenkins/agentpools/AgentPool.java` with a permission check through `PoolAccess.canManage` (contracts/cli-and-data-interface.md, US7 scenario 2 for read-only users). Depends on T016, T084

**Checkpoint**: US6 works alone. Snippets are copy-ready and track token rotation.

---

## Phase 9: User Story 7 - Developers see what a pool offers (Priority: P3)

**Goal**: Users with read access see every pool, its labels, the online count against the ceiling and 24-hour utilisation. Read-only users can view pool tabs but cannot change anything.

**Independent Test**: Create a pool with labels `linux docker node20`, ceiling 30 and 12 agents online. A read-only user sees the labels and `12/30` (spec US7 Independent Test).

### Tests for User Story 7 ⚠️

- [ ] T086 [P] [US7] Add to `test/src/test/java/jenkins/agentpools/AgentPoolPermissionsTest.java` read-only cases: a read user sees the list and all pool tabs except Tokens, cannot change anything, and gets 403 without `Jenkins.READ` (US7 scenarios 1 to 3, FR-048) _(Not complete: read-only UI assertions not written (views are XML-valid but not rendered in tests).)_
- [ ] T087 [P] [US7] Add to `test/src/test/java/jenkins/agentpools/AgentPoolPermissionsTest.java` a case that the Overview shows the `12/30` online count and labels for the Independent Test pool _(Not complete: 12/30 online-count UI assertion not written.)_

### Implementation for User Story 7

- [X] T088 [US7] Create `core/src/main/resources/jenkins/agentpools/AgentPools/index.jelly` listing every pool the caller can read, with labels and online-to-ceiling count (FR-048, US7 scenario 1). Depends on T038, T016
- [X] T089 [US7] Create `core/src/main/resources/jenkins/agentpools/AgentPool/overview.jelly` with labels, online count against ceiling and 24-hour utilisation. Cost estimates are not shown (A-1) (FR-005). Depends on T039
- [X] T090 [P] [US7] Create `core/src/main/resources/jenkins/agentpools/AgentPool/agents.jelly` (read-only for read users) listing each agent's name, status, labels, executors, enrollment time, token note, facts and last build (FR-039). Depends on T039
- [X] T091 [P] [US7] Create `core/src/main/resources/jenkins/agentpools/AgentPool/activity.jelly` (read-only) showing the activity log entries (FR-045). Depends on T039, T017
- [X] T092 [US7] Gate every pool tab in `core/src/main/java/jenkins/agentpools/AgentPool.java` with `PoolAccess`: read for Overview, Agents, Bootstrap and Activity (Bootstrap is further restricted by T085); Tokens and Settings change controls only for maintainers and administrators (FR-048, FR-050). Depends on T016, T039
- [X] T093 [US7] Refuse pool pages and pool data to users without `Jenkins.READ` with 403 in `core/src/main/java/jenkins/agentpools/AgentPools.java` (US7 scenario 3). Depends on T016, T036
- [X] T094 [US7] Compute `onlineAgents` and `agentCeiling` for the list and Overview in `core/src/main/java/jenkins/agentpools/AgentPool.java` from the pool's `PoolAgentProperty` nodes, counting only connected nodes. Depends on T010, T011
- [X] T095 [US7] Hide the disconnect and remove actions in `core/src/main/resources/jenkins/agentpools/AgentPool/agents.jelly` unless `PoolAccess.canManage` is true for the viewer (FR-039, FR-050). Depends on T090, T016
- [X] T096 [US7] Implement the 24-hour utilisation sampler in `core/src/main/java/jenkins/agentpools/AgentPool.java`: once a minute, record busy executors per pool into an in-memory 24-hour window and report the average. Not persisted (decision 2 above). Depends on T094

**Checkpoint**: US7 works alone. Read-only users can see pool state and nothing else.

---

## Phase 10: User Story 8 - Automation and scripts can manage pools (Priority: P3)

**Goal**: Command-line commands and the pool data interface cover the common token and agent actions, with the same permissions as the UI.

**Independent Test**: From a shell, create a single-use token for a pool, read the pool with depth 1, revoke the token, and confirm each action appears in the UI and the activity log (spec US8 Independent Test).

### Tests for User Story 8 ⚠️

- [X] T097 [P] [US8] Write `test/src/test/java/jenkins/agentpools/AgentPoolCliTest.java` (JenkinsRule): create a token with `--uses`, `--ttl` (only `1h`, `24h`, `7d`; `0` refused) and `--note`, printing the value once on stdout and the rest on stderr; a non-maintainer is refused; `revoke-agent-pool-token` by prefix refuses an ambiguous prefix and revokes nothing; revoking an already revoked token is a no-op success (FR-042, US8 scenarios 1 and 2)
- [ ] T098 [P] [US8] Write `test/src/test/java/jenkins/agentpools/AgentPoolDataInterfaceTest.java` (JenkinsRule): `GET /agent-pools/{pool}/api/json?depth=1` and `/api/xml?depth=1` contain agents, tokens, bootstrap and activity; `depth=0` omits them; no response contains a token value, digest, connection secret or hook secret (FR-043, FR-046, SC-008, US8 scenario 3) _(Not complete: data-interface JSON test not written (endpoint routing could not be exercised, see T024).)_

### Implementation for User Story 8

- [X] T099 [P] [US8] Implement `core/src/main/java/jenkins/agentpools/cli/ListAgentPoolsCommand.java` (`list-agent-pools`) with `Jenkins.READ`, output columns per contracts/cli-and-data-interface.md (FR-042)
- [X] T100 [P] [US8] Implement `core/src/main/java/jenkins/agentpools/cli/CreateAgentPoolTokenCommand.java` (`create-agent-pool-token POOL [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`). Defaults: `--uses 1`, `--ttl 24h`. Prints the value once on stdout. Refuses non-maintainers. Calls the same `AgentPool` token method as the UI (contracts/cli-and-data-interface.md, FR-044, FR-050)
- [X] T101 [P] [US8] Implement `core/src/main/java/jenkins/agentpools/cli/RevokeAgentPoolTokenCommand.java` (`revoke-agent-pool-token POOL PREFIX`): refuse and list ids when more than one token matches, revoke none, and treat an already revoked token as success (contracts/cli-and-data-interface.md)
- [X] T102 [P] [US8] Implement `core/src/main/java/jenkins/agentpools/cli/RemoveAgentPoolAgentCommand.java` (`remove-agent-pool-agent POOL NAME`): refuse if NAME is not an agent of POOL without saying whether it exists elsewhere. Requires maintainer or administrator plus `Computer.DELETE` on that agent (R8, FR-052)
- [X] T103 [US8] Implement the data interface in `core/src/main/java/jenkins/agentpools/AgentPool.java` using `hudson.model.Api` and whitelisted `@Exported` view objects: `AgentView`, `TokenView`, `ActivityEntryView`, `HookView`. Depth 0 returns settings and counts; depth 1 adds agents, tokens, bootstrap and activity (research.md R14, FR-043). `TokenView` omits value and digest. `HookView` shows only `hookConfigured` (contracts/cli-and-data-interface.md Depth 1 fields)
- [X] T104 [US8] Add the data-interface permission split in `core/src/main/java/jenkins/agentpools/AgentPool.java`: the `tokens` block is included only for maintainers and administrators (contracts/cli-and-data-interface.md Permissions). Depends on T103, T016
- [X] T105 [US8] Register the list endpoint `GET /agent-pools/api/json` in `core/src/main/java/jenkins/agentpools/AgentPools.java` for pools the caller can read (contracts/cli-and-data-interface.md). Depends on T103

**Checkpoint**: US8 works alone. Scripts can manage tokens and read pool data with the UI's permissions.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, rotation, offline tracking, metrics, feature-switch and concurrency checks, help text, and the quickstart run.

- [X] T106 [P] Implement `core/src/main/java/jenkins/agentpools/AgentPoolOfflineListener.java` as a `ComputerListener`: set `PoolAgentProperty.offlineSince` on `onOffline` and clear it on `onOnline` (research.md R10)
- [X] T107 Implement `core/src/main/java/jenkins/agentpools/AgentPoolRetentionWork.java` as a `PeriodicWork` with a one-minute recurrence. It removes each pool agent offline for longer than `AgentPool.retentionMinutes` and not marked `keep` (FR-040, research.md R10). Depends on T010, T106
- [X] T108 [P] Write `test/src/test/java/jenkins/agentpools/AgentPoolRetentionTest.java` (JenkinsRule) covering retention removal, the `keep` flag that exempts an agent, and that deleting a pool disconnects and removes its agents and revokes its tokens (FR-006, FR-040). Depends on T107
- [X] T109 Implement `core/src/main/java/jenkins/agentpools/AgentPoolRotationWork.java` as a `PeriodicWork` with a one-hour recurrence. It creates a new default token when the current one has one day or less left and logs `DEFAULT_TOKEN_ROTATED`. The old default stays valid until its expiry (FR-010, A-9, research.md R16). Depends on T041
- [X] T110 Implement `core/src/main/java/jenkins/agentpools/AgentPoolMetrics.java` as in-process counters and timers: enrollments per minute, refusals by reason, hook latency, agents per pool, time from enrollment to first build. Expose them in the data interface `metrics` block (FR-047, research.md R11). Wire into `EnrollmentService.java` and `AdmissionHookClient.java`. Depends on T098
- [X] T111 Set `PoolAgentProperty.firstBuildAt` in `core/src/main/java/jenkins/agentpools/AgentPoolMetrics.java` or a `RunListener` in `core/src/main/java/jenkins/agentpools/AgentPoolFirstBuildListener.java` when the first build runs on a pool agent (FR-047). Depends on T110
- [X] T112 [P] Write `test/src/test/java/jenkins/agentpools/AgentPoolFeatureSwitchTest.java` (JenkinsRule) for `jenkins.agentpools.enabled=false`: pool pages, pool data, CLI commands and `POST /agent-enroll/{pool}` return 404, and no pool agents are created (FR-054, SC-008)
- [X] T113 Write `test/src/test/java/jenkins/agentpools/AgentPoolConcurrencyTest.java`: 300 parallel enrollments into one pool finish within 60 seconds (SC-003). The ceiling and each token's `maxUses` are never exceeded, and no two agents share a name (SC-007). Include a slow-hook case showing other enrollments are not delayed (FR-031)
- [X] T114 [P] Add the non-hook latency check in `test/src/test/java/jenkins/agentpools/AgentPoolConcurrencyTest.java`: enrollment without a hook completes in under 500 ms at p95 (SC-004)
- [ ] T115 [P] Complete help text: `core/src/main/resources/jenkins/agentpools/help-*.html` for every remaining pool field (`remoteDirectory`, `description`, `keep`, `note`, `expiry`), and fill the remaining keys in `core/src/main/resources/jenkins/agentpools/Messages.properties` _(Not complete: help-*.html files exist but are not wired into the views; help text is inline, so this is partial.)_
- [X] T116 [P] Run `mvn spotless:apply` over `core` and `test` for the new `jenkins.agentpools` sources and tests (CONTRIBUTING.md, plan.md Testing)
- [X] T117 Run the unit suite `mvn -pl core test -Dtest='jenkins.agentpools.**'` and the integration suite `mvn -pl test -Dtest='jenkins.agentpools.**' test`. Fix any failure before the feature is marked done
- [ ] T118 Run quickstart scenarios 1 to 9 (`specs/001-agent-pools-enrollment/quickstart.md`) on a local controller, and record the results in the PR description. Stop and report any scenario that does not match its Expected line _(Not complete: quickstart run needs a running controller and agent, not performed in this environment.)_
- [X] T119 Confirm SC-008 across the feature: grep the activity log writer, the data interface views and the enrollment responses for any path that can return a token value, digest, connection secret or hook shared secret
- [X] T120 Check the `checklists/requirements.md` items against the implemented behaviour and note any gap in the PR description
- [X] T121 Update the open items in `specs/001-agent-pools-enrollment/research.md` only if an implementation decision changes an R-number decision, and note the change in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 to 10)**: All depend on Foundational. US1 and US2 are P1 and US3 is P1. US4 to US6 are P2. US7 and US8 are P3.
- **Polish (Final Phase)**: Depends on the user stories it touches (retention and rotation on US1 and US2; metrics on US1 and US5).

### User Story Dependencies

- **US1 (P1)**: After Foundational. Needs a default token from US2 (T041) for end-to-end runs, but the core path can be tested with a token created directly in test setup.
- **US2 (P1)**: After Foundational. Independent of US1 for tokens and pool admin.
- **US3 (P1)**: After US1 (uses `EnrollmentService` and node creation from T029).
- **US4 (P2)**: After US1 and US3 (extends the enrollment algorithm).
- **US5 (P2)**: After US1 (hook call sits in the enrollment algorithm, T076). Independent of US4.
- **US6 (P2)**: After US2 (needs the default token and the tab shell).
- **US7 (P3)**: After US2 (tab shell and `PoolAccess`).
- **US8 (P3)**: After US2 (token methods) and US1 (enrollment shared by CLI tests).

### Within Each User Story

- Tests are written first and fail until the implementation is in place.
- Models before services, services before endpoints, endpoints before views.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup: T003 can run alongside T001 and T002.
- Foundational: T005, T006, T008, T010, T015, T016, T017, T019, T020, T021 touch different files and can run in parallel. T007, T009 and T018 run after their subjects.
- Within a story: test tasks marked [P] that name the same test class (for example `AgentPoolEnrollmentTest.java`) should be done by one author in one pass, since they edit one file.
- Across stories: once Phase 2 and US2 are done, US6, US7 and US8 can proceed in parallel. US5 can run beside US4.

---

## Parallel Example: User Story 8

```bash
# Launch the CLI commands together (separate files):
Task: "Implement ListAgentPoolsCommand in core/src/main/java/jenkins/agentpools/cli/ListAgentPoolsCommand.java"
Task: "Implement CreateAgentPoolTokenCommand in core/src/main/java/jenkins/agentpools/cli/CreateAgentPoolTokenCommand.java"
Task: "Implement RevokeAgentPoolTokenCommand in core/src/main/java/jenkins/agentpools/cli/RevokeAgentPoolTokenCommand.java"
Task: "Implement RemoveAgentPoolAgentCommand in core/src/main/java/jenkins/agentpools/cli/RemoveAgentPoolAgentCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: a machine with a valid token enrolls, gets a secret and connects
5. Add US2 next so maintainers can create the tokens that US1 needs in practice

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → enrollment works (MVP)
3. US2 + US3 → maintainers own pools; labels route jobs (P1 complete)
4. US4 + US5 + US6 → returning machines, hook, snippets (P2 complete)
5. US7 + US8 → read-only views, CLI and data interface (P3 complete)
6. Polish → retention, rotation, metrics, concurrency and quickstart

### Notes

- Each task names one file, or one class plus the test that covers it. Tasks that touch the same file (for example `EnrollmentService.java`, `AgentPool.java`) must run in sequence.
- Stop at each checkpoint and run that story's tests before starting the next.

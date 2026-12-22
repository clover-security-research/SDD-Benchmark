---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-self-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not demand TDD explicitly, but plan.md (Technical Context "Testing", Project Structure, Constitution Check gate "Tests: unit tests plus `JenkinsRule` integration tests for every user story and success criterion") and research R-21 name a test class per user story. *Decision* (nobody available to confirm): test tasks are generated for every story and written before the implementation tasks of that story.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Jenkins core Maven multi-module repository (plan.md "Structure Decision"):

- Main code: `core/src/main/java/jenkins/agentpools/` (CLI in `.../agentpools/cli/`)
- Views, help, messages, adjunct JS: `core/src/main/resources/jenkins/agentpools/`
- Unit tests: `core/src/test/java/jenkins/agentpools/`
- Integration tests: `test/src/test/java/jenkins/agentpools/` (JUnit 5, `@WithJenkins`, `jenkins-test-harness`)
- Field constraints are canonical in `data-model.md`; tasks cite them as `data-model.md Entity.field` instead of repeating them.

**Story order decisions** (recorded here, nobody available to confirm):

- US1, US2 and US3 are all P1. They are ordered US1 → US2 → US3 as in spec.md. US1 can be tested on its own because the Foundational phase provides a programmatic `AgentPoolSet.createPool(...)` API (which also creates the default token) that tests use instead of the US2 UI.
- In US1, an enrollment whose resolved name is an existing **pool** agent is refused with 409 `name_in_use`. US5 then replaces this with the returning-agent and pool-move rules. Name collisions with **non-pool** nodes (FR-028) are handled from US1 on, because they are a safety rule and not a convenience.
- In US1 the admission step of `EnrollmentService` only composes labels and executors. US6 plugs the hook call into it.
- Metrics (FR-045), the disabled-feature test (FR-046), the cross-interface permission matrix (SC-004) and the security suite (SC-005) cut across stories and live in the Polish phase.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, message bundle and icon

- [X] T001 Create the package directories `core/src/main/java/jenkins/agentpools/` and `core/src/main/java/jenkins/agentpools/cli/`, the resource directory `core/src/main/resources/jenkins/agentpools/`, and the test directories `core/src/test/java/jenkins/agentpools/`, `test/src/test/java/jenkins/agentpools/` and `test/src/test/java/jenkins/agentpools/cli/`. Add `core/src/main/java/jenkins/agentpools/package-info.java` with the package Javadoc, following the style of `core/src/main/java/jenkins/agents/` (research R-01).
- [X] T002 [P] Create `core/src/main/resources/jenkins/agentpools/Messages.properties` holding the shared user-visible strings: the enrollment error messages from contracts/enrollment-api.md "Error responses" (for example `Invalid enrollment token.` and `Pool ''{0}'' has reached its ceiling of {1} agents.`), the CLI messages from contracts/cli.md (`Allowed lifetimes: 1h, 24h, 7d. Tokens must expire within 7 days.`, `No such agent pool: {0}`, `No token with prefix {0}`, `Prefix {0} is ambiguous ({1} tokens); use the token id`, `{0} is not an agent of pool {1}`), and the display names `Agent Pools`. The Maven localizer generates `jenkins.agentpools.Messages`.
- [X] T003 [P] Add the icon `war/src/main/resources/images/symbols/agent-pools.svg`, styled like the existing symbols in that directory (plan.md: optional; if it is skipped, the code uses `symbol-computer`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persisted model (pools, tokens, membership, activity), the feature flag, the permission helpers and the programmatic pool creation that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Implement `core/src/main/java/jenkins/agentpools/AgentPools.java`. It holds `ENABLED = SystemProperties.getBoolean("jenkins.agentpools.enabled", true)`, the static helpers `isEnabled()` and `agentPoolsDir()` (`$JENKINS_HOME/agent-pools/`), and the shared `ReentrantLock enrollmentLock` accessor used by `EnrollmentService` and pool deletion (research R-10, R-17, R-19).
- [X] T005 [P] Implement `core/src/main/java/jenkins/agentpools/AgentPoolsExtensionFilter.java` (`jenkins.ExtensionFilter`). When `AgentPools.isEnabled()` is false, it rejects every extension in package `jenkins.agentpools` and its sub-packages, except the `PoolAgent` `NodeDescriptor` (research R-19, FR-046).
- [X] T006 [P] Implement `core/src/main/java/jenkins/agentpools/AgentPoolsConfiguration.java` (`@Extension @Symbol("agentPools") GlobalConfiguration`, with `@DataBoundSetter`s for JCasC). It has `data-model.md AgentPoolsConfiguration.reservedLabels` and `data-model.md AgentPoolsConfiguration.allowedHookDestinations` with their validation and normalisation, `checkPermission(Jenkins.ADMINISTER)` on change (FR-008), and the derived `protectedLabels()`, all as data-model.md §1 defines them.
- [X] T007 [P] Implement `core/src/main/java/jenkins/agentpools/MaintainerEntry.java` with `data-model.md MaintainerEntry.type` and `data-model.md MaintainerEntry.id`. Include `matches(Authentication)`, which uses the security realm's `getUserIdStrategy()` and `getGroupIdStrategy()` (research R-08).
- [X] T008 [P] Implement the settings bean `core/src/main/java/jenkins/agentpools/AdmissionHook.java` (`@DataBoundConstructor`, XStream-persisted inside the pool). It has `data-model.md AdmissionHook.url` (scheme check only here; the destination check comes in T073), `data-model.md AdmissionHook.secret` (as `hudson.util.Secret`, never exported or rendered), `data-model.md AdmissionHook.onUnreachable` (enum `REFUSE`/`ALLOW`) and `data-model.md AdmissionHook.savedByAdministrator`.
- [X] T009 [P] Implement `core/src/main/java/jenkins/agentpools/EnrollmentToken.java` with `data-model.md EnrollmentToken.id`, `.prefix`, `.hash`, `.encryptedValue`, `.note`, `.creator`, `.createdAt`, `.expiresAt`, `.maxUses`, `.uses`, `.revokedAt`, `.revokedBy`, `.isDefault` and the transient `.pendingUses`. Add `state(now, ceiling)`, which returns `ACTIVE`/`USED_UP`/`REVOKED`/`EXPIRED` following the data-model.md §4 token state machine, and an `@ExportedBean` view that exports `{id, prefix, note, creator, createdAt, expiresAt, maxUses, uses, state, isDefault}` and never the hash or value (contracts/web-ui-and-rest.md visibility table).
- [X] T010 Implement `core/src/main/java/jenkins/agentpools/TokenStore.java`, which persists `agent-pools/<pool>/tokens.xml` through `XmlFile`/`AtomicFileWriter` (depends on T009). It has: `create(note, ttl, maxUses, creator)`, which generates a 32-byte `SecureRandom` value encoded as base64url without padding, stores only the SHA-256 hex and the 6-character prefix, accepts only the lifetimes allowed by `data-model.md EnrollmentToken.expiresAt` and the `data-model.md EnrollmentToken.maxUses` bounds, and returns the clear value exactly once; `createDefault(ceiling)`, which also stores `encryptedValue`; `defaultTokenId`; `verify(presented)`, a constant-time `MessageDigest.isEqual` over **all** tokens of the pool with no early exit, returning the matched token or empty (FR-015, research R-09); `reserveUse`/`releaseUse`/`commitUse` on `pendingUses`/`uses` (research R-10); `revoke(id, user)`; and `findByPrefix(prefix)`, which also accepts a full id.
- [X] T011 [P] Implement `core/src/main/java/jenkins/agentpools/MemberRegistry.java`, which persists `agent-pools/<pool>/members.xml` holding `data-model.md MemberRegistry.agentNames` (thread-safe add/remove/contains with atomic save). It is authoritative for membership (research R-04).
- [X] T012 [P] Implement `core/src/main/java/jenkins/agentpools/ActivityEntry.java` and `core/src/main/java/jenkins/agentpools/ActivityLog.java`. The entry has `data-model.md ActivityEntry.timestamp`, `.type` (the enum of all types in data-model.md §8), `.actor`, `.agent`, `.tokenNote`, `.tokenCreator`, `.sourceAddress`, `.reason`, `.details` and `.hookResponseBody`. Export `hookResponseBody` through a getter that returns `null` unless the owning pool's `hasMaintainerAccess()` is true (research R-23). The log keeps the newest 5,000 entries in an `ArrayDeque`, appends JSON Lines to `agent-pools/<pool>/activity.log` with a flush per entry, compacts the file to the newest 5,000 when it passes 10,000 lines, reloads on start, and rate-limits `REFUSED/throttled` to one entry per source per minute (data-model.md §8, FR-044).
- [X] T013 [P] Implement `core/src/main/java/jenkins/agentpools/PoolMembership.java` with `data-model.md PoolMembership.pool`, `.tokenId`, `.tokenNote`, `.enrolledAt`, `.firstEnrolledAt`, `.facts`, `.machineLabels`, `.hookLabels`, `.os`, `.arch`, `.javaVersion`, `.hostname`, `.keep`, `.firstBuildRecorded` and the transient `.offlineSince`. It is XStream-persisted with the node, and all strings are plain text.
- [X] T014 Implement `core/src/main/java/jenkins/agentpools/AgentPoolRetentionStrategy.java` (`RetentionStrategy<SlaveComputer>`). It is a skeleton that never removes anything (`check` returns 1); US8 (T086) adds the real removal logic. It is needed now because `PoolAgent` uses it.
- [X] T015 Implement `core/src/main/java/jenkins/agentpools/PoolAgent.java` (`final class PoolAgent extends hudson.model.Slave`, depends on T013 and T014). Its constructor takes the membership and sets the inherited settings exactly as data-model.md §5 specifies: `data-model.md PoolAgent.launcher` (`JNLPLauncher`, WebSocket, work dir), `PoolAgent.mode` (`EXCLUSIVE`, FR-003), `PoolAgent.numExecutors`, `PoolAgent.labelString`, `PoolAgent.remoteFS`, `PoolAgent.retentionStrategy` and `PoolAgent.nodeDescription`. Add `getMembership()`. Add a nested `@Extension DescriptorImpl extends SlaveDescriptor` with `isInstantiable() == false`. Add `readResolve` that logs a warning when no pool registry lists the node (research R-03, R-04).
- [X] T016 Implement `core/src/main/java/jenkins/agentpools/AgentPool.java` (`AbstractModelObject`, `Saveable`, `AccessControlled`, `ModelObjectWithChildren`, `StaplerProxy`, `@ExportedBean`; depends on T006–T013). It persists `agent-pools/<name>/config.xml` with `data-model.md AgentPool.name`, `.description`, `.labels`, `.executorsPerAgent`, `.maxExecutorsPerMachine`, `.remoteRoot`, `.ceiling`, `.retentionMinutes`, `.hook`, `.acceptsAgentsFrom`, `.maintainers` and `.permittedProtectedLabels`, each with its validation and with the edit rights in the data-model.md §2 "Who may edit" column, exposed through `doCheck*` `FormValidation` methods. It owns the transient `TokenStore`, `MemberRegistry`, `ActivityLog` and `volatile boolean deleted`. Implement `hasMaintainerAccess()` and `checkMaintainerAccess()` (ADMINISTER, or a matching `MaintainerEntry`; throws `AccessDeniedException3`), and an `getACL()` that grants a private, unregistered maintain permission (research R-08). Add `isAgentOfPool(Node)`, which returns true only for `instanceof PoolAgent` && the registry contains the name && `membership.pool` equals this pool (research R-04). Add `getAgents()` and `effectiveRemoteRoot(os)`, which applies the OS default of `data-model.md AgentPool.remoteRoot` (research R-22). Export the basic fields `name`, `description`, `labels`, `executorsPerAgent`, `maxExecutorsPerMachine`, `ceiling`, `retentionMinutes`, `online`, `agentCount`, `hookConfigured` and `hookSecretSet`.
- [X] T017 Implement `core/src/main/java/jenkins/agentpools/AgentPoolSet.java` (`RootAction`, `StaplerProxy`, `ModelObjectWithChildren`, `@ExportedBean`, modelled on `core/src/main/java/jenkins/agents/CloudSet.java`; depends on T016). It is mounted at `/manage/agent-pools/`, has `getDynamic(poolName)` and `getPools()` (exported as `pools`), and requires `Jenkins.READ` in `getTarget()`. Add an `@Initializer(after = SYSTEM_CONFIG_LOADED, before = JOB_LOADED)` that loads every `agent-pools/<pool>/` directory and logs orphaned registry entries (research R-17). Add a programmatic `createPool(AgentPool template)`, which checks ADMINISTER, checks `data-model.md AgentPool.name` uniqueness, saves the pool and creates the default token through `TokenStore.createDefault`. Tests use it before US2 exists.
- [X] T018 [P] Implement `core/src/main/java/jenkins/agentpools/EnrollmentException.java`, which carries an HTTP status, an error code (`bad_request`, `unauthorized`, `forbidden`, `pool_full`, `token_used_up`, `name_in_use`, `pool_move_not_permitted`, `throttled`, `hook_unavailable`), a message and an optional `Retry-After` (contracts/enrollment-api.md "Error responses").
- [X] T019 [P] Write unit test `core/src/test/java/jenkins/agentpools/TokenStoreTest.java`. Cover a 43-character base64url value, that only the hash and prefix are persisted for non-default tokens (read back the XML), that the default token value is recoverable, the lifetimes allowed and rejected (`0`, `30d`, `never`), the `maxUses` bounds, verify-by-hash, every state transition (revoked/expired → no match, `USED_UP` state), and that `pendingUses` reservations are never over-committed.
- [X] T020 [P] Write unit test `core/src/test/java/jenkins/agentpools/ActivityLogTest.java`. Cover that the newest 5,000 entries are kept, compaction at 10,000 lines, reload from `activity.log`, the throttled-entry rate limit, and that `hookResponseBody` is hidden from non-maintainers.
- [X] T021 Create the integration test helper `test/src/test/java/jenkins/agentpools/AgentPoolTestSupport.java` (depends on T017). It provides `createPool(j, name, labels, ceiling, maintainers...)` through `AgentPoolSet.createPool`, `createToken(pool, uses, ttl)`, `enroll(j, pool, token, jsonBody)` (a `java.net.http` POST to `agent-pools-enroll/<pool>` that returns the status and the parsed JSON), and `MockAuthorizationStrategy`/`DummySecurityRealm` setup with users `admin`, `lead` (a group member) and `reader`.

**Checkpoint**: Foundation ready. Pools and tokens can be created programmatically and persist; user story work can now begin.

---

## Phase 3: User Story 1 - A machine enrolls itself with a token and starts building (Priority: P1) 🎯 MVP

**Goal**: A machine POSTs a token and a self-description to `/agent-pools-enroll/{pool}`, receives its name, secret and connection details, connects over WebSocket as an ordinary inbound agent, and runs builds whose label expression matches it. Limits hold under concurrency.

**Independent Test**: In a `JenkinsRule` with one pool (created through `AgentPoolTestSupport`) and a token, enroll over HTTP and connect with `InboundAgentExtension` (WebSocket). A Freestyle job restricted to `gpu && cuda12` runs on the new agent, and a job with no label never does. Bad, used-up and over-ceiling enrollments get the documented errors.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T022 [P] [US1] Write unit test `core/src/test/java/jenkins/agentpools/EnrollmentRequestTest.java` covering every 400 rule of contracts/enrollment-api.md "Request body": invalid JSON, a body > 64 KB, > 50 labels or facts, invalid atoms or fact keys, values > 256 characters, labels given as an array or as a space-separated string, non-numeric executors or executors outside 1…max, and unknown fields ignored.
- [X] T023 [P] [US1] Write unit test `core/src/test/java/jenkins/agentpools/NameResolverTest.java` for the fallback order name → hostname → `<pool>-<8 hex>`, invalid characters → `-`, stripping a leading `.`, truncation to 64 characters, falling through when the result is empty, and the built-in names `""`/`built-in`/`master` (research R-15).
- [X] T024 [P] [US1] Write unit test `core/src/test/java/jenkins/agentpools/LabelComposerTest.java` for the union pool ∪ machine ∪ hook ∪ {os, arch}, lower-cased os/arch atoms, dropping protected labels (reserved ones and those carried by non-pool nodes) with a report of the dropped set, and the `permittedProtectedLabels` exception (research R-14).
- [X] T025 [P] [US1] Write unit test `core/src/test/java/jenkins/agentpools/EnrollmentThrottleTest.java` for the sliding 60-second window, more than 20 failures → throttled, `Retry-After` seconds, sources kept independent, and the 10,000-source LRU bound (research R-16).
- [X] T026 [P] [US1] Write integration test `test/src/test/java/jenkins/agentpools/EnrollAndBuildTest.java` for US1 acceptance scenarios 1–5. Check that the 200 body fields match contracts/enrollment-api.md "Success response", that the node has labels `amd64 cuda12 docker gpu linux`, and that it connects through `InboundAgentExtension` with WebSocket. A Freestyle job on `gpu && cuda12` runs there and an unlabeled job never does. Expired, revoked, unknown and wrong-pool tokens, and an unknown pool, all give an identical 401 body. Also check 409 `pool_full`, 409 `token_used_up`, 429 after 21 bad tokens, 405 for GET, that no crumb or user is needed, that `Cache-Control: no-store` is set, that failures leave token `uses` unchanged, and that a collision with a manually created `mac-sign-01` yields a generated name plus `NAME_COLLISION` (FR-028).
- [X] T027 [P] [US1] Write integration test `test/src/test/java/jenkins/agentpools/AgentPoolConcurrencyTest.java` (SC-002, SC-003; US1 scenario 6). Start 300 enrollments behind a `CountDownLatch` gate against ceiling 300 and a 300-use token, and check that all succeed within 60 s. With ceiling 250, exactly 250 succeed and 50 get `pool_full`. A 1,000-request run must report `violations=0` for both the ceiling and `maxUses`, and must record the p95 latency.

### Implementation for User Story 1

- [X] T028 [P] [US1] Implement `core/src/main/java/jenkins/agentpools/EnrollmentRequest.java`, which parses a bounded `InputStream` (it stops reading after 64 KB) with `net.sf.json` and validates the fields `name`, `hostname`, `os`, `arch`, `javaVersion`, `labels`, `executors` and `facts` as data-model.md §9 "EnrollmentRequest validation" and contracts/enrollment-api.md "Request body" define them. Fact keys and values follow `data-model.md PoolMembership.facts`. The executors upper bound is the pool's `data-model.md AgentPool.maxExecutorsPerMachine` (FR-031). Any violation throws `EnrollmentException` 400.
- [X] T029 [P] [US1] Implement `core/src/main/java/jenkins/agentpools/NameResolver.java` (research R-15, FR-026). It normalises names, falls back through the sources, generates `<pool>-<8 lowercase hex>` with `SecureRandom`, and makes the final check with `Jenkins.checkGoodName`.
- [X] T030 [P] [US1] Implement `core/src/main/java/jenkins/agentpools/LabelComposer.java` (research R-14, FR-030). It returns the composed atoms plus the dropped atoms, using `AgentPoolsConfiguration.protectedLabels()` (`data-model.md AgentPoolsConfiguration.reservedLabels`) minus `data-model.md AgentPool.permittedProtectedLabels`. It also has a `validatePoolLabels` helper that reports protected atoms, which the settings form uses (US2).
- [X] T031 [P] [US1] Implement `core/src/main/java/jenkins/agentpools/EnrollmentThrottle.java` (research R-16, FR-032). It keeps a per-remote-address sliding window of authentication failures, with the threshold read from the system property `jenkins.agentpools.EnrollmentThrottle.maxFailuresPerMinute` (default 20). It has `check(addr)`, which throws 429 with `Retry-After`, and `recordFailure(addr)`.
- [X] T032 [P] [US1] Implement `core/src/main/java/jenkins/agentpools/IssuedNamesLedger.java`, which persists `agent-pools/issued-names.xml` as a map from name to `IssuedName{pool, firstIssuedAt, lastIssuedAt}` (data-model.md §7 `IssuedNamesLedger`). It has `record(name, pool)`, which is called at commit, plus `contains`, `entries` and `dismiss`.
- [X] T033 [US1] Implement `core/src/main/java/jenkins/agentpools/EnrollmentService.java` (singleton; depends on T010–T017 and T028–T032), with three phases (research R-10, FR-021–FR-025, FR-028, FR-031). **Reserve**, under `AgentPools.enrollmentLock`: compute the token state (`USED_UP` → 409); resolve the name; classify the existing node. A non-pool node or a forged `PoolAgent` gets a generated name plus `NAME_COLLISION`. Any pool agent, or a name already in `pendingByName`, gets 409 `name_in_use`; US5 refines this. Check the ceiling as `members + pendingNew < data-model.md AgentPool.ceiling` and the token as `uses + pendingUses <` the effective `data-model.md EnrollmentToken.maxUses`. Register a `Reservation` (data-model.md §9 `Reservation.kind`). **Admit**, without the lock: compose labels (T030), log `LABELS_DROPPED`, and resolve executors (the requested number, or `data-model.md AgentPool.executorsPerAgent`). Leave an `admit` hook point that does nothing when the pool has no hook. **Commit**, under the lock: re-check that the pool is not `deleted` and that the token is still `ACTIVE` (otherwise 401); create the `PoolAgent` with `PoolMembership` fields set from the request; `Nodes.addNode`; registry add; `TokenStore.commitUse`; record in `IssuedNamesLedger`; write an `ENROLLED` Activity entry with the facts and source; persist `tokens.xml` and `members.xml` before releasing the lock. Release the reservation in `finally`. Every refusal after token verification writes `REFUSED` with the reason.
- [X] T034 [US1] Implement `core/src/main/java/jenkins/agentpools/AgentPoolEnrollmentAction.java` (`@Extension UnprotectedRootAction`, URL `agent-pools-enroll`, modelled on `jenkins.security.csp.impl.ReportingAction`), with a nested `@Extension CrumbExclusion` for the prefix `/agent-pools-enroll/` only (research R-06). `doDynamic` accepts only POST (else 405). It follows the processing order of contracts/enrollment-api.md "Processing order (normative)": throttle → parse → `Bearer` token verification against the addressed pool (an unknown pool or a bad token gives 401 and `recordFailure`) → `EnrollmentService` under `ACL.as2(ACL.SYSTEM2)`. It writes the success JSON (`name`, `secret = JnlpAgentReceiver.SLAVE_SECRET.mac(name)`, `url` from `getRootUrl()` with the `root_url_not_configured` warning fallback, `webSocket`, `workDir`, `pool`, `labels`, `executors`, `returning`, `agentJarUrl`) or the error JSON `{error, message}`, always with `Cache-Control: no-store`.
- [X] T035 [US1] Add the enrollment-specific keys used by T033/T034 (refusal reasons, Activity descriptions for `ENROLLED`, `REFUSED`, `NAME_COLLISION` and `LABELS_DROPPED`) to `core/src/main/resources/jenkins/agentpools/Messages.properties`.

**Checkpoint**: User Story 1 is fully functional. Machines can enroll into a programmatically created pool, connect and build.

---

## Phase 4: User Story 2 - Administrator creates a pool and delegates it to a team (Priority: P1)

**Goal**: Administrators create, edit and delete pools in the UI and set instance-wide settings. Maintainers who are not administrators edit day-to-day settings, while the admin-only fields stay read-only to them.

**Independent Test**: As `admin`, create `arcadia-linux` with ceiling 30 and maintainer group `arcadia-build-leads`. As a group member with Overall/Read only, editing labels succeeds, but changing the ceiling or maintainers or deleting the pool is denied. As a non-maintainer, all settings actions are denied. Deleting the pool removes its agents and invalidates its tokens.

### Tests for User Story 2 ⚠️

- [X] T036 [P] [US2] Write integration test `test/src/test/java/jenkins/agentpools/AgentPoolAdminTest.java` for US2 scenarios 1–4. Cover: create through `/manage/agent-pools/createPool` (HtmlUnit form) leading to a list entry, a default token and no agents; a maintainer's Settings showing ceiling and maintainers read-only, with a forged POST of those fields giving 403; a non-maintainer getting 403 on `configSubmit`, `doDelete` and `createToken`; a protected label rejected on save (FR-030); a pool label change applied immediately to existing members (FR-006); delete disconnecting and removing agents, making the old token give 401 and removing `agent-pools/<pool>/` (FR-005); a missing crumb on `configSubmit` giving 403 (FR-011); and the links from Manage Jenkins, the Nodes page and the dashboard (FR-001).

### Implementation for User Story 2

- [X] T037 [P] [US2] Implement `core/src/main/java/jenkins/agentpools/AgentPoolsLink.java` (`@Extension ManagementLink`, category `CONFIGURATION`, required permission `Jenkins.READ`, URL `agent-pools`, icon `symbol-agent-pools` or `symbol-computer`), which delegates to `AgentPoolSet` (research R-07).
- [X] T038 [P] [US2] Implement `core/src/main/java/jenkins/agentpools/AgentPoolsSidePanelAction.java` (`@Extension RootAction`), shown in the dashboard side panel to Overall/Read users and linking to `manage/agent-pools/` (FR-001).
- [X] T039 [P] [US2] Add an "Agent Pools" app-bar button, next to *New Node*, to `core/src/main/resources/hudson/model/ComputerSet/index.jelly`. It is rendered only when `jenkins.agentpools.AgentPools.isEnabled()` and the user has Overall/Read (FR-001).
- [X] T040 [US2] Create `core/src/main/resources/jenkins/agentpools/AgentPoolSet/index.jelly`, `sidepanel.jelly` and `index.properties`. The list table shows name, description (escaped), labels and `online/ceiling`. A *New pool* button and a *Settings* link appear for administrators only (contracts/web-ui-and-rest.md "Pages").
- [X] T041 [US2] Create the creation form `core/src/main/resources/jenkins/agentpools/AgentPoolSet/new.jelly` (+ `new.properties`) with every FR-002 field. Add `AgentPoolSet.doCreatePool` (`@POST`, ADMINISTER) to `core/src/main/java/jenkins/agentpools/AgentPoolSet.java`. It binds the form to a new `AgentPool`, validates `data-model.md AgentPool.name`, `.ceiling`, `.executorsPerAgent`, `.maxExecutorsPerMachine`, `.retentionMinutes`, `.remoteRoot`, `.acceptsAgentsFrom` and `.maintainers` (`MaintainerEntry.type`/`.id`), calls `createPool`, and redirects to the pool.
- [X] T042 [US2] Create `core/src/main/resources/jenkins/agentpools/AgentPoolsConfiguration/config.jelly` with `help-reservedLabels.html` and `help-allowedHookDestinations.html`. The help covers the pattern syntax and the DNS-rebinding note from research R-11. Expose the form at `/manage/agent-pools/configure` with a `configSubmit` (`@POST`, ADMINISTER) on `AgentPoolSet` that saves `AgentPoolsConfiguration` (FR-008).
- [X] T043 [US2] Create the tab bar `core/src/main/resources/jenkins/agentpools/AgentPool/tabs.jelly`, using `l:tabBar`/`l:tab` for Overview, Agents, Tokens (shown when `hasMaintainerAccess()`), Bootstrap, Activity and Settings, and the Overview page `AgentPool/index.jelly` (+ `.properties`) with description, labels and `online/ceiling`. The utilization chart is added in US7 (FR-004).
- [X] T044 [US2] Create the Settings tab `core/src/main/resources/jenkins/agentpools/AgentPool/configure.jelly` (+ `configure.properties`) and the `help-*.html` files for every field. The admin-only fields `data-model.md AgentPool.ceiling`, `.maintainers`, `.acceptsAgentsFrom` and `.permittedProtectedLabels` are rendered read-only for non-administrators. The hook section is rendered too (URL, secret shown only as "set/not set" with a replace field, unreachable behaviour), and its server-side rules arrive in US6. A *Delete pool* button appears for administrators only.
- [X] T045 [US2] Implement `AgentPool.doConfigSubmit` (`@POST`) in `core/src/main/java/jenkins/agentpools/AgentPool.java`. It calls `checkMaintainerAccess()`. A changed admin-only field (`data-model.md AgentPool.ceiling`, `.maintainers`, `.acceptsAgentsFrom`, `.permittedProtectedLabels`) without ADMINISTER gives 403. It validates `data-model.md AgentPool.labels` through `LabelComposer.validatePoolLabels`, with protected atoms → `FormValidation.error` (FR-030), and validates `.executorsPerAgent`, `.maxExecutorsPerMachine`, `.retentionMinutes` and `.remoteRoot`. It saves and writes `SETTINGS_CHANGED` Activity. When labels change, it recomposes and calls `setLabelString` + `Nodes.updateNode` on every member, then `Jenkins.trimLabels()`, so the change takes effect immediately (FR-006, research R-14).
- [X] T046 [US2] Implement `AgentPool.doDelete` (`@POST`, ADMINISTER) in `core/src/main/java/jenkins/agentpools/AgentPool.java` and `AgentPoolSet.removePool`. Under `enrollmentLock` it sets `deleted = true` and revokes all tokens. It then disconnects each member and calls `Nodes.removeNode`, moves away and deletes `agent-pools/<pool>/`, removes the pool from the set and redirects to the list (FR-005, data-model.md §2 "Delete").
- [X] T047 [US2] Add the US2 UI strings (page titles, field labels, validation messages, "read-only: requires Overall/Administer") to `core/src/main/resources/jenkins/agentpools/Messages.properties` and the matching view `.properties` files.

**Checkpoint**: User Stories 1 and 2 work independently. Administrators manage pools through the UI.

---

## Phase 5: User Story 3 - Maintainer manages enrollment tokens (Priority: P1)

**Goal**: Maintainers create purpose-specific tokens (UI and CLI) that are shown once, see token metadata, and revoke tokens, optionally removing the agents enrolled with them. The default token rotates automatically.

**Independent Test**: From the Tokens tab, create a single-use 1-hour token and enroll one machine with it. A second use gets 409. Revoking another token makes it give 401 immediately. `create-enrollment-token --ttl 0` exits with code 3 and the allowed-lifetimes message. A default token expiring in under 24 h is rotated by `DefaultTokenRotation`, and the old one keeps working.

### Tests for User Story 3 ⚠️

- [X] T048 [P] [US3] Write integration test `test/src/test/java/jenkins/agentpools/EnrollmentTokenTest.java` for US3 scenarios 1, 2 and 4. Cover: the full value shown once on `tokenCreated`, with afterwards only prefix, note, creator, times and uses (FR-014); revoke giving immediate 401 while the 3 enrolled agents stay connected; *Revoke & remove agents* removing exactly those 3 agents of this pool; the Tokens tab giving 403 for a non-maintainer; rotation through `DefaultTokenRotation` with the clock advanced (new default; old default still valid but `encryptedValue == null`; `TOKEN_ROTATED` Activity); and the purge of tokens expired for more than 7 days.
- [X] T049 [P] [US3] Write CLI test `test/src/test/java/jenkins/agentpools/cli/CreateEnrollmentTokenCommandTest.java` using `CLICommandInvoker`. Cover: stdout holds only the value, stderr holds `Token <prefix> (expires …) created.`; the defaults `--uses 1` and `--ttl 24h`; `1d` as an alias; `--ttl 0`, `never` or `30d` → exit 3 with the allowed-lifetimes message; `--uses` above the ceiling → exit 3; an unknown pool → exit 3 `No such agent pool`; a non-maintainer → exit 6 (contracts/cli.md).
- [X] T050 [P] [US3] Write CLI test `test/src/test/java/jenkins/agentpools/cli/RevokeEnrollmentTokenCommandTest.java`. Cover revoke by a 6-character prefix and by a full id, no match → exit 3, an ambiguous prefix → exit 3 with the count, `--remove-agents` removing only this pool's agents with that `tokenId`, and a non-maintainer → exit 6.

### Implementation for User Story 3

- [X] T051 [US3] Add token actions to `core/src/main/java/jenkins/agentpools/AgentPool.java`. `doCreateToken` (`@POST`, `checkMaintainerAccess()`) takes the parameters `note` (`data-model.md EnrollmentToken.note`), `ttl` (`data-model.md EnrollmentToken.expiresAt` lifetimes) and `maxUses` (`data-model.md EnrollmentToken.maxUses`), renders `tokenCreated.jelly` with `Cache-Control: no-store` and writes `TOKEN_CREATED` Activity. `getToken(id)` returns a Stapler wrapper whose `doRevoke(@QueryParameter boolean removeAgents)` (`@POST`, maintainer) revokes, writes `TOKEN_REVOKED` and, when requested, removes every agent where `isAgentOfPool` holds and `data-model.md PoolMembership.tokenId` matches (FR-017). Add a shared `revokeToken(token, removeAgents, actor)` used by the UI and the CLI. Export `tokens` (visibility 2) as `null` unless `hasMaintainerAccess()` (FR-043).
- [X] T052 [US3] Create the Tokens tab `core/src/main/resources/jenkins/agentpools/AgentPool/tokens.jelly` (+ `.properties`). The table shows prefix, note (escaped), creator, created, expires, `uses/maxUses`, state and default flag, with *Revoke* and *Revoke & remove agents* buttons (with confirmation). A *New token* form offers note, an expiry select (1 h / 24 h default / 7 d) and max enrollments. Create `AgentPool/tokenCreated.jelly`, which shows the full value once with `l:copyButton`. Put the confirmation JS in `core/src/main/resources/jenkins/agentpools/confirm.js` (adjunct, no inline script).
- [X] T053 [P] [US3] Implement `core/src/main/java/jenkins/agentpools/cli/CreateEnrollmentTokenCommand.java` (`@Extension CLICommand` `create-enrollment-token POOL [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`) per contracts/cli.md. It checks `checkMaintainerAccess()`, validates against `data-model.md EnrollmentToken.maxUses` and the `EnrollmentToken.expiresAt` lifetimes (with the CLI-only `1d` alias), prints the value on stdout and the summary on stderr, and writes `TOKEN_CREATED`.
- [X] T054 [P] [US3] Implement `core/src/main/java/jenkins/agentpools/cli/RevokeEnrollmentTokenCommand.java` (`revoke-enrollment-token POOL TOKEN_PREFIX [--remove-agents]`) per contracts/cli.md. It uses `TokenStore.findByPrefix` (`data-model.md EnrollmentToken.prefix`/`.id`), handles the ambiguous and no-match errors, and calls the shared `AgentPool.revokeToken`.
- [X] T055 [US3] Implement `core/src/main/java/jenkins/agentpools/DefaultTokenRotation.java` (`@Extension AsyncPeriodicWork`, 1-hour period, 1-minute initial delay; research R-13, FR-016). For each pool whose default token expires within 24 h, it creates a new default with `maxUses` equal to the current `data-model.md AgentPool.ceiling`, sets `defaultTokenId`, clears the previous default's `data-model.md EnrollmentToken.encryptedValue` and writes `TOKEN_ROTATED`. It also purges tokens expired or revoked more than 7 days ago from `tokens.xml`.
- [X] T056 [US3] Add the token UI and CLI strings (column headers, state names, confirmation texts, CLI usage and option descriptions) to `core/src/main/resources/jenkins/agentpools/Messages.properties` and `core/src/main/resources/jenkins/agentpools/cli/` view properties as needed.

**Checkpoint**: All P1 stories are complete. This is the minimum shippable feature set.

---

## Phase 6: User Story 4 - Maintainer bootstraps machines from ready-made snippets (Priority: P2)

**Goal**: The Bootstrap tab shows cloud-init, Kubernetes DaemonSet, systemd and Windows service snippets with *Copy* buttons. Each is pre-filled with the root URL, the pool name and, for maintainers only, the current default token.

**Independent Test**: As a maintainer, the Bootstrap tab shows four snippets that contain the root URL, the pool name and the default token. As an Overall/Read user, they show `<ENROLLMENT_TOKEN>`. Without a root URL a warning appears. Running the systemd script part in a container enrolls and connects (manual check, quickstart B6).

### Tests for User Story 4 ⚠️

- [X] T057 [P] [US4] Write integration test `test/src/test/java/jenkins/agentpools/BootstrapTabTest.java` for US4 scenarios 1–2. Check that each of the four snippets, for a maintainer, contains `getRootUrl()`, the pool name and the current default token value, and that it changes after rotation. For a reader, the snippets and `api/json?depth=1` `bootstrap` hold `<ENROLLMENT_TOKEN>` and `tokenIncluded=false`. A null root URL shows the notice and the `<JENKINS_URL>` placeholder. A pool name or label containing shell or HTML metacharacters is escaped in the rendered `<pre>`.

### Implementation for User Story 4

- [X] T058 [P] [US4] Implement `core/src/main/java/jenkins/agentpools/BootstrapSnippets.java` (`@ExportedBean`), with `rootUrlConfigured`, `tokenIncluded`, `getToken()` (the decrypted default value when `pool.hasMaintainerAccess()`, else `<ENROLLMENT_TOKEN>`), `getRootUrl()` (or `<JENKINS_URL>`) and `snippets` (map `cloudInit`, `kubernetes`, `systemd`, `windows`, rendered from the Jelly templates). Add `getBootstrap()` (exported, visibility 2) to `core/src/main/java/jenkins/agentpools/AgentPool.java`.
- [X] T059 [P] [US4] Create `core/src/main/resources/jenkins/agentpools/AgentPool/snippets/cloud-init.jelly` and `systemd.jelly`. They POST the enrollment JSON with `curl` (hostname, os and arch from `uname`), download `${rootUrl}jnlpJars/agent.jar`, and run `java -jar agent.jar -url … -name … -secret … -webSocket -workDir …`. The systemd snippet installs an enroll-then-run unit (research R-20, FR-019).
- [X] T060 [P] [US4] Create `core/src/main/resources/jenkins/agentpools/AgentPool/snippets/k8s-daemonset.jelly`. It is a DaemonSet using the `jenkins/inbound-agent` image with an enrollment step in the container entrypoint and the env vars `JENKINS_URL`, `JENKINS_AGENT_NAME`, `JENKINS_SECRET`, `JENKINS_WEB_SOCKET=true` and `JENKINS_AGENT_WORKDIR`, with the token in a Secret (research R-20).
- [X] T061 [P] [US4] Create `core/src/main/resources/jenkins/agentpools/AgentPool/snippets/windows.jelly`. It is a PowerShell script that uses `Invoke-RestMethod` to enroll (os `windows`, so the `C:\jenkins\agent` default from research R-22 applies), downloads `agent.jar` and registers a Windows service that runs it (research R-20).
- [X] T062 [US4] Create the Bootstrap tab `core/src/main/resources/jenkins/agentpools/AgentPool/bootstrap.jelly` (+ `.properties`). It renders each snippet in `<pre>` with `l:copyButton`, uses only escaped Jelly output (no `j:out`), and shows an `l:notice` linking to *Configure System* when the root URL is unset (FR-018, edge case "Behind a reverse proxy").

**Checkpoint**: Fleets can be bootstrapped by copying a snippet.

---

## Phase 7: User Story 5 - Returning and rebuilt machines keep their identity (Priority: P2)

**Goal**: Re-enrollment with the same name reuses the same offline pool agent, keeping its history and refreshing labels and executors. Online agents cannot be displaced. Non-pool nodes are never taken over. Pool moves happen only with administrator opt-in.

**Independent Test**: Enroll `build-17` with `docker node18`, then re-enroll with `docker node20`. There is exactly one node, its history is intact and its labels contain `node20` and not `node18`. Ten re-enrollments still leave one node. Enrolling while it is online gives 409 `name_in_use`. A move from `helix-gpu-staging` to `helix-gpu` succeeds only when the destination is configured to accept agents from the source.

### Tests for User Story 5 ⚠️

- [X] T063 [P] [US5] Write integration test `test/src/test/java/jenkins/agentpools/ReturningAgentTest.java` for US5 scenarios 1–4 and SC-006. Cover: the returning agent keeping its build history and getting refreshed labels and executors, with `returning: true` and one token use but no ceiling use (a pool at its ceiling still accepts it); 10 re-enrollments leaving one node; online → 409 `name_in_use` and the agent untouched; a manual `mac-sign-01` → generated name, `NAME_COLLISION`, `mac-sign-01` config unchanged and its secret never returned; a forged `PoolAgent` (created through `create-node` XML and not in any registry) treated as a non-pool node; a permitted move → `AGENT_MOVED_OUT` in the source and `AGENT_MOVED_IN` in the destination, with the registries updated; a non-permitted move → 409 `pool_move_not_permitted` with `REFUSED` in both pools; two concurrent enrollments of the same name → one node; a non-pool node created with a ledger name → the administrative monitor is active.

### Implementation for User Story 5

- [X] T064 [US5] Extend the reserve and commit phases in `core/src/main/java/jenkins/agentpools/EnrollmentService.java`, replacing the interim US1 rule (FR-027, FR-029, research R-10). Classify the existing node as: own pool and offline → `RETURNING` (counts against the token but not the ceiling); own pool and online → 409 `name_in_use`; agent of another pool P (by `isAgentOfPool`), offline, and this pool's `data-model.md AgentPool.acceptsAgentsFrom` contains P → `MOVE` (counts against the ceiling); otherwise → 409 `pool_move_not_permitted` with `REFUSED` in both pools. The `pendingByName` loser rule follows the spec Edge Cases. At commit, re-check that a returning or moving agent is still offline. Update the existing `PoolAgent` in place (`replaceNode` keeps history) by refreshing `labelString`, `numExecutors`, `remoteFS` and `PoolMembership` (keeping `data-model.md PoolMembership.firstEnrolledAt` and `.keep`, and updating `.enrolledAt`, `.tokenId`, `.tokenNote`, `.facts`, `.machineLabels`, `.hookLabels`). For a move, swap the registry entries and set `membership.pool`. Write `RE_ENROLLED` or `AGENT_MOVED_OUT`/`AGENT_MOVED_IN`, and return `returning: true`.
- [X] T065 [P] [US5] Implement `core/src/main/java/jenkins/agentpools/AgentPoolIssuedNameMonitor.java` (`@Extension AdministrativeMonitor`, plus a nested `@Extension NodeListener` that reacts to the creation or rename of a non-`PoolAgent` node whose name is in `IssuedNamesLedger`). It shows the warning, writes `NAME_COLLISION` Activity in the issuing pool, and lets administrators dismiss ledger entries (research R-05). Create its view `core/src/main/resources/jenkins/agentpools/AgentPoolIssuedNameMonitor/message.jelly` (+ `.properties`).
- [X] T066 [US5] Add the US5 strings (move refusal messages, monitor text, Activity descriptions for `RE_ENROLLED`, `AGENT_MOVED_IN` and `AGENT_MOVED_OUT`) to `core/src/main/resources/jenkins/agentpools/Messages.properties`.

**Checkpoint**: Re-enrollment is idempotent and safe. Rebuilt machines keep their identity.

---

## Phase 8: User Story 6 - Admission hook checks machines against an inventory (Priority: P3)

**Goal**: An optional per-pool hook, restricted to allow-listed destinations, can allow or deny an enrollment and add labels. It is called outside the lock with strict timeouts, redirect checks and an HMAC signature. Maintainers can test it from Settings.

**Independent Test**: Run an embedded `HttpServer` on an allow-listed host that allows hostnames starting with `ok-` and adds `rack-b4`. `ok-1` enrolls with `rack-b4` and `bad-1` gets 403 "not in CMDB". A hook that does not answer gets 503 in REFUSE mode and succeeds in ALLOW mode. A non-administrator saving a URL that is not on the allow list is rejected. *Test hook* shows the status, headers and body.

### Tests for User Story 6 ⚠️

- [X] T067 [P] [US6] Write unit test `core/src/test/java/jenkins/agentpools/HookDestinationMatcherTest.java`. Cover `host`, `host:port`, `*.suffix` and `*.suffix:port` matching, case-insensitivity, default ports for http and https, IP literals matching only IP entries, and that schemes and paths in entries are rejected (research R-11, `data-model.md AgentPoolsConfiguration.allowedHookDestinations`).
- [X] T068 [P] [US6] Write unit test `core/src/test/java/jenkins/agentpools/AdmissionHookResponseTest.java` for answer parsing per contracts/admission-hook.md "Response". Cover a valid allow or deny, a missing or non-boolean `allow` → unreachable, a body over 64 KB → unreachable, `reason` truncated to 256 characters, more than 50 labels, and the HMAC-SHA256 signature format `sha256=<hex>`.
- [X] T069 [P] [US6] Write integration test `test/src/test/java/jenkins/agentpools/AdmissionHookTest.java` (embedded `com.sun.net.httpserver.HttpServer`) for US6 scenarios 1–6. Cover: allow and labels; deny → 403 with the reason plus `REFUSED` Activity; timeout, non-200 or invalid JSON in REFUSE mode → 503 `hook_unavailable`, and in ALLOW mode → enrolled without hook labels; a protected hook label dropped with `LABELS_DROPPED`; a non-admin save with a non-allow-listed host rejected; an administrator-saved non-listed host accepted but its redirect to a non-listed host treated as unreachable; more than 3 redirects → unreachable; the signature header sent only to the configured origin; a 303 → unreachable; *Test hook* JSON (status, headers, body ≤ 2 KB) for maintainers and 403 for others; and 300 concurrent enrollments against an 8-second hook finishing far below 300 × 8 s (no serialisation, FR-025).

### Implementation for User Story 6

- [X] T070 [P] [US6] Implement `core/src/main/java/jenkins/agentpools/HookDestinationMatcher.java`, which normalises and matches URIs against `data-model.md AgentPoolsConfiguration.allowedHookDestinations` (research R-11). Add a `doCheckAllowedHookDestinations` validator to `core/src/main/java/jenkins/agentpools/AgentPoolsConfiguration.java`.
- [X] T071 [US6] Implement `core/src/main/java/jenkins/agentpools/AdmissionHookClient.java` per contracts/admission-hook.md. It builds its `HttpClient` with `ProxyConfiguration.newHttpClientBuilder()` and `followRedirects(NEVER)`, and runs calls on a bounded executor of `jenkins.agentpools.hookThreads` (default 64) threads. It enforces one 10-second deadline across all hops. It follows at most 3 redirects manually, checking each hop with `HookDestinationMatcher`; the first hop is exempt only when `data-model.md AdmissionHook.savedByAdministrator` is set. It sends `X-Jenkins-Enrollment-Signature` only to the configured scheme, host and port, keyed by `data-model.md AdmissionHook.secret`, along with the headers `User-Agent` and `X-Jenkins-Agent-Pool`. It reads the response through a bounded stream (64 KB parse limit, first 2 KB kept). It returns `HookResult{allow, reason, labels, status, latencyMs, headers, bodyPrefix, unreachable}` and has a `test(pool)` variant that sends the fixed sample with `test: true`.
- [X] T072 [US6] Plug the hook into the admit phase of `core/src/main/java/jenkins/agentpools/EnrollmentService.java`, outside `enrollmentLock` (FR-022, FR-025). Send the request body plus the pool, `tokenNote` and source address. On deny, throw 403 `forbidden` with the reason. When unreachable, apply `data-model.md AdmissionHook.onUnreachable`: REFUSE → 503 `hook_unavailable`; ALLOW → continue without hook labels. Pass hook labels to `LabelComposer` and store them in `data-model.md PoolMembership.hookLabels`. Write `HOOK_CALLED` Activity with the status and latency, plus `hookResponseBody` (≤ 2 KB) for non-2xx or unparseable answers (FR-044), and record the latency in metrics once T090 exists.
- [X] T073 [US6] Enforce the hook settings rules in `AgentPool.doConfigSubmit` in `core/src/main/java/jenkins/agentpools/AgentPool.java` (FR-034, FR-035, FR-038). `data-model.md AdmissionHook.url` must be http or https. A non-administrator whose host is not on the allow list gets a `FormValidation.error` that names the rule. Set `data-model.md AdmissionHook.savedByAdministrator` to true when an administrator saved the URL, and reset it to false whenever a non-administrator changes the URL. An empty secret field means "unchanged", and an explicit clear removes the secret. The secret is never echoed back.
- [X] T074 [US6] Implement `AgentPool.doTestHook` (`@POST`, `checkMaintainerAccess()`) in `core/src/main/java/jenkins/agentpools/AgentPool.java`, which returns the JSON of contracts/admission-hook.md "Test hook response" using the same destination rules (FR-039). Wire the *Test hook* button in `core/src/main/resources/jenkins/agentpools/AgentPool/configure.jelly` to the adjunct `core/src/main/resources/jenkins/agentpools/test-hook.js`, which shows the results as escaped text (no inline JS).
- [X] T075 [US6] Add `help-hookUrl.html`, `help-hookSecret.html` and `help-onUnreachable.html` under `core/src/main/resources/jenkins/agentpools/AgentPool/`, and add the hook validation and Activity strings to `core/src/main/resources/jenkins/agentpools/Messages.properties`.

**Checkpoint**: Regulated pools can gate enrollment on their inventory.

---

## Phase 9: User Story 7 - Developers discover what pools offer (Priority: P3)

**Goal**: Overall/Read users see each pool's labels, online/ceiling counts, 24-hour utilization, agents and activity, in the UI, through the CLI and through `api/json`. Secrets never appear.

**Independent Test**: As a reader, the Agent Pools list shows labels and `online/ceiling`. The Overview shows a utilization sparkline. `api/json?depth=1` contains agents, bootstrap with a placeholder and activity without hook bodies, and `tokens` is absent. `list-agent-pools` prints one line per pool.

### Tests for User Story 7 ⚠️

- [X] T076 [P] [US7] Write integration test `test/src/test/java/jenkins/agentpools/AgentPoolApiTest.java` for US7 scenarios 1–2 and FR-043. As a reader, `/manage/agent-pools/api/json` lists pools with labels, `online`, `agentCount` and `ceiling`. The pool's `api/json?depth=1` and `api/xml` contain `agents`, `bootstrap` (with the placeholder), `activity` (with no `hookResponseBody`) and `utilization`, with `tokens` absent and no hook secret. A maintainer sees `tokens` metadata without values or hashes, and sees the hook bodies. The Activity page paginates at 100 entries per page and escapes facts that contain `<script>`.
- [X] T077 [P] [US7] Write CLI test `test/src/test/java/jenkins/agentpools/cli/ListAgentPoolsCommandTest.java`. Cover the text format `name<TAB>online/ceiling<TAB>labels`, `--format json` with the array of `{name, labels, online, agents, ceiling}`, and that a caller without Overall/Read gets exit 6.

### Implementation for User Story 7

- [X] T078 [P] [US7] Implement `core/src/main/java/jenkins/agentpools/UtilizationSeries.java`, a ring buffer of 1,440 one-minute samples `{t, busy, total}`, `@ExportedBean` and not persisted, and `core/src/main/java/jenkins/agentpools/PoolUtilizationSampler.java` (`@Extension PeriodicWork`, 1-minute period), which samples the busy and total executors of each pool's agents (research R-13). Export `utilization` from `core/src/main/java/jenkins/agentpools/AgentPool.java`.
- [X] T079 [US7] Add the 24-hour utilization SVG sparkline, rendered server-side in Jelly from `utilization`, to the Overview `core/src/main/resources/jenkins/agentpools/AgentPool/index.jelly`.
- [X] T080 [US7] Export `agents` (visibility 2) from `core/src/main/java/jenkins/agentpools/AgentPool.java` as a `PoolAgentInfo` view. Its fields are `name`, `online`, `labels`, `executors`, `enrolledAt`, `tokenNote`, the `image` fact, `keep` and `lastBuild`, taken from `data-model.md PoolMembership.enrolledAt`, `.tokenNote`, `.facts` and `.keep`. Create the read-only Agents tab `core/src/main/resources/jenkins/agentpools/AgentPool/agents.jelly` (+ `.properties`) listing those columns with escaped output (FR-040 listing part).
- [X] T081 [US7] Export `activity` (visibility 2) from `core/src/main/java/jenkins/agentpools/AgentPool.java` and create the Activity tab `core/src/main/resources/jenkins/agentpools/AgentPool/activity.jelly` (+ `.properties`). It shows the newest entries first, 100 per page, renders `data-model.md ActivityEntry.details` and the facts as escaped text, and shows `ActivityEntry.hookResponseBody` only when `hasMaintainerAccess()` (FR-007, FR-044, research R-23).
- [X] T082 [P] [US7] Implement `core/src/main/java/jenkins/agentpools/cli/ListAgentPoolsCommand.java` (`@Extension CLICommand` `list-agent-pools [--format text|json]`, Overall/Read) per contracts/cli.md.

**Checkpoint**: Pool capabilities are discoverable by every reader without exposing secrets.

---

## Phase 10: User Story 8 - Offline agents are cleaned up automatically (Priority: P3)

**Goal**: Offline pool agents are removed after the retention time unless they are marked *Keep* or busy. Maintainers can disconnect, remove and mark *Keep* on agents of their own pool from the UI and the CLI.

**Independent Test**: With a 1-minute retention, kill the agent and trigger `ComputerRetentionWork`. The node is removed and Activity records `AGENT_REMOVED`. With *Keep* set, the node stays. `remove-pool-agent A some-node`, where the node is not in pool A, exits 3 and removes nothing.

### Tests for User Story 8 ⚠️

- [X] T083 [P] [US8] Write integration test `test/src/test/java/jenkins/agentpools/RetentionTest.java` for US8 scenario 1 and FR-041. With a 1-minute retention and the clock or `offlineSince` advanced, an offline agent is removed, the registry entry is gone and Activity records `AGENT_REMOVED (retention)`. *Keep* prevents removal. An agent with an assigned build or a pinned queue item is not removed. An agent offline across a restart is still collected (`offlineSince` initialised at load). The UI actions disconnect, remove and keep work for a maintainer, a non-maintainer gets 403, and acting on an agent of another pool through the URL gets 404 or 403 (FR-010).
- [X] T084 [P] [US8] Write CLI test `test/src/test/java/jenkins/agentpools/cli/RemovePoolAgentCommandTest.java` for US8 scenario 2. A member is removed with `AGENT_REMOVED` and the CLI user as actor. A non-member, a manual node or a nonexistent node → exit 3 `… is not an agent of pool …`, with nothing removed. A non-maintainer → exit 6.

### Implementation for User Story 8

- [X] T085 [P] [US8] Implement `core/src/main/java/jenkins/agentpools/AgentPoolComputerListener.java` (`@Extension ComputerListener`), which maintains `data-model.md PoolMembership.offlineSince` on `onOnline`/`onOffline` and initialises it to the controller start time on load (research R-12).
- [X] T086 [US8] Replace the skeleton in `core/src/main/java/jenkins/agentpools/AgentPoolRetentionStrategy.java` with the real `check(c)` (research R-12, FR-041). It removes the agent when it is offline and not connecting, `offlineSince + data-model.md AgentPool.retentionMinutes` has passed, `data-model.md PoolMembership.keep` is false, `countBusy() == 0` and no queue item is pinned to it. Removal deletes the registry entry and writes `AGENT_REMOVED (retention)`. When `AgentPools.isEnabled()` is false, it degrades to always-keep (research R-19).
- [X] T087 [US8] Add `getAgent(name)` to `core/src/main/java/jenkins/agentpools/AgentPool.java`. It returns a Stapler wrapper only when `isAgentOfPool` holds, else 404. The wrapper has `doDisconnect`, `doRemove` and `doKeep(@QueryParameter boolean keep)` (all `@POST`, `checkMaintainerAccess()`), which write `AGENT_REMOVED` and `KEEP_CHANGED` and persist the node. Add a shared `removeAgent(name, actor)` used by the UI, the CLI and token bulk removal (FR-009, FR-010, FR-040).
- [X] T088 [US8] Add the maintainer-only action buttons *Disconnect*, *Remove* (with confirmation through `confirm.js`) and the *Keep/Unkeep* toggle to `core/src/main/resources/jenkins/agentpools/AgentPool/agents.jelly`.
- [X] T089 [P] [US8] Implement `core/src/main/java/jenkins/agentpools/cli/RemovePoolAgentCommand.java` (`remove-pool-agent POOL AGENT`) per contracts/cli.md, using `checkMaintainerAccess()`, `isAgentOfPool` and the shared `AgentPool.removeAgent`.

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, node-page integration, the feature flag, the cross-interface permission and security suites, restart safety, i18n and quality gates

- [X] T090 [P] Implement `core/src/main/java/jenkins/agentpools/AgentPoolMetrics.java` (research R-18, FR-045). It keeps a 60-slot ring of enrollments per minute, a `LongAdder` of refusals per error code, fixed-bucket hook-latency and enrollment-to-first-build histograms, and an agents-per-pool gauge. It is `@ExportedBean` at `/manage/agent-pools/metrics/api/json` (requires `Jenkins.SYSTEM_READ`), has a `@Restricted(Beta.class) get()` accessor, and logs at `FINE` on logger `jenkins.agentpools.metrics`. Wire the counters into `EnrollmentService` (success, refusal, hook latency) and `AgentPoolEnrollmentAction` (throttled).
- [X] T091 [P] Implement `core/src/main/java/jenkins/agentpools/AgentPoolRunListener.java` (`@Extension RunListener.onStarted`). On the first build of a pool agent, when `data-model.md PoolMembership.firstBuildRecorded` is false, it records the enrollment-to-first-build time in `AgentPoolMetrics`, sets the flag and saves the node.
- [X] T092 [P] Create `core/src/main/resources/jenkins/agentpools/PoolAgent/configure-entries.jelly` (a read-only pool name, link, token note and Keep flag on the node configuration page) and `PoolAgent/sidepanel-extra.jelly` (a link back to the pool).
- [X] T093 [P] Write integration test `test/src/test/java/jenkins/agentpools/AgentPoolsDisabledTest.java` for FR-046 and quickstart B14. With `jenkins.agentpools.enabled=false`, `/manage/agent-pools/` and `/agent-pools-enroll/<pool>` give 404, the Manage Jenkins, Nodes and dashboard links are absent, the CLI commands are unknown, and an existing `PoolAgent` still loads, connects and builds as an ordinary node and is never removed by retention.
- [X] T094 [P] Write integration test `test/src/test/java/jenkins/agentpools/AgentPoolPermissionsTest.java` for SC-004, FR-009 and FR-010: a parameterised matrix of {admin, maintainer by user, maintainer by group, maintainer of another pool, reader, anonymous} × {create or revoke a token, edit maintainer settings, edit admin settings, test hook, disconnect, remove or keep an agent, delete the pool, view Tokens, see the default token in Bootstrap}, each run through UI POST (with crumb), CLI and HTTP API. It asserts identical allow or deny outcomes across the interfaces.
- [X] T095 [P] Write integration test `test/src/test/java/jenkins/agentpools/AgentPoolSecurityTest.java` for SC-005 and FR-011. Enrollment never modifies or reveals the secret of a manual, cloud or built-in node, or of a forged `PoolAgent`. A reserved label (`release-signing`) or a label carried by a non-pool node is never assigned by a machine, a hook or a maintainer. A non-maintainer never obtains a token value (UI, API at every depth, Activity) or a hook response body. Token values and hashes never appear in any `api/xml?depth=5`. Machine-supplied facts and names are escaped in every view. Every state-changing pool URL except `/agent-pools-enroll/` requires a crumb. Non-default token values are not recoverable from `tokens.xml`.
- [X] T096 [P] Write integration test `test/src/test/java/jenkins/agentpools/AgentPoolPersistenceTest.java` (`JenkinsSessionExtension`; spec edge case "Controller restart"). Pools, global settings, tokens with their use counts, memberships, the issued-names ledger and Activity survive a restart. Interrupting a run of enrollments and then restarting leaves token `uses` equal to the number of nodes created.
- [X] T097 Add `jenkins.agentpools` to whatever i18n checks `test/src/test/java/jenkins/I18nTest.java` covers if needed, and confirm that every `Messages.properties` key is used and that every Jelly view has its `.properties` file. Fix the gaps in `core/src/main/resources/jenkins/agentpools/`.
- [X] T098 Run `mvn spotless:apply` and `mvn -pl core -am verify -DskipTests` (SpotBugs) from the repository root, and fix the findings in `core/src/main/java/jenkins/agentpools/`.
- [X] T099 Run the automated validation in `specs/001-agent-pools-self-enrollment/quickstart.md` section A (`mvn -pl core test -Dtest='jenkins.agentpools.**'`, `mvn -pl test test -Dtest='jenkins.agentpools.**'` and `mvn -pl test test -Dtest=AgentPoolConcurrencyTest`, checking `violations=0` and the p95 against SC-002). Then walk through manual steps B1–B14 and record any deviations in `specs/001-agent-pools-self-enrollment/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phase 3–10)**: All depend on Foundational. After that they can proceed in priority order (US1 → US2 → US3 → US4 → US5 → US6 → US7 → US8) or partly in parallel (see below).
- **Polish (Phase 11)**: Depends on all user stories. T094 needs the CLI commands from US3, US7 and US8, and T090/T091 need `EnrollmentService` from US1.

### User Story Dependencies

- **US1 (P1)**: Only Foundational. It is the MVP core.
- **US2 (P1)**: Only Foundational, for the UI. The delete test (T036) enrolls agents through `AgentPoolTestSupport`, so it uses US1's endpoint. Alternatively, it can add `PoolAgent`s directly with `MemberRegistry`.
- **US3 (P1)**: Foundational. The revoke-and-remove scenario enrolls agents through US1.
- **US4 (P2)**: Foundational, plus the pool pages and tab bar from US2 (T043).
- **US5 (P2)**: US1 (it extends `EnrollmentService` from T033).
- **US6 (P3)**: US1 (the admit hook point in T033) and US2 (Settings form T044/T045).
- **US7 (P3)**: US2 (the tab bar and Overview T043).
- **US8 (P3)**: US7 (`agents.jelly` from T080 gets action buttons in T088). The retention logic (T085, T086) and the CLI (T089) depend only on Foundational.

### Within Each User Story

- Tests are written first and must FAIL before implementation.
- Parsing and model helpers come before services, services before endpoints and views, and views before strings and help.
- The same file is never edited by two [P] tasks at once. `AgentPool.java` and `EnrollmentService.java` are touched by several stories, so those tasks are sequential.

### Parallel Opportunities

- Setup: T002 and T003.
- Foundational: T005–T009 and T011–T013 (separate files), then T019 and T020.
- US1: tests T022–T027 together; then T028–T032 together; then T033 → T034 → T035.
- US2: T036; T037, T038 and T039 together.
- US3: T048–T050 together; T053 and T054 together once T051 exists.
- US4: T057; T058–T061 together; then T062.
- US6: T067–T069 together; then T070 (T071 depends on it).
- US7: T076 and T077 together; T078 and T082 together.
- US8: T083 and T084 together; T085 and T089 together.
- Polish: T090–T096 together.
- Once US1 and US2 are done, the US3, US4, US5 and US8 retention work (T085, T086) can be staffed in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit test EnrollmentRequestTest in core/src/test/java/jenkins/agentpools/EnrollmentRequestTest.java"
Task: "Unit test NameResolverTest in core/src/test/java/jenkins/agentpools/NameResolverTest.java"
Task: "Unit test LabelComposerTest in core/src/test/java/jenkins/agentpools/LabelComposerTest.java"
Task: "Unit test EnrollmentThrottleTest in core/src/test/java/jenkins/agentpools/EnrollmentThrottleTest.java"
Task: "Integration test EnrollAndBuildTest in test/src/test/java/jenkins/agentpools/EnrollAndBuildTest.java"
Task: "Integration test AgentPoolConcurrencyTest in test/src/test/java/jenkins/agentpools/AgentPoolConcurrencyTest.java"

# Launch independent helpers for User Story 1 together:
Task: "EnrollmentRequest in core/src/main/java/jenkins/agentpools/EnrollmentRequest.java"
Task: "NameResolver in core/src/main/java/jenkins/agentpools/NameResolver.java"
Task: "LabelComposer in core/src/main/java/jenkins/agentpools/LabelComposer.java"
Task: "EnrollmentThrottle in core/src/main/java/jenkins/agentpools/EnrollmentThrottle.java"
Task: "IssuedNamesLedger in core/src/main/java/jenkins/agentpools/IssuedNamesLedger.java"
```

## Parallel Example: User Story 4

```bash
Task: "BootstrapSnippets model in core/src/main/java/jenkins/agentpools/BootstrapSnippets.java"
Task: "cloud-init + systemd snippets in core/src/main/resources/jenkins/agentpools/AgentPool/snippets/"
Task: "Kubernetes DaemonSet snippet in core/src/main/resources/jenkins/agentpools/AgentPool/snippets/k8s-daemonset.jelly"
Task: "Windows snippet in core/src/main/resources/jenkins/agentpools/AgentPool/snippets/windows.jelly"
```

## Parallel Example: User Story 6

```bash
Task: "HookDestinationMatcherTest in core/src/test/java/jenkins/agentpools/HookDestinationMatcherTest.java"
Task: "AdmissionHookResponseTest in core/src/test/java/jenkins/agentpools/AdmissionHookResponseTest.java"
Task: "AdmissionHookTest in test/src/test/java/jenkins/agentpools/AdmissionHookTest.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL: blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: Run `EnrollAndBuildTest` and `AgentPoolConcurrencyTest`. Pools are created programmatically or through the script console at this stage.
5. Demo machine self-enrollment end to end.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → machines self-enroll and build (MVP).
3. US2 → administrators manage pools in the UI and delegate to maintainers.
4. US3 → maintainers manage tokens (UI and CLI); the default token rotates. **First releasable increment (all P1).**
5. US4 → Bootstrap snippets; US5 → returning machines and pool moves.
6. US6 → admission hook; US7 → discovery and read API; US8 → retention and agent removal.
7. Polish → metrics, the disabled flag, the permission and security suites, restart safety and quality gates.

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Developer A takes US1, then US5 and US6 (the `EnrollmentService` owner). Developer B takes US2, then US4 and US7 (UI owner). Developer C takes US3, then US8 (tokens, CLI, retention).
3. Polish suites T093–T096 are split across the team at the end.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Field constraints are cited as `data-model.md Entity.field` and are not repeated. data-model.md is canonical.
- Pipeline-job routing (US1 Independent Test) is not testable in the core `test/` module because `workflow-job` is not on its classpath (research R-21). It is covered by quickstart B5 and the acceptance test harness.
- Commit after each task or logical group, and stop at any checkpoint to validate the story independently.

---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pool-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: The spec does not ask for TDD. Test tasks are still included, because plan.md lists the test classes by name and the repository's own conventions (plan.md "Constitution Check": unit tests in `core`, functional tests in `test`) require them. Within each story, write the tests first and check that they fail before you implement. *Decision made without clarification: tests are included, but strict test-first ordering is a recommendation, not a gate.*

**Organization**: Tasks are grouped by user story, so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: The user story the task belongs to (e.g. US1, US2, US3)
- Descriptions include exact file paths

## Path Conventions

- Java sources: `core/src/main/java/jenkins/agents/pools/`
- Views and messages: `core/src/main/resources/jenkins/agents/pools/`
- Unit tests: `core/src/test/java/jenkins/agents/pools/`
- Functional tests (JenkinsRule / RealJenkinsRule / InboundAgentRule): `test/src/test/java/jenkins/agents/pools/`
- Page script: `src/main/js/pages/agent-pools/`
- Field constraints: data-model.md is the source of truth. Tasks cite fields as `data-model.md Entity.field` and do not repeat the constraints.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package, resources and build wiring that the feature needs.

- [X] T001 Create package `jenkins.agents.pools` with `core/src/main/java/jenkins/agents/pools/package-info.java`, and the resource directory `core/src/main/resources/jenkins/agents/pools/` (plan.md "Project Structure")
- [X] T002 [P] Create `core/src/main/resources/jenkins/agents/pools/Messages.properties` with English base strings for page titles, tab names, the `RefusalReason` messages (data-model.md §8 `RefusalReason`) and the TTL error text `Enrollment tokens must expire; the maximum lifetime is 7 days (allowed: 1h, 24h, 7d).` (contracts/cli.md)
- [X] T003 [P] Add the `"pages/agent-pools"` entry to `webpack.config.js`, pointing at new stub files `src/main/js/pages/agent-pools/index.js` and `src/main/js/pages/agent-pools/agent-pools.scss` (research.md R16)
- [X] T004 [P] Create the shared functional-test helper `test/src/test/java/jenkins/agents/pools/PoolTestSupport.java`. It sets up `MockAuthorizationStrategy` users `admin` (Administer), `lena` and `dev` (Overall/Read only), sets the root URL, creates a pool and token through the model, and POSTs an enrollment JSON body with a bearer token through `JenkinsRule.WebClient` with no session (research.md R20)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core model, persistence, permission helpers, token store and Activity log. Every user story depends on them.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Implement `core/src/main/java/jenkins/agents/pools/AgentPools.java`: the feature flag `isEnabled()`, read once from `jenkins.agentpools.enabled` (research.md R18); a thread-safe pool registry (get/add/remove/list sorted by name); loading of `$JENKINS_HOME/agent-pools/<pool>/config.xml` in `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`; and the pool directory helper (research.md R13). Enforce name format and uniqueness on add (data-model.md `AgentPool.name`)
- [X] T006 [P] Implement `core/src/main/java/jenkins/agents/pools/LabelPatterns.java`: compile glob `*`/`?` patterns to anchored, case-sensitive `Pattern` with `Pattern.quote` on literal parts; `matches(label)`; `validate(patterns)` (data-model.md `AgentPool.permittedLabelPatterns`; research.md R8)
- [X] T007 [P] Implement `core/src/main/java/jenkins/agents/pools/RefusalReason.java` (codes and HTTP statuses from data-model.md §8 `RefusalReason`) and `core/src/main/java/jenkins/agents/pools/EnrollmentException.java` (status + `RefusalReason` + plain-text message, never containing a token value)
- [X] T008 [P] Implement `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java` with fields data-model.md `EnrollmentToken.id`, `EnrollmentToken.hash`, `EnrollmentToken.prefix`, `EnrollmentToken.note`, `EnrollmentToken.creator`, `EnrollmentToken.created`, `EnrollmentToken.expires`, `EnrollmentToken.maxUses`, `EnrollmentToken.usesCommitted`, `EnrollmentToken.usesReserved` (transient), `EnrollmentToken.revoked`/`revokedBy`, `EnrollmentToken.isDefault`, `EnrollmentToken.encryptedValue`. Add `isValid(now)` and `isUsedUp()` per the data-model.md §3 "Validity" rule, and a redacted `toString()` (plan.md Key Design Point 5)
- [X] T009 Implement `core/src/main/java/jenkins/agents/pools/EnrollmentTokenStore.java` (depends on T008). It handles: value generation as `jpe_` + Base64URL(32 bytes `SecureRandom`) + 6-char checksum (research.md R5); SHA-256 hashing; lookup by hash with a final `MessageDigest.isEqual`; `create(note, ttl ∈ {1h,24h,7d}, maxUses, creator)`, returning the plaintext exactly once (data-model.md `EnrollmentToken.expires`, `EnrollmentToken.maxUses`, `EnrollmentToken.note`); `createDefault()` with `encryptedValue` as `hudson.util.Secret`, which is cleared when the token stops being the current default (data-model.md `EnrollmentToken.isDefault`, `EnrollmentToken.encryptedValue`); `revoke(id, actor)`; `purgeExpired()` 7 days after expiry; and persistence to `agent-pools/<pool>/tokens.xml`
- [X] T010 [P] Implement `core/src/main/java/jenkins/agents/pools/ActivityEntry.java` (fields per data-model.md §8: `ActivityEntry.type` enum, `ActivityEntry.actor`, `ActivityEntry.hookBodyExcerpt`, with no field that can hold a token value or secret) and `core/src/main/java/jenkins/agents/pools/ActivityLog.java`: a ring buffer of at most 5,000 entries persisted to `agent-pools/<pool>/activity.xml`, with saves debounced to at most one per 2 s via `jenkins.util.Timer` and a flush in `@Terminator` (research.md R13)
- [X] T011 [P] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolMembership.java` as `NodeProperty<Node>` (`@Restricted(Beta.class)`) with fields data-model.md `AgentPoolMembership.pool`, `AgentPoolMembership.tokenId`, `AgentPoolMembership.tokenNote`, `AgentPoolMembership.enrolledAt`, `AgentPoolMembership.firstEnrolledAt`, `AgentPoolMembership.facts`, `AgentPoolMembership.reportedOs`/`reportedArch`/`java`, `AgentPoolMembership.machineLabels`, `AgentPoolMembership.hookLabels`, `AgentPoolMembership.keep`, `AgentPoolMembership.firstBuildRecorded`. The descriptor is not offered in the manual node configuration UI. A static `of(Node)` helper returns it
- [X] T012 Implement `core/src/main/java/jenkins/agents/pools/AgentPool.java` (`@Restricted(Beta.class)`, `Saveable`, `AccessControlled`, `ModelObject`; depends on T005–T011). Persist all fields with defaults and validation from data-model.md §2: `AgentPool.name`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.executorsPerAgent`, `AgentPool.remoteRoot`, `AgentPool.ceiling`, `AgentPool.permittedLabelPatterns`, `AgentPool.allowedMoveDestinations`, `AgentPool.retentionMinutes`, `AgentPool.hookUrl`, `AgentPool.hookSecret`, `AgentPool.hookUnreachablePolicy`, `AgentPool.maintainerUsers`, `AgentPool.maintainerGroups`. Persist them in `agent-pools/<name>/config.xml`, plus transient `tokens`/`activity`/`gate` wiring. Add the derived `members()`, `memberCount()` and `onlineCount()`. Add permission helpers `isMaintainer(Authentication)` (using the security realm's user and group ID strategies, evaluated per request), `canMaintain()`, `checkMaintainOrAdmin()` and `checkAdmin()` (research.md R12)
- [X] T013 Implement `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java` (`RootAction`, URL `agent-pools`, checks `Jenkins.READ`, `getDynamic(name)` → `AgentPool`, `getUrlName()`/`getIconFileName()` return `null` when the feature is disabled) and `core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java` (`ManagementLink`, required permission `Jenkins.READ`, hidden when disabled) (FR-001; research.md R16)
- [X] T014 [P] Create the base views: `core/src/main/resources/jenkins/agents/pools/AgentPoolSet/index.jelly` (list: name, description, labels, online/ceiling; "New pool" button only for Administer) and `sidepanel.jelly`; `core/src/main/resources/jenkins/agents/pools/AgentPool/tabs.jelly` (`l:tabBar` with Overview, Agents, Tokens, Bootstrap, Activity, Settings; Tokens and Settings rendered only when `it.canMaintain()`); `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly` (Overview: labels, online/ceiling). All with `escape-by-default='true'` (research.md R14)
- [X] T015 [P] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolsExtensionFilter.java` (`ExtensionFilter` that drops this package's CLI commands, crumb exclusion and periodic works when `AgentPools.isEnabled()` is false; the `AgentPoolMembership` descriptor always stays loadable) (research.md R18)
- [X] T016 [P] Write unit tests `core/src/test/java/jenkins/agents/pools/LabelPatternsTest.java` (glob semantics, whole-label match, quoting of regex metacharacters) and `core/src/test/java/jenkins/agents/pools/EnrollmentTokenStoreTest.java` (prefix, at least 256-bit entropy length, hash-only storage, constant-time match path, TTL set, the data-model.md §3 validity rule, default-token encryption and clearing, purge after 7 days)

**Checkpoint**: Pools can be loaded, saved, listed and permission-checked. Tokens can be created and matched. User story work can now begin.

---

## Phase 3: User Story 1 - A machine joins a pool with a token and runs builds (Priority: P1) 🎯 MVP

**Goal**: An administrator creates a pool and a token. A machine POSTs to `/agent-pool-enroll/{pool}`, gets back its connection details, connects over WebSocket and runs label-matched builds.

**Independent Test**: Create pool `helix-gpu` and a token, enroll with `curl`, start `agent.jar` with the returned values (quickstart.md §1), and run a Freestyle job restricted to `gpu && linux`. It runs on the enrolled agent, and a job with no label never does. Refusals return 401/409 as in spec US1 scenarios 4–6.

**Scope note**: In this story, any existing node with the resolved name is refused (`name_conflict`, or `name_in_use` if it is connected or in flight). US5 adds returning machines and moves. This keeps the MVP safe.

### Tests for User Story 1

- [X] T017 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/AgentNameResolverTest.java`: the `name` → `hostname` → `<pool>-<8 hex>` fallback order, normalization, 64-char truncation, reserved names (`built-in`, `master`, `(built-in)`, `api`, `new`, `createItem`, `.`, `..`), and an explicit reserved `name` → `name_conflict` versus a reserved `hostname` → fallback (research.md R7)
- [X] T018 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentRequestTest.java`: every limit in data-model.md §5, a 64 KiB body cap, empty body ≡ `{}`, unknown fields ignored, wrong types → `invalid_request`
- [X] T019 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentGateConcurrencyTest.java`: 300 threads reserving against ceiling 40 and a token with `maxUses` 50. The ceiling and the uses are never exceeded, `close()` without `commit()` releases the slot, the use and the name, and the same name is never held twice (SC-002; research.md R4)
- [X] T020 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentThrottleTest.java`: 20 failures in 5 min → throttled with a retry-after; successes from the same source are never throttled; the window resets; system-property overrides work (research.md R11)
- [X] T021 [P] [US1] Functional test `test/src/test/java/jenkins/agents/pools/EnrollmentEndToEndTest.java`: enroll `ip-10-4-17-22` (os `linux`, arch `amd64`) into `helix-gpu` and assert the response fields `name`, `secret`, `url` (root URL), `webSocket: true` and `workDir`. Connect with `InboundAgentRule` using the returned values. A Freestyle job restricted to `gpu && linux` runs there, and a job with no label is not scheduled there (EXCLUSIVE mode). The node appears on `/computer/` and in `/agent-pools/helix-gpu/agents` (US1 scenarios 1–3)
- [X] T022 [P] [US1] Functional test `test/src/test/java/jenkins/agents/pools/EnrollmentRefusalsTest.java`: identical 401 bodies for an unknown token, expired, revoked, another pool's token and an unknown pool; `409 pool_full`; `409 token_used_up` on a reused single-use token; `400 invalid_request` for malformed or oversized input; `429 throttled` with `Retry-After` after repeated failures while a valid token from the same source still succeeds; `405` for GET; `503 root_url_not_configured`; `409 name_conflict` for a manual node name and for `"name":"built-in"`; a session cookie or Basic auth in the request has no effect. In every refusal case, no node is created (contracts/enrollment-endpoint.md "Error responses")

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement `core/src/main/java/jenkins/agents/pools/AgentNameResolver.java`: a pure function from the request and pool name to the candidate name or `name_conflict`, per research.md R7. It uses `Jenkins.checkGoodName` semantics and validates the inputs data-model.md `EnrollmentRequest.name` and `EnrollmentRequest.hostname`
- [X] T024 [P] [US1] Implement `core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java`: bounded body read (64 KiB) and `net.sf.json` parsing with validation of data-model.md `EnrollmentRequest.name`, `EnrollmentRequest.hostname`, `EnrollmentRequest.os`, `EnrollmentRequest.arch`, `EnrollmentRequest.java`, `EnrollmentRequest.labels`, `EnrollmentRequest.executors`, `EnrollmentRequest.facts`. Violations throw `EnrollmentException(invalid_request)`
- [X] T025 [P] [US1] Implement `core/src/main/java/jenkins/agents/pools/EnrollmentThrottle.java`: a `ConcurrentHashMap` keyed by `request.getRemoteAddr()` that counts only failed token validations; system properties `jenkins.agents.pools.EnrollmentThrottle.maxFailures` and `.windowSeconds`; a `purgeStale()` method; logging once per window per source (research.md R11)
- [X] T026 [US1] Implement `core/src/main/java/jenkins/agents/pools/Reservation.java` (`AutoCloseable`, `commit()`/`close()`) and `core/src/main/java/jenkins/agents/pools/EnrollmentGate.java`: short `synchronized` sections tracking `inFlightNew` against `memberCount()` and data-model.md `AgentPool.ceiling`; per-token reservation of data-model.md `EnrollmentToken.usesReserved` against `EnrollmentToken.maxUses`; and a global, static, cross-pool `ConcurrentHashMap` of names in flight, with `tryLockName(name)` so the retention task can use it too. Kinds `NEW`/`RETURNING`/`MOVE` per data-model.md §6 (research.md R4)
- [X] T027 [US1] Implement `core/src/main/java/jenkins/agents/pools/LabelComputer.java` with `compute(pool, reportedLabels, hookLabels, os, arch)` → `(applied, dropped)`. This story covers pool labels (data-model.md `AgentPool.labels`) and os/arch from the fixed vocabularies with aliases (`darwin`→`macos`, `x86_64`→`amd64`). For now reported and hook labels are all treated as dropped; US4 adds pattern filtering (research.md R8; FR-027)
- [X] T028 [US1] Implement `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`: the FR-021 pipeline for new agents (contracts/enrollment-endpoint.md "Processing order"). It covers: throttle check; parse; pool lookup and bearer-token match (unknown pool ≡ bad token → 401, used up → 409); name resolution; refusal if any node already has the name (non-pool node, built-in or pool agent → `name_conflict`; connected or in flight → `name_in_use`); `gate.reserve(NEW)`; creation under `ACL.as2(ACL.SYSTEM2)` via `Nodes.addNodeIfAbsent` of a `DumbSlave` with `JNLPLauncher` (`webSocket=true`), `Node.Mode.EXCLUSIVE`, `RetentionStrategy.Always`, `AgentPoolMembership` and remote root per data-model.md `AgentPool.remoteRoot` (Windows default when os is `windows`); executors from data-model.md `EnrollmentRequest.executors`, falling back to `AgentPool.executorsPerAgent`; `reservation.commit()`; `usesCommitted` saved; an Activity `ENROLLED` entry with token note/creator, source address, facts and dropped labels; and the response `{name, secret: JnlpAgentReceiver.SLAVE_SECRET.mac(name), url, webSocket: true, workDir}`. If no root URL is set → `503 root_url_not_configured` (research.md R3). Any failure releases the reservation (try-with-resources)
- [X] T029 [US1] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentAction.java` (`UnprotectedRootAction`, URL `agent-pool-enroll`, `null` when disabled; POST only, other methods → 405; never uses the HTTP user for authorization; writes JSON success and error bodies with `Cache-Control: no-store` and `Retry-After` on 429) and `core/src/main/java/jenkins/agents/pools/AgentPoolEnrollmentCrumbExclusion.java` (exempts exactly `/agent-pool-enroll/`, inert when disabled) (research.md R6; FR-020, FR-046)
- [X] T030 [US1] Add pool creation for administrators: `AgentPoolSet.doCreatePool` (`@POST`, `checkAdmin`) in `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java` and the form `core/src/main/resources/jenkins/agents/pools/AgentPoolSet/new.jelly`. It validates data-model.md `AgentPool.name`, `AgentPool.ceiling`, `AgentPool.labels` (each a valid single `LabelAtom`) and `AgentPool.maintainerUsers`/`AgentPool.maintainerGroups`, and defaults data-model.md `AgentPool.permittedLabelPatterns` to the initial labels when left empty. It creates the default token and the `POOL_CREATED` Activity entry (data-model.md §2 "Lifecycle")
- [X] T031 [US1] Add token creation: `AgentPool.doCreateToken` (`@POST`, `checkMaintainOrAdmin`, params `note`/`ttl`/`uses`) in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, which renders `core/src/main/resources/jenkins/agents/pools/AgentPool/tokenCreated.jelly` directly with the value shown once (with `l:copyButton`). Add the list view `core/src/main/resources/jenkins/agents/pools/AgentPool/tokens.jelly` (note, 6-char prefix, creator, created, expires, uses/max). The view returns 403 for non-M/A. TTL and uses are validated against data-model.md `EnrollmentToken.expires` and `EnrollmentToken.maxUses`. The `TOKEN_CREATED` Activity entry records the actor (FR-011, FR-014, FR-017)
- [X] T032 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly`: the member list with name (linked to `/computer/<name>/`), status, labels, executors, enrolled-at, token note, the `image` fact from data-model.md `AgentPoolMembership.facts` and last build. Values are rendered as escaped plain text (FR-039 listing part)
- [X] T033 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly`: entries newest first with timestamp, type, actor, agent, token note, source address, facts, dropped labels, reason and details, all escaped. Do not render data-model.md `ActivityEntry.hookBodyExcerpt` yet (US6 adds it behind a maintainer check)

**Checkpoint**: The MVP works. A machine enrolls with a token, connects and builds. Every US1 refusal case returns the correct code.

---

## Phase 4: User Story 2 - Team runs its own pool without Administer (Priority: P1)

**Goal**: Maintainers who hold only Overall/Read manage their own pool's tokens, settings and agents. Administrator-only fields, other pools and non-pool nodes are refused on every channel.

**Independent Test**: Make `lena` a maintainer of pool A only. She can create and revoke tokens and edit settings on A. A crafted `configSubmit` that changes `ceiling`, maintainers, permitted labels or the name returns 400 and nothing is saved. Pool B's tokens and agents return 403/404. `remove-pool-agent A mac-sign-01` exits with code 3 and the node is untouched (quickstart.md §3).

### Tests for User Story 2

- [X] T034 [P] [US2] Functional test `test/src/test/java/jenkins/agents/pools/MaintainerPermissionsTest.java`: US2 scenarios 1–5 through the UI (HtmlUnit), crafted POSTs with a crumb (each admin-only field submitted separately → 400 and nothing saved), access to another pool's `tokens`, `configure`, `createToken`, `revokeToken` and `agent/{name}/remove` (refused), a non-member `{name}` → 404, a maintainer removed from the group → refused on the next request, revoking the default token → a new default exists immediately, a revoked token → 401 on enroll while earlier agents stay, *Remove agents enrolled with this token* removes only members of this pool with a matching `tokenId`, and GETs on state-changing routes are refused (FR-046)
- [X] T035 [P] [US2] Functional test `test/src/test/java/jenkins/agents/pools/RemovePoolAgentCommandTest.java` using `CLICommandInvoker`: a maintainer removes a member (exit 0, `AGENT_REMOVED` with actor); a manual node or another pool's agent → exit 3 with `"<agent> is not an agent of pool <pool>"` and the node is untouched; a non-maintainer → exit 6 (contracts/cli.md `remove-pool-agent`)

### Implementation for User Story 2

- [X] T036 [US2] Implement `core/src/main/java/jenkins/agents/pools/PoolSettings.java`: a form DTO bound from the submitted JSON, with `applyTo(pool, isAdmin)`. For non-admins, it compares data-model.md `AgentPool.name`, `AgentPool.ceiling`, `AgentPool.permittedLabelPatterns`, `AgentPool.maintainerUsers` and `AgentPool.maintainerGroups` with the stored values, and throws `Failure` (400, message naming the field) before saving anything if any differ. It validates the maintainer-editable fields data-model.md `AgentPool.description`, `AgentPool.labels` (valid single atoms), `AgentPool.executorsPerAgent`, `AgentPool.remoteRoot` and `AgentPool.retentionMinutes`. It returns the changed field names for the Activity entry (plan.md Key Design Point 3; research.md R12)
- [X] T037 [US2] Add `AgentPool.doConfigSubmit` (`@POST`, `checkMaintainOrAdmin`, uses `PoolSettings`, `BulkChange` save, `SETTINGS_CHANGED` with actor and changed field names) in `core/src/main/java/jenkins/agents/pools/AgentPool.java`. Add `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly`: the Settings form, which returns 403 for non-M/A and shows admin-only fields read-only for maintainers. Add `help-*.html` files for each field in the same directory (FR-004, FR-005, FR-010)
- [X] T038 [US2] Add token revocation in `core/src/main/java/jenkins/agents/pools/AgentPool.java`. `doRevokeToken?id=` (`@POST`, M/A) revokes the token, records `TOKEN_REVOKED` with the actor, and creates a new default immediately when the current default is revoked (FR-015, FR-016). `doRemoveAgentsOfToken?id=` (`@POST`, M/A) removes, as SYSTEM, only current members whose data-model.md `AgentPoolMembership.tokenId` matches. Add the *Revoke* buttons to `core/src/main/resources/jenkins/agents/pools/AgentPool/tokens.jelly` and the *Remove agents enrolled with this token* action to `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly`
- [X] T039 [US2] Add the per-agent action object (nested class `AgentPool.PoolAgent`, reached via `AgentPool.getAgent(name)`, which returns 404 unless the node's `AgentPoolMembership.pool` is this pool) in `core/src/main/java/jenkins/agents/pools/AgentPool.java`. It has `doDisconnect` and `doRemove` (`@POST`, M/A, run as SYSTEM after the membership check, `AGENT_DISCONNECTED`/`AGENT_REMOVED` with actor). Add the matching buttons in `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly`, shown only for `canMaintain()` (FR-039, FR-041)
- [X] T040 [P] [US2] Implement `core/src/main/java/jenkins/agents/pools/RemovePoolAgentCommand.java` (args4j `<pool> <agent>`, delegates to the same `AgentPool` removal service method as T039; exit 3 for non-members, exit 6 for access denied) and `core/src/main/resources/jenkins/agents/pools/RemovePoolAgentCommand/help.properties` text (contracts/cli.md)
- [X] T041 [US2] Add pool deletion: `AgentPool.doDoDelete` (`@POST`, `checkAdmin`) in `core/src/main/java/jenkins/agents/pools/AgentPool.java` with the confirmation page `core/src/main/resources/jenkins/agents/pools/AgentPool/delete.jelly`. Following the data-model.md §2 "On delete" sequence, it revokes all tokens, unregisters the pool so enrollment returns 401, removes member nodes via `Nodes.removeNode`, moves the directory to `agent-pools/.deleted/<name>-<epochMillis>/`, and drops this pool from other pools' data-model.md `AgentPool.allowedMoveDestinations` (FR-009)
- [X] T042 [P] [US2] Implement confirm dialogs for Revoke, Remove, Remove-by-token and Delete in `src/main/js/pages/agent-pools/index.js`, using the existing dialog and crumb helpers in `src/main/js/util/`, and include the bundle from `core/src/main/resources/jenkins/agents/pools/AgentPool/tabs.jelly`

**Checkpoint**: US1 and US2 both work. A non-admin team runs its pool end to end.

---

## Phase 5: User Story 3 - Copy a Bootstrap snippet into a launch template (Priority: P2)

**Goal**: The Bootstrap tab shows four ready-to-use snippets. Maintainers and administrators see the current default token in them. Everyone else sees a placeholder. The default token rotates automatically.

**Independent Test**: As `lena` (maintainer), open Bootstrap: four snippets, each containing the controller URL, pool name and default token. As `dev`, `curl … /bootstrap | grep -c jpe_` → `0`, and the same for `api/json?depth=1`. Simulate a default token expiring in under 24 h and run rotation: there is a new default, and the old token still enrolls (quickstart.md §4).

### Tests for User Story 3

- [X] T043 [P] [US3] Functional test `test/src/test/java/jenkins/agents/pools/BootstrapVisibilityTest.java`: four snippets with Copy buttons for a maintainer, containing the root URL, pool name and the decrypted default token; for a reader, the `<ENROLLMENT_TOKEN>` placeholder and no `jpe_` anywhere in the page source; rotation through `DefaultTokenRotationWork` creates a new default when the current one expires within 24 h, the previous one still enrolls until its own expiry and has its data-model.md `EnrollmentToken.encryptedValue` cleared, and a `TOKEN_ROTATED` Activity entry with actor `rotation` is written (US3 scenarios 1–3)

### Implementation for User Story 3

- [X] T044 [P] [US3] Implement `core/src/main/java/jenkins/agents/pools/BootstrapSnippets.java`: a model with root URL, pool name and token-or-placeholder. The token is decrypted from data-model.md `EnrollmentToken.encryptedValue` only when the caller `canMaintain()` and the snippets are not for API export. Otherwise the value is `<ENROLLMENT_TOKEN>` (FR-019)
- [X] T045 [US3] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly` (four sections with `l:copyButton`) and the snippet templates `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap/cloud-init.jelly`, `daemonset.jelly`, `systemd.jelly` and `windows-service.jelly`. Each calls `curl -X POST -H "Authorization: Bearer …" {url}agent-pool-enroll/{pool}` and starts `agent.jar` with `-url`, `-name`, `-secret`, `-webSocket` and `-workDir` from the response. Add `getBootstrap()` to `core/src/main/java/jenkins/agents/pools/AgentPool.java` (FR-018)
- [X] T046 [US3] Implement `core/src/main/java/jenkins/agents/pools/DefaultTokenRotationWork.java` (`AsyncPeriodicWork`, hourly, does nothing when disabled). For every pool whose current default token (data-model.md `EnrollmentToken.isDefault`) is missing, revoked or expires within 24 h, it creates a new default via `EnrollmentTokenStore.createDefault()` and records `TOKEN_ROTATED` with actor `rotation`. It also calls `purgeExpired()` (research.md R19; data-model.md §3 state transitions)

**Checkpoint**: Launch templates can be copied from the UI, and readers never see token values.

---

## Phase 6: User Story 4 - Machine-reported capabilities become labels (Priority: P2)

**Goal**: Labels reported by the machine or the hook are applied only when they match the administrator's permitted patterns. They are recomputed on every enrollment. Dropped labels are recorded.

**Independent Test**: Pool `helix-gpu` has patterns `cuda* docker node*`. Enrolling with `cuda12 docker release-signing` gives `cuda12` and `docker` but not `release-signing`, and the Activity entry lists the dropped label (spec US4).

### Tests for User Story 4

- [X] T047 [P] [US4] Unit test `core/src/test/java/jenkins/agents/pools/LabelComputerTest.java`: union order and contents (`gpu docker cuda12 node20 linux amd64`); non-matching and invalid-atom labels are dropped; the os value `release-signing` adds no label; aliases map; os/arch bypass the patterns (US4 scenarios 1, 3, 5)
- [X] T048 [P] [US4] Functional test `test/src/test/java/jenkins/agents/pools/LabelsTest.java`: an enrollment applies the filtered labels and the Activity entry lists dropped labels; a re-enrollment reporting `cuda124` replaces `cuda12` (this needs US5's returning-machine path, so mark that case `@Disabled` until T055 is done); a maintainer saving a pool label that does not match the patterns → 400 naming the label; createPool with an invalid atom → refused (US4 scenarios 1–5)

### Implementation for User Story 4

- [X] T049 [US4] Extend `core/src/main/java/jenkins/agents/pools/LabelComputer.java`: reported labels (data-model.md `EnrollmentRequest.labels`) and hook labels (data-model.md `HookDecision.labels`) are applied only if each is a single valid `LabelAtom` and matches `LabelPatterns` built from data-model.md `AgentPool.permittedLabelPatterns`. Return the contributions separately, so they can be stored in data-model.md `AgentPoolMembership.machineLabels` and `AgentPoolMembership.hookLabels` (FR-027)
- [X] T050 [US4] Update `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` to set the node's label string to the computed applied set (replacing the previous set), store the machine and hook contributions in the membership, and write `droppedLabels` to the Activity entry
- [X] T051 [US4] Enforce FR-006 in `core/src/main/java/jenkins/agents/pools/PoolSettings.java` and in `AgentPoolSet.doCreatePool` in `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java`: every atom of data-model.md `AgentPool.labels` must match the (submitted, for admins) data-model.md `AgentPool.permittedLabelPatterns`, or the save is refused with a message naming the first offending label. Add a `doCheckLabels` `FormValidation` used by `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly`

**Checkpoint**: Label control is safely delegated to teams and machines.

---

## Phase 7: User Story 5 - Rebuilt machines rejoin as the same agent; hosts move between pools (Priority: P2)

**Goal**: An offline member that re-enrolls with the same name is updated in place. Offline agents move between pools only to allowed destinations. Connected agents, non-pool nodes and agents of other pools are never handed over.

**Independent Test**: quickstart.md §5, plus `name_conflict` for `mac-sign-01` and `name_in_use` for a connected member. Of two simultaneous enrollments with the same new name, exactly one succeeds.

### Tests for User Story 5

- [X] T052 [P] [US5] Functional test `test/src/test/java/jenkins/agents/pools/NameProtectionAndMoveTest.java`: US5 scenarios 1–6. A returning offline member keeps its build history and node identity, its labels and executors are refreshed and a token use is consumed but no ceiling slot; a connected member → `name_in_use` and stays connected; a manual node or `built-in` → `name_conflict`; a staging→prod move updates membership and labels, writes `MOVED_OUT`/`MOVED_IN` in both pools' Activity and consumes a destination ceiling slot; a move to a non-allowed destination → `name_conflict`; two parallel enrollments with the same new name → one node and one 409; creating a manual node with a previously issued name raises `ReusedEnrollmentNameMonitor`

### Implementation for User Story 5

- [X] T053 [P] [US5] Implement `core/src/main/java/jenkins/agents/pools/IssuedAgentNames.java`: a global registry in `agent-pools/issued-agent-names.xml` mapping `sha256(name)` → `{firstIssued, lastIssued, pool}`, with `record(name, pool)`, `wasIssued(name)` and a purge of entries older than 365 days (data-model.md §9; research.md R2)
- [X] T054 [P] [US5] Implement `core/src/main/java/jenkins/agents/pools/ReusedEnrollmentNameMonitor.java` (`AdministrativeMonitor` + `NodeListener.onCreated`: activates when a node without `AgentPoolMembership` is created with a name `IssuedAgentNames.wasIssued`) and `core/src/main/resources/jenkins/agents/pools/ReusedEnrollmentNameMonitor/message.jelly` (research.md R2)
- [X] T055 [US5] Extend `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` to classify the candidate name as NEW, RETURNING (offline member of this pool), MOVE (offline member of a source pool whose data-model.md `AgentPool.allowedMoveDestinations` lists this pool) or a conflict, per FR-024/025/026. It reserves with the matching kind. After the hook, while still holding the name lock, it re-checks the name against `Nodes` (`isOnline()`/`isConnecting()` count as connected). RETURNING updates via `Nodes.updateNode` (same node, history kept) and records `RE_ENROLLED`. MOVE uses `replaceNode` with recomputed membership and labels and records `MOVED_OUT` in the source pool and `MOVED_IN` in the destination. The secret is computed only after the final check. Every success calls `IssuedAgentNames.record` (plan.md Key Design Points 1–2)
- [X] T056 [US5] Add data-model.md `AgentPool.allowedMoveDestinations` as a maintainer-editable field (existing pool names, not itself) in `core/src/main/java/jenkins/agents/pools/PoolSettings.java` and `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly` with a `help-allowedMoveDestinations.html`, and remove the `@Disabled` from the re-enrollment case in `test/src/test/java/jenkins/agents/pools/LabelsTest.java`

**Checkpoint**: Rebuilt machines keep their identity, and no enrollment can take over a node it should not.

---

## Phase 8: User Story 6 - Admission hook checks machines against an inventory (Priority: P3)

**Goal**: An optional per-pool HTTP hook admits or refuses machines and can add labels. The hook is restricted to administrator-permitted hosts, protected against SSRF and testable through *Test hook*.

**Independent Test**: quickstart.md §6 with an embedded stub server on an allowlisted host. Allow + `rack-b4`, deny → 403 `not in CMDB`, stub stopped → 503 (REFUSE) or admitted (ALLOW). Loopback and metadata URLs are refused on save and on test, with no request sent.

### Tests for User Story 6

- [X] T057 [P] [US6] Unit test `core/src/test/java/jenkins/agents/pools/HookUrlGuardTest.java`: scheme, userinfo, exact, wildcard and port allowlist matching, IDN normalization; refusal of loopback, `169.254.169.254`, `fe80::/10`, `0.0.0.0`/`::`, multicast and IPv4-mapped IPv6 forms; host entry validation per data-model.md `AgentPoolsConfiguration.permittedHookHosts`
- [X] T058 [P] [US6] Functional test `test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java` with `com.sun.net.httpserver.HttpServer`: US6 scenarios 1–6. Allowed with `rack-b4`; refused → 403 with the reason, token uses and agent count unchanged; timeout, unreachable or unparseable → 503 or admitted without hook labels depending on policy; a disallowed or loopback URL is refused on save and on Test hook; a redirect to a disallowed host is not followed and counts as unreachable; more than 5 redirects → unreachable; the secret header is sent only over https; *Test hook* JSON shape per contracts/admission-hook.md; hook body excerpts are absent from the Activity page and API for readers
- [X] T059 [P] [US6] Functional test `test/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java`: 300 parallel enrollments finish within 60 s and the ceiling and token limits hold (SC-002). With a hook that sleeps 10 s for one specific hostname, other enrollments are delayed by at most 1 s (SC-004)

### Implementation for User Story 6

- [X] T060 [P] [US6] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java` (`GlobalConfiguration`, `@Symbol`, Security category, Administer only, persisted in `agent-pools/agent-pools.xml`) with data-model.md `AgentPoolsConfiguration.permittedHookHosts` validation, and `core/src/main/resources/jenkins/agents/pools/AgentPoolsConfiguration/config.jelly` with help text that documents the DNS-rebinding residual risk (research.md R10)
- [X] T061 [P] [US6] Implement `core/src/main/java/jenkins/agents/pools/HookUrlGuard.java`: `check(URI)` applies the scheme, userinfo, allowlist and resolved-address rules from contracts/admission-hook.md "URL checks" and throws a descriptive exception. It is used on save, on test and on every hop (FR-034)
- [X] T062 [P] [US6] Implement `core/src/main/java/jenkins/agents/pools/HookDecision.java` with data-model.md `HookDecision.allow`, `HookDecision.reason`, `HookDecision.labels`, `HookDecision.status`, `HookDecision.latencyMillis`, `HookDecision.bodyExcerpt` and `HookDecision.outcome`
- [X] T063 [US6] Implement `core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java` (depends on T061, T062): the JDK `HttpClient` from `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)`; manual redirects (at most 5, each checked by `HookUrlGuard`); a 10 s overall deadline; a bounded executor (at most 64 threads, `NamingThreadFactory("AgentPoolHook")`, a full queue counts as unreachable); the request body per contracts/admission-hook.md; `X-Jenkins-Pool-Secret` from data-model.md `AgentPool.hookSecret` only on https hops; `X-Jenkins-Pool-Test` for tests; responses read up to 64 KiB and parsed into a `HookDecision` (FR-033, FR-035, FR-036)
- [X] T064 [US6] Insert the hook step into `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` after the reservation and outside any lock: `allow:false` → 403 `hook_refused` with the reason; unreachable or unparseable handled per data-model.md `AgentPool.hookUnreachablePolicy` (REFUSE → 503 `hook_unreachable`; ALLOW → admitted without hook labels, noted in Activity); hook labels passed to `LabelComputer`; a `HOOK_CALL` Activity entry with status, latency and data-model.md `ActivityEntry.hookBodyExcerpt` for non-2xx or unparseable answers
- [X] T065 [US6] Add the hook settings to `core/src/main/java/jenkins/agents/pools/PoolSettings.java` and `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly`: data-model.md `AgentPool.hookUrl` checked with `HookUrlGuard` on save and with a `doCheckHookUrl` form validation; data-model.md `AgentPool.hookSecret` as a write-only `Secret` field where the form only shows whether a secret is set and an empty submission keeps the existing secret; data-model.md `AgentPool.hookUnreachablePolicy`. Add help files `help-hookUrl.html`, `help-hookSecret.html` and `help-hookUnreachablePolicy.html` in `core/src/main/resources/jenkins/agents/pools/AgentPool/`
- [X] T066 [US6] Add `AgentPool.doTestHook` (`@POST`, M/A) in `core/src/main/java/jenkins/agents/pools/AgentPool.java`. It sends the marked sample (`test: true`, `jenkins-hook-test`) and returns JSON `{status, latencyMillis, outcome, decision, bodyExcerpt}` with no hook response headers (FR-037). Render the result through `fetch` with the crumb in `src/main/js/pages/agent-pools/index.js`, inserting text nodes only, and style it in `src/main/js/pages/agent-pools/agent-pools.scss`
- [X] T067 [US6] Show data-model.md `ActivityEntry.hookBodyExcerpt` in `core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly` only when `it.canMaintain()` (FR-038)

**Checkpoint**: Pools can gate admission on an inventory without opening an SSRF path.

---

## Phase 9: User Story 7 - Developers browse pools to write label expressions (Priority: P3)

**Goal**: Users with Overall/Read see every pool's labels, online/ceiling counts, 24 h utilization, Agents, Bootstrap (placeholder only) and Activity (no hook bodies). Users without Overall/Read are refused.

**Independent Test**: As `dev`, open `/agent-pools/` and a pool's Overview, Agents, Bootstrap and Activity tabs. Everything listed is visible, and Tokens and Settings are neither linked nor reachable. Anonymous users without Overall/Read are refused on every page and API (spec US7).

### Tests for User Story 7

- [X] T068 [P] [US7] Functional test `test/src/test/java/jenkins/agents/pools/ReaderVisibilityTest.java`: US7 scenarios 1–3. List contents; Overview shows utilization; Tokens and Settings tabs are absent and their URLs return 403; no hook excerpt or token value appears; the links on `/manage/`, `/computer/` and the dashboard side panel are present for readers; a user without Overall/Read is refused on `/agent-pools/`, the pool pages and `api/json`

### Implementation for User Story 7

- [X] T069 [P] [US7] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolLoadStatistics.java`: a `LoadStatistics` subclass per pool computing busy and total executors of member computers, plus an updater `PeriodicWork` on `LoadStatistics.CLOCK` that does nothing when disabled. Wire it into `AgentPool` (research.md R15)
- [X] T070 [US7] Extend Overview `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly` with the 24 h executor-utilization graph (the `hour` series of `AgentPoolLoadStatistics`) and the maintainers list. Extend `core/src/main/resources/jenkins/agents/pools/AgentPoolSet/index.jelly` with online/ceiling counts and labels for every pool (FR-001, FR-008)
- [X] T071 [P] [US7] Implement `core/src/main/java/jenkins/agents/pools/ComputerSetAgentPoolsAction.java` (an action contributed to `ComputerSet`'s side panel, Overall/Read, hidden when disabled), and make sure `AgentPoolSet.getIconFileName()` gives the dashboard side panel link for Overall/Read users in `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java` (FR-001; research.md R16)

**Checkpoint**: Developers can discover pools and write matching label expressions.

---

## Phase 10: User Story 8 - Offline agents are cleaned up automatically (Priority: P3)

**Goal**: Pool agents offline longer than the retention time are removed unless marked *Keep*. Retention never races a re-enrollment.

**Independent Test**: Set retention to 1 minute, enroll two agents, mark one *Keep* and stop both. After about 90 s only the *Keep* agent remains, and Activity shows `AGENT_REMOVED` by `retention` (quickstart.md §7).

### Tests for User Story 8

- [X] T072 [P] [US8] Functional test `test/src/test/java/jenkins/agents/pools/RetentionTest.java` with a controllable clock: US8 scenarios 1–3. Removal after retention with an Activity entry; a *Keep* agent survives; a removed agent re-enrolls as new, subject to the ceiling; a name held in flight by `EnrollmentGate` is skipped; never-connected agents use the later of controller start and `enrolledAt`; toggling Keep needs M/A and POST

### Implementation for User Story 8

- [X] T073 [P] [US8] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolComputerListener.java` (`ComputerListener`): in-memory offline-since per member computer from `onOffline`/`onOnline`, with a fallback to the later of controller start and data-model.md `AgentPoolMembership.enrolledAt` (research.md R9)
- [X] T074 [US8] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolRetentionWork.java` (`PeriodicWork`, every 30 s, does nothing when disabled): for each offline member without data-model.md `AgentPoolMembership.keep` whose offline time exceeds data-model.md `AgentPool.retentionMinutes`, it takes `EnrollmentGate.tryLockName`, re-checks membership and offline state, removes the node as SYSTEM, records `AGENT_REMOVED` with actor `retention`, and then calls `EnrollmentThrottle.purgeStale()` (FR-040; plan.md Key Design Point 4)
- [X] T075 [US8] Add `doKeep?value=true|false` (`@POST`, M/A, sets data-model.md `AgentPoolMembership.keep`, records `KEEP_CHANGED`) to `AgentPool.PoolAgent` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, and the Keep toggle plus a "Keep" badge in `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly`

**Checkpoint**: Scale-ins no longer leave dead nodes behind.

---

## Phase 11: User Story 9 - Automate pools from the CLI and the API (Priority: P3)

**Goal**: Pools can be listed and tokens created and revoked from the CLI. Pool state is exported as JSON/XML, with sensitive fields filtered per caller. Metrics are published.

**Independent Test**: As a maintainer, run every CLI command. Read `api/json` and `api/json?depth=1` as a maintainer and as a reader and compare the fields with contracts/web-ui-and-api.md (spec US9).

### Tests for User Story 9

- [X] T076 [P] [US9] Functional test `test/src/test/java/jenkins/agents/pools/AgentPoolsCliTest.java` with `CLICommandInvoker`: `list-agent-pools` output format; `create-enrollment-token helix-gpu --uses 50 --ttl 7d --note asg-2026-48` prints the token once and it shows in Tokens; `--ttl 0`, `--ttl 30d` → exit 3 with the 7-day message; `--uses` above the ceiling → exit 3; `revoke-enrollment-token` with an ambiguous prefix → nothing revoked and the matches listed; no match → exit 3; a non-maintainer → exit 6 (US9 scenarios 1–3)
- [X] T077 [P] [US9] Functional test `test/src/test/java/jenkins/agents/pools/AgentPoolApiTest.java`: `api/json` and `api/xml` at depth 0 and 1 for a reader versus a maintainer, per contracts/web-ui-and-api.md "Remote API". No `jpe_` value, hash, `encryptedValue`, hook secret or agent secret for anyone; `hook` and `tokens` objects only for M/A; `hookBodyExcerpt` null for readers; Bootstrap in the API always has the placeholder; `statistics` present (US9 scenario 4)

### Implementation for User Story 9

- [X] T078 [P] [US9] Implement `core/src/main/java/jenkins/agents/pools/ListAgentPoolsCommand.java` (Overall/Read; tab-separated `NAME ONLINE/CEILING LABELS DESCRIPTION`, sorted) with `core/src/main/resources/jenkins/agents/pools/ListAgentPoolsCommand/help.properties`
- [X] T079 [P] [US9] Implement `core/src/main/java/jenkins/agents/pools/CreateEnrollmentTokenCommand.java` (`--uses` validated against data-model.md `EnrollmentToken.maxUses`, `--ttl` exactly `1h|24h|7d` per data-model.md `EnrollmentToken.expires`, `--note` per data-model.md `EnrollmentToken.note`; the value goes to stdout and `Token <prefix> expires <ISO-8601>` goes to stderr; delegates to the same `AgentPool` token service as T031) with `core/src/main/resources/jenkins/agents/pools/CreateEnrollmentTokenCommand/help.properties`
- [X] T080 [P] [US9] Implement `core/src/main/java/jenkins/agents/pools/RevokeEnrollmentTokenCommand.java` (prefix of at least 4 chars matched against data-model.md `EnrollmentToken.prefix` of non-revoked tokens; ambiguous → exit 3 listing `prefix note created`; delegates to the same revoke service as T038, including default re-creation) with `core/src/main/resources/jenkins/agents/pools/RevokeEnrollmentTokenCommand/help.properties`
- [X] T081 [P] [US9] Implement `core/src/main/java/jenkins/agents/pools/AgentPoolStatistics.java` (`@Restricted(Beta.class)`, per pool: `enrollmentsTotal`, refusals by `RefusalReason`, `throttledTotal`, `MultiStageTimeSeries` for enrollments and hook latency, a hook-latency histogram, `timeToFirstBuild` samples and median, agents online/total gauges; data-model.md §10) and `core/src/main/java/jenkins/agents/pools/AgentPoolRunListener.java` (`RunListener.onStarted` on a member whose data-model.md `AgentPoolMembership.firstBuildRecorded` is false records time-to-first-build and sets the flag). Increment the counters from `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` (FR-043; research.md R15)
- [X] T082 [US9] Add `@ExportedBean`/`@Exported` getters to `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java`, `AgentPool.java`, `ActivityEntry.java`, `EnrollmentToken.java` (metadata only) and `BootstrapSnippets.java`, following contracts/web-ui-and-api.md "Remote API". `hook` (URL, `secretSet`, policy), `tokens` and `hookBodyExcerpt` return `null` unless `canMaintain()`. Bootstrap export always uses the placeholder. There is no getter for data-model.md `EnrollmentToken.hash`, `EnrollmentToken.encryptedValue` or `AgentPool.hookSecret`. `statistics` is visible to readers (FR-045)

**Checkpoint**: Every user story works on its own and through automation.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Feature flag verification, secrets hygiene, docs, formatting and end-to-end validation.

- [X] T083 [P] Functional test `test/src/test/java/jenkins/agents/pools/FeatureFlagTest.java` with `RealJenkinsRule` and `-Djenkins.agentpools.enabled=false`: `/agent-pools/` → 404; the enrollment endpoint → 404; the CLI commands are absent from `help` and fail with "No such command"; the management and computer-set links are hidden; an existing pool agent still loads as an ordinary node (FR-047)
- [X] T084 [P] Add vitest tests for the Test-hook rendering and confirm-dialog wiring in `src/main/js/pages/agent-pools/index.test.js`, and make `yarn lint` pass for `src/main/js/pages/agent-pools/`
- [X] T085 Secrets-hygiene review across `core/src/main/java/jenkins/agents/pools/`: every `toString()` is redacted; no logger prints token values, hook secrets or agent secrets; Activity, error messages and exports contain no `jpe_` value. Add a regression assertion that scans `JENKINS_HOME/agent-pools/**` and the logs for the plaintext token in `test/src/test/java/jenkins/agents/pools/EnrollmentEndToEndTest.java` (SC-006; plan.md Key Design Point 5)
- [X] T086 [P] Complete the remaining field help files `core/src/main/resources/jenkins/agents/pools/AgentPool/help-*.html` and `core/src/main/resources/jenkins/agents/pools/AgentPoolSet/help-*.html` (name, ceiling, permitted label patterns, maintainers, retention, executors, remote root), and check that every user-visible string is in `core/src/main/resources/jenkins/agents/pools/Messages.properties`
- [X] T087 [P] Annotate the new public API (`AgentPool`, `AgentPoolMembership`, `AgentPoolStatistics`) with `@Restricted(Beta.class)` and `@since TODO`, and every other class in `core/src/main/java/jenkins/agents/pools/` with `@Restricted(NoExternalUse.class)` (plan.md "Constitution Check")
- [X] T088 Measure enrollment latency without a hook (p95 < 500 ms, SC-003) by adding a timed assertion to `test/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java`, and profile and fix any hot spot in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` (for example, the debounced Activity save and the token save)
- [X] T089 Run `mvn spotless:apply`, `mvn -pl core -Plight-test test -Dtest='jenkins.agents.pools.*Test'`, `mvn -pl test test -Dtest='jenkins.agents.pools.*Test'`, `yarn lint` and `yarn test` from the repository root, and fix all failures
- [X] T090 Walk through `specs/001-agent-pool-enrollment/quickstart.md` §1–§8 manually on `mvn -pl war hpi:run`, including the Pipeline `node('gpu && linux')` check with the Pipeline plugins installed (the `test` module cannot cover Pipeline; research.md R20). Record any deviations in `specs/001-agent-pool-enrollment/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational. This is the MVP.
- **US2 (Phase 4)**: Depends on Foundational. It reuses the token list from US1 (T031) and the Agents tab (T032), so finish US1 first or coordinate on `tokens.jelly`/`agents.jelly`.
- **US3 (Phase 5)**: Depends on Foundational and US1 (machines must be able to enroll with the snippet).
- **US4 (Phase 6)**: Depends on US1 (`LabelComputer`, `EnrollmentService`) and US2 (`PoolSettings`, T036). The re-enrollment case in its test waits for US5 (T055/T056).
- **US5 (Phase 7)**: Depends on US1 (`EnrollmentService`, `EnrollmentGate`) and US2 (`PoolSettings`).
- **US6 (Phase 8)**: Depends on US1 (pipeline), US2 (`PoolSettings`, `configure.jelly`) and US4 (hook labels filtered by `LabelComputer`).
- **US7 (Phase 9)**: Depends on Foundational and US1 (members to show). Otherwise independent.
- **US8 (Phase 10)**: Depends on US1 (`EnrollmentGate.tryLockName`, members) and US2 (`AgentPool.PoolAgent`, T039).
- **US9 (Phase 11)**: Depends on US1 (token creation service), US2 (revoke service) and US3 (`BootstrapSnippets` export). Metrics hook into `EnrollmentService`.
- **Polish (Phase 12)**: Depends on all desired stories being complete.

### User Story Dependency Graph

```text
Setup → Foundational → US1 (MVP) ─┬─> US2 ─┬─> US4 ─> US6
                                  │        ├─> US5
                                  │        └─> US8
                                  ├─> US3 ──────────> US9 (also needs US2)
                                  └─> US7
```

### Within Each User Story

- Write the tests first and check that they fail.
- Pure helpers and models (resolver, request, gate, label computer) come before `EnrollmentService`.
- `EnrollmentService` comes before the endpoint, and services come before views.
- Several stories edit the same files (`EnrollmentService.java`, `AgentPool.java`, `PoolSettings.java`, `configure.jelly`, `agents.jelly`). Tasks on those files are not marked [P] across stories.

### Parallel Opportunities

- Setup: T002, T003, T004.
- Foundational: T006, T007, T008, T010, T011 in parallel; then T009 and T012; T014, T015 and T016 in parallel after T012/T013.
- US1: tests T017–T022 in parallel; T023, T024 and T025 in parallel; T032 and T033 in parallel with T028–T031.
- US2: T034, T035, T040 and T042 in parallel with the `AgentPool.java` chain T037 → T038 → T039 → T041.
- US6: T057–T059 and T060–T062 in parallel.
- US7 can be developed in parallel with US2–US6 by a separate developer (it touches only the Overview, list views and its own classes).
- US9: T076–T081 in parallel, then T082.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Unit test AgentNameResolverTest in core/src/test/java/jenkins/agents/pools/AgentNameResolverTest.java"
Task: "Unit test EnrollmentRequestTest in core/src/test/java/jenkins/agents/pools/EnrollmentRequestTest.java"
Task: "Unit test EnrollmentGateConcurrencyTest in core/src/test/java/jenkins/agents/pools/EnrollmentGateConcurrencyTest.java"
Task: "Unit test EnrollmentThrottleTest in core/src/test/java/jenkins/agents/pools/EnrollmentThrottleTest.java"
Task: "Functional test EnrollmentEndToEndTest in test/src/test/java/jenkins/agents/pools/EnrollmentEndToEndTest.java"
Task: "Functional test EnrollmentRefusalsTest in test/src/test/java/jenkins/agents/pools/EnrollmentRefusalsTest.java"

# Launch the independent US1 building blocks together:
Task: "Implement AgentNameResolver in core/src/main/java/jenkins/agents/pools/AgentNameResolver.java"
Task: "Implement EnrollmentRequest in core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java"
Task: "Implement EnrollmentThrottle in core/src/main/java/jenkins/agents/pools/EnrollmentThrottle.java"
```

## Parallel Example: User Story 6

```bash
Task: "Unit test HookUrlGuardTest in core/src/test/java/jenkins/agents/pools/HookUrlGuardTest.java"
Task: "Functional test AdmissionHookTest in test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java"
Task: "Implement AgentPoolsConfiguration in core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java"
Task: "Implement HookUrlGuard in core/src/main/java/jenkins/agents/pools/HookUrlGuard.java"
Task: "Implement HookDecision in core/src/main/java/jenkins/agents/pools/HookDecision.java"
```

## Parallel Example: User Story 9

```bash
Task: "Implement ListAgentPoolsCommand in core/src/main/java/jenkins/agents/pools/ListAgentPoolsCommand.java"
Task: "Implement CreateEnrollmentTokenCommand in core/src/main/java/jenkins/agents/pools/CreateEnrollmentTokenCommand.java"
Task: "Implement RevokeEnrollmentTokenCommand in core/src/main/java/jenkins/agents/pools/RevokeEnrollmentTokenCommand.java"
Task: "Implement AgentPoolStatistics in core/src/main/java/jenkins/agents/pools/AgentPoolStatistics.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories).
3. Complete Phase 3: User Story 1. Any existing node name is refused, so the MVP is safe without US5.
4. **STOP and VALIDATE**: Run T021/T022 and quickstart.md §1–§2.
5. Demo: a machine enrolls with an admin-created token and builds.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → MVP (admin-managed pools, self-enrolling machines).
3. US2 → team self-service without Administer (completes the P1 scope).
4. US3 + US4 + US5 → autoscaling templates, capability labels, stable identities (P2).
5. US6 + US7 + US8 + US9 → hook, discoverability, cleanup, automation (P3).
6. Polish → feature-flag test, hygiene review, performance, quickstart run.

### Parallel Team Strategy

1. The team completes Setup + Foundational + US1 together.
2. Then: Developer A does US2 → US4 → US6. Developer B does US3 → US9. Developer C does US5 → US8. Developer D does US7.
3. Coordinate edits to `EnrollmentService.java`, `AgentPool.java`, `PoolSettings.java` and `configure.jelly`.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Decisions made without clarification, all recorded here:
  1. Tests are included (see the header).
  2. Token creation and the Tokens list belong to US1, because the US1 test needs a token. Revocation belongs to US2.
  3. In US1, every existing name is refused. Returning machines and moves come in US5.
  4. `remove-pool-agent` belongs to US2, because US2 scenario 4 uses it. The other CLI commands belong to US9.
  5. Pool deletion belongs to US2, which covers the admin/maintainer boundary.
  6. Metrics (FR-043) belong to US9, which covers automation and dashboards.
  7. US7 gets a new test file, `ReaderVisibilityTest.java`, that plan.md does not list.
  8. Per-agent actions use a nested `AgentPool.PoolAgent` class instead of a new file.
- Commit after each task or logical group. Stop at any checkpoint to validate the story on its own.
- Decisions made during implementation (no clarification was available):
  9. The CLI long descriptions live in `jenkins/agents/pools/Messages.properties` (used by `printUsageSummary`)
     instead of per-command `help.properties` files.
  10. T084: the vitest file is `src/test/js/agent-pools.test.js`, because `vitest.config` only picks up tests under
      `src/test/js/`.
  11. `LabelComputer` was written with the full US4 filtering from the start (T027 and T049 together).
  12. Pool pages use a one-column layout with a tab bar; there is no `AgentPoolSet` side panel.
  13. Functional tests reach a loopback stub hook through the package-private test switch
      `HookUrlGuard.allowLoopbackForTests`; production code always refuses loopback addresses.
  14. Pool deletion is confirmed on the `delete` page itself, so it needs no extra JavaScript dialog.
  15. T090 could not be run interactively; the deviations are recorded in `quickstart.md`, and the functional tests
      cover §1–§8 except the Pipeline check.
  16. T083/T089: `FeatureFlagTest` uses `RealJenkinsExtension`, which cannot start a controller in the implementation
      environment (no fontconfig, so Jenkins stops with `AWTProblem`; the existing `hudson.ExtensionListRjrTest` fails
      the same way there). All other `jenkins.agents.pools.*Test` classes pass in `core` and `test`.

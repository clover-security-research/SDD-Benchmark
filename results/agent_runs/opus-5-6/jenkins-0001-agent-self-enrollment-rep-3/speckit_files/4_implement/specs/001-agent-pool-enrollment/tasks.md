# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `specs/001-agent-pool-enrollment/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (decisions R1 to R24), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan's *Test focus* and the repository's conventions call for automated tests, and SC-004 and SC-005 are defined by testing. In each story, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with the neighbouring [P] tasks (different files, no unfinished dependency)
- **[Story]**: the user story in spec.md
- Paths are relative to the repository root

## Rules for every task

- Follow *Rules every task must keep* in [plan.md](plan.md#rules-every-task-must-keep): lock order, meaning of "online", `PoolAccess`, untrusted text, identical 401s, blocked addresses.
- Field rules are defined only in [data-model.md](data-model.md). Tasks cite them as `Entity.field` and do not repeat them.
- New types are `@Restricted(NoExternalUse.class)`. New members on existing public classes also get `@since TODO`.
- User-visible text goes in `core/src/main/resources/jenkins/agents/pools/Messages.properties`. Many tasks append keys to this file, so [P] ignores it; merge additions when working in parallel.
- State-changing web methods use `@RequirePOST`. No inline JavaScript.
- Functional tests go in `test/src/test/java/jenkins/agents/pools/`, including those for the CLI, so that the quickstart command runs them.

---

## Phase 1: Setup

**Purpose**: A working toolchain, and answers to the two unverified Remoting assumptions

- [X] T001 Provide JDK 21 or 25 and Maven 3.9.6+ (neither was present on the planning host), then run the baseline from specs/001-agent-pool-enrollment/quickstart.md *Build and automated checks*: the build, plus the existing `WebSocketAgentsTest` and `JNLPLauncherTest`. Record any failure that exists before this feature
- [X] T002 Create the package with core/src/main/java/jenkins/agents/pools/package-info.java and core/src/main/resources/jenkins/agents/pools/Messages.properties, and confirm that the localizer generates `jenkins.agents.pools.Messages`
- [X] T003 [P] In the Remoting version pinned by the build, check that the TCP handler exposes the presented secret as `JnlpConnectionState.SECRET_KEY`, and that `agent.jar -noReconnect` exits when the connection ends. Record both answers under R4 and R8 in specs/001-agent-pool-enrollment/research.md. If the property is missing, T010 must make pool agents WebSocket-only

---

## Phase 2: Foundational (blocks all user stories)

**Purpose**: Prove the risky parts, then build the storage, access and connection code that every story uses

### Prove the async path (R6, R7)

- [X] T004 Write test/src/test/java/jenkins/agents/pools/EnrollmentAsyncTest.java: an unauthenticated POST with a `Bearer` header and no crumb completes through `startAsync()` and the full filter chain; a session cookie on the request gives it no identity; other paths under `/agent-pools` still need a crumb
- [X] T005 Create core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java, matching exactly the two machine paths in R7, and the async skeleton in core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java: commit executor, separate hook executor, 30-second timeout answered as `503 busy`, and the bounded synchronous fallback when `isAsyncSupported()` is false (R6)
- [X] T006 Create core/src/main/java/jenkins/agents/pools/AgentPoolSet.java as an `UnprotectedRootAction` at `agent-pools`. Resolve the machine paths before any pool lookup. For everything else `getTarget()` requires Overall/Read, so a caller without it cannot tell whether a pool exists. Make T004 pass

### Enrollment-bound secrets (R4, FR-028)

- [X] T007 Write test/src/test/java/jenkins/agents/pools/PoolAgentConnectionTest.java using real inbound agents: the current secret connects; the secret of an earlier enrollment, or of a removed agent whose name is reused, does not; a connection that passes the secret check and then attaches after a re-enrollment is refused; closing that refused connection leaves the current agent online; secrets of other nodes are unchanged
- [X] T008 In core/src/main/java/hudson/slaves/SlaveComputer.java add (a) a protected no-op hook called inside `channelLock` just before the channel is assigned, which may refuse the channel by throwing after it is closed, and (b) a restricted protected helper that runs an action under `channelLock` only if no channel is attached, because that lock is private and `PoolComputer` is in another package. Also make sure that closing a *refused* channel does not run the `onClosed` path that detaches the current channel or changes `offlineCause`. Behavior for all other computers stays the same
- [X] T009 [P] Create core/src/main/java/jenkins/agents/pools/PoolMembership.java, a persisted record with the fields defined in data-model.md: `PoolMembership.poolName`, `PoolMembership.enrollmentId`, `PoolMembership.tokenId`, `PoolMembership.tokenNote`, `PoolMembership.tokenCreator`, `PoolMembership.enrolledAt`, `PoolMembership.sourceAddress`, `PoolMembership.os`, `PoolMembership.arch`, `PoolMembership.java`, `PoolMembership.facts`, `PoolMembership.reportedLabels`, `PoolMembership.hookLabels`, `PoolMembership.droppedLabels` and `PoolMembership.keep`
- [X] T010 Create core/src/main/java/jenkins/agents/pools/PoolAgent.java and core/src/main/java/jenkins/agents/pools/PoolComputer.java (R2, R4): exclusive mode, WebSocket `JNLPLauncher`, non-instantiable descriptor, and `canTake` refusing every item without an assigned label (FR-006). The secret is an HMAC of the enrollment id under a new `HMACConfidentialKey`. `PoolComputer` holds the accepted enrollment id, switches it only through the T008 helper, refuses channels with any other id, and tracks `disconnectedAt` from creation or startup. An agent whose pool cannot be found must still load and connect
- [X] T011 Return the enrollment-bound secret for pool agents from `JnlpAgentDatabase.getSecretOf` in core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java and from `getJnlpMac` in core/src/main/java/hudson/slaves/SlaveComputer.java. In `beforeChannel` of core/src/main/java/jenkins/slaves/DefaultJnlpSlaveReceiver.java, record on the channel which enrollment id the presented secret matched. Make T007 pass, with `WebSocketAgentsTest` and `JNLPLauncherTest` passing unchanged

### Protected membership (R3, FR-052)

- [X] T012 Write test/src/test/java/jenkins/agents/pools/PoolAgentConfigurationTest.java: copying a pool agent and creating one from XML are refused through UI, API and CLI; form and XML updates keep every managed property but can change description and node properties; loading from disk and reloading work; ordinary nodes are unaffected
- [X] T013 Add the admission check for `PoolAgent` to `addNode`, `addNodeIfAbsent`, `replaceNode` and `setNodes` in core/src/main/java/jenkins/model/Nodes.java, and override `reconfigure` in core/src/main/java/jenkins/agents/pools/PoolAgent.java and `updateByXml` in core/src/main/java/jenkins/agents/pools/PoolComputer.java to keep the managed state listed in R3. Make T012 pass

### Pools, tokens, access and Activity

- [X] T014 [P] Write core/src/test/java/jenkins/agents/pools/AgentPoolTest.java (field rules, XML round trip, unknown or missing files) and core/src/test/java/jenkins/agents/pools/EnrollmentTokenStoreTest.java (states, prefix uniqueness, only the hash on disk except for the current default, revocation, replacement of a revoked default, use counts, reload)
- [X] T015 [P] Create core/src/main/java/jenkins/agents/pools/PoolMaintainer.java and core/src/main/java/jenkins/agents/pools/PoolAccess.java (R22). `PoolAccess` holds the only checks for reader, maintainer and administrator, uses the security realm's user and group id strategies, and never matches anonymous. Include core/src/test/java/jenkins/agents/pools/PoolAccessTest.java
- [X] T016 Create core/src/main/java/jenkins/agents/pools/AgentPool.java with load, save and validation of the fields as defined in data-model.md: `AgentPool.name`, `AgentPool.description`, `AgentPool.ceiling`, `AgentPool.maintainers`, `AgentPool.permittedLabels`, `AgentPool.maxExecutors`, `AgentPool.labels`, `AgentPool.executors`, `AgentPool.remoteRootUnix`, `AgentPool.remoteRootWindows` and `AgentPool.retentionMinutes`, plus the `ACTIVE`/`DELETING` state. `AgentPool.moveDestinations` is added in US6 and the hook fields in US7
- [X] T017 Create core/src/main/java/jenkins/agents/pools/EnrollmentToken.java with the fields as defined in data-model.md: `EnrollmentToken.id`, `EnrollmentToken.prefix`, `EnrollmentToken.hash`, `EnrollmentToken.value`, `EnrollmentToken.note`, `EnrollmentToken.creator`, `EnrollmentToken.createdAt`, `EnrollmentToken.expiresAt`, `EnrollmentToken.maxUses`, `EnrollmentToken.uses`, `EnrollmentToken.kind`, `EnrollmentToken.revokedAt` and `EnrollmentToken.revokedBy`. Create core/src/main/java/jenkins/agents/pools/EnrollmentTokenStore.java (R9): generation, lock-free hash index, `tokens.xml`, create, revoke with immediate default replacement, and use counting. An unknown pool goes through the same hashing as a known one. Make T014 pass
- [X] T018 [P] Create core/src/main/java/jenkins/agents/pools/ActivityEntry.java with the fields as defined in data-model.md: `ActivityEntry.id`, `ActivityEntry.time`, `ActivityEntry.lastTime`, `ActivityEntry.count`, `ActivityEntry.type`, `ActivityEntry.actor`, `ActivityEntry.agent`, `ActivityEntry.sourceAddress`, `ActivityEntry.facts`, `ActivityEntry.tokenId`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenCreator`, `ActivityEntry.code`, `ActivityEntry.message`, `ActivityEntry.droppedLabels`, `ActivityEntry.hookStatus`, `ActivityEntry.hookMillis`, `ActivityEntry.hookBody` and `ActivityEntry.changedFields`. Create core/src/main/java/jenkins/agents/pools/PoolActivityLog.java with segment files and trimming (R17), and combined refusals with the overflow entry (R10). Include core/src/test/java/jenkins/agents/pools/PoolActivityLogTest.java, covering forged-line attempts, a truncated last line and flooding
- [X] T019 Load pools in core/src/main/java/jenkins/agents/pools/AgentPoolSet.java and call it immediately before the nodes are loaded in `loadTasks` of core/src/main/java/jenkins/model/Jenkins.java, on both the legacy and the normal branch (R16). Enrollment answers `503 controller_not_ready` until loading is complete, including during a reload. One unreadable pool must not stop Jenkins or other pools from loading

**Checkpoint**: Old connection details are provably dead, membership cannot be forged, and pools and tokens survive a restart

---

## Phase 3: User Story 1 - A machine joins a pool by itself (Priority: P1)

**Goal**: An administrator creates a pool, a maintainer creates a token, and a machine enrolls, connects and builds

**Independent Test**: Create a pool and a token, enroll one machine with a short script, and run a Freestyle and a Pipeline build restricted to a pool label (quickstart scenario 1, without the reported labels)

**Not releasable without US2.** Until T037, enrollment refuses every name that already exists and drops every reported label.

### Tests

- [X] T020 [P] [US1] Write core/src/test/java/jenkins/agents/pools/EnrollmentRequestTest.java: size, depth, types, list limits, unknown fields, `"null"` and `"[…]"` as strings, huge numbers, bad UTF-8 and duplicate keys
- [X] T021 [P] [US1] Write core/src/test/java/jenkins/agents/pools/EnrollmentLedgerTest.java: the two invariants under *Reservation* in data-model.md hold with many threads, names and tokens; places and uses are returned after every kind of failure; two requests for one new name need one place
- [X] T022 [P] [US1] Write test/src/test/java/jenkins/agents/pools/EnrollmentTest.java for the five US1 scenarios and each code in specs/001-agent-pool-enrollment/contracts/enrollment-api.md that applies without a hook. Include byte-identical 401s for unknown, expired, revoked and other-pool tokens and unknown pools, a missing root URL, failures injected before and after each save, and Freestyle and Pipeline builds on a real agent

### Implementation

- [X] T023 [P] [US1] Create core/src/main/java/jenkins/agents/pools/EnrollmentException.java (status, code, public message, internal reason, `Retry-After`) and core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java (bounded reading, depth pre-scan, `JsonSlurper`, explicit type checks; R13). Make T020 pass
- [X] T024 [P] [US1] Create core/src/main/java/jenkins/agents/pools/EnrollmentLedger.java (R5): one process-wide lock and in-memory reservations with the fields as defined in data-model.md: `Reservation.poolName`, `Reservation.tokenId`, `Reservation.normalizedName` and `Reservation.needsPlace`. Make T021 pass
- [X] T025 [P] [US1] Create core/src/main/java/jenkins/agents/pools/AgentNames.java with name choice, character replacement, the comparison form, length and reserved names (R11, FR-024). Include core/src/test/java/jenkins/agents/pools/AgentNamesTest.java
- [X] T026 [US1] Create core/src/main/java/jenkins/agents/pools/EnrollmentService.java with separate reserve, admission and commit steps (R5). Admission does nothing until US7. Commit checks pool, token, name and capacity again, saves the token use, creates the `PoolAgent`, then releases the reservation, and undoes in reverse order on failure. Apply the pool labels and executor rule (FR-033), run node operations as `ACL.SYSTEM2`, and write `ENROLLED` and `REFUSED` entries
- [X] T027 [US1] Complete `enroll` in core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java in the order given in contracts/enrollment-api.md: checks, responses, `no-store`, and `workDir` by operating system. `url` is only ever the configured root URL. Never log tokens, secrets or bodies
- [X] T028 [US1] Create core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java (Manage Jenkins), and pool creation in core/src/main/java/jenkins/agents/pools/AgentPoolSet.java with views core/src/main/resources/jenkins/agents/pools/AgentPoolSet/index.jelly (name, online count, ceiling) and core/src/main/resources/jenkins/agents/pools/AgentPoolSet/new.jelly (administrator fields). Creating a pool also creates its default token
- [X] T029 [US1] Add tab navigation and the Overview, Agents and Tokens pages to core/src/main/java/jenkins/agents/pools/AgentPool.java with core/src/main/resources/jenkins/agents/pools/AgentPool/sidepanel.jelly, index.jelly, agents.jelly and tokens.jelly in the same directory. Agents lists name, status, labels, executors, enrollment time and token note. Add the `createToken` action, which shows the value once in its own `no-store` response and never through a redirect (FR-008, FR-011). Make T022 pass

**Checkpoint**: One machine can enroll and build. Continue with US2 before exposing this to anyone

---

## Phase 4: User Story 2 - Machines cannot take over agents or attract other teams' jobs (Priority: P1)

**Goal**: No token holder can obtain another agent's identity or a label the administrator did not permit

**Independent Test**: With a token for an unrelated pool, try a protected node name, a protected label, and a protected label as the agent name. No protected build is dispatched and no existing agent changes (quickstart scenario 2)

### Tests

- [X] T030 [P] [US2] Write core/src/test/java/jenkins/agents/pools/PermittedLabelsTest.java: patterns with `*` in every position, case sensitivity, unusable values, recognized operating systems and architectures, and administrator additions
- [X] T031 [P] [US2] Write test/src/test/java/jenkins/agents/pools/EnrollmentProtectionTest.java for the six US2 scenarios and every row of *Name decision* in data-model.md. Include letter case and Unicode variants, names that collide after replacement, labels of nodes, other pools and clouds, a cloud that throws, the built-in node, and a non-pool node added during enrollment
- [X] T032 [P] [US2] Write test/src/test/java/jenkins/agents/pools/EnrollmentAttemptLimitTest.java: repeated invalid tokens get 429 with `Retry-After` while a valid token from the same address succeeds; unrecognized tokens add nothing to Activity; varied refusals cannot flush history

### Implementation

- [X] T033 [P] [US2] Create core/src/main/java/jenkins/agents/pools/PermittedLabels.java (R12): single-label validation, pattern matching without regular expressions, recognized OS and architecture labels, and calculation of effective and dropped labels with their reasons. Make T030 pass
- [X] T034 [P] [US2] Create core/src/main/java/jenkins/agents/pools/FailedAttemptLimiter.java (R10), with an injected clock and a unit test in core/src/test/java/jenkins/agents/pools/FailedAttemptLimiterTest.java
- [X] T035 [US2] Add conflict detection to core/src/main/java/jenkins/agents/pools/AgentNames.java (R11): non-pool nodes, labels of every other node, labels of all pools, and labels offered by clouds, refusing when a cloud throws. Exclude the label an agent gets from its own name
- [X] T036 [US2] Use the limiter in core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java, checking the token first so that a valid one always proceeds. Count unrecognized tokens without an Activity entry, and record expired and revoked tokens in the owning pool
- [X] T037 [US2] Implement the whole *Name decision* table in core/src/main/java/jenkins/agents/pools/EnrollmentService.java, at reserve and again at commit. This includes same-pool return (switch the accepted id under the T008 helper, then replace the node outside that lock) and the move branch, which refuses every move until US6. Rescan for a late non-pool conflict after adding a node, and undo if there is one. Apply `PermittedLabels`, storing raw and dropped labels. Make T031 and T032 pass
- [X] T038 [US2] Add the Activity tab in core/src/main/java/jenkins/agents/pools/AgentPool.java and core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly, reading pages from disk. All machine text is escaped; dropped labels and the exact refusal reason are shown only to those allowed by contracts/management.md

**Checkpoint**: Enrollment is safe against a leaked token

---

## Phase 5: User Story 3 - A team runs its own pool without Administer (Priority: P1)

**Goal**: Maintainers run their pool from the UI, remote API and CLI, with no power elsewhere

**Independent Test**: As a maintainer with only Overall/Read, exercise every action on the own pool, another pool, and administrator-only fields, by all three interfaces (quickstart scenario 3)

### Tests

- [X] T039 [P] [US3] Write test/src/test/java/jenkins/agents/pools/PoolAccessMatrixTest.java: every page, action, API property and command in contracts/management.md that exists by the end of US3, tried as administrator, own maintainer, other maintainer, reader and anonymous. Include a missing crumb, GET on actions, an agent outside the pool, and identical answers for real and invented pools without Overall/Read. Keep it table-driven: US4, US7 and US9 add a row for each page, action, property or command they introduce
- [X] T040 [P] [US3] Write test/src/test/java/jenkins/agents/pools/PoolManagementTest.java: settings rules, narrowed permitted labels leaving existing agents at once, revocation during an enrollment, removal of a token's agents, *Keep*, disconnect, removal with a running build, deletion of a pool including a restart half-way, and removal from the ordinary node pages
- [X] T041 [P] [US3] Write test/src/test/java/jenkins/agents/pools/AgentPoolCommandsTest.java for the three maintainer commands: output streams, exit codes, `--ttl 0`, and ambiguous prefixes

### Implementation

- [X] T042 [US3] Add shared management operations to core/src/main/java/jenkins/agents/pools/EnrollmentService.java, called by UI, API and CLI alike and each checked by `PoolAccess`: create and revoke token, remove a token's agents, disconnect, remove and keep an agent. Removal must not race a re-enrollment, and records its actor
- [X] T043 [US3] Add relabelling to core/src/main/java/jenkins/agents/pools/EnrollmentService.java (FR-007, FR-030): after a change to pool or permitted labels, recalculate every member from its stored raw labels, without disconnecting it or changing its secret. An enrollment in progress must end with labels from the new settings
- [X] T044 [P] [US3] Create core/src/main/java/jenkins/agents/pools/PoolNodeListener.java to record removals made outside the pool pages, without duplicating those recorded by T042 and without taking the ledger lock
- [X] T045 [US3] Add `configSubmit` to core/src/main/java/jenkins/agents/pools/AgentPool.java with core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly and help files. Refuse the whole form if an administrator field changes without permission, reject non-permitted maintainer labels with an explanation, extend `AgentPool.permittedLabels` with an administrator's pool labels, and apply the side effects listed under *AgentPool* in data-model.md, calling the relabelling from T043. Warn for `*` and for the `authenticated` group. Record `SETTINGS_CHANGED`. When a maintainer is removed, offer to revoke that person's tokens and the default token
- [X] T046 [US3] Add `revokeToken`, `removeTokenAgents`, `disconnectAgent`, `removeAgent` and `keepAgent` to core/src/main/java/jenkins/agents/pools/AgentPool.java, with their buttons in core/src/main/resources/jenkins/agents/pools/AgentPool/tokens.jelly and agents.jelly in the same directory. Actions on an agent outside the pool give 404
- [X] T047 [US3] Add pool deletion (FR-005) to core/src/main/java/jenkins/agents/pools/AgentPool.java and core/src/main/java/jenkins/agents/pools/AgentPoolSet.java: confirmation with agent and running build counts, the `DELETING` state, removal one agent at a time without holding the ledger lock throughout, cleanup of references, and completion at startup
- [X] T048 [US3] Export the remote API in contracts/management.md from core/src/main/java/jenkins/agents/pools/AgentPoolSet.java and core/src/main/java/jenkins/agents/pools/AgentPool.java, leaving out parts the caller may not see at any depth. `bootstrap`, `lastBuild` and `utilization` follow in US4 and US9
- [X] T049 [US3] Create core/src/main/java/hudson/cli/CreateEnrollmentTokenCommand.java, core/src/main/java/hudson/cli/RevokeEnrollmentTokenCommand.java and core/src/main/java/hudson/cli/RemovePoolAgentCommand.java, with descriptions in core/src/main/resources/hudson/cli/Messages.properties. Make T041 pass
- [X] T050 [US3] Create src/main/js/pages/agent-pools/index.js (confirmation dialogs and the `*` warning), register it in webpack.config.js, load it from the pool views, and test it in src/test/js/agent-pools.test.js. Make T039 and T040 pass

**Checkpoint**: All P1 stories are done. This is the smallest releasable set

---

## Phase 6: User Story 4 - Copy a ready-made bootstrap snippet (Priority: P2)

**Goal**: An unmodified snippet brings a clean host online, and keeps it online across restarts

**Independent Test**: Copy each snippet unmodified to a matching clean host and confirm the agent comes online (quickstart scenario 7)

### Tests

- [X] T051 [P] [US4] Write core/src/test/java/jenkins/agents/pools/BootstrapSnippetsTest.java: each snippet parses in its target format; hostile root URLs and values stay inert; no token or secret is a process argument; no certificate check is disabled
- [X] T052 [P] [US4] Write test/src/test/java/jenkins/agents/pools/BootstrapTest.java: token for maintainers only and placeholder for others, the API always showing the placeholder, `check-connection` answers, the public service wrapper, warnings for a missing or `http` root URL, and rotation with the old token still valid

### Implementation

- [X] T053 [P] [US4] Add `check-connection` to core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java (R8), sharing the size, parsing and failed-attempt rules of `enroll`, and changing nothing
- [X] T054 [P] [US4] Serve the bundled `/windows-service/jenkins.exe` at `/agent-pools/windows-service-wrapper` from core/src/main/java/jenkins/agents/pools/AgentPoolSet.java
- [X] T055 [P] [US4] Create core/src/main/java/jenkins/agents/pools/BootstrapSnippets.java and the templates core/src/main/resources/jenkins/agents/pools/BootstrapSnippets/cloud-init.txt, daemonset.txt, systemd.txt and windows-service.txt in the same directory (R8, R21, FR-040): saved details first, enroll only on 401 or when nothing is saved, increasing delays that follow the *Retry?* column in contracts/enrollment-api.md, and files readable only by the agent's account. Make T051 pass
- [X] T056 [P] [US4] Create core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java, a `PeriodicWork` running each minute (R15), with default token rotation (FR-013) and the record purge defined under *EnrollmentToken* in data-model.md. Add the supporting methods to core/src/main/java/jenkins/agents/pools/EnrollmentTokenStore.java. One failing pool must not stop the others
- [X] T057 [US4] Add the Bootstrap tab to core/src/main/java/jenkins/agents/pools/AgentPool.java and core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly with `l:copyButton`, placeholder and warnings, and export `bootstrap[]` in the API. Make T052 pass

**Checkpoint**: Machines can be bootstrapped by copy and paste

---

## Phase 7: User Story 5 - The image decides its labels (Priority: P2)

**Goal**: Permitted labels follow the image, and maintainers can see what was dropped and why

**Independent Test**: Permit `cuda*`, enroll reporting `cuda12`, and run a job restricted to it. Re-enroll reporting `cuda13` and check the labels

### Tests

- [X] T058 [US5] Write test/src/test/java/jenkins/agents/pools/ImageLabelsTest.java for the three US5 scenarios. Include widening and narrowing the permitted labels, and changing pool labels, while agents are online, busy or enrolling (FR-007)

### Implementation

- [X] T059 [US5] Show dropped labels to maintainers in core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly, with the reason and the exact pattern to ask an administrator for. Make T058 pass

**Checkpoint**: New image labels need no Jenkins change

---

## Phase 8: User Story 6 - Rebuilt machines return, and hosts move between pools (Priority: P2)

**Goal**: Returning machines keep their agent, and moves happen only where the source pool allows them

**Independent Test**: Take an agent offline, then enroll its name in the same pool, and in a second pool with and without permission (quickstart scenario 4)

### Tests

- [X] T060 [US6] Write test/src/test/java/jenkins/agents/pools/ReturnAndMoveTest.java for the five US6 scenarios. Include what is kept (see *Name decision* in data-model.md), a connected agent marked temporarily offline, a full destination, a destination removed during enrollment, old details refused after a move, and simultaneous requests for one name

### Implementation

- [X] T061 [US6] Add `AgentPool.moveDestinations`, as defined in data-model.md, to core/src/main/java/jenkins/agents/pools/AgentPool.java and core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly, and remove deleted pools from it
- [X] T062 [US6] Enable the move branch in core/src/main/java/jenkins/agents/pools/EnrollmentService.java: check the source pool's permission and the destination's capacity at reserve and commit, apply the destination's rules, clear `PoolMembership.keep` as defined in data-model.md, and write `MOVED_OUT` and `MOVED_IN` entries. Make T060 pass

**Checkpoint**: Staging hosts can be promoted by changing their token

---

## Phase 9: User Story 7 - Check machines against an inventory before they join (Priority: P2)

**Goal**: A team's hook decides who joins, without giving maintainers access to the controller's network

**Independent Test**: Run a stub inventory that allows, refuses, delays, redirects and returns malformed answers, and check outcome and Activity for each (quickstart scenario 5)

### Tests

- [X] T063 [P] [US7] Write core/src/test/java/jenkins/agents/pools/hook/HookAddressPolicyTest.java: every range in R14, embedded IPv4 forms, several addresses for one name with one of them bad, approved hosts, and approval never unlocking an always-blocked address
- [X] T064 [P] [US7] Write core/src/test/java/jenkins/agents/pools/hook/HookHttpClientTest.java with an injected resolver and policy: names that change address, redirects, secret scope, chunked and malformed answers, slow bytes, size limits, the deadline at each stage, TLS name checks, and proxies
- [X] T065 [P] [US7] Write test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java for the six US7 scenarios and every row of *Outcomes* in contracts/admission-hook.md, with both *unreachable* settings. Include revocation, pool deletion and settings changes during a call, and a check that no request already known to be refused reaches the hook

### Implementation

- [X] T066 [P] [US7] Create core/src/main/java/jenkins/agents/pools/hook/ApprovedHookHosts.java (R24), a `GlobalConfiguration` holding the set defined under *ApprovedHookHosts* in data-model.md, with core/src/main/resources/jenkins/agents/pools/hook/ApprovedHookHosts/config.jelly
- [X] T067 [US7] Create core/src/main/java/jenkins/agents/pools/hook/HookAddressPolicy.java (R14), including the controller's own addresses, the root URL's host and the proxy rules. There is no production override. Make T063 pass
- [X] T068 [US7] Create core/src/main/java/jenkins/agents/pools/hook/HookHttpClient.java (R14): resolve once per hop, check every address, connect to a checked one, and enforce one deadline with a watchdog. Make T064 pass
- [X] T069 [US7] Create core/src/main/java/jenkins/agents/pools/hook/AdmissionHook.java: build the request from the recognized fields as sent, parse the answer strictly, and map results to *Outcomes* in contracts/admission-hook.md. Remove control characters from the reason
- [X] T070 [US7] Add `AgentPool.hookUrl`, `AgentPool.hookSecret` and `AgentPool.hookFailOpen`, as defined in data-model.md, to core/src/main/java/jenkins/agents/pools/AgentPool.java and core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly. The secret can be replaced or cleared but is never sent back to the browser. Warn for `http`
- [X] T071 [US7] Run the hook in the admission step of core/src/main/java/jenkins/agents/pools/EnrollmentService.java on the hook executor of core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java with no lock held, limited per pool and overall (R6). Filter its labels through `PermittedLabels`, include them in the commit check, and write `HOOK_CALL` entries. Make T065 pass
- [X] T072 [US7] Add `testHook` to core/src/main/java/jenkins/agents/pools/AgentPool.java and its button and escaped result to core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly, as described in contracts/admission-hook.md. Show hook bodies in core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly to maintainers only

**Checkpoint**: Inventory checks work, and forbidden addresses are never contacted

---

## Phase 10: User Story 8 - Large scale-outs enroll quickly (Priority: P2)

**Goal**: 300 machines enroll within 60 seconds, and no one waits behind another machine's hook

**Independent Test**: Send 300 simultaneous enrollments to one pool, repeat with a hook that is slow for some, and compare times (quickstart scenario 6). The slow-hook part needs US7

### Tests

- [X] T073 [US8] Write test/src/test/java/jenkins/agents/pools/AgentPoolLoadTest.java: the three loads in quickstart scenario 6, plus enrollment in a second pool and an ordinary page request during each. Check the ceiling, token uses, SC-002 and SC-003. Report the slowest commit and the time spent in `NodeListener` code

### Implementation

- [X] T074 [US8] Tune core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java and core/src/main/java/jenkins/agents/pools/EnrollmentService.java against T073: executor and queue sizes, `503 busy` with `Retry-After` at the limits, timeouts that release reservations, and clean shutdown. Move conflict scans that slow the commit out of repeated full passes without weakening the final check
- [X] T075 [US8] Run T073 on the 8-vCPU reference size and record the numbers and environment under R6 in specs/001-agent-pool-enrollment/research.md. If a smaller machine was used, say so

**Checkpoint**: All P2 stories are done

---

## Phase 11: User Story 9 - See what pools offer and what happened in them (Priority: P3)

**Goal**: Developers find labels and capacity; maintainers trace any agent or refusal

**Independent Test**: As a reader, find a pool's labels and capacity. As a maintainer, trace an agent to its token and that token's creator

### Tests

- [X] T076 [P] [US9] Write test/src/test/java/jenkins/agents/pools/PoolVisibilityTest.java for the three US9 scenarios. Include the hidden last build in page and API, tracing after the token record is purged, and `list-agent-pools` output
- [X] T077 [P] [US9] Write core/src/test/java/jenkins/agents/pools/PoolUtilizationTest.java with an injected clock: bucket limits, gaps, and less than 24 hours of data

### Implementation

- [X] T078 [P] [US9] Create core/src/main/java/jenkins/agents/pools/PoolUtilization.java (R19), and sample it from core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java. Make T077 pass
- [X] T079 [P] [US9] Create core/src/main/java/hudson/cli/ListAgentPoolsCommand.java with its description in core/src/main/resources/hudson/cli/Messages.properties
- [X] T080 [P] [US9] Link Agent Pools from the app bar in core/src/main/resources/hudson/model/ComputerSet/index.jelly, and from the dashboard through the icon and name of core/src/main/java/jenkins/agents/pools/AgentPoolSet.java. Complete core/src/main/resources/jenkins/agents/pools/AgentPoolSet/index.jelly with labels, counts and an empty state
- [X] T081 [US9] Complete the read-only views in core/src/main/java/jenkins/agents/pools/AgentPool.java: utilization and its start time in core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly; image fact and permission-checked last build in agents.jelly; source address, token note and creator in activity.jelly. Export `utilization`, `image` and `lastBuild`. Make T076 pass

**Checkpoint**: Questions about pools can be answered without an administrator

---

## Phase 12: User Story 10 - Offline agents clean themselves up (Priority: P3)

**Goal**: Agents of terminated machines disappear after the pool's retention time

**Independent Test**: Take two agents offline, one marked *Keep*, and wait for the retention time (quickstart scenario 8)

### Tests

- [X] T082 [US10] Write test/src/test/java/jenkins/agents/pools/PoolRetentionTest.java with a controlled clock for the three US10 scenarios. Include an agent that never connected, a connected agent marked temporarily offline, a machine returning at the moment of removal, and a changed retention time

### Implementation

- [X] T083 [US10] Add retention to core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java (R15), measured from `PoolComputer.disconnectedAt`. Before removing, check again under the ledger lock that the agent is still offline and unchanged, and claim it through the T008 helper. Record the removal with actor `automatic`. Make T082 pass

**Checkpoint**: All user stories are done

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T084 [P] Create core/src/main/java/jenkins/agents/pools/AgentPoolsFeature.java (R23), an `ExtensionFilter` for `jenkins.agentpools.enabled`. Test in test/src/test/java/jenkins/agents/pools/AgentPoolsDisabledTest.java that pages, commands, API, enrollment and maintenance are gone while enrolled agents still load and connect
- [X] T085 [P] Create core/src/main/java/jenkins/agents/pools/PoolMetrics.java with the beans in contracts/management.md (R18), fed from core/src/main/java/jenkins/agents/pools/EnrollmentService.java, core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java and `taskStarted` in core/src/main/java/jenkins/agents/pools/PoolComputer.java. Unregister a pool's bean when it is deleted. Test in test/src/test/java/jenkins/agents/pools/PoolMetricsTest.java
- [X] T086 [P] Write docs/agent-pools.adoc (FR-062): administrator setup and permitted labels, enrollment API, hook setup and approved hosts, Swarm migration, monitoring, and the feature switch. Include the spec's accepted risks and the limits noted in R7, R11 and the plan's *Risks* (bearer-token plugins, clouds accepting every label, downgrade)
- [X] T087 Write test/src/test/java/jenkins/agents/pools/SecretLeakTest.java: in one full run covering enrollment, refusals, hooks, CLI and API, capture all logs at the finest level, Activity, pages and API output, and search them for every token and secret issued (FR-017, SC-006). Allow only the pages that must show a value
- [X] T088 [P] Write test/src/test/java/jenkins/agents/pools/UntrustedTextTest.java: put script, markup, line breaks and shell syntax in every machine and hook field and check pages, logs, Activity and snippets (FR-037)
- [X] T089 Run every command under *Build and automated checks* in specs/001-agent-pool-enrollment/quickstart.md, plus Checkstyle and SpotBugs on `core`, and fix all findings
- [X] T090 Walk through quickstart scenarios 1 to 8 in specs/001-agent-pool-enrollment/quickstart.md on a running instance, including the four snippets on clean hosts. Report any scenario that could not be run, and why

---

## Dependencies & Execution Order

```text
Setup ─► Foundational ─► US1 ─► US2 ─► US3 ─┬─► US4 ───────────┬─► US9
                              (release gate) ├─► US5            └─► US10
                                             ├─► US6
                                             └─► US7 ─► US8
                                                        all ─► Polish
```

- **US2 needs US1**, since it protects the enrollment US1 creates. **US3 needs US2** for the permitted-label rules in Settings.
- **US4, US5, US6 and US7** need only the P1 stories, and can be done in any order.
- **US8** needs US7 for its slow-hook scenario. Its first and second loads can run after US3.
- **US9 and US10** extend `AgentPoolMaintenance`, created in US4 (T056). To do either first, bring T056 forward.
- Within a story: tests, then supporting classes, then service, then endpoint or page.

**Shared files.** `AgentPool.java`, `EnrollmentService.java`, `EnrollmentEndpoint.java` and `settings.jelly` are changed by several stories. Stories can overlap, but agree on who changes these files and merge often.

## Parallel Examples

| Phase | Can run together |
|---|---|
| Foundational | T009 (membership) while T008 is in progress; then T014, T015 and T018 |
| US1 | Tests T020, T021, T022; then T023, T024, T025 |
| US2 | Tests T030, T031, T032; then T033, T034 |
| US3 | Tests T039, T040, T041; T044 alongside T045 |
| US4 | Tests T051, T052; then T053, T054, T055, T056 |
| US5, US6 | One story each to two people; tasks inside each are sequential |
| US7 | Tests T063, T064, T065, with T066 |
| US8, US10 | Sequential inside; US10 can run alongside US8 |
| US9 | Tests T076, T077; then T078, T079, T080 |
| Polish | T084, T085, T086, T088 |

## Implementation Strategy

1. **Prove first.** Finish T004 to T013 before building on them. If async handling or enrollment-bound secrets do not work as planned, return to R4 or R6 in research.md.
2. **Demo.** US1 alone shows the whole path from token to build. Use it only on a private instance.
3. **MVP.** US1, US2 and US3 together. The spec does not allow self-enrollment to ship without US2, and without US3 a leaked token cannot be revoked from any interface.
4. **P2, then P3.** Add one story at a time and check it at its checkpoint. US4 should come first: default tokens are not rotated until T056.
5. **Before release.** Finish Polish, and get the confirmations listed under *For Reviewers to Confirm* in plan.md.

## Decisions Made While Generating Tasks

No one was available to ask, so these were decided here:

1. **Tests are included**, for the reason given at the top.
2. **`SlaveComputer` changes slightly more than plan.md says** (T008). The plan names one no-op hook. Its `channelLock` is private, so switching the enrollment id under that lock needs a helper as well. In addition, `onClosed` calls `closeChannel()` for any channel, so closing a refused old connection could disconnect the current agent.
3. **The Activity tab is in US2, not US9**, because US2's scenarios depend on seeing dropped labels there.
4. **Same-pool returns are in US2**, following the plan's advice to implement the name table once. US6 adds moves and the full test of both.
5. **Relabelling existing agents is in US3** (T043), not US5. Otherwise the P1 release would leave labels on agents after an administrator forbids them.
6. **Each story adds the settings it needs**: moves in US6 and the hook in US7. The rest exist from the start.

---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pool-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan makes "automated tests accompany the change" a gate (plan.md, Constitution Check), names every test class, and each contract ends with a *Contract tests* list. Tests are written in the same phase as the code they cover, after it (the specification does not ask for test-first).

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested as an increment. Stories are built in priority order because later stories extend classes created by earlier ones (see Dependencies).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US10)
- Exact file paths are given in every task

## Path Conventions

Existing Maven multi-module repository (plan.md, Project Structure). No new module.

- Java: `core/src/main/java/jenkins/agents/pools/`
- Views and resources: `core/src/main/resources/jenkins/agents/pools/`
- Unit tests: `core/src/test/java/jenkins/agents/pools/`
- Integration tests (`JenkinsRule`, JUnit 5 `@WithJenkins`): `test/src/test/java/jenkins/agents/pools/`

Conventions that apply to every task and are not repeated in each one:

- Every new type is `@Restricted(NoExternalUse.class)` (research R1).
- Every state-changing web method is `@POST`/`@RequirePOST` and starts with exactly one of `requireRead()`, `requireMaintainer()`, `requireAdmin()` (research R10).
- Every Jelly view starts with `<?jelly escape-by-default='true'?>`; no inline script (contracts/web-and-remote-api.md, Output safety).
- User-visible strings come from `Messages.properties` or the view's `.properties` file.
- Field rules are defined once in data-model.md. Tasks cite them as `data-model.md` `Entity.field` and do not restate them.

## Decisions made while generating tasks

Nobody was available for questions; these were decided here.

- **Tests are generated** (see **Tests** above).
- **`EnrollmentToken`, a minimal `TokenStore`, `ActivityLog`, `PoolMembership`, `AdmissionHook` (settings only) and `PoolMetrics` are in the Foundational phase**, earlier than plan.md's suggested build order puts some of them. US1 already needs a default token on pool creation (spec US1 scenario 1), an editable hook setting (US1 scenario 2) and Activity records for settings changes (FR-060).
- **Same-pool re-enrollment (name classification RETURNING) is implemented in US2**, because US2's edge case "two requests for the same new name" needs it. US6 adds moves between pools and the tests for returning machines.
- **The label formula is applied in US2** (an agent needs its pool labels to take any build). US5 adds dropped-label records, relabelling when pool settings change, and the name/label clash check.
- **`PoolAgentTamperTest` is in US2**, next to the code that enforces FR-042, rather than in the cross-cutting phase.
- **One test class beyond plan.md's list**: `AgentPoolOutputSafetyTest` (T102) for the FR-047 rendering checks listed in contracts/web-and-remote-api.md, which fit none of the planned classes.
- **The dashboard side-panel entry is provided by `AgentPoolsAction`'s own icon/display name** (root actions with an icon are listed there), so no core side-panel view is edited.
- **No task for the Swarm migration guide or `agent.jar -enroll`**: both are delivered outside this repository (spec, Other assumptions).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package and the constants every other class uses

- [X] T001 Create the directories `core/src/main/java/jenkins/agents/pools/cli/`, `core/src/main/resources/jenkins/agents/pools/bootstrap/`, `core/src/test/java/jenkins/agents/pools/` and `test/src/test/java/jenkins/agents/pools/`, and confirm the untouched tree builds with `mvn -am -pl core -Pquick-build -DskipTests install`
- [X] T002 [P] Create `core/src/main/java/jenkins/agents/pools/AgentPools.java`: `ENABLED` read once from system property `jenkins.agentpools.enabled` (default true, research R15), `jenkins.agentpools.maxConcurrentHookCalls` (default 64, research R9), and named constants for every limit in research R7 and R6 (body size, name/label patterns, counts, redirect limit, excerpt size, 100 live tokens, 30-day prune, 5,000 Activity entries)
- [X] T003 [P] Create `core/src/main/resources/jenkins/agents/pools/Messages.properties` with the display names ("Agent Pools", tab names) and the fixed enrollment error messages for the codes in research R17 (one message per code; `invalid_token` and `name_unavailable` each have exactly one text)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The model, persistence, lock and guards that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create `core/src/main/java/jenkins/agents/pools/LabelPolicy.java`: label validity (research R7 label pattern), matching against `data-model.md` `AgentPool.permittedLabels` (exact, `prefix*`, single `*`), and `clamp(candidates, permitted)` returning kept and dropped labels in stable order
- [X] T005 [P] Create `core/src/main/java/jenkins/agents/pools/AgentNames.java`: normalisation and validity of agent names per research R7 (including `Jenkins.checkGoodName` and the reserved built-in names), resolution order `name` → `hostname` → `<pool>-<8 random hex>` (FR-030) with "unusable `name` is an error, unusable `hostname` falls back" (data-model.md, Name classification rows 1–2)
- [X] T006 [P] Add `addNodeIfAbsent(Node)` to `core/src/main/java/jenkins/model/Nodes.java` with put-if-absent semantics, persisting and firing the same listeners as `addNode`, returning whether the node was added, `@Restricted(NoExternalUse.class)`; leave `addNode` unchanged (research R5) — done: `Nodes#addNodeIfAbsent` with exactly these semantics is already present in this repository (public, class `@Restricted(NoExternalUse.class)`), so it is used as it is and `Nodes.java` is unchanged
- [X] T007 [P] Create `core/src/main/java/jenkins/agents/pools/ActivityEntry.java` with the fields `data-model.md` `ActivityEntry.time`, `ActivityEntry.type` (all listed enum values), `ActivityEntry.actor`, `ActivityEntry.agent`, `ActivityEntry.tokenPrefix`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenCreator`, `ActivityEntry.reason`, `ActivityEntry.droppedLabels`, `ActivityEntry.facts`, `ActivityEntry.otherPool`, `ActivityEntry.changedSettings`, `ActivityEntry.sourceAddress`, `ActivityEntry.hookStatus`, `ActivityEntry.hookLatencyMillis`, `ActivityEntry.hookExcerpt`, JSON (de)serialisation through `net.sf.json`, and a type with no field able to hold a token value, hook secret or agent secret
- [X] T008 Create `core/src/main/java/jenkins/agents/pools/ActivityLog.java`: append-only `activity.jsonl` with one rotated file and an in-memory ring of the most recent 5,000 entries loaded at start-up (research R11), plus the per-pool unaccepted-token counter that writes at most one `UNACCEPTED_TOKENS` entry per minute (research R12, FR-061); depends on T007
- [X] T009 [P] Create `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java` with `data-model.md` `EnrollmentToken.id`, `EnrollmentToken.hash`, `EnrollmentToken.prefix`, `EnrollmentToken.note`, `EnrollmentToken.creator`, `EnrollmentToken.created`, `EnrollmentToken.expires`, `EnrollmentToken.maxUses`, `EnrollmentToken.uses`, `EnrollmentToken.revoked`, `EnrollmentToken.revokedBy`, `EnrollmentToken.defaultToken`, `EnrollmentToken.retainedValue`, the transient `pendingUses`, the derived state `ACTIVE`/`EXPIRED`/`REVOKED`, the acceptance rule from data-model.md (EnrollmentToken, Rules), and a lifetime enum `1h | 24h | 7d` with no "never" value (FR-012)
- [X] T010 Create `core/src/main/java/jenkins/agents/pools/TokenStore.java` (per pool, `tokens.xml` via `XmlFile`): value generation and SHA-256 hashing with constant-time comparison (research R6), `verify(presentedValue)` limited to this pool's tokens, and `issueDefaultToken(creator)` that keeps `data-model.md` `EnrollmentToken.retainedValue` only on the current default token and erases it from the superseded one; depends on T009
- [X] T011 [P] Create `core/src/main/java/jenkins/agents/pools/PoolMembership.java` with `data-model.md` `PoolMembership.agentName`, `PoolMembership.secretSalt`, `PoolMembership.tokenId`, `PoolMembership.tokenPrefix`, `PoolMembership.tokenNote`, `PoolMembership.tokenCreator`, `PoolMembership.firstEnrolled`, `PoolMembership.lastEnrolled`, `PoolMembership.enrollments`, `PoolMembership.reportedLabels`, `PoolMembership.os`, `PoolMembership.arch`, `PoolMembership.hookLabels`, `PoolMembership.java`, `PoolMembership.hostname`, `PoolMembership.facts`, `PoolMembership.executors`, `PoolMembership.keep`, `PoolMembership.offlineSince`, `PoolMembership.firstBuildAfterEnrollment`
- [X] T012 [P] Create `core/src/main/java/jenkins/agents/pools/AdmissionHook.java`: the hook settings `data-model.md` `AgentPool.hook.url`, `AgentPool.hook.secret` (`hudson.util.Secret`) and `AgentPool.hook.onUnreachable`, a validation method that takes the pool's `data-model.md` `AgentPool.permittedHookHosts` and performs no outbound request, and the invariant "changing the URL clears the secret unless a new one is submitted" (data-model.md, AgentPool invariants)
- [X] T013 [P] Create `core/src/main/java/jenkins/agents/pools/PoolMetrics.java`: the thread-safe in-memory structures listed under data-model.md, PoolMetrics, with record methods (enrollment, refusal by reason code, hook latency, first-build time, utilization sample) and read methods for the values in contracts/web-and-remote-api.md (`metrics` object)
- [X] T014 Create `core/src/main/java/jenkins/agents/pools/AgentPool.java` (model part): the fields `data-model.md` `AgentPool.name`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.executorsPerAgent`, `AgentPool.maxExecutorsPerAgent`, `AgentPool.remoteFs`, `AgentPool.remoteFsWindows`, `AgentPool.retentionMinutes`, `AgentPool.moveTargets`, `AgentPool.ceiling`, `AgentPool.maintainers`, `AgentPool.permittedLabels`, `AgentPool.permittedHookHosts` and the `AdmissionHook` from T012; validation of each against its data-model.md rule and the AgentPool invariants; `config.xml` and `agents.xml` persistence (research R11); ownership of its `TokenStore`, `ActivityLog`, `PoolMetrics` and memberships; `isMaintainer(Authentication)` evaluated per call with the realm's `IdStrategy` and the three guards `requireRead()`, `requireMaintainer()`, `requireAdmin()` (research R10); `computeLabels(PoolMembership)` implementing the label string in data-model.md, PoolAgent; depends on T004, T008, T010, T011, T012, T013
- [X] T015 Create `core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java`: the single process-wide `ReentrantLock` (research R5), loading every pool under `$JENKINS_HOME/agent-pools/` at start-up regardless of `AgentPools.ENABLED` (research R11), `getPool(name)`, `getPools()`, `createPool(...)` (unique `data-model.md` `AgentPool.name`, default `data-model.md` `AgentPool.permittedLabels` = the labels given at creation, first default token via T010), and `findMembership(agentName)` across all pools enforcing "a name appears in at most one pool's memberships"; depends on T014
- [X] T016 Create `core/src/main/java/jenkins/agents/pools/AgentPoolsFilter.java`: an `ExtensionFilter` that removes every entry-point extension of package `jenkins.agents.pools` and `jenkins.agents.pools.cli` (root action, management link, crumb exclusion, CLI commands, periodic work) when `AgentPools.ENABLED` is false, and leaves node, computer and listener types in place (research R15)
- [X] T017 [P] Unit test `core/src/test/java/jenkins/agents/pools/LabelPolicyTest.java`: exact, prefix and `*` matching, invalid labels, clamp keeps/drops, empty permitted list
- [X] T018 [P] Unit test `core/src/test/java/jenkins/agents/pools/AgentNamesTest.java`: normalisation table from research R7, reserved names in any case, `build/17` and `build-17` resolve to one name, unusable `name` vs unusable `hostname`, generated-name shape
- [X] T019 [P] Unit test `core/src/test/java/jenkins/agents/pools/ActivityLogTest.java`: 5,000-entry cap and rotation, reload from disk, line breaks and control characters in machine-supplied strings cannot split or forge an entry (FR-047), 10,000 unaccepted-token events produce at most one entry per minute and displace nothing (FR-061)
- [X] T020 [P] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentTokenTest.java`: state derivation, acceptance rule with `pendingUses`, lifetime enum has no unlimited value, `TokenStore.verify` accepts only this pool's active tokens, stored form of a non-default token contains no value, superseded default token loses its retained value but still verifies until expiry

**Checkpoint**: Model, storage, lock and guards exist; `mvn -pl core test -Dtest='jenkins.agents.pools.*Test'` is green

---

## Phase 3: User Story 1 - Administrator creates a pool and delegates it to a team (Priority: P1) 🎯 MVP

**Goal**: An administrator creates, bounds and deletes pools; named maintainers without Overall/Administer change the day-to-day settings and nothing else.

**Independent Test**: As an administrator create a pool with a ceiling and a maintainer group; as a non-administrator member of that group change labels (within the permitted labels), executors, remote root, retention and hook, and confirm that ceiling, maintainers, permitted labels and permitted hook hosts cannot be changed and pools cannot be created or deleted (quickstart.md, Scenario 1).

### Implementation for User Story 1

- [X] T021 [US1] Create `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java`: `UnprotectedRootAction` with URL name `agent-pools`; `getDynamic(String, StaplerRequest2)` that calls `Jenkins.get().checkPermission(Jenkins.READ)` before any pool lookup and answers 404 for an unknown pool; the same check on its own views; `getPools()`; `@POST doCreatePool` behind `Jenkins.ADMINISTER` writing a `POOL_CREATED` Activity entry (research R2; contracts/web-and-remote-api.md, Pages and Form actions)
- [X] T022 [P] [US1] Create `core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java`: `ManagementLink` "Agent Pools" pointing at `agent-pools`, following `core/src/main/java/jenkins/agents/CloudsLink.java` (FR-001)
- [X] T023 [US1] Add the web layer to `core/src/main/java/jenkins/agents/pools/AgentPool.java`: `StaplerProxy#getTarget` repeating the Overall/Read check; `doConfigSubmit` (maintainer) binding the form in two parts so that `data-model.md` `AgentPool.ceiling`, `AgentPool.maintainers`, `AgentPool.permittedLabels` and `AgentPool.permittedHookHosts` are read only for administrators and a non-administrator submission carrying a different value for any of them is refused as a whole with 403 and nothing saved (research R10, FR-005); a `SETTINGS_CHANGED` entry listing setting names only; `doDelete` (admin); `doCheckLabels` and `doCheckHookUrl` (maintainer, no outbound request); no route that serves or accepts the pool's `config.xml`
- [X] T024 [US1] Add `deletePool(name)` and the shared internal `removeMember(pool, agentName, actor)` to `core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java`: deletion follows the sequence in data-model.md, AgentPool invariants (mark deleted under the lock → tokens unusable → every member node disconnected and removed as `SYSTEM` → directory deleted → other pools' `data-model.md` `AgentPool.moveTargets` entries naming it removed); `removeMember` resolves the name only in that pool's memberships, disconnects, removes the node, deletes the membership and writes `AGENT_REMOVED` (FR-009)
- [X] T025 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPoolsAction/index.jelly`, `new.jelly` and their `.properties`: pool list (name, description, labels, online/ceiling), empty state (FR-063), *New pool* button and create form shown to administrators only
- [X] T026 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/tabs.jelly`, `sidepanel.jelly`, `index.jelly` and their `.properties`: the six tabs of FR-010 with a tab rendered only for callers allowed to open it, and an Overview showing labels and online/ceiling counts (utilization and metrics are added in US8)
- [X] T027 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly` and `.properties`: Settings form for every maintainer-editable field of data-model.md, AgentPool; the four administrator-only fields rendered read-only for non-administrators; write-only hook secret field; delete button with confirmation dialog for administrators

### Tests for User Story 1

- [X] T028 [US1] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolConfigTest.java`: create with valid and invalid names; default token exists after creation; maintainer (by user id and by group) saves each day-to-day field and the change is effective without restart (FR-008); non-administrator `configSubmit` carrying a changed ceiling, maintainers, permitted labels or permitted hook hosts is refused and nothing is saved; pool label outside the permitted labels refused; narrowing permitted labels below current labels refused; `anonymous` as maintainer refused; delete removes agents, tokens and directory and purges other pools' move targets
- [X] T029 [US1] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolAccessTest.java`: for the routes that exist so far (`/`, `/new`, `/createPool`, `/<pool>/`, `/<pool>/configure`, `/<pool>/configSubmit`, `/<pool>/doDelete`, the two form-validation routes) under both `/agent-pools` and `/manage/agent-pools`, assert status and "nothing changed" for administrator, maintainer, maintainer of another pool, Overall/Read only, and no Overall/Read; `GET` on a `POST` route; maintainer status lost at once when removed from the list or the group (FR-043)

**Checkpoint**: Pools can be created, delegated, configured and deleted; quickstart.md Scenario 1 passes

---

## Phase 4: User Story 2 - A machine enrolls itself with a token and starts building (Priority: P1)

**Goal**: One `POST /agent-pools/<pool>/enroll` with a valid token creates an ordinary inbound WebSocket agent and returns what the machine needs to connect; limits hold exactly under concurrency.

**Independent Test**: With a pool and its default token, send one enrollment request with no Jenkins account, session or crumb; the agent appears under Nodes, connects with the returned values and runs a Freestyle and a Pipeline job restricted to a pool label; every row of the error table in contracts/enrollment-api.md that does not need a hook is reproduced (quickstart.md, Scenarios 2 and 3).

### Implementation for User Story 2

- [X] T030 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java`: the fields under data-model.md, EnrollmentRequest (`name`, `hostname`, `os`, `arch`, `java`, `labels`, `executors`, `facts`), parsing from a size-bounded JSON object with unknown fields ignored, and validation against research R7 with `executors` bounded by the pool's `data-model.md` `AgentPool.maxExecutorsPerAgent`
- [X] T031 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/EnrollmentException.java`: HTTP status plus the stable error codes of research R17, each mapped to its fixed message key from T003
- [X] T032 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/PoolAgent.java`: `Slave` subclass with the properties in data-model.md, PoolAgent (inbound WebSocket launcher, `EXCLUSIVE` mode, `Always` retention strategy, generated description), no membership data of its own, and a descriptor that is not offered on *New node* (research R4)
- [X] T033 [US2] Create `core/src/main/java/jenkins/agents/pools/PoolAgentComputer.java` and `core/src/main/resources/jenkins/agents/pools/PoolAgentComputer/configure.jelly`: `getJnlpMac()` returning `HMAC(pool key, name + ':' + data-model.md PoolMembership.secretSalt)` from a new `HMACConfidentialKey`, and no valid secret when the registry holds no membership for the name (research R3); `doConfigSubmit`, `updateByXml` and POST `config.xml` refused; configure page replaced by a read-only notice linking to the pool (FR-042); depends on T032
- [X] T034 [US2] Change `getSecretOf` in `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` to ask the node's computer when it is a `PoolAgentComputer` and to keep `SLAVE_SECRET.mac(clientName)` for every other node (research R3); depends on T033
- [X] T035 [US2] Create `core/src/main/java/jenkins/agents/pools/PoolAgentListener.java`: `NodeListener` that removes the membership when the node is deleted or replaced by anything other than the pool's own `PoolAgent`, handing off to an executor instead of taking the registry lock inline (research R4, R5 lock discipline)
- [X] T036 [US2] Add to `core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java` the reserve-side operations used under the lock: name classification per data-model.md, Name classification (NEW, RETURNING, and `name_unavailable` for every other existing node, reserved name or other pool's agent; MOVE is added in T069, the label clash in T066), ceiling check counting memberships plus pending new-name reservations with same-name requests sharing one slot, `pendingUses` on the token, and reservation release
- [X] T037 [US2] Create `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` implementing steps 3–8 and 10 of contracts/enrollment-api.md, Processing order, as reserve → commit (research R5): commit re-checks feature switch, pool existence, token state and classification; creates the node with `Nodes#addNodeIfAbsent` (lost race → 409) or refreshes the existing member without disconnecting it; writes the membership fields of T011 from the validated request; sets executors per FR-036, remote root per `data-model.md` `AgentPool.remoteFs` / `AgentPool.remoteFsWindows`, and labels through `AgentPool#computeLabels`; increases `data-model.md` `EnrollmentToken.uses` by exactly one; writes `ENROLLED` or `REFUSED` Activity entries and `PoolMetrics` counters; releases the reservation in `finally`; node operations inside a narrow `ACL.as2(ACL.SYSTEM2)` block; depends on T030, T031, T032, T036
- [X] T038 [US2] Create `core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java`: `@POST doEnroll` that ignores any session or API-token identity, checks the Bearer token before reading the body (hashing even when the pool does not exist, counting unaccepted tokens through `ActivityLog` without storing a source address), answers `503 not_configured` when the root URL is unset, and renders the success and error bodies and headers exactly as contracts/enrollment-api.md specifies (`url` from `JenkinsLocationConfiguration` only, `Cache-Control: no-store`, `WWW-Authenticate: Bearer` on 401); depends on T037 — implemented with `@RequirePOST` (a `GET` answers 405 as the contract tests expect; `@POST` would answer 404)
- [X] T039 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java`: `CrumbExclusion` matching exactly `POST /agent-pools/<pool>/enroll` and nothing else (research R2)
- [X] T040 [US2] Extend `getDynamic` in `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` to return the `EnrollmentEndpoint` when, and only when, the request is for the unprefixed path `/agent-pools/<pool>/enroll`, whether or not the pool exists, and to keep the Overall/Read check in front of every other path including `/manage/agent-pools/<pool>/enroll` (research R2); depends on T038
- [X] T041 [US2] Create `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java`: `AsyncPeriodicWork` running every minute that flushes each pool's aggregated unaccepted-token counter (research R13); later stories add pruning, rotation, sampling and retention to it

### Tests for User Story 2

- [X] T042 [P] [US2] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentRequestTest.java`: `{}` is valid; every limit in research R7 at and beyond its bound; wrong types; unknown fields ignored; oversized body
- [X] T043 [US2] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentEndpointTest.java`: one test per non-hook row of the error table in contracts/enrollment-api.md; byte-identical 401 for unknown pool, unknown token, other pool's token, revoked and expired token; success with `{}` and with every field; anonymous caller on a secured instance; administrator session cookie changes nothing; no crumb needed with CSRF protection on; `GET` answers 405; `/manage/agent-pools/<pool>/enroll` is not an enrollment endpoint; name of a manual agent, a cloud agent, `built-in` and another pool's agent → 409 with the node's configuration and secret unchanged and no detail in the message; refused requests consume no token use
- [X] T044 [US2] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java`: 50 parallel requests with a single-use token → exactly one 200; 300 parallel requests with ceiling 30 and 25 agents → exactly five 200 and the agent count never above 30 when sampled during the run; parallel requests for one new name → one node, every caller receives the same `name` and `secret`; run with builds queued to exercise the lock order with `Queue` (SC-004)
- [X] T045 [US2] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentAgentConnectTest.java`: the returned values start a real `agent.jar` over WebSocket; a Freestyle and a Pipeline job restricted to a pool label run on it; a job with no label expression never does (FR-037); the secret does not connect any other node, and stops working once the membership is removed (FR-039) — the Pipeline job is not covered: the `test` module has no Pipeline dependency; the Freestyle job covers the scheduling rule, which is the same for both
- [X] T046 [US2] Integration test `test/src/test/java/jenkins/agents/pools/PoolAgentTamperTest.java`: `config.xml` POST, configure form submission and `update-node` on a pool agent are refused; a `PoolAgent` forged through `create-node` or `config.xml` with no membership is not counted, has no valid secret, cannot be managed through a pool and makes its name unavailable for enrollment; deleting a pool agent's node from the Nodes page removes its membership (FR-042, SC-008)

**Checkpoint**: MVP. An administrator creates a pool, a machine enrolls with the default token and builds; quickstart.md Scenarios 2–3 pass with the token read from the pool's `TokenStore` in tests (the Bootstrap tab arrives in US4)

---

## Phase 5: User Story 3 - Maintainer issues, tracks and revokes enrollment tokens (Priority: P2)

**Goal**: Maintainers create purpose-specific tokens whose value is shown once, see their use, revoke them and remove the agents enrolled with them.

**Independent Test**: As a maintainer create a single-use, 1-hour token; enroll one machine; a second enrollment is refused; the Tokens tab shows 1 use and only the prefix; after *Revoke* the token is refused at once (quickstart.md, Scenario 4, UI part).

### Implementation for User Story 3

- [X] T047 [US3] Extend `core/src/main/java/jenkins/agents/pools/TokenStore.java`: `create(note, lifetime, maxUses, creator)` validating `data-model.md` `EnrollmentToken.note` and `EnrollmentToken.maxUses` and refusing beyond 100 live tokens (research R6); `revoke(id, actor)` setting `data-model.md` `EnrollmentToken.revoked` / `EnrollmentToken.revokedBy` and, for the current default token, issuing its replacement in the same locked section (FR-018); listing; `findActiveByPrefix` with the minimum length from research R6; `prune()` of tokens expired or revoked for 30 days
- [X] T048 [US3] Add token routes to `core/src/main/java/jenkins/agents/pools/AgentPool.java`, all behind `requireMaintainer()`: `getTokens()`, `doCreateToken` (params `note`, `ttl`, `uses`; response `Cache-Control: no-store`), and a `getToken(id)` sub-object resolved only within this pool with `doRevoke` and `doRemoveAgents` (revoked or expired tokens only; removes exactly this pool's members whose `data-model.md` `PoolMembership.tokenId` matches, through `removeMember` from T024); `TOKEN_CREATED` and `TOKEN_REVOKED` entries carrying prefix, note and acting user, never the value (FR-019)
- [X] T049 [US3] Call `TokenStore.prune()` for every pool from `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java`
- [X] T050 [P] [US3] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/tokens.jelly`, `tokenCreated.jelly` and their `.properties`: token table with the columns of FR-015, create form with the three lifetimes (24 hours preselected) and maximum enrollments, *Revoke* on active tokens, *Remove agents enrolled with this token* on revoked or expired ones, and the one-time value page with a copy button

### Tests for User Story 3

- [X] T051 [US3] Integration test `test/src/test/java/jenkins/agents/pools/TokenLifecycleTest.java`: value shown once and absent from the Tokens page, `tokens.xml`, Activity and the controller log afterwards (FR-014, FR-019); each lifetime; no lifetime, `0` and more than 7 days refused; `uses` of 0 and ceiling+1 refused; single-use token gives 200 then `409 token_exhausted`; revoke refuses the next request and leaves enrolled agents connected; remove-agents removes only that token's agents of this pool; revoking the default token issues a new one attributed to the acting flow; 101st live token refused; expired token answers 401
- [X] T052 [US3] Extend `test/src/test/java/jenkins/agents/pools/AgentPoolAccessTest.java` with `/<pool>/tokens`, `/<pool>/createToken`, `/<pool>/token/<id>/revoke` and `/<pool>/token/<id>/removeAgents` for the five caller types, including a token id that belongs to another pool (404, nothing done)

**Checkpoint**: Tokens can be issued, traced and revoked from the UI

---

## Phase 6: User Story 4 - Maintainer bootstraps a fleet from the Bootstrap tab (Priority: P2)

**Goal**: Four ready-to-paste snippets, pre-filled for maintainers with the current default token, which rotates automatically.

**Independent Test**: As a maintainer copy the cloud-init snippet unchanged into a fresh VM's user data; the VM appears as an online agent. As a read-only user the snippets show `<ENROLLMENT_TOKEN>` and no token value is present anywhere in the page.

### Implementation for User Story 4

- [X] T053 [P] [US4] Create the templates `core/src/main/resources/jenkins/agents/pools/bootstrap/cloud-init.yaml.template`, `daemonset.yaml.template`, `agent.service.template` and `windows.ps1.template` following research R14: token kept in an owner-only file / Kubernetes `Secret` / ACL-restricted file, enrollment request with normal TLS verification, returned secret written to an owner-only file, `agent.jar` downloaded from `<url>jnlpJars/agent.jar`, agent started with `-url -name -secret @<file> -webSocket -workDir` (FR-022, FR-065)
- [X] T054 [US4] Create `core/src/main/java/jenkins/agents/pools/BootstrapSnippets.java`: fills the four templates with root URL, pool name, token (or the literal `<ENROLLMENT_TOKEN>`) and work directory through per-format encoders (shell single-quote, YAML double-quoted scalar, PowerShell single-quote); depends on T053
- [X] T055 [US4] Add `rotateDefaultIfDue(now)` to `core/src/main/java/jenkins/agents/pools/TokenStore.java`: issues a new default token attributed to `system` when the current one is within 24 hours of expiry or missing, leaving the previous one valid until its own expiry (FR-018; data-model.md, EnrollmentToken rules)
- [X] T056 [US4] Call `rotateDefaultIfDue` for every pool from `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java` and write a `TOKEN_ROTATED` Activity entry; depends on T055
- [X] T057 [US4] Add `getBootstrap()` to `core/src/main/java/jenkins/agents/pools/AgentPool.java` (read guard; default token value included only when the caller is a maintainer or administrator, with a `tokenIncluded` flag) and create `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly` with `.properties`: four snippets each with `l:copyButton`, a warning instead of snippets when the root URL is not configured; add to `core/src/main/resources/jenkins/agents/pools/AgentPool/tabs.jelly` the warning shown on all pool pages when the root URL is not `https` (spec, Edge Cases); depends on T054

### Tests for User Story 4

- [X] T058 [P] [US4] Unit test `core/src/test/java/jenkins/agents/pools/BootstrapSnippetsTest.java`: each snippet contains URL, pool and token in the right place; values containing quotes, `$`, backticks, spaces and line breaks stay inside their quoting in each format; no snippet disables certificate verification; none uses the `-enroll` option
- [X] T059 [US4] Integration test `test/src/test/java/jenkins/agents/pools/BootstrapTabTest.java`: maintainer and administrator see the current default token, read-only user sees the placeholder and the token value occurs nowhere in the response; root URL unset → warning and no snippets; `http` root URL → warning on pool pages; rotation with the clock moved to one day before expiry issues a new default token, the snippets show it, and the previous one still enrolls; revoking the default token replaces it at once; the enrollment request extracted from the systemd snippet enrolls an agent when run against the test instance

**Checkpoint**: A maintainer can paste a snippet and get agents; default tokens rotate

---

## Phase 7: User Story 5 - Machine-reported capabilities become labels (Priority: P2)

**Goal**: Reported, hook and os/arch labels land on the agent within the administrator's permitted labels; what is dropped is recorded; a name cannot act as a foreign label.

**Independent Test**: In a pool permitted to offer `docker` and `cuda*`, enroll a machine reporting `docker`, `cuda12` and `release-signing`; the agent carries `docker` and `cuda12`, not `release-signing`, and Activity records the dropped label.

### Implementation for User Story 5

- [X] T060 [US5] Extend `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` so that the commit step stores the raw inputs `data-model.md` `PoolMembership.reportedLabels`, `PoolMembership.os`, `PoolMembership.arch` (lower-cased) and `PoolMembership.hookLabels`, replaces the node's label string with the newly computed set on every enrollment (FR-035), and records the labels dropped by `LabelPolicy.clamp` in `data-model.md` `ActivityEntry.droppedLabels` of the `ENROLLED` entry
- [X] T061 [US5] Add `relabelAgents()` to `core/src/main/java/jenkins/agents/pools/AgentPool.java` and call it from `doConfigSubmit` whenever `data-model.md` `AgentPool.labels` or `AgentPool.permittedLabels` changed, so that every member node's label string is recomputed from its stored inputs before the save returns (data-model.md, AgentPool invariants; SC-008)
- [X] T062 [US5] Add `isForeignLabelInUse(name, pool)` to `core/src/main/java/jenkins/agents/pools/AgentNames.java`: true when the name is not covered by the pool's permitted labels and equals a label atom assigned to another node, accepted by a configured cloud, or referenced by a job's label expression (research R8); generated names are exempt
- [X] T063 [US5] Use `isForeignLabelInUse` in the name classification of `core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java` for the row "free, but a label in use that the pool may not offer" → `409 name_unavailable` (data-model.md, Name classification; FR-034); depends on T062

### Tests for User Story 5

- [X] T064 [US5] Extend `test/src/test/java/jenkins/agents/pools/EnrollmentEndpointTest.java`: label union and clamp with exact, prefix and `*` permitted labels; os and arch added when permitted; dropped labels in Activity; re-enrollment with a different label set replaces the labels; a name equal to a label carried by another node, offered by a cloud, or used by a job's label expression is refused 409 when the pool may not offer it and accepted when it may; more than 50 labels → 400
- [X] T065 [US5] Extend `test/src/test/java/jenkins/agents/pools/AgentPoolConfigTest.java`: changing pool labels relabels existing agents at once; narrowing permitted labels removes the now-forbidden reported label from every agent; a maintainer adding a pool label outside the permitted labels is refused (US5 scenario 5)

**Checkpoint**: No pool agent can carry a label outside its pool's permitted labels

---

## Phase 8: User Story 6 - Returning machines keep their identity; machines can be promoted between pools (Priority: P2)

**Goal**: A rebuilt machine rejoins as the same agent; an agent moves to another pool only when its current pool lists that pool as a move target.

**Independent Test**: Enroll `build-17`, run a build, take the machine offline, enroll again with the same hostname: one `build-17`, earlier build still attributed, labels and executors from the second request. Enroll `gpu-03` in a staging pool that lists the production pool as a move target, then enroll it with a production token: it is now a production agent and both pools' Activity record the move.

### Implementation for User Story 6

- [X] T066 [US6] Add the MOVE rows to the name classification in `core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java`: a member of pool A is MOVE when A's `data-model.md` `AgentPool.moveTargets` contains the token's pool, with one pending slot reserved in the destination and the destination ceiling applied; otherwise `409 name_unavailable` (data-model.md, Name classification; FR-033)
- [X] T067 [US6] Extend the commit step of `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`: for MOVE, re-validate the move target under the lock, transfer the membership atomically to the destination pool with a new `data-model.md` `PoolMembership.secretSalt`, apply the destination's remote root, executors and labels, and write `AGENT_MOVED_OUT` and `AGENT_MOVED_IN` entries with `data-model.md` `ActivityEntry.otherPool`; for RETURNING, increase `data-model.md` `PoolMembership.enrollments`, update `PoolMembership.lastEnrolled` and the token snapshot fields, keep `PoolMembership.firstEnrolled`, `PoolMembership.secretSalt` and `PoolMembership.keep`, and mark the `ENROLLED` entry as a repeated enrollment so duplicate hostnames are visible (spec, Edge Cases); depends on T066

### Tests for User Story 6

- [X] T068 [US6] Integration test `test/src/test/java/jenkins/agents/pools/ReEnrollmentAndMoveTest.java`: re-enrollment keeps one node, its build history and its secret and refreshes labels, executors and token snapshot; succeeds when the pool is at its ceiling (FR-026) and when the ceiling was lowered below the agent count; does not interrupt a connected agent's running build; `build/17` and `build-17` are one agent; re-enrollment after retention removed the agent creates a new membership counted against the ceiling; move with a listed target succeeds, changes the secret, applies the destination's labels and records both Activity entries; move into a full destination → `409 pool_full`; move without a listed target → `409 name_unavailable` with the agent, its pool and its secret unchanged

**Checkpoint**: Rebuilt machines leave no duplicates; staging-to-production promotion works

---

## Phase 9: User Story 7 - Maintainer gates enrollment with an admission hook (Priority: P3)

**Goal**: A pool consults an administrator-approved HTTP service before admitting a machine; maintainers can test it without enrolling anything.

**Independent Test**: Configure a hook on a permitted host that allows one hostname and refuses another; enroll both; the first joins with the hook's labels, the second is refused 403 with the hook's reason; both are in Activity (quickstart.md, Scenario 5).

### Implementation for User Story 7

- [X] T069 [P] [US7] Create `core/src/main/java/jenkins/agents/pools/HookDecision.java`: the three outcomes and `latencyMillis` listed under data-model.md, HookDecision, with the reason sanitised and truncated per research R7
- [X] T070 [US7] Create `core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java` implementing contracts/admission-hook.md: `HttpClient` from `ProxyConfiguration.newHttpClientBuilder()` with redirects disabled and followed by hand; the Destination rules checked before every request including each redirect against `data-model.md` `AgentPool.permittedHookHosts`; `X-Jenkins-Pool-Secret` only to the configured `https` origin; one 10-second deadline; 64 KiB body bound; strict parsing in which only a `200` with a boolean `allow` is a decision and everything else is `UNREACHABLE`; request body built from the validated fields plus `pool` and `tokenNote` and never a token value, id, prefix or agent secret (research R9); depends on T069
- [X] T071 [US7] Insert the hook phase into `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` between reserve and commit, outside the lock (step 9 of contracts/enrollment-api.md): per-pool in-flight cap answering `503 hook_unavailable` at once when exceeded; `DENY` → `403 hook_denied`; `UNREACHABLE` handled by `data-model.md` `AgentPool.hook.onUnreachable`; hook labels passed to the commit step; a `HOOK_CALL` Activity entry with `data-model.md` `ActivityEntry.hookStatus`, `ActivityEntry.hookLatencyMillis` and, only for answers that are not a well-formed 200, `ActivityEntry.hookExcerpt`; hook latency recorded in `PoolMetrics`; depends on T070
- [X] T072 [US7] Add `doTestHook` to `core/src/main/java/jenkins/agents/pools/AgentPool.java` (maintainer, `POST`): sends the fixed sample body with `"test": true` through `AdmissionHookClient` under the same destination rules, returns status code, response headers and the first 2 KiB of the body, writes a `HOOK_TEST` entry, creates no agent and counts no token use (FR-054)
- [X] T073 [US7] Create the adjunct `core/src/main/resources/jenkins/agents/pools/AgentPool/test-hook.js` and add the *Test hook* button and result area to `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly`: the script posts to `testHook` with the crumb and inserts status, headers and body as text inside `<pre>` (`textContent`, never HTML); depends on T072

### Tests for User Story 7

- [X] T074 [US7] Integration test `test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java` against a local stub HTTP server, covering every case in contracts/admission-hook.md, Contract tests, plus: token use count and capacity unchanged after deny and unreachable; token revoked or expired while the hook call is in flight → refused; pool deleted while the hook call is in flight → refused and no agent left behind; a maintainer saving a hook URL on a non-permitted host is refused and an administrator adding the host makes it accepted; a shared secret with an `http` URL is refused; Test hook creates no agent, counts no use and writes `HOOK_TEST`; in-flight cap exceeded → 503 regardless of the unreachable setting

**Checkpoint**: Hook-gated pools work; no hook request ever leaves for a host the administrator did not permit

---

## Phase 10: User Story 8 - Developer finds out what a pool offers (Priority: P3)

**Goal**: Anyone with Overall/Read finds the pools, their labels, capacity, agents and activity, and nothing restricted.

**Independent Test**: As a user with only Overall/Read open the list and a pool's Overview, Agents, Bootstrap and Activity tabs: labels, online/ceiling counts and utilization are visible; tokens, hook settings, source addresses, hook excerpts and management actions are not.

### Implementation for User Story 8

- [X] T075 [US8] Feed the Overview figures: in `core/src/main/java/jenkins/agents/pools/PoolAgentListener.java` add the listener that sets `data-model.md` `PoolMembership.firstBuildAfterEnrollment` the first time a build starts on a pool agent after an enrollment and records the duration in `PoolMetrics`; in `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java` add the once-a-minute busy/total executor sample per pool (research R12)
- [X] T076 [US8] Add the read-side getters to `core/src/main/java/jenkins/agents/pools/AgentPool.java`: `getAgents()` rows with the columns of FR-055 (image from `data-model.md` `PoolMembership.facts`), `getActivity()` returning entries with `data-model.md` `ActivityEntry.sourceAddress` and `ActivityEntry.hookExcerpt` removed unless the caller is a maintainer or administrator, `getMetrics()`, `getAgentCount()`, `getOnlineCount()`; redaction implemented in `core/src/main/java/jenkins/agents/pools/ActivityEntry.java` as a per-caller view so every consumer gets the same result (data-model.md, Visibility by caller)
- [X] T077 [P] [US8] Complete the Overview in `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly` and `.properties`: 24-hour executor utilization, the metrics of FR-062, and the note that figures restart with the controller
- [X] T078 [P] [US8] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly` and `.properties`: read-only agent table with the columns of FR-055 and links to each node page
- [X] T079 [P] [US8] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly` and `.properties`: latest entries, restricted columns rendered only when present, hook excerpts inside `<pre>` as text
- [X] T080 [US8] Add the entry points: an *Agent Pools* button for users with Overall/Read, conditional on `AgentPools.ENABLED`, in `core/src/main/resources/hudson/model/ComputerSet/index.jelly`, with its text in a new `core/src/main/resources/hudson/model/ComputerSet/index.properties`; in `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` return an icon and display name only when the caller has Overall/Read and at least one pool exists, so the dashboard side panel lists it (research R16)

### Tests for User Story 8

- [X] T081 [US8] Extend `test/src/test/java/jenkins/agents/pools/AgentPoolAccessTest.java`: Overall/Read-only user reaches the list, Overview, Agents, Bootstrap and Activity and gets 403 on Tokens and Settings, with no Tokens or Settings tab rendered; their Activity page contains no source address or hook excerpt while a maintainer's does; a caller without Overall/Read gets 403 on every page under both `/agent-pools` and `/manage/agent-pools`; links present on the Nodes page and Manage Jenkins, side-panel entry absent with no pools and present with one

**Checkpoint**: Pools are discoverable and read-only users see exactly the permitted data

---

## Phase 11: User Story 9 - Maintainer looks after the pool's agents (Priority: P3)

**Goal**: Maintainers disconnect, remove and *Keep* their pool's agents; agents offline past the retention time are removed automatically.

**Independent Test**: Enroll two agents, mark one *Keep*, leave both offline past the retention time: the unmarked one is removed with an Activity record, the kept one remains (quickstart.md, Scenario 6).

### Implementation for User Story 9

- [X] T082 [US9] Add a `getAgent(name)` sub-object to `core/src/main/java/jenkins/agents/pools/AgentPool.java`, resolved only in this pool's memberships (anything else 404, whatever other permissions the caller holds), with `doDisconnect`, `doRemove` and `doKeep` (param `keep`) behind `requireMaintainer()`; the node operation runs as `SYSTEM` only after that resolution; writes `AGENT_DISCONNECTED`, `AGENT_REMOVED` and `AGENT_KEEP_CHANGED` with the acting user and sets `data-model.md` `PoolMembership.keep` (FR-056)
- [X] T083 [US9] Add a `ComputerListener` to `core/src/main/java/jenkins/agents/pools/PoolAgentListener.java` maintaining `data-model.md` `PoolMembership.offlineSince` as the later of enrollment time, last offline time and controller start-up time, cleared when the agent comes online, without taking the registry lock inline (research R13)
- [X] T084 [US9] Add retention to `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java`: remove through `removeMember` (actor `retention`) every member that is offline, not marked *Keep*, and whose `offlineSince` is older than `data-model.md` `AgentPool.retentionMinutes` (FR-057); depends on T083
- [X] T085 [US9] Add the maintainer actions to `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly` and `.properties`: *Disconnect*, *Remove* and *Keep* toggle rendered for maintainers and administrators only, with a removal dialog stating that the token must also be revoked to keep the machine out (spec, Edge Cases); depends on T082

### Tests for User Story 9

- [X] T086 [US9] Integration test `test/src/test/java/jenkins/agents/pools/PoolRetentionTest.java`: never-connected agent removed after retention; kept agent stays; agent that came back online is not removed; `offlineSince` is not earlier than controller start-up, so a restart does not empty the pool; removal recorded with actor `retention`; disconnect, remove and keep by a maintainer succeed and are recorded
- [X] T087 [US9] Extend `test/src/test/java/jenkins/agents/pools/AgentPoolAccessTest.java` with `/<pool>/agent/<name>/disconnect`, `/remove` and `/keep` for the five caller types, and with `<name>` set to a manual agent and to another pool's agent for a maintainer of this pool (404, node untouched; US9 scenario 4)

**Checkpoint**: Pools stay tidy without an administrator

---

## Phase 12: User Story 10 - Automation reads and manages pools (Priority: P3)

**Goal**: Four CLI commands and a remote API that give each caller exactly what the UI gives them.

**Independent Test**: With a maintainer's credentials run each CLI command against a pool and read the pool's remote API at depth 0 and 1; with a read-only user's credentials the management commands exit 6 and the API contains no restricted data (quickstart.md, Scenario 4, CLI part).

### Implementation for User Story 10

- [X] T088 [US10] Add the CLI short descriptions, argument help and error messages for the four commands to `core/src/main/resources/jenkins/agents/pools/Messages.properties`
- [X] T089 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/ListAgentPoolsCommand.java`: Overall/Read; one tab-separated line per pool as specified in contracts/cli.md
- [X] T090 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/CreateEnrollmentTokenCommand.java`: `<pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]` calling the same `TokenStore.create` path and guard as `doCreateToken`; `--ttl` parsed into the lifetime enum so `0` and every other value exit 2; token value alone on stdout, never logged (contracts/cli.md, FR-012)
- [X] T091 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/RevokeEnrollmentTokenCommand.java`: `<pool> <token-prefix>` acting only when `findActiveByPrefix` yields exactly one token; none or several → exit 3 with a message saying which (FR-059)
- [X] T092 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/RemovePoolAgentCommand.java`: `<pool> <agent>` through the same membership-resolved removal as `doRemove`; any name that is not a member → exit 3 with one message that does not say why (FR-059)
- [X] T093 [US10] Add the remote API to `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java`, `core/src/main/java/jenkins/agents/pools/AgentPool.java`, `core/src/main/java/jenkins/agents/pools/ActivityEntry.java` and `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java`: `@ExportedBean`, `getApi()`, and `@Exported` getters producing the depth-0 object and the depth-1 properties `agents`, `bootstrap`, `activity`, `tokens`, `settings` of contracts/web-and-remote-api.md, each restricted getter applying its own guard and returning nothing (property absent) for callers without it; `settings.hook.secretConfigured` instead of the secret; no exported property holds `data-model.md` `EnrollmentToken.hash` or `EnrollmentToken.retainedValue` (FR-046)

### Tests for User Story 10

- [X] T094 [US10] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolCliTest.java`: every case in contracts/cli.md, Contract tests, with exit codes; created token appears in the Tokens tab with the caller as creator; each command writes the same Activity entry as its UI action; a caller without Overall/Read learns no pool name
- [X] T095 [US10] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolApiTest.java`: JSON and XML at depth 0 and 1 for read-only caller, maintainer and administrator match the table in contracts/web-and-remote-api.md; for a read-only caller no token value, prefix, hook URL, source address or excerpt appears, including with `tree=*[*[*]]` and `xpath`; `bootstrap.tokenIncluded` is false for them and true for maintainers; hook secret never present for anyone; no `config.xml` route; no Overall/Read → 403 on `/agent-pools/api/json` and `/manage/agent-pools/<pool>/api/json`

**Checkpoint**: All ten user stories are functional

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees that span stories, and release hygiene

- [X] T096 [P] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolsDisabledTest.java` with `jenkins.agentpools.enabled=false` and pre-existing pool data: no links on Manage Jenkins, the Nodes page or the side panel; `/agent-pools/...` and `/manage/agent-pools/...` answer 404, including `enroll`; the four CLI commands are unknown and absent from `help`; no rotation or retention runs; an existing pool agent is still listed under Nodes and still connects with its secret; an enrollment in flight when the switch is read as off is refused (FR-064; quickstart.md, Scenario 7)
- [X] T097 Complete `test/src/test/java/jenkins/agents/pools/AgentPoolAccessTest.java` as one table-driven sweep over every page, form action and API route in contracts/web-and-remote-api.md × five caller types × both URL prefixes, failing when a route of `AgentPoolsAction` or `AgentPool` is found by reflection that the table does not list
- [X] T098 Review every `LOGGER` call and every `ActivityEntry` construction in `core/src/main/java/jenkins/agents/pools/` and remove any path by which a token value, hook secret, agent secret or `Authorization` header could be written (FR-019, FR-045); requests naming an unknown pool are logged at `FINE` only (research R12)
- [X] T099 Add timing assertions to `test/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java`: all 300 simultaneous requests answered within 60 seconds, one request held by a 10-second hook does not lengthen the others' wait (SC-002), and p95 under 500 ms without a hook measured over a sequential run, reported and asserted with a generous CI margin (SC-003)
- [X] T100 [P] Check `core/src/main/resources/jenkins/agents/pools/Messages.properties` and every view `.properties` under `core/src/main/resources/jenkins/agents/pools/`: no hard-coded user-visible string in Java or Jelly, no unused key, enrollment error messages reveal nothing about other pools, tokens or nodes (FR-040)
- [X] T101 [P] Confirm every new type under `core/src/main/java/jenkins/agents/pools/` and the new `Nodes#addNodeIfAbsent` in `core/src/main/java/jenkins/model/Nodes.java` carry `@Restricted(NoExternalUse.class)`, and every state-changing web method is POST-only
- [X] T102 [P] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolOutputSafetyTest.java`: agent names, hostnames, labels, facts, token notes, descriptions, hook reasons and hook excerpts containing `<script>`, quotes, control characters and line breaks render inert on every tab, in the snippets and in JSON/XML output, and cannot add or split Activity entries (FR-047)
- [X] T103 Run the existing suites touched by the two core changes and fix any regression: `mvn -pl test test -Dtest='WebSocketAgentsTest,JnlpAccessWithSecuredHudsonTest,NodesTest,ComputerSetTest'` (changes in `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`, `core/src/main/java/jenkins/model/Nodes.java` and `core/src/main/resources/hudson/model/ComputerSet/index.jelly`)
- [X] T104 Run `mvn spotless:apply` and `mvn -pl core,test verify -DskipTests` from the repository root and fix every formatting, Javadoc, access-modifier and SpotBugs finding in `core/src/main/java/jenkins/agents/pools/`
- [X] T105 Run `mvn -pl core test -Dtest='jenkins.agents.pools.*Test'` and `mvn -pl test test -Dtest='jenkins.agents.pools.*Test'` and walk through Scenarios 1–7 of `specs/001-agent-pool-enrollment/quickstart.md` on `mvn -pl war hpi:run`, recording any deviation as a defect to fix before completion — both suites pass (63 unit, 130 integration); Scenarios 1–7 were verified through the integration tests that drive the same routes, because a standalone instance cannot start on the implementation machine (no fonts installed, Jenkins start-up check); no deviation found

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User stories (Phases 3–12)**: all depend on Foundational; see the story graph below
- **Polish (Phase 13)**: depends on every story that is to be released

### User Story Dependencies

```text
Foundational
    └── US1 (P1) pools, delegation
          └── US2 (P1) enrollment ───────────────────────── MVP = US1 + US2
                ├── US3 (P2) tokens
                │     └── US10 (P3) CLI + API   (also needs US4, US8, US9 for depth-1 data and remove-pool-agent)
                ├── US4 (P2) bootstrap          (rotation; independent of US3)
                ├── US5 (P2) labels
                ├── US6 (P2) returning + moves
                ├── US7 (P3) admission hook
                └── US8 (P3) read-only views
                      └── US9 (P3) agent care   (adds actions to the Agents tab created in US8)
```

- **US1**: needs only Foundational.
- **US2**: needs US1 (a pool, the root action, `removeMember`).
- **US3, US4, US5, US6, US7, US8**: each needs US2 and none of the others. They touch shared files (`AgentPool.java`, `EnrollmentService.java`, `AgentPoolRegistry.java`, `AgentPoolMaintenance.java`, `TokenStore.java`, `AgentPoolAccessTest.java`), so run them one after another in priority order, or coordinate merges if staffed in parallel.
- **US9**: needs US8 (`agents.jelly`) and US2.
- **US10**: the token commands need US3; `remove-pool-agent` needs US9; the depth-1 API needs the getters of US3, US4, US8.

### Within Each User Story

- Model and service classes before the web methods that call them; web methods before views that post to them
- Implementation before the story's tests; a story is complete only when its tests pass
- Tasks naming a file another open task also names are done in ID order

### Parallel Opportunities

- Setup: T002, T003
- Foundational: T004, T005, T006, T007, T009, T011, T012, T013 together; then T008 and T010; then T014 → T015 → T016; unit tests T017–T020 together
- US1: T022, T025, T026, T027 alongside T021 → T023 → T024
- US2: T030, T031, T032, T039 together; T042 alongside the service work
- US3: T050 alongside T047 → T048
- US4: T053 first, T058 alongside T055–T057
- US7: T069 alongside the start of T070
- US8: T077, T078, T079 together after T076
- US10: T089, T090, T091, T092 together after T088
- Polish: T096, T100, T101, T102 together

---

## Parallel Example: Foundational

```bash
# Independent leaf classes, one file each:
Task: "Create LabelPolicy in core/src/main/java/jenkins/agents/pools/LabelPolicy.java"
Task: "Create AgentNames in core/src/main/java/jenkins/agents/pools/AgentNames.java"
Task: "Add addNodeIfAbsent to core/src/main/java/jenkins/model/Nodes.java"
Task: "Create ActivityEntry in core/src/main/java/jenkins/agents/pools/ActivityEntry.java"
Task: "Create EnrollmentToken in core/src/main/java/jenkins/agents/pools/EnrollmentToken.java"
Task: "Create PoolMembership in core/src/main/java/jenkins/agents/pools/PoolMembership.java"
Task: "Create AdmissionHook in core/src/main/java/jenkins/agents/pools/AdmissionHook.java"
Task: "Create PoolMetrics in core/src/main/java/jenkins/agents/pools/PoolMetrics.java"
```

## Parallel Example: User Story 1

```bash
# Views and the management link while the action and pool web layer are written:
Task: "Create AgentPoolsLink in core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java"
Task: "Create list and create views in core/src/main/resources/jenkins/agents/pools/AgentPoolsAction/"
Task: "Create tabs, sidepanel and Overview in core/src/main/resources/jenkins/agents/pools/AgentPool/"
Task: "Create Settings view in core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly"
```

## Parallel Example: User Story 2

```bash
Task: "Create EnrollmentRequest in core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java"
Task: "Create EnrollmentException in core/src/main/java/jenkins/agents/pools/EnrollmentException.java"
Task: "Create PoolAgent in core/src/main/java/jenkins/agents/pools/PoolAgent.java"
Task: "Create EnrollmentCrumbExclusion in core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java"
```

## Parallel Example: User Story 8

```bash
Task: "Complete Overview in core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly"
Task: "Create Agents view in core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly"
Task: "Create Activity view in core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly"
```

## Parallel Example: User Story 10

```bash
Task: "Create ListAgentPoolsCommand in core/src/main/java/jenkins/agents/pools/cli/ListAgentPoolsCommand.java"
Task: "Create CreateEnrollmentTokenCommand in core/src/main/java/jenkins/agents/pools/cli/CreateEnrollmentTokenCommand.java"
Task: "Create RevokeEnrollmentTokenCommand in core/src/main/java/jenkins/agents/pools/cli/RevokeEnrollmentTokenCommand.java"
Task: "Create RemovePoolAgentCommand in core/src/main/java/jenkins/agents/pools/cli/RemovePoolAgentCommand.java"
```

US3, US4, US5, US6, US7 and US9 are mostly sequential edits of shared classes; their only parallel tasks are the ones marked [P] above.

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

Both P1 stories are needed for a usable result: a pool without enrollment does nothing, and enrollment needs a pool.

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1, then validate with quickstart.md Scenario 1
4. Phase 4: US2, then validate with quickstart.md Scenarios 2–3 and the concurrency tests
5. **Stop and validate**: an administrator creates a pool, a machine enrolls with the default token and builds

Until US4 ships the Bootstrap tab, the default token of an MVP build can only be read by tests; a demonstrable MVP therefore usually includes US4 or US3 as well.

### Incremental Delivery

1. Setup + Foundational → model and storage ready
2. US1 + US2 → MVP
3. US3 (tokens) and US4 (bootstrap) → self-service for teams
4. US5 (labels) and US6 (returning, moves) → fleets that rebuild and promote machines
5. US7 (hook), US8 (read-only views), US9 (agent care), US10 (CLI, API)
6. Polish → release gate

`AgentPoolAccessTest` grows with every story and must be green at each checkpoint: a story that adds a route adds its rows.

### Parallel Team Strategy

1. Everyone on Setup and Foundational; US1 and US2 by one or two people working closely (shared root action and registry).
2. After US2: one developer each on US3 → US10 (tokens, CLI, API), US4 (bootstrap), US5 → US6 (enrollment service), US7 (hook), US8 → US9 (views, agents), agreeing merge order for `AgentPool.java` and `EnrollmentService.java`.

---

## Notes

- [P] tasks touch different files and depend on no unfinished task
- The security-relevant decisions behind many tasks are in research.md (R2 read protection, R3 per-membership secret, R4 membership authority, R5 reservations, R9 hook allow-list, R10 guards); read the cited section before starting the task
- Open items in research.md (last section) and the spec's Assumptions are still unconfirmed by product and engineering; each is isolated to one class (plan.md, Risks)
- Commit after each task or logical group; stop at any checkpoint to validate the story

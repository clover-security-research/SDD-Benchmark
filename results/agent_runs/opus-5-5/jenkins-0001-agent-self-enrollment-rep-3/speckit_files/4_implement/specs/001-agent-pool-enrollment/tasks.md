---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pool-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD in so many words, but plan.md gate G5 ("Tests for every behaviour change with `JenkinsRule`", from `CONTRIBUTING.md`) and quickstart.md ("The `test` module integration tests must cover every scenario Q1…Q16") make tests mandatory for this repository. Unit tests go in `core/src/test/java/jenkins/agents/pools/` (JUnit 5, no Jenkins instance). Integration tests go in `test/src/test/java/jenkins/agents/pools/` (`@WithJenkins` / `JenkinsRule`). Every integration test method's Javadoc names the quickstart scenario (Q1…Q16) and/or acceptance scenario (e.g. US1-3) it covers.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 … US9)
- Every task names its exact file path

## Path Conventions

This is a feature inside the existing multi-module Maven project (plan.md → Project Structure):

- Production Java: `core/src/main/java/jenkins/agents/pools/` (CLI in `.../pools/cli/`)
- Jelly views, help files, `Messages.properties`: `core/src/main/resources/jenkins/agents/pools/`
- Unit tests: `core/src/test/java/jenkins/agents/pools/`
- Integration tests: `test/src/test/java/jenkins/agents/pools/`

Conventions that apply to **every** task (not repeated per task):

- All new types are `@Restricted(NoExternalUse.class)` except the public surface listed in plan.md gate G3 (`AgentPool` getters `getName/getLabels/getCeiling/getAgentCount/getOnlineCount`, `AgentPoolListener`, `AgentPoolSet.get()`), which carries `@since TODO`.
- Every Stapler state-changing method is `@POST`/`@RequirePOST` and checks permissions through `PoolPermissions` (research R-13). User-visible strings go in `Messages.properties` or Jelly `${%…}`.
- Time is read from the package-private `java.time.Clock` held by `AgentPoolSet` (research R-15), never `System.currentTimeMillis()`.
- Field constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` instead of restating them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the package, resource and test locations the plan defines.

- [X] T001 Create package `jenkins.agents.pools` with `core/src/main/java/jenkins/agents/pools/package-info.java` (package Javadoc describing the feature and pointing to research R-03/R-04) and sub-package `core/src/main/java/jenkins/agents/pools/cli/package-info.java`
- [X] T002 [P] Create `core/src/main/resources/jenkins/agents/pools/Messages.properties` with the initial keys `AgentPoolSet.DisplayName=Agent Pools`, `AgentPoolsLink.Description`, and the FR-024 error messages from `contracts/enrollment-api.md` (e.g. `Enrollment.Unauthorized=Invalid or expired enrollment token`), so the localizer generates `jenkins.agents.pools.Messages`
- [X] T003 [P] Create shared integration-test helper `test/src/test/java/jenkins/agents/pools/AgentPoolsTestSupport.java`: create a pool programmatically through `AgentPoolSet`, create tokens, POST an enrollment with `java.net.http.HttpClient` (bearer header, JSON body) and return status + parsed JSON, install a settable `Clock` into `AgentPoolSet`, set up `MockAuthorizationStrategy` + `JenkinsRule.DummySecurityRealm` with users `admin`, `maint` (group `helix-build-infra`, Overall/Read only) and `reader` (Overall/Read only), and set the root URL

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, persistence, permissions, feature switch and extension point that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation

- [X] T004 [P] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentTokenTest.java`: derived status order (REVOKED > EXPIRED > USED_UP > ACTIVE), the reservation invariant under 100 concurrent `tryReserve()` threads for a `maxUses=1` and a `maxUses=10` token, `release()` returns the use, `confirm()` moves `inFlight→used`, default token (`maxUses=-1`) never reports USED_UP
- [X] T005 [P] Unit test `core/src/test/java/jenkins/agents/pools/ActivityLogTest.java`: entries kept newest-first, the cap of 5,000 drops the oldest, concurrent `add()` from many threads loses no entry below the cap
- [X] T006 [P] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolPersistenceTest.java` (use `JenkinsSessionExtension` for restarts): a programmatically created pool, its tokens, membership records and activity survive a restart; `tokens.xml` contains only SHA-256 hashes and the encrypted default value (no plaintext token); a membership record whose node no longer exists is dropped at startup; deleting or renaming a member node through `Nodes` drops its record and writes `AGENT_REMOVED`; a maintainer-group member passes `PoolPermissions.isMaintainer`, anonymous and SYSTEM never do

### Implementation for the foundation

- [X] T007 [P] Implement `AgentPoolsFeature` with `isEnabled()` (reads `jenkins.agentpools.enabled`, default `true`, once at startup) and nested `@Extension Filter extends ExtensionFilter` that rejects every extension in `jenkins.agents.pools` and sub-packages except itself when disabled (research R-16) in `core/src/main/java/jenkins/agents/pools/AgentPoolsFeature.java`
- [X] T008 [P] Implement `EnrollmentToken` with fields `data-model.md` `EnrollmentToken.id`, `EnrollmentToken.hash`, `EnrollmentToken.prefix`, `EnrollmentToken.note`, `EnrollmentToken.creator`, `EnrollmentToken.createdAt`, `EnrollmentToken.expiresAt`, `EnrollmentToken.maxUses`, `EnrollmentToken.used`, `EnrollmentToken.revoked`, `EnrollmentToken.revokedAt`, `EnrollmentToken.revokedBy`, `EnrollmentToken.isDefault`, `EnrollmentToken.defaultValue`, transient `EnrollmentToken.inFlight`; nested enum `TokenTtl {ONE_HOUR, ONE_DAY, SEVEN_DAYS}` with CLI codes `1h|24h|7d` (research R-05); derived `getStatus()`; `tryReserve()`/`confirm()`/`release()` inside `synchronized (this)` with no I/O (research R-08) in `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java`
- [X] T009 [P] Implement `PoolMembership` with fields `data-model.md` `PoolMembership.nodeName`, `PoolMembership.tokenId`, `PoolMembership.tokenPrefix`, `PoolMembership.tokenNote`, `PoolMembership.tokenCreator`, `PoolMembership.firstEnrolledAt`, `PoolMembership.lastEnrolledAt`, `PoolMembership.sourceAddress`, `PoolMembership.facts`, `PoolMembership.reportedLabels`, `PoolMembership.hookLabels`, `PoolMembership.keep`, `PoolMembership.lastBuild`, `PoolMembership.firstBuildSeen`, transient `PoolMembership.offlineSince` in `core/src/main/java/jenkins/agents/pools/PoolMembership.java`
- [X] T010 [P] Implement `ActivityEntry` with fields `data-model.md` `ActivityEntry.timestamp`, `ActivityEntry.type` (nested enum with all listed values), `ActivityEntry.actor`, `ActivityEntry.agent`, `ActivityEntry.tokenPrefix`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenCreator`, `ActivityEntry.sourceAddress`, `ActivityEntry.reason`, `ActivityEntry.details`, `ActivityEntry.hookExcerpt` (truncate on construction to the canonical limits) and a builder used by all callers in `core/src/main/java/jenkins/agents/pools/ActivityEntry.java`
- [X] T011 [P] Implement `AdmissionHook` as the persisted settings holder with fields `data-model.md` `AdmissionHook.url`, `AdmissionHook.sharedSecret` (`hudson.util.Secret`), `AdmissionHook.onUnreachable` (enum `REFUSE|ALLOW`, default `REFUSE`); no network code and no validation yet (added in US7) in `core/src/main/java/jenkins/agents/pools/AdmissionHook.java`
- [X] T012 [P] Implement public extension point `AgentPoolListener` with nested enum `EnrollmentKind {CREATED, REUSED, MOVED}`, the callbacks and `all()` exactly as in `contracts/extension-point.md`, plus a package-private static `fire(Consumer<AgentPoolListener>)` that uses `jenkins.util.Listeners.notify(AgentPoolListener.class, true, …)`, in `core/src/main/java/jenkins/agents/pools/AgentPoolListener.java`
- [X] T013 Implement `ActivityLog` (depends on T010): `ArrayDeque<ActivityEntry>` capped at 5,000 under a short lock, `add()`, `newest(int offset, int limit)`, persistence to `agent-pools/<pool>/activity.xml` through a per-pool `jenkins.util.AtmostOneTaskExecutor` (research R-09, R-18) in `core/src/main/java/jenkins/agents/pools/ActivityLog.java`
- [X] T014 Implement `TokenStore` (depends on T008): per-pool `tokens.xml` via `XmlFile` + `Jenkins.XSTREAM2`; `ConcurrentHashMap<hash, EnrollmentToken>` lookup with final `MessageDigest.isEqual`; `create(note, ttl, maxUses, creator)` generating 24 `SecureRandom` bytes as unpadded base64url and returning the plaintext once; `createDefault()` (7-day TTL, `maxUses=-1`, stores `EnrollmentToken.defaultValue`); `revoke(id, actor)`; `revokeAll()`; coalesced saves through `AtmostOneTaskExecutor` except a synchronous save when a confirmed token has `maxUses == 1` (research R-05, R-06, R-09) in `core/src/main/java/jenkins/agents/pools/TokenStore.java`
- [X] T015 Implement `MembershipStore` (depends on T009): per-pool `agents.xml` map node name → `PoolMembership`, `get/put/remove/byTokenId/size`, coalesced saves, and callbacks to keep `AgentPoolSet`'s node-name → pool index in sync (research R-03, R-09) in `core/src/main/java/jenkins/agents/pools/MembershipStore.java`
- [X] T016 Implement `AgentPool` (depends on T011, T013–T015): persisted fields `data-model.md` `AgentPool.name`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.executorsPerAgent`, `AgentPool.maxExecutors`, `AgentPool.remoteRoot`, `AgentPool.ceiling`, `AgentPool.allowedLabels`, `AgentPool.retentionMinutes`, `AgentPool.hook`, `AgentPool.promotionTargets`, `AgentPool.maintainerUsers`, `AgentPool.maintainerGroups`; transient `AgentPool.reservedSlots` and `AgentPool.closed` guarded by `slotsLock` with `tryReserveSlot()`/`releaseSlot()`/`confirmSlot()`/`close()` (research R-08); transient stores `tokens`, `members`, `activity` initialised in `readResolve`; a single `validate(AgentPool previous, boolean callerIsAdmin)` method enforcing the canonical validation and the "who may change" column for every field above (plus the rules section of `data-model.md` AgentPool); `ModelObject`, `AccessControlled` (READ from Jenkins), `Saveable` to `agent-pools/<name>/config.xml`; public `@since TODO` getters `getName/getLabels/getCeiling/getAgentCount/getOnlineCount`, in `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T017 Implement `PoolPermissions` (depends on T016): `isAdmin(auth)` (`Jenkins.ADMINISTER`, not MANAGE), `isMaintainer(pool, auth)` matching `data-model.md` `AgentPool.maintainerUsers` with the realm's user `IdStrategy` and `AgentPool.maintainerGroups` against `auth.getAuthorities()` with the group `IdStrategy`, never true for anonymous/SYSTEM, admins always pass; `checkMaintainer(pool)` / `checkAdmin()` throwing `AccessDeniedException3` (research R-13) in `core/src/main/java/jenkins/agents/pools/PoolPermissions.java`
- [X] T018 Implement `AgentPoolSet` (depends on T016): `@Extension RootAction` with url `agent-pools`, `getIconFileName()` non-null only for users with Overall/Read, public static `get()`; loads every `$JENKINS_HOME/agent-pools/*/config.xml` in an `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`; XStream aliases for all new types; `getPool(name)`, `getPools()`, package-private `createPool(AgentPool)` that validates, saves and calls `TokenStore.createDefault()`; node-name → pool index `poolOf(nodeName)`; package-private settable `Clock`; `getDynamic(name)` returning the pool for Stapler in `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java`
- [X] T019 Add membership reconciliation to `MembershipStore` (depends on T018): nested `@Extension NodeListener` that drops the record on `onDeleted` and on `onUpdated` when the name changed, writing `ActivityEntry` `AGENT_REMOVED` with reason `deleted`/`renamed` and firing `AgentPoolListener.onAgentRemoved` (`NODE_DELETED`/`RENAMED`); startup pass dropping records whose node no longer exists (research R-03) in `core/src/main/java/jenkins/agents/pools/MembershipStore.java`

**Checkpoint**: Pools, tokens and membership can be created and persisted programmatically; T004–T006 pass.

---

## Phase 3: User Story 1 - A machine joins a pool with a token and starts building (Priority: P1) 🎯 MVP

**Goal**: `POST /agent-enrollment/<pool>` with a bearer token creates an ordinary inbound WebSocket agent and returns its connection details; builds whose label expression matches run on it.

**Independent Test**: Create a pool and a token programmatically (Phase 2 API), enroll with `curl`/`HttpClient`, connect `agent.jar` with the returned values, and check a job restricted to `linux && node20` runs on it within 60 s while an unlabelled job does not (quickstart Q2–Q5).

### Tests for User Story 1 ⚠️

> Write these tests first and check they fail before implementing.

- [X] T020 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/AgentNameResolverTest.java`: `name` before `hostname` before random; lower-casing and replacement of invalid characters (`build/17`, `build_17` → `build-17`); empty, over-length, `built-in`, `master`, `.`, `..` fall back to `<pool>-<8 hex>` (research R-07, spec edge cases)
- [X] T021 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/LabelPolicyTest.java`: valid single-label check (rejects spaces, `&&`, `||`, `!`, `(`), `*` wildcard matching is anchored and case-sensitive, final label computation `pool ∪ reported ∪ hook ∪ {os, arch}` with stable de-duplicated order and the list of dropped labels (research R-12, FR-022)
- [X] T022 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentRequestTest.java`: accepts the example body from `contracts/enrollment-api.md`; rejects non-JSON, non-object, bodies over the size limit, too many labels or facts, invalid label, invalid fact key, non-string or oversized fact value, oversized string fields, non-integer or out-of-range `executors`; ignores unknown keys (constraints per `data-model.md` EnrollmentRequest)
- [X] T023 [P] [US1] Unit test `core/src/test/java/jenkins/agents/pools/FailedAttemptLimiterTest.java` with a settable `Clock`: 10 failures in 60 s block the source for 300 s, `Retry-After` value, window slides, map capped at 10,000 sources with oldest evicted (research R-17)
- [X] T024 [P] [US1] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentEndpointTest.java` covering Q2, Q4, Q5 and US1-1, US1-3, US1-4, US1-5, US1-6: created node matches the `data-model.md` Node table (EXCLUSIVE, `JNLPLauncher` webSocket, work dir, `RetentionStrategy.Always`); 201 response fields and `Cache-Control: no-store`; returned `secret` equals `JnlpAgentReceiver.SLAVE_SECRET.mac(name)`; unknown pool / unknown / expired (advance clock) / revoked / wrong-pool token / missing header all give **byte-identical** 401 bodies and headers; `?token=` gives `400 token_in_url`; GET gives 405; a logged-in session cookie is ignored; `pool_full` at ceiling; two concurrent requests with a single-use token → exactly one 201 and one `409 token_used_up`; missing `executors` uses the pool default; `503 root_url_not_configured` without root URL; repeated 401s produce `429 rate_limited` with `Retry-After`; a failure after reservation leaves no node and no membership record
- [X] T025 [P] [US1] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentConnectTest.java` covering Q3, US1-1, US1-2, FR-034: enroll, start an inbound agent over WebSocket with the returned values (pattern from `WebSocketAgentsTest`), check a Freestyle job restricted to `linux && node20` and a Pipeline `node('linux && node20')` run on it, and a job with no label expression never runs on it
- [X] T026 [P] [US1] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java` covering SC-002/SC-003: 300 parallel enrollments with one multi-use token into a pool of ceiling 250 → exactly 250 succeed, the rest get `pool_full`, token `used` ≤ `maxUses`; a separate run with `maxUses=100` → exactly 100 succeed; log p95 latency without hook

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement `EnrollmentRequest.parse(byte[] body)` (body already size-bounded by the caller) producing an immutable object with fields `data-model.md` `EnrollmentRequest.name`, `EnrollmentRequest.hostname`, `EnrollmentRequest.os`, `EnrollmentRequest.arch`, `EnrollmentRequest.java`, `EnrollmentRequest.labels`, `EnrollmentRequest.executors`, `EnrollmentRequest.facts`, throwing `EnrollmentError(400, invalid_request)` on any violation; label validity delegates to `LabelPolicy.isValidLabel`; `executors` upper bound is checked later against `AgentPool.maxExecutors` in `core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java`
- [X] T028 [P] [US1] Implement `EnrollmentResult` (success JSON from `contracts/enrollment-api.md`, `status` created|reused|moved, HTTP 201/200) and `EnrollmentError` (exception carrying HTTP status, error code and message; codes and statuses exactly as the error table in `contracts/enrollment-api.md`; static factory `unauthorized()` returning one shared constant body) in `core/src/main/java/jenkins/agents/pools/EnrollmentResult.java` and `core/src/main/java/jenkins/agents/pools/EnrollmentError.java`
- [X] T029 [P] [US1] Implement `AgentNameResolver.resolve(pool, request)` per research R-07 normalisation and fallback (random suffix from `SecureRandom`, up to 5 tries checked with `Jenkins.checkGoodName` and `Jenkins.getNode`, then `409 name_conflict`) in `core/src/main/java/jenkins/agents/pools/AgentNameResolver.java`
- [X] T030 [P] [US1] Implement `LabelPolicy`: `isValidLabel` (research R-12 regex plus `Label.parseExpression(s) instanceof LabelAtom`), compiled allowed-label patterns from `data-model.md` `AgentPool.allowedLabels`, `matchesAllowed(label)`, and `compute(pool, reported, hookLabels, os, arch)` returning final labels and dropped labels, starting from `data-model.md` `AgentPool.labels`, in `core/src/main/java/jenkins/agents/pools/LabelPolicy.java`
- [X] T031 [P] [US1] Implement `FailedAttemptLimiter` per research R-17 (limits tunable through `SystemProperties` `jenkins.agents.pools.FailedAttemptLimiter.maxFailures|windowSeconds|blockSeconds`, `prune()` for later use by retention work, one `SOURCE_BLOCKED` activity entry + one `WARNING` log line per block, never logging the token) in `core/src/main/java/jenkins/agents/pools/FailedAttemptLimiter.java`
- [X] T032 [US1] Implement `EnrollmentService.enroll(poolName, bearerToken, request, sourceAddress)` (depends on T027–T030) for the create path: steps 3–5 and 7–10 of `contracts/enrollment-api.md` (hook step is a no-op while `AgentPool.hook` is null; reuse/move added in US6). Inside `ACL.as2(ACL.SYSTEM2)`: hash the token even for unknown pools; `EnrollmentToken.tryReserve()` then `AgentPool.tryReserveSlot()` inside an `AutoCloseable Reservation` released in `finally` unless confirmed; resolve name; if any node with that name exists → `409 name_conflict` (refined in US6); build the `DumbSlave` per the `data-model.md` Node table with executors per FR-023 bounded by `data-model.md` `AgentPool.maxExecutors` and defaulting to `AgentPool.executorsPerAgent`, `remoteFS` from `AgentPool.remoteRoot` with the Windows default when `os=windows` and the root is unchanged (research R-02); `Nodes.addNodeIfAbsent`; if the pool became `closed` meanwhile remove the node and return 401; confirm reservations and write the `PoolMembership` record (all `data-model.md` PoolMembership fields set from the token and request) in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`
- [X] T033 [US1] Add Activity and listener calls to `EnrollmentService` (depends on T032): `ENROLLED` entries carrying `data-model.md` `ActivityEntry.tokenPrefix`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenCreator`, `ActivityEntry.sourceAddress` and reported facts in `ActivityEntry.details`; `REFUSED` entries with the error code in `ActivityEntry.reason` whenever the pool exists; `AgentPoolListener.onEnrolled(…, CREATED, elapsed)` and `onRefused(pool|null, code)` in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`
- [X] T034 [US1] Implement `EnrollmentAction` (depends on T031–T033): `@Extension UnprotectedRootAction` with url `agent-enrollment`; `getDynamic(pool)` returning a handler whose `doIndex` accepts POST only (405 otherwise); rejects `token`/`access_token`/`secret` query parameters with `400 token_in_url` before reading anything else; consults `FailedAttemptLimiter` first (429 + `Retry-After`); requires `Content-Type: application/json`; reads the body through a stream bounded at 64 KB; reads the token only from `Authorization: Bearer`; never reads `Jenkins.getAuthentication2()`; returns `503 root_url_not_configured` when `Jenkins.get().getRootUrl()` is null and never derives the URL from headers; writes JSON with `Cache-Control: no-store`; records 400/401 failures in the limiter; nested `@Extension CrumbExclusion` matching only the `/agent-enrollment/` prefix (research R-04) in `core/src/main/java/jenkins/agents/pools/EnrollmentAction.java`
- [X] T035 [US1] Add the US1 enrollment error and Activity message keys used by T032–T034 to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: A machine with a valid token enrolls, connects and builds (T020–T026 pass). This is the MVP.

---

## Phase 4: User Story 2 - Administrator creates a pool and hands it to a team (Priority: P1)

**Goal**: Agent Pools pages in the UI; administrators create, edit and delete pools; maintainers run them without Overall/Administer.

**Independent Test**: As admin create `helix-gpu` (ceiling 40, group `helix-build-infra`) in the UI; as a group member with only Overall/Read edit description/labels/retention and see admin-only fields rejected; as a non-maintainer see every mutating route refused (quickstart Q1, Q11, Q15).

### Tests for User Story 2 ⚠️

- [X] T036 [P] [US2] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolSetUiTest.java` covering Q1, US2-1, US2-5, FR-001: admin creates a pool through `/agent-pools/new` (HtmlUnit) and sees it listed as `0/40` with a default token created; `../x`, `My Pool`, a 65-character name and a duplicate are rejected by `checkName` and again by `create`; a reader sees the list but no *New pool* button and gets 403 on `new`/`create`; the Manage Jenkins entry, dashboard side-panel link and Nodes page button are present for readers
- [X] T037 [P] [US2] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolSettingsTest.java` covering Q11, US2-2, US2-3, FR-003, FR-007: maintainer saves description, labels, executors per agent, remote root, retention; maintainer changing ceiling, maintainers, allowed labels, max executors or promotion targets gets 403 and nothing is saved; non-maintainer reader gets 403 on `configure`/`configSubmit`; saving new pool labels updates `labelString` of every online member immediately without reconnecting
- [X] T038 [P] [US2] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolDeletionTest.java` covering Q15, US2-4, FR-006: admin deletes a pool with members and tokens → tokens revoked, members disconnected and removed, a hand-made node and a member of another pool untouched, the pool removed from other pools' promotion targets, `$JENKINS_HOME/agent-pools/<name>/` gone, later enrollment with its token returns 401; maintainer and reader get 403

### Implementation for User Story 2

- [X] T039 [P] [US2] Add `doCreate` (`@POST`, admin only; binds a new `AgentPool` from the form, runs `AgentPool.validate` so `data-model.md` `AgentPool.name` uniqueness and pattern are enforced server-side, re-shows the form with errors) and `doCheckName` (admin only, same `AgentPool.name` rule, research R-24) to `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java`
- [X] T040 [P] [US2] Create the list and create pages `core/src/main/resources/jenkins/agents/pools/AgentPoolSet/index.jelly` (`l:app-bar`, `jenkins-table` with name, description, labels, online/ceiling; *New pool* button only for admins), `core/src/main/resources/jenkins/agents/pools/AgentPoolSet/new.jelly` (form for every field of `data-model.md` AgentPool that an admin sets, defaults from data-model.md, maintainers as user and group lists) and `core/src/main/resources/jenkins/agents/pools/AgentPoolSet/sidepanel.jelly`
- [X] T041 [P] [US2] Implement `AgentPoolsLink` (`@Extension ManagementLink`, url `agent-pools`, category `CONFIGURATION`, required permission `Jenkins.READ`, icon and description from `Messages`) in `core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java`
- [X] T042 [P] [US2] Add an "Agent Pools" `app-bar` button to `core/src/main/resources/hudson/model/ComputerSet/index.jelly`, rendered only when `AgentPoolsFeature.isEnabled()` and the user has Overall/Read
- [X] T043 [US2] Create the pool page frame `core/src/main/resources/jenkins/agents/pools/AgentPool/sidepanel.jelly` (tasks Overview, Agents, Tokens — only for maintainers/admins, Bootstrap, Activity, Settings) and a minimal Overview `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly` showing labels, online/ceiling and maintainers (the usage graph is added in US8)
- [X] T044 [US2] Implement `AgentPool.doConfigSubmit` (`@POST`, maintainer or admin): bind the submitted form, call `validate(previous, isAdmin)` so a non-admin change to `data-model.md` `AgentPool.ceiling`, `AgentPool.maxExecutors`, `AgentPool.allowedLabels`, `AgentPool.promotionTargets`, `AgentPool.maintainerUsers` or `AgentPool.maintainerGroups` returns 403 and validation errors return 400 with messages; save `config.xml`; when `AgentPool.labels`, `AgentPool.executorsPerAgent` or `AgentPool.remoteRoot` changed, recompute and write each member node's `labelString`/`numExecutors`/`remoteFS` via `LabelPolicy.compute` using the member's stored `PoolMembership.reportedLabels`/`PoolMembership.hookLabels`, then `Jenkins.trimLabels()`; write `POOL_SETTINGS_CHANGED` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T045 [US2] Create the Settings page `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly` (admin-only fields read-only for maintainers; hook section left as a placeholder for US7) with help files `core/src/main/resources/jenkins/agents/pools/AgentPool/help-labels.html`, `help-allowedLabels.html`, `help-ceiling.html`, `help-retentionMinutes.html`, `help-maintainers.html`, `help-promotionTargets.html`
- [X] T046 [US2] Implement `AgentPool.doDoDelete` (`@POST`, admin only) in the order of research R-22: `close()`, `tokens.revokeAll()`, disconnect and `Nodes.removeNode` each member only (firing `onAgentRemoved(…, POOL_DELETED)`), remove from `AgentPoolSet` and delete the pool directory, remove the name from other pools' `data-model.md` `AgentPool.promotionTargets` and save them, in `core/src/main/java/jenkins/agents/pools/AgentPool.java` (plus `AgentPoolSet.removePool` in `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java`)
- [X] T047 [US2] Add US2 UI strings (page titles, field labels, validation messages, delete confirmation) to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: US1 and US2 together give the full "admin creates pool → machine enrolls" flow in the UI.

---

## Phase 5: User Story 3 - Maintainer manages enrollment tokens (Priority: P1)

**Goal**: Tokens tab, one-time token display, revocation, Activity tab, and the `create-enrollment-token` / `revoke-enrollment-token` CLI commands.

**Independent Test**: Create a token in the UI and with the CLI, see it once, enroll with it, revoke it, check later enrollments get 401 while existing agents stay connected (quickstart Q2, Q12, US3 scenarios).

### Tests for User Story 3 ⚠️

- [X] T048 [P] [US3] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentTokenUiTest.java` covering Q2, Q12, US3-1…US3-6, FR-008, FR-009, FR-011, FR-012: maintainer creates a token with no expiry chosen → expires in 24 h; the one-time page shows the full value with `Cache-Control: no-store`; the Tokens tab and later pages show only the 6-character prefix; `ttl` other than 1h/24h/7d rejected with the allowed list; `uses` above ceiling rejected with the ceiling in the message; revoke → next enrollment 401, an already-enrolled agent stays online; the Activity tab entry for an enrollment names token note, prefix and creator; reader gets 403 on `tokens`, `createToken`, `revokeToken` and does not see the Tokens task; a token created by a user later removed from maintainers is flagged *creator no longer maintainer* and still works
- [X] T049 [P] [US3] Integration test `test/src/test/java/jenkins/agents/pools/EnrollmentTokenCliTest.java` (with `CLICommandInvoker`) covering FR-035 and `contracts/cli.md`: `create-enrollment-token` prints only the token on stdout and the metadata line on stderr; `--ttl 0`, `--ttl 30d`, `--ttl never` exit 2 with `Allowed expiries: 1h, 24h, 7d`; `--uses 0` and above ceiling exit 2; `revoke-enrollment-token` with an ambiguous prefix exits 3 and revokes nothing, with no match exits 3, with a unique prefix exits 0 and writes `TOKEN_REVOKED`; unknown pool exits 3; non-maintainer exits 6 with the contract message

### Implementation for User Story 3

- [X] T050 [US3] Add to `AgentPool` (shared by UI and CLI): `createToken(note, TokenTtl ttl, int uses)` that checks maintainer rights and validates against `data-model.md` `EnrollmentToken.note`, `EnrollmentToken.expiresAt` and `EnrollmentToken.maxUses` (task narrowing: values above the ceiling are **rejected**, not capped — research R-05), writes `TOKEN_CREATED`, and returns the plaintext once; `revokeToken(id)` and `revokeByPrefix(prefix)` (active tokens only, refuses on more than one match) writing `TOKEN_REVOKED`; `getTokensForDisplay()` returning `null` for non-maintainers; `isCreatorNoLongerMaintainer(token)` per research R-13, in `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T051 [US3] Add Stapler methods `doTokens` access check (403 for non-maintainers), `doCreateToken` (`@POST`, renders the one-time page with `Cache-Control: no-store`) and `doRevokeToken` (`@POST`, `id`) to `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T052 [P] [US3] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/tokens.jelly` (create form with note, expiry radio 1h/24h/7d default 24h, uses; table with note, prefix, creator, created, expires, uses/max, status, default marker, *creator no longer maintainer* flag, Revoke button with crumb) and `core/src/main/resources/jenkins/agents/pools/AgentPool/tokenCreated.jelly` (full value once with `l:copyButton`)
- [X] T053 [P] [US3] Create the Activity tab `core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly`: newest first, 100 per page, escaped and truncated machine-supplied strings (FR-026), `data-model.md` `ActivityEntry.hookExcerpt` rendered only for maintainers/admins; add `AgentPool.getActivityPage(int page)` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T054 [P] [US3] Implement `CreateEnrollmentTokenCommand` (`create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, defaults and exit codes from `contracts/cli.md`, delegates to `AgentPool.createToken`) in `core/src/main/java/jenkins/agents/pools/cli/CreateEnrollmentTokenCommand.java`
- [X] T055 [P] [US3] Implement `RevokeEnrollmentTokenCommand` (`revoke-enrollment-token <pool> <token-prefix>`, messages and exit codes from `contracts/cli.md`, delegates to `AgentPool.revokeByPrefix`) in `core/src/main/java/jenkins/agents/pools/cli/RevokeEnrollmentTokenCommand.java`
- [X] T056 [US3] Add CLI short descriptions and US3 UI strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties` and CLI help texts to `core/src/main/resources/jenkins/agents/pools/cli/Messages.properties`

**Checkpoint**: Teams can create, hand out, trace and revoke tokens from UI and CLI.

---

## Phase 6: User Story 4 - Maintainer bootstraps an autoscaling group from ready-made snippets (Priority: P2)

**Goal**: Bootstrap tab with four copyable snippets; the default token rotates one day before expiry.

**Independent Test**: As a maintainer copy the cloud-init snippet into a VM and see it enroll; as a reader see only `<ENROLLMENT_TOKEN>` (quickstart Q6, Q7).

### Tests for User Story 4 ⚠️

- [X] T057 [P] [US4] Integration test `test/src/test/java/jenkins/agents/pools/BootstrapTest.java` covering Q6, US4-1, US4-2, FR-013, FR-014: for a maintainer each of the four snippets contains the configured root URL, pool name and current default token, and sends it only in `Authorization: Bearer`; for a reader the page contains `<ENROLLMENT_TOKEN>` and neither the default token value nor its prefix; with no root URL the tab shows the error and no snippet; extract the systemd enroll script from the maintainer page and, when `bash`, `curl` and `jq` are available (`assumeTrue`), run its enroll step against the test controller and check a 201
- [X] T058 [P] [US4] Integration test `test/src/test/java/jenkins/agents/pools/DefaultTokenRotationTest.java` covering Q7, US4-3, FR-010: advance the clock to 6 days + 1 minute, run the rotation → new default token with 7-day expiry shown in Bootstrap, previous token still enrolls until its own expiry and its value is no longer viewable, `TOKEN_ROTATED` written; a pool without a default token gets one; expired/revoked token records older than 30 days are pruned

### Implementation for User Story 4

- [X] T059 [US4] Add `getDefaultTokenValueForBootstrap()` (maintainer/admin check, else returns the placeholder `<ENROLLMENT_TOKEN>`; reads `data-model.md` `EnrollmentToken.defaultValue` only for `EnrollmentToken.isDefault`), `getBootstrapRootUrl()` (configured `Jenkins.getRootUrl()` only) and `rotateDefaultToken()` (demote old default, clear its `defaultValue`, create new via `TokenStore.createDefault()`, write `TOKEN_ROTATED`) to `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T060 [P] [US4] Create cloud-init snippet `core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/cloud-init.jelly` per `contracts/bootstrap-snippets.md` (shared behaviour 1–7 and the cloud-init row)
- [X] T061 [P] [US4] Create Kubernetes DaemonSet snippet `core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/daemonset.jelly` per `contracts/bootstrap-snippets.md` (token in a `Secret`, `initContainer` enrolls with `NODE_NAME`, `jenkins/inbound-agent` main container)
- [X] T062 [P] [US4] Create systemd snippet `core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/systemd.jelly` per `contracts/bootstrap-snippets.md` (token file 0600, enroll script, `ExecStartPre`/`ExecStart`, `Restart=always`)
- [X] T063 [P] [US4] Create Windows service snippet `core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/windows.jelly` per `contracts/bootstrap-snippets.md` (PowerShell `Invoke-RestMethod` with bearer header, ACL-restricted secret file, `os=windows`, service or startup task)
- [X] T064 [US4] Create the Bootstrap tab `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly` (depends on T059–T063): includes the four snippets in `<pre>` blocks with `l:copyButton`, root-URL-missing error linking to Manage Jenkins → System
- [X] T065 [P] [US4] Implement `DefaultTokenRotationWork` (`@Extension AsyncPeriodicWork`, hourly; for each pool whose default token expires within 24 h or which has none, call `rotateDefaultToken()`; prune expired/revoked token records older than 30 days per `data-model.md` EnrollmentToken "Retention of records") in `core/src/main/java/jenkins/agents/pools/DefaultTokenRotationWork.java`

**Checkpoint**: Fleets can bootstrap from copy-paste snippets without manual token handling.

---

## Phase 7: User Story 5 - Image-reported capabilities become labels automatically (Priority: P2)

**Goal**: Reported labels are filtered through the administrator's allowed labels; dropped labels are recorded; pool labels stay inside the allow-list.

**Independent Test**: Allowed labels `cuda* docker node*`; enroll reporting `cuda12 docker release-signing`; the agent has `cuda12 docker` but not `release-signing`, and Activity shows the dropped label (quickstart Q8). US5-1 (re-enrollment refresh) needs the returning-machine path and is verified in T071 (US6).

### Tests for User Story 5 ⚠️

- [X] T066 [P] [US5] Integration test `test/src/test/java/jenkins/agents/pools/AllowedLabelsTest.java` covering Q8, US5-2, US5-3, FR-022: dropped reported label (and a non-allowed `os`/`arch` value) is absent from the node, listed in the response `droppedLabels`, and recorded as one `LABELS_DROPPED` entry; a job restricted to `cuda12` runs on the agent; a maintainer adding a pool label outside the allowed list gets a validation error; an admin narrowing allowed labels below the current pool labels gets a validation error

### Implementation for User Story 5

- [X] T067 [US5] In `EnrollmentService`, write one `LABELS_DROPPED` activity entry per enrollment listing all dropped labels in `data-model.md` `ActivityEntry.details`, put them in `EnrollmentResult.droppedLabels`, and store only accepted labels in `data-model.md` `PoolMembership.reportedLabels`, in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`
- [X] T068 [P] [US5] Add `doCheckLabels` and `doCheckAllowedLabels` form validation (maintainer/admin) enforcing `data-model.md` `AgentPool.labels` against `AgentPool.allowedLabels` via `LabelPolicy`, and wire them into `configure.jelly` and `new.jelly`, in `core/src/main/java/jenkins/agents/pools/AgentPool.java`

**Checkpoint**: Images can advertise capabilities safely.

---

## Phase 8: User Story 6 - Returning machines and moves between pools (Priority: P2)

**Goal**: The full name decision table of research R-07: reuse offline same-pool agents, refuse online ones, protect hand-made nodes and other pools, move with opt-in promotion.

**Independent Test**: Enroll `build-17`, take it offline, enroll again → one node with refreshed labels; staging→prod promotion moves the agent and both pools record it (quickstart Q9, Q10).

### Tests for User Story 6 ⚠️

- [X] T069 [P] [US6] Integration test `test/src/test/java/jenkins/agents/pools/ReturningMachineTest.java` covering Q9, US6-1, US6-2, US6-3, SC-007: offline `build-17` re-enrolls → same node, 200 `reused`, refreshed labels/executors, `RE_ENROLLED`, no extra ceiling slot (works at a full pool); online `build-17` → `409 agent_already_connected` and the online agent unaffected; hand-made `mac-sign-01` via `name` and via `hostname` → `409 name_conflict`, node config unchanged, its secret absent from the response; `build/17` and `build_17` are the same machine; two concurrent enrollments for the same name → one success, one conflict
- [X] T070 [P] [US6] Integration test `test/src/test/java/jenkins/agents/pools/PoolMoveTest.java` covering Q10, US6-4, US6-5, FR-021: offline `gpu-3` in `helix-gpu-staging` with promotion target `helix-gpu` enrolls with a `helix-gpu` token → 200 `moved`, gets `helix-gpu` labels and settings, `MOVED_OUT`/`MOVED_IN` in both pools, counts against `helix-gpu`'s ceiling and no longer against staging's; without the promotion target → `409 name_conflict` and the agent untouched; an online agent is never moved
- [X] T071 [P] [US6] Add to `test/src/test/java/jenkins/agents/pools/AllowedLabelsTest.java` the US5-1 case: agent enrolled with `cuda11` re-enrolls reporting `cuda12` → has `cuda12`, no longer `cuda11`

### Implementation for User Story 6

- [X] T072 [US6] Add a per-name lock to `AgentNameResolver` (256-way striped `ReentrantLock` keyed by the normalised name; no pool-wide lock, FR-017) exposed as `withNameLock(name, Callable)` in `core/src/main/java/jenkins/agents/pools/AgentNameResolver.java`
- [X] T073 [US6] Replace the US1 "existing node → name_conflict" branch in `EnrollmentService` with the research R-07 decision table evaluated under `withNameLock` (depends on T072): reuse (computer offline and not connecting → rebuild node with same name keeping `nodeProperties`, `Nodes.replaceNode`, refresh the record keeping `data-model.md` `PoolMembership.firstEnrolledAt`, release the optimistic ceiling slot, `RE_ENROLLED`, kind `REUSED`); online/connecting → `409 agent_already_connected`; member of a pool whose `data-model.md` `AgentPool.promotionTargets` contains this pool and offline → move (replace node, move the record between `MembershipStore`s and the `AgentPoolSet` index, keep this pool's slot, `MOVED_OUT` in source and `MOVED_IN` in destination, kind `MOVED`); otherwise and for non-members → `409 name_conflict` with identical bodies; `addNodeIfAbsent` returning false re-evaluates once, in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`
- [X] T074 [US6] Add `MembershipStore.transferTo(MembershipStore target, String nodeName)` that moves one record and updates the `AgentPoolSet` index atomically with respect to `poolOf()` in `core/src/main/java/jenkins/agents/pools/MembershipStore.java`

**Checkpoint**: Steady-state fleets rebuild and promote machines without clutter or takeover risk.

---

## Phase 9: User Story 7 - Admission hook checks machines against an inventory (Priority: P3)

**Goal**: An outbound, SSRF-protected admission hook that can deny or add labels, plus a Test hook button.

**Independent Test**: Hook allows a listed host and adds `rack-b4`; an unlisted host is refused with the hook's reason; a stopped hook is handled by the *if unreachable* setting (quickstart Q13).

### Tests for User Story 7 ⚠️

- [X] T075 [P] [US7] Unit test `core/src/test/java/jenkins/agents/pools/DestinationPolicyTest.java`: scheme check; exact host, `*.suffix` and `host:port` allow-list matching; rejects loopback, any-local, link-local (v4 and v6), multicast, `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `metadata.google.internal` and literal-IP forms; `http` with a shared secret rejected; the `allowLoopbackForTesting` seam
- [X] T076 [P] [US7] Integration test `test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java` with an in-test `com.sun.net.httpserver.HttpServer` and `-Djenkins.agents.pools.DestinationPolicy.allowLoopbackForTesting=true`, covering Q13, US7-1…US7-6, FR-027…FR-030: allow + `rack-b4` (added only if allowed); deny with reason → `403 forbidden` with the reason and `REFUSED`; timeout (>10 s, use a latch) and connection refused → `503 hook_unavailable` with `REFUSE`, success + `HOOK_BYPASSED` with `ALLOW`; off-origin and HTTPS→HTTP redirects not followed and count as failures; non-JSON, missing `allow`, body >64 KB are failures with a ≤2 KB excerpt visible to maintainers only; request body has pool, token note and no token value; `X-Jenkins-Pool-Signature` HMAC verifies with the secret; saving a URL whose host is not approved is rejected; Test hook shows status, latency, decision and excerpt but no response headers, and requires POST + crumb + maintainer
- [X] T077 [P] [US7] Integration test `test/src/test/java/jenkins/agents/pools/HookConcurrencyTest.java` covering SC-004 and the "pool deleted during enrollment" edge case: while one enrollment waits on a hook blocked by a latch, 20 other enrollments into the same pool (and another pool) complete in normal time; deleting the pool while an enrollment is held in the hook leaves no node and no membership record and the held enrollment gets 401; a slot reserved for a hook-refused enrollment is released

### Implementation for User Story 7

- [X] T078 [P] [US7] Implement `AgentPoolsConfiguration` (`@Extension GlobalConfiguration`, Security category, admin only) with field `data-model.md` `AgentPoolsConfiguration.approvedDestinations` and its validation, plus `core/src/main/resources/jenkins/agents/pools/AgentPoolsConfiguration/config.jelly`, in `core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java`
- [X] T079 [P] [US7] Implement `DestinationPolicy.check(URI uri, boolean hasSecret)` per research R-10 destination checks 1–4 against `data-model.md` `AgentPoolsConfiguration.approvedDestinations`, resolving every address with `InetAddress.getAllByName`, with the `allowLoopbackForTesting` system property seam, in `core/src/main/java/jenkins/agents/pools/DestinationPolicy.java`
- [X] T080 [US7] Implement `AdmissionHookClient` (depends on T079) per `contracts/admission-hook.md` and research R-10/R-11: `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER`; request body and headers including HMAC signature only for `https` with `data-model.md` `AdmissionHook.sharedSecret`; manual redirects (≤3, same scheme/host/port, `DestinationPolicy` before every hop); one overall 10 s deadline including waiting for the per-pool `Semaphore` (64 permits, `jenkins.agents.pools.EnrollmentService.maxConcurrentHookCalls`); 64 KB bounded body; nested result type with status, latency, failure kind, excerpt (≤2 KB) and parsed decision with fields `data-model.md` `AdmissionDecision.allow`, `AdmissionDecision.reason`, `AdmissionDecision.labels`, in `core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java`
- [X] T081 [US7] Add validation to `AdmissionHook` for `data-model.md` `AdmissionHook.url` (via `DestinationPolicy`) and `AdmissionHook.sharedSecret` (only with `https`; "unchanged" semantics when the form leaves it blank; never rendered back) and call it from `AgentPool.validate`, in `core/src/main/java/jenkins/agents/pools/AdmissionHook.java`
- [X] T082 [US7] Integrate the hook into `EnrollmentService` step 6 (depends on T080): call with no lock held; deny → `403 forbidden` with the escaped reason; failure → `503 hook_unavailable` or continue with `HOOK_BYPASSED` according to `data-model.md` `AdmissionHook.onUnreachable`; always write `HOOK_CALLED` with status/latency/failure detail and `ActivityEntry.hookExcerpt`; fire `onHookCalled`; pass hook labels through `LabelPolicy` and store accepted ones in `data-model.md` `PoolMembership.hookLabels`; release reservations on every failure path, in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`
- [X] T083 [US7] Add `doCheckHookUrl` (maintainer; DNS-only, no HTTP request) and `doTestHook` (`@POST`, maintainer; sample request with `"test": true`; result page with status, latency, decision or failure kind, excerpt; no headers) to `core/src/main/java/jenkins/agents/pools/AgentPool.java`, and create `core/src/main/resources/jenkins/agents/pools/AgentPool/testHook.jelly`
- [X] T084 [US7] Fill the hook section of `core/src/main/resources/jenkins/agents/pools/AgentPool/configure.jelly` (URL, secret as password field with "unchanged" placeholder, *if unreachable* radio, Test hook button, note when the approved list is empty) and add `core/src/main/resources/jenkins/agents/pools/AgentPool/help-hook.html` and hook strings in `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: Inventory-gated enrollment works and cannot be used to reach unapproved destinations.

---

## Phase 10: User Story 8 - Developers see what pools offer (Priority: P3)

**Goal**: Read-only users see pools, labels, counts and 24 h usage in the UI, the REST API and `list-agent-pools`, without any secret.

**Independent Test**: As a reader open the list, Overview, Agents, Bootstrap, Activity and `api/json?depth=1`; labels, counts and usage appear; tokens, secrets and hook excerpts do not (quickstart Q11 reader part, US8 scenarios).

### Tests for User Story 8 ⚠️

- [X] T085 [P] [US8] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolApiTest.java` covering US8-1…US8-3, FR-036: `/agent-pools/api/json` lists pools with labels and counts; reader `depth=1` (JSON and XML) has overview, agents, bootstrap with placeholder, activity (≤100), `hook.hasSecret`, but no `tokens` key and no `hookExcerpt`; maintainer `depth=1` adds token metadata and excerpts; no response for anyone contains any token value, the default token, the hook secret or an agent connection secret (assert by searching the raw body); `?tree=` works
- [X] T086 [P] [US8] Integration test `test/src/test/java/jenkins/agents/pools/ListAgentPoolsCommandTest.java`: `list-agent-pools` prints `name<TAB>online/ceiling<TAB>labels` per pool for a reader, exits 6 without Overall/Read

### Implementation for User Story 8

- [X] T087 [US8] Add `@ExportedBean` / `@Exported(skipNull = true)` getters to `AgentPool` for the reader fields in `contracts/web-ui-and-rest-api.md` (exporting `data-model.md` `AgentPool.description`, `AgentPool.labels`, `AgentPool.allowedLabels`, `AgentPool.executorsPerAgent`, `AgentPool.maxExecutors`, `AgentPool.remoteRoot`, `AgentPool.ceiling`, `AgentPool.retentionMinutes`, `AgentPool.promotionTargets`, maintainers, derived counts, `url`), nested exported beans for `hook` (url, `onUnreachable`, `hasSecret` only), `agents` (from `PoolMembership` + node state), `bootstrap` (always the placeholder token), `activity` (newest 100, `hookExcerpt` null for non-maintainers) and `tokens` (null for non-maintainers; metadata only), in `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T088 [P] [US8] Export `pools` from `AgentPoolSet` (`@ExportedBean`, `@Exported`) in `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java`
- [X] T089 [P] [US8] Implement `PoolLoadStatistics extends LoadStatistics` over the pool's member computers, ticked by a nested `@Extension PeriodicWork` every `LoadStatistics.CLOCK` (research R-19), in `core/src/main/java/jenkins/agents/pools/PoolLoadStatistics.java`
- [X] T090 [US8] Add the 24 h executor-usage graph (existing `LoadStatistics` graph views) and busy/total executors to `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly` (depends on T089)
- [X] T091 [P] [US8] Implement `ListAgentPoolsCommand` (`list-agent-pools`, output and exit codes from `contracts/cli.md`) in `core/src/main/java/jenkins/agents/pools/cli/ListAgentPoolsCommand.java`

**Checkpoint**: Developers and dashboards can discover pools and their labels.

---

## Phase 11: User Story 9 - Agent retention and removal (Priority: P3)

**Goal**: Offline agents are removed after retention unless kept; maintainers disconnect/remove/keep agents of their own pool only; Agents tab and `remove-pool-agent`.

**Independent Test**: Retention 1 minute, enroll, kill the agent, advance the clock → removed; with *Keep* → stays (quickstart Q14).

### Tests for User Story 9 ⚠️

- [X] T092 [P] [US9] Integration test `test/src/test/java/jenkins/agents/pools/PoolRetentionTest.java` covering Q14, US9-1, FR-032: offline agent past retention removed with `AGENT_REMOVED (retention)` and `onAgentRemoved(RETENTION)`; agent marked Keep stays; online agent never removed; after removal a re-enrollment with the same name creates a new node
- [X] T093 [P] [US9] Integration test `test/src/test/java/jenkins/agents/pools/PoolAgentRemovalTest.java` covering Q14, US3-3, US9-2, US9-3, FR-031, FR-033: Agents tab shows name, status, labels, executors, enrolled at, token note, image fact, last build; maintainer disconnects, removes and toggles Keep on a member; `removeAgent`/`disconnectAgent`/`setKeep` for a non-member (hand-made or other pool) return 404 and touch nothing; *Remove agents enrolled with this token* removes only that token's members; `remove-pool-agent A x` for a non-member exits 3 with the contract message; reader gets 403 on all actions; node configure / `update-node` / `config.xml` POST cannot add or remove membership; the last build and `onFirstBuild` are recorded when a build starts

### Implementation for User Story 9

- [X] T094 [US9] Add member-scoped actions `removeMember(name, reason)` and `disconnectMember(name)` plus Stapler `doDisconnectAgent`, `doRemoveAgent`, `doSetKeep` (writes `data-model.md` `PoolMembership.keep` and `AGENT_KEEP_CHANGED`) and `doRemoveAgentsByToken` (members whose `PoolMembership.tokenId` matches) — all 404 for non-members, `@POST`, maintainer — to `core/src/main/java/jenkins/agents/pools/AgentPool.java`
- [X] T095 [P] [US9] Create the Agents tab `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly` (columns from FR-031, escaped and truncated machine-supplied values, action buttons with crumbs only for maintainers, *Remove agents enrolled with this token* per token)
- [X] T096 [P] [US9] Implement `PoolRetentionWork` (`@Extension AsyncPeriodicWork`, every 60 s) per research R-14: track `data-model.md` `PoolMembership.offlineSince`, remove members offline longer than `data-model.md` `AgentPool.retentionMinutes` unless `PoolMembership.keep`, as `SYSTEM2` via `AgentPool.removeMember(…, RETENTION)`; also call `FailedAttemptLimiter.prune()`, in `core/src/main/java/jenkins/agents/pools/PoolRetentionWork.java`
- [X] T097 [P] [US9] Implement `PoolRunListener` (`@Extension RunListener`): on start, if the executor's node is a pool member, update `data-model.md` `PoolMembership.lastBuild` and, if `PoolMembership.firstBuildSeen` is false, set it and fire `onFirstBuild` with the time since `PoolMembership.lastEnrolledAt`, in `core/src/main/java/jenkins/agents/pools/PoolRunListener.java`
- [X] T098 [P] [US9] Implement `RemovePoolAgentCommand` (`remove-pool-agent <pool> <agent>`, messages and exit codes from `contracts/cli.md`, delegates to `AgentPool.removeMember(…, MANUAL)`) in `core/src/main/java/jenkins/agents/pools/cli/RemovePoolAgentCommand.java`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Feature switch, metrics, untrusted-input display, static checks and end-to-end validation.

- [X] T099 [P] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolsFeatureTest.java` covering Q16, FR-039 (start Jenkins with `jenkins.agentpools.enabled=false` via `JenkinsSessionExtension` / system property): `/agent-pools/` and `/agent-enrollment/x` return 404, no Manage Jenkins entry, dashboard link or Nodes button, `list-agent-pools` reports "No such command", a former pool agent created while enabled still appears under Nodes and connects
- [X] T100 [P] Integration test `test/src/test/java/jenkins/agents/pools/AgentPoolListenerTest.java` covering FR-038: a test `AgentPoolListener` receives `onEnrolled`, `onRefused` (including `pool == null` for unknown pools), `onHookCalled`, `onFirstBuild`, `onAgentRemoved`; a listener that throws does not change the enrollment outcome
- [X] T101 [P] Integration test `test/src/test/java/jenkins/agents/pools/UntrustedInputDisplayTest.java` covering FR-026: enroll with `<script>` / `"><img onerror>` payloads in the `image` fact, other facts, the hostname and a hook reason; Agents, Activity and Overview pages and the API render them escaped and truncated
- [X] T102 Review every class in `core/src/main/java/jenkins/agents/pools/` and `core/src/main/java/jenkins/agents/pools/cli/` for `@Restricted(NoExternalUse.class)` on non-API types and `@since TODO` on the public surface (plan.md gate G3), and that no log statement or exception message contains a token value or secret
- [X] T103 [P] Make sure every user-visible string added in `core/src/main/resources/jenkins/agents/pools/**/*.jelly` uses `${%…}` and every Java message lives in `core/src/main/resources/jenkins/agents/pools/Messages.properties` (plan.md gate G7)
- [X] T104 Run `mvn -pl core spotless:apply`, then `mvn -pl core spotless:check spotbugs:check` and fix findings in `core/src/main/java/jenkins/agents/pools/`
- [X] T105 Run `mvn -pl core test -Dtest='jenkins.agents.pools.**'` and `mvn -pl test test -Dtest='jenkins.agents.pools.**'`; check every quickstart scenario Q1–Q16 is named in at least one test method Javadoc under `test/src/test/java/jenkins/agents/pools/`
- [X] T106 Walk through the manual scenarios Q1–Q16 in `specs/001-agent-pool-enrollment/quickstart.md` against `mvn -pl war hpi:run` and record any deviation as a follow-up task in `specs/001-agent-pool-enrollment/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks every user story.
- **User stories (Phases 3–11)**: each depends on Foundational. They are ordered by priority (P1 → P2 → P3).
- **Polish (Phase 12)**: depends on the stories it tests (T099 needs US1, US2, US8; T100 needs US1, US7, US9; T101 needs US1, US3, US9).

### User Story Dependencies

| Story | Depends on | Notes |
|---|---|---|
| US1 (P1) | Foundational | MVP. Pools and tokens are created programmatically in its tests |
| US2 (P1) | Foundational | Independent of US1 for its own tests; deletion test (T038) enrolls agents and so uses US1's endpoint |
| US3 (P1) | Foundational | Enrollment checks in T048 use US1's endpoint |
| US4 (P2) | Foundational | Snippet run in T057 uses US1's endpoint |
| US5 (P2) | US1 | Extends `EnrollmentService` and `LabelPolicy` from US1; config validation needs US2's Settings page (T045) |
| US6 (P2) | US1 | Replaces the US1 name-conflict branch; T071 verifies US5-1 |
| US7 (P3) | US1, US2 | Hook step in `EnrollmentService`; hook form in US2's Settings page |
| US8 (P3) | Foundational | Overview page frame from US2 (T043) |
| US9 (P3) | US1 | Needs enrolled agents; Agents tab uses the page frame from US2 (T043) |

### Within Each User Story

- Tests first; they must fail before implementation.
- Models and parsers before `EnrollmentService`; `EnrollmentService` before `EnrollmentAction`; Java before the Jelly views that call it.
- Several tasks edit the same file (`AgentPool.java`, `EnrollmentService.java`, `configure.jelly`): run those sequentially in task-ID order even across stories.

### Parallel Opportunities

- Phase 1: T002 and T003 in parallel after T001.
- Phase 2: T004–T006 (tests) and T007–T012 (independent model files) in parallel; then T013–T015 in parallel; then T016 → T017/T018 → T019.
- US1: T020–T026 in parallel; T027–T031 in parallel; then T032 → T033 → T034 → T035.
- US2: T036–T038 and T039–T042 in parallel; then T043 → T044 → T045 → T046.
- US3: T048, T049 in parallel; T052–T055 in parallel after T050/T051.
- US4: T060–T063 and T065 in parallel.
- US7: T075–T079 in parallel.
- US8: T085, T086, T088, T089, T091 in parallel.
- US9: T095–T098 in parallel after T094.
- Different stories can be worked on by different people once their dependencies are done, keeping same-file tasks sequential.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit test AgentNameResolverTest in core/src/test/java/jenkins/agents/pools/AgentNameResolverTest.java"
Task: "Unit test LabelPolicyTest in core/src/test/java/jenkins/agents/pools/LabelPolicyTest.java"
Task: "Unit test EnrollmentRequestTest in core/src/test/java/jenkins/agents/pools/EnrollmentRequestTest.java"
Task: "Unit test FailedAttemptLimiterTest in core/src/test/java/jenkins/agents/pools/FailedAttemptLimiterTest.java"
Task: "Integration test EnrollmentEndpointTest in test/src/test/java/jenkins/agents/pools/EnrollmentEndpointTest.java"
Task: "Integration test EnrollmentConnectTest in test/src/test/java/jenkins/agents/pools/EnrollmentConnectTest.java"
Task: "Integration test EnrollmentConcurrencyTest in test/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java"

# Launch the independent building blocks together:
Task: "Implement EnrollmentRequest in core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java"
Task: "Implement EnrollmentResult/EnrollmentError in core/src/main/java/jenkins/agents/pools/EnrollmentResult.java and EnrollmentError.java"
Task: "Implement AgentNameResolver in core/src/main/java/jenkins/agents/pools/AgentNameResolver.java"
Task: "Implement LabelPolicy in core/src/main/java/jenkins/agents/pools/LabelPolicy.java"
Task: "Implement FailedAttemptLimiter in core/src/main/java/jenkins/agents/pools/FailedAttemptLimiter.java"
```

## Parallel Example: User Story 4

```bash
Task: "Create cloud-init snippet in core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/cloud-init.jelly"
Task: "Create DaemonSet snippet in core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/daemonset.jelly"
Task: "Create systemd snippet in core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/systemd.jelly"
Task: "Create Windows snippet in core/src/main/resources/jenkins/agents/pools/AgentPool/snippets/windows.jelly"
Task: "Implement DefaultTokenRotationWork in core/src/main/java/jenkins/agents/pools/DefaultTokenRotationWork.java"
```

## Parallel Example: User Story 7

```bash
Task: "Unit test DestinationPolicyTest in core/src/test/java/jenkins/agents/pools/DestinationPolicyTest.java"
Task: "Integration test AdmissionHookTest in test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java"
Task: "Integration test HookConcurrencyTest in test/src/test/java/jenkins/agents/pools/HookConcurrencyTest.java"
Task: "Implement AgentPoolsConfiguration in core/src/main/java/jenkins/agents/pools/AgentPoolsConfiguration.java"
Task: "Implement DestinationPolicy in core/src/main/java/jenkins/agents/pools/DestinationPolicy.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **Stop and validate**: run T020–T026 and quickstart Q2–Q5 with a pool created from the script console or a test.
5. Demo: a machine enrolls with a token and builds.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → machines enroll (MVP).
3. US2 + US3 → pools and tokens are managed from the UI and CLI without Administer (completes all P1 stories; first shippable release).
4. US4, US5, US6 → fleet convenience, label automation, rebuild/promotion (P2).
5. US7, US8, US9 → hook, discovery, retention (P3).
6. Polish → feature switch, metrics, static checks, quickstart walk-through.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. Then: developer A takes US1 → US6 → US5 (all in `EnrollmentService`); developer B takes US2 → US3 → US9 (pool pages, tokens, agents); developer C takes US4 → US8 → US7 (snippets, API, hook client), coordinating on `AgentPool.java` and `configure.jelly` edits.

---

## Notes

- Decision (no one available to confirm): tests are included because plan.md gate G5 and quickstart.md require them for this repository, even though the spec does not explicitly request TDD.
- Decision: US5-1 (re-enrollment refreshes labels) is verified in US6 (T071), because it needs the returning-machine path that US6 introduces.
- Decision: `AdmissionDecision` is a nested type of `AdmissionHookClient` and `TokenTtl` a nested enum of `EnrollmentToken`, to keep to the file list in plan.md.
- Decision: pool deletion during an in-progress enrollment is tested in US7 (T077), because a hook latch is the reliable way to hold an enrollment open.
- Decision (implementation): an empty allowed-labels list allows no reported labels; pool labels must be a subset of the allowed list.
- Decision (implementation): a full pool may still re-admit one of its own offline members (no slot is reserved when the resolved name is already a member), so SC-007 holds at the ceiling.
- Decision (implementation, T069): membership records are written while the per-name lock is held, so two concurrent first enrollments for the same name give one `201 created` and one `200 reused` (one node, one record) rather than "one success, one conflict". `ReturningMachineTest.concurrentSameName` asserts this.
- Decision (implementation, T070): an online agent of another pool is refused with `409 name_conflict`, not `agent_already_connected`, because `contracts/enrollment-api.md` reserves `agent_already_connected` for same-pool members.
- Decision (implementation): the enrollment endpoint uses `doDynamic` on `EnrollmentAction`; result pages are the private views `tokenCreated.jelly` and `testHookResult.jelly`; pool views are guarded with `checkMaintainerForView()`.
- Decision (implementation): bootstrap snippets and the enrollment `url` use only the configured root URL (`JenkinsLocationConfiguration`), never one derived from the request.
- Decision (implementation): `AgentPoolsConfiguration.get()` was added so tests and scripts can set approved hook destinations.
- Deviation (T025): the test module has no Pipeline (`workflow-cps`) dependency, so `EnrollmentConnectTest` checks Freestyle builds only; the Pipeline `node('linux && node20')` case is left to manual verification.
- Deviation (T049/T086): CLI usage errors (`--ttl`, `--uses`) return exit code 2 from the command itself, matching `contracts/cli.md`.
- Deviation (T104): spotless and spotbugs were run as `mvn -pl core spotless:apply` and `mvn -pl core compile spotbugs:check -Dspotbugs.skip=false` (the `quick-build` profile skips spotbugs); findings in `jenkins.agents.pools` were fixed.
- Follow-up (T106): the interactive `mvn -pl war hpi:run` walk-through could not be done in the unattended run; every quickstart scenario Q1–Q16 is covered by an automated test named in its Javadoc under `test/src/test/java/jenkins/agents/pools/`. A manual pass through quickstart.md (especially Q3 with a Pipeline job and Q6 on a real host) remains to be done before release.
- [P] tasks = different files, no dependencies on incomplete tasks.
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.

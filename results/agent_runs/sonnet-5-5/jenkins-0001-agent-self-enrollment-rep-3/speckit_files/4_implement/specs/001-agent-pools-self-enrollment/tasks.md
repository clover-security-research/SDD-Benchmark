---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-self-enrollment/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (enrollment-api.md, admission-hook.md, pool-api.md, cli.md), quickstart.md

**Tests**: Included. spec.md and plan.md require tests (SC-004 race test at 2x oversubscription, restart durability, permission checks, SSRF guard). Unit tests go in `core/src/test/java/jenkins/agents/pools/`, `JenkinsRule` integration tests in `test/src/test/java/jenkins/agents/pools/`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US9, mapping to the user stories in spec.md
- Constrained fields cite their canonical definition as `data-model.md Entity.field`; constraints are not restated unless a task narrows them.

## Path Conventions

Paths per plan.md (single `core/` module change plus `test/` integration tests). Abbreviations used below:

- `MAIN` = `core/src/main/java/jenkins/agents/pools`
- `RES` = `core/src/main/resources/jenkins/agents/pools` (Jelly views live in `RES/<ClassName>/*.jelly`)
- `CLI` = `core/src/main/java/hudson/cli`
- `UT` = `core/src/test/java/jenkins/agents/pools`
- `IT` = `test/src/test/java/jenkins/agents/pools`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared resources

- [X] T001 Create package `jenkins.agents.pools` with `MAIN/package-info.java` annotated `@Restricted(NoExternalUse.class)` (plan.md Constitution Check)
- [X] T002 [P] Create `RES/Messages.properties` (empty, keys added per story) and the `Messages` generation check; confirm `mvn -pl core compile` still succeeds
- [X] T003 [P] Create empty test packages with a shared helper `IT/PoolTestSupport.java` (create pool, create token, POST enroll via `JenkinsRule.WebClient`/`HttpClient`) used by all integration tests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, persisted store, permissions, activity and metrics that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create `MAIN/AgentPool.java` (`@ExportedBean`, `Saveable` fields) implementing fields and rules of `data-model.md AgentPool.name`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.executorsPerAgent`, `AgentPool.remoteRoot`, `AgentPool.ceiling`, `AgentPool.retentionMinutes`, `AgentPool.hookUrl`, `AgentPool.hookSecret`, `AgentPool.hookOnUnreachable`, `AgentPool.maintainers`, `AgentPool.tokens`, `AgentPool.defaultTokenId`; include `isMaintainer(Authentication)` evaluating user id or group authority per request (research R3)
- [X] T005 [P] Create `MAIN/EnrollmentToken.java`: generate value (32 `SecureRandom` bytes, URL-safe Base64, fixed prefix), store per `data-model.md EnrollmentToken.id`, `EnrollmentToken.hash`, `EnrollmentToken.prefix`, `EnrollmentToken.encryptedValue`, `EnrollmentToken.note`, `EnrollmentToken.creator`, `EnrollmentToken.created`, `EnrollmentToken.expires`, `EnrollmentToken.maxUses`, `EnrollmentToken.uses`, `EnrollmentToken.revoked`; constant-time compare with `MessageDigest.isEqual`; expose `state()` (active/expired/revoked/exhausted); getters must never expose hash or value (research R6)
- [X] T006 [P] Create `MAIN/PoolAgentProperty.java` (`NodeProperty`) per `data-model.md PoolAgentProperty` fields `pool`, `tokenId`, `enrolledAt`, `facts`, `keep`; its presence defines a pool agent (FR-016)
- [X] T007 [P] Create `MAIN/ActivityEntry.java` and `MAIN/ActivityLog.java` per `data-model.md ActivityEntry.type`, `ActivityEntry.hookBody`, `ActivityEntry.count`: in-memory ring of 5,000 per pool, coalesced `AtomicFileWriter` persistence to `$JENKINS_HOME/agent-pools/<pool>/activity.xml` (research R11)
- [X] T008 Create `MAIN/AgentPools.java`: persisted registry in `agent-pools.xml` via `XmlFile`, pool lookup, per-pool lock objects, `isEnabled()` reading `jenkins.agentpools.enabled`, `createPool` that also creates the default token (7-day expiry, `maxUses` = ceiling per `data-model.md EnrollmentToken.maxUses`), name uniqueness per `data-model.md AgentPool.name` (depends on T004, T005)
- [X] T009 [P] Create `MAIN/PoolPermissions.java`: helpers `checkAdminister`, `checkMaintainer(pool)`, `canSeeProtected(pool)` (maintainer or Administer) used by every action, getter and CLI (research R3, FR-029/FR-030)
- [X] T010 [P] Create `MAIN/PoolMetrics.java`: in-memory counters/timers for enrollments per minute, refusals by reason, hook latency, agents per pool, time to first build (research R9, FR-033)
- [X] T011 Add startup reconciliation to `MAIN/AgentPools.java` (`@Initializer(after = JOBS_LOADED)`): recompute each `data-model.md EnrollmentToken.uses` as `max(stored, agents carrying the token id)` (research R5, FR-022) (depends on T006, T008)
- [X] T012 [P] Unit tests `UT/EnrollmentTokenTest.java`: expiry never exceeds the limit in `data-model.md EnrollmentToken.expires`, state transitions, no hash/value exposure
- [X] T013 [P] Unit tests `UT/AgentPoolTest.java` and `UT/ActivityLogTest.java`: field validation per `data-model.md AgentPool.name` / `AgentPool.executorsPerAgent` / `AgentPool.ceiling` / `AgentPool.retentionMinutes`, ring drops oldest beyond 5,000, persistence round trip

**Checkpoint**: Foundation ready - user stories can begin

---

## Phase 3: User Story 1 - A machine enrolls itself with a token and starts building (Priority: P1) 🎯 MVP

**Goal**: `POST /agent-pools/<pool>/enroll` with a bearer token creates an exclusive-usage inbound agent and returns connection details.

**Independent Test**: Create a pool (via `AgentPools` API) with labels and a token, enroll from a script, run a label-restricted job on the agent; a job without label never lands on it.

### Tests for User Story 1

- [X] T014 [P] [US1] Unit test `UT/NameNormalizationTest.java`: name → hostname → `<pool>-<8 hex>` fallback, invalid characters replaced with `-`, empty result generated, built-in node name reserved (FR-015, research R13)
- [X] T015 [P] [US1] Integration test `IT/EnrollmentTest.java`: success response fields and node appears (US1 sc.1), executors from request vs pool (sc.5), label-restricted job runs and unlabelled job does not (sc.2, sc.3), 401 for unknown/expired/revoked/other-pool token and unknown pool with identical bodies, 409 token_exhausted/pool_full, 400 bad JSON/wrong types/executors out of range, 413 over 64 KB, 503 `controller_url_not_configured`, failed request leaves no node and no use change (FR-020, FR-022)

### Implementation for User Story 1

- [X] T016 [P] [US1] Create `MAIN/EnrollmentThrottle.java`: bounded LRU per-source sliding window, 10 failures/minute → 429 with `Retry-After` (research R10, FR-021)
- [X] T017 [P] [US1] Create `MAIN/LabelPolicy.java` with the basic merge of pool labels + reported labels (string or array) + `os` + `arch`, atom validation dropping invalid labels (protected-label logic is added in US4)
- [X] T018 [US1] Create `MAIN/EnrollmentService.java`: ordered checks token → ceiling → (hook seam) → name → create → token use + activity → response (FR-014); reserve/commit under short per-pool lock with pending-use counter and per-name serialization, no I/O in lock (research R4); create `DumbSlave` with `Node.Mode.EXCLUSIVE` and `PoolAgentProperty` via `Nodes.addNode`, then persist pool store (research R5); executors bounds per `data-model.md AgentPool.executorsPerAgent` and FR-018; remote root per reported OS per `data-model.md AgentPool.remoteRoot` (depends on T008, T016, T017)
- [X] T019 [US1] Create `MAIN/EnrollmentAction.java` (`UnprotectedRootAction`, URL `agent-pools`, `doDynamic` for `POST <pool>/enroll`, null URL name when `AgentPools.isEnabled()` is false): parse `Authorization: Bearer`, 64 KB body cap, `net.sf.json` parsing, JSON `{error,message}` errors per `contracts/enrollment-api.md`, response secret from `JnlpAgentReceiver.DATABASE.getSecretOf(name)` and `url` from the root URL (research R2, R14) (depends on T018)
- [X] T020 [US1] Record `ENROLLED`/`REFUSED` Activity entries (token note, token creator, source IP, facts) and update `PoolMetrics` from `MAIN/EnrollmentService.java` (SC-005) (depends on T018)
- [X] T021 [US1] Add `Messages.properties` keys for enrollment error messages in `RES/Messages.properties`

**Checkpoint**: US1 independently functional and testable - **MVP**

---

## Phase 4: User Story 2 - An administrator creates a pool and delegates it to a team (Priority: P1)

**Goal**: Manage Jenkins → Agent Pools UI with pool CRUD, delegation to maintainers, and per-section visibility.

**Independent Test**: As admin create pool `helix-gpu` (ceiling 40, maintainers group); as a group member with Overall/Read confirm maintainer-only operations work and ceiling/maintainers/delete do not.

### Tests for User Story 2

- [X] T022 [P] [US2] Integration test `IT/PoolPermissionsTest.java`: administrator vs maintainer (user and group) vs Overall/Read for create/edit/delete, ceiling and maintainers admin-only (FR-003, FR-030), maintainer removal takes effect on next request, edit applies to next enrollment without restart (US2 sc.5), delete disconnects/removes agents and revokes tokens (FR-006)

### Implementation for User Story 2

- [X] T023 [P] [US2] Create `MAIN/PoolsManagementLink.java` (`ManagementLink`, `/manage/agent-pools`, hidden when disabled) and list view `RES/PoolsManagementLink/index.jelly` showing name, labels, online/ceiling, 24 h utilization (FR-001)
- [X] T024 [US2] Create `MAIN/PoolPage.java` (`Actionable`, `ModelObject`, `@ExportedBean`) with pool lookup via `getDynamic` and tab structure Overview, Agents, Tokens, Bootstrap, Activity, Settings (FR-004), section getters guarded by `PoolPermissions` (depends on T009, T023)
- [X] T025 [P] [US2] Create `RES/PoolPage/index.jelly` (Overview: labels, online/ceiling, 24 h executor utilization from `Computer` load statistics) and `RES/PoolPage/sidepanel.jelly`/tab layout
- [X] T026 [P] [US2] Create `RES/PoolPage/agents.jelly` (Agents tab, read-only listing for Overall/Read: name, status, labels, executors, enrolled-at, token note, image fact, last build per FR-023)
- [X] T027 [US2] Implement create pool form in `RES/PoolsManagementLink/new.jelly` and `@POST doCreate` in `MAIN/PoolsManagementLink.java` (Administer only; field validation `doCheck*` per the cited constraints of `data-model.md AgentPool.name`, `AgentPool.ceiling`, `AgentPool.executorsPerAgent`, `AgentPool.retentionMinutes`)
- [X] T028 [US2] Implement Settings tab `RES/PoolPage/configure.jelly` and `@POST doConfigSubmit` in `MAIN/PoolPage.java`: maintainers may edit `data-model.md AgentPool.description`, `AgentPool.labels`, `AgentPool.executorsPerAgent`, `AgentPool.remoteRoot`, `AgentPool.retentionMinutes`; only Administer may edit `AgentPool.ceiling` and `AgentPool.maintainers`; `AgentPool.name` immutable; saved changes apply to the next enrollment (FR-003, FR-007)
- [X] T029 [US2] Implement `@POST doDelete` in `MAIN/PoolPage.java` (Administer): disconnect and remove all pool agents, revoke all tokens, fail in-flight enrollments cleanly with no orphan nodes (FR-006, edge case) (depends on T018)
- [X] T030 [P] [US2] Add links to Agent Pools from the Nodes page and the dashboard side panel (FR-001): new `RES/PoolsManagementLink/` fragment plus the relevant `core/src/main/resources/hudson/model/ComputerSet/*.jelly` and `core/src/main/resources/jenkins/model/Jenkins/*.jelly` side-panel entries, shown only when enabled
- [X] T031 [US2] Add `Messages.properties` keys and `RES/PoolPage/help-*.html` for pool fields

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Maintainers create and revoke tokens, and bootstrap a fleet (Priority: P1)

**Goal**: Token lifecycle UI, revocation, one-shot value display, auto-rotating default token and four Bootstrap snippets.

**Independent Test**: Create a single-use token, enroll once, second enroll gets 409; revoke another token and confirm 401 while enrolled agents stay connected.

### Tests for User Story 3

- [X] T032 [P] [US3] Integration test `IT/TokenLifecycleTest.java`: value shown once then only prefix/note/creator/dates/uses, single-use token with two enrollments yields exactly one success, revoke blocks new enrollments but keeps agents connected, *Remove agents enrolled with this token*, `maxUses` greater than ceiling refused, expiry only 1h/24h/7d
- [X] T033 [P] [US3] Unit test `UT/DefaultTokenRotationTest.java`: new default created one day before expiry, old stays valid until its expiry, exactly one current default per `data-model.md AgentPool.defaultTokenId`
- [X] T034 [P] [US3] Unit test `UT/BootstrapSnippetsTest.java`: four snippets contain root URL, pool name and current default token and call the enroll endpoint

### Implementation for User Story 3

- [X] T035 [US3] Add token operations to `MAIN/AgentPool.java`/`MAIN/AgentPools.java`: `createToken(note, ttl, maxUses, creator)` accepting only 1h/24h/7d (never non-expiring) and `maxUses` within `data-model.md EnrollmentToken.maxUses`; `revokeToken`; `removeAgentsOf(tokenId)`; each writes TOKEN_CREATED / TOKEN_REVOKED / AGENT_REMOVED Activity (FR-009, FR-011)
- [X] T036 [US3] Create Tokens tab `RES/PoolPage/tokens.jelly` and `@POST doCreateToken`, `doRevokeToken`, `doRemoveAgentsOfToken` in `MAIN/PoolPage.java`, maintainer/Administer only, full value displayed once (FR-010) (depends on T035)
- [X] T037 [P] [US3] Create `MAIN/BootstrapSnippets.java` with cloud-init, Kubernetes DaemonSet, systemd unit and Windows PowerShell service templates using `curl`/PowerShell to call enrollment and start the agent with returned values (FR-013)
- [X] T038 [US3] Create Bootstrap tab `RES/PoolPage/bootstrap.jelly` with Copy buttons; default token value decrypted only for maintainers/Administer (FR-012, FR-029) (depends on T037)
- [X] T039 [P] [US3] Create `MAIN/DefaultTokenRotation.java` (`AsyncPeriodicWork`, hourly, rotation one day before expiry) (FR-012, research R12)
- [X] T040 [US3] Add `Messages.properties` keys for token/bootstrap UI in `RES/Messages.properties`

**Checkpoint**: US1-US3 independent; all P1 stories complete

---

## Phase 6: User Story 4 - Image-reported capabilities become labels (Priority: P2)

**Goal**: Labels computed from pool + reported + hook + os/arch on every enrollment, with protected labels never self-assigned.

**Independent Test**: Enroll with `docker cuda12`, re-enroll with `docker cuda124`, labels replaced and a `cuda124` job lands on it.

### Tests for User Story 4

- [X] T041 [P] [US4] Unit test `UT/LabelPolicyTest.java`: merge order, invalid labels dropped, protected labels (held by non-pool nodes and built-in node) dropped from reported and hook labels
- [X] T042 [P] [US4] Integration test `IT/LabelEnrollmentTest.java`: sc.1 labels `gpu docker cuda12 linux amd64`, sc.2 re-enrollment replaces labels, sc.3 protected label omitted with `LABEL_DROPPED` Activity; maintainer cannot add a protected label in pool Settings while administrator can

### Implementation for User Story 4

- [X] T043 [US4] Extend `MAIN/LabelPolicy.java`: protected set = labels of nodes lacking `PoolAgentProperty` plus built-in node labels, cached per batch and invalidated by `NodeListener` (research R8, FR-017)
- [X] T044 [US4] Use `LabelPolicy` in `MAIN/EnrollmentService.java` to recompute labels at every enrollment and record dropped labels as `LABEL_DROPPED` (depends on T043)
- [X] T045 [US4] Reject protected labels in `data-model.md AgentPool.labels` for maintainers in `MAIN/PoolPage.java` `doConfigSubmit`/`doCheckLabels`, allow for Administer (depends on T043)

**Checkpoint**: US4 independent

---

## Phase 7: User Story 5 - Returning machines keep their identity (Priority: P2)

**Goal**: Same-name re-enrollment keeps the node; cross-pool moves only when offline; non-pool nodes never touched.

**Independent Test**: Enroll `build-17` twice (one node, history kept); move offline `build-17` to pool B; non-pool node name refused with 409.

### Tests for User Story 5

- [X] T046 [P] [US5] Integration test `IT/ReturningMachineTest.java`: sc.1 same pool keeps node and consumes no ceiling slot but consumes one token use, sc.2 offline move recorded in both pools' Activity (`POOL_MOVE`), sc.3 manual/cloud/built-in node name gets 409 `name_conflict` and node untouched, sc.4 connected agent of other pool gets 409 `agent_connected`, pool full but returning member of same pool allowed

### Implementation for User Story 5

- [X] T047 [US5] Extend `MAIN/EnrollmentService.java`: returning-member detection that bypasses the ceiling check (FR-014 step 2), update existing node's labels/executors/`PoolAgentProperty` in place, `name_conflict` for non-pool nodes and the reserved built-in name, `agent_connected` for connected cross-pool moves, simultaneous same-name requests resolved by the per-name map into one node plus a returning update (FR-016, FR-019)
- [X] T048 [US5] Write `POOL_MOVE` Activity into both pools' `MAIN/ActivityLog.java` on cross-pool move (depends on T047)

**Checkpoint**: US5 independent

---

## Phase 8: User Story 6 - Admission hook gates and enriches enrollment (Priority: P2)

**Goal**: Optional per-pool HTTP(S) hook that can refuse or add labels, with SSRF protection and a Test hook button.

**Independent Test**: Stub hook denies one host: 403 with reason; hook down yields 503 or allow per setting.

### Tests for User Story 6

- [X] T049 [P] [US6] Unit test `UT/HookDestinationGuardTest.java`: loopback, link-local incl. 169.254.169.254, site-local/ULA, multicast, unspecified, IPv4-mapped IPv6 refused; all resolved addresses checked; `jenkins.agentpools.hook.allowedNetworks` CIDR allow list honoured
- [X] T050 [P] [US6] Integration test `IT/AdmissionHookTest.java` with a local stub server (allow list set for loopback in test): allow with labels, deny 403 with reason, timeout/unreachable with REFUSE (503) and ALLOW, non-200/unparseable always 503, redirect to internal address refused, secret not forwarded across hosts, invalid hook labels dropped, hook secret never rendered, Test hook output bounded and escaped

### Implementation for User Story 6

- [X] T051 [P] [US6] Create `MAIN/HookDestinationGuard.java`: address classification plus admin CIDR allow list (research R7, FR-025)
- [X] T052 [US6] Create `MAIN/AdmissionHookClient.java`: `ProxyConfiguration`, 10 s timeout, manual redirects (max 5), validated-address connect to prevent DNS rebinding, `X-Jenkins-Pool-Secret` from `data-model.md AgentPool.hookSecret` dropped on cross-host redirect, request body = enrollment fields + `pool` + `tokenNote`, parse `{allow,reason,labels}` (contracts/admission-hook.md) (depends on T051)
- [X] T053 [US6] Wire hook into `MAIN/EnrollmentService.java` outside any lock, honouring `data-model.md AgentPool.hookOnUnreachable` for transport failure only; non-200/unparseable → 503; `allow:false` → 403 `hook_refused`; add hook labels through `LabelPolicy`; write `HOOK_CALL` Activity (status, latency, first 2 KB per `data-model.md ActivityEntry.hookBody`) (FR-026, FR-028) (depends on T052)
- [X] T054 [US6] Add hook fields to Settings tab (`RES/PoolPage/configure.jelly`) with `doCheckHookUrl` using the guard at save time and `data-model.md AgentPool.hookUrl` validation; secret field never rendered (FR-025)
- [X] T055 [US6] Implement `@POST doTestHook` in `MAIN/PoolPage.java` (maintainer/Administer) sending a sample enrollment, showing status and a 2 KB, text-only, HTML-escaped response view (FR-027)

**Checkpoint**: US6 independent

---

## Phase 9: User Story 7 - Scale-out of hundreds of machines (Priority: P2)

**Goal**: Verify and tune concurrency: ceiling and token limits never exceeded, slow hook does not block others, 300 enrollments in 60 s.

**Independent Test**: 300 concurrent enrollments, ceiling 250: exactly 250 succeed, 50 get 409.

### Tests for User Story 7

- [X] T056 [P] [US7] Integration test `IT/EnrollmentConcurrencyTest.java`: race with ≥ 2x oversubscription on ceiling and on token `maxUses`, no duplicate names, exactly min(N, M) successes (SC-004, US7 sc.3)
- [X] T057 [P] [US7] Integration test `IT/EnrollmentScaleTest.java`: 300 concurrent enrollments, ceiling 250, complete within 60 s; a hook stalled 10 s delays no other request (SC-002); p95 under 500 ms without hook (SC-003), tagged so it can be excluded from default runs
- [X] T058 [P] [US7] Integration test `IT/EnrollmentRestartTest.java` using `RealJenkinsRule`: after restart tokens' uses and agents agree (FR-022, research R5)

### Implementation for User Story 7

- [X] T059 [US7] Review and fix lock scope in `MAIN/EnrollmentService.java` so reservation release occurs on every failure path (including hook failure and pool deletion in flight) and no pool-wide lock spans network I/O; revoke-during-enrollment yields either full completion or refusal (FR-019, edge cases)
- [X] T060 [US7] Batch/coalesce persistence of `agent-pools.xml` and `MAIN/ActivityLog.java` writes under load so the 60 s target holds (depends on T059)

**Checkpoint**: US7 verified

---

## Phase 10: User Story 8 - Developers discover pools; operators automate via CLI and API (Priority: P3)

**Goal**: CLI commands, JSON/XML API with per-section filtering, and the global feature flag.

**Independent Test**: Run each CLI command as permitted/forbidden user; fetch API with and without `depth=1`; start with `jenkins.agentpools.enabled=false`.

### Tests for User Story 8

- [X] T061 [P] [US8] Integration test `IT/PoolCliTest.java`: each command with allowed and denied callers, `--ttl 0`/other values rejected, `--uses` above ceiling rejected, ambiguous prefix refused, token printed once
- [X] T062 [P] [US8] Integration test `IT/PoolApiTest.java`: `api/json` and `api/xml` at depth 0 and 1 for Read-only user, maintainer, administrator; Read-only never sees token values, hook secret/body, source IPs, Bootstrap, Activity (SC-008, FR-029, FR-032)
- [X] T063 [P] [US8] Integration test `IT/PoolsDisabledTest.java` using `-Djenkins.agentpools.enabled=false` (`RealJenkinsRule`): page, links, CLI commands, enrollment endpoint and API absent (FR-008)

### Implementation for User Story 8

- [X] T064 [P] [US8] Create `CLI/ListAgentPoolsCommand.java` (`@Extension`, Overall/Read, disabled when feature off)
- [X] T065 [P] [US8] Create `CLI/CreateEnrollmentTokenCommand.java` with args4j `<pool> --uses --ttl --note`, `--ttl` limited to `1h|24h|7d` (default 24h), prints value once (contracts/cli.md)
- [X] T066 [P] [US8] Create `CLI/RevokeEnrollmentTokenCommand.java` with prefix matching on `data-model.md EnrollmentToken.prefix`, ambiguous prefix refused
- [X] T067 [P] [US8] Create `CLI/RemovePoolAgentCommand.java` (maintainer/Administer; refuses non-pool agents)
- [X] T068 [US8] Complete `@Exported` filtering in `MAIN/PoolPage.java`, `MAIN/AgentPool.java`, `MAIN/EnrollmentToken.java` so Agents, Tokens, Bootstrap, Activity are exported only to permitted callers at every depth and format (token objects expose `note, prefix, creator, created, expires, uses, maxUses, revoked` only) (contracts/pool-api.md)
- [X] T069 [US8] Gate every registration (`ManagementLink`, `UnprotectedRootAction`, CLI commands, API) on `AgentPools.isEnabled()` and verify the list page is empty with no pools (FR-008)
- [X] T070 [P] [US8] Add `Messages.properties` keys and CLI help text for the four commands (`core/src/main/resources/hudson/cli/*Command/usage.properties` or the convention used by existing commands)

**Checkpoint**: US8 independent

---

## Phase 11: User Story 9 - Auditability and retention (Priority: P3)

**Goal**: Complete Activity tab, refusal aggregation and offline-agent retention.

**Independent Test**: Enroll, refuse, revoke, read Activity; offline agent beyond retention is removed unless Keep.

### Tests for User Story 9

- [X] T071 [P] [US9] Integration test `IT/ActivityRetentionTest.java`: Activity content for enrollment/refusal/hook/token/removal/move, retention across restart, 5,000 cap, repeated bad-token attempts aggregated into one counted entry per source per window, offline agent removed after retention but `keep` agent remains
- [X] T072 [P] [US9] Unit test `UT/PoolRetentionWorkTest.java`: offline duration computation vs `data-model.md AgentPool.retentionMinutes`

### Implementation for User Story 9

- [X] T073 [US9] Implement refusal aggregation in `MAIN/ActivityLog.java` and `MAIN/EnrollmentThrottle.java` (one entry with `data-model.md ActivityEntry.count` per source per window) (research R10)
- [X] T074 [US9] Create Activity tab `RES/PoolPage/activity.jelly` (maintainer/Administer only) showing agent, token note, creator, source IP, facts, reason, hook status/latency/body (FR-028, FR-029)
- [X] T075 [P] [US9] Create `MAIN/PoolRetentionWork.java` (`AsyncPeriodicWork`, per minute) removing agents offline longer than the pool's retention unless `PoolAgentProperty.keep`; record `AGENT_REMOVED` (FR-024, research R12)
- [X] T076 [US9] Add Agents tab actions in `RES/PoolPage/agents.jelly` and `@POST doDisconnectAgent`, `doRemoveAgent`, `doKeepAgent` in `MAIN/PoolPage.java` (maintainer/Administer; existing per-node permissions still apply) (FR-023)
- [X] T077 [P] [US9] Hook `PoolMetrics` time-to-first-build via a `ComputerListener`/`RunListener` in `MAIN/PoolMetrics.java` and expose metrics in the pool JSON API (FR-033)

**Checkpoint**: All stories complete

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T078 [P] Audit all new classes for `@Restricted(NoExternalUse.class)` or `@since TODO` and that no UI string is hard-coded (run `mvn -pl core test` i18n/Jelly checks)
- [X] T079 [P] Security pass across `MAIN/`: every `@POST` has permission check, secrets/tokens never logged, no `X-Forwarded-For` trust in `EnrollmentThrottle`
- [X] T080 [P] Add admin documentation of `jenkins.agentpools.enabled` and `jenkins.agentpools.hook.allowedNetworks` to the help files under `RES/` and the changelog/PR notes per CONTRIBUTING.md
- [X] T081 Run `mvn -pl core test -Dtest='jenkins.agents.pools.*Test'` and `mvn -pl test test -Dtest='jenkins.agents.pools.*Test'`
- [X] T082 Execute the manual end-to-end steps in `quickstart.md` and fix discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **User Stories (Phase 3-11)**: after Foundational; US1 is the MVP. US2/US3 pages share `MAIN/PoolPage.java`, so US3 follows US2's T024
- **Polish (Phase 12)**: after desired stories

### User Story Dependencies

- **US1 (P1)**: Foundational only
- **US2 (P1)**: Foundational; T029 uses US1's `EnrollmentService` node model
- **US3 (P1)**: Foundational; UI tasks depend on US2 `PoolPage` (T024)
- **US4 (P2)**: extends US1 `LabelPolicy`/`EnrollmentService`; T045 needs US2 Settings (T028)
- **US5 (P2)**: extends US1 `EnrollmentService`
- **US6 (P2)**: extends US1 `EnrollmentService`; T054/T055 need US2 Settings/`PoolPage`
- **US7 (P2)**: needs US1; best after US5 and US6 for full coverage
- **US8 (P3)**: needs US2/US3 (pages, token ops)
- **US9 (P3)**: needs US1, US2

### Within Each Story

- Tests first and failing, then models/services, then actions/views
- Tasks editing the same file (`EnrollmentService.java`, `PoolPage.java`) are never marked [P] against each other

### Parallel Opportunities

- Foundational T004-T007, T009, T010, T012, T013 in parallel
- US1: T014, T015, T016, T017 in parallel
- CLI commands T064-T067 in parallel
- Different stories can be staffed in parallel once Foundational is done, subject to shared-file ordering above

## Parallel Example: User Story 1

```bash
Task: "Unit test UT/NameNormalizationTest.java"
Task: "Integration test IT/EnrollmentTest.java"
Task: "Create MAIN/EnrollmentThrottle.java"
Task: "Create MAIN/LabelPolicy.java (basic merge)"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1; **STOP and VALIDATE** with `IT/EnrollmentTest.java`
3. Demo: pool created programmatically, curl enroll, job runs on agent

### Incremental Delivery

1. Foundation → US1 (MVP)
2. US2 (UI/delegation) → US3 (tokens/bootstrap): completes the P1 set
3. US4, US5, US6, US7 (P2) one at a time, each with its tests
4. US8, US9 (P3), then Polish

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Commit after each task or logical group
- Where a task cites `data-model.md Entity.field`, the data model is the authority; do not copy its constraints into code comments

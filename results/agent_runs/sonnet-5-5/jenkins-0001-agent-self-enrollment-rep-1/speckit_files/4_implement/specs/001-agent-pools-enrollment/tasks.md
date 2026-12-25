---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-enrollment/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R14), data-model.md, contracts/ (enrollment-api.md, cli.md, pool-api.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md's Testing section and the repository convention ("test-covered changes") require unit tests in `core` and `JenkinsRule` tests in `test` for each story, including the 300-way concurrency test (SC-002) and the SSRF cases. Within a story, write the tests first and confirm they fail.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: User story (US1–US10) from spec.md
- Constrained fields are cited as `data-model.md` `Entity.field`. The citation points to the canonical rule; the task does not restate it.

## Path Conventions

Multi-module Maven build (plan.md). Short names used below:

- `MAIN` = `core/src/main/java/jenkins/agentpools`
- `RES` = `core/src/main/resources/jenkins/agentpools`
- `UNIT` = `core/src/test/java/jenkins/agentpools`
- `IT` = `test/src/test/java/jenkins/agentpools`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and test scaffolding

- [X] T001 Create the package skeletons `MAIN/` (with sub-packages `hook`, `activity`, `cli`), `RES/` and `RES/bootstrap/`. Add `MAIN/package-info.java` marking the package `@Restricted(NoExternalUse.class)` and an empty `RES/Messages.properties`.
- [X] T002 [P] Create the `IT/AgentPoolsTestSupport.java` helper for integration tests. It sets the root URL, creates a pool and tokens programmatically, posts to the enrollment endpoint with `JenkinsRule.WebClient`, and starts an embedded HTTP server to stand in for the hook.
- [X] T003 [P] Create the `UNIT/` and `IT/` directories with a smoke test `UNIT/PackageSmokeTest.java` so `mvn -pl core test -Dtest='jenkins.agentpools.*Test'` resolves.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, persistence, permissions, token handling, activity and the feature flag. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 [P] Implement `MAIN/EnrollmentToken.java` per data-model.md `EnrollmentToken`. Fields: `id`, `hash`, `prefix`, `defaultTokenValue`, `note`, `creatorId`, `creatorName`, `createdAt`, `expiresAt`, `maxUses`, `uses`, `revoked`, `revokedAt`, `revokedBy`, `isDefault`, plus the transient `reservedUses`. Implement the state `valid|expired|used-up|revoked`. Add `@Exported` getters that never expose the hash or the value.
- [X] T005 [P] Implement `MAIN/activity/ActivityEntry.java` and `MAIN/activity/ActivityLog.java`. Follow data-model.md `ActivityEntry.type`, `ActivityEntry.summary` and `ActivityEntry.detail`. Make it a ring of 5,000 entries, batch-flushed at most once per second and on shutdown to `agent-pools/<name>-activity.xml`. Provide visibility filtering (public summary versus detail). Redact token values, hook secrets and `Authorization` headers, which are never stored (FR-029, R8).
- [X] T006 [P] Implement `MAIN/AgentPoolsConfiguration.java` per data-model.md "Global settings" (`reservedLabels`, `allowedHookDestinations`, `defaultExecutorCap`). Persist it in `$JENKINS_HOME`.
- [X] T007 Implement `MAIN/AgentPool.java`. Cover all data-model.md `AgentPool` fields: `name`, `description`, `labels`, `executorsPerAgent`, `executorCap`, `remoteRoot`, `ceiling`, `retentionMinutes`, `hook`, `maintainers` (as `maintainerUsers` and `maintainerGroups`), `acceptedMoveSources`, `allowedReservedLabels`, `tokens`, `createdAt`, `createdBy`. Add the transient state (`reservedSlots`, in-flight name set, agent-count cache) and the per-pool and per-token short locks with the reservation methods `reserve()`, `commit()`, `release()` from R3. Make it `@ExportedBean`. Depends on T004 and T005.
- [X] T008 Implement `MAIN/AgentPoolManager.java` as an `@Extension` that loads `agent-pools/*.xml` at `InitMilestone.JOB_LOADED` and saves atomically via `XmlFile`. Provide the `ConcurrentHashMap` token-hash index, `create/get/list/delete`, and the `isEnabled()` check for `jenkins.agentpools.enabled=false`. When disabled it loads nothing (FR-031, R8). Enforce `data-model.md` `AgentPool.name` (regex, uniqueness, reserved path words, immutability). Depends on T007.
- [X] T009 [P] Implement `MAIN/PoolPermissions.java` with `checkRead(pool)`, `checkMaintain(pool)`, `checkAdmin()`, `isMaintainer(pool)` per the contracts/pool-api.md matrix and R10. Evaluate users and groups on every request against `data-model.md` `AgentPool.maintainers`, and add an `asPoolSystem(pool, node, Callable)` helper that verifies node membership before running as `ACL.SYSTEM2`. Depends on T007.
- [X] T010 [P] Implement `MAIN/TokenService.java`. Generate 256-bit `jap_`-prefixed base64url values, store the SHA-256 `data-model.md` `EnrollmentToken.hash` and `EnrollmentToken.prefix` from the random part, look up through the manager's hash index with `MessageDigest.isEqual`, and validate `EnrollmentToken.expiresAt` and `EnrollmentToken.maxUses` on creation (R2, FR-006). Reject anything outside the allowed lifetimes and ceiling. Depends on T004 and T008.
- [X] T011 [P] Implement `MAIN/PoolMembership.java` as a `NodeProperty` per data-model.md `PoolMembership` (`pool`, `tokenId`, `tokenNote`, `enrolledAt`, `facts`, `reportedLabels`, `keep`). Make its descriptor invisible when the feature is disabled. Provide a helper that lists a pool's agents from `Jenkins.getNodes()`.
- [X] T012 [P] Implement `MAIN/PoolMetrics.java` and `MAIN/PoolMetricsMXBean.java` per R9, with `LongAdder` counters registered as the JMX MXBean `jenkins.agentpools:type=Metrics`.
- [X] T013 [P] Unit tests in `UNIT/TokenServiceTest.java`, `UNIT/ActivityLogTest.java` and `UNIT/AgentPoolManagerTest.java`: hashing and prefix, constant-time lookup, ring trimming at 5,000, secret redaction, name validation, persistence round trip. Depends on T004–T010.

**Checkpoint**: Foundation ready. Stories can begin.

---

## Phase 3: User Story 1 - A machine joins a pool on its own (Priority: P1) 🎯 MVP

**Goal**: A machine with a pool name and a token enrolls over HTTP, receives connection details, and runs builds as an ordinary inbound agent.

**Independent Test**: With a programmatically created pool and token, POST an enrollment, connect with the result, and run a label-matched job. A job without a label never runs on it.

### Tests for User Story 1

> Write these first and confirm they fail.

- [X] T014 [P] [US1] Unit tests in `UNIT/NameResolverTest.java`: the `name`, then `hostname`, then `<pool>-<8 hex>` rule, replacement of invalid characters, and refusal of empty or built-in names (`""`, `(master)`, `Built-In Node`).
- [X] T015 [P] [US1] Unit tests in `UNIT/FailureThrottleTest.java`: 10 failures per source per 5 minutes, sliding window, the 10,000-entry LRU bound, and successes not counting.
- [X] T016 [P] [US1] Integration test `IT/EnrollmentTest.java`, covering US1 scenarios 1–7 and the contracts/enrollment-api.md error table: 200 body, 400, 401 (identical for an unknown pool), 409 `pool_full` and `token_exhausted`, 413 over 64 KiB, 429 with `Retry-After`, 500 `no_root_url`. A refused request changes no node, use count or agent count. Verify that EXCLUSIVE mode is set, that a job with no label never runs on the agent, and that a matching job runs on it.
- [X] T017 [P] [US1] Integration test `IT/EnrollmentConcurrencyTest.java`: 300 parallel enrollments finish within 60 s. With ceiling 100 exactly 100 succeed and the rest get 409. A token's `maxUses` is never exceeded. A slow hook stand-in does not delay other requests (SC-002, SC-003).

### Implementation for User Story 1

- [X] T018 [P] [US1] Create `MAIN/EnrollmentRequest.java`, `MAIN/EnrollmentResult.java` and `MAIN/EnrollmentException.java` (carrying HTTP status and error code). Parse and validate the request per contracts/enrollment-api.md limits (64 labels, 32 facts, 256-character fact values, 64-character labels, `executors` ≥ 1) and `data-model.md` `PoolMembership.facts`.
- [X] T019 [P] [US1] Implement `MAIN/NameResolver.java` (FR-014) and the in-flight-name serialisation used by the service (R3).
- [X] T020 [P] [US1] Implement `MAIN/LabelComputer.java` for the base case: pool labels + valid reported labels + OS + arch, normalised per R7 (valid character set, 64-character limit, dropped labels reported back). The executors rule is "requested, else `data-model.md` `AgentPool.executorsPerAgent`, clamped to `data-model.md` `AgentPool.executorCap`", with clamping reported back (FR-016).
- [X] T021 [P] [US1] Implement `MAIN/FailureThrottle.java` per R5.
- [X] T022 [P] [US1] Implement `MAIN/PoolAgentFactory.java`. It creates a `DumbSlave` with `JNLPLauncher(webSocket=true)`, `Node.Mode.EXCLUSIVE`, the `data-model.md` `AgentPool.remoteRoot` (Windows default when the reported OS contains "windows"), the computed labels and a `PoolMembership`. It returns the JNLP secret via `SlaveComputer.getJnlpMac`.
- [X] T023 [US1] Implement `MAIN/EnrollmentService.java`: the FR-013 pipeline in the order from contracts/enrollment-api.md (token validation → reservation of token use and slot under the short locks → name resolution → create node → commit use and Activity), with release in `finally` and cleanup of the node if the pool was deleted mid-flight. It records Activity and `PoolMetrics`. Depends on T018–T022 and T007–T012.
- [X] T024 [US1] Implement `MAIN/EnrollmentEndpoint.java` as an `UnprotectedRootAction` at `/agent-pools-enroll/` per R4: bearer parsing, content-type check, bounded 64 KiB body read, throttle first, JSON errors, `getUrlName()` returning `null` when disabled, and exclusion from CSRF the way `WebSocketAgents` is. Depends on T023.
- [X] T025 [US1] Add the Messages keys for the enrollment errors and Activity summaries to `RES/Messages.properties`.

**Checkpoint**: US1 works end to end and is testable on its own.

---

## Phase 4: User Story 2 - Administrator creates a pool and hands it to a team (Priority: P1)

**Goal**: Administrators create, edit and delete pools and name maintainers. Maintainers run day-to-day actions without Administer.

**Independent Test**: As an administrator create a pool with maintainers. As a non-administrator maintainer, day-to-day actions work and administrator-only ones are refused.

### Tests for User Story 2

- [X] T026 [P] [US2] Integration test `IT/PoolAdminTest.java` for US2 scenarios 1–5: creation form, rejection of bad, duplicate and reserved-path names, deletion removing all agents and making tokens unusable, and a maintainer removed from the list or group losing access immediately.
- [X] T027 [P] [US2] Integration test `IT/PoolPermissionsTest.java`, driving the full matrix in contracts/pool-api.md with a non-maintainer, a maintainer (by user and by group) and an administrator.

### Implementation for User Story 2

- [X] T028 [US2] Implement `MAIN/AgentPoolsLink.java` as a `ManagementLink` at `/manage/agent-pools/`. It serves the list and the `new`, `createPool` and per-pool dispatch (`getDynamic`), is hidden when the feature is disabled, and is also linked from the Nodes page and the dashboard side panel (FR-003, R13).
- [X] T029 [US2] Add the actions `createPool`, `configSubmit` and `delete` to `AgentPool`/`AgentPoolsLink`. Each is POST-only, performs the permission check from `PoolPermissions`, and enforces administrator-only editing of `data-model.md` `AgentPool.ceiling`, `AgentPool.executorCap`, `AgentPool.maintainers`, `AgentPool.acceptedMoveSources` and `AgentPool.allowedReservedLabels`. It also validates `AgentPool.retentionMinutes`, `AgentPool.executorsPerAgent` and `AgentPool.remoteRoot`. Changes apply to the next enrollment without restart (FR-005). Deletion removes the agents via `Jenkins.removeNode`, drops the tokens and deletes the pool and activity files (FR-004).
- [X] T030 [P] [US2] Create `RES/AgentPoolsLink/index.jelly`: the pool list with labels and online/ceiling counts, and the create and delete controls for administrators.
- [X] T031 [P] [US2] Create `RES/AgentPool/index.jelly` (Overview shell with labels and counts), `RES/AgentPool/sidepanel.jelly` (tabs Overview, Agents, Tokens, Bootstrap, Activity, Settings, each shown only if permitted) and `RES/AgentPool/settings.jelly` (editable fields, admin-only fields disabled or hidden for maintainers, and the delete confirmation text noting that running builds are interrupted).
- [X] T032 [P] [US2] Create `RES/AgentPoolsConfiguration/config.jelly` for the global reserved labels, allowed hook destinations and default executor cap (admin only).
- [X] T033 [US2] Add Messages keys for all US2 pages and validation messages to `RES/Messages.properties`, and record `SETTINGS_CHANGED` entries in Activity from `configSubmit`.

**Checkpoint**: US1 and US2 work together. Teams can own pools.

---

## Phase 5: User Story 3 - Maintainer manages enrollment tokens (Priority: P1)

**Goal**: Maintainers create, list and revoke tokens. Values are shown once.

**Independent Test**: Create a single-use token, enroll once, and see the second enrollment refused. Revoke a multi-use token and see new enrollments refused while existing agents stay connected.

### Tests for User Story 3

- [X] T034 [P] [US3] Integration test `IT/TokenLifecycleTest.java` for US3 scenarios 1–5: value shown only at creation, the Tokens tab never shows the full value, revoke stops enrollment immediately while existing agents stay connected, "Remove agents enrolled with this token", and rejection of an expiry above 7 days, no expiry, or `maxUses` above the ceiling.

### Implementation for User Story 3

- [X] T035 [US3] Add the `createToken`, `revokeToken` and `removeAgentsOfToken` POST actions to `MAIN/AgentPool.java`, using `TokenService`. Enforce `data-model.md` `EnrollmentToken.note`, `EnrollmentToken.expiresAt` and `EnrollmentToken.maxUses` (via T010). Record the creator in `EnrollmentToken.creatorId` and `EnrollmentToken.creatorName` and write `TOKEN_CREATED` and `TOKEN_REVOKED` Activity entries. Show the value once through the response of `createToken`.
- [X] T036 [US3] Create `RES/AgentPool/tokens.jelly`: the token list (note, prefix, creator, created, expiry, uses/max, revoked state, Revoke and "Remove agents" actions) and the creation form (expiry options 1 h, 24 h default, 7 d). Visible to maintainers and administrators only.
- [X] T037 [US3] Implement pruning of expired or used-up tokens 30 days after expiry (`data-model.md` `AgentPool.tokens`) as a step in the existing pool maintenance (do it at save time in `AgentPoolManager`, and also call it from `RetentionWork` once T066 exists). Add the Messages keys for US3.

**Checkpoint**: Token lifecycle works. P1 MVP complete (US1 + US2 + US3).

---

## Phase 6: User Story 4 - Bootstrap snippets and default token (Priority: P2)

**Goal**: Copyable snippets pre-filled with controller URL, pool and the default token. The default token rotates automatically.

**Independent Test**: Copy a snippet unmodified and run it to bring up an agent. A Read-only user sees `<TOKEN>`.

### Tests for User Story 4

- [X] T038 [P] [US4] Unit tests in `UNIT/BootstrapSnippetsTest.java`: escaping for shell, YAML and PowerShell, with hostile pool names and URLs.
- [X] T039 [P] [US4] Integration test `IT/BootstrapTest.java` for US4 scenarios 1–4: snippets contain the URL, pool and default token for a maintainer, with `<TOKEN>` for a Read user and no token in the page or API. A new pool has exactly one default token with a 7-day expiry. Rotation creates the next default token 1 day before expiry, keeps the old one valid, and never leaves more than two valid default tokens.

### Implementation for User Story 4

- [X] T040 [P] [US4] Create the templates `RES/bootstrap/cloud-init.tmpl`, `daemonset.tmpl`, `systemd.tmpl` and `windows-service.ps1.tmpl` per R11 (enrollment call, JSON extraction with `jq` falling back to `python3`/`sed`, `ConvertFrom-Json` on Windows, `agent.jar` from `<url>/jnlpJars/agent.jar`, `java -jar … -webSocket`).
- [X] T041 [US4] Implement `MAIN/BootstrapSnippets.java` to render the templates with `URL`, `POOL` and `TOKEN`, escaped per target, with `<TOKEN>` redaction decided server-side by `PoolPermissions`.
- [X] T042 [US4] Extend `TokenService`/`AgentPoolManager.create` so every new pool gets one default token (7-day expiry, uses limited by the ceiling only, value kept as `Secret` in `data-model.md` `EnrollmentToken.defaultTokenValue`, flagged by `EnrollmentToken.isDefault`). Depends on T010 and T008.
- [X] T043 [US4] Implement `MAIN/DefaultTokenRotationWork.java` as a `PeriodicWork` running every 15 minutes, per R11 and the `EnrollmentToken.isDefault` limit.
- [X] T044 [P] [US4] Create `RES/AgentPool/bootstrap.jelly` with one block per snippet and a Copy button using the existing `copy-button` component. Add Messages keys.

**Checkpoint**: Zero-step onboarding works.

---

## Phase 7: User Story 5 - Returning machines, rebuilds and moves between pools (Priority: P2)

**Goal**: The same name rejoins as the same agent. An administrator-allowed move between pools works.

**Independent Test**: Enroll, enroll again with the same name and new labels (one node, refreshed). Enroll with another pool's token and see the move. Enrolling over a manual node gives 409.

### Tests for User Story 5

- [X] T045 [P] [US5] Integration test `IT/ReenrollmentTest.java` for US5 scenarios 1–4: same node kept with history, refreshed labels, executors and membership, no ceiling needed for an existing pool agent, a token use still consumed, 409 `name_conflict` for the built-in node and a manual node, 409 `move_not_allowed`, and an accepted move recorded in both pools' Activity and subject to the destination ceiling and label rules. Also cover 100 repeated re-enrollments and two simultaneous same-name enrollments, each leaving one node (SC-006).

### Implementation for User Story 5

- [X] T046 [US5] Extend `MAIN/EnrollmentService.java` and `MAIN/PoolAgentFactory.java` to update an existing pool agent in place (keep the node, refresh labels, executors, `PoolMembership.tokenId`, `PoolMembership.tokenNote`, `PoolMembership.enrolledAt` and `PoolMembership.facts`), refuse nodes without `PoolMembership` with 409 (membership rule in data-model.md), and re-check existence under the in-flight name lock.
- [X] T047 [US5] Implement moves in `MAIN/EnrollmentService.java` against `data-model.md` `AgentPool.acceptedMoveSources` of the destination pool, with destination ceiling and label checks and `MOVED` Activity in both pools.
- [X] T048 [US5] Expose `acceptedMoveSources` in `RES/AgentPool/settings.jelly` (admin only) and add Messages keys.

**Checkpoint**: Rebuilds and promotions work without duplicates.

---

## Phase 8: User Story 6 - Labels from the image, with protection for scarce labels (Priority: P2)

**Goal**: Image capabilities become labels on every enrollment. Reserved labels cannot be self-assigned.

**Independent Test**: A machine reporting `cuda12` runs a `cuda12` job. A reported reserved label is not granted.

### Tests for User Story 6

- [X] T049 [P] [US6] Unit tests in `UNIT/LabelComputerTest.java`: invalid labels (whitespace, `&|!()<>=\`) dropped and recorded, reserved labels refused unless allowed, from-scratch recomputation, and case-sensitive reserved matching.
- [X] T050 [P] [US6] Integration test `IT/ReservedLabelsTest.java` for US6 scenarios 1–4: stale labels disappear after re-enrollment, a reserved label from a report or a hook is omitted and recorded as `LABEL_OMITTED`, a maintainer cannot save a reserved pool label without an administrator's allowance, and 0 of 100 reserved-label attempts succeed (SC-007).

### Implementation for User Story 6

- [X] T051 [US6] Extend `MAIN/LabelComputer.java` with reserved-label handling from `AgentPoolsConfiguration.reservedLabels` and `data-model.md` `AgentPool.allowedReservedLabels`, applied to reported, hook and pool labels, re-checked on every enrollment. Write `LABEL_OMITTED` and `EXECUTORS_CLAMPED` Activity entries.
- [X] T052 [US6] Validate pool labels (`data-model.md` `AgentPool.labels`) and the reserved-label rule in the `configSubmit` action in `MAIN/AgentPool.java`. Expose `allowedReservedLabels` in `RES/AgentPool/settings.jelly` for administrators only.

**Checkpoint**: Self-reported labels are safe.

---

## Phase 9: User Story 7 - Admission hook (Priority: P3)

**Goal**: A pool can consult an external service that allows, refuses and labels each enrollment, with SSRF protection.

**Independent Test**: A hook that refuses gives 403 with its reason. An unreachable hook gives 503 or allows, per setting.

### Tests for User Story 7

- [X] T053 [P] [US7] Unit tests in `UNIT/DestinationGuardTest.java`: loopback, link-local, unspecified, multicast, private and ULA, CGNAT, metadata addresses (including IPv4-mapped IPv6), administrator allow-list hosts and CIDRs, and the scheme check.
- [X] T054 [P] [US7] Integration test `IT/AdmissionHookTest.java` for US7 scenarios 1–6: allow with labels, 403 with the reason and no use consumed, timeout, error, non-200, unparseable or oversized answers with `REFUSE` (503) and `ALLOW`, blocked loopback and redirect targets (including a redirect to an internal address and a DNS-rebinding case), the secret and signature headers sent only to the configured host and port, Test hook output with the secret absent, and no secret in pages, API or Activity.

### Implementation for User Story 7

- [X] T055 [P] [US7] Implement `MAIN/hook/DestinationGuard.java` per R6 (all resolved addresses checked, administrator allow-list from `AgentPoolsConfiguration.allowedHookDestinations`).
- [X] T056 [P] [US7] Implement `MAIN/hook/AdmissionHook.java` for `data-model.md` AdmissionHook `url`, `secret` and `onUnreachable` (the 10 s timeout and 3-hop redirect limit are fixed), with `Secret` storage.
- [X] T057 [US7] Implement `MAIN/hook/HookClient.java`: `java.net.http.HttpClient` with `NEVER` redirects, manual redirects up to 3 hops each validated by `DestinationGuard`, connection to the validated IP with the original host for SNI and `Host`, `ProxyConfiguration` proxy selector, 64 KiB response cap, and secret and `X-Agent-Pool-Signature` HMAC headers stripped on any host change. Depends on T055 and T056.
- [X] T058 [US7] Integrate the hook into `MAIN/EnrollmentService.java` after reservation and before name resolution (403 `hook_refused`, 503 `hook_unavailable`, hook labels passed to `LabelComputer`), with `HOOK_CALL` Activity (status, latency, a 2 KB body excerpt for non-2xx or unparseable answers) and hook latency metrics.
- [X] T059 [US7] Add the `testHook` POST action to `MAIN/AgentPool.java` (maintainer only) returning status, redacted headers and the first 2 KB of the body. Add the hook fields to `RES/AgentPool/settings.jelly` (the secret as a never-prefilled password field) and Messages keys.

**Checkpoint**: Hooks work safely.

---

## Phase 10: User Story 8 - Developers see what pools offer (Priority: P3)

**Goal**: Read-only users discover pools, utilization and activity. The feature can be fully disabled.

**Independent Test**: As a Read-only user, open the list and a pool Overview. Start with `-Djenkins.agentpools.enabled=false` and confirm everything is absent.

### Tests for User Story 8

- [X] T060 [P] [US8] Integration test `IT/ReadOnlyAndFlagTest.java` for US8 scenarios 1–3: a Read user sees the list, Overview, Agents, Bootstrap (redacted) and public Activity but not Tokens or Settings, and with the flag off the page, links, CLI, API and endpoint (404) are absent while existing nodes stay ordinary and pool data stays on disk.

### Implementation for User Story 8

- [X] T061 [P] [US8] Implement the 24 h utilization sampler (a per-pool in-memory ring of 1,440 one-minute samples, per R13) in `MAIN/AgentPool.java` or a new `MAIN/UtilizationSampler.java` driven by a `PeriodicWork`. Overview shows "collecting…" after a restart.
- [X] T062 [P] [US8] Create `RES/AgentPool/activity.jelly`, showing the public summary to Read users and the detail (hook excerpt, source address, facts, token note and creator) only to maintainers and administrators.
- [X] T063 [US8] Complete `RES/AgentPool/index.jelly` with the utilization chart and online/ceiling counts. Verify the tab visibility rules in `sidepanel.jelly`, and verify that every extension (link, CLI, endpoint, descriptor) honours `AgentPoolManager.isEnabled()`.

**Checkpoint**: Discovery and the kill switch work.

---

## Phase 11: User Story 9 - Agents tab, retention and removal (Priority: P3)

**Goal**: Maintainers manage the pool's agents. Offline agents are cleaned up automatically.

**Independent Test**: Take an agent offline longer than retention and see it removed. An agent marked *Keep* stays.

### Tests for User Story 9

- [X] T064 [P] [US9] Integration test `IT/RetentionAndAgentsTest.java` for US9 scenarios 1–4: columns shown, removal after `data-model.md` `AgentPool.retentionMinutes`, *Keep* never removed, the never-connected grace of `max(retention, 10 min)`, and maintainer disconnect or remove working only on the pool's own agents and without Computer permissions.

### Implementation for User Story 9

- [X] T065 [US9] Add the `removeAgent`, `disconnectAgent` and `setKeep` POST actions to `MAIN/AgentPool.java`. Each calls `PoolPermissions.checkMaintain` and verifies `PoolMembership.pool`, then runs through `asPoolSystem`. It records `AGENT_REMOVED` Activity. `PoolMembership.keep` is settable only by a maintainer.
- [X] T066 [US9] Implement `MAIN/RetentionWork.java` as a `PeriodicWork` every minute per R12, using the offline cause timestamp with the fallback to `max(enrolledAt, last connect)`, and the grace period.
- [X] T067 [P] [US9] Create `RES/AgentPool/agents.jelly` showing name, status, labels, executors, enrolled-at, token note, the `image` fact and last build, with the maintainer actions. Add Messages keys.

**Checkpoint**: Pool lifecycle is automatic.

---

## Phase 12: User Story 10 - CLI and API (Priority: P3)

**Goal**: Automation uses the CLI and reads JSON/XML pool data.

**Independent Test**: Run the four commands with the permissions from contracts/cli.md. Fetch `api/json?depth=1` as users with different rights.

### Tests for User Story 10

- [X] T068 [P] [US10] Integration test `IT/PoolCliTest.java` for US10 scenarios 1–2 and contracts/cli.md errors: output formats, `--ttl 0` and out-of-range TTLs rejected, `--uses` range, ambiguous prefix revoking nothing, unknown pool and unreadable pool giving the same message, and not-a-member agent errors.
- [X] T069 [P] [US10] Integration test `IT/PoolApiTest.java` for US10 scenario 3 and FR-028: `api/json` and `api/xml` per user, `depth=1` sections only for those allowed to see them, and no token value, hash or hook secret anywhere in any output.

### Implementation for User Story 10

- [X] T070 [P] [US10] Implement `MAIN/cli/ListAgentPoolsCommand.java` (`list-agent-pools`).
- [X] T071 [P] [US10] Implement `MAIN/cli/CreateEnrollmentTokenCommand.java` (`--uses`, `--ttl 1h|24h|7d`, `--note`) over `TokenService`.
- [X] T072 [P] [US10] Implement `MAIN/cli/RevokeEnrollmentTokenCommand.java` with ambiguous-prefix and no-match handling.
- [X] T073 [P] [US10] Implement `MAIN/cli/RemovePoolAgentCommand.java`.
- [X] T074 [US10] Finish the `@Exported` API on `MAIN/AgentPool.java`, `MAIN/EnrollmentToken.java` and `MAIN/PoolMembership.java` per contracts/pool-api.md "API content": per-caller checks inside the getters, the Bootstrap section omitted for Read users, and token values never exported. Register the CLI commands only when the feature is enabled.

**Checkpoint**: All stories complete.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification and hardening

- [X] T075 [P] Wire `PoolMetrics` end to end (R9): enrollments per minute, refusals by reason, hook latency, agents per pool, and enrollment-to-first-build time through a `RunListener` in `MAIN/PoolMetrics.java`. Add the unit test `UNIT/PoolMetricsTest.java`.
- [X] T076 [P] Add the restart-persistence test `IT/PersistenceTest.java` (FR-032): pools, hashed tokens, use counts, revocation, agents and activity all survive a `RestartableJenkinsRule` restart. Also check the "ceiling lowered below count" and "pool deleted during enrollment" edge cases.
- [X] T077 [P] Add the no-secrets test `IT/SecretLeakTest.java`: scan logs, Activity files, pool XML, API output and pages for token values, hook secrets and `Authorization` headers (SC-005).
- [X] T078 [P] Run the localisation and style checks over `RES/Messages.properties` and every Jelly file: no hard-coded strings, and `mvn spotless:apply` followed by `spotless:check`. Mark internal classes `@Restricted(NoExternalUse)`.
- [X] T079 Run SpotBugs on `core` (`mvn -pl core -am verify -DskipTests` with the repository's SpotBugs profile) and fix the findings in `MAIN/`.
- [X] T080 Validate quickstart.md end to end: all of sections 1–5, including the 300-way load check. Fix any divergence between the docs and the implementation.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: none.
- **Foundational (2)**: after Setup. Blocks all stories.
- **US1–US3 (P1)**: after Foundational. US1 is the MVP core. US2 and US3 provide the UI around it.
- **US4–US6 (P2)**: after Foundational. US4's default-token creation (T042) touches pool creation from US2. US5 and US6 extend `EnrollmentService` and `LabelComputer` from US1.
- **US7–US10 (P3)**: after Foundational. US7 extends `EnrollmentService` (US1). US8 relies on the pool pages from US2. US9 on US2 and US3. US10 on US3.
- **Polish (13)**: after the desired stories.

### User Story Dependencies

- **US1**: after Foundational only. Its tests create pools and tokens programmatically through the test support (T002).
- **US2**: after Foundational. Independent of US1 in code.
- **US3**: after Foundational. Its UI lives in the pool page from US2 (T028, T031), so do US2 first or stub the page in the test.
- **US4**: after US2 and US3 (page and token service).
- **US5, US6, US7**: after US1 (same service and computer classes).
- **US8**: after US2. **US9**: after US2 and US3. **US10**: after US3.

### Within Each Story

- Tests first and failing, then models, services, endpoints and views.
- Tasks touching the same file (`EnrollmentService.java`, `AgentPool.java`, `settings.jelly`, `Messages.properties`) are sequential: T023 → T046 → T047 → T058, and T029 → T035 → T052 → T059 → T065 → T074.

### Parallel Opportunities

- Setup: T002 and T003.
- Foundational: T004, T005, T006, T009, T010, T011 and T012 after their listed dependencies.
- After Foundational, US1 and US2 can proceed in parallel (different files).
- Within a story, all `[P]` tests together and `[P]` classes in different files together.

---

## Parallel Example: User Story 1

```text
# Tests together:
T014 NameResolverTest, T015 FailureThrottleTest, T016 EnrollmentTest, T017 EnrollmentConcurrencyTest

# Independent classes together:
T018 EnrollmentRequest/Result/Exception, T019 NameResolver, T020 LabelComputer,
T021 FailureThrottle, T022 PoolAgentFactory
# Then sequentially: T023 EnrollmentService → T024 EnrollmentEndpoint
```

---

## Implementation Strategy

### MVP First (US1, then US2 and US3)

1. Phase 1 and Phase 2.
2. Phase 3 (US1). **Stop and validate**: enroll a machine and run a job. This already delivers goals G1, G3 and G5.
3. Add US2 and US3 to hand pools to teams and manage tokens (the full P1 set).

### Incremental Delivery

1. Setup + Foundational.
2. P1: US1 → US2 → US3, each independently tested.
3. P2: US4 (Bootstrap), US5 (returning machines), US6 (labels).
4. P3: US7 (hook), US8 (discovery and flag), US9 (retention), US10 (CLI/API).
5. Polish and quickstart validation.

### Parallel Team Strategy

After Foundational: one developer on US1 (endpoint and service), another on US2 and US3 (UI and actions). Later US4, US8, US9 and US10 can go to separate developers because they touch mostly separate files. US5, US6 and US7 share `EnrollmentService`, so sequence them.

---

## Notes

- `[P]` means different files and no dependency on unfinished tasks.
- The `[Story]` label traces each task to its user story. Setup, Foundational and Polish tasks carry none.
- Pool name and token constraints live only in data-model.md. Tasks cite `Entity.field` and do not restate them.
- Commit after each task or logical group.

## Implementation Notes

Decisions taken while implementing (no one was available to ask):

- **T057 hook transport**: `HookClient` connects directly to the validated IP with its own small HTTP/1.1 client (an `SSLSocket` with SNI and hostname verification for https). `java.net.http.HttpClient` cannot pin an address and set `Host`, which the DNS-rebinding protection needs. When a `ProxyConfiguration` applies, it uses `HttpURLConnection` through `ProxyConfiguration.open`. Every hop is still checked by `DestinationGuard`.
- **T023 order**: the agent name is resolved (and classified as new, returning or move) before the reservation, so a returning agent needs no slot. Token validation, name checks and the reservation still happen before the hook.
- **T078**: the repository configures Checkstyle (run in `validate`) and no Spotless plugin, so Checkstyle and SpotBugs were the style gates. Both pass (`mvn -pl core -am verify -DskipTests`).
- **T080**: the quickstart flows are covered by the `jenkins.agentpools` tests, including the 300-way load check. Starting a real `agent.jar` against the endpoint was not done.

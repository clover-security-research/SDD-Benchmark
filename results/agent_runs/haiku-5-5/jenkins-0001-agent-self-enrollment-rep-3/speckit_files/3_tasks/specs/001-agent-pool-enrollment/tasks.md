# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pool-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md names the test classes under `core/src/test/java/jenkins/pools/` and quickstart.md's "Done when" requires them to pass. The spec does not demand test-first development, so tests are written alongside each story rather than mandated to fail first.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1 P1, US2 P1, US3 P2, US4 P2, US5 P2, US6 P3, US7 P3, US8 P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Field citations use the form `data-model.md` `Entity.field`. Paths are relative to the repository root.

## Path Conventions

- Feature code: `core/src/main/java/jenkins/pools/`
- CLI commands: `core/src/main/java/hudson/cli/`
- Views: `core/src/main/resources/jenkins/pools/`
- Tests: `core/src/test/java/jenkins/pools/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the build and create the package skeleton; resolve the small library spikes that the plan defers to task start.

- [ ] T001 Confirm the `core` module compiles on JDK 21 from this checkout (`mvn -pl core -DskipTests compile`, `core/pom.xml`)
- [ ] T002 [P] Create the package skeleton: `core/src/main/java/jenkins/pools/package-info.java` (`@NonNullByDefault` and `@Restricted` as in neighbouring packages), directories `core/src/main/resources/jenkins/pools/AgentPools/` and `core/src/main/resources/jenkins/pools/AgentPool/`, and `core/src/test/java/jenkins/pools/`
- [ ] T003 [P] Spike R-06: check which JSON library core already uses for parsing and generation (`core/pom.xml` and existing `core/src/main/java` imports); record the decision under R-06 in `specs/001-agent-pool-enrollment/research.md`
- [ ] T004 [P] Spike R-09: check whether the metrics facility (`micrometer-observation` or the existing core approach) is on the `core` classpath without a new dependency; record the decision under R-09 in `specs/001-agent-pool-enrollment/research.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core domain pieces every story depends on: pool model, tokens, pool-agent property, Activity log, pool registry with the global lock and the feature switch, and the permission rules.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T005 Spike R-03 (blocks the connection-secret tasks T023, T038, T041): prototype in a throwaway `core/src/test/java/jenkins/pools/SecretSpikeTest.java` whether `JnlpAgentReceiver.DATABASE` (`core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`, read by `core/src/main/java/jenkins/agents/WebSocketAgents.java:88`) can return a generation-specific secret for pool agents. Check acceptance (a) to (d) in research.md R-03. Record the chosen mechanism (delegation point or the small core change) in research.md R-03
- [ ] T006 [P] Create `core/src/main/java/jenkins/pools/PoolNames.java`: validate pool names against `data-model.md` `Pool.name` (`[a-z0-9][a-z0-9-]{0,62}`); normalise requested agent names per `data-model.md` `EnrollmentRequest.requestedName` and R-11 (characters outside `A-Za-z0-9-` become `-`, length 1 to 63; empty result falls back to host name, then to `<pool>-<8 hex>`)
- [ ] T007 Create `core/src/test/java/jenkins/pools/PoolNamesTest.java`: `Build_17.local` normalises to `Build-17-local`; empty results fall back; generated names have the `<pool>-<8 hex>` form; invalid pool names are rejected
- [ ] T008 Create `core/src/main/java/jenkins/pools/AgentPool.java` (Saveable, persisted via `XmlFile` at `$JENKINS_HOME/agent-pools/<name>/config.xml`, reloadable without restart per FR-008). Fields per `data-model.md` `Pool.name` (immutable after creation), `Pool.description`, `Pool.labels`, `Pool.executorsPerAgent` (1 to 32), `Pool.remoteRootDirectory` (default `/home/jenkins/agent` on Linux and macOS, `C:\jenkins\agent` on Windows), `Pool.agentCeiling` (at least 1), `Pool.retentionMinutes` (default 10), `Pool.admissionHook`, `Pool.maintainers`, `Pool.tokens`. Nested `AdmissionHookConfig` with `AdmissionHookConfig.url`, `AdmissionHookConfig.sharedSecret` and `AdmissionHookConfig.unreachableBehaviour` (default `REFUSE`). Static `TOKEN_KEY` as an `HMACConfidentialKey` (`Pool.tokenKeyRef`, D-01)
- [ ] T009 Add permission rules to `core/src/main/java/jenkins/pools/AgentPool.java` (depends on T008): maintainer means the user id or a group in the current `Authentication` authorities; `Jenkins.ADMINISTER` bypasses (D-10, R-08). Methods: `canMaintain()`, `canSetCeilingAndMaintainers()` (administrators only, FR-003), `canRead()` via `Jenkins.READ` (FR-040)
- [ ] T010 [P] Create `core/src/main/java/jenkins/pools/PoolAgentProperty.java`: a `NodeProperty` on `hudson.slaves.DumbSlave` with `PoolAgentProperty.poolName`, `PoolAgentProperty.enrollingTokenId`, `PoolAgentProperty.enrolledAt`, `PoolAgentProperty.secretGeneration`, `PoolAgentProperty.keep` (default false), `PoolAgentProperty.reportedFacts`, `PoolAgentProperty.lastOnlineAt`, `PoolAgentProperty.lastOfflineAt` and `PoolAgentProperty.firstBuildAt` (all per `data-model.md`)
- [ ] T011 Create `core/src/main/java/jenkins/pools/EnrollmentToken.java` (depends on T008 for `AgentPool.TOKEN_KEY`). Fields per `data-model.md` `EnrollmentToken.id`, `EnrollmentToken.digest`, `EnrollmentToken.prefix`, `EnrollmentToken.note`, `EnrollmentToken.createdBy`, `EnrollmentToken.createdAt`, `EnrollmentToken.expiresAt` (never more than 7 days from creation), `EnrollmentToken.maxUses`, `EnrollmentToken.uses`, `EnrollmentToken.revoked` and `EnrollmentToken.isDefault`. Generate 32 random bytes from `SecureRandom`, encode URL-safe base64 without padding, prefix `jpe_` (R-04). Store `HMAC-SHA256(TOKEN_KEY, token)` as hex and the first 6 characters as the prefix. Compare digests with `MessageDigest.isEqual` (D-02). Derive state `active`, `revoked`, `expired` or `exhausted`. `reserved` is transient and not persisted
- [ ] T012 Create `core/src/test/java/jenkins/pools/EnrollmentTokenTest.java` (depends on T011): digest verification, prefix length, expiry limits (1 h, 24 h, 7 d only; zero refused), `maxUses` range against the ceiling (`EnrollmentToken.maxUses`), derived state
- [ ] T013 [P] Create `core/src/main/java/jenkins/pools/ActivityLog.java` with a nested `ActivityEntry` type. Append-only JSON Lines at `$JENKINS_HOME/agent-pools/<name>/activity.jsonl`; typed fields only, per `data-model.md` `ActivityEntry.event` (the listed event enum), `ActivityEntry.tokenNote`, `ActivityEntry.hookBodyExcerpt` (first 2 KB) and the remaining fields. No field can carry a token value. Compact to the newest 5,000 entries when the file passes 5,500 lines, written atomically (D-12, R-14)
- [ ] T014 Create `core/src/test/java/jenkins/pools/ActivityLogTest.java` (depends on T013): compaction keeps the newest 5,000; every written line is scanned for the token values used in the test and none is found; `hookBodyExcerpt` is capped at 2 KB
- [ ] T015 Create `core/src/main/java/jenkins/pools/AgentPools.java`: root action `/agent-pools` (`Jenkins.READ` for the list), the pool registry loaded from `$JENKINS_HOME/agent-pools/` at startup, pool lookup by name, one global `ReentrantLock` (D-03, R-05), and the feature switch `jenkins.agentPools.enabled` read via `SystemProperties`, default true (D-16, R-15, FR-050). Expose `isEnabled()` for every later component to check
- [ ] T016 Create `core/src/test/java/jenkins/pools/AgentPoolPermissionsTest.java` (depends on T009): a matrix of administrator, maintainer of this pool, maintainer of another pool, and read-only user for reading, token and setting changes, and ceiling and maintainer changes (FR-003, FR-040 to FR-042)

**Checkpoint**: Foundation ready. Pool model, token model, pool-agent property, Activity log, registry and permissions exist. Story work can begin.

---

## Phase 3: User Story 1 - Machine joins a pool on boot and takes builds (Priority: P1) 🎯 MVP

**Goal**: An administrator creates a pool. A machine presents a pool token to `POST /agent-pool-enroll/{pool}`, becomes an online WebSocket agent, and runs only jobs whose label expression matches its labels.

**Independent Test**: Create a pool with labels `linux docker`, ceiling 5, and use its default token. A machine presenting that token appears under Nodes as an online agent within 60 seconds. A job restricted to `linux && docker` runs on it. A job without a label expression does not.

### Implementation for User Story 1

- [ ] T017 [US1] In `core/src/main/java/jenkins/pools/AgentPools.java`: administrator create and delete of pools (FR-001, FR-002). Create the default token with the pool (FR-014, `data-model.md` `EnrollmentToken.isDefault`: 7 days, `EnrollmentToken.maxUses` equal to the ceiling). Delete disconnects and removes all pool agents, revokes all tokens and makes in-flight enrollments refuse (FR-007, edge case)
- [ ] T018 [US1] Create `core/src/main/resources/jenkins/pools/AgentPools/index.jelly` and `core/src/main/resources/jenkins/pools/AgentPools/Messages.properties`: pool list visible to `Jenkins.READ`, a "New pool" form for administrators with name, description, labels, executors, remote root, ceiling, retention, optional hook and maintainers (US1 scenario 5), and an empty state until a pool exists (FR-049)
- [ ] T019 [US1] Add request parsing and validation to `core/src/main/java/jenkins/pools/EnrollmentService.java` (new file) per `data-model.md` `EnrollmentRequest.labels`, `EnrollmentRequest.executors`, `EnrollmentRequest.facts` and the 64 KB body limit (`EnrollmentRequest` validation rules). Refuse executors outside 1 to 32 and oversized bodies with `invalid_request`, drop only the invalid labels and keep the valid ones, and make no reservation on a bad request
- [ ] T020 [US1] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: the enrollment algorithm for a new agent. Step A (under the global lock): check token pool, not revoked, not expired, uses remaining (`EnrollmentToken.uses`, `EnrollmentToken.maxUses`, counting reservations; `EnrollmentToken.reserved` is transient), the ceiling (`Pool.agentCeiling`, counting all pool agents and reservations) and the name, then reserve. Hook step: a seam that returns "no hook" until T046. Step C (under the lock): re-check pool existence, token state and ceiling, then create a `hudson.slaves.DumbSlave` with `JNLPLauncher` in WebSocket mode, mode `EXCLUSIVE` (so unlabelled jobs never run on it, FR-004), labels from the pool and the request plus `os` and `arch` (FR-026), working directory from `Pool.remoteRootDirectory`, and `PoolAgentProperty` with `PoolAgentProperty.poolName`, `PoolAgentProperty.enrollingTokenId`, `PoolAgentProperty.enrolledAt` and `PoolAgentProperty.reportedFacts`. Increment `EnrollmentToken.uses` once, record the Activity entry `enrolled` with source address, token note and creator (FR-028, FR-044), and release the reservation. A token revoked or expired between reservation and commit fails with `unauthorised`
- [ ] T021 [US1] Create `core/src/main/java/jenkins/pools/EnrollmentAction.java`: `UnprotectedRootAction` at `agent-pool-enroll`, `POST /{poolName}` with `@RequirePOST` (405 otherwise), bearer authentication only (FR-018, R-07, D-06), 404 when the feature is off (R-15). Return the error shape `{ "error": { "code", "message" } }` with the codes of `contracts/enrollment-api.md`. Unknown pool and bad token return the identical 401 `unauthorised` body (D-07). The 200 response carries `agentName`, `connectionSecret`, `controllerUrl`, `webSocket` (`true`), `workDirectory`, `labels`, `executors` and `returning` per `data-model.md` Enrollment result. Record the source address
- [ ] T022 [P] [US1] Create `core/src/main/java/jenkins/pools/EnrollmentCrumbExclusion.java`: a `CrumbExclusion` matching only the path `/agent-pool-enroll/` and disabled when the feature is off (R-07, D-06, FR-018)
- [ ] T023 [US1] Wire the connection secret for generation 1 in `core/src/main/java/jenkins/pools/EnrollmentService.java`, using the mechanism chosen in T005. Set `PoolAgentProperty.secretGeneration` to 1 on creation and return the secret in `connectionSecret`. If T005 requires the small core change, make it in `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` and keep today's name-derived behaviour for non-pool agents (R-03 criterion d)
- [ ] T024 [US1] Create `core/src/test/java/jenkins/pools/EnrollmentServiceTest.java`: order of checks (FR-019), reservation released on every refusal, pool-full at the ceiling, new agent carries pool labels plus reported labels plus `os` and `arch`, default working directory per OS
- [ ] T025 [US1] Create `core/src/test/java/jenkins/pools/EnrollmentActionTest.java`: HTTP status codes and bodies per `contracts/enrollment-api.md` (400, 401, 404 with the feature off, 405, 409 `pool_full`, 409 `token_exhausted`), and identical 401 for an unknown pool and a bad token
- [ ] T026 [US1] Create `core/src/test/java/jenkins/pools/EnrollmentConcurrencyTest.java`: ten simultaneous requests on a single-use token yield exactly one success; two simultaneous requests for the last slot under the ceiling yield exactly one success (SC-004)
- [ ] T027 [US1] Create `core/src/test/java/jenkins/pools/AgentPoolRealAgentTest.java`: a real inbound WebSocket agent started with the returned `connectionSecret` connects and runs a job restricted to its labels; a job without a label expression does not run on it. Model it on `core/src/test/java/hudson/slaves/JNLPLauncherRealTest.java`

**Checkpoint**: User Story 1 is functional and testable on its own with the default token.

---

## Phase 4: User Story 2 - Team maintainer runs its own pool without Administer (Priority: P1)

**Goal**: A pool maintainer, without Administer, copies a bootstrap snippet with the current default token, creates and revokes tokens, edits labels, executors, retention and hook, and removes agents.

**Independent Test**: As a maintainer without Administer, open the Bootstrap tab and confirm the snippet holds the controller URL, pool name and working token. Create a single-use token, enroll one machine (a second enrollment is refused), then revoke a second token and confirm it can no longer enroll.

### Implementation for User Story 2

- [ ] T028 [US2] Create the pool page shell `core/src/main/resources/jenkins/pools/AgentPool/overview.jelly` with tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings, and links to it from the Nodes page and the dashboard (FR-005). Confirm the exact Nodes and dashboard jelly locations in the core tree before editing
- [ ] T029 [US2] Add token creation to `core/src/main/java/jenkins/pools/AgentPool.java` (`doCreateToken`) and create `core/src/main/resources/jenkins/pools/AgentPool/tokens.jelly`. Inputs: note (`data-model.md` `EnrollmentToken.note`, required for maintainer tokens), expiry of 1 h, 24 h or 7 d with default 24 h (`EnrollmentToken.expiresAt`), and maximum enrollments between 1 and the ceiling (`EnrollmentToken.maxUses`). Show the full value once (FR-011). Afterwards the list shows only note, prefix, `EnrollmentToken.createdBy`, creation and expiry times, `EnrollmentToken.uses` and state. Maintainers and administrators only (FR-009, FR-010, FR-011)
- [ ] T030 [US2] Add to `core/src/main/java/jenkins/pools/AgentPool.java`: `doRevokeToken` (sets `EnrollmentToken.revoked`, stops new enrollments immediately, FR-012, Activity `token_revoked`; does not disconnect agents, FR-013) and `doRemoveAgentsForToken`, which removes agents whose `PoolAgentProperty.enrollingTokenId` matches the revoked token ("Remove agents enrolled with this token", FR-013, US2 scenario 5)
- [ ] T031 [US2] Create `core/src/main/resources/jenkins/pools/AgentPool/agents.jelly` and add the actions to `core/src/main/java/jenkins/pools/AgentPool.java`: list each agent with name, status, labels, executors, `PoolAgentProperty.enrolledAt`, token note, reported image fact and last build (FR-037). Disconnect and remove are allowed only when the maintainer check and the existing `Computer.DISCONNECT` or `Computer.DELETE` permission both pass (FR-038, FR-043, D-11). Add a maintainer-only toggle for `PoolAgentProperty.keep` (FR-039, Assumptions)
- [ ] T032 [US2] Create `core/src/main/resources/jenkins/pools/AgentPool/settings.jelly` and `doSubmitSettings` in `core/src/main/java/jenkins/pools/AgentPool.java`: maintainers edit labels (space-separated, each validated, `Pool.labels`), `Pool.executorsPerAgent` (1 to 32), `Pool.remoteRootDirectory` and `Pool.retentionMinutes`. Only administrators see and change `Pool.agentCeiling` and `Pool.maintainers`; a maintainer's attempt is refused (FR-003, US2 scenario 7). A maintainer of pool A cannot change pool B (FR-042, US2 scenario 6). Changes take effect without restart (FR-008)
- [ ] T033 [US2] Create `core/src/main/resources/jenkins/pools/AgentPool/bootstrap.jelly` and snippet generation in `core/src/main/java/jenkins/pools/AgentPool.java`: four snippets (cloud-init, Kubernetes DaemonSet, systemd unit, Windows service in PowerShell) pre-filled with the controller URL, pool name and newest active default token, each with a Copy action (FR-015, FR-016). Each snippet calls the enrollment endpoint with `curl` (or PowerShell on Windows) and starts the agent with the returned details (FR-017, spec Assumptions). Read-only users see the `<enrollment-token>` placeholder (D-09, R-10)
- [ ] T034 [P] [US2] Create `core/src/main/java/jenkins/pools/PoolAgentComputerListener.java`: a `hudson.slaves.ComputerListener` that stamps `PoolAgentProperty.lastOnlineAt` and `PoolAgentProperty.lastOfflineAt` for pool agents (R-12)
- [ ] T035 [US2] Create `core/src/main/java/jenkins/pools/PoolMaintenanceWork.java`: an `AsyncPeriodicWork` that runs every minute and does two things. (1) Rotates the default token when less than 1 day of `EnrollmentToken.expiresAt` remains, leaving the old default valid until its own expiry (FR-014, R-13, `EnrollmentToken.isDefault`). (2) Removes pool agents offline for longer than `Pool.retentionMinutes` unless `PoolAgentProperty.keep` is set (FR-039, R-12). Write Activity `default_token_rotated` and `agent_removed` entries. Does nothing when the feature is off (R-15)
- [ ] T036 [US2] Create `core/src/test/java/jenkins/pools/PoolMaintenanceWorkTest.java` (depends on T035): default-token rotation at the one-day threshold, the old default staying valid, retention removal, and the `keep` flag preventing removal
- [ ] T037 [US2] Extend `core/src/test/java/jenkins/pools/AgentPoolPermissionsTest.java` with maintainer cases: create and revoke tokens, edit labels, executors, remote root, retention and hook, and disconnect and remove agents succeed for the maintainer of that pool only; changing ceiling or maintainers is refused

**Checkpoint**: Maintainers run their pool end to end without Administer (SC-007).

---

## Phase 5: User Story 3 - Rebuilt machine rejoins as the same agent (Priority: P2)

**Goal**: A machine with the same name enrolls again, is recognised as the same agent with history kept, gets refreshed labels and executors, and cannot take over a hand-made node.

**Independent Test**: Enroll `build-17`, run a build on it, enroll `build-17` again. Confirm one agent `build-17`, its history is still visible and its labels reflect the new enrollment. Confirm a hand-made node `build-17` is refused with a name conflict and is unchanged.

### Implementation for User Story 3

- [ ] T038 [US3] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: the returning-agent path. When the resolved name matches an existing pool agent, update that node in place so its history, workspace path and statistics stay (FR-022, US3 scenario 1), refresh its labels and executors and its pool membership (FR-022, FR-026), set `PoolAgentProperty.enrolledAt`, increment `PoolAgentProperty.secretGeneration` and return the new secret (FR-024), and disconnect any open connection under that name so the new enrollment replaces it (Assumptions, edge case). Do not count the returning agent against the ceiling again. Return `returning: true`
- [ ] T039 [US3] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: when the resolved name matches an existing node that is not a pool agent, refuse with `409 name_conflict` and leave that node unchanged (FR-023, `contracts/enrollment-api.md`). Check this in step A and again at commit
- [ ] T040 [US3] Extend `core/src/test/java/jenkins/pools/EnrollmentServiceTest.java`: returning agent keeps one agent and its history, labels and executors refresh, a hand-made node name is refused and unchanged
- [ ] T041 [US3] Extend `core/src/test/java/jenkins/pools/AgentPoolRealAgentTest.java`: after re-enrollment (generation 2), a connection with the generation-1 secret is refused on both WebSocket and JNLP, and the generation-2 secret connects (R-03 criteria a to c)

**Checkpoint**: Rebuilt machines rejoin as the same agent (SC-006).

---

## Phase 6: User Story 4 - Image-baked capabilities become labels automatically (Priority: P2)

**Goal**: Labels reported on enrollment become agent labels, labels removed from the report disappear on re-enrollment, pool labels stay, and the executor count follows the request or the pool default.

**Independent Test**: Enroll a machine without `cuda12`; a job restricted to `cuda12` is not picked up. Re-enroll the same name reporting `cuda12`; the job is picked up with no change to the pool or node.

### Implementation for User Story 4

- [ ] T042 [US4] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: recompute agent labels on every enrollment as pool labels plus reported labels plus `os` and `arch` (FR-026). Replace, do not merge, the previous reported labels, so labels removed from the report are gone while pool labels remain (US4 scenario 2). Labels are validated per `data-model.md` `EnrollmentRequest.labels`
- [ ] T043 [US4] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: executor precedence. Use the requested `EnrollmentRequest.executors` if present, otherwise `Pool.executorsPerAgent` (FR-027, US4 scenario 3). Refuse values outside 1 to 32 with `invalid_request` (400)
- [ ] T044 [US4] Extend `core/src/test/java/jenkins/pools/EnrollmentServiceTest.java`: a label removed from the report disappears on re-enrollment while pool labels remain; the pool default applies when no executor count is sent; an explicit count is used; 0 and 33 are refused

**Checkpoint**: Capability labels flow from images without editing Jenkins (US4 independent test).

---

## Phase 7: User Story 5 - Only hosts known to the asset inventory can join (Priority: P2)

**Goal**: A pool can consult an admission hook before admitting a machine. The hook can refuse with a reason, add labels, or be unreachable; the pool's setting decides. Maintainers can test the hook without enrolling a machine.

**Independent Test**: With a hook that answers `allow: false` and a reason, enrollment is refused with that reason and no agent is created. Change it to `allow: true` with a label; the agent gets the label. Stop the hook; refusal or admission follows the pool's "if unreachable" setting.

### Implementation for User Story 5

- [ ] T045 [P] [US5] Create `core/src/main/java/jenkins/pools/AdmissionHookClient.java`: JDK `java.net.http.HttpClient` with redirects followed (`Redirect.NORMAL`), an overall 10 s timeout including redirects (FR-033, FR-034, R-06), `AdmissionHookConfig.url` over http or https. POST JSON with the pool name, token note and request content only; never the enrollment token (FR-032). Send `Authorization: Bearer` with the shared secret only when configured. `User-Agent: Jenkins-AgentPools/1`. Validate the answer per `data-model.md` AdmissionHook decision (`allow` required, `reason` required on refusal, `labels` optional and validated). Any other answer, or no answer in 10 s, is unreachable. Return status, latency, headers and body excerpt (first 2 KB for non-2xx or unparseable answers)
- [ ] T046 [US5] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: replace the seam from T020 with the hook step (B), run with no lock held so a slow hook never delays another machine (FR-030, D-03). On allow, add the hook labels to the agent (FR-026). On refuse, return `403 forbidden` with the hook's reason, record `enrollment_refused`, and release the reservation. On unreachable, apply `AdmissionHookConfig.unreachableBehaviour`: `REFUSE` (default) gives `503 service_unavailable`, `ALLOW` admits without hook labels (FR-033, FR-035). Record `hook_called` with status, latency and body excerpt (FR-044)
- [ ] T047 [US5] In `core/src/main/java/jenkins/pools/AgentPool.java` and `core/src/main/resources/jenkins/pools/AgentPool/settings.jelly`: hook settings for maintainers. `AdmissionHookConfig.url` (http or https), `AdmissionHookConfig.sharedSecret` stored with `hudson.util.Secret` and never displayed again after saving (FR-031), and the `AdmissionHookConfig.unreachableBehaviour` choice with `REFUSE` as default. The hook URL is shown only to maintainers and administrators (`contracts/cli-and-data-api.md`)
- [ ] T048 [US5] Add `doTestHook` to `core/src/main/java/jenkins/pools/AgentPool.java` and a "Test hook" button to `core/src/main/resources/jenkins/pools/AgentPool/settings.jelly`. Send the sample request `{"request":{"name":"jenkins-hook-test","sample":true}}` (`contracts/admission-hook.md`). Show the status code, response headers and body (first 2 KB if non-2xx or unparseable). Create no agent, consume no token, never show the shared secret (FR-036, US5 scenario 4)
- [ ] T049 [US5] Create `core/src/test/java/jenkins/pools/AdmissionHookClientTest.java` (depends on T045) with a local HTTP server: allow and refuse; timeout at 10 s including a redirect; redirect followed to the final answer; invalid answer treated as unreachable; the shared secret and the enrollment token never appear in the request body or logs
- [ ] T050 [US5] Extend `core/src/test/java/jenkins/pools/EnrollmentServiceTest.java` (depends on T046): refusal gives 403 with the reason and no agent; unreachable with `REFUSE` gives 503; unreachable with `ALLOW` admits without hook labels; hook labels appear on the agent; a slow hook for one machine does not block another (FR-030)

**Checkpoint**: The admission hook works in both directions and Test hook reports without side effects.

---

## Phase 8: User Story 6 - Developer sees what a pool offers (Priority: P3)

**Goal**: Any user with overall read access sees each pool's labels, online and ceiling counts, 24-hour utilisation, and the read-only tabs, but cannot change anything.

**Independent Test**: As a read-only user, open the pool list and a pool's Overview. Labels, online/ceiling counts and 24-hour utilisation are shown and no management action is offered.

### Implementation for User Story 6

- [ ] T051 [US6] Build the Overview content in `core/src/main/resources/jenkins/pools/AgentPool/overview.jelly` and `core/src/main/java/jenkins/pools/AgentPool.java`: labels, online agents against `Pool.agentCeiling`, and executor utilisation for the last 24 hours (FR-006, US6 scenario 3). Compute utilisation on demand from the build history of runs on the pool's agents in the last 24 hours, so no new storage is added (decision recorded in Notes)
- [ ] T052 [US6] Update `core/src/main/resources/jenkins/pools/AgentPools/index.jelly` to show each pool's labels and online and ceiling counts (US6 scenario 1)
- [ ] T053 [US6] Gate every change control in `overview.jelly`, `agents.jelly`, `tokens.jelly`, `settings.jelly` and `AgentPool.java` on the rules from T009, so read-only users see Overview, Agents, Bootstrap (placeholder only) and Activity with no create, revoke, edit or remove control. Server-side, a direct POST to any change action is refused (FR-040, FR-042, quickstart scenario 10)
- [ ] T054 [US6] Create `core/src/main/resources/jenkins/pools/AgentPool/activity.jelly` and the Activity read in `core/src/main/java/jenkins/pools/AgentPool.java`: newest entries from `ActivityLog`, visible to `Jenkins.READ`, with no token value in any entry (FR-044, FR-045, SC-008)
- [ ] T055 [US6] Extend `core/src/test/java/jenkins/pools/AgentPoolPermissionsTest.java` with read-only cases: list, Overview, Agents, Bootstrap and Activity are readable; every change action is refused for read-only users

**Checkpoint**: Job authors can discover pool labels without any management rights.

---

## Phase 9: User Story 7 - Machine moves from staging to production pool (Priority: P3)

**Goal**: An agent enrolled in pool A that enrolls with a valid token of pool B moves to pool B, subject to B's ceiling, and both pools' Activity logs record the move.

**Independent Test**: Enroll `build-9` with a token of `helix-gpu-staging`, then with a token of `helix-gpu`. The agent belongs only to `helix-gpu`, its labels come from that pool, and both Activity logs show the move. If `helix-gpu` is full, the move is refused and the agent stays in staging.

### Implementation for User Story 7

- [ ] T056 [US7] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: the move path. When the resolved agent belongs to pool A and the token is for pool B, apply B's ceiling (`Pool.agentCeiling`, counting B's agents and reservations; the moving agent is not already counted in B), then set `PoolAgentProperty.poolName` to B and take labels, executors and remote root from B (FR-025, FR-026, US7 scenario 1). Refuse with `409 pool_full` when B is full and leave the agent in A (US7 scenario 2)
- [ ] T057 [US7] In `core/src/main/java/jenkins/pools/EnrollmentService.java`: record the Activity entry `agent_moved_out` in pool A and `agent_moved_in` in pool B with the same agent name and token notes (FR-025, FR-044, `data-model.md` `ActivityEntry.event`)
- [ ] T058 [US7] Extend `core/src/test/java/jenkins/pools/EnrollmentServiceTest.java`: a move changes pool membership and labels, pool A no longer counts the agent, both Activity logs record the move, and a move into a full pool is refused with the agent left in A

**Checkpoint**: Promotion between pools works with ceiling and audit guarantees.

---

## Phase 10: User Story 8 - Automation reads and manages pools (Priority: P3)

**Goal**: Scripts list pools, create and revoke tokens, and remove agents through the Jenkins CLI, and read pool data as structured data, with the same permissions as the UI.

**Independent Test**: As a maintainer, run `create-agent-pool-token helix-gpu --uses 1 --ttl 1h --note test`. The value prints once. Revoke it by its first 6 characters. A `depth=2` read shows the note and state but not the value.

### Implementation for User Story 8

- [ ] T059 [P] [US8] Create `core/src/main/java/hudson/cli/ListAgentPoolsCommand.java`: `list-agent-pools [--json]`, `Jenkins.READ`, output with pool name, labels and online and ceiling counts (`contracts/cli-and-data-api.md`)
- [ ] T060 [P] [US8] Create `core/src/main/java/hudson/cli/CreateAgentPoolTokenCommand.java`: `create-agent-pool-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, defaults `--uses 1`, `--ttl 24h`, empty note. Refuse `--ttl 0` with `tokens must expire within 7 days`, and refuse `--uses` outside 1 to the ceiling (`EnrollmentToken.maxUses`). Print the full value to stdout once only, never to the CLI log, Activity or errors. Maintainer or administrator only. Exit codes 0, 1, 2, 3 as in the contract
- [ ] T061 [P] [US8] Create `core/src/main/java/hudson/cli/RevokeAgentPoolTokenCommand.java`: `revoke-agent-pool-token <pool> <prefix>`, maintainer or administrator. Refuse when the prefix is ambiguous within the pool and return exit code 3 when nothing matches
- [ ] T062 [P] [US8] Create `core/src/main/java/hudson/cli/RemoveAgentPoolAgentCommand.java`: `remove-agent-pool-agent <pool> <agent>`, requires the maintainer check and `Computer.DELETE` (D-11)
- [ ] T063 [US8] Add structured data to `core/src/main/java/jenkins/pools/AgentPool.java` and `core/src/main/java/jenkins/pools/EnrollmentToken.java` (`@Exported`): `api/json` for the pool list and for a pool with `depth=2` including agents, tokens, bootstrap and activity. Tokens expose only `EnrollmentToken.prefix`, `EnrollmentToken.note`, `EnrollmentToken.createdBy`, creation and expiry times, `EnrollmentToken.uses`, `EnrollmentToken.maxUses`, state and `EnrollmentToken.isDefault`, never the digest or a value. Bootstrap data uses the placeholder `<enrollment-token>` for every caller. The hook secret is never returned. Read-only `GET` only (FR-048, R-16)

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, the feature switch, secret hygiene, performance and the end-to-end validation.

- [ ] T064 [P] Add the metrics of FR-046 (enrollments per minute, refusals by reason, hook latency, agents per pool, time from enrollment to first build) through the library confirmed in T004. Create `core/src/main/java/jenkins/pools/PoolAgentRunListener.java` to set `PoolAgentProperty.firstBuildAt` once, on the first build of an agent (R-09)
- [ ] T065 Add the feature-switch cases to `core/src/test/java/jenkins/pools/EnrollmentActionTest.java`: with `jenkins.agentPools.enabled=false` the endpoint returns 404, pool pages are absent, the CLI commands are absent and maintenance work does not run (FR-050, R-15)
- [ ] T066 [P] Review `core/src/main/java/jenkins/pools/` for secret leaks: no token value, connection secret or hook shared secret in logs, Activity, error messages or data responses (FR-011, FR-031, FR-044, FR-048, SC-008). Fix any finding
- [ ] T067 [P] Review `core/src/main/java/jenkins/pools/AdmissionHookClient.java` and `core/src/main/java/jenkins/pools/EnrollmentService.java` so that the enrollment token is never placed in the hook request (FR-032) and the hook call holds no lock (FR-030)
- [ ] T068 Add the performance cases to `core/src/test/java/jenkins/pools/EnrollmentConcurrencyTest.java`: 300 simultaneous enrollments with a 5 s hook finish within 60 s with no failure caused by another request, the ceiling is never exceeded (SC-002, SC-004); enrollment without a hook has p95 under 500 ms (SC-003)
- [ ] T069 [P] Delete the throwaway `core/src/test/java/jenkins/pools/SecretSpikeTest.java` from T005 once the R-03 decision is recorded
- [ ] T070 Run `mvn -pl core test -Dtest='jenkins.pools.*Test' -Dsurefire.failIfNoSpecifiedTests=false` and the quickstart scenarios in `specs/001-agent-pool-enrollment/quickstart.md`; record the results, including any failure, in the handoff

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T003 and T004 must finish before T064.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. T005 (R-03 spike) blocks T023, T038 and T041.
- **User Stories (Phase 3+)**: Depend on Foundational. US1 and US2 are P1 and are both needed for the usable core. US3 to US5 build on US1's enrollment path. US6 to US8 are read, move and automation features built on the same pool model.
- **Polish (final phase)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Needs Foundational. Uses the default token created with the pool, so it does not need US2's token UI.
- **US2 (P1)**: Needs Foundational. Shares `AgentPool.java` and the views with US1 (sequential edits).
- **US3 (P2)**: Extends the US1 enrollment service with the returning and name-conflict paths.
- **US4 (P2)**: Extends the US1 labels and executors.
- **US5 (P2)**: Replaces the US1 hook seam (T020) with the real hook step (T046).
- **US6 (P3)**: Adds read views and gating on top of US2 pages.
- **US7 (P3)**: Extends the enrollment service with the move path.
- **US8 (P3)**: Wraps the existing token and agent operations in CLI and structured data.

### Within Each User Story

- Models before services; services before endpoints and views; core behaviour before tests that extend it.
- Tasks that edit the same file run in sequence (for example, `EnrollmentService.java` in US1, US3, US4, US5, US7; `AgentPool.java` and `settings.jelly` in US2, US5, US6).

### Parallel Opportunities

- Setup: T002, T003 and T004 in parallel.
- Foundational: T006, T010 and T013 in parallel; then T007, T011 and T014 once their dependencies are in place.
- US1: T022 can run alongside T017 to T021.
- US2: T034 can run alongside T028 to T033.
- US5: T045 can run before T046.
- US8: T059, T060, T061 and T062 in parallel (separate CLI files).
- Polish: T064, T066, T067 and T069 in parallel.

---

## Parallel Example: User Story 8

```bash
# Launch the four CLI commands together (separate files, no shared dependency):
Task: "Create ListAgentPoolsCommand in core/src/main/java/hudson/cli/ListAgentPoolsCommand.java"
Task: "Create CreateAgentPoolTokenCommand in core/src/main/java/hudson/cli/CreateAgentPoolTokenCommand.java"
Task: "Create RevokeAgentPoolTokenCommand in core/src/main/java/hudson/cli/RevokeAgentPoolTokenCommand.java"
Task: "Create RemoveAgentPoolAgentCommand in core/src/main/java/hudson/cli/RemoveAgentPoolAgentCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (includes the T005 spike)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: a machine enrolls with the default token, appears online within 60 s, and runs only matching jobs
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 (MVP): enrollment works with the default token
3. US2: maintainers run pools without Administer (completes P1)
4. US3, US4, US5 (P2): rejoin, labels, admission hook
5. US6, US7, US8 (P3): read views, promotion between pools, CLI and structured data
6. Polish: metrics, feature switch, secret hygiene, performance, validation

---

## Notes

**Decisions made without a reviewer (recorded for the handoff):**

1. **Tests included.** plan.md names the test classes and quickstart.md's "Done when" needs them to pass. Test-first ordering is not mandated, because the spec does not request TDD.
2. **Constitution gate.** `.specify/memory/constitution.md` is still the unfilled template, so no principle was checked. This matches plan.md D-00.
3. **Default token at creation.** The default token is created with each pool (FR-014), so US1 can be tested without the US2 token UI.
4. **Utilisation without new storage.** The 24-hour executor utilisation (FR-006) is computed on demand from build history on pool agents. plan.md lists no sampling store, so none is added.
5. **New file for first-build time.** `PoolAgentRunListener.java` (T064) sets `PoolAgentProperty.firstBuildAt`. plan.md's file list does not name it, so it is an addition.
6. **Read-only Bootstrap.** Read-only users see the `<enrollment-token>` placeholder (R-10, D-09). This is the plan's resolution of the FR-040 and FR-016 tension, and it needs the spec owner's confirmation.
7. **Spikes.** T003, T004 and T005 are open research items. Their outcomes must be written into research.md, and T005's result decides whether T023 touches `JnlpAgentReceiver.java`.
8. **Localisation.** Only English `Messages.properties` is produced. Translated files come from the existing translation tool and are out of scope here.

---

## Format Validation

Every task above uses `- [ ] Tnnn [P?] [USn?] Description with file path`. Setup, Foundational and Polish tasks carry no story label. User story tasks carry exactly one story label.

## Task Count

- Total tasks: 70
- Setup (Phase 1): 4
- Foundational (Phase 2): 12
- US1 (P1): 11
- US2 (P1): 10
- US3 (P2): 4
- US4 (P2): 3
- US5 (P2): 6
- US6 (P3): 5
- US7 (P3): 3
- US8 (P3): 5
- Polish: 7

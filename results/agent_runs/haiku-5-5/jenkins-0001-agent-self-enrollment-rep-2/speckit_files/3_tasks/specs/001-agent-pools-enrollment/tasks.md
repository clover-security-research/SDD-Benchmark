---

description: "Task list for Agent Pools & Self-Enrollment"

---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks are included because plan.md (Testing, Project Structure) and quickstart.md name the test classes and commands that verify the spec's acceptance scenarios and NFRs. They are written in each story's phase and should fail before the matching implementation task is completed.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US9)
- Include exact file paths in descriptions
- Constrained fields cite `data-model.md` as `Entity.field`

## Path Conventions

- Feature code: `core/src/main/java/jenkins/agents/pools/`, with the existing transport and CLI files named in plan.md
- Jelly views and help: `core/src/main/resources/jenkins/agents/pools/`
- Tests: `core/src/test/java/jenkins/agents/pools/` and `core/src/test/java/hudson/cli/`
- All paths are repository-relative. The feature is part of `core` (plan.md Structure Decision).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create the package directories `core/src/main/java/jenkins/agents/pools/`, `core/src/main/resources/jenkins/agents/pools/` (with `AgentPool/`, `AgentPools/` and `AgentPoolManagement/` subfolders) and `core/src/test/java/jenkins/agents/pools/` as laid out in plan.md Source Code
- [ ] T002 [P] Create `core/src/main/java/jenkins/agents/pools/Messages.properties` and the localizer-generated `Messages.java` wrapper so every new user-visible string goes through `Messages` (plan.md Constitution Check)
- [ ] T003 Verify the core module still compiles with the new empty package: `mvn -pl core -DskipTests compile`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core model, persistence, registry and the shared security helpers that every user story depends on. No user story work can begin until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Implement the feature switch as a `GlobalConfiguration` in `core/src/main/java/jenkins/agents/pools/AgentPoolConfiguration.java`, enabled by default with no flag needed (FR-043, FR-044). Pool pages, the enrollment endpoint and the Manage Jenkins link all check it.
- [ ] T005 Implement the `AgentPool` model fields and validation in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: `name`, `description`, `labels`, `executorsPerAgent`, `remoteRoot` (default `/home/jenkins/agent`, Windows default `C:\jenkins\agent`), `agentCeiling`, `retentionMinutes`, `hookUrl`, `hookSecret`, `hookUnreachablePolicy`, `reservedLabels`, `maintainers`, `defaultTokenId`. Enforce the rules in `data-model.md` `AgentPool.name` (URL-safe, unique, immutable after creation), `AgentPool.labels` (valid node label syntax), `AgentPool.executorsPerAgent` (≥ 1), `AgentPool.remoteRoot`, `AgentPool.agentCeiling` (≥ 1), `AgentPool.retentionMinutes` (≥ 0) and `AgentPool.hookUrl` (http or https only). Covers FR-001.
- [ ] T006 Add XML persistence of pool configuration through `XmlFile` at `$JENKINS_HOME/agent-pools/<name>/config.xml` and a per-pool `ReentrantLock` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`. The config file must not hold any token value (research R-3, R-4). Depends on T005.
- [ ] T007 Implement the `AgentPools` registry as an `UnprotectedRootAction` at `/agent-pools` in `core/src/main/java/jenkins/agents/pools/AgentPools.java`. It loads pools on startup and exposes pool lookup. It also keeps a copy-on-write (`volatile` snapshot) token index keyed by SHA-256 hash (research R-1, R-4). Depends on T006.
- [ ] T008 [P] Implement `EnrollmentToken` in `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java`. Generate 32 bytes from `SecureRandom`, encoded as URL-safe base64 without padding behind a fixed prefix. Store only the SHA-256 hex digest and the first 6 characters, never the value. Derive status (`active`, `revoked`, `expired`, `used-up`). Cite `data-model.md` `EnrollmentToken.sha256` (64 hex chars), `EnrollmentToken.prefix` (6 chars), `EnrollmentToken.id`, `EnrollmentToken.revokedAt`, `EnrollmentToken.expiresAt`. Covers FR-009, FR-013, NFR-004, research R-5.
- [ ] T009 [P] Implement `ActivityLog` in `core/src/main/java/jenkins/agents/pools/ActivityLog.java` as an append-only JSON-lines file at `$JENKINS_HOME/agent-pools/<pool>/activity.log`. Compact to the newest 5,000 entries when the file exceeds 5,000 plus a fixed slack. Mask token values, connection secrets and hook secrets, keeping only the 6-character prefix. Bound `hookBody` to 2 KB. Cite `data-model.md` `ActivityEntry.at`, `ActivityEntry.kind` (enum list), `ActivityEntry.agent`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenCreator`, `ActivityEntry.sourceAddress`, `ActivityEntry.facts`, `ActivityEntry.reason`, `ActivityEntry.hookStatus`, `ActivityEntry.hookLatencyMs`, `ActivityEntry.hookBody`, `ActivityEntry.movedFrom`, `ActivityEntry.movedTo`. Covers FR-036, FR-037, NFR-004.
- [ ] T010 [P] Implement the `PoolAgentProperty` `NodeProperty` in `core/src/main/java/jenkins/agents/pools/PoolAgentProperty.java`. Cite `data-model.md` `PoolAgentProperty.poolName`, `PoolAgentProperty.tokenId`, `PoolAgentProperty.tokenNote`, `PoolAgentProperty.enrolledAt`, `PoolAgentProperty.keep` (default false), `PoolAgentProperty.facts` (string to string map), `PoolAgentProperty.connectionSecret` (`Secret`, 256-bit random) and `PoolAgentProperty.reportedLabels`. Covers FR-021, FR-024, FR-034, FR-035.
- [ ] T011 Implement the pool permission helpers in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: `canManage` (maintainer of this pool or `Jenkins.ADMINISTER`), `canAdminister` (`Jenkins.ADMINISTER`, used for ceiling, maintainers, create and delete), and a read check (`Jenkins.READ`). Also a masking helper for token values and bootstrap snippets. Cite `data-model.md` `AgentPool.maintainers`. Covers FR-002, FR-040, FR-041, FR-042. Depends on T005.
- [ ] T012 Create the pool's default token when the pool is created, in `core/src/main/java/jenkins/agents/pools/AgentPool.java`. It is valid for 7 days, is limited only by the agent ceiling and is marked default. Store its id in `defaultTokenId`. Cite `data-model.md` `EnrollmentToken.isDefault`, `EnrollmentToken.maxUses` (limited by the ceiling for the default token), `EnrollmentToken.expiresAt`, `AgentPool.defaultTokenId`. Covers FR-012. Depends on T006, T008.

**Checkpoint**: Foundation ready. Pools, tokens, Activity and the agent property exist, and user story work can begin.

---

## Phase 3: User Story 1 - Machines join a team pool on boot (Priority: P1) 🎯 MVP

**Goal**: A maintainer copies a bootstrap snippet. A new machine enrolls with the pool's token, becomes an ordinary online agent with the pool labels and the machine's OS and architecture, and takes matching jobs, all without an administrator.

**Independent Test**: Create pool `arcadia-linux` with labels `linux docker`, copy its Linux bootstrap snippet, start one machine from it with no administrator action, and confirm that it shows as online under Nodes within 60 seconds and runs a job restricted to `docker`.

### Tests for User Story 1 (plan.md Testing) ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T013 [P] [US1] Create `core/src/test/java/jenkins/agents/pools/EnrollmentServiceTest.java` with create-path cases: FR-017 check order, FR-018 name resolution and normalisation, new agent creation as `DumbSlave` with `PoolAgentProperty`, labels union with `linux` and `amd64`, executors fallback to the pool default, and a fresh secret per enrollment (US1 AS1, AS2)
- [ ] T014 [P] [US1] Create `core/src/test/java/jenkins/agents/pools/EnrollmentEndpointTest.java` with cases for bearer parsing, the 400 `invalid_request` and 401 `unauthorized` JSON error bodies, `Cache-Control: no-store` on success, and crumb exemption only for the enroll path (FR-016, FR-026)

### Implementation for User Story 1

- [ ] T015 [P] [US1] Implement `EnrollmentRequest` in `core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java`: parse the JSON body and validate. Cite `data-model.md` `EnrollmentRequest.os`, `EnrollmentRequest.arch` and `EnrollmentRequest.javaVersion` (required), `EnrollmentRequest.executors` (positive integer if present), and `EnrollmentRequest.name`, `EnrollmentRequest.hostname`, `EnrollmentRequest.labels`, `EnrollmentRequest.facts`. Invalid input returns 400 `invalid_request`. Covers FR-016.
- [ ] T016 [P] [US1] Implement `EnrollmentResponse` in `core/src/main/java/jenkins/agents/pools/EnrollmentResponse.java` for the success payload (`name`, `secret`, `controllerUrl`, `websocket: true`, `workDir`, `labels`, `executors`, `pool`) and the error payload (`error`, `message`). The response must never echo the token value. Covers FR-024, FR-026, contracts/enrollment-http.md.
- [ ] T017 [P] [US1] Implement `EnrollmentRateLimiter` in `core/src/main/java/jenkins/agents/pools/EnrollmentRateLimiter.java`: a per-source-address fixed window on failed token lookups only, held in a Guava `Cache`, for example 30 failures per minute. Successful enrollments are not counted. Covers FR-013, research R-5.
- [ ] T018 [P] [US1] Implement `ReservedLabels` in `core/src/main/java/jenkins/agents/pools/ReservedLabels.java`: drop self-reported labels that match `AgentPool.reservedLabels`, record a `RESERVED_LABEL_ATTEMPT` Activity entry, and leave pool-defined and hook labels unrestricted. Covers FR-029.
- [ ] T019 [US1] Implement token resolution and the pre-check in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`: hash the bearer token with SHA-256 and look it up in the pool token index without a lock. Check, in FR-017 order, pool match, not revoked, not expired and uses left, using `data-model.md` `EnrollmentToken.uses`, `EnrollmentToken.maxUses`, `EnrollmentToken.expiresAt`, `EnrollmentToken.revokedAt`. Then check the ceiling without a lock. Failures return 401 or 409. Depends on T008, T015. Covers FR-017, research R-4 step 1–2.
- [ ] T020 [US1] Implement the create-agent commit in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`: under the pool lock, re-check the ceiling, then resolve the name (requested name, hostname, or `<pool>-<8 hex>`, with invalid characters replaced by `-`, FR-018). Create an ordinary `DumbSlave` with `PoolAgentProperty` (T010) and the remote root (Windows default for `os` windows). Set labels as the union of pool labels, reported labels minus reserved labels (T018) and `os` and `arch`, following `data-model.md` `PoolAgentProperty.reportedLabels`. Set executors from the request or the pool default. Store a fresh connection secret. Increment `EnrollmentToken.uses` by one. Write Activity `ENROLLED`. Take the `Queue` lock inside the pool lock only. Depends on T006, T010, T012, T018, T019. Covers FR-018, FR-022, FR-023, FR-024, FR-025, FR-027, research R-4 step 4.
- [ ] T021 [P] [US1] Implement the connection-secret path in `core/src/main/java/jenkins/agents/pools/PoolAgentJnlpReceiver.java` (a `JnlpAgentReceiver` extension whose `owns()` is true for nodes carrying `PoolAgentProperty`) and add the new protected `secretOf(String)` hook in `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`. The database asks receivers first and falls back to `SLAVE_SECRET.mac(name)` only when none answers. Compare in constant time. Cite `data-model.md` `PoolAgentProperty.connectionSecret`. Covers FR-024, research R-2. This is the only change to core authentication, so non-pool agents must behave as before.
- [ ] T022 [US1] Implement the Stapler `doEnroll` action for `POST /agent-pools/<pool>/enroll` in `core/src/main/java/jenkins/agents/pools/EnrollmentEndpoint.java`. Parse the `Authorization: Bearer` header, apply the rate limiter (T017), call `EnrollmentService`, return JSON errors with the status codes in contracts/enrollment-http.md, and set `Content-Type: application/json; charset=UTF-8` and `Cache-Control: no-store` on success. Build `controllerUrl` from the configured root URL (FR-045). Refuse when the feature switch is off (T004). Depends on T015, T016, T017, T020. Covers FR-016, FR-026, FR-045.
- [ ] T023 [P] [US1] Implement `EnrollmentCrumbExclusion` in `core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java`, a `CrumbExclusion` that matches only the `/agent-pools/<pool>/enroll` path shape. Other POST endpoints keep crumb protection (research R-1, FR-016).
- [ ] T024 [P] [US1] Implement `AgentPoolManagement` in `core/src/main/java/jenkins/agents/pools/AgentPoolManagement.java`: a `ManagementLink` titled "Agent Pools" on Manage Jenkins, shown only when the feature is enabled (FR-001, FR-043).
- [ ] T025 [US1] Implement the create-pool action `doCreate` in `core/src/main/java/jenkins/agents/pools/AgentPools.java`, restricted to `Jenkins.ADMINISTER` (FR-001, FR-002). It creates the pool and its default token (T012). Depends on T007, T011, T012.
- [ ] T026 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPools/index.jelly`: the pool list, with the FR-044 empty state and a "Create pool" call to action shown to administrators only.
- [ ] T027 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/config.jelly`: the create and edit form with name, description, labels, executors per agent, remote root, retention and the other FR-001 fields (FR-001).
- [ ] T028 [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly`: the pool page shell with the tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings (FR-004). Later stories fill in each tab. Depends on T027.
- [ ] T029 [P] [US1] Implement `BootstrapSnippets` in `core/src/main/java/jenkins/agents/pools/BootstrapSnippets.java` (a helper file beyond the plan's layout) that renders four snippets: cloud-init, Kubernetes DaemonSet manifest, systemd unit and Windows service (PowerShell). Each calls `POST /agent-pools/<pool>/enroll` with the default token, starts the agent with the returned `name`, `secret`, `controllerUrl` and `workDir` without a manual step, and is pre-filled with the controller URL, pool name and default token (FR-014, FR-015, contracts/enrollment-http.md "Bootstrap snippet use").
- [ ] T030 [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly`: show the four snippets, each with a Copy action (FR-014). Depends on T029, T028.

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. A machine started from the bootstrap snippet is online under Nodes and can run a matching job.

---

## Phase 4: User Story 2 - Short-lived, revocable enrollment tokens (Priority: P1)

**Goal**: Maintainers create tokens with a note, expiry (1 h, 24 h or 7 d) and a maximum number of enrollments, and can revoke them or remove the agents enrolled with them. Each token value is shown once.

**Independent Test**: Create a single-use token, enroll one machine with it, and confirm that a second enrollment is refused with 409. Create another token, revoke it, and confirm enrollment with it is refused with 401 immediately.

### Tests for User Story 2 ⚠️

- [ ] T031 [US2] Add token-lifecycle cases to `core/src/test/java/jenkins/agents/pools/EnrollmentServiceTest.java`: a single-use token refused on second use with 409 `token_used_up`, a revoked token refused with 401, an expired token refused with 401, and a `--ttl 0` token that still enrolls until revoked or used up (US2 AS1, AS2, AS3, AS6)
- [ ] T032 [P] [US2] Add token CLI cases to `core/src/test/java/hudson/cli/AgentPoolCommandsTest.java` for `create-enrollment-token` and `revoke-enrollment-token`, including the ambiguous-prefix refusal (FR-038)

### Implementation for User Story 2

- [ ] T033 [US2] Implement `doCreateToken` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: a required note, expiry `1h`, `24h` (default) or `7d` from the UI, `maxUses` between 1 and the pool ceiling, and the creator recorded. Return the full value once and write `TOKEN_CREATED`. Permission: `canManage` (T011). Cite `data-model.md` `EnrollmentToken.maxUses` (1 ≤ maxUses ≤ agentCeiling), `EnrollmentToken.expiresAt`, `EnrollmentToken.creator`, `EnrollmentToken.createdAt`, `EnrollmentToken.note`. Covers FR-007, FR-009. Depends on T008, T011.
- [ ] T034 [US2] Add the CLI-only no-expiry option (`ttl 0`) to the token creation path in `core/src/main/java/jenkins/agents/pools/AgentPool.java`. Only this path may set `EnrollmentToken.expiresAt` to null. The token stays revocable and keeps its maximum uses. Covers FR-008. Depends on T033.
- [ ] T035 [US2] Implement `doRevokeToken` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: match by the 6-character prefix, refuse with a request for a longer prefix when more than one token matches, set `EnrollmentToken.revokedAt` once, and write `TOKEN_REVOKED`. Do not disconnect agents. Cite `data-model.md` `EnrollmentToken.revokedAt`. Covers FR-010, edge case on prefix ambiguity. Depends on T008, T011.
- [ ] T036 [US2] Implement the "remove agents enrolled with this token" action `doRemoveTokenAgents` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: disconnect and remove each pool node whose `PoolAgentProperty.tokenId` matches the token, and write `AGENT_REMOVED` for each. Covers FR-011, US2 AS5. Depends on T010, T035.
- [ ] T037 [US2] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/tokens.jelly`: a list of tokens showing note, prefix, creator, created time, expiry, uses and status. It includes Revoke and "Remove agents enrolled with this token" actions, and a create form. The full value appears once, on the creation result only. Visible to maintainers and administrators only (FR-009, FR-041). Depends on T033, T035, T036.
- [ ] T038 [P] [US2] Implement the CLI `create-enrollment-token` command in `core/src/main/java/hudson/cli/CreateEnrollmentTokenCommand.java` with `--uses N`, `--ttl 1h|24h|7d|0` and `--note TEXT`. It prints only the token value on stdout and the "will not be shown again" notice on stderr, and calls the same method as T033 and T034 (FR-038, FR-008, contracts/cli-and-api.md).
- [ ] T039 [P] [US2] Implement the CLI `revoke-enrollment-token` command in `core/src/main/java/hudson/cli/RevokeEnrollmentTokenCommand.java`, calling the same method as T035 (FR-038, contracts/cli-and-api.md).

**Checkpoint**: Tokens can be created, shown once, revoked and used to remove agents, from the UI and the CLI.

---

## Phase 5: User Story 3 - Team ownership without Administer (Priority: P1)

**Goal**: A maintainer who is not an administrator runs the pool day to day, but cannot change the ceiling or maintainer list, cannot create or delete pools, and sees only a public overview of pools they do not maintain.

**Independent Test**: As a maintainer of pool A without Administer, change pool A's labels, create a token and remove an agent. Attempt to change pool A's ceiling and to edit pool B, and confirm both are refused.

### Tests for User Story 3 ⚠️

- [ ] T040 [US3] Create `core/src/test/java/jenkins/agents/pools/AgentPoolPermissionTest.java` covering maintainer, Overall/Read and Administer boundaries for every action in FR-040 to FR-042, including the refused ceiling and maintainer-list change and the masked token and bootstrap views (SC-007, SC-008, US3 AS1 to AS4)

### Implementation for User Story 3

- [ ] T041 [US3] Enforce the admin-only fields in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: `agentCeiling` and `maintainers` change only when `canAdminister` (T011) passes, and otherwise the change is refused with no setting changed. Cite `data-model.md` `AgentPool.agentCeiling` and `AgentPool.maintainers` (admin-only edit). Covers FR-002, FR-042. Depends on T011.
- [ ] T042 [US3] Make labels, executors per agent, remote root, retention, reserved labels and the hook settings editable by maintainers in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, with edits applied to each agent at its next enrollment (US3 AS1). Depends on T041.
- [ ] T043 [US3] Gate the fields in `core/src/main/resources/jenkins/agents/pools/AgentPool/config.jelly` so that ceiling and maintainers appear read-only for maintainers. Depends on T027, T041.
- [ ] T044 [US3] Gate the tabs in `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly`: a user who does not maintain the pool sees only the public overview and no management actions (US3 AS3). Depends on T028, T011.
- [ ] T045 [US3] Mask token values and bootstrap token values for readers who are not maintainers or administrators in `core/src/main/java/jenkins/agents/pools/BootstrapSnippets.java` and `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly`, showing the token as masked (FR-041, data-model rules, SC-008). Depends on T029, T030, T011.

**Checkpoint**: Maintainers run their pool, and the admin-only boundary holds in the UI, the CLI and the API.

---

## Phase 6: User Story 4 - Rebuilt machines come back as the same agent (Priority: P2)

**Goal**: A machine that rejoins with an existing name updates the existing agent. History is kept, labels and executors are refreshed, and a node that is not a pool agent is never taken over.

**Independent Test**: Enroll `build-17`, run a build, re-enroll with the same name and an added label `cuda12`, and confirm the same agent carries `cuda12` and no `build-17-2` exists. Enroll `mac-sign-01` (a manual node) and confirm 409.

### Tests for User Story 4 ⚠️

- [ ] T046 [US4] Add update-path cases to `core/src/test/java/jenkins/agents/pools/EnrollmentServiceTest.java`: same agent with history kept, `cuda12` added then removed while pool labels remain, and a 409 `name_conflict` leaving `mac-sign-01` unchanged (US4 AS1 to AS4)

### Implementation for User Story 4

- [ ] T047 [US4] Implement the update path in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`: when the resolved name is a pool agent of the same pool, update it in place, keep build history, workspace locations and statistics, refresh `PoolAgentProperty.enrolledAt`, `tokenId`, `tokenNote`, `facts` and `reportedLabels`, and issue a fresh `connectionSecret`. Covers FR-019, research R-8. Depends on T020.
- [ ] T048 [US4] Recalculate labels on every enrollment in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` as `AgentPool.labels` ∪ (`PoolAgentProperty.reportedLabels` minus `AgentPool.reservedLabels`) ∪ hook labels ∪ `{os, arch}`, so a machine's dropped label is removed and pool labels remain (FR-022, research R-7). Depends on T047.
- [ ] T049 [US4] Refuse with 409 `name_conflict` when the resolved name is an existing node that is not a pool agent, leaving that node unchanged, in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` (FR-020, research R-8). Depends on T020.

**Checkpoint**: Rebuilt and rebooted machines rejoin as the same agent with refreshed labels.

---

## Phase 7: User Story 5 - Admission check before a machine joins (Priority: P2)

**Goal**: A pool can consult a team-run admission hook before a machine is admitted. The hook can refuse with a reason or add labels. Maintainers can test it without enrolling a machine.

**Independent Test**: Configure a hook that refuses hosts not on an allow-list. Enroll one allowed host and one refused host, and confirm the allowed host joins with the hook labels and the refused host gets 403 with the reason. Use Test hook and confirm the status, headers and body are shown.

### Tests for User Story 5 ⚠️

- [ ] T050 [P] [US5] Create `core/src/test/java/jenkins/agents/pools/AdmissionHookClientTest.java` using the JDK `HttpServer`: allow, refuse, non-200 refusal, timeout at 10 seconds, non-JSON treated as unreachable, redirect followed, and body capped at 2 KB (FR-030 to FR-032, FR-037)

### Implementation for User Story 5

- [ ] T051 [P] [US5] Implement `AdmissionHookClient` in `core/src/main/java/jenkins/agents/pools/AdmissionHookClient.java` with `java.net.http.HttpClient`, `Redirect.NORMAL`, a 10-second request timeout, the instance proxy settings from `ProxyConfiguration`, the request body from contracts/admission-hook.md, and the `X-Jenkins-Pool-Hook-Secret` header when `AgentPool.hookSecret` is set. Classify the answer as allow, refuse or unreachable per FR-031, and cap the body read at 2 KB. Cite `data-model.md` `AgentPool.hookUrl` (http or https), `AgentPool.hookSecret` (`Secret`). Covers FR-030 to FR-032, FR-037, research R-6.
- [ ] T052 [US5] Integrate the hook into `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` after the pre-check and with no lock held. A refusal returns 403 `hook_refused` with the reason. An unreachable hook returns 503 `hook_unreachable` under `REFUSE`, or proceeds without hook labels under `ALLOW`. Add the hook labels to the label set. Write `HOOK_CALLED` with status and latency. Cite `data-model.md` `AgentPool.hookUnreachablePolicy`. Covers FR-017, FR-026, FR-028, NFR-003. Depends on T019, T020, T051.
- [ ] T053 [US5] Implement `doTestHook` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: send a sample enrollment named `hook-test` (`os` linux, `arch` amd64, `javaVersion` test), return the status code, headers and body bounded to 2 KB, create no agent and use no token, and write a `HOOK_CALLED` entry marked as a test. Covers FR-033, contracts/admission-hook.md. Depends on T051.
- [ ] T054 [US5] Add the hook fields and the Test hook button to `core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly` (the Settings tab): `hookUrl`, `hookSecret` (never shown again after save), `hookUnreachablePolicy` and the Test hook action (FR-001, FR-033). Depends on T028, T053.

**Checkpoint**: Admission hooks gate enrollment, add labels, and can be tested safely.

---

## Phase 8: User Story 6 - Large scale-outs enroll without queueing (Priority: P2)

**Goal**: Hundreds of concurrent enrollments complete together. The ceiling and token use limits are never exceeded, and a slow hook does not delay other machines.

**Independent Test**: Send 300 concurrent requests against a pool with ceiling 250 and a token with 300 uses, one hook call delayed. Confirm all finish within 60 seconds, exactly 250 agents exist, the other 50 get 409 `pool_full`, and the slow hook does not delay the others.

### Tests for User Story 6 ⚠️

- [ ] T055 [US6] Create `core/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java`: 300 concurrent enrollments with ceiling 250 (exactly 250 agents, 50 × 409), a 9-second hook not delaying others, and a token with 5 uses presented by 20 machines (exactly 5 succeed). Use an `ExecutorService` and a `CountDownLatch` start gate (SC-003, NFR-001, NFR-003, research R-12)

### Implementation for User Story 6

- [ ] T056 [US6] Re-validate at commit in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`: under the pool lock, re-check the ceiling against the count of nodes with `PoolAgentProperty` for this pool, and re-check `EnrollmentToken.uses`, `EnrollmentToken.maxUses`, `EnrollmentToken.revokedAt` and `EnrollmentToken.expiresAt`. Return 409 `pool_full` or `token_used_up` on failure, and still record the hook call in Activity. Covers FR-028, edge cases on hook-then-full. Depends on T020, T052.
- [ ] T057 [US6] Enforce lock ordering in the node write path in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java` and `core/src/main/java/jenkins/agents/pools/AgentPool.java`: pool lock first, then `Queue` lock, and never the reverse. No lock is held while the hook runs (research R-4 step 4). Depends on T056.

**Checkpoint**: The ceiling and token limits hold under concurrent load, and hook latency is isolated.

---

## Phase 9: User Story 7 - Developers see what a pool offers (Priority: P3)

**Goal**: Users with Overall/Read see pool names, labels, counts, utilization, agents and activity summaries. Tokens and secrets stay hidden. The same data is available through JSON and XML, and the CLI can list pools.

**Independent Test**: As a user with Overall/Read only, open the Agent Pools page and a pool's Overview, and request `api/json?depth=1`. Confirm labels, counts and 24-hour utilization appear, and tokens and bootstrap secrets do not.

### Tests for User Story 7 ⚠️

- [ ] T058 [US7] Create `core/src/test/java/jenkins/agents/pools/AgentPoolJsonApiTest.java` covering `depth=1` visibility: agents, labels and activity summaries are returned, and tokens and token-bearing bootstrap snippets are omitted for Overall/Read (FR-039, FR-041, US7 AS3)

### Implementation for User Story 7

- [ ] T059 [US7] Compute derived fields in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: `onlineCount`, `agentCount` (from nodes with `PoolAgentProperty` for this pool) and `utilization24h` from executor usage over the last 24 hours. Derived values are never persisted (data-model.md Derived). Covers FR-004, research R-3.
- [ ] T060 [US7] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/overview.jelly`: labels, online against ceiling, and 24-hour utilization, visible to Overall/Read (FR-004, FR-040). Depends on T059, T028.
- [ ] T061 [P] [US7] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly`: each pool agent's name, status, labels, executors, enrolment time, token note, image fact and last build, with disconnect and remove actions for maintainers. Cite `data-model.md` `PoolAgentProperty.enrolledAt`, `PoolAgentProperty.tokenNote`, `PoolAgentProperty.facts`. Covers FR-034, FR-040. Depends on T028.
- [ ] T062 [P] [US7] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly`: show kind, time and agent to all readers, and the token creator, source address and hook body only to maintainers and administrators. Cite `data-model.md` `ActivityEntry.tokenCreator`, `ActivityEntry.sourceAddress`, `ActivityEntry.hookBody`. Covers FR-040, FR-041. Depends on T009, T028.
- [ ] T063 [US7] Expose the `Api` JSON and XML data on `AgentPools.java` and `AgentPool.java` with `depth=1` including agents, tokens, bootstrap and activity, each filtered by what the requester may see. Omit hidden fields rather than masking them in the API. Covers FR-039, FR-040, FR-041, contracts/cli-and-api.md. Depends on T059.
- [ ] T064 [P] [US7] Implement the CLI `list-agent-pools` command in `core/src/main/java/hudson/cli/ListAgentPoolsCommand.java` with `--format text|json`, listing pools the caller can read with name, labels and counts (FR-038, FR-040, contracts/cli-and-api.md).
- [ ] T065 [US7] Add `list-agent-pools` cases to `core/src/test/java/hudson/cli/AgentPoolCommandsTest.java` (US7 AS2). Depends on T032, T064.

**Checkpoint**: Developers can discover pools in the UI, the JSON and XML API, and the CLI, without seeing secrets.

---

## Phase 10: User Story 8 - Pool clean-up: retention, removal and deletion (Priority: P3)

**Goal**: Offline agents are removed after the pool's retention time unless marked *Keep*. Maintainers can disconnect or remove agents, and deleting a pool removes its agents and revokes its tokens.

**Independent Test**: Set retention to 2 minutes, stop one machine, and confirm it is removed about 2 minutes later. Mark another offline agent *Keep* and confirm it stays. Delete the pool and confirm its agents and tokens are gone.

### Tests for User Story 8 ⚠️

- [ ] T066 [P] [US8] Create `core/src/test/java/jenkins/agents/pools/AgentPoolRetentionWorkTest.java` covering retention expiry, *Keep* surviving expiry, and pool deletion removing agents, revoking tokens and hiding Activity (US8 AS1 to AS3)

### Implementation for User Story 8

- [ ] T067 [P] [US8] Implement `PoolAgentRetentionWork` in `core/src/main/java/jenkins/agents/pools/PoolAgentRetentionWork.java`, a `PeriodicWork` that removes pool agents offline for longer than `AgentPool.retentionMinutes` unless `PoolAgentProperty.keep` is set. Remove through `Jenkins.removeNode` so node-removal listeners run and write `AGENT_REMOVED`. Covers FR-035, research R-9. Cite `data-model.md` `AgentPool.retentionMinutes` (≥ 0, default 10), `PoolAgentProperty.keep` (cleared on removal).
- [ ] T068 [P] [US8] Add the *Keep* toggle `doKeep` and `doUnkeep` to `core/src/main/java/jenkins/agents/pools/PoolAgentProperty.java`, for maintainers and administrators only (FR-035, FR-042). Cite `data-model.md` `PoolAgentProperty.keep`.
- [ ] T069 [US8] Implement `doRemoveAgent` in `core/src/main/java/jenkins/agents/pools/AgentPool.java` to disconnect and remove a named pool agent, refusing agents of other pools. Write `AGENT_REMOVED`. Covers FR-034, FR-042, US8 pool clean-up. Depends on T010, T011.
- [ ] T070 [P] [US8] Implement the CLI `remove-pool-agent` command in `core/src/main/java/hudson/cli/RemovePoolAgentCommand.java`, calling the same method as T069 and failing for agents that are not in the named pool (FR-038, contracts/cli-and-api.md).
- [ ] T071 [US8] Implement pool deletion `doDelete` in `core/src/main/java/jenkins/agents/pools/AgentPools.java`, restricted to `Jenkins.ADMINISTER`: disconnect and remove all pool agents, revoke all tokens, stop calling the hook, and write `POOL_DELETED`. Enrollments that started before deletion are refused with 401. Covers FR-005, US8 AS3, edge case on deletion during enrollment. Depends on T069, T035.
- [ ] T072 [US8] Add the Agents tab remove and Keep controls in `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly` and the delete action in `core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly`. Depends on T061, T068, T071, T054.

**Checkpoint**: Pool clean-up runs automatically and on request, and pool deletion leaves no agents or live tokens.

---

## Phase 11: User Story 9 - Moving a machine between pools (Priority: P3)

**Goal**: A machine that enrolls with a token of another pool moves to that pool. The move is recorded in both pools' Activity.

**Independent Test**: Enroll `gpu-03` with a staging pool token, then with a production pool token. Confirm it belongs to the production pool and both pools' Activity show the move.

### Tests for User Story 9 ⚠️

- [ ] T073 [US9] Add move cases to `core/src/test/java/jenkins/agents/pools/EnrollmentServiceTest.java`: a move needs a valid token of the target pool, the agent takes the new pool's labels, and the old pool's ceiling count drops (US9 AS1, AS2). A name held by a non-pool node is still refused with 409. Depends on T046.

### Implementation for User Story 9

- [ ] T074 [US9] Implement the pool move in `core/src/main/java/jenkins/agents/pools/EnrollmentService.java`: when the resolved name is a pool agent of another pool, the enrollment must use a valid token of the target pool, then reassign `PoolAgentProperty.poolName` and `tokenId` and recalculate labels and executors. Covers FR-021, edge case on name collisions across pools. Depends on T047.
- [ ] T075 [US9] Record the move as a `POOL_MOVE` entry with `movedFrom` and `movedTo` in both pools' `ActivityLog` (`core/src/main/java/jenkins/agents/pools/ActivityLog.java` as used from `EnrollmentService.java`). Covers FR-021, data-model.md `ActivityEntry.movedFrom`, `ActivityEntry.movedTo`. Depends on T009, T074.

**Checkpoint**: Machines can move between pools with an audit trail on both sides.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T076 [P] Create the field help files `core/src/main/resources/jenkins/agents/pools/AgentPool/help-*.html` (en) for the pool form and token fields, and the help text for `Messages.properties` keys (plan.md Structure)
- [ ] T077 [P] Add `@since TODO` tags to new public API and `@Restricted(NoExternalUse.class)` to new internal classes in `core/src/main/java/jenkins/agents/pools/` (plan.md Constitution Check)
- [ ] T078 [P] Create `core/src/test/java/jenkins/agents/pools/ActivityLogTest.java` for the 5,000-entry cap, the 2 KB hook body bound, and masking of token values and secrets (FR-036, FR-037, NFR-004)
- [ ] T079 [P] Add a test in `core/src/test/java/jenkins/agents/pools/EnrollmentEndpointTest.java` that with the feature switch off the pool pages and `/agent-pools/*/enroll` are not offered, and existing pool agents remain ordinary nodes (FR-043, quickstart §10)
- [ ] T080 Run `mvn spotless:apply` on `core` and fix any remaining formatting (plan.md Constitution Check)
- [ ] T081 Run the non-pool authentication regression: `mvn -pl core test -Dtest='hudson.slaves.*Test,jenkins.agents.*Test'`, confirming non-pool agents still authenticate with `HMAC(SLAVE_SECRET, name)` (research R-2, risk 3)
- [ ] T082 Run `quickstart.md` validation (§1 to §11) and record the results against each expected outcome
- [ ] T083 Measure NFR-002 (p95 enrollment without a hook under 500 ms) using the manual timing in quickstart.md §7 and record the result
- [ ] T084 Prepare the security-review handoff using research.md Open Risks 1 to 4: hook destinations, source address behind a proxy, the core secret-path change, and the dashboard side-panel placement fallback (plan.md Complexity Tracking)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion, and BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - US1 (P1), US2 (P1) and US3 (P1) are the first priority group. US2 and US3 build on the enrollment path from US1.
  - US4 and US5 and US6 (P2) build on US1.
  - US7, US8 and US9 (P3) can run after their dependencies above.
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational. No dependency on other stories. MVP.
- **User Story 2 (P1)**: Starts after Foundational. Uses the enrollment path in US1 for its tests.
- **User Story 3 (P1)**: Starts after Foundational. Its permission gates apply to US1 and US2 actions.
- **User Story 4 (P2)**: Depends on US1 (update path of `EnrollmentService`).
- **User Story 5 (P2)**: Depends on US1 (the hook is called in `EnrollmentService`).
- **User Story 6 (P2)**: Depends on US1 and US5 (commit re-checks come after the hook).
- **User Story 7 (P3)**: Depends on Foundational and the pool page shell in US1.
- **User Story 8 (P3)**: Depends on US1, US2 (token revocation for deletion) and US7 (Agents tab).
- **User Story 9 (P3)**: Depends on US1 and US4 (update path).

### Within Each User Story

- Tests (if included) MUST be written and FAIL before implementation
- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- Setup: T002 runs alongside T001.
- Foundational: T008, T009 and T010 are different files and can run in parallel. T005, T006, T007, T011 and T012 share `AgentPool.java` or `AgentPools.java` and run in sequence.
- US1: T013 and T014 (tests), T015 to T018 (request, response, limiter, reserved labels), T021, T023, T024, T026, T027 and T029 each touch separate files.
- US2: T038 and T039 (CLI) run in parallel once T033 to T035 exist.
- US5: T050 (test) and T051 (client) run in parallel.
- US7: T061, T062 and T064 run in parallel.
- US8: T066, T067, T068 and T070 run in parallel.
- Polish: T076, T077, T078 and T079 run in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together (they fail until the implementation lands):
Task: "Create EnrollmentServiceTest create-path cases in core/src/test/java/jenkins/agents/pools/EnrollmentServiceTest.java"
Task: "Create EnrollmentEndpointTest cases in core/src/test/java/jenkins/agents/pools/EnrollmentEndpointTest.java"

# Launch the independent US1 building blocks together:
Task: "Implement EnrollmentRequest in core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java"
Task: "Implement EnrollmentResponse in core/src/main/java/jenkins/agents/pools/EnrollmentResponse.java"
Task: "Implement EnrollmentRateLimiter in core/src/main/java/jenkins/agents/pools/EnrollmentRateLimiter.java"
Task: "Implement ReservedLabels in core/src/main/java/jenkins/agents/pools/ReservedLabels.java"
Task: "Implement PoolAgentJnlpReceiver in core/src/main/java/jenkins/agents/pools/PoolAgentJnlpReceiver.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Start a machine from the bootstrap snippet, confirm it is online within 60 seconds and runs a `docker` job
5. Demo if ready

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. Add US1: test independently, MVP
3. Add US2 and US3: token lifecycle and team ownership (P1 complete)
4. Add US4, US5 and US6: rebuilt machines, admission hook, scale-out (P2 complete)
5. Add US7, US8 and US9: visibility, clean-up and moves (P3 complete)
6. Polish: quality gates, security-review handoff and quickstart validation

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup and Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (enrollment path, the critical path)
   - Developer B: User Story 2 and User Story 3 (tokens and permissions)
   - Developer C: User Story 5 (admission hook client, independent until integration)
3. Stories integrate in the order above

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence

### Decisions recorded at task generation

- **Tests included**: The spec has no explicit TDD request, but plan.md names the test classes and quickstart.md names the test commands that verify the spec's acceptance scenarios and NFRs. Test tasks follow the plan's file layout.
- **Extra file**: `BootstrapSnippets.java` (T029, T045) is not in plan.md's file list. It keeps the four snippet templates out of the Jelly views so that the token masking (FR-041) lives in one place.
- **Hook extension point**: T021 adds a protected `secretOf(String)` hook to `JnlpAgentReceiver` as planned in research R-2. It is the only change to core authentication.
- **Dashboard placement**: research R-10 did not verify the dashboard side-panel extension point, so T024 and T028 use the Manage Jenkins link and the Nodes-page link as the fallback. Tracked in T084.
- **Constrained fields**: every `data-model.md` field with a validation rule is cited as `Entity.field` in at least one implementing task (AgentPool: name, labels, executorsPerAgent, remoteRoot, agentCeiling, retentionMinutes, hookUrl, hookSecret, hookUnreachablePolicy, reservedLabels, maintainers, defaultTokenId; EnrollmentToken: sha256, prefix, expiresAt, revokedAt, maxUses, uses, isDefault, creator, createdAt, note; PoolAgentProperty: poolName, tokenId, tokenNote, enrolledAt, keep, facts, connectionSecret, reportedLabels; EnrollmentRequest: os, arch, javaVersion, executors, name, hostname, labels, facts; ActivityEntry: kind and all listed fields).
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to check tasks against. The repository conventions in plan.md (`@since`, `@Restricted`, Spotless, the security review) are covered in Polish.
- **Hooks**: `.specify/extensions.yml` does not exist, so no before-tasks or after-tasks hooks were run.

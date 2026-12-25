---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-enrollment/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan sets "automated tests for each behavior" as a gate and supplies a test map. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to
- `R1`–`R19` are sections of [research.md](research.md); `FR-…` and `SC-…` are in [spec.md](spec.md)
- "Rules: data-model.md …" followed by an entity and field cites the canonical definition of that field in [data-model.md](data-model.md); implement the rule as written there

## Path Conventions

| Short form | Full path |
|---|---|
| `VIEWS/` | `core/src/main/resources/jenkins/agents/pools/` |

## Rules for every task

- Java types are `@Restricted(NoExternalUse.class)`; only the MXBean attributes are public contract.
- Every state-changing web method is `@POST` and calls `PoolAccess` first. Every Jelly file starts with `<?jelly escape-by-default='true'?>` and has no inline script.
- User-visible text goes in `VIEWS/Messages.properties` or the view's `.properties` file (English only). API error codes are not localized.
- Lock order is pool lock(s) by name, then Queue lock. Listeners never take a pool lock. No lock is held during a hook call.
- Never log, or put in an exception message, a token value, hook secret or agent secret.

## Decisions made while generating tasks

- **Name and label policies come before the endpoint.** `LabelPolicy` is foundational and `AgentNamePolicy` is in US1, because the plan calls the endpoint unsafe without them. US1 refuses *every* existing node name; US5 then opens the two safe exceptions. The MVP is therefore safe to run without US4 and US5.
- **US1 includes a minimal Bootstrap tab** (controller URL, default token, `curl` example), since otherwise nobody could read the default token. US3 adds the snippets.
- **US4 scenario 3** (`cuda12` becomes `cuda13` on re-enrollment) needs a returning machine, so it is implemented and tested in US5.
- **Pipeline test**: the `test` module has no Pipeline job or `node` step dependency today. T022 adds them in test scope only; production dependencies do not change.

---

## Phase 1: Setup

**Purpose**: Establish a working baseline and the shared package resources

- [X] T001 Build core and war with test classes (`mvn -am -pl war,bom -Pquick-build -Dmaven.test.skip=false -DskipTests clean install`) and confirm that `test/src/test/java/jenkins/agents/WebSocketAgentsTest.java` passes before any change
- [X] T002 Create the package's message bundle in `core/src/main/resources/jenkins/agents/pools/Messages.properties` with display names for Agent Pools, its six tabs and the management link description, and confirm the generated `jenkins.agents.pools.Messages` class compiles

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pool model, storage, access rules, feature flag, and the pages to list and create pools

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T003 [P] Write parameterized tests for JSON limits, duplicate keys, exact string preservation (`"[a]"`, `"null"`) and output escaping, plus one test documenting how json-lib alters such strings (R12), in `core/src/test/java/jenkins/agents/pools/StrictJsonTest.java`
- [X] T004 [P] Write parameterized tests for label syntax, `*` patterns, case sensitivity, standard os/arch names and hostile input (operators, spaces, quotes, markup, line breaks) in `core/src/test/java/jenkins/agents/pools/LabelPolicyTest.java`
- [X] T005 [P] Write tests for token format, unique prefixes, hash-only storage, validity states, the 7-day bound on an edited file, claim and release of uses, and the valid-token limit in `core/src/test/java/jenkins/agents/pools/token/TokenStoreTest.java`
- [X] T006 [P] Write tests for append, compaction, coalescing of repeated refusals and forged-line resistance in `core/src/test/java/jenkins/agents/pools/ActivityLogTest.java`
- [X] T007 [P] Write functional tests for user/group separation, `anonymous`, each realm's `IdStrategy`, and read/maintain/administer answers in `test/src/test/java/jenkins/agents/pools/PoolAccessTest.java`
- [X] T008 [P] Write functional tests for creating and listing pools (name validation, case-insensitive uniqueness, non-admin refusal, access at both `/agent-pools/` and `/manage/agent-pools/`), persistence across restart with `JenkinsSessionExtension`, and membership after a node is deleted, renamed, copied, replaced or edited through `config.xml`, in `test/src/test/java/jenkins/agents/pools/AgentPoolRegistryTest.java`

### Implementation

- [X] T009 [P] Implement the startup-time flag `jenkins.agentpools.enabled`, the package-private marker interface and the `ExtensionFilter` that drops marked extensions (R18) in `core/src/main/java/jenkins/agents/pools/AgentPoolsFeature.java`
- [X] T010 [P] Implement the bounded RFC 8259 reader and single-line, fixed-key-order writer (R12) in `core/src/main/java/jenkins/agents/pools/StrictJson.java`
- [X] T011 [P] Implement label validation, permitted-pattern matching, os/arch recognition and a filter that returns accepted and ignored labels (R8) in `core/src/main/java/jenkins/agents/pools/LabelPolicy.java`. Rules: data-model.md "Platform labels" and the label rows of data-model.md "Request limits"
- [X] T012 [P] Implement the typed maintainer entry and its matching against an `Authentication` (R19) in `core/src/main/java/jenkins/agents/pools/PoolMaintainer.java`. Rules: data-model.md `PoolMaintainer.type`, data-model.md `PoolMaintainer.sid`
- [X] T013 Implement the membership record in `core/src/main/java/jenkins/agents/pools/PoolMember.java`, including computing node labels from pool, machine, hook and platform labels. Rules: data-model.md `PoolMember.nodeName`, data-model.md `PoolMember.tokenId`, data-model.md `PoolMember.keep`, data-model.md `PoolMember.machineLabels`, data-model.md `PoolMember.hookLabels`, data-model.md `PoolMember.platformLabels`, data-model.md `PoolMember.facts` (depends on T011)
- [X] T014 [P] Implement the activity record with its restricted-field split in `core/src/main/java/jenkins/agents/pools/ActivityEntry.java`. Rules: data-model.md `ActivityEntry.type`, data-model.md `ActivityEntry.reason`, data-model.md `ActivityEntry.sourceIp`, data-model.md `ActivityEntry.hook` including its `bodyStart`, data-model.md `ActivityEntry.changedFields`
- [X] T015 Implement append, atomic compaction to 5,000 entries, paged reading and the coalescing rules for invalid tokens and repeated refusals (R13, FR-042, FR-058) in `core/src/main/java/jenkins/agents/pools/ActivityLog.java` (depends on T010, T014)
- [X] T016 [P] Implement token generation, SHA-256 hashing, constant-time comparison and state calculation (R10) in `core/src/main/java/jenkins/agents/pools/token/EnrollmentToken.java`. Rules: data-model.md `EnrollmentToken.id`, data-model.md `EnrollmentToken.prefix`, data-model.md `EnrollmentToken.hash`, data-model.md `EnrollmentToken.value`, data-model.md `EnrollmentToken.note`, data-model.md `EnrollmentToken.createdAt`, data-model.md `EnrollmentToken.expiresAt`, data-model.md `EnrollmentToken.maxUses`, data-model.md `EnrollmentToken.uses`
- [X] T017 Implement storage in `tokens.xml`, creation with collision-free prefixes, the first default token, authentication, and durable claim/release of a use in `core/src/main/java/jenkins/agents/pools/token/TokenStore.java` (depends on T016). Rules: data-model.md `EnrollmentToken.isDefault`, data-model.md `EnrollmentToken.createdBy`, and the token limit in data-model.md "EnrollmentToken"
- [X] T018 Implement the pool: persisted fields with one validation method per field, pool lock, member map, `config.xml` storage, `getTarget()` requiring Overall/Read, and online/ceiling counts in `core/src/main/java/jenkins/agents/pools/AgentPool.java` (depends on T011–T017). Rules: data-model.md `AgentPool.name`, data-model.md `AgentPool.ceiling`, data-model.md `AgentPool.maintainers`, data-model.md `AgentPool.permittedLabels`, data-model.md `AgentPool.permittedNames`, data-model.md `AgentPool.description`, data-model.md `AgentPool.labels`, data-model.md `AgentPool.executors`, data-model.md `AgentPool.remoteFS`, data-model.md `AgentPool.retentionMinutes`, data-model.md `AgentPool.state`
- [X] T019 Implement loading and saving pools under `$JENKINS_HOME/agent-pools/`, case-insensitive pool and member lookup, and global name reservations in `core/src/main/java/jenkins/agents/pools/AgentPoolRegistry.java`; and node deleted/renamed/replaced handling, which only updates concurrent maps and queues disk work, in `core/src/main/java/jenkins/agents/pools/AgentPoolNodeListener.java`. Neither carries the feature-flag marker (depends on T018)
- [X] T020 Implement `PoolAccess` (read, maintain, administer, plus throwing variants) in `core/src/main/java/jenkins/agents/pools/PoolAccess.java`, and the `PeriodicWork` skeleton that runs each minute and once at startup and drops members with no node, but never before Jenkins has finished loading nodes, in `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java` (depends on T009, T019)
- [X] T021 Implement the list, `getDynamic` and admin-only `doCreatePool` in `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java`, the management link in `core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java` (R3), and views `VIEWS/AgentPoolSet/{index,new}.jelly` and a basic `VIEWS/AgentPool/index.jelly` with a tab bar that omits tabs the user may not open. The create form covers the fields listed in T018 except the system-set `state`; list and Overview show labels and online/ceiling (depends on T020)

**Checkpoint**: An administrator can create a pool and see it after a restart; T003–T008 pass

---

## Phase 3: User Story 1 - A machine enrolls itself and runs builds (Priority: P1) 🎯 MVP

**Goal**: A machine with a token enrolls over HTTP, connects as an inbound agent and runs matching builds.

**Independent Test**: Quickstart section 1 with the pool's default token, then the refusals in section 2 that do not involve re-enrollment.

### Tests for User Story 1

- [X] T022 [P] [US1] Write a functional test that enrolls, connects with `InboundAgentExtension`, runs a Freestyle and a Pipeline build by label, and shows an unlabelled job never runs there, in `test/src/test/java/jenkins/agents/pools/EnrollmentBuildTest.java`. Add the Pipeline job and `node` step plugins to `test/pom.xml` in test scope only; if they cannot be resolved alongside the current core, use a labelled `Queue.Task` instead and record in the test's Javadoc that Pipeline is checked through quickstart section 1
- [X] T023 [P] [US1] Write contract tests for every status, code, header, key order, check order and request limit in contracts/enrollment-api.md, including byte-identical 401 answers and a configured root URL that differs from the request's `Host`, in `test/src/test/java/jenkins/agents/pools/EnrollmentApiTest.java`
- [X] T024 [P] [US1] Write tests that only the exact `POST` path skips login and crumb (trailing, doubled and encoded slashes, `..`, `;` parameters, other methods, non-empty context path) in `test/src/test/java/jenkins/agents/pools/EnrollmentFilterTest.java`
- [X] T025 [P] [US1] Write tests for one single-use token × 50 simultaneous requests, a small ceiling under concurrent requests, the same name requested concurrently, and release of name, use and slot after every kind of failure, in `test/src/test/java/jenkins/agents/pools/EnrollmentConcurrencyTest.java`
- [X] T026 [P] [US1] Write parameterized tests for normalisation, fallthrough and reserved names in `core/src/test/java/jenkins/agents/pools/AgentNamePolicyTest.java`, and functional tests for each FR-030 conflict source and each kind of existing node, including case variants, in `test/src/test/java/jenkins/agents/pools/AgentNameConflictTest.java`

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement the cached index of label atoms used by jobs, invalidated by `SaveableListener` and `ItemListener` and rebuilt on next use as SYSTEM (R7), in `core/src/main/java/jenkins/agents/pools/JobLabelIndex.java`
- [X] T028 [US1] Implement name resolution, reserved names, permitted names and all conflict checks including queued items (R7, FR-029, FR-030) in `core/src/main/java/jenkins/agents/pools/AgentNamePolicy.java` (depends on T027). Rules: data-model.md `AgentPool.permittedNames`
- [X] T029 [P] [US1] Implement error codes, statuses and `Retry-After` in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentException.java`, and typed parsing of the body in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentRequest.java`. Rules: data-model.md "Request limits"
- [X] T030 [US1] Implement the bounded enroll executor (R4) and the claim → approval step → commit → release state machine in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java` (depends on T028, T029). Rules: data-model.md "Enrollment claim". The approval step is a package-private interface that approves at once; US6 supplies the hook and tests can block in it
- [X] T031 [US1] Implement commit for new agents in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java`: under the pool lock recheck pool, token, name, ceiling and labels; write the member, then `Nodes.addNodeIfAbsent` with a `DumbSlave` using `JNLPLauncher` and `Mode.EXCLUSIVE`; delete the member if that fails; default work directory by reported OS. Any existing node or member of that name is `name_unavailable` for now. Record `ENROLLED` or `REFUSED` with source IP and ignored labels (depends on T030)
- [X] T032 [US1] Implement the shared raw-URI matcher, `HttpServletFilter` and `CrumbExclusion` in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentFilter.java`: authenticate before anything else with equal work for unknown pools, `startAsync` with a 30 s timeout that shares the claim's atomic state, read at most 64 KB, answer 503 `overloaded` where async is unsupported, and use only `JenkinsLocationConfiguration` for the URL (R2, R4, R14) (depends on T031)
- [X] T033 [US1] Add the minimal Bootstrap tab in `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly` with controller URL, default token and expiry for maintainers and administrators, placeholder for others, a `curl` example that passes the token on standard input, a missing-root-URL message and `Cache-Control: no-store`; back it with getters in `core/src/main/java/jenkins/agents/pools/AgentPool.java` that apply `PoolAccess`

**Checkpoint**: MVP. Machines enroll and build; no existing node can be affected by an enrollment

---

## Phase 4: User Story 2 - A team runs its own pool without Administer (Priority: P1)

**Goal**: Maintainers manage tokens, settings and agents of their own pool and nothing else.

**Independent Test**: Quickstart section 3 as `mia` and `dev`.

### Tests for User Story 2

- [X] T034 [P] [US2] Write the table-driven FR-050 matrix (anonymous, reader, maintainer, administrator, and maintainer of another pool × each page, action and field over UI and API), with a structure that T094 can extend with CLI rows, in `test/src/test/java/jenkins/agents/pools/PoolPermissionMatrixTest.java`
- [X] T035 [P] [US2] Write tests for create, show-once, revoke, default replacement, crumb and GET refusal, and direct requests to the `tokenCreated` view in `test/src/test/java/jenkins/agents/pools/PoolTokensTest.java`
- [X] T036 [P] [US2] Write tests for settings: a maintainer's submission containing any changed administrator field is refused whole and names the field, an unpermitted label is refused by name, and changes apply without restart, in `test/src/test/java/jenkins/agents/pools/PoolSettingsTest.java`
- [X] T037 [P] [US2] Write latch-controlled tests that revoke or expire the token, delete the pool, or lower the ceiling while an enrollment waits in the approval step and leave no agent, plus deletion resumed after restart, in `test/src/test/java/jenkins/agents/pools/EnrollmentRaceTest.java`

### Implementation for User Story 2

- [X] T038 [US2] Add revocation and atomic replacement of the default token in `core/src/main/java/jenkins/agents/pools/token/TokenStore.java`. Rules: data-model.md `EnrollmentToken.revokedAt`, data-model.md `EnrollmentToken.revokedBy`, data-model.md `EnrollmentToken.isDefault`, data-model.md `EnrollmentToken.value`
- [X] T039 [US2] Add `doCreateToken` and `doRevokeToken` with Activity entries in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, and views `VIEWS/AgentPool/{tokens,tokenCreated}.jelly`; the value is rendered once in the `no-store` POST response, never in a URL, and `tokenCreated` shows nothing when opened directly (depends on T038)
- [X] T040 [US2] Add `doConfigSubmit` with all-or-nothing validation and a `SETTINGS_CHANGED` entry in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, and `core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly` with administrator fields read-only for maintainers. Editable fields and rules: data-model.md `AgentPool.ceiling`, data-model.md `AgentPool.maintainers`, data-model.md `AgentPool.permittedLabels`, data-model.md `AgentPool.permittedNames`, data-model.md `AgentPool.description`, data-model.md `AgentPool.labels`, data-model.md `AgentPool.executors`, data-model.md `AgentPool.remoteFS`, data-model.md `AgentPool.retentionMinutes` (depends on T039)
- [X] T041 [US2] Add `doDisconnectAgent` and `doRemoveAgent`, both refusing agents outside the pool, in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, and `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly` with name, status, labels, executors, enrollment time, token note and image. State on the token and agent removal forms that a removed machine's secret still works for a later agent of that name (depends on T040)
- [X] T042 [US2] Add `doDoDelete` (served at `<pool>/doDelete`) and `core/src/main/resources/jenkins/agents/pools/AgentPool/delete.jelly` with agent and running-build counts, and resume interrupted deletions in `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java`. Rules: data-model.md `AgentPool.state` (depends on T041)
- [X] T043 [US2] Export pool basics, maintainer-only settings and `tokens[]` per contracts/rest-api.md from `core/src/main/java/jenkins/agents/pools/AgentPool.java` and `core/src/main/java/jenkins/agents/pools/token/EnrollmentToken.java`: check access in each getter, omit rather than blank what is hidden, set `no-store`, and choose Stapler visibility so nested parts appear at `depth=1` (depends on T042)

**Checkpoint**: A user with only Overall/Read can run one pool completely and touch no other

---

## Phase 5: User Story 3 - Bootstrap a fleet from a copied snippet (Priority: P1)

**Goal**: Four ready-to-paste snippets that enroll, connect and survive reboots.

**Independent Test**: Quickstart section 4 on a clean host per snippet.

### Tests for User Story 3

- [X] T044 [P] [US3] Write tests for context-specific quoting with hostile controller URLs, placeholder substitution, YAML validity and unresolved template markers in `core/src/test/java/jenkins/agents/pools/bootstrap/BootstrapSnippetsTest.java`
- [X] T045 [P] [US3] Write Linux tests that run the rendered agent loop against a real controller: enroll, restart without a new use, enroll again after removal, keep details on network error or 5xx, reject malformed response values, stop on *Stop* codes, honor `Retry-After`, set `0600` files, and expose no secret in process arguments or environment, in `test/src/test/java/jenkins/agents/pools/BootstrapScriptTest.java`. Add the equivalent PowerShell checks, enabled only on Windows
- [X] T046 [P] [US3] Write tests for token visibility by role in page and API, the HTTP warning, and rotation (one day before expiry, overdue at startup, old token still valid, inherited creator) in `test/src/test/java/jenkins/agents/pools/BootstrapTabTest.java`
- [X] T047 [P] [US3] Add regression tests pinning the "no such agent" 400 and wrong-secret 403 answers the snippets rely on in `test/src/test/java/jenkins/agents/WebSocketAgentsTest.java`, and tests that `/jnlpJars/winsw.exe` is served and other names are still refused in `test/src/test/java/hudson/model/SlaveTest.java`

### Implementation for User Story 3

- [X] T048 [P] [US3] Serve the bundled `/windows-service/jenkins.exe` as `winsw.exe` by adding only that name to `ALLOWED_JNLPJARS_FILES` and `JnlpJar.getURL()`, with a matching content type, in `core/src/main/java/hudson/model/Slave.java`
- [X] T049 [P] [US3] Implement the shared POSIX agent loop per contracts/bootstrap-snippets.md in `core/src/main/resources/jenkins/agents/pools/bootstrap/agent-loop.sh`; check how the bundled Remoting exits with `-noReconnect` (R15) and adapt the loop if it does not return control
- [X] T050 [US3] Write the Linux templates `VIEWS/bootstrap/{cloud-init.yaml,systemd.sh,daemonset.yaml}`, each embedding the shared loop. The DaemonSet file holds the Secret, ConfigMap and DaemonSet with a `hostPath` private to the pool (depends on T049)
- [X] T051 [P] [US3] Write the PowerShell 5.1 template with WinSW service, virtual service account and ACLs, following the same loop rules, in `core/src/main/resources/jenkins/agents/pools/bootstrap/windows.ps1`
- [X] T052 [US3] Implement snippet rendering, quoting per context and root-URL validation in `core/src/main/java/jenkins/agents/pools/bootstrap/BootstrapSnippets.java` (depends on T050, T051)
- [X] T053 [US3] Replace the `curl` example with the four snippets, prerequisites, `l:copyButton`, HTTP warning and expiry note in `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly`, and export `bootstrap` per contracts/rest-api.md from `core/src/main/java/jenkins/agents/pools/AgentPool.java` (depends on T052)
- [X] T054 [US3] Implement default-token rotation in `core/src/main/java/jenkins/agents/pools/token/TokenStore.java`, plus erasure of expired values and purge of old metadata, and call them from `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java`. Rules: data-model.md `EnrollmentToken.rotated`, data-model.md `EnrollmentToken.createdBy`, data-model.md `EnrollmentToken.value`, and the rotation and purge rules in data-model.md "EnrollmentToken"

**Checkpoint**: All P1 stories work; a design partner can adopt the feature

---

## Phase 6: User Story 4 - Image capabilities become labels, safely (Priority: P2)

**Goal**: Permitted machine labels reach jobs without Jenkins changes, and the administrator's limits apply live.

**Independent Test**: Permit `cuda*`, enroll reporting `cuda12` and `release-signing`, check labels and which jobs run; then narrow the permitted labels.

### Tests for User Story 4

- [X] T055 [P] [US4] Write functional tests for US4 scenarios 1, 2 and 4, unknown `os`/`arch` values, and pool or permitted-label changes applied to existing agents without disconnecting them, in `test/src/test/java/jenkins/agents/pools/PoolLabelsTest.java`
- [X] T056 [P] [US4] Add latch-controlled cases that narrow permitted labels while an enrollment waits, so the resulting agent never carries the removed label, in `test/src/test/java/jenkins/agents/pools/EnrollmentRaceTest.java`

### Implementation for User Story 4

- [X] T057 [US4] When pool or permitted labels change, trim the pool's labels, recompute every member's node labels under the pool lock and save in place in `core/src/main/java/jenkins/agents/pools/AgentPool.java`; labels an administrator adds become permitted, and removal wins within one save (R8, FR-035, FR-037). Rules: data-model.md `AgentPool.permittedLabels`, data-model.md `AgentPool.labels`, data-model.md `PoolMember.machineLabels`
- [X] T058 [US4] Explain permitted labels, patterns and why *permitted agent names* is recommended in `VIEWS/AgentPool/help-permittedLabels.html` and `VIEWS/AgentPool/help-permittedNames.html`, and show a notice in `core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly` when permitted agent names is empty

**Checkpoint**: Label limits hold at enrollment and whenever settings change

---

## Phase 7: User Story 5 - Rebuilt machines rejoin as the same agent (Priority: P2)

**Goal**: Disconnected agents of the same pool return with their history; permitted moves work; takeover is impossible.

**Independent Test**: Enroll, disconnect and re-enroll `build-17`; then try a manual node's name and another pool's agent.

### Tests for User Story 5

- [X] T059 [P] [US5] Write tests for return with history kept, refreshed labels (`cuda12` to `cuda13`), executors and facts, success at the ceiling, one use counted, existing spelling and *Keep* preserved, and other node properties and the temporary-offline cause carried over, in `test/src/test/java/jenkins/agents/pools/ReturningAgentTest.java`
- [X] T060 [P] [US5] Write takeover tests (manual node online and offline, connected agent, connected but temporarily offline, other pool, case variants, copied node, edited `config.xml`, node being removed), each proving the node is unchanged and no secret is returned, in `test/src/test/java/jenkins/agents/pools/AgentTakeoverTest.java`
- [X] T061 [P] [US5] Write tests for permitted and forbidden moves, the target's ceiling and settings, *Keep* cleared, Activity in both pools, two opposite moves at once without deadlock, and permission withdrawn mid-enrollment, in `test/src/test/java/jenkins/agents/pools/AgentMoveTest.java`

### Implementation for User Story 5

- [X] T062 [US5] Add the same-pool return path in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java`: claim without a slot, recheck that the node is still a disconnected member at commit, build the refreshed `DumbSlave` and call `Nodes.replaceNode` (R6), restoring the member record if that fails; record `RETURNED`. Rules: data-model.md `PoolMember.nodeName`, data-model.md `PoolMember.keep`, and the lifecycle table in data-model.md "PoolMember"
- [X] T063 [US5] Add validation and editing of permitted move targets in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, `VIEWS/AgentPoolSet/new.jelly` and `VIEWS/AgentPool/settings.jelly`, and export it. Rules: data-model.md `AgentPool.permittedMoveTargets`
- [X] T064 [US5] Add the move path in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java`: lock both pools in name order, recheck the source's permission, claim a target slot, transfer the membership and record `MOVED_IN` and `MOVED_OUT` (depends on T062, T063)

**Checkpoint**: Rolling fleets create no duplicates, and all takeover tests pass

---

## Phase 8: User Story 6 - An inventory service approves machines (Priority: P2)

**Goal**: An optional hook on a permitted destination can refuse machines or add labels.

**Independent Test**: Quickstart section 5 with a stub on a non-loopback address.

### Tests for User Story 6

- [X] T065 [P] [US6] Write parameterized tests for every blocked range in R11, embedded IPv4 forms, private ranges allowed, and origin parsing and matching (default ports, case, user info, odd hosts) in `core/src/test/java/jenkins/agents/pools/hook/AddressPolicyTest.java` and `core/src/test/java/jenkins/agents/pools/hook/HookDestinationTest.java`
- [X] T066 [P] [US6] Write client tests with an injected `AddressPolicy` and resolver: timeout, slow drip, redirect types and count, HTTPS downgrade, DNS answers that change, TLS host-name mismatch, oversized headers and body, chunked bodies, and the secret withheld from other origins, in `core/src/test/java/jenkins/agents/pools/hook/HookClientTest.java`
- [X] T067 [P] [US6] Write functional tests for allow, refuse, added labels, both unreachable settings, proxy use, fields a machine tries to spoof, secret redaction, visibility of hook details, *Test hook*, and revocation during a slow call, in `test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java`

### Implementation for User Story 6

- [X] T068 [P] [US6] Implement blocked-address rules, injectable for tests with no system property to relax them, in `core/src/main/java/jenkins/agents/pools/hook/AddressPolicy.java`
- [X] T069 [P] [US6] Implement origin parsing, normalisation and matching in `core/src/main/java/jenkins/agents/pools/hook/HookDestination.java`. Rules: data-model.md `AgentPool.permittedHookDestinations`
- [X] T070 [US6] Implement the small HTTP/1.1 exchange that connects only to a checked address, with SNI, host-name verification, bounded reading and a deadline that closes the socket (R11), in `core/src/main/java/jenkins/agents/pools/hook/PinnedHttpExchange.java` (depends on T068)
- [X] T071 [US6] Implement direct and proxied calls, checked redirects, the single 10-second deadline and strict answer parsing in `core/src/main/java/jenkins/agents/pools/hook/HookClient.java` (depends on T069, T070). Rules: the hook rows of data-model.md "Request limits"
- [X] T072 [US6] Implement the hook executor with global and per-pool limits (R4), the request body per contracts/admission-hook.md and the mapping of answers to outcomes in `core/src/main/java/jenkins/agents/pools/hook/AdmissionHook.java` (depends on T071). Rules: data-model.md `AgentPool.hookUnreachable`
- [X] T073 [US6] Use the hook as the approval step in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java`, holding no lock and no enroll thread while waiting; filter and store its labels, and record `HOOK_CALLED`. Rules: data-model.md `PoolMember.hookLabels`, data-model.md `ActivityEntry.hook`, data-model.md `ActivityEntry.reason` (depends on T072)
- [X] T074 [US6] Add the hook fields to `core/src/main/java/jenkins/agents/pools/AgentPool.java`, `VIEWS/AgentPoolSet/new.jelly` and `VIEWS/AgentPool/settings.jelly`: write-only secret with keep and clear options, secret required again when the origin changes, and exported `hookSecretSet` only. Rules: data-model.md `AgentPool.hookUrl`, data-model.md `AgentPool.hookSecret`, data-model.md `AgentPool.hookUnreachable`, data-model.md `AgentPool.permittedHookDestinations` (depends on T069)
- [X] T075 [US6] Add `doTestHook` (saved settings, hook executor, one at a time per pool) in `core/src/main/java/jenkins/agents/pools/AgentPool.java` and `core/src/main/resources/jenkins/agents/pools/AgentPool/hookResult.jelly`, plain text and empty when opened directly (depends on T072, T074)

**Checkpoint**: Regulated pools can require approval, and Jenkins contacts only permitted destinations

---

## Phase 9: User Story 7 - A nightly scale-out of 300 machines (Priority: P2)

**Goal**: Prove and, if needed, tune the throughput and isolation targets.

**Independent Test**: Run `AgentPoolLoadTest` on 8 vCPU hardware.

- [X] T076 [US7] Write the load test in `test/src/test/java/jenkins/agents/pools/AgentPoolLoadTest.java`: ceiling 300 with 300 and with 350 requests, with and without some 10-second hook answers, p95 at normal load, and page latency meanwhile. Tag it and enable it only with `-DagentPools.loadTest=true`, so normal builds skip it
- [X] T077 [P] [US7] Write ordinary-build tests with small limits showing that full executors answer 503 `overloaded` with `Retry-After` and release claims, that one pool's slow hooks do not block another pool, and that a timed-out request leaves no agent, in `test/src/test/java/jenkins/agents/pools/EnrollmentCapacityTest.java`
- [ ] T078 [US7] Run T076 on 8 vCPU hardware and record hardware, times and p95 in the Javadoc of `test/src/test/java/jenkins/agents/pools/AgentPoolLoadTest.java`. If FR-063 is missed, first move `Node.save` out of the pool lock in `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java` (R5), then rerun T025, T037 and T076. If such hardware is not available, leave this task open and say so. **Open**: no such hardware was available; provisional figures from a shared machine are in the Javadoc

**Checkpoint**: FR-063 and FR-064 are measured, not assumed

---

## Phase 10: User Story 8 - Developers find the right labels (Priority: P3)

**Goal**: Overall/Read users find pools and see labels, availability and utilization.

**Independent Test**: As `dev`, go from the dashboard to a pool and read its labels, counts and utilization.

### Tests for User Story 8

- [X] T079 [P] [US8] Write tests for bucket rollover, partial data, zero online executors and reload in `core/src/test/java/jenkins/agents/pools/PoolUtilizationTest.java`
- [X] T080 [P] [US8] Write tests for the links on the Nodes page and dashboard, Overview content, and a last build the viewer cannot see being hidden in page and API, in `test/src/test/java/jenkins/agents/pools/PoolDiscoveryTest.java`

### Implementation for User Story 8

- [X] T081 [US8] Implement the 288-bucket utilization store (R17) in `core/src/main/java/jenkins/agents/pools/PoolUtilization.java` and sample it from `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java`
- [X] T082 [US8] Show 24-hour utilization, or how much data exists, in `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly` and export `utilization24h` from `core/src/main/java/jenkins/agents/pools/AgentPool.java` (depends on T081)
- [X] T083 [US8] Add the permission-filtered last build column to `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly`, using a getter in `core/src/main/java/jenkins/agents/pools/AgentPool.java` that the API reuses
- [X] T084 [P] [US8] Add an Agent Pools link, absent when the feature is disabled, to `core/src/main/resources/hudson/model/ComputerSet/index.jelly`

**Checkpoint**: Developers can choose labels without asking the pool's owners

---

## Phase 11: User Story 9 - Agents are cleaned up and every join is traceable (Priority: P3)

**Goal**: Vanished machines are removed, and each join can be traced to a token and person.

**Independent Test**: Quickstart section 6, steps 1 and 2, then inspect Agents and Activity.

### Tests for User Story 9

- [X] T085 [P] [US9] Write tests for removal after retention, *Keep*, connected but temporarily offline agents, an agent reconnecting at the deadline, and the full wait after a restart with `JenkinsSessionExtension`, in `test/src/test/java/jenkins/agents/pools/PoolRetentionTest.java`
- [X] T086 [P] [US9] Write tests for removal by latest token only, Activity paging, markup shown as text, restricted fields by role, and invalid-token floods leaving earlier entries intact, in `test/src/test/java/jenkins/agents/pools/PoolActivityTest.java`
- [X] T087 [P] [US9] Write tests for each attribute in contracts/metrics.md and for bean removal with the pool in `test/src/test/java/jenkins/agents/pools/AgentPoolMetricsTest.java`

### Implementation for User Story 9

- [X] T088 [US9] Implement retention with in-memory disconnection times from a `ComputerListener` (R9) in `core/src/main/java/jenkins/agents/pools/AgentPoolMaintenance.java`, rechecking channel, membership and *Keep* under the pool lock just before removal. Rules: data-model.md `AgentPool.retentionMinutes`, data-model.md `PoolMember.keep`, data-model.md `PoolMember.enrolledAt`
- [X] T089 [US9] Add `doKeepAgent` and `doRemoveAgentsByToken` in `core/src/main/java/jenkins/agents/pools/AgentPool.java`, with controls in `VIEWS/AgentPool/{agents,tokens}.jelly`. Rules: data-model.md `PoolMember.keep`, data-model.md `PoolMember.tokenId`
- [X] T090 [US9] Add the Activity tab, newest first and 100 per page, in `core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly`, with restricted fields filtered in `core/src/main/java/jenkins/agents/pools/ActivityEntry.java`. Rules: data-model.md `ActivityEntry.sourceIp`, data-model.md `ActivityEntry.hook`
- [X] T091 [US9] Implement the MXBeans in `core/src/main/java/jenkins/agents/pools/AgentPoolMXBean.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolMetrics.java`, fed by `EnrollmentService`, `AdmissionHook` and `EnrollmentFilter`, with first-build timing from an `ExecutorListener` (R16). Rules: data-model.md `PoolMember.firstBuildRecorded`

**Checkpoint**: Pools clean up after themselves and are auditable

---

## Phase 12: User Story 10 - Automate pools from CLI and API (Priority: P3)

**Goal**: Everything scripts need, with the same rules as the UI.

**Independent Test**: Run each command and read the API in each role; compare with the UI.

### Tests for User Story 10

- [X] T092 [P] [US10] Write one test class per command, covering output streams and every exit code in contracts/cli.md, in `test/src/test/java/hudson/cli/{ListAgentPools,CreateEnrollmentToken,RevokeEnrollmentToken,RemovePoolAgent}CommandTest.java`
- [X] T093 [P] [US10] Write tests for `depth`, `tree` and `xpath` in JSON and XML in each role against contracts/rest-api.md, including attempts to reach hidden properties through `tree`, in `test/src/test/java/jenkins/agents/pools/AgentPoolApiTest.java`
- [X] T094 [US10] Add CLI rows to `test/src/test/java/jenkins/agents/pools/PoolPermissionMatrixTest.java` (depends on T034)

### Implementation for User Story 10

- [X] T095 [US10] Add the four `ShortDescription` entries to `core/src/main/resources/hudson/cli/Messages.properties`; the commands below carry the feature marker and reuse the operations behind the web methods
- [X] T096 [P] [US10] Implement `list-agent-pools` in `core/src/main/java/hudson/cli/ListAgentPoolsCommand.java`
- [X] T097 [P] [US10] Implement `create-enrollment-token` in `core/src/main/java/hudson/cli/CreateEnrollmentTokenCommand.java`. Rules: data-model.md `EnrollmentToken.maxUses`, data-model.md `EnrollmentToken.expiresAt`, data-model.md `EnrollmentToken.note`
- [X] T098 [P] [US10] Implement `revoke-enrollment-token` in `core/src/main/java/hudson/cli/RevokeEnrollmentTokenCommand.java`. Rules: data-model.md `EnrollmentToken.prefix`
- [X] T099 [P] [US10] Implement `remove-pool-agent` in `core/src/main/java/hudson/cli/RemovePoolAgentCommand.java`
- [X] T100 [US10] Export `agents[]` and `activity[]` from `core/src/main/java/jenkins/agents/pools/AgentPool.java` and the pool list from `core/src/main/java/jenkins/agents/pools/AgentPoolSet.java` using the getters the views use, and describe the API in `VIEWS/AgentPoolSet/_api.jelly`

**Checkpoint**: All user stories are functional

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T101 [P] Write a test that with `jenkins.agentpools.enabled=false` pages, links, commands, API, endpoint, crumb exemption and MXBeans are absent, existing agents still build, and membership is accurate after re-enabling, in `test/src/test/java/jenkins/agents/pools/AgentPoolsDisabledTest.java`
- [X] T102 [P] Write a test that runs enrollment, hook, rotation, refusal and removal, then scans logs, Activity, API output, `config.xml` files and captured hook requests for every known token and secret, in `test/src/test/java/jenkins/agents/pools/SecretLeakTest.java`
- [X] T103 [P] Write the FR-062 documentation in `docs/agent-pools.adoc`: administrator and maintainer use, permitted labels and names and why they matter, hook setup, fetching the current token for old templates, metrics, limits set by system properties, Swarm migration, and the accepted risk that a removed agent's secret still works for that name
- [X] T104 [P] Add the remaining field help as `VIEWS/AgentPool/help-*.html`, and check keyboard use, labels and table headings on every page
- [X] T105 Run `mvn spotless:apply`, then `mvn spotless:check` and `mvn -pl core -DskipTests verify`, and fix every Checkstyle and SpotBugs finding under `core/src/main/java/jenkins/agents/pools/`
- [X] T106 Run the unit and functional suites from `specs/001-agent-pools-enrollment/quickstart.md`, together with `test/src/test/java/hudson/cli/HelpCommandTest.java`, `test/src/test/java/hudson/slaves/JNLPLauncherTest.java` and `test/src/test/java/hudson/model/SlaveTest.java`
- [X] T107 Walk through sections 1–6 of `specs/001-agent-pools-enrollment/quickstart.md` on a running controller, and report any step that could not be run, such as the Windows or Kubernetes snippet
- [X] T108 Review the enrollment filter, takeover rules, hook client and accepted secret risk against SC-005 and SC-006, and add the points needing a human decision (mandatory permitted names, secret reuse) under "Risks and follow-ups" in `specs/001-agent-pools-enrollment/plan.md`

---

## Dependencies & Execution Order

### Phase order

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3
                            │       ├→ US4
                            │       ├→ US5
                            │       ├→ US6 → US7
                            │       ├→ US8
                            │       ├→ US9
                            │       └→ US10
All chosen stories → Polish
```

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | Agent actions and race tests need enrolled agents. Token and settings work (T038–T040) needs only Foundational |
| US3 | US1, T043 | Snippets call the endpoint; `bootstrap` extends the exported API |
| US4 | US1, T040 | Live changes come through Settings |
| US5 | US1, T040 | Extends the commit path; move targets are edited in Settings |
| US6 | US1, T040 | Fills the approval step; hook fields are edited in Settings |
| US7 | US6 | Slow-hook cases need the hook |
| US8 | US1, T041, T043 | Extends the Agents tab and exported API |
| US9 | US1, T041; T091 also needs T073 | Extends the Agents tab; metrics include hook calls |
| US10 | US2; T100 also needs T083 and T090 | Commands reuse US2 operations; exports reuse the views' getters |

US7 can be measured without a hook as soon as US1 is done.

### Within a story

Tests first, then types, services, web methods, views. `AgentPool.java`, `EnrollmentService.java`, `AgentPoolMaintenance.java` and `settings.jelly` are shared by several stories: tasks touching the same one must run one after another, even across stories. T056 and T037 share a file, as do T094 and T034. T095 comes before T096–T099.

---

## Parallel Examples

| Story | Can run together |
|---|---|
| Foundational | T003–T008 (tests); T009–T012, T014 and T016 (types) |
| US1 | T022–T026; then T027 with T029 |
| US2 | T034–T037 |
| US3 | T044–T047; then T048, T049 and T051 |
| US4 | T055 with T056 |
| US5 | T059–T061 |
| US6 | T065–T067; then T068 with T069; T074 alongside T070–T072 |
| US7 | T076 with T077 |
| US8 | T079 with T080; T084 alongside T081 |
| US9 | T085–T087 |
| US10 | T092 with T093; after T095, T096–T099 |
| Polish | T101–T104 |

```bash
# User Story 1: start all tests together
Task: "T022 EnrollmentBuildTest"
Task: "T023 EnrollmentApiTest"
Task: "T024 EnrollmentFilterTest"
Task: "T025 EnrollmentConcurrencyTest"
Task: "T026 AgentNamePolicyTest and AgentNameConflictTest"

# Then the two independent building blocks
Task: "T027 JobLabelIndex"
Task: "T029 EnrollmentException and EnrollmentRequest"
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and US1 (T001–T033).
2. **Stop and validate** with quickstart section 1.
3. The MVP suits an internal trial run by administrators. It lacks token revocation, pool deletion, default-token rotation (so the default token dies after 7 days) and retention, so do not release it.

### Incremental delivery

1. **Design-partner build**: add US2 and US3. All P1 stories are complete.
2. **Fleet build**: add US4 and US5, then US6 and US7. US5 should follow closely, because until then a machine rebuilt from a clean disk is refused under its old name.
3. **Operations build**: add US8, US9 and US10. Retention (T088) is the most urgent of these, as vanished machines otherwise keep pool slots.
4. **Release**: Polish, including the disabled-feature and secret-scan tests.

### Notes

- Commit after each task or logical group, and stop at any checkpoint to validate.
- If a task finds that a design document is wrong, correct the document in the same change.

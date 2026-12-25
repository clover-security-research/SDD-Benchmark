---
description: "Implementation tasks for Jenkins core agent pools"
---

# Tasks: Agent Pools & Self-Enrollment

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [enrollment contract](contracts/enrollment.md), [management contract](contracts/management.md) and [quickstart](quickstart.md).

Paths are relative to the repository root. Field references use the descriptive record and field names in the data-model table. Each story closes with its independent acceptance check. Use the quickstart fixtures and the plan’s JUnit Jupiter and JenkinsRule harness for the specified acceptance scenarios.

## Phase 1 — Setup

- [X] T001 Check the existing Maven reactor in `pom.xml` and `test/pom.xml` with the quickstart toolchain and establish a passing quick-build baseline before adding core extensions.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Implement the central default-on system-property gate in `core/src/main/java/jenkins/agentpools/AgentPools.java` for extension visibility, dispatch, CLI, admission and workers. Disabled startup must preserve stored state.
- [X] T003 [P] Define pool configuration and validation in `core/src/main/java/jenkins/agentpools/AgentPool.java` per data-model.md: Pool.immutable UUID, Pool.unique URL slug, Pool.Description, Pool.creator, Pool.typed user/group maintainers, Pool.pool label atoms, Pool.administrator label patterns and trusted hook policy, Pool.executors, Pool.ceiling, Pool.root override, Pool.retention minutes, Pool.current default token ID, Pool.policy revision and Pool.lifecycle.
- [X] T004 [P] Implement indexed journal reservations, ordered group flush, prepare/commit before- and after-images, replay, rollback and atomic snapshot-before-truncation in `core/src/main/java/jenkins/agentpools/PoolStore.java` per data-model.md: Measurement and transaction state.Journal transaction IDs and Measurement and transaction state.snapshot high-water mark.
- [X] T005 [P] Define bounded ordered audit records and caller-specific redaction in `core/src/main/java/jenkins/agentpools/PoolActivity.java` per data-model.md: Activity.pool ID, Activity.increasing sequence, Activity.UTC timestamp, Activity.transaction ID, Activity.action, Activity.actor, Activity.result/reason, Activity.member, Activity.token ID/note/creator, Activity.peer IP, Activity.bounded facts and Activity.hook measurements. Apply the per-pool history bound at compaction and replay.
- [X] T006 Implement shared read, operator and administrator checks in `core/src/main/java/jenkins/agentpools/PoolAuthorization.java` using realm ID strategies, typed users/groups and server-resolved target pools. Keep ordinary Computer permission checks intact.

## Phase 3 — US1 Delegate a fleet and run its first build (P1, MVP)

**Goal and independent check** — From an empty controller delegate Helix to a group, copy a snippet as its lead, boot a prepared VM and start a queued GPU build within 60 seconds. Confirm unrestricted work stays queued and cross-pool or ceiling edits fail.

- [X] T007 [P] [US1] Encode the first-admission HTTP contract, bad inputs, canonical route, proxy root URL, name collisions and competing final-slot requests in `test/src/test/java/jenkins/agentpools/AgentPoolEnrollmentTest.java`.
- [X] T008 [P] [US1] Exercise delegated setup, owner boundaries, live versus placeholder snippets and actual inbound labeled versus unrestricted scheduling in `test/src/test/java/jenkins/agentpools/AgentPoolFirstBuildTest.java`; cover the quickstart Pipeline scenario on its plugin-equipped fixture.
- [X] T009 [US1] Implement pool-scoped credential verification, creation of the initial default, lazy default renewal and storage of only its recoverable current value with Jenkins Secret in `core/src/main/java/jenkins/agentpools/EnrollmentToken.java` per data-model.md: Enrollment token.random ID, Enrollment token.pool ID, Enrollment token.Kind manual/default, Enrollment token.note, Enrollment token.six-character display prefix, Enrollment token.digest, Enrollment token.creator, Enrollment token.initiating actor, Enrollment token.UTC creation/expiry, Enrollment token.revoked time, Enrollment token.maximum and Enrollment token.committed uses.
- [X] T010 [US1] Implement create/edit/closing/delete in `core/src/main/java/jenkins/agentpools/PoolManagement.java`. Commit initial default with pool creation, enforce field-level ownership, reconcile routing when scope shrinks, allow lowered ceilings, invalidate credentials/grants on closing and resume removal of still-owned members including kept nodes after restart.
- [X] T011 [US1] Implement the node property and durable membership projection in `core/src/main/java/jenkins/agentpools/PoolMembership.java` per data-model.md: Member.UUID, Member.globally unique canonical node name, Member.Current pool, Member.continuity digest, Member.fixed remote root, Member.immutable first admission, Member.latest token ID and note, Member.enrolled time, Member.validated facts, Member.effective label atoms, Member.executor count, Member.Keep, Member.offline-since and Member.first build. Persist retired names.
- [X] T012 [US1] Implement canonical-name selection, normalization, reserved-name checks, effective label policy including the implicit self label, executor and OS-root selection in `core/src/main/java/jenkins/agentpools/AdmissionService.java`. Coordinate name and pool locks in stable order, recheck policy, bearer and reservations before commit, count offline members and account once for membership, use and Activity. Audit refusals without consuming uses.
- [X] T013 [US1] Integrate `core/src/main/java/jenkins/agentpools/PoolNodeProjection.java` with `core/src/main/java/jenkins/model/Nodes.java` to create exclusive permanent inbound DumbSlaves via addNodeIfAbsent, bind membership UUID, WebSocket launcher and workDir, and guard ordinary create/update/remove against outstanding reservations or retired-name reuse. Fence inbound connections and all assigned subtasks including flyweights until durable publication. Recover or restore before-images before queue/connection availability, keeping failed recovery fenced. Keep disk I/O outside the queue lock.
- [X] T014 [US1] Implement the enrollment-only anonymous POST and exact route/method crumb exemption in `core/src/main/java/jenkins/agentpools/EnrollmentAction.java` and `core/src/main/java/jenkins/agentpools/EnrollmentCrumbExclusion.java`. Apply the enrollment contract’s body bounds, strict JSON schema, token header, status/code mapping, no-store and configured HTTPS URL with context path. Release first-admission proof and inbound details only after commit.
- [X] T015 [US1] Bind authenticated pool management before fallback in `core/src/main/java/hudson/model/ManageJenkinsAction.java` and implement the Overall/Read ManagementLink, empty list, pool navigation, POST/CSRF checks and delegated forms in `core/src/main/java/jenkins/agentpools/AgentPoolsManagementLink.java` and `core/src/main/resources/jenkins/agentpools/AgentPoolsManagementLink/index.jelly`. Apply visibility and action checks independently.
- [X] T016 [US1] Implement cloud-init, DaemonSet, systemd and PowerShell service templates and operator-only no-store copy in `core/src/main/java/jenkins/agentpools/PoolBootstrap.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/bootstrap.jelly`. Render placeholders for readers, quote each target context, persist host-specific first-response details before agent.jar launch, use protected secret files and reuse stored details on restart. Document lost-first-response recovery.

## Phase 4 — US2 Issue and retire fleet credentials (P1)

**Goal and independent check** — Race two installers using one manual credential, verify exactly one use and its creator, then rotate, revoke and remove by token. Verify overlap and survival of unrelated agents after restart.

- [X] T017 [P] [US2] Cover issuance limits, one-use concurrency, clock-driven overlap, revocation and selective removal through management and CLI in `test/src/test/java/jenkins/agentpools/AgentPoolTokenTest.java`.
- [X] T018 [P] [US2] Implement issuance, metadata-only listing, unambiguous prefix resolution, immediate revocation and periodic plus lazy compare-and-set default rotation in `core/src/main/java/jenkins/agentpools/PoolTokens.java`. Apply Enrollment token definitions in data-model.md, preserve generation-specific expiry and initiating administrator attribution, replace revoked current defaults, and journal all actions.
- [X] T019 [US2] Implement token-scoped removal in `core/src/main/java/jenkins/agentpools/PoolManagement.java`, rechecking pool and latest token under the lifecycle guard for each member. Revocation itself leaves connections intact.
- [X] T020 [US2] Implement operator-only Tokens forms and show-once responses in `core/src/main/resources/jenkins/agentpools/PoolPage/tokens.jelly` and create-enrollment-token and revoke-enrollment-token in `core/src/main/java/jenkins/agentpools/CreateEnrollmentTokenCommand.java` and `core/src/main/java/jenkins/agentpools/RevokeEnrollmentTokenCommand.java`. Share service checks, enforce the management contract’s arguments and keep secrets out of errors.

## Phase 5 — US3 Rebuild or promote a known host (P2)

**Goal and independent check** — Rebuild an offline host with its proof, then promote it with a source grant and destination token. Check stable name, history and root, refreshed routing, both audit trails, failed-move rollback and Keep across an offline deadline.

- [X] T021 [P] [US3] Cover same-pool return at capacity, conflicting identity, grant expiry/reuse, failed and successful transfers in `test/src/test/java/jenkins/agentpools/AgentPoolTransferTest.java`.
- [X] T022 [P] [US3] Cover offline intervals, reconnect, Keep, deletion, ordinary removal and restart races in `test/src/test/java/jenkins/agentpools/AgentPoolRetentionTest.java`.
- [X] T023 [US3] Implement source authorization and grant lifecycle in `core/src/main/java/jenkins/agentpools/TransferGrant.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly` per data-model.md: Transfer grant.member and destination IDs, Transfer grant.Source pool, Transfer grant.authorizing source operator, Transfer grant.creation/expiry and Transfer grant.consumed state.
- [X] T024 [US3] Extend `core/src/main/java/jenkins/agentpools/AdmissionService.java` and `core/src/main/java/jenkins/agentpools/PoolNodeProjection.java` for conditional same-name refresh using independently verified proof, replacing obsolete facts/labels and executors while preserving root and identity. Recheck source authority, membership, destination bearer/capacity and grant at commit. Move membership, consume the grant/use and record both events atomically.
- [X] T025 [US3] Track uninterrupted offline time from pending first connection or disconnect through restart in `core/src/main/java/jenkins/agentpools/PoolRetention.java`. Reconcile shutdown and channel callbacks, clear on reconnect, and recheck generation, channel and Keep before removal. Implement scoped disconnect/remove/Keep controls in `core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly` and remove-pool-agent in `core/src/main/java/jenkins/agentpools/RemovePoolAgentCommand.java`.

## Phase 6 — US4 Admit inventory-approved machines (P2)

**Goal and independent check** — Point a pool at the inventory fixture. Verify authorized rack labels, a sanitized refusal with unchanged membership/use counts, unavailable policies and a fast host finishing ahead of a slow lookup.

- [X] T026 [P] [US4] Exercise deadline, TLS, proxy, redirect and redaction rules with an inventory fixture in `test/src/test/java/jenkins/agentpools/AgentPoolHookTransportTest.java`.
- [X] T027 [P] [US4] Exercise allow/deny/unavailable, dry-run diagnostics, concurrent fast and slow hosts, policy revision, revocation and pool deletion during lookup in `test/src/test/java/jenkins/agentpools/AgentPoolHookTest.java`.
- [X] T028 [US4] Implement hook configuration and validated decision parsing in `core/src/main/java/jenkins/agentpools/PoolHook.java` per data-model.md: Hook configuration and result.Destination URL, Hook configuration and result.Secret reference, Hook configuration and result.unavailable policy, Hook configuration and result.allow, Hook configuration and result.reason, Hook configuration and result.approved labels, Hook configuration and result.status, Hook configuration and result.latency and Hook configuration and result.sanitized diagnostic excerpt. Bind decisions to request and policy revision.
- [X] T029 [US4] Implement the enrollment contract’s bounded outbound POST in `core/src/main/java/jenkins/agentpools/InventoryTransport.java`, including Jenkins proxy/no-proxy selection, trusted enforcing proxy or address-bound direct TLS, per-hop origin/address policy, permitted redirects, one total deadline and origin-scoped HTTPS secret. Send validated fields, pool and token note only.
- [X] T030 [US4] Integrate inventory outside admission and queue locks in `core/src/main/java/jenkins/agentpools/AdmissionService.java`. Recheck revision, effective labels, credentials, capacity and closing state after lookup; retry changed policy within bounds or refuse. Record sanitized outcome/latency and honor explicit denial even under fail-open.
- [X] T031 [US4] Add administrator egress policy, delegated hook settings and operator-only Test action in `core/src/main/java/jenkins/agentpools/PoolManagement.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly`. Use identical transport with synthetic facts, expose only allowlisted headers and bounded sanitized fields, and leave admission state untouched.

## Phase 7 — US5 Find build capacity (P2)

**Goal and independent check** — With Overall/Read on a pool with 12 online agents and ceiling 30, compare Overview and depth-1 JSON/XML. Verify 12/30, offered labels, measured utilization, job visibility and credential-free results.

- [X] T032 [P] [US5] Cover HTML, CLI list and caller-filtered depth/tree JSON/XML for reader, maintainer and administrator in `test/src/test/java/jenkins/agentpools/AgentPoolDiscoveryTest.java`, including a last build invisible to the reader.
- [X] T033 [P] [US5] Implement listener-driven metrics in `core/src/main/java/jenkins/agentpools/PoolMeasurements.java` per data-model.md: Measurement and transaction state.Minute counts by pool and stable reason, Measurement and transaction state.bounded latency histograms, Measurement and transaction state.membership gauges, Measurement and transaction state.first-build elapsed time, Measurement and transaction state.timestamped executor-count changes and Measurement and transaction state.integrated busy/available durations over 24h. Clip intervals to the window, exclude offline time and display unavailable for zero available time.
- [X] T034 [US5] Build fresh caller-filtered DTOs for Overview, Agents, Tokens, Bootstrap and Activity in `core/src/main/java/jenkins/agentpools/PoolPage.java`. Expose standard Jenkins Api JSON/XML and bind `core/src/main/resources/jenkins/agentpools/PoolPage/index.jelly` to the same visible data. Include all contracted member columns, latest visible build, ordered redacted events and placeholders at every export depth.
- [X] T035 [US5] Add gated dashboard and Nodes navigation in `core/src/main/resources/jenkins/model/Jenkins/sidepanel.jelly` and `core/src/main/resources/hudson/model/ComputerSet/index.jelly`; implement readable-slug listing in `core/src/main/java/jenkins/agentpools/ListAgentPoolsCommand.java`.

## Phase 8 — Polish and cross-cutting validation

- [X] T036 [P] Localize feature text in `core/src/main/resources/jenkins/agentpools/Messages.properties` and add Swarm migration instructions for names, labels, executors and unmanaged collisions in `core/src/main/resources/jenkins/agentpools/PoolPage/help-migration.html`.
- [X] T037 [P] Inject failures at prepare, projection, flush/commit and snapshot boundaries in `test/src/test/java/jenkins/agentpools/AgentPoolRecoveryTest.java`. Verify idempotent rollback/replay, scheduling fences, preserved unmanaged nodes, paired transfer events, resumed closing and newest 5,000 events after restart. Check all feature gates while disabled and state after re-enable.
- [ ] T038 [P] Implement the 300-client barrier run in `test/src/test/java/jenkins/agentpools/AgentPoolLoadTest.java`; use the eight-vCPU reference setup, verify all successes in 60 seconds, no-hook p95 below 500 ms and matching durable counts after restart.
- [ ] T039 Execute `specs/001-agent-self-enrollment/quickstart.md`, verifying actual Surefire test counts in both Maven modules, four bootstrap environments, time to first build, delegated CLI and rolling utilization. Record environment and measured acceptance results. Capture SC-004 partner and ticket/Swarm baselines and define follow-up measurements at the dates in `specs/001-agent-self-enrollment/plan.md`.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US4 extend US1’s admission and management services. US5’s read models can start after US1; finish export integration after the token, lifecycle and hook fields are available. Complete all five stories before final acceptance. Serialize changes to shared service and Jelly files.

| Story | Parallel example after its prerequisites |
|---|---|
| US1 | Write the HTTP contract cases alongside the first-build harness. |
| US2 | Write the external token contract cases alongside the credential service, then run them together. |
| US3 | Develop transfer and retention scenarios in separate harnesses. |
| US4 | Develop transport fixture tests alongside admission integration cases. |
| US5 | Develop discovery contract cases alongside the measurement listener. |

## Implementation strategy

Deliver phases 1–3 as the MVP and run the first-build check. Add US2 for delegated credential operations, then validate rebuild/transfer and inventory admission as separate increments. Complete discovery against the integrated state and run recovery, platform and load acceptance before rollout.

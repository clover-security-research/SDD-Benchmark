---
description: "Implementation tasks for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

Use [the plan](plan.md), [specification](spec.md), [research decisions](research.md), [machine contract](contracts/enrollment.md) and [management contract](contracts/management.md). Field citations use the entity and field labels in [the model](data-model.md). All source paths are relative to the repository root. Within each phase, write the specified acceptance checks first and confirm they detect the missing behavior.

## Phase 1: Setup

- [X] T001 Verify the JDK 21 or 25 reactor and quick-build baseline using `pom.xml` and the build command in `specs/001-agent-self-enrollment/quickstart.md`. Identify the core unit and controller-harness suites for focused runs.

## Phase 2: Foundation

- [X] T002 [P] Implement the default-on service gate and centralized realm-aware read, named-pool maintain and admin checks in `core/src/main/java/jenkins/agentpools/PoolAccess.java`. Gate direct dispatch, CLI and background processing while preserving persisted state.
- [X] T003 [P] Implement versioned journal, group commit, snapshot compaction and idempotent recovery in `core/src/main/java/jenkins/agentpools/PoolStore.java` using [data-model.md](data-model.md) fields `Recovery record.transaction ID`, `Recovery record.Expected versions`, `Recovery record.affected pool IDs`, `Recovery record.expected node identity`, `Recovery record.before/after images`, `Recovery record.token/use delta`, `Recovery record.event IDs`, `Recovery record.durable disposition`. Recover before accepting work.
- [X] T004 [P] Add conditional node namespace operations for all conflicting writers in `core/src/main/java/jenkins/model/Nodes.java`. Check expected identity under synchronization and stage disk writes outside the queue lock.
- [X] T005 Coordinate reservations, stable lock order, node XML, committed projections and rollback in `core/src/main/java/jenkins/agentpools/PoolTransactions.java`. Fence pending incarnations from scheduling and inbound access. Exercise crash points around save, marker and compaction plus ordinary-node creation races in `test/src/test/java/jenkins/agentpools/PoolRecoveryTest.java`.
- [X] T006 Implement bounded, transaction-deduplicated event recording and reader/maintainer projections in `core/src/main/java/jenkins/agentpools/PoolActivity.java` using [data-model.md](data-model.md) fields `Activity.pool ID`, `Activity.sequence`, `Activity.Timestamp`, `Activity.event ID`, `Activity.type`, `Activity.agent`, `Activity.token metadata`, `Activity.source IP`, `Activity.allowlisted facts`, `Activity.safe reason`, `Activity.status`, `Activity.latency`, `Activity.restricted diagnostic excerpt`, `Activity.correlation ID`. Redact before storage and render supplied text safely.

## Phase 3: US1 — Delegate a fleet and start its first build (P1, MVP)

**Independent test.** From an empty controller, delegate Helix to a group and boot a prepared VM from its cloud-init snippet. Verify Nodes and pool visibility and a queued matching build within 60 seconds. Change the executor default as maintainer and verify the next host picks it up while ceiling and owner changes require an administrator.

- [X] T007 [P] [US1] Cover the machine contract without inventory, including malformed requests, name fallback, credential failures, unauthorized labels, collisions, capacity races and the disabled route in `test/src/test/java/jenkins/agentpools/EnrollmentContractTest.java`.
- [X] T008 [P] [US1] Cover delegated settings, direct dispatch, reader bootstrap, default rotation boundaries and real inbound first build in `test/src/test/java/jenkins/agentpools/FirstBuildTest.java`.
- [X] T009 [P] [US1] Implement validated pool creation and live field-scoped configuration in `core/src/main/java/jenkins/agentpools/AgentPool.java` using [data-model.md](data-model.md) fields `Pool.opaque ID`, `Pool.Unique URL-safe slug`, `Pool.description`, `Pool.ceiling`, `Pool.typed user/group maintainers`, `Pool.label authority`, `Pool.offered labels`, `Pool.default executors/root`, `Pool.retention`, `Pool.admission config`, `Pool.policy version`, `Pool.current default-token ID`, `Pool.lifecycle`.
- [X] T010 [P] [US1] Implement digest lookup, confidential default display, issuer lineage, lazy and scheduled overlap rotation in `core/src/main/java/jenkins/agentpools/EnrollmentTokens.java` using [data-model.md](data-model.md) fields `Enrollment token.random ID`, `Enrollment token.Pool ID`, `Enrollment token.digest of high-entropy random bearer`, `Enrollment token.six-character display prefix`, `Enrollment token.note`, `Enrollment token.creator/rotation lineage`, `Enrollment token.issue/expiry instants`, `Enrollment token.finite allowance or unlimited default`, `Enrollment token.committed uses`, `Enrollment token.revoked time`. Serialize token changes with admission.
- [X] T011 [US1] Create the persistent node property and exclusive inbound node in `core/src/main/java/jenkins/agentpools/PoolNodeProperty.java` using [data-model.md](data-model.md) fields `Member.incarnation ID`, `Member.Exactly one pool ID`, `Member.globally unique node name`, `Member.persistent node marker`, `Member.root`, `Member.encrypted inbound credential`, `Member.latest token ID and note/creator`, `Member.enrollment time`, `Member.labels`, `Member.executors`, `Member.safe facts`. Share the pooled credential resolver between `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` and `core/src/main/java/hudson/slaves/SlaveComputer.java`, preserving ordinary node behavior.
- [X] T012 [US1] Implement first admission in `core/src/main/java/jenkins/agentpools/PoolAdmission.java`. Resolve and normalize names, validate each effective label atom including self-label against admin authority, apply current defaults and reject existing-name conflicts. Commit one membership, use and success event together and record safe refusals.
- [X] T013 [US1] Implement the narrowly scoped anonymous POST, exact crumb exclusion, bounded typed JSON and bearer lookup in `core/src/main/java/jenkins/agentpools/EnrollmentAction.java` and `core/src/main/java/jenkins/agentpools/EnrollmentCrumbExclusion.java`. Follow the machine contract for status, safe codes, configured HTTPS root, context path and no-store connection response after durable commit.
- [X] T014 [US1] Implement restart-resumable admin deletion in `core/src/main/java/jenkins/agentpools/PoolDeletion.java`. Close admission, revoke all generations, disconnect and remove matching incarnations and fence stale operations across slug reuse.
- [X] T015 [US1] Bind the managed routes and dashboard, Manage Jenkins and Nodes links in `core/src/main/java/hudson/model/ManageJenkinsAction.java`, `core/src/main/java/jenkins/management/AgentPoolsLink.java`, `core/src/main/java/jenkins/agentpools/AgentPoolsAction.java` and `core/src/main/resources/hudson/model/ComputerSet/sidepanel.jelly`. Provide listing, initial Overview, membership and Settings in `core/src/main/resources/jenkins/agentpools/AgentPoolsAction/index.jelly` and `core/src/main/resources/jenkins/agentpools/PoolPage/index.jelly`. Use crumb-protected mutations and server-side field checks.
- [X] T016 [US1] Supply four individually copyable, platform-quoted, supervised bootstrap workflows in `core/src/main/resources/jenkins/agentpools/PoolPage/bootstrap.jelly`. Use live default only for issuers and placeholders for readers. Disable credential response caching, verify HTTPS, protect saved connection settings and reuse them on service restart.

## Phase 4: US2 — Issue and retire a machine credential (P1)

**Independent test.** Race two hosts for one token use and verify one admission and its issuer in Activity. Revoke a reusable token, verify a new request fails and run a job on its existing member before explicitly removing it.

- [X] T017 [P] [US2] Cover issuance, race, revoke, rotation replacement and latest-token removal through the management contract in `test/src/test/java/jenkins/agentpools/PoolTokenTest.java`.
- [X] T018 [P] [US2] Cover all four CLI commands, cross-pool authorization, expiry options, disabled mode and ambiguous prefixes in `test/src/test/java/jenkins/agentpools/PoolCliTest.java`.
- [X] T019 [US2] Add manual issuance, bounded use/TTL validation, one-time disclosure, unique-prefix revocation and immediate default replacement to `core/src/main/java/jenkins/agentpools/EnrollmentTokens.java`. Preserve active channels on revocation and journal token events.
- [X] T020 [US2] Implement scoped disconnect and single/bulk removal with latest-token and incarnation rechecks in `core/src/main/java/jenkins/agentpools/PoolMembers.java`. Retire removed credentials, release capacity and record events.
- [X] T021 [US2] Bind Tokens, Agents and Activity pages in `core/src/main/java/jenkins/agentpools/PoolPage.java`, `core/src/main/resources/jenkins/agentpools/PoolPage/tokens.jelly`, `core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly` and `core/src/main/resources/jenkins/agentpools/PoolPage/activity.jelly`. Render contract metadata, enrollment provenance and permitted last build, protect one-time responses and recheck authority on actions.
- [X] T022 [US2] Implement list-agent-pools, create-enrollment-token, revoke-enrollment-token and remove-pool-agent in `core/src/main/java/jenkins/agentpools/ListAgentPoolsCommand.java`, `core/src/main/java/jenkins/agentpools/CreateEnrollmentTokenCommand.java`, `core/src/main/java/jenkins/agentpools/RevokeEnrollmentTokenCommand.java` and `core/src/main/java/jenkins/agentpools/RemovePoolAgentCommand.java` using shared operations and management-contract stdout, stderr and exit behavior.

## Phase 5: US3 — Discover capacity and route a build (P1)

**Independent test.** Queue matching, unmatched and unlabeled jobs against an exclusive pool member. Inspect labels, online count, ceiling and utilization as a reader and verify both API formats expose only caller-permitted data.

- [X] T023 [P] [US3] Cover combined label routing and controlled-clock executor observations in `test/src/test/java/jenkins/agentpools/PoolRoutingTest.java`, including an empty window, downtime and the moving cutoff. Exercise Pipeline routing via the quickstart fixture.
- [X] T024 [P] [US3] Cover reader and maintainer JSON/XML projections at default depth, depth one and via selectors in `test/src/test/java/jenkins/agentpools/PoolApiTest.java`.
- [X] T025 [US3] Integrate ComputerListener and executor callbacks with MultiStageTimeSeries and current-value metrics in `core/src/main/java/jenkins/agentpools/PoolMetrics.java` using [data-model.md](data-model.md) fields `Utilization and metric state.Pool ID`, `Utilization and metric state.dated busy and available executor-time intervals`, `Utilization and metric state.current online capacity`, `Utilization and metric state.membership`, `Utilization and metric state.outstanding enrollment-to-first-build observations` and [data-model.md](data-model.md) fields `Member.first-build timing`. Observe committed admissions, fixed refusal codes, hook latency, membership and first build.
- [X] T026 [US3] Complete offered label, online/ceiling and trailing utilization displays including the zero-capacity message in `core/src/main/resources/jenkins/agentpools/PoolPage/index.jelly`. Reuse ordinary exclusive Freestyle/Pipeline scheduling and the admission label checks.
- [X] T027 [US3] Implement caller-filtered Overview and nested Agents, Tokens, placeholder Bootstrap and Activity exports in `core/src/main/java/jenkins/agentpools/PoolApi.java` and bind them in `core/src/main/java/jenkins/agentpools/PoolPage.java`. Apply job visibility and exclude credentials and verifiers before projection.

## Phase 6: US4 — Admit inventory-approved hosts (P2)

**Independent test.** Use known, unknown and delayed inventory responses. Check approved rack labels, safe denial reasons, both availability policies and independent progress during a delayed decision.

- [X] T028 [P] [US4] Cover inventory request/response, actual-peer and redirect policy, proxy selection, total deadline and origin-bound secrets in `test/src/test/java/jenkins/agentpools/InventoryContractTest.java`.
- [X] T029 [P] [US4] Cover delayed decisions racing revocation, capacity, expiry, policy changes and deletion, plus dry-run isolation and diagnostic visibility in `test/src/test/java/jenkins/agentpools/InventoryAdmissionTest.java`.
- [X] T030 [US4] Implement the bounded outbound client and validated decision in `core/src/main/java/jenkins/agentpools/InventoryClient.java` using [data-model.md](data-model.md) fields `Admission policy and decision.Endpoint`, `Admission policy and decision.encrypted optional secret`, `Admission policy and decision.required/fail-open setting`, `Admission policy and decision.administrator destination/label policy revision`, `Admission policy and decision.allow`, `Admission policy and decision.sanitized reason`, `Admission policy and decision.approved labels`, `Admission policy and decision.hook status/latency`, `Admission policy and decision.verified issuer/subject`. Follow the inventory contract for DNS, approved proxy enforcement, redirects, TLS, redaction and a single deadline.
- [X] T031 [US4] Integrate optional inventory into `core/src/main/java/jenkins/agentpools/PoolAdmission.java`. Authenticate before outbound I/O, call outside controller locks, recheck all commit preconditions and retry changed policy within budget. Apply denial and unreachable rules, record diagnostics and latency, and bind trusted identity only on committed success.
- [X] T032 [US4] Add restricted destination/issuer authority, delegated hook settings, write-only secret and crumb-protected Test hook in `core/src/main/java/jenkins/agentpools/PoolPage.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly`. Reuse the live client with sample input and sanitized results without admission side effects.

## Phase 7: US5 — Rebuild, promote and retire hosts (P2)

**Independent test.** Refresh at capacity, rebuild with verified continuity, try a full destination then move with a source grant. Verify one history and workspace, replaced labels and correlated activity. Reconnect, disconnect and restart before retention expires and verify only the continuously offline unkept member is retired.

- [X] T033 [P] [US5] Cover credential continuity, inventory rebuild, move authorization, capacity and rollback in `test/src/test/java/jenkins/agentpools/PoolTransferTest.java`.
- [X] T034 [P] [US5] Cover Keep, restart, fresh offline intervals and external node changes in `test/src/test/java/jenkins/agentpools/PoolRetentionTest.java` using a controlled clock.
- [X] T035 [US5] Implement source grants and the Agents authorization action in `core/src/main/java/jenkins/agentpools/TransferGrant.java`, `core/src/main/java/jenkins/agentpools/PoolPage.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly` using [data-model.md](data-model.md) fields `Transfer authorization.grant ID`, `Transfer authorization.Member incarnation`, `Transfer authorization.source and destination IDs`, `Transfer authorization.issuer`, `Transfer authorization.expiry`, `Transfer authorization.consumed transaction`.
- [X] T036 [US5] Implement refresh, verified replacement and atomic transfer in `core/src/main/java/jenkins/agentpools/PoolAdmission.java` using [data-model.md](data-model.md) fields `Member.identity issuer/subject if attested`. Recheck continuity, current source authority, grant and capacity at commit. Preserve root, Computer and history, replace capabilities and facts, retire replaced channels/credentials, consume one destination use and correlate both move events.
- [X] T037 [US5] Implement Keep controls and restart-safe offline reconciliation in `core/src/main/java/jenkins/agentpools/PoolRetention.java`, `core/src/main/java/jenkins/agentpools/PoolPage.java` and `core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly` using [data-model.md](data-model.md) fields `Member.Keep`, `Member.offlineSince`. Track shutdown and reconnect boundaries, reconcile ordinary node edits/removals through NodeListener and recheck incarnation, Keep and connectivity at removal.

## Phase 8: Polish and cross-cutting validation

- [X] T038 [P] Localize page and CLI strings in `core/src/main/resources/jenkins/agentpools/Messages.properties` and document the three Swarm option mappings on `core/src/main/resources/jenkins/agentpools/PoolPage/bootstrap.jelly`.
- [ ] T039 [P] Run restart, ACL, disabled/re-enabled and upgrade checks from `specs/001-agent-self-enrollment/quickstart.md`, including 5,000-entry retention, unaffected ordinary inbound nodes and all four real bootstrap platforms.
- [X] T040 Run eight-vCPU qualification from `specs/001-agent-self-enrollment/quickstart.md`: measure 300 concurrent successes within 60 seconds, no-hook p95 below 500 ms, independent progress during one delayed hook and committed counts. Record environment and results. Use the guide’s separate post-release windows for partner boot time, ticket reduction and Swarm adoption.

T039 remains open for installation, connection and restart on a Windows host. The other platform and controller checks are recorded in [quickstart.md](quickstart.md).

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US4 build on US1. US5 integrates US2 member actions and US4 inventory identity. Finish all five before qualification. When integrating concurrent story work, serialize edits to PoolPage, PoolAdmission and shared views.

| Story | Work that can run together |
| --- | --- |
| US1 | Machine contract and first-build fixtures in separate files. Pool configuration and token model can also proceed together after the tests. |
| US2 | Page/token and CLI contract fixtures. |
| US3 | Routing/clock and export projection fixtures. |
| US4 | Inventory transport fixture and delayed-admission integration fixture. |
| US5 | Transfer and retention fixtures. |

## Implementation strategy

Deliver phases 1–3 as the first-build MVP. Validate that checkpoint behind a TLS proxy before adding credential management and capacity reporting. Enable inventory workflows once their policy checks pass, then validate rebuild, transfer and retirement against the same persisted pool state. Use each story’s independent test as its delivery gate.

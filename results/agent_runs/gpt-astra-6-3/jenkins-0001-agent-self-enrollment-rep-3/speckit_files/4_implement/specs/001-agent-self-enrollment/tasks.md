
# Tasks: Agent Pools & Self-Enrollment

Use spec.md, plan.md, research.md, data-model.md, contracts/interfaces.md and quickstart.md. Paths start at repository root. [P] indicates independent work within the batches below. Model citations use the record and prose field names from the table.


## Phase 1: Setup

- [X] T001 Prepare the disposable Java 21 Maven WAR environment and establish the existing WebSocket test baseline using the commands in `specs/001-agent-self-enrollment/quickstart.md`.
- [X] T002 Set up JenkinsRule principals, configured HTTPS context URL, fake clock and prepared jobs for the acceptance scenarios in `test/src/test/java/jenkins/agents/pools/AgentPoolFixture.java`.

## Phase 2: Foundational prerequisites

Complete before any story. Keep routes closed until recovery succeeds.

- [X] T003 [P] Define immutable versioned configuration and validate administrator and delegated inputs separately in `core/src/main/java/jenkins/agents/pools/Pool.java`. Apply data-model.md — `Pool.UUID`, `Pool.unique lowercase URL slug`, `Pool.revision`, `Pool.active/deleting`, `Pool.positive ceiling`, `Pool.typed user/group SIDs`, `Pool.admin-approved label atoms and name prefixes`, `Pool.description`, `Pool.labels`, `Pool.positive executors`, `Pool.optional root`, `Pool.nonnegative offline minutes`, `Pool.hook policy`, `Pool.current default ID`.
- [X] T004 [P] Implement sanitized snapshots and bounded per-pool activity retention in `core/src/main/java/jenkins/agents/pools/PoolEvent.java`. Apply data-model.md — `Event.Per-pool sequence`, `Event.UTC time`, `Event.actor`, `Event.outcome/code`, `Event.member/name`, `Event.source and destination IDs`, `Event.token ID/note/issuer snapshot`, `Event.peer address`, `Event.sanitized facts`, `Event.hook status/duration`, `Event.restricted excerpt`.
- [X] T005 [P] Implement checksummed prepare and commit sequences, grouped durable flushes, versioned XmlFile checkpoints under Jenkins home and safe pruning in `core/src/main/java/jenkins/agents/pools/PoolJournal.java`.
- [X] T006 Serialize decisions with an injectable UTC clock, reserve names, uses and slots, replay commits idempotently, undo incomplete writes and quarantine corruption for admin repair in `core/src/main/java/jenkins/agents/pools/PoolRegistry.java`.
- [X] T007 Register enabled-by-default empty GlobalConfiguration and centralize read, typed maintainer and admin checks. Disable routes, pending work and maintenance together while preserving nodes and data in `core/src/main/java/jenkins/agents/pools/PoolConfiguration.java`, `core/src/main/java/jenkins/agents/pools/PoolAccess.java`, `core/src/main/resources/jenkins/agents/pools/PoolConfiguration/config.jelly`.

## Phase 3: US1 — Delegate a fleet and run its first build (P1, MVP)

**Goal** Delegate a bounded pool and launch matching jobs.

**Independent test** Start empty, delegate Helix at 40, edit labels, reject ceiling escalation, boot each template and run matching Freestyle and Pipeline jobs within 60 seconds. Exclude unrestricted jobs and delete the fleet.

### Acceptance tests

- [X] T008 [P] [US1] Cover the enrollment HTTP contract without inventory, exact crumb scope, disabled routes, malformed requests, name collisions, final-slot races and no secret or state consumption on refusal in `test/src/test/java/jenkins/agents/pools/AgentPoolEnrollmentTest.java`.
- [X] T009 [P] [US1] Exercise role boundaries, four Bootstrap outputs, real inbound WebSocket launch, label expressions, ordinary node compatibility and populated deletion in `test/src/test/java/jenkins/agents/pools/AgentPoolLaunchTest.java`.
- [X] T010 [P] [US1] Inject restarts at journal boundaries with RestartableJenkinsRule and check membership, token use, audit, rotation overlap, rollback and mismatch quarantine in `test/src/test/java/jenkins/agents/pools/AgentPoolRecoveryTest.java`.

### Implementation

- [X] T011 [P] [US1] Implement secure issuance, digest comparison, status ordering, current default recovery and rotation on schedule, access and startup in `core/src/main/java/jenkins/agents/pools/PoolToken.java`. Apply data-model.md — `Token.Random ID`, `Token.pool ID`, `Token.six-character display prefix`, `Token.SHA-256 digest`, `Token.note`, `Token.issuer ID`, `Token.creation`, `Token.expiry`, `Token.used count`, `Token.limit`, `Token.revoked time/actor`, `Token.predecessor`, `Token.rotation actor`.
- [X] T012 [P] [US1] Define persisted member state and hidden identity property with platform root selection in `core/src/main/java/jenkins/agents/pools/PoolMember.java`, `core/src/main/java/jenkins/agents/pools/MembershipProperty.java`. Apply data-model.md — `Member.UUID`, `Member.node name and property ID`, `Member.credential generation`, `Member.pool and last token IDs`, `Member.enrollment time`, `Member.normalized platform`, `Member.submitted facts and label sources`, `Member.effective root and executors`, `Member.Keep`, `Member.offlineSince`, `Member.first build and latest build reference`.
- [X] T013 [P] [US1] Parse bounded JSON per Enrollment contract, reject credential fields and malformed facts, normalize candidate names with Jenkins checks and resolve executor and label defaults in `core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java`.
- [X] T014 [US1] Create pool and default atomically, seed only approved name prefix, validate live edits and reject protected delegated fields. Schedule rotation and checkpointing with AsyncPeriodicWork in `core/src/main/java/jenkins/agents/pools/PoolManagement.java`, `core/src/main/java/jenkins/agents/pools/PoolMaintenance.java`.
- [X] T015 [US1] Use Nodes outside writer locks to add exclusive WebSocket DumbSlave instances, restore by property ID during recovery and block pending connections and scheduling in `core/src/main/java/jenkins/agents/pools/PoolNodes.java`.
- [X] T016 [US1] Align inbound and launch secrets using confidential keys and member generation, fence retired names against fallback and preserve ordinary agents in `core/src/main/java/jenkins/agents/pools/PoolCredentials.java`, `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`, `core/src/main/java/hudson/slaves/SlaveComputer.java`.
- [X] T017 [P] [US1] Enforce approved explicit, self and dynamic labels, positive offered-label targeting and existing queue vetoes for both job types in `core/src/main/java/jenkins/agents/pools/PoolDispatcher.java`.
- [X] T018 [P] [US1] Tombstone pools, invalidate pending attempts and tokens, disconnect and remove by identity with restart retries before finalizing deletion in `core/src/main/java/jenkins/agents/pools/PoolRemoval.java`.
- [X] T019 [US1] Preflight bearer, deadlines, retained capacity and normalized collisions. Revalidate revisions, identity, labels and limits before committing node, use and event. Publish after flush and release reservations on rollback. Audit refusals in `core/src/main/java/jenkins/agents/pools/AdmissionService.java`.
- [X] T020 [US1] Expose bounded asynchronous bearer-only POST at the canonical context-relative route, ignore ambient login and map contract codes and no-store JSON using configured public URL and returned launch details in `core/src/main/java/jenkins/agents/pools/EnrollmentAction.java`, `core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java`.
- [X] T021 [US1] Register protected list, pool and Manage Jenkins navigation with escaped localized admin and manager forms, fresh authorization and crumb-protected POST mutations in `core/src/main/java/jenkins/agents/pools/PoolAction.java`, `core/src/main/java/jenkins/agents/pools/PoolLink.java`, `core/src/main/resources/jenkins/agents/pools/PoolAction/index.jelly`, `core/src/main/resources/jenkins/agents/pools/PoolAction/settings.jelly`.
- [X] T022 [P] [US1] Add enabled and read-gated Nodes and dashboard links in `core/src/main/resources/hudson/model/ComputerSet/index.jelly`, `core/src/main/resources/hudson/model/View/sidepanel.jelly`.
- [X] T023 [P] [US1] Implement cloud-init and Kubernetes launch templates per Bootstrap contract with mounted Secret and downward API for Kubernetes in `core/src/main/resources/jenkins/agents/pools/PoolAction/cloud-init.yaml`, `core/src/main/resources/jenkins/agents/pools/PoolAction/daemonset.yaml`.
- [X] T024 [P] [US1] Implement systemd and Windows wrapper launchers with protected token input, validated enrollment, restricted reconnect files and refusal handling in `core/src/main/resources/jenkins/agents/pools/PoolAction/systemd.service`, `core/src/main/resources/jenkins/agents/pools/PoolAction/windows.ps1`.
- [X] T025 [US1] Render four individually copyable syntax-escaped examples with configured context URL, protected agent.jar launch and reconnect, expiry guidance and no-store manager-only default prefill. Mask reader output in `core/src/main/java/jenkins/agents/pools/Bootstrap.java`, `core/src/main/resources/jenkins/agents/pools/PoolAction/bootstrap.jelly`.

## Phase 4: US2 — Control and audit admission (P1)

**Goal** Limit joins and trace inventory decisions.

**Independent test** Deny a Windows join, approve with rack2, then retry the same single-use token. Expect 403, 200 and 409 with one use and visible issuer. Revoke a reusable token and confirm 401 without disconnect.

### Acceptance tests

- [X] T026 [P] [US2] Exercise live and synthetic Inventory contracts with local HTTP fixtures, redirect policy, redaction, denial precedence, malformed replies, deadlines and both failure modes in `test/src/test/java/jenkins/agents/pools/AgentPoolInventoryTest.java`.
- [X] T027 [P] [US2] Cover issuance visibility, final-use race, revocation, expiry, deletion and policy changes during delayed approval, audit retention and selective bulk removal in `test/src/test/java/jenkins/agents/pools/AgentPoolTokenTest.java`.
- [X] T028 [P] [US2] Use CLICommandInvoker for all four contract commands, role checks, ambiguous prefixes, zero lifetime, output and exit codes in `test/src/test/java/jenkins/agents/pools/AgentPoolCliTest.java`.

### Implementation

- [X] T029 [P] [US2] Implement admin origin and trust controls with delegated endpoint configuration and protected secret storage in `core/src/main/java/jenkins/agents/pools/HookPolicy.java`. Apply data-model.md — `Hook policy.Optional approved HTTP(S) URI`, `Hook policy.origin-bound Jenkins Secret`, `Hook policy.allow-on-failure`, `Hook policy.trusted return authority`.
- [X] T030 [P] [US2] Implement FR-005 lifetime and use options, one-time reveal, metadata listing, unique prefix resolution, immediate revocation and current replacement. Audit changes and remove only current last-token matches in `core/src/main/java/jenkins/agents/pools/TokenService.java`.
- [X] T031 [US2] Implement Inventory contract via ProxyConfiguration with manual redirect checks, enforced resolved-address egress policy, shared deadline, bounded responses, permanent cross-origin secret stripping and fail-closed policy violations in `core/src/main/java/jenkins/agents/pools/InventoryClient.java`.
- [X] T032 [US2] Call inventory outside locks before commit, honor explicit denial over failure allowance, validate approved labels and record issuer, sanitized outcomes, latency and restricted failure diagnostics in `core/src/main/java/jenkins/agents/pools/AdmissionService.java`, `core/src/main/java/jenkins/agents/pools/PoolEvent.java`.
- [X] T033 [US2] Expose manager token operations and synthetic Test hook with masked status, headers and body and no consumption. Render read-access Activity with manager-only sensitive detail in `core/src/main/java/jenkins/agents/pools/PoolAction.java`, `core/src/main/resources/jenkins/agents/pools/PoolAction/settings.jelly`, `core/src/main/resources/jenkins/agents/pools/PoolAction/tokens.jelly`, `core/src/main/resources/jenkins/agents/pools/PoolAction/activity.jelly`.
- [X] T034 [US2] Register the four CLICommands with contract arguments, shared access and removal services, safe output and failure codes in `core/src/main/java/jenkins/agents/pools/ListAgentPoolsCommand.java`, `core/src/main/java/jenkins/agents/pools/IssueAgentPoolTokenCommand.java`, `core/src/main/java/jenkins/agents/pools/RevokeAgentPoolTokenCommand.java`, `core/src/main/java/jenkins/agents/pools/RemoveAgentPoolMemberCommand.java`.

## Phase 5: US3 — Rebuild, promote and retire machines (P2)

**Goal** Preserve authorized identity across rebuilds and moves and reclaim offline capacity.

**Independent test** Rebuild an offline member at capacity with cuda12 replacing obsolete labels. Verify paths, history and statistics, then transfer once with two audit entries. Advance retention and keep only the protected offline member.

### Acceptance tests

- [X] T035 [P] [US3] Check unverified conflicts, trusted returns, grant invalidation, credential renewal, failed move rollback and atomic two-pool audit after restart in `test/src/test/java/jenkins/agents/pools/AgentPoolTransferTest.java`.
- [X] T036 [P] [US3] Cover offline timing across restart, reconnect races, Keep, standard Computer permissions, edits, deletion and unrelated name reuse in `test/src/test/java/jenkins/agents/pools/AgentPoolRetentionTest.java`.

### Implementation

- [X] T037 [P] [US3] Implement source manager authorization, single-use consumption and invalidation per model in `core/src/main/java/jenkins/agents/pools/TransferGrant.java`. Apply data-model.md — `Grant.Source member ID and generation`, `Grant.destination pool and token IDs`, `Grant.source authorizer`, `Grant.expiry`.
- [X] T038 [P] [US3] Queue ComputerListener and NodeListener reconciliation outside queue locks, persist continuous offline intervals from enrollment and reconcile edits and standard deletions by ID at startup and runtime in `core/src/main/java/jenkins/agents/pools/PoolListeners.java`.
- [X] T039 [US3] Defer full refusal only for matching candidates. Require offline identity plus grant or trusted verified in-pool return. Recheck net growth and proof, refresh generation and capabilities in place, preserve history and atomically switch indexes and log both sides on moves in `core/src/main/java/jenkins/agents/pools/AdmissionService.java`, `core/src/main/java/jenkins/agents/pools/PoolNodes.java`.
- [X] T040 [US3] Expire unkept offline members after fresh status, generation and Keep checks. Share audited identity-safe disconnect and removal operations in `core/src/main/java/jenkins/agents/pools/PoolMaintenance.java`, `core/src/main/java/jenkins/agents/pools/PoolRemoval.java`.
- [X] T041 [US3] Render FR-016 fields with build visibility checks and manager POST controls for grants, Keep, disconnect and removal in `core/src/main/java/jenkins/agents/pools/PoolAction.java`, `core/src/main/resources/jenkins/agents/pools/PoolAction/agents.jelly`.

## Phase 6: US4 — Find capacity for a job (P2)

**Goal** Expose capacity and utilization safely to readers.

**Independent test** Compare 12/30, labels and known busy intervals as Overall/Read across Overview and depth-one JSON/XML. Check masked Bootstrap and denied management.

### Acceptance tests

- [X] T042 [P] [US4] Check minute boundaries, rolling window, zero denominator, executor changes, first build and downtime with a fake clock in `core/src/test/java/jenkins/agents/pools/AgentPoolUsageTest.java`.
- [X] T043 [P] [US4] Verify list and detail JSON/XML contracts including depth and tree filtering, reader and manager visibility, disabled routes and secret suppression in `test/src/test/java/jenkins/agents/pools/AgentPoolReportTest.java`.

### Implementation

- [X] T044 [US4] Implement persistent rolling aggregation and derive current membership per model in `core/src/main/java/jenkins/agents/pools/PoolUsage.java`. Apply data-model.md — `Usage.Per-minute pool buckets`, `Usage.online and busy executor milliseconds`, `Usage.successes`, `Usage.refusal counts by code`, `Usage.hook duration distribution`, `Usage.first-build delay`.
- [X] T045 [US4] Feed executor, connection, build and admission events into buckets, split elapsed intervals, exclude downtime and persist first and latest build references in `core/src/main/java/jenkins/agents/pools/PoolListeners.java`, `core/src/main/java/jenkins/agents/pools/AdmissionService.java`, `core/src/main/java/jenkins/agents/pools/PoolUsage.java`.
- [X] T046 [US4] Share permission-filtered projections with pages and CLI, show configured and effective labels, online/ceiling and utilization, and export read-only list and pool Api reports per contract with masked Bootstrap and FR-020 metrics in `core/src/main/java/jenkins/agents/pools/PoolReport.java`, `core/src/main/java/jenkins/agents/pools/PoolAction.java`, `core/src/main/resources/jenkins/agents/pools/PoolAction/overview.jelly`.

## Phase 7: Polish and cross-cutting concerns

- [X] T047 Localize pool surfaces and document Swarm option mapping, token replacement and startup prerequisites in `core/src/main/resources/jenkins/agents/pools/PoolAction/help.jelly`, `core/src/main/resources/jenkins/agents/pools/Messages.properties`.
- [ ] T048 Run the reactor and focused regression suite, then perform the four timed boot trials through TLS and a context path, role checks, restart and disabled-state walkthrough in `specs/001-agent-self-enrollment/quickstart.md`.
- [X] T049 Record eight-vCPU burst, delayed approval and no-hook p95 results against SC-002–004, reconcile successes with issuers and limits, and document partner trial and release follow-up measurements for SC-005–006 in `specs/001-agent-self-enrollment/quickstart.md`.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → {US3, US4} → polish. US2 builds on the enrollment transaction. US3 uses inventory trust and token management. US4 uses admission telemetry and can start its calculations and contract tests after US2. Integrate T045–T046 after T041 to reuse the listeners and Agents view. Serialize edits to shared files. Within each phase follow ID order except for the batches below. Write acceptance tests before implementation and rerun them at each checkpoint.

## Parallel examples

- Foundation — T003–T005 define separate configuration, event and journal types.
- US1 — T008–T010 cover separate acceptance scenarios. Then parallelize T011–T013, T017–T018 after T016, and T022–T024 after T021.
- US2 — T026–T028 cover distinct contracts. Then split T029 and T030 between inventory policy and token operations.
- US3 — T035 and T036 cover transfer and retention separately. Then split T037 and T038 between grants and listeners.
- US4 — T042 and T043 separate clock arithmetic from report access checks.

## Implementation Strategy

Deliver T001–T025 as the first-build MVP using the rotating default with inventory off. Verify the US1 checkpoint before introducing manual credentials and inventory. Complete both P1 stories before rolling out identity reuse and reporting. Verify each story against its independent test, then run the combined quickstart. Track long-term adoption separately from implementation acceptance.

# Tasks: Agent Pools & Self-Enrollment

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths are repository-relative. [P] identifies independent work within the indicated batch. Field citations use the model table's descriptive names.

## Phase 1: Setup

- [X] T001 Verify Java 21 and the existing Maven reactor in pom.xml and core/pom.xml with the quickstart build. Keep existing dependencies.
- [X] T002 Establish the internal package in core/src/main/java/jenkins/agentpools/package-info.java and localized resource bundle in core/src/main/resources/jenkins/agentpools/Messages.properties following adjacent Jenkins conventions.

## Phase 2: Foundational prerequisites

Complete before any story. Start empty and keep ordinary Jenkins nodes usable when disabled.

- [X] T003 [P] Centralize the default-on system property and startup readiness barrier in core/src/main/java/jenkins/agentpools/PoolGate.java for dispatch, visibility, commands, commits, callbacks and periodic work.
- [X] T004 [P] Define immutable pool configuration and validate reserved routes and settings in core/src/main/java/jenkins/agentpools/Pool.java per data-model.md `Pool.UUID`, `Pool.unique stable lowercase slug`, `Pool.revision`, `Pool.active/deleting state`, `Pool.description`, `Pool.positive integer ceiling`, `Pool.typed user/group IDs`, `Pool.authorized exact labels and node-name patterns`, `Pool.approved inventory destinations`, `Pool.defaults`, `Pool.hook policy`, `Pool.current default token ID` and `Defaults.Space-separated label atoms`, `Defaults.positive integer executors`, `Defaults.optional absolute remote root`, `Defaults.nonnegative offline minutes`.
- [X] T005 [P] Build versioned checksummed journal, batched durable flush, atomic snapshot and safe trimming in core/src/main/java/jenkins/agentpools/PoolStore.java under the model's home directory. Recover incomplete tails and block corrupt state.
- [X] T006 Implement the contract permission matrix with current realm-aware user/group resolution and typed field checks in core/src/main/java/jenkins/agentpools/PoolAccess.java. Leave Computer ACLs intact.
- [X] T007 Implement ordered pool/name reservations, injectable UTC clock, prepared before/after images, durable commit, idempotent replay and fenced rollback in core/src/main/java/jenkins/agentpools/PoolTransactions.java. Reconcile before reopening after restart or re-enable.
- [X] T008 Persist bounded per-pool audit streams with transactions in core/src/main/java/jenkins/agentpools/PoolActivity.java per data-model.md `Event.Pool sequence`, `Event.transaction ID`, `Event.time`, `Event.type`, `Event.outcome/reason`, `Event.actor`, `Event.node`, `Event.token ID/note/issuer`, `Event.peer`, `Event.bounded facts`, `Event.other pool`, `Event.hook status`, `Event.duration`, `Event.sanitized diagnostic`. Aggregate unidentified attempts separately.

## Phase 3: User Story 1 - Delegate a fleet and start builds (P1, MVP)

**Goal and independent check** — Delegate an empty pool and boot Linux and Windows hosts. Verify restricted edits, one winner for a contested single use, and matching Freestyle and Pipeline work within 60 seconds while unlabeled work stays off the nodes.

### Implementation

- [X] T009 [P] [US1] Implement manual issuance, constant-time validation, revocation, immediate default replacement and overlapping rotation at startup, periodically and before Bootstrap in core/src/main/java/jenkins/agentpools/PoolTokens.java. Audit issuer lineage per data-model.md `Token.UUID`, `Token.pool ID`, `Token.kind`, `Token.random 256-bit opaque value`, `Token.keyed digest`, `Token.six-character prefix`, `Token.note`, `Token.issuer`, `Token.original authorizer`, `Token.issued/expires`, `Token.successes`, `Token.nullable limit`, `Token.revoked time`, `Token.recoverable hudson.util.Secret`.
- [X] T010 [P] [US1] Implement strict bounded machine JSON, sensitive header parsing and safe status/code serialization from contracts/interfaces.md in core/src/main/java/jenkins/agentpools/EnrollmentWire.java.
- [X] T011 [P] [US1] Route the literal management segment before fallback in core/src/main/java/hudson/model/ManageJenkinsAction.java and register a Read-visible link in core/src/main/java/jenkins/agentpools/PoolManagement.java with protected pool children, POST/crumb mutations and private no-store responses.
- [X] T012 [US1] Create pools and defaults atomically and persist live administrator policy and delegated defaults in core/src/main/java/jenkins/agentpools/PoolService.java. Recheck access on invocation and advance revisions.
- [X] T013 [US1] Implement creation, delegation, Settings and issue-once Tokens forms with metadata and revoke controls in core/src/main/resources/jenkins/agentpools/PoolManagement/index.jelly, core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly and core/src/main/resources/jenkins/agentpools/PoolPage/tokens.jelly backed by core/src/main/java/jenkins/agentpools/PoolPage.java.
- [X] T014 [US1] Persist the hidden node marker and membership record in core/src/main/java/jenkins/agentpools/Membership.java per data-model.md `Membership.Stable ID`, `Membership.unique Jenkins name`, `Membership.pool ID`, `Membership.revision`, `Membership.return-proof digest`, `Membership.latest token ID and note`, `Membership.enrolled time`, `Membership.peer IP`, `Membership.machine fields and facts`, `Membership.effective label atoms`, `Membership.executors`, `Membership.original root`, `Membership.Keep`, `Membership.offlineSince`, `Membership.first build time and last build reference`.
- [X] T015 [US1] Resolve normalized names, random fallback retries, reserved names and tombstones in core/src/main/java/jenkins/agentpools/EnrollmentPolicy.java. Enforce allowed self-label and merged atoms, executor and OS root selection. Reject existing nodes until US3 verifies continuity.
- [X] T016 [US1] Stage exclusive DumbSlave/JNLPLauncher nodes via addNodeIfAbsent in core/src/main/java/jenkins/agentpools/PoolNodes.java. Fence pending connections and scheduling in core/src/main/java/jenkins/agentpools/EnrollmentFence.java, coordinating identity under queue lock with disk waits outside it.
- [X] T017 [US1] Implement plan admission steps 1–6 for fresh hosts in core/src/main/java/jenkins/agentpools/EnrollmentService.java. Count all members and reservations, revalidate at publication, atomically record proof, use and activity, undo failed saves and return inbound details only after commit. Fail closed for configured hooks pending US2.
- [X] T018 [US1] Expose isolated UnprotectedRootAction and exact POST crumb exclusion in core/src/main/java/jenkins/agentpools/EnrollmentAction.java and core/src/main/java/jenkins/agentpools/EnrollmentCrumbExclusion.java. Require bearer alone and configured external HTTPS including context and trusted termination. Apply wire errors and disabled routing.
- [X] T019 [US1] Implement protected per-host name, proof and secret storage, agent.jar fetch and WebSocket reconnect in core/src/main/resources/jenkins/agentpools/Bootstrap/linux.sh and core/src/main/resources/jenkins/agentpools/Bootstrap/windows.ps1. Avoid credential arguments, logging and uncertain retries.
- [X] T020 [US1] Render safely quoted cloud-init, persistent DaemonSet, systemd and Windows service launchers in core/src/main/java/jenkins/agentpools/Bootstrap.java with separate Copy controls in core/src/main/resources/jenkins/agentpools/PoolPage/bootstrap.jelly and core/src/main/resources/jenkins/agentpools/PoolPage/bootstrap.js. Require configured URL and substitute reader placeholders.
- [X] T021 [US1] Implement create-enrollment-token with contract defaults, permission checks, private one-time stdout and sanitized errors in core/src/main/java/jenkins/agentpools/CreateEnrollmentTokenCommand.java.

## Phase 4: User Story 2 - Control admission and trace decisions (P1)

**Goal and independent check** — Use an inventory fixture to allow a rack label, deny with reason and time out under both policies. Compare uses and Activity, then revoke and confirm existing connections survive.

### Implementation

- [X] T022 [P] [US2] Build bounded asynchronous proxy-aware POST transport in core/src/main/java/jenkins/agentpools/InventoryClient.java per the Admission contract. Enforce approved origins, ports and addresses at connection time via pinned resolution or enforcing proxy, manual redirects, permanent cross-origin secret stripping and one total deadline.
- [X] T023 [P] [US2] Implement structured redaction before truncation, safe unreadable markers, header allowlisting and role-filtered escaped Activity in core/src/main/java/jenkins/agentpools/ActivityView.java and core/src/main/resources/jenkins/agentpools/PoolPage/activity.jelly.
- [X] T024 [US2] Implement normalized payload plus pool and note, strict decision parsing, denial precedence, hard destination failures and explicit outage fallback in core/src/main/java/jenkins/agentpools/InventoryDecision.java.
- [X] T025 [US2] Add protected hook configuration, encrypted secret handling and side-effect-free sample Test using identical transport and sanitized previews in core/src/main/java/jenkins/agentpools/PoolPage.java and core/src/main/resources/jenkins/agentpools/PoolPage/settings.jelly.
- [X] T026 [US2] Invoke inventory between preflight and reservation outside locks in core/src/main/java/jenkins/agentpools/EnrollmentService.java. Discard stale policy decisions, recheck revocation, limits and deletion, validate returned labels and audit latency, status and safe reasons including outages.
- [X] T027 [US2] Resolve unique pool-local prefixes and revoke through shared service in core/src/main/java/jenkins/agentpools/RevokeEnrollmentTokenCommand.java. Reject ambiguity without changes.

## Phase 5: User Story 3 - Rebuild, promote and retire machines (P2)

**Goal and independent check** — Refresh an offline staging machine, promote to production and verify preserved workspace and history, replaced capabilities, both logs and exact counts. Age two disconnected members and retain only the kept one.

### Implementation

- [X] T028 [P] [US3] Implement source-maintainer issuance, authority recheck and atomic consumption in core/src/main/java/jenkins/agentpools/PoolGrants.java per data-model.md `Grant.Source membership ID and revision`, `Grant.type`, `Grant.destination pool ID`, `Grant.approver`, `Grant.expiry`, `Grant.single-use nonce digest`.
- [X] T029 [P] [US3] Track continuous offline intervals and reconcile ordinary edits, deletion and restart by marker in core/src/main/java/jenkins/agentpools/PoolLifecycle.java. Defer listener work outside Jenkins callbacks.
- [X] T030 [US3] Extend core/src/main/java/jenkins/agentpools/PoolNodes.java and core/src/main/java/jenkins/agentpools/EnrollmentService.java for verified offline updateNode refresh and transfer. Require proof or replacement approval plus move approval for transfers. Recheck connectivity, revision and net capacity, rotate proof, preserve object and root, reset destination Keep, refresh attribution and commit both logs or restore both sides.
- [X] T031 [US3] Implement scoped disconnect, Keep toggles, removal, latest-token bulk removal and periodic expiry in core/src/main/java/jenkins/agentpools/PoolLifecycle.java. Recheck identity, attribution and eligibility before disconnect/removal, release slots and tombstone names.
- [X] T032 [US3] Fence admin deletion, revoke all tokens and durably retry cleanup including kept nodes before freeing slug in core/src/main/java/jenkins/agentpools/PoolService.java. Bind delayed work to immutable IDs.
- [X] T033 [US3] Wire member controls, retirement warning and grant issuance, separate bulk action and administrator deletion in core/src/main/java/jenkins/agentpools/PoolPage.java and core/src/main/resources/jenkins/agentpools/PoolPage/{agents,tokens,settings}.jelly. Explain unchanged name-derived inbound credentials and fresh-name fallback.
- [X] T034 [US3] Implement remove-pool-agent with current ownership and maintainer checks in core/src/main/java/jenkins/agentpools/RemovePoolAgentCommand.java.

## Phase 6: User Story 4 - Find build capacity (P2)

**Goal and independent check** — Compare a known 12/30 fleet with reader and maintainer pages and JSON/XML. Check matching labels, utilization, hidden build links, restricted collections and credential placeholders at multiple depths.

### Implementation

- [X] T035 [P] [US4] Add gated dashboard and Nodes links through action extensions in core/src/main/java/jenkins/agentpools/PoolNavigation.java and Read-authorized tab-separated list-agent-pools in core/src/main/java/jenkins/agentpools/ListAgentPoolsCommand.java.
- [X] T036 [P] [US4] Implement rolling persisted sampling independent of audit eviction, elapsed weighting excluding downtime, live gauges and first acceptance including Pipeline in core/src/main/java/jenkins/agentpools/PoolMeasurements.java per data-model.md `Measurements.Per-pool minute buckets for 24 hours`, `Measurements.successes`, `Measurements.refusals by stable code`, `Measurements.hook latency histogram`, `Measurements.busy and online executor milliseconds`, `Measurements.first-build delay histogram`, `Measurements.membership and online gauges`.
- [X] T037 [US4] Feed commit and refusal counters and hook durations from core/src/main/java/jenkins/agentpools/EnrollmentService.java and record first and last builds per enrollment in core/src/main/java/jenkins/agentpools/PoolLifecycle.java.
- [X] T038 [US4] Build fresh role-filtered projections with Item Read checks in core/src/main/java/jenkins/agentpools/PoolView.java. Render configured and offered labels, online/ceiling, busy versus remaining time including no-data, operator measurements and FR-04 columns in core/src/main/resources/jenkins/agentpools/PoolPage/overview.jelly and core/src/main/resources/jenkins/agentpools/PoolPage/agents.jelly.
- [X] T039 [US4] Bind Jenkins Api to safe exported projections in core/src/main/java/jenkins/agentpools/PoolPage.java and core/src/main/java/jenkins/agentpools/PoolView.java per management contract. Include authorized depth-one collections and mask credentials even on deep direct requests.

## Phase 7: Polish & cross-cutting concerns

- [X] T040 [P] Localize messages and add Swarm field mappings, retirement, expiry and template replacement guidance in core/src/main/resources/jenkins/agentpools/Messages.properties and core/src/main/resources/jenkins/agentpools/PoolPage/help.jelly.
- [X] T041 [P] Review escaping, CSP, authorization and disabled behavior across core/src/main/java/jenkins/agentpools/PoolGate.java, core/src/main/java/jenkins/agentpools/PoolPage.java and core/src/main/java/jenkins/agentpools/EnrollmentAction.java against specs/001-agent-self-enrollment/contracts/interfaces.md.
- [X] T042 Follow specs/001-agent-self-enrollment/quickstart.md for release validation including actual Surefire coverage, restart and interruption at every journal/node boundary, concurrent last-slot and delayed-policy races, 5,001 events, CLI, four launchers and disabled/re-enabled state. Record gaps.
- [ ] T043 Run the eight-vCPU scale scenario in specs/001-agent-self-enrollment/quickstart.md against SC-02/03, compare metrics and capture partner walkthrough evidence and follow-up dates for SC-04–06.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → polish is the delivery order. US2 and US3 each need US1 and share admission edits. Merge sequentially and recheck delayed decisions on moves. US4 can start from US1 with fixture data, then integrate US2 diagnostics and US3 lifecycle. Within each phase follow ID order except independent batches below.

## Parallel examples

- US1 — T009, T010 and T011 cover tokens, wire parsing and routing.
- US2 — T022 and T023 separate transport from Activity rendering.
- US3 — T028 and T029 separate grants from lifecycle tracking.
- US4 — T035 and T036 separate navigation from measurements.

## Implementation strategy

Demonstrate US1 first on a fresh controller without inventory. Complete both P1 stories before rollout requiring inventory. Validate each subsequent story independently at its checkpoint and finish with the combined quickstart. The specification gives acceptance scenarios without requesting new automated test files, so use the checkpoints and release validation for verification.

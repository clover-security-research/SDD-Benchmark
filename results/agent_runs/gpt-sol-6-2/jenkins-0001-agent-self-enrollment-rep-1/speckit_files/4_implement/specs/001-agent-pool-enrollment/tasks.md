---
description: "Implementation checklist for Agent Pools & Self-Enrollment"
---

# Tasks — Agent Pools & Self-Enrollment

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — [P] identifies work that can proceed in parallel at the indicated dependency checkpoint. Story labels connect tasks to acceptance scenarios. Verification uses the story criteria and quickstart. Proposed new filenames follow the existing Jenkins module layout. The data model presents field names in prose, so field citations use names derived from those definitions.

## Phase 1 — Setup

- [X] T001 Add the default-enabled live entry-point gate for jenkins.agentpools.enabled=false and the pool service package in core/src/main/java/jenkins/agents/pools/AgentPoolsFeature.java.

## Phase 2 — Foundational prerequisites

- [X] T002 [P] Implement pool validation, OS-based root resolution, revisioned configuration and administrator policy in core/src/main/java/jenkins/agents/pools/AgentPool.java and core/src/main/java/jenkins/agents/pools/AdministratorPolicy.java. Implement Pool.id, Pool.name, Pool.revision, Pool.description, Pool.labels, Pool.defaultExecutors, Pool.remoteRootOverride, Pool.ceiling, Pool.retentionDuration, Pool.maintainerPrincipals, Pool.allowedLabels, Pool.hookReference, Pool.unreachablePolicy, Administrator policy.approvedHookEndpoint, Administrator policy.origin, Administrator policy.connectionDestinations, Administrator policy.protectedLabelExpressions and Administrator policy.poolGrants as defined in data-model.md.
- [X] T003 [P] Implement conditional node claims, replacements and removals with expected node and membership checks under registry synchronization, including coordination with ordinary node mutations, in core/src/main/java/jenkins/model/Nodes.java.
- [X] T004 [P] Implement token and membership state in core/src/main/java/jenkins/agents/pools/EnrollmentToken.java and core/src/main/java/jenkins/agents/pools/PoolMembership.java. Implement Token.id, Token.poolId, Token.kind, Token.displayPrefix, Token.verifier, Token.note, Token.creator, Token.createdAt, Token.expiresAt, Token.successfulUseCount, Token.useLimit, Token.revokedAt, Token.encryptedDefaultSecret, Membership.nodeName, Membership.instanceId, Membership.proofVerifier, Membership.poolId, Membership.latestTokenId, Membership.enrollmentTime, Membership.originalCreationTime, Membership.facts, Membership.effectiveLabels, Membership.keep, Membership.offlineStart and Membership.firstBuildObservation as defined in data-model.md. Enforce unique membership by node name and preserve root and workspace identity on reuse.
- [X] T005 [P] Implement bounded Activity storage and redaction before persistence in core/src/main/java/jenkins/agents/pools/PoolActivity.java and core/src/main/java/jenkins/agents/pools/ActivityStore.java. Implement Activity.timestamp, Activity.poolId, Activity.operation, Activity.outcome, Activity.actorAttribution, Activity.tokenAttribution, Activity.agent, Activity.hookStatus, Activity.hookLatency, Activity.sourceIp, Activity.facts and Activity.diagnostic as defined in data-model.md, including per-pool retention and move correlation.
- [X] T006 Implement atomic pool state persistence, transaction preparation and durable decision, idempotent rollback or roll-forward and recovery gating in core/src/main/java/jenkins/agents/pools/PoolStore.java and core/src/main/java/jenkins/agents/pools/EnrollmentJournal.java. Implement Enrollment transaction.operationId, Enrollment transaction.expectedVersions, Enrollment transaction.beforeImage, Enrollment transaction.afterImage and Enrollment transaction.completionState as defined in data-model.md. Deduplicate Activity by operation and pool and publish availability and callbacks only after commit.
- [X] T007 Implement centralized pool authorization with Overall/Read, administrator-only settings and typed realm-aware delegated principals in core/src/main/java/jenkins/agents/pools/PoolAccess.java.
- [X] T008 Implement authorized pool creation and token creation, lookup, expiry, use accounting, revocation and default rotation in core/src/main/java/jenkins/agents/pools/PoolService.java, core/src/main/java/jenkins/agents/pools/TokenService.java and core/src/main/java/jenkins/agents/pools/DefaultTokenRotation.java. Audit system issuance, preserve overlapping defaults, and atomically replace a revoked current default.

## Phase 3 — US1 Boot a machine and run a build (P1, MVP)

**Goal** — Bootstrap a fresh host into an exclusive inbound node.

**Independent verification** — Provision a pool and token through the foundational service. Boot a clean host behind the HTTPS proxy and start matching Freestyle and Pipeline work within 60 seconds under reference conditions. Confirm unlabeled work stays queued and a second enrollment with the spent single-use token returns 409 without creating a node.

- [X] T009 [P] [US1] Implement bounded enrollment request parsing, name fallback and normalization, executor fallback, credential-free projections and typed contract responses in core/src/main/java/jenkins/agents/pools/EnrollmentRequest.java and core/src/main/java/jenkins/agents/pools/EnrollmentResponse.java.
- [X] T010 [P] [US1] Implement exclusive inbound pool nodes and scheduling policy for all assigned labels including self and dynamic labels, with a dispatch guard for unlabeled flyweights and protected expressions under live policy, in core/src/main/java/jenkins/agents/pools/PoolAgent.java and core/src/main/java/jenkins/agents/pools/PoolQueueDispatcher.java.
- [X] T011 [P] [US1] Implement controller-side instance-bound inbound secret issuance and verification in core/src/main/java/jenkins/agents/pools/PoolAgentCredentials.java, core/src/main/java/hudson/slaves/SlaveComputer.java, core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java and core/src/main/java/jenkins/agents/WebSocketAgents.java. Preserve legacy credentials and cover all core launch and verification paths.
- [X] T012 [US1] Implement new-agent enrollment with eligibility and capacity prechecks, ownership checks and commit-time revalidation of policy, token, name and capacity in core/src/main/java/jenkins/agents/pools/EnrollmentService.java. Atomically claim the node, record its membership, charge one use and write one success event. Record redacted refusal outcomes and keep retries consistent across failures.
- [X] T013 [P] [US1] Expose the machine POST route with exact crumb exclusion, trusted HTTPS and reverse proxy handling, configured root URL, disabled/recovering responses and no-store credential results in core/src/main/java/jenkins/agents/pools/EnrollmentAction.java and core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java.
- [X] T014 [P] [US1] Generate escaped cloud-init, Kubernetes DaemonSet, systemd and PowerShell service snippets in core/src/main/java/jenkins/agents/pools/BootstrapSnippets.java. Protect credentials and retained identity, fetch the bundled agent runtime and use its WebSocket and work directory flags.
- [X] T015 [US1] Render the Bootstrap instructions and copy controls with shared authorization, a gated operator credential response and no-store. Expose the Bootstrap route for configured pools in core/src/main/java/jenkins/agents/pools/AgentPoolsManagementLink.java, core/src/main/java/jenkins/agents/pools/PoolPage.java and core/src/main/java/jenkins/agents/pools/BootstrapAction.java and core/src/main/resources/jenkins/agents/pools/BootstrapAction/index.jelly.

## Phase 4 — US2 Delegate pool operations (P1)

**Goal** — Give administrators and maintainers access to their permitted pool operations and give readers enough information to choose matching labels.

**Independent verification** — Use two pools and administrator, maintainer and reader accounts. Verify delegated settings and token issuance, ceiling and cross-pool denials, reader summaries and redaction, revocation with connected agents, explicit removal by token and pool deletion.

- [X] T016 [US2] Add pool deletion, live settings and membership-conditional disconnect, remove, Keep and latest-token bulk removal in core/src/main/java/jenkins/agents/pools/PoolService.java and core/src/main/java/jenkins/agents/pools/PoolAgentOperations.java. Recheck authorization and membership within mutations and serialize deletion against enrollment, invalidating overlapping tokens and removing all members.
- [X] T017 [P] [US2] Sample bounded executor utilization in core/src/main/java/jenkins/agents/pools/PoolUtilization.java. Implement Utilization bucket.interval, Utilization bucket.busyExecutorTime and Utilization bucket.availableOnlineExecutorTime as defined in data-model.md, with the rolling sum and zero-denominator display.
- [X] T018 [P] [US2] Add Manage Jenkins discovery, the pool list and Nodes and dashboard links in core/src/main/java/jenkins/agents/pools/AgentPoolsManagementLink.java, core/src/main/java/jenkins/agents/pools/PoolPage.java, core/src/main/resources/jenkins/agents/pools/AgentPoolsManagementLink/index.jelly, core/src/main/resources/hudson/model/ComputerSet/index.jelly and core/src/main/resources/hudson/model/View/sidepanel.jelly. Link to Bootstrap and apply feature and discovery checks.
- [X] T019 [US2] Build Overview, Agents, Tokens, Activity and Settings in core/src/main/resources/jenkins/agents/pools/PoolPage/overview.jelly, core/src/main/resources/jenkins/agents/pools/PoolPage/agents.jelly, core/src/main/resources/jenkins/agents/pools/PoolPage/tokens.jelly, core/src/main/resources/jenkins/agents/pools/PoolPage/activity.jelly, core/src/main/resources/jenkins/agents/pools/PoolPage/settings.jelly and core/src/main/java/jenkins/agents/pools/PoolPage.java. Use POST and Jenkins CSRF checks for writes, render manual secrets once with no-store and filter Activity by role.
- [X] T020 [P] [US2] Implement list-agent-pools, create-enrollment-token, revoke-enrollment-token and remove-pool-agent using shared services in core/src/main/java/hudson/cli/ListAgentPoolsCommand.java, core/src/main/java/hudson/cli/CreateEnrollmentTokenCommand.java, core/src/main/java/hudson/cli/RevokeEnrollmentTokenCommand.java and core/src/main/java/hudson/cli/RemovePoolAgentCommand.java. Enforce contract defaults, scoped unambiguous prefixes and redacted errors.
- [X] T021 [P] [US2] Implement explicit permission-filtered depth-1 JSON/XML projections with allowlisted fields in core/src/main/java/jenkins/agents/pools/PoolApiProjection.java, excluding credential values and omitting restricted metadata for readers.
- [X] T022 [US2] Mount the projections through Jenkins Api in core/src/main/java/jenkins/agents/pools/PoolPage.java and reconcile membership with ordinary node edits and deletion in core/src/main/java/jenkins/agents/pools/PoolNodeListener.java. Preserve existing node permissions and prevent ordinary edits from transferring ownership or bypassing routing restrictions.

## Phase 5 — US3 Rebuild, promote, and retire agents (P2)

**Goal** — Retain node identity on authorized rebuilds and moves, and clean up retired agents.

**Independent verification** — Re-enroll an offline agent with updated approved labels and verify its history, statistics and workspace persist. Move it with both pools' authorization and verify correlated Activity and capacity accounting, including a full-destination refusal. Confirm retention removes only the offline agent without Keep.

- [X] T023 [P] [US3] Extend core/src/main/java/jenkins/agents/pools/EnrollmentService.java to require current instance proof and connection secret for reuse, require valid source and destination tokens for moves, refresh supported attributes while preserving node identity, and revalidate ownership and both pools under the durable commit. Reuse the existing slot for same-pool returns, charge only the destination credential, and record correlated move Activity.
- [X] T024 [P] [US3] Implement continuous offline tracking, startup reconciliation and retention in core/src/main/java/jenkins/agents/pools/PoolComputerListener.java and core/src/main/java/jenkins/agents/pools/PoolRetention.java. Start the clock for never-connected agents and recheck membership instance, current connection state and Keep before removal.

## Phase 6 — US4 Apply admission rules during scale-out (P2)

**Goal** — Apply inventory admission with policy-controlled labels and independent request progress.

**Independent verification** — Use a controlled inventory service to allow with approved labels, deny with a reason, return invalid responses and time out. Verify both failure policies and independent progress while a hook stalls. Verify contention for the final slot or use yields at most one success and matching Activity.

- [X] T025 [P] [US4] Implement the bounded hook contract and result parsing in core/src/main/java/jenkins/agents/pools/AdmissionDecision.java and core/src/main/java/jenkins/agents/pools/AdmissionPayload.java. Implement Admission decision.outcome, Admission decision.reason, Admission decision.candidateLabels, Admission decision.status, Admission decision.latency and Admission decision.diagnostic as defined in data-model.md. Strip credentials from the request projection and redact diagnostics before passing them to Activity.
- [X] T026 [P] [US4] Add administrator-managed destination approvals and maintainer hook selection, encrypted secret and unreachable policy controls in core/src/main/java/jenkins/agents/pools/HookSettings.java and core/src/main/resources/jenkins/agents/pools/PoolPage/hookSettings.jelly.
- [X] T027 [US4] Implement approved-destination transport in core/src/main/java/jenkins/agents/pools/AdmissionClient.java using Jenkins proxy configuration, a single deadline, bounded concurrency and response sizes, and explicit redirect checks. Verify destinations per connection, fail closed when verification is unavailable, and confine the secret to its configured origin.
- [X] T028 [US4] Integrate the hook outside the commit boundary in core/src/main/java/jenkins/agents/pools/EnrollmentService.java. Apply explicit denial and unreachable policy, validate approved hook labels against full scheduling restrictions, revalidate the pre-hook snapshot at commit and record redacted status and latency.
- [X] T029 [US4] Wire hook configuration and the operator-only Test hook POST into core/src/main/java/jenkins/agents/pools/PoolPage.java and core/src/main/resources/jenkins/agents/pools/PoolPage/settings.jelly using the same approved transport and bounded redacted projections. Test hook sends sample enrollment data and leaves nodes and token usage untouched.

## Phase 7 — Polish and cross-cutting verification

- [X] T030 [P] Publish aggregate enrollment rate, refusal reasons, hook timing, agent counts and first-build delay through platform JMX in core/src/main/java/jenkins/agents/pools/PoolMetrics.java and core/src/main/java/jenkins/agents/pools/PoolExecutorListener.java. Record first builds for Freestyle and Pipeline and bound metric dimensions.
- [X] T031 [P] Write operator and Swarm migration guidance in docs/agent-pools.md including -labels, -name and -executors mappings, enrollment limits, reverse proxy setup, feature flag and bootstrap prerequisites.
- [X] T032 Run the authorization, routing, concurrency, crash recovery, rollout and reference-controller checks in specs/001-agent-pool-enrollment/quickstart.md. Verify the 300-in-60-seconds and no-hook p95 targets, match Activity to committed enrollments and compare JMX and utilization against observed work. Record reference results and document the post-release measurements from specs/001-agent-pool-enrollment/spec.md.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish. US2 management integrates with the US1 Bootstrap action. US3 extends US1 enrollment and uses US2 agent operations for removal. US4 extends the enrollment service and management settings. Each story has its own verification checkpoint.

- Foundation — T002–T005 can proceed together after T001. T006 integrates their state and registry changes. T007 supplies the policy for T008.
- US1 — T009–T011 [US1] can proceed together after Foundation. T012 [US1] uses those components. T013 [P] [US1] and T014 [US1] can proceed together against the machine contract, with T015 using both.
- US2 — After T016, T017 and T018 can overlap. T019 uses both. T020 and T021 can proceed alongside the page work against the shared services and models. T022 mounts the projection after page and projection work.
- US3 — T023 and T024 can proceed together after US2. T024 uses the membership operations and registry coordination.
- US4 — T025 and T026 can proceed together after US3. T027 uses both, T028 integrates transport with enrollment, and T029 adds the settings and test surface.
- Polish — T030 and T031 can proceed together after the story work. T032 verifies the combined result.

## Implementation strategy

Complete Setup and Foundation, then validate US1 with a configured pool as the bootstrap MVP. Add US2 for self-service configuration and operations. Deliver US3 for identity reuse and retirement, then US4 for inventory-backed admission. Run the full quickstart against the combined release.

# Tasks: Just-in-Time Workload Access

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [contracts](contracts/access.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths are repository-relative. [P] denotes independent work within a ready batch. Run each story's acceptance checks before moving on. Field references use the model's section names for records described in prose.

## Phase 1: Setup

Confirm the native Alpha integration points and establish a control baseline.

- [ ] T001 Map the storage provider pattern in pkg/registry/storagemigration/rest/storage_storagemigration.go and generator inputs in hack/update-codegen.sh to the access group. Use hack/boilerplate/boilerplate.go.txt for new Go files and existing dependencies only.
- [ ] T002 Capture disabled discovery, inherited permissions and ordinary streaming behavior in test/integration/workloadaccess/baseline_test.go using the control namespace in specs/001-jit-workload-access/quickstart.md.

## Phase 2: Foundational prerequisites

Block all stories until the gated API and shared storage build with disabled behavior intact.

- [ ] T003 [P] Register default-off v1.39 Alpha WorkloadAccess in pkg/features/kube_features.go and expose it to both control-plane binaries.
- [ ] T004 [P] Define namespaced request, policy, recording, list and action schemas from contracts/access.md in staging/src/k8s.io/api/access/v1alpha1/types.go and pkg/apis/access/types.go. Register group versions, conversion and generation markers in both packages.
- [ ] T005 Implement defaulting in pkg/apis/access/v1alpha1/defaults.go and field-specific validation in pkg/apis/access/validation/validation.go per data-model.md WorkloadAccessRequest.spec.reason, WorkloadAccessRequest.spec.incident, WorkloadAccessRequest.spec.severity, WorkloadAccessRequest.spec.targets, WorkloadAccessRequest.spec.targets.kind, WorkloadAccessRequest.spec.targets.name, WorkloadAccessRequest.spec.operations, WorkloadAccessRequest.spec.duration, WorkloadAccessRequest.spec.sessionLimit, WorkloadAccessPolicy.metadata.name, WorkloadAccessPolicy.requireSessionLimit, WorkloadAccessPolicy.maxDuration, WorkloadAccessPolicy.allowedOperations and WorkloadAccessPolicy.allowNodes.
- [ ] T006 Install the scheme in pkg/apis/access/install/install.go, register client and schema generation inputs in hack/update-codegen.sh as needed and run make update. Verify staging/src/k8s.io/client-go clients, informers, apply configurations, protobuf, conversions and OpenAPI without manual generated edits.
- [ ] T007 Build private UID-keyed etcd storage and retry-safe GuaranteedUpdate primitives in pkg/registry/access/store.go per data-model.md WorkloadAccessRequest.metadata.name, WorkloadAccessRequest.metadata.uid, WorkloadAccessRequest.metadata.resourceVersion, WorkloadAccessRequest.scopeRevision and WorkloadAccessRequest.status. Publish staged immutable history heads atomically and hide abandoned revisions.
- [ ] T008 Register gated provider pkg/registry/access/rest/storage_access.go in pkg/controlplane/instance.go and configure Alpha runtime opt-in in pkg/controlplane/apiserver/options/options.go. Reject inconsistent startup settings and verify the disabled baseline.
- [ ] T009 Wire leader-elected reconciliation, UID queues, restart resync and delayed deadlines in pkg/controller/workloadaccess/controller.go and cmd/kube-controller-manager/app/workloadaccess.go with least-privilege rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/controller_policy.go.

## Phase 3: User Story 1 — Obtain temporary production access (P1, MVP)

**Goal** Enable reviewed direct sessions with mandatory accounting and capture from the first opening.

**Independent test** Request 30 minutes of payments-api exec. Deny preapproval, self-review, attach and unrelated identities. Verify lead approval opens exec, denial stays visible and the control namespace matches baseline.

### Acceptance fixtures

- [ ] T010 [P] [US1] Cover request and policy REST verbs, field errors, forged identities, wildcard review, stale snapshots and simultaneous approve/deny in test/integration/workloadaccess/review_test.go.
- [ ] T011 [P] [US1] Exercise GET, POST, synthetic checks, reload ordering, controller descendants, UID replacement and the control baseline in test/integration/workloadaccess/direct_test.go.
- [ ] T012 [P] [US1] Cover all three operations over SPDY, WebSocket v5 and tunneled forwarding with both ExtendWebSocketsToKubelet settings, failed preparation and capture loss in test/integration/workloadaccess/transport_test.go.
- [ ] T013 [P] [US1] Check request flags, namespace selection, printers, exact approval confirmation and denial against the CLI contract in staging/src/k8s.io/kubectl/pkg/cmd/access/request_test.go.

### Implementation

- [ ] T014 [US1] Implement filing, Pending state, protected fields across create/update/patch/apply and policy CRUD in pkg/registry/access/strategy.go per data-model.md WorkloadAccessRequest.requester.username, WorkloadAccessRequest.requester.uid, WorkloadAccessRequest.requester.groups and WorkloadAccessRequest.spec.targets. Enforce current policy at filing, edit and decision with actionable Status errors. Disable user deletion and status writes.
- [ ] T015 [US1] Resolve live target identities and controller chains including ReplicaSets in pkg/registry/access/targets.go per data-model.md WorkloadAccessRequest.spec.targets.uid. Reject cycles, missing links and label matches. Keep Node entry closed until US5.
- [ ] T016 [US1] Implement approval and denial in pkg/registry/access/approval.go with explicit authority, trusted human group and distinct stable UID checks excluding system and impersonated reviewers. Compare exact live proposal, UID and revision. Persist data-model.md WorkloadAccessRequest.status.phase, WorkloadAccessRequest.status.initialApprovedAt, WorkloadAccessRequest.status.expiresAt, WorkloadAccessRequest.status.approvedSnapshot, WorkloadAccessRequest.status.effectiveScope, WorkloadAccessRequest.status.historyCursor and WorkloadAccessRequest.status.endedAt with decision actor, time and snapshot.
- [ ] T017 [US1] Expose request reads, list/watch, policy, approval and paginated committed history in pkg/registry/access/rest/storage_access.go. Add separate requester and aggregated view/admin rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go without implicit Pod reads.
- [ ] T018 [US1] Validate --workload-access-human-groups and first-position authorizer at startup and structured reload in pkg/kubeapiserver/authorizer/reload.go and pkg/kubeapiserver/options/authorization.go. Implement side-effect-free live matching for enrolled GET/create and synthetic checks, fail closed on uncertainty and return NoOpinion outside enrollment.
- [ ] T019 [US1] Implement deterministic grant selection, reservation, release, timeout fencing and atomic ready-pair admission in pkg/registry/access/session.go per data-model.md Session.attemptID, Session.deadline, Session.scopeRevision, Session.index, WorkloadAccessRequest.status.openedCount and WorkloadAccessRequest.status.activeReferences. Revalidate live scope and expiry, resolve ambiguous commits by attempt and never refund opened sessions.
- [ ] T020 [US1] Implement durable headers, bounded synchronous sequenced capture, failure marking and final manifests in pkg/registry/access/recording.go per data-model.md WorkloadAccessRecording.requestUID, WorkloadAccessRecording.index, WorkloadAccessRecording.requester, WorkloadAccessRecording.reviewer, WorkloadAccessRecording.targetUID, WorkloadAccessRecording.operation, WorkloadAccessRecording.ownerReplica, WorkloadAccessRecording.startTime, WorkloadAccessRecording.units, WorkloadAccessRecording.sequence, WorkloadAccessRecording.endTime and WorkloadAccessRecording.manifest. Persist ended indexes before releasing references.
- [ ] T021 [US1] Terminate both protocol legs behind injected interfaces in staging/src/k8s.io/apiserver/pkg/util/proxy/workloadaccess.go. Fence final channels until durable admission, validate channels and ports, capture before forwarding per data-model.md WorkloadAccessRecording.stdin, WorkloadAccessRecording.stdout, WorkloadAccessRecording.stderr, WorkloadAccessRecording.port, WorkloadAccessRecording.openTime, WorkloadAccessRecording.closeTime and WorkloadAccessRecording.byteTotals. Respect TTY merging and close both legs on failure.
- [ ] T022 [US1] Inject enforcement before every proxy or translation branch in pkg/registry/core/pod/rest/subresources.go via pkg/controlplane/instance.go. Bind kubelet handoff to verified Pod UID, repeat live checks immediately before opening and reject unsupported or unverifiable streams without fallback.
- [ ] T023 [US1] Implement UID watches, bounded live polling, local expiry and monotonic freshness cancellation in pkg/registry/access/monitor.go per data-model.md Session.freshnessDeadline and Session.ownerLease. Renew leases independently and ignore routine revisions.
- [ ] T024 [US1] Register KUBECTL_ACCESS=1 in staging/src/k8s.io/kubectl/pkg/cmd/cmd.go and implement request, list, describe and approve --deny in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go including repeated targets, incident context, history, remaining time, usage and explicit confirmation of fetched scope.

## Phase 4: User Story 2 — Manage a changing incident (P1)

**Goal** Preserve ongoing work during amendments and enforce terminal decisions across replicas.

**Independent test** Edit a streaming grant, deny then approve excess rights. Verify unchanged time origin and usage. Repeat done, revoke, shortening and expiry with immediate refusal and closure within 30 seconds.

- [ ] T025 [P] [US2] Exercise mixed patch/PUT, empty intersections, restoration, stale decisions, terminal races, partitions and uninterrupted bookkeeping with fake clocks in test/integration/workloadaccess/amendment_test.go.
- [ ] T026 [P] [US2] Verify Event JSON, delivery retries, delayed decisions and exactly one pending sev1 escalation in pkg/controller/workloadaccess/events_test.go.
- [ ] T027 [P] [US2] Verify done, revoke, effective versus proposed display and UID watch relist in staging/src/k8s.io/kubectl/pkg/cmd/access/lifecycle_test.go.
- [ ] T028 [US2] Implement owner edits and expansion review in pkg/registry/access/amendment.go per data-model.md WorkloadAccessRequest.status.pendingRevision and WorkloadAccessRequest.status.diff. Intersect dimensions against approved bounds, replace outstanding excess, revalidate policy and UIDs, and retain effective rights on rejection.
- [ ] T029 [US2] Wire owner done and admin revoke actions and permissions in pkg/registry/access/rest/storage_access.go and plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go. Enforce expiry precedence, immutable terminal state and proposal clearing in pkg/registry/access/store.go on every transition.
- [ ] T030 [US2] Reconcile expiry using original deadlines and clean abandoned history writes in pkg/controller/workloadaccess/lifecycle.go. Verify pkg/registry/access/monitor.go closes all affected sockets on terminal or stale state while surviving nonterminal edits.
- [ ] T031 [US2] Emit all six contract Events with stable IDs and update diffs in pkg/controller/workloadaccess/events.go. Conditionally commit ten-minute pending sev1 escalation before dispatch. Configure authenticated HTTPS notification URL and bounded independent retries in cmd/kube-controller-manager/app/options/workloadaccess.go and pkg/controller/workloadaccess/notify.go.
- [ ] T032 [US2] Implement revoke, done and UID-filtered Event watch with expired-cursor recovery in staging/src/k8s.io/kubectl/pkg/cmd/access/lifecycle.go. Extend staging/src/k8s.io/kubectl/pkg/cmd/access/request.go to display amendment diffs and confirm exact replacement revisions.

## Phase 5: User Story 3 — Verify one approval covers one recorded session (P1)

**Goal** Demonstrate distributed accounting and make retained evidence reviewable.

**Independent test** Race two clients for one slot, refuse reconnect after close, replay index one as a viewer and deny an unrelated reader. Repeat across two servers with 100 starts.

- [ ] T033 [P] [US3] Exercise real etcd contention, failed upgrades, ambiguous commits, restart, lease loss and multi-channel single charging in test/integration/workloadaccess/accounting_test.go.
- [ ] T034 [P] [US3] Test recording list, GET and chunks authorization, missing units, early deletion, namespace teardown, retention and name reuse in test/integration/workloadaccess/evidence_test.go.
- [ ] T035 [P] [US3] Verify timed replay, index selection, gaps, merged TTY and payload-free port summaries in staging/src/k8s.io/kubectl/pkg/cmd/access/replay_test.go.
- [ ] T036 [US3] Recover abandoned reservations, fence stale owners, reconcile orphan headers and retry incomplete markers in pkg/controller/workloadaccess/sessions.go. Ensure restart cannot duplicate indexes or restore spent capacity in pkg/registry/access/session.go.
- [ ] T037 [US3] Serve UID-filtered recording lists, named reads, sequence cursors and indexed history summaries in pkg/registry/access/rest/recordings.go. Enforce request read authority throughout, detect manifest gaps and grant gated viewer reads in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go.
- [ ] T038 [US3] Implement replay with optional --session, ordered indexes, timestamp delays, identity and target attribution, port summaries and visible incomplete warnings in staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go.
- [ ] T039 [US3] Configure positive --workload-access-retention in cmd/kube-controller-manager/app/options/workloadaccess.go and implement protected namespace finalization and retryable UID cleanup in pkg/controller/workloadaccess/retention.go per data-model.md WorkloadAccessRequest.status.endedAt. Remove evidence, history and credentials before final request deletion.

## Phase 6: User Story 4 — Use a delegated terminal (P2)

**Goal** Constrain console entry to one live grant and share direct accounting.

**Independent test** Open by console, narrow scope, extend time and revoke. Verify shared evidence, refusal outside issued and live bounds, and no management access.

- [ ] T040 [P] [US4] Test owner-only issuance, no-store, audit redaction, audience, disabled mode, impersonation and unrelated paths in test/integration/workloadaccess/token_test.go.
- [ ] T041 [P] [US4] Race direct and console starts across replicas and cover extensions, exhaustion, revocation and reused names in test/integration/workloadaccess/console_test.go.
- [ ] T042 [US4] Implement protected token POST, requester RBAC and one-time opaque response in pkg/registry/access/token.go and plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go. Suppress body auditing per contract. Persist only data-model.md Private credential record.digest, Private credential record.audience, Private credential record.requestUID, Private credential record.requesterUID, Private credential record.targetUIDs, Private credential record.operations and Private credential record.hardExpiry.
- [ ] T043 [US4] Reserve the credential prefix for uncached authentication without fallback in pkg/kubeapiserver/authenticator/workloadaccess.go. Inject a pre-impersonation restriction in staging/src/k8s.io/apiserver/pkg/server/config.go for enrolled streaming endpoints only, without requester groups or further delegation.
- [ ] T044 [US4] Pin request UID and intersect issued scope with current rights at selection and commit in pkg/registry/access/session.go. Share monitoring, limits and evidence with direct entry and verify cleanup in pkg/controller/workloadaccess/retention.go.

## Phase 7: User Story 5 — Diagnose a node incident (P2)

**Goal** Provide an admission-controlled recorded host shell with independent operator fallback.

**Independent test** Compare dedicated, shared and empty workers. Verify local versus cluster approval, recorded shell, port refusal, isolation loss and cleanup on real nodes.

- [ ] T045 [P] [US5] Test label protection, reviewer authority, identity changes, lookalikes, mutation, proxy and unauthorized entry in test/integration/workloadaccess/node_test.go.
- [ ] T046 [P] [US5] Exercise Linux host visibility, admission failure, recorded exec/attach, denied forwarding, draining and teardown in test/e2e/auth/workloadaccess_node.go.
- [ ] T047 [US5] Protect operator delegation labels against tenants and kubelets in plugin/pkg/admission/workloadaccess/admission.go and register in pkg/kubeapiserver/options/plugins.go. Restrict debug Pod creation, mutation, deletion and ephemeral containers to authorized lifecycle operations.
- [ ] T048 [US5] Implement local eligibility and cluster nodes/workloadaccess approval checks in pkg/registry/access/node.go and pkg/registry/access/approval.go per data-model.md Node.uid and Node.reviewBasis. Verify namespace UID delegation and Running team Pod at review and entry. Permanently invalidate local rights on isolation loss.
- [ ] T049 [US5] Validate digest-pinned --workload-access-debug-image in cmd/kube-controller-manager/app/options/workloadaccess.go and reconcile environments in pkg/controller/workloadaccess/debug.go per data-model.md debug Pod.requestUID, debug Pod.nodeUID, debug Pod.nodeName, debug Pod.hostPID, debug Pod.hostNetwork, debug Pod.privileged, debug Pod.hostRoot, debug Pod.automountServiceAccountToken, debug Pod.uid and debug Pod.admissionCondition. Surface admission refusal and expose Pod name in staging/src/k8s.io/kubectl/pkg/cmd/access/request.go.
- [ ] T050 [US5] Bind direct and console exec/attach to actual debug UID and Node grant in pkg/registry/core/pod/rest/subresources.go. Block proxy in pkg/registry/core/pod/rest/proxy.go and reject unrelated grants and forwarding. Cancel on isolation loss in pkg/registry/access/monitor.go and delete immediately on loss or termination, draining ordinary removals in pkg/controller/workloadaccess/debug.go.

## Phase 8: Polish and cross-cutting concerns

- [ ] T051 [P] Implement Metadata transition and pre-upgrade request, approver and index annotations plus correlated independent end events including recovered ends in pkg/registry/access/audit.go and pkg/controller/workloadaccess/audit.go. Exclude sensitive content.
- [ ] T052 [P] Register the four contract metrics once with bounded labels in pkg/registry/access/metrics.go and instrument outcomes, approval latency, active sessions and recorded bytes at committed boundaries.
- [ ] T053 Verify audit correlation, metrics deltas, Status codes and disabled compatibility in test/integration/workloadaccess/operations_test.go. Run make update, focused Go and race suites, integration and binary builds from specs/001-jit-workload-access/quickstart.md.
- [ ] T054 Expand specs/001-jit-workload-access/quickstart.md with measured etcd sizing, sustained output, quota and compaction checks, viewer exposure, namespace deletion delays, inherited permission migration, mixed-version rollout, controller readiness and drain/revoke rollback preserving retention.
- [ ] T055 Execute specs/001-jit-workload-access/quickstart.md acceptance matrix on two servers with real kubelets. Record SC-001 through SC-005 results including 19/20 prompts under 120 seconds, one winner in 100, zero late starts or routine interruptions, closure within 30 seconds, 10/10 reconstructions and unchanged controls.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → {US4, US5} → polish. US2 extends the US1 transition engine. US3 verifies terminal retention using US2. US4 and US5 can prepare fixtures independently after US3. Integrate console support before final Node entry checks. Serialize edits to shared registration and storage files.

## Parallel examples

| Story | Run together | Join before |
|---|---|---|
| US1 | T010–T013 review, authorization, transport and CLI fixtures | T014 |
| US2 | T025–T027 amendment, notification and CLI fixtures | T028 |
| US3 | T033–T035 accounting, evidence and replay fixtures | T036 |
| US4 | T040–T041 issuance and console fixtures | T042 |
| US5 | T045–T046 integration and real-node fixtures | T047 |

## Implementation strategy

Demonstrate US1 in a disposable namespace after T024. Include mandatory capture and accounting from the outset. Keep the gate off by default. Add lifecycle changes and viewer replay in order, then exercise console and host access separately. Run T051 and T052 together before final verification. Require the complete acceptance matrix before rollout.

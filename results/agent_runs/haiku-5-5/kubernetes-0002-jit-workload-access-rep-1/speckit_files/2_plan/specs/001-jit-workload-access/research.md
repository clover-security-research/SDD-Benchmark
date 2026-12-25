# Phase 0 Research: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No clarification was available (no one could answer), so every open question below was resolved by a recorded decision. Each decision lists the spec requirements it serves and the Assumption it depends on. Assumptions marked **Conflict** in `spec.md` are carried through unchanged.

## Repository facts the decisions rely on

Verified in this checkout:

- **CSR approval** is RBAC, not per-object. `approve` on `certificates.k8s.io` `signers` (cluster-scoped, `ResourceName` = signer name) is what permits approval (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`). The approval endpoint is `ApprovalREST` in `pkg/registry/certificates/certificates/storage/storage.go`.
- **Pod subresources** `exec`, `attach`, `portforward` are `ExecREST`, `AttachREST`, `PortForwardREST` in `pkg/registry/core/pod/rest/subresources.go`. Streams are served by `newThrottledUpgradeAwareProxyHandler` and an optional WebSocket/v5 `translator` layer. `ensureAuthorizedForVerb` in `authorize.go` makes exec/attach/portforward always check `create` for compatibility.
- **Authorizer chain** is built in `pkg/kubeapiserver/authorizer/config.go` (modes in `pkg/kubeapiserver/authorizer/modes`).
- **Audit annotations** are added with `audit.AddAuditAnnotation(s)` in `staging/src/k8s.io/apiserver/pkg/audit/context.go`.
- **Closest alpha template**: the `lifecycle` group (`pkg/apis/lifecycle`, `pkg/registry/lifecycle`) holds the `EvictionRequest` alpha, gated by `EvictionRequestAPI` in `pkg/features/kube_features.go`. Its layout is the model for the new group.
- **Pod Security**: restricted-level checks live in `staging/src/k8s.io/pod-security-admission/policy/`. Namespace exemptions are configured in the admission configuration, not by the namespace label alone.
- **kubectl debug**: profiles (`general`, `baseline`, `restricted`, `netadmin`, `sysadmin`) are in `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go`. The `sysadmin` profile is the host-access baseline for node debug.
- **TokenRequest** `extra` claims are carried through `authentication/v1` `UserInfo.Extra`. The `ExtraInfo` mechanism is the route for binding a credential to a request.
- **Feature gates** are declared in `pkg/features/kube_features.go` with `defaultVersionedKubernetesFeatureGates`. The newest entries are `1.38`. The new gate uses `Version: 1.39`.

## R-01: Where the object lives

**Decision**: A new in-tree built-in group `workloadaccess.k8s.io/v1alpha1`, resource `workloadaccessrequests` (namespaced), with subresources `status`, `approval`, `credentials`, `sessions` (list, read-only), and `recordings` (read-only, per session).

**Rationale**: Enforcement needs the apiserver authorizer and the pod subresource path, which are in-tree. Requests, approvals and grants share one object, so FR-008 and FR-021 can be checked against one state. Following `lifecycle` keeps review and generation paths the same as an existing alpha.

**Serves**: FR-001 to FR-010, FR-021, FR-033.

**Alternatives considered**:
- **CRD plus admission webhook.** Rejected. A webhook cannot see or close an open stream and would make the apiserver's fail-closed behaviour depend on an external service (A3, FR-020).
- **Extend `certificates` or `rbac` objects.** Rejected. Mixes unrelated lifecycles and leaks into RBAC semantics that FR-041 forbids touching.

## R-02: How approval works (the "same mechanism as CSRs" rule)

**Decision**: Approval is an RBAC verb check: a user may approve a request in namespace `N` only if they hold `approve` on `workloadaccessrequests/approval` in `N` (a RoleBinding). This is the namespaced analogue of `approve` on `signers`. The approve and deny actions both use this check, and a denial is recorded with the denier's identity and reason.

**Rationale**: The CSR mechanism is an RBAC `approve` verb, so the same permission model keeps the operator's mental model and the existing tooling. It also satisfies "namespace admin cannot approve in another namespace" (FR-038, A15), because RoleBindings are per namespace.

**Serves**: FR-006, FR-009, FR-038.

**Alternatives considered**:
- **Approval by a plain `update` on the request.** Rejected. It does not separate requesters from approvers and would make FR-007 depend on identity comparison alone.
- **A custom approver list in the request.** Rejected. Duplicates RBAC and cannot be audited the same way.

## R-03: Self-approval and conflicting approvals

**Decision**: The approval handler compares the approver's UID and username against `spec` requester identity and rejects a match with `403` and a message that names the rule ("approver must differ from requester"). Two concurrent approvals are resolved by `resourceVersion` compare-and-swap: the loser gets `409 Conflict`.

**Rationale**: FR-007 and SC-005 need a rule that cannot be bypassed by the client. CAS is the existing apiserver mechanism and gives "exactly one approval" (edge case) without a new lock.

**Serves**: FR-007, SC-005, edge case "two approvers approve at once".

**Alternatives considered**: Distributed lock in the controller. Rejected because the apiserver already enforces CAS on every update.

## R-04: Grant and effective scope (narrow now, widen needs approval)

**Decision**: The object stores two things. `spec` is what the requester currently wants (targets, verbs, duration, session limit). `status.grant` is what a different user last approved (targets, verbs, duration, approver identity, approval time, and the `metadata.generation` it approved). The **effective grant** used for every decision is the intersection of `status.grant` and `spec`, with the end time `grant.approvedAt + min(grant.duration, spec.duration)`. Narrowing changes `spec` and takes effect at once. Widening changes `spec` past `status.grant`, which the intersection ignores until approval copies `spec` into `grant`.

**Rationale**: This implements FR-011 and FR-012 with no special cases. The effective grant cannot exceed what was approved, and narrowing cannot be stale. A single intersection function (`pkg/auth/workloadaccess/grant.go`) is shared by the authorizer and the controller, so they cannot disagree.

**Serves**: FR-011, FR-012, FR-013, FR-014, FR-021, A2.

**Alternatives considered**:
- **Separate pending object for widening.** Rejected. Two objects for one grant complicates the watch and the audit trail.
- **Re-approve on every change.** Rejected by A2 (narrowing must be immediate).

## R-05: Enforcement: JIT authorizer and the session gate

**Decision**: Two layers.

1. **JIT authorizer** (in the chain, behind the gate) returns `Allow` only for `create` or `get` on `pods/exec`, `pods/attach`, `pods/portforward` when an effective grant covers the pod with that verb, the namespace carries the JIT label, and the grant is not expired or revoked. It returns `NoOpinion` otherwise, so standing RBAC decides. It never denies, so it cannot break non-JIT namespaces (FR-040, SC-007).
2. **Session gate** in `ExecREST`, `AttachREST` and `PortForwardREST` `Connect`. This is a live read of the request from storage (not the watch cache), then recording is established, then the session counter is incremented with CAS, and only then is the stream admitted. Any failure refuses the session (fail closed).

**Rationale**: The authorizer alone uses a cache and could admit a session after revocation during cache lag (A3, SC-008). The live read at `Connect` closes that window for new sessions. The authorizer's only job is the standing-RBAC-independent grant.

**Serves**: FR-017, FR-018, FR-019, FR-021, FR-029, FR-040, A3, SC-002, SC-007, SC-008.

**Alternatives considered**:
- **Cache-only authorizer.** Rejected: cache lag can admit a revoked session (violates A3).
- **Live read on every authorization check.** Rejected: too costly for every pod request in a JIT namespace.
- **RBAC bindings per request.** Rejected: needs RBAC writes per approval and does not expire by itself (FR-022).

Note on verbs: `ensureAuthorizedForVerb` checks `create` for exec, attach and port-forward. The JIT authorizer accepts both `create` and `get` for those subresources so WebSocket clients are covered.

## R-06: Recording and replay

**Decision**: Recording is done in the pod subresource stream path, by a tee on the stream the proxy already carries. For `exec` and `attach` it captures stdin, stdout and stderr with millisecond offsets from session start, in a line-delimited format replayable with original timing. For `port-forward` it captures connection open and close, port and byte counts (FR-028). Chunks are at most 256 KiB and are stored in a dedicated etcd prefix as objects owned by the request. Each session has a cap (default 64 MiB). Hitting the cap ends the session and logs the failure on the request.

The recording is **established before** the stream is admitted (the first chunk write must succeed), which satisfies FR-029.

**Rationale**: The apiserver already sees every stream byte for exec, attach and port-forward, so there is no second data path. Storing chunks in etcd keeps Alpha inside the existing storage and backup story. The cap bounds etcd growth, and the object-store spill is out of scope (A13).

**Serves**: FR-027, FR-028, FR-029, FR-030, FR-031, A5, A13, A14.

**Alternatives considered**:
- **Kubelet-side recording.** Rejected: the kubelet cannot attribute the stream to the request, and the apiserver must record anyway for port-forward.
- **Object store now.** Rejected by A13 (Beta).
- **Unbounded recordings.** Rejected: unbounded etcd growth is a cluster-health risk and needs a stated cap.

**Risk, recorded**: Large recordings in etcd are a known operational concern. The 64 MiB cap and retention are the Alpha mitigation. The Beta plan must revisit storage.

## R-07: Revocation closes open sessions within 30 seconds

**Decision**: The apiserver keeps a **stream registry** keyed by request UID. Each admitted session registers its stream context and an observer for request state. The registry is driven by a watch on the request (not polled) and reconciled every 10 seconds against the live object. A revocation, done, or expiry event closes every registered stream for that request and records a `session end` event. The 30-second bound (FR-020, SC-004) covers the watch delay plus closure; the design target is under 5 seconds.

**Rationale**: A watch gives sub-second delivery in the normal case. The 10-second reconcile covers a dropped watch. Together they stay well inside 30 seconds, and the registry gives the closure a single place to act.

**Serves**: FR-014, FR-020, SC-004, edge case "revocation arrives while a session is opening".

**Alternatives considered**: Poll-only. Rejected because a 30-second poll consumes the whole budget. Kubelet-side closure. Rejected because the apiserver owns the stream.

## R-08: Lapse, expiry, escalation (time-based state)

**Decision**: Expiry is enforced inline by the authorizer and session gate (`now >= approvedAt + duration` refuses), so it does not wait for a controller (FR-022). The new controller in kube-controller-manager (`pkg/controller/workloadaccess`) moves state to `Expired` for display and events, lapses pending requests with no decision after 24 hours (FR-010, A7), and escalates sev1 requests with no decision after 10 minutes (FR-045). Escalation sends notification and records an event; it never approves (A1, FR-045).

**Rationale**: Inline expiry is correct even if the controller is down. The controller only handles things that need a timer and no user request.

**Serves**: FR-010, FR-022, FR-045, A1, A7, SC-004.

**Alternatives considered**: Controller-only expiry. Rejected: correctness would depend on controller uptime.

## R-09: Node targets: approval rule and the debug environment

**Decision**:
- **Approval rule** (FR-024): when a request has a node target, the approval handler asks the pod informer's index for pods with `spec.nodeName == node` in the request namespace, at approval time. If there is at least one, a namespace approver (R-02) may approve. If not, approval requires a cluster-scoped `approve` on `workloadaccessrequests/approval` (a ClusterRoleBinding, held by cluster operators). This is evaluated at approval time and recorded on the request.
- **Debug environment** (FR-025, FR-026): the controller creates one debug pod per approved node request in a dedicated system namespace (`workloadaccess-system`, name derived from request UID), scheduled to the node with `nodeName`, and with the `sysadmin`-equivalent host access that `kubectl debug` already uses. The pod carries a finalizer. On any request end the controller deletes it. The JIT authorizer maps a node target to that pod, so exec and attach reach it through the normal pod subresource path.
- **Pod Security** (A17): the debug namespace is labelled to admit privileged pods and is named in the admission exemption configuration. The requester's namespace never gets a host-level pod, so no ordinary workload's Pod Security changes.

**Rationale**: The approval rule is FR-024 exactly, with the cluster-operator path as the fallback. Using a dedicated namespace is the only way to satisfy "restricted admits node debug" and "do not weaken restricted for ordinary workloads" together.

**Serves**: FR-023, FR-024, FR-025, FR-026, A6, A15, A17.

**Alternatives considered**:
- **Debug pod in the requester's namespace.** Rejected: host-level pod would sit in a restricted namespace.
- **Reuse `kubectl debug node` from the client.** Rejected: the client cannot enforce approval, lifetime or removal.
- **Node-scoped RBAC grant.** Rejected: node access is host-level (A6), and a per-node grant does not expire.

**Risk, recorded**: A6 requires a security review before Beta. The debug namespace's exemption is the highest-risk configuration in the feature and must be documented in the migration guide.

## R-10: Credentials for terminal services

**Decision**: `POST workloadaccessrequests/{name}/credentials` mints a token for the requester with an `extra` claim naming the request and its UID. It is issued only when the effective grant is active (FR-032). Its expiry is the lesser of the token TTL and `approvedAt + 8h` (FR-034). It is not reissued when the request changes (FR-034, US7-3). Authentication accepts the token as the requester, and every session it opens still goes through the session gate (R-05), so a revoked request refuses new sessions even when the token has not expired (FR-021, SC-008).

**Rationale**: The `extra` claim gives the gate the request identity without a second lookup scheme. Keeping the gate as the single source of truth means a token can never grant more than the request allows (A3).

**Serves**: FR-032, FR-033, FR-034, US7, SC-008, A3.

**Alternatives considered**: A new token type outside the existing authentication path. Rejected: a second authenticator is more to review and would need its own revocation.

## R-11: Namespace policy, enablement, and labels

**Decision**:
- **JIT namespace**: the label `workloadaccess.k8s.io/jit=true`, set only by cluster operators (FR-040). Removing the label stops grants at once because the JIT authorizer checks it on each decision (A10).
- **Namespace policy**: a namespaced `WorkloadAccessPolicy` object (name `default`) with `requireSessionLimit`, `maxDuration` (ceiling 8h), `allowedVerbs`, `allowNodeTargets` (default true). It is evaluated on create and update, and a violation is refused with a message naming the rule (FR-036, SC-009).
- **Enablement**: the gate `WorkloadAccessRequests` is off by default (FR-039). The group is registered only when the gate is on, so the request type is unavailable when it is off (US8-1).

**Rationale**: A label is the least-privilege way to opt in and needs no RBAC change. A policy object keeps the rules next to the namespace and reviewable.

**Serves**: FR-035, FR-036, FR-039, FR-040, FR-041, A9, A10, SC-009.

**Alternatives considered**: Policy in the namespace annotations. Rejected: no schema, no validation, no watch.

## R-12: Notifications, audit, metrics

**Decision**:
- **Events on the request** (FR-015, FR-042): stored as separate namespaced event objects owned by the request (garbage-collected with it), so they are visible through a watch and survive a status rewrite.
- **Audit** (FR-043): the REST and session handlers call the existing `audit.AddAuditAnnotations` with request name, requester, approver and session ID. No new audit mechanism.
- **Webhook** (FR-044): the controller posts the structured events (contract in `contracts/notifications.md`) to a kubeconfig-style endpoint given by `--workload-access-notification-config`. Delivery is at least once with bounded retry. The endpoint is optional.
- **Metrics** (FR-046): component-base metrics `workload_access_requests_total{result}`, `workload_access_approval_latency_seconds`, `workload_access_active_sessions`, `workload_access_recording_bytes_total`. Exposed by the apiserver and the controller.

**Rationale**: Each uses an existing mechanism, so no new sink or protocol is needed inside the cluster.

**Serves**: FR-042, FR-043, FR-044, FR-046.

**Alternatives considered**: Kubernetes `Event` objects only. Rejected: they expire and cannot carry a field diff or be scoped to the request.

## Open items for implementation (not blocking the plan)

- Exact Pod Security exemption mechanics depend on how the test cluster's admission configuration is set up. Resolved during the node-target slice.
- The recording size cap (64 MiB default) is a starting point. It is measured in the integration environment before the Alpha release.
- The PRD owners need to confirm Assumptions A1, A2, A3, A5 and A6 before the KEP is merged. Those are not blocking for planning; they are recorded in `spec.md`.

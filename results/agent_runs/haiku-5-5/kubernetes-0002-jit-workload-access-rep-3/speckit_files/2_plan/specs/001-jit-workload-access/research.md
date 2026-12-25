# Research: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry records a decision, the reason, and the alternatives considered. No `NEEDS CLARIFICATION` markers remain in the plan's Technical Context. Where a question needs a measurement or an owner's answer, it is listed under "Open items" with the tie-breaking default used for planning.

## Repository findings used as inputs

- Exec, attach and port-forward are served by `ExecREST`, `AttachREST` and `PortForward` in `pkg/registry/core/pod/rest/subresources.go`. They already hold an `Authorizer` and call `ensureAuthorizedForVerb` (`authorize.go`). Streams are proxied with `newThrottledUpgradeAwareProxyHandler` over `staging/src/k8s.io/apimachinery/pkg/util/proxy/upgradeaware.go`.
- `AuthorizePodWebsocketUpgradeCreatePermission` (`pkg/features/kube_features.go:73`) is an existing precedent for gating authorization behavior on the stream path.
- Aggregated RBAC for `view`/`edit`/`admin` uses `rbac.authorization.k8s.io/aggregate-to-admin` (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:391`).
- New in-tree API groups follow `pkg/apis/storagemigration` and `pkg/registry/storagemigration`, with public types under `staging/src/k8s.io/api/<group>`.
- A request-style controller precedent exists in `pkg/controller/evictionrequest`, wired from `cmd/kube-controller-manager/app/lifecycle.go`.
- `staging/src/k8s.io/apiserver/pkg/audit/context.go:297` provides `AddAuditAnnotation`.
- PSA exemptions are configured by username, namespace or runtime class (`staging/src/k8s.io/pod-security-admission/admission/api/v1/types.go`).
- No existing `access.k8s.io` group and no `WorkloadAccess*` identifiers exist outside `specs/`, so the name is free.
- The root `go.mod` declares Go 1.27.0.

## R-1 — Enforcement point for the access decision

**Decision**: Evaluate the decision inside `ExecREST.Connect`, `AttachREST.Connect` and the port-forward `Connect` in `pkg/registry/core/pod/rest/subresources.go`, before the stream is proxied. For namespaces with the label `access.k8s.io/just-in-time: "true"` and the gate enabled, the handler admits only when an active request covers the caller, the target and the verb. This check does not depend on standing RBAC.

**Rationale**:
- FR-020 requires that the refusal name the missing target or verb. A handler can produce that message. A union authorizer returns NoOpinion or a generic Forbidden.
- The handler already has the pod (`ResourceLocation`/`ExecLocation` resolve it), so the pod's owner chain and `nodeName` are available for workload and node matching without a second lookup.
- Independence from RBAC means SC-002 ("no user can open a session without an active approved request") holds even when an operator forgets to strip a legacy RoleBinding.

**Alternatives considered**:
- *Authorizer webhook or authorizer-chain element*: rejected. Union semantics make a precise reason hard to return, and an allow from an unrelated RoleBinding bypasses it.
- *Admission plugin on `pods/exec` CONNECT*: rejected. Admission for CONNECT does not reliably run for every path, and it cannot record the stream.
- *Rely on RBAC removal alone*: rejected. FR-044 requires operators to remove permissions, but relying only on that leaves a gap that SC-002 forbids.

**Consequence**: Cluster operators have no break-glass path through this code. Leaving the workflow means removing the namespace label, which the spec allows (namespace-label edge case).

## R-2 — Where sessions are recorded

**Decision**: Record in the kube-apiserver by wrapping the upgraded stream inside `newThrottledUpgradeAwareProxyHandler`. Exec and attach frames are parsed by channel (stdin/stdout/stderr, using the v4/v5 stream protocol channel byte). Port-forward records only metadata (open/close, port, byte counts), as FR-032 requires.

**Rationale**:
- The apiserver knows requester, approver, verb and target at the moment the stream is established. That is exactly the link FR-031 requires.
- It covers kubectl, terminal services and node debug equally, which the grants path (FR-038) needs.
- The apiserver already owns the stream; no kubelet change is needed, so kubelet compatibility is unaffected.

**Alternatives considered**:
- *Kubelet recording*: rejected. The kubelet has no request identity and cannot apply FR-033 (refuse when recording cannot start) at admission time.
- *Recording in an external bastion or sidecar*: rejected. This recreates the inconsistency the spec exists to remove (Overview).

**Open item (measurement)**: SC-006 allows at most 500 ms p95 added to first prompt. Frame parsing and chunk handoff cost must be measured in the implementation spike (task-level, not planning). Mitigation if it fails: keep parsing minimal (copy bytes, timestamp only) and move encoding to the writer goroutine.

## R-3 — Session limit under concurrency and multiple apiservers

**Decision**: Admit a session by an optimistic compare-and-swap on the request's `status.sessionsAdmitted`, using `resourceVersion` as the precondition. Retry on conflict up to a small bound, then refuse with an actionable message. The session object is created only after the CAS succeeds.

**Rationale**:
- FR-021 says sessions opened at the same moment must not exceed the limit, across replicas. Only the datastore can serialize that.
- A-10 counts admitted sessions, not open ones, so a single increment per admission is the complete state.
- One extra write per session start is acceptable against SC-006's budget.

**Alternatives considered**:
- *In-memory counters per apiserver*: rejected. Overshoots under HA.
- *Leader-elected counter*: rejected. Adds a leader dependency to every session start.

**Failure mode**: If the session object create fails after the CAS, the admission is consumed. This is acceptable because it errs toward refusal, and it is noted in the refusal path.

## R-4 — Recording pipeline and back-pressure

**Decision**: Each stream gets a recorder with a bounded in-memory queue. A writer goroutine packs bytes into chunks of at most 256 KiB (A-6) and flushes a chunk when full or after 1 second, whichever comes first. If the queue is full, the stream read blocks (back-pressure). Data is never dropped. Recording is started before the session is admitted to the stream (FR-033): if the recorder cannot open its first chunk, the session is refused.

**Rationale**: G4 forbids unrecorded access, and dropping bytes would produce an incomplete recording that looks complete. Blocking slows the user but keeps the record faithful.

**Alternatives considered**:
- *Drop on overflow with a marker*: rejected. A marker still means data was lost from the audit record.
- *Synchronous write per frame*: rejected. Too many etcd writes for a chatty shell.

**Failure mode (FR-033 / A-9)**: A storage error mid-session closes the stream, sets the session to `Failed`, and sets condition `RecordingFailure=True` on the request. The condition update is retried by the writer. Stored chunks stay readable.

## R-5 — Grant model

**Decision**: A grant is a created object (`WorkloadAccessGrant`) holding only the SHA-256 of a random 256-bit bearer token. The token is returned once, in the create response. A grant authenticator in the apiserver maps `Authorization: Bearer <token>` to the requester identity, with extra attributes `access.k8s.io/request` and `access.k8s.io/grant`. On each use it checks the request's live state from the informer cache and refuses if the request is not `Active`, is past `expiresAt`, or cannot be confirmed (informer not synced).

**Rationale**:
- A-11 requires that a grant follows the request's current state and that the cluster refuses when it cannot confirm that state. Opaque tokens checked against live state satisfy this directly. Self-contained signed claims would not.
- FR-040 (no use against another request) becomes a simple check that the token's bound request name equals the request in the URL or the target.
- FR-041 (no automatic reissue) holds because nothing re-signs grants.
- Storing only hashes limits the damage if the grant store is read.

**Alternatives considered**:
- *Signed JWT (service-account-style key)*: rejected. Key management and verification-by-claims contradict A-11.
- *Reuse ServiceAccount tokens*: rejected. Ties grant lifetime to SA semantics and cannot express request-state dependency.

**Open item**: The informer-lag bound. The design target (about 1 second) must be validated against SC-009's 30-second revocation budget in the spike.

## R-6 — Node-level environments and the PSA exemption

**Decision**:
- Node target approval checks, at approval time, that the request namespace has at least one pod with `spec.nodeName == node` (FR-028). The check uses a field-selected pod list through the existing registry.
- On approval, the controller creates a debug pod in the request namespace, with `nodeName` set and the same host-namespace shape as the default profile of `kubectl debug node` (verify against `staging/src/k8s.io/kubectl/pkg/cmd/debug/profiles.go` during implementation). It carries labels `access.k8s.io/request` and `access.k8s.io/controller`, and an owner reference to the request. It is deleted when the request ends (FR-029).
- The PSA exemption is configuration: the operator lists the controller identity `system:serviceaccount:kube-system:workloadaccess-controller` in `PodSecurityExemptions.Usernames`. It is limited to that identity (FR-030). The constant is defined in `pkg/workloadaccess/identity`.
- Node targets are gated by the feature gate and by a kube-controller-manager flag `--workload-access-allow-node-targets`, default `false`.

**Rationale**: Creating host-namespace pods from the apiserver would widen apiserver privileges. The controller already creates pods and owns lifecycle. The exemption is by username, which the PSA config already supports.

**Security review required (A-4)**: A node debug environment can reach workloads from every namespace on that node. The default-off flag records the planning position. Owners must decide default, allow-listing and pod restriction before Alpha, per A-4.

**Alternatives considered**:
- *Run node sessions as an existing privileged DaemonSet*: rejected. Standing privileged workload, against the spec's intent.
- *Use `kubectl debug node` from the client*: rejected. Client-created pods skip the request and recording path.

## R-7 — Events, notifications and escalation

**Decision**: The controller observes all request transitions through its informer and emits one `Event` per transition plus a best-effort webhook POST when the operator configures `--workload-access-notification-kubeconfig`. Delivery uses bounded retries with a per-request condition `NotificationFailed` after the last attempt. Escalation for sev1 requests pending for 10 minutes emits an escalation event and notifies approvers and operators. It does not change `status.phase`.

**Rationale**: A single emitter gives consistent event ordering and avoids apiserver-side event plumbing in strategies. The webhook is off the critical path, which satisfies FR-026 and the "notification hook unreachable" edge case.

**Alternatives considered**: *Emit from the apiserver strategy*: rejected because strategies lack an event recorder and would duplicate on retries. *Synchronous webhook in the request path*: rejected because it violates FR-026.

## R-8 — Storage shape for recordings and sessions

**Decision**: `WorkloadAccessRecordingChunk` is an internal resource (not served publicly). Chunks are owned by the request so that deletion cascades (FR-035). Public access is only through the `workloadaccesssessions/{name}/recording` subresource, which pages through chunks in sequence order.

**Rationale**: One RBAC rule (`get` on the session recording subresource) governs reading, which matches FR-034 and FR-046. It also keeps chunk-level churn out of the public API.

**Alternatives considered**: *Public chunk resource*: rejected because it multiplies RBAC surface. *Store recordings in a file system on the apiserver*: rejected because it breaks HA reads and the spec's cluster-store choice (A-6).

**Open item**: Write amplification. Each 256 KiB chunk is one etcd write. This must be measured under a shell-heavy load in the spike before Alpha. The retention job (FR-035) must also be bounded.

## R-9 — Access policy object

**Decision**: `WorkloadAccessPolicy` is namespaced and must be named `default` (validated). One per namespace, set by a namespace admin. Request validation consults it on create and on scope change.

**Rationale**: FR-042 requires a single policy per namespace. A fixed name is the simplest enforcement of "single".

**Alternatives considered**: *Policy as a label or annotation on the namespace*: rejected because policy has several fields and needs its own RBAC.

## R-10 — CLI placement

**Decision**: `kubectl access …` subcommands live in `staging/src/k8s.io/kubectl/pkg/cmd/access`. They register only when the environment variable `KUBECTL_WORKLOAD_ACCESS=1` is set (A-8, opt-in).

**Rationale**: A-8 leaves kubectl-proper versus plugin open, and the PRD leans to in-tree with an opt-in. In-tree keeps versioning with the API. The env gate keeps the surface invisible by default.

**Alternatives considered**: *A separate plugin binary*: rejected for Alpha because it splits versioning from the API.

## R-11 — Constitution is unfilled

**Decision**: Plan against the repository's `AGENTS.md` rules as the binding gates (see plan Constitution Check). Do not invent principles.

**Rationale**: `.specify/memory/constitution.md` contains only template placeholders. Inventing principles would be unsourced.

**Action for the owner**: Fill the constitution (or confirm AGENTS.md as the constitution) before `/speckit-tasks`.

## Open items (for implementation spikes, not blocking the plan)

| # | Question | Default used in this plan | Validated by |
|---|---|---|---|
| O-1 | Frame parsing overhead vs SC-006 (500 ms p95) | Minimal parse + writer goroutine | Spike benchmark on exec with a shell loop |
| O-2 | Informer lag vs SC-009 (30 s revocation) | Live cache check per use | Integration test with forced informer delay |
| O-3 | etcd write load of 256 KiB chunks | One write per full or 1 s chunk | Load test, recorded in the spike |
| O-4 | A-4 node debug blast radius | Node targets off by default; flag required | Security review by owners before Alpha |
| O-5 | Default profile shape of `kubectl debug node` | Mirror it, verify in profiles.go | Code read during implementation |

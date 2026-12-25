# Research: Just-in-Time Workload Access

**Feature**: `001-workload-access-jit` | **Plan**: [plan.md](./plan.md)

Format per decision: **Decision**, **Rationale**, **Alternatives considered**. Where a claim depends on code that has not been read in full, it is marked **Verify** and listed in the plan's open items.

## R1: API group and version

**Decision**: `access.k8s.io/v1alpha1`. Kinds `WorkloadAccessRequest` (resource `workloadaccessrequests`), `WorkloadAccessPolicy` (resource `workloadaccesspolicies`), read-only `WorkloadAccessSession` and `WorkloadAccessRecording` resources.

**Rationale**: Matches the `<area>.k8s.io` pattern used by `authorization.k8s.io`, `storagemigration.k8s.io` and `resource.k8s.io`. Alpha version as the spec targets Alpha. No `pkg/apis/access` or `staging/src/k8s.io/api/access` exists in the repo, so the name is free in-tree.

**Alternatives considered**: `workloadaccess.k8s.io` (longer, same meaning). Rejected for brevity; the kind name carries the meaning.

**Verify**: a repo-wide grep for `access.k8s.io` before the first types commit.

## R2: Where enforcement lives (authorizer after RBAC)

**Decision**: A built-in authorizer in `pkg/kubeapiserver/authorizer/workloadaccess/`, added to the authorizer union after RBAC when the gate is on. It handles only the `pods/exec`, `pods/attach` and `pods/portforward` subresources (verbs `create` and `get` as the existing authorizers see them). For other attributes it returns NoOpinion.

- Namespace not labelled JIT: NoOpinion. Behaviour is unchanged (FR-015, SC-007).
- JIT namespace, covering active request for the requester: Allow.
- JIT namespace, no covering request: Deny with a reason that names the missing request and how to file one (FR-048).

**Rationale**:
- `staging/src/k8s.io/apiserver/pkg/authorization/union/union.go` short-circuits on Allow and Deny and passes the reason through. Placing the new authorizer after RBAC means it runs only when RBAC has no opinion, which is exactly the spec's "sessions are allowed by either path until standing rights are removed."
- `staging/src/k8s.io/apiserver/pkg/endpoints/filters/authorization.go:125` passes the chain's reason into `responsewriters.Forbidden`, so the specific refusal text reaches the client without a new error path.

**Alternatives considered**:
- *Admission plugin*: runs after authorization. An RBAC-less user would already get a generic Forbidden. The specific message would need a second path. Rejected.
- *Check inside `ExecREST.Connect` (`subresources.go`)*: runs after authorization, so it cannot refuse a user who has no RBAC for the subresource and cannot deliver the message on the common path. Kept only as a defence-in-depth check for the covering-request scope (see R5), not as the primary gate.
- *Authorizer before RBAC, Deny by default in JIT namespaces*: would block standing access, contradicting the spec's dual-path rule during onboarding.

**Verify**: how `pkg/kubeapiserver/authorizer/config.go` (around line 121-146) orders the built-in authorizers when a webhook authorizer is configured. If a webhook authorizer can Deny before RBAC, the JIT check still runs after the webhook, which is acceptable, but the ordering must be documented.

## R3: Grant tokens

**Decision**: Issue grant tokens with the apiserver's existing service-account token signer (`pkg/serviceaccount`). Claims: `sub` is the requester identity, plus `workloadaccess.k8s.io/request` (name and UID), `workloadaccess.k8s.io/namespace`, and a fixed `exp` of min(approval + 8 h, request end). Token scope is re-read from the request on every use (FR-025), so the signature does not need to change when targets are added (FR-038).

**Rationale**: Reuses an audited signer and the existing bearer-token authenticator path. Nothing secret is stored in etcd. Revocation is enforced by the state check, not by token expiry, so no token store is needed.

**Alternatives considered**:
- *Opaque tokens stored in etcd*: simpler revocation but adds a secret-bearing object and a lookup on every use. Rejected.
- *Bind tokens to a fixed target list in claims*: breaks FR-038 (extension must work without a new token). Rejected.

**Verify**: whether the signer can be used with custom claims without changing its public interface. If not, a thin wrapper in `pkg/workloadaccess/token/` is used.

## R4: Session admission under concurrency (limit of 1 and replicas)

**Decision**: Session admission reads the request live (quorum read through the client, not the informer cache) and writes the session count with a conditional update on `resourceVersion`. On conflict it re-reads and retries. The write increments `status.sessionsStarted` and the new session's sequence number is taken from the same value.

**Rationale**: Spec edge case: two sessions at the same moment under a limit of 1 must admit exactly one, across apiserver replicas. Only an etcd-level compare-and-swap gives that. The sequence number (FR-030) comes from the same write, so numbering is gap-free.

**Alternatives considered**:
- *In-memory counter per apiserver*: wrong across replicas. Rejected.
- *Informer-cached check then write*: race window. Rejected.
- *Creating a session object with a deterministic name `<request>-<n>`*: also correct, but produces gaps on failure and needs a scan to find `n`. Rejected.

**Cost**: one read and one write per session start. Session starts are rare (human-driven), so this is acceptable.

## R5: Closing open sessions within 30 s

**Decision**: Each kube-apiserver keeps a session registry at `pkg/workloadaccess/session/`, keyed by request UID, holding the open stream handles. It watches `WorkloadAccessRequest` objects through an informer. On a state change to Revoked, Completed or Expired, it closes all sessions for that request. It also runs a 5-second timer that compares now with the effective end time (`approvedAt + duration`), so expiry does not depend on the controller or on watch delivery.

**Rationale**:
- Every replica watches, so a session on any replica is closed by that replica's own informer.
- Expiry from timestamps means the security boundary does not depend on the controller (plan Phase 1).
- Worst-case latency is the 5 s timer plus watch delay, well under 30 s (FR-024).

**Alternatives considered**:
- *Controller closes sessions*: the controller has no connection to the stream. Rejected.
- *Only the timer*: works, but a watch is cheap and gives sub-second revocation for the common case. Kept both.

## R6: Recording and audit

**Decision**: Record in the apiserver's upgrade path for exec and attach (`ExecREST.Connect` and `AttachREST.Connect` in `pkg/registry/core/pod/rest/subresources.go`) and port-forward (`PortForwardREST.Connect`). For exec and attach, a stream tap wraps the upgraded connection, parses the multiplexed channel byte (stdin/stdout/stderr/error/resize), and writes timestamped chunks. For port-forward, the tap records open, close, port and byte counts only (FR-026).

Session start: write the `WorkloadAccessSession` object before forwarding (FR-028). If the write fails, refuse with 503 and a message that names the recording store (see Edge Cases). Session end: finalise the session in a deferred call with a fresh context. If the stream ends abnormally, mark the session `incomplete` (spec edge case).

Audit: session start and end are added as audit annotations (`access.k8s.io/request`, `access.k8s.io/approver`, `access.k8s.io/session`) via `staging/src/k8s.io/apiserver/pkg/audit/context.go:297` (`AddAuditAnnotation`). The existing audit event for the upgrade request provides the start event; end is a separate event if the existing audit stage does not cover upgraded streams.

**Rationale**: The stream is the only place where input, output and error bytes are visible. Writing the session record first makes "never unrecorded" a property of the code path, not a best effort.

**Alternatives considered**:
- *Audit logs only*: they do not contain stream content. Rejected (G4).
- *Kubelet-side recorder*: a new component on worker nodes. Out of scope per spec. Rejected.

**Verify**: how the audit stage behaves for upgraded connections (`ResponseStarted` versus `ResponseComplete`) in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go`. This decides whether the explicit end event is needed.

## R7: Chunk format and compression

**Decision**: Each `WorkloadAccessRecording` object holds one chunk: up to 256 KiB of uncompressed stream data (the chunk size is a constant, not a flag), compressed before storage. Compression is `compress/gzip` from the standard library. Each chunk has a sequence number, a start offset in ms relative to session start, and a byte count. Chunks are flushed when full or after 2 seconds of inactivity, whichever comes first, so a replay of a quiet session still has timing.

**Rationale**: Standard library, no new dependency. Fixed 256 KiB uncompressed keeps each object well under etcd's default size limit even after a poor compression ratio. Flush timer bounds data loss on a crash to 2 seconds of output.

**Alternatives considered**:
- *zstd*: better ratio and speed. Adopted only if already vendored (`vendor/modules.txt` check in Phase 0). Otherwise rejected to avoid a new module.
- *One object per session*: exceeds etcd object limits for long sessions. Rejected.

**Verify**: whether zstd is already vendored.

## R8: Escalation identity and controller

**Decision**: A controller in `pkg/controller/workloadaccess/` in kube-controller-manager handles escalation, retention and incomplete-session sweeps. Escalation approval is written as the reserved user `system:workloadaccess-escalation`. The identity is produced by the authenticator only when escalation is enabled. No credential can be issued for it, and the authenticator refuses any token claiming that name (spec Assumptions).

Escalation is enabled by a kube-controller-manager flag (`--workloadaccess-escalation-enabled`, default false). Only sev1 requests with no decision for 10 minutes are escalated (FR-043).

**Rationale**: Keeps the time-driven work out of the request path. The escalation identity is distinct in audit, so auditors can see which approvals were automatic.

**Alternatives considered**:
- *Escalation in kube-apiserver*: no reason to put a timer in the request path. Rejected.
- *A human-like service account*: would be assumable by anyone with its token. Rejected.

## R9: Node requests and node debug environment

**Decision**:
- Approval-time check: list pods in the request namespace with `spec.nodeName == target`, from the pod informer. If at least one exists, a namespace approver may approve. Otherwise the approval must come from a cluster operator, and the refusal message says so (FR-034).
- Node debug environment: a pod pinned to the node with `hostPID`, `hostIPC`, `hostNetwork`, and a privileged container. The pod spec follows `staging/src/k8s.io/kubectl/pkg/cmd/debug/debug.go:710` (`generateNodeDebugPod`). The controller creates it on approval, labels it with the request UID, and deletes it when the request ends (FR-035).

**Rationale**: Reuses a known-good node debug shape. The privilege level is the one the PRD specifies. Its admission is the platform's problem (spec Assumptions).

**Alternatives considered**:
- *Import the kubectl function from `pkg/`*: `pkg/` importing kubectl is unusual. Rejected. Instead, the template is duplicated in `pkg/workloadaccess/nodedebug/` with a follow-up to share it.
- *A DaemonSet agent on nodes*: new component on worker nodes. Out of scope. Rejected.

**Verify**: that a node debug pod created this way runs without `kubectl`-side mutations (for example, a `debug` container image default). Default image choice is recorded in `data-model.md`.

## R10: Namespace policy object

**Decision**: `WorkloadAccessPolicy` is a namespaced resource named `default`. Fields: `requireSessionLimit` (bool), `maxDurationSeconds` (≤ 28800), `allowedVerbs` (subset of exec, attach, port-forward), `allowNodeTargets` (bool, default true). Validation runs in the request's create and update strategy, so refusals name the violated rule (FR-033).

**Rationale**: Typed, watchable, validated, and governed by RBAC on the policy resource. A ConfigMap would need string parsing and would give no typed errors.

**Alternatives considered**: a ConfigMap-based policy. Rejected for the reasons above.

## R11: Authenticator placement for grant tokens

**Decision**: The grant-token authenticator is added to the union authenticator ahead of the service-account token authenticator, and it only handles tokens whose issuer is the apiserver's signer and whose claims include `workloadaccess.k8s.io/request`. Other tokens pass through unchanged.

**Rationale**: Keeps the change narrow: tokens without the claim behave exactly as before.

**Verify**: the authenticator union order in `cmd/kube-apiserver/app/` (where `authenticatorConfig` is built).

## R12: Retention and removal

**Decision**: Sessions and recording chunks have `ownerReferences` to their request. When the controller deletes the request (after end + retention, default 30 days, configurable by the cluster operator through a kube-controller-manager flag `--workloadaccess-retention`), the garbage collector removes sessions and chunks (FR-031).

**Rationale**: Uses the existing garbage collector, so removal is consistent with other owned objects and needs no custom sweep for normal retention.

**Alternatives considered**: a custom sweep deleting chunks by timestamp. Rejected: it duplicates GC.

## R13: Pending requests

**Decision**: A pending request stays pending until an approver decides or the requester deletes it. There is no automatic timeout for pending requests, because the spec defines none. This is recorded as a decision for the owner to confirm.

**Rationale**: Adding a timeout would change the spec's approval semantics. Requesters can withdraw by deleting, which is the same as the existing object lifecycle.

**Alternatives considered**: auto-deny after 24 h. Rejected as an invented requirement.

## Summary of open verifications

| ID | Question | Blocks |
|----|----------|--------|
| R1 | Repo-wide grep for `access.k8s.io` is clean | types commit |
| R2 | Authorizer chain order with webhook authorizers | authorizer wiring |
| R3 | Signer supports custom claims without interface change | grant token |
| R6 | Audit behaviour for upgraded streams | audit events |
| R7 | zstd vendored | recording codec |
| R11 | Authenticator union order | token authenticator |

## Spike results (T001 to T006)

| ID | Result | Consequence |
|----|--------|-------------|
| R1 | `grep -rl "access.k8s.io" staging/ pkg/ cmd/` returns nothing. The group name is free. | Types can be added under `access.k8s.io/v1alpha1`. |
| R2 | The chain is built in `pkg/kubeapiserver/authorizer/reload.go` (`newForConfig`) in the order of `AuthorizationConfiguration.authorizers`. Union short-circuits on Allow and Deny (`staging/src/k8s.io/apiserver/pkg/authorization/union/union.go`). | The JIT authorizer is appended immediately after the RBAC entry when the gate is on. If RBAC is not configured, it is appended last. A webhook listed before RBAC can still Deny first, which is the operator's configured order. |
| R3 | `pkg/serviceaccount/jwt.go` `GenerateToken(ctx, claims *jwt.Claims, privateClaims interface{})` accepts arbitrary private claims. | No signer wrapper is needed. T080 is not required. |
| R6 | `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go` sends `StageResponseComplete` after the handler returns (line 107). An upgraded exec or attach stays inside the handler until the stream ends. | The existing audit event covers session end. The explicit end event in T035 is not needed. Session annotations are still added in the finalizer, before the handler returns. |
| R7 | `zstd` does not appear in `vendor/modules.txt`. | `compress/gzip` is used. |
| R11 | Token authenticators are appended in `pkg/kubeapiserver/authenticator/config.go` (about line 109 on). The service-account authenticators are appended at about lines 146 and 153. | The grant-token authenticator is inserted before the service-account entries. |

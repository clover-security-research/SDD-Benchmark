# Phase 0 Research: Just-in-Time Workload Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings come from reading this checkout. Paths are repo-relative. No NEEDS CLARIFICATION items remain; decisions a human should confirm are collected in [plan.md](./plan.md#decisions-to-confirm).

## R1. API group, version and release

- **Decision**: New group `workloadaccess.k8s.io/v1alpha1`, gate `WorkloadAccessRequests` (Alpha, default off). Register the gate and `prerelease-lifecycle-gen:introduced` at the tree's current version, **1.38**, and move both to 1.39 in the first commit after `DefaultKubeBinaryVersion` is bumped. Do not merge before the bump.
- **Rationale**: The spec targets 1.39, but `staging/src/k8s.io/component-base/version/base.go` says 1.38. A gate first registered at 1.39 is `PreAlpha` at emulated version 1.38 and `feature_gate.go` refuses to set it, so nothing could be run or tested. `pkg/apis/lifecycle` (EvictionRequest) is the most recent complete example of a new gated alpha group and is the registration template.
- **Alternatives considered**: Adding to `authorization.k8s.io` (virtual, stable group; mixes alpha storage into it). A CRD plus aggregated server (cannot intercept core exec streams, and the PRD asks for a built-in).

## R2. Where the session decision is enforced

- **Decision**: Two layers. The `WorkloadAccess` authorizer answers "may this user connect?" without side effects. The pod `exec`/`attach`/`portforward` REST handlers then make the authoritative decision and reserve the session.
- **Rationale**:
  - `WithAuthorization` runs the authorizer, and `ensureAuthorizedForVerb` in `pkg/registry/core/pod/rest/subresources.go` runs it again. SubjectAccessReview runs it too. Consuming a session there would violate FR-019.
  - `reload.go` always puts the `system:masters` authorizer first. An authorizer-only design cannot stop cluster admins entering another person's debug pod (FR-030).
  - Admission CONNECT hooks run before `Connect`, so a reservation made in the handler is not leaked by a webhook refusal.
- **Alternatives considered**: Reserving in the authorizer (consumed by checks); reserving in admission (other plugins can refuse afterwards, and admission does not own the stream or learn when it ends).

## R3. Avoiding an authorize/connect race

- **Problem**: The authorizer may allow a connection because of request R, and R may be revoked before the handler runs. A handler that finds no active request and concludes "this must be RBAC" would open an unapproved, unrecorded session.
- **Decision**: The handler resolves a covering request with a consistent read. If one exists, it reserves a session. If none exists, the handler re-runs authorization with a context marker that makes the `WorkloadAccess` authorizer return NoOpinion, checking both the request's original verb and `create`. Only if that passes is the session standing access. A failed reservation never falls back to standing access.
- **Rationale**: It needs no mutable state shared between filter and handler. With the gate on, this replaces the existing `ensureAuthorizedForVerb` call; with it off, the existing code path is untouched.
- **Alternatives considered**: A decision holder in the request context (gives authorizers side effects); trusting the authorizer's reason string.

## R4. Authorizer ordering

- **Decision**: New mode `WorkloadAccess`. It must precede `RBAC`, `ABAC`, `AlwaysAllow` and `AlwaysDeny`; `Node` and `Webhook` may come first. Startup and config reload fail if the order is wrong, the gate is off, the API is not served, or the `WorkloadAccess` admission plugin is disabled.
- **Rationale**: Placed first, an engineer with both an active request and standing access gets the recorded path. Webhooks may precede it so an operator's deny webhook still wins; anything a webhook allows is flagged as standing access.
- **Reads**: Use the informer lister first. On a miss, for session verbs in JIT namespaces only, do a consistent read. This makes an approval usable immediately on every replica (US1-2) and limits cost to exec traffic, which priority and fairness already covers.
- **Verbs**: WebSocket sessions arrive as GET, so the authorizer matches `get` and `create` on the three pod subresources and nothing else.

## R5. Exact limits and durable reservation

- **Decision**: Session entries live in `WorkloadAccessRequest.status.sessions`. A reservation is one `GuaranteedUpdate` on the request that checks state, expiry, scope, limit and storage budget, then appends an entry with a random session ID.
- **Rationale**: Revocation, amendment, expiry and reservation all serialize on one etcd key, so SC-005 holds across servers without locks. A counter in a cache cannot provide that.
- **Bound**: At most 256 entries per request, including failed connections, to keep the object below etcd's size limit. On reaching it, the user is told to file a new request. Revocation and other system transitions are never blocked by a bound.
- **Alternatives considered**: One object per session plus a counter (two non-atomic writes and leaked counts after a crash); Leases (no atomic link to request state).

## R6. Which failures return a session to the limit

- **Decision**: `Reserved` → `Active` when the upstream kubelet connection has been upgraded. Failures before that become `Failed` and do not count. `Active` always counts. If a server dies holding a `Reserved` entry, it becomes `Interrupted` and counts, because nobody can prove that no data flowed.
- **Rationale**: Client data is not forwarded until upstream is connected, so this is the first point at which data could flow. It also covers kubectl's WebSocket-to-SPDY fallback: a failed WebSocket upgrade does not burn a single-session request.

## R7. Recording every protocol

- **Findings**: Today's handlers may pass raw bytes through (SPDY v1–v4, legacy WebSocket, and everything when `ExtendWebSocketsToKubelet` applies). Raw SPDY or WebSocket framing cannot be recorded usefully. Only WebSocket v5 is terminated at the API server, by `StreamTranslatorHandler`.
- **Decision**: For request-backed sessions only, always terminate the client protocol in the API server and use SPDY to the kubelet.

  | Client protocol | Server side | Change |
  |---|---|---|
  | exec/attach SPDY v1–v4, WebSocket v1–v4 (binary and base64) | `k8s.io/cri-streaming/pkg/streaming/remotecommand` `ServeExec` / `ServeAttach` with our `Executor` | none in staging |
  | exec/attach WebSocket v5 | `translator.StreamTranslatorHandler` | optional `WrapExecutor` hook |
  | port-forward SPDY and legacy WebSocket | `cri-streaming/.../portforward` `ServePortForward` with our `PortForwarder` | none in staging |
  | port-forward WebSocket tunnel | existing `NewTunnelingHandler` around the handler above | none |

  Exec and attach converge on one decorator around client-go's `remotecommand.Executor`. It wraps stdin, stdout, stderr and the resize queue, so there is one recording point.
- **Rationale**: These are the same servers the kubelet uses, so protocol support and exit codes match today. `cri-streaming` is already vendored and used from `pkg/`. Standing-access sessions keep the existing handlers.
- **Alternatives considered**: Parsing frames in the raw proxy (fragile, compression-stateful SPDY headers); recording on the node (the PRD excludes a node component, and it would trust the node being debugged).

## R8. Recording storage

- **Decision**: Resource `workloadaccessrecordings`: immutable chunks of at most 256 KiB. Flush when a chunk is full or 10 s after its first unsaved byte. A header chunk must be stored before any data flows. Unsaved data is capped at 1 MiB per session; beyond that the streams block. If saving fails continuously for 25 s, close the session.
- **Access**: No HTTP create, update or watch. `get` returns content; `list` always strips it. Writes use the registry store in-process, so even `cluster-admin` has no route to forge a recording.
- **Why not Secrets or ConfigMaps**: `edit` and `view` can read or change them, violating FR-035 and FR-038.
- **Watch cache**: Must be disabled for this resource in `DefaultWatchCacheSizes`, as for events. Otherwise every API server holds every recording in memory.
- **Encryption at rest**: Works through the normal resource configuration. Because recordings cannot be updated, they are not re-encrypted on key rotation; old keys must be kept for the retention period.

## R9. Storage limits

- **Decision**: Defaults of 16 MiB per session and 256 MiB per namespace, set by kube-apiserver flags. Budget is taken in 1 MiB blocks recorded in request status. After writing a block reservation, the server does a consistent list of the namespace's requests; if the total exceeds the limit, it rolls back and refuses or closes.
- **Rationale**: Write-then-check with linearizable reads means at least one of two racing servers sees both reservations, so the limit is not exceeded. The worst case is an unnecessary refusal near the limit.
- **Alternatives considered**: A per-namespace ledger object (another internal object to clean up); summing from informers (can overshoot).

## R10. Ending sessions within 30 seconds

- **Decision**: Each API server tracks its own sessions. Three independent triggers end them: request informer events; a local timer at `expiresAt`; and a consistent read every 10 s per request with open sessions, which also checks the namespace label. If no read has succeeded for 25 s, the sessions close.
- **Rationale**: The timer works without the controller. The poll covers a stalled watch. 25 s leaves time to close within the 30 s requirement.
- **Reductions**: Removing a target or verb closes sessions it no longer covers. Lowering the session limit does not close existing sessions. Proposed, approved or denied amendments never close sessions.

## R11. Server crashes

- **Decision**: Session entries carry the holder identity of the API server process. `pkg/controlplane/apiserver/server.go` already publishes a Lease whose holder is `<APIServerID>_<random UUID>`. The controller marks entries `Interrupted`, and recordings incomplete, when no live lease has that holder. The gate depends on `APIServerIdentity`.
- **Rationale**: `APIServerID` alone survives a restart; the holder UUID does not, so a restarted process is correctly seen as different.

## R12. Four-eyes and immutable approval

- **Decision**: Approval is `POST .../{name}/approval` with a body naming the request UID and the reviewed `metadata.generation`. All checks and the state change happen inside one `GuaranteedUpdate`.
- **Same person**: username matches, **or** both UIDs are non-empty and match.
- **Ownership** (amend, done, open sessions, get token): username **and** UID must match exactly. The asymmetry is deliberate: each rule fails towards refusing.
- **Not human**: usernames starting `system:` or members of `system:serviceaccounts` or `system:nodes`. This also refuses `system:admin`, used by some development clusters; tests must use ordinary user names.
- **Permission**: `create` on `workloadaccessrequests/approval` reaches the endpoint, which also checks verb `approve`. This follows the extra-verb approach of the CertificateApproval plugin.

## R13. Amendments

- **Decision**: The requester edits `spec`. The server compares it with `status.approved`. A pure reduction updates `status.approved` in the same write. Anything that increases access creates `status.pendingAmendment` and leaves `status.approved` alone. Denial resets `spec` to the approved scope. Authorization reads only `status.approved`.
- **Rationale**: `kubectl edit`, `patch` and `apply` work, and there is no separate amendment object that could drift.
- **Policy**: Reductions are always accepted, even if the result still exceeds a newly tightened policy.

## R14. Grant tokens

- **Findings on PRD §9**: Service account validation cannot be reused unchanged. `pkg/serviceaccount/claims.go` requires a live ServiceAccount and yields its identity. `JWTTokenAuthenticator` and `TokenGenerator` are generic, however, and can be reused with a different validator and claims.
- **Decision**:
  - Sign with the configured service account issuer key, audience `workloadaccess.k8s.io/grant`, claims naming only the request's namespace, name and UID. Expiry is 8 h after first approval, or the external signer's maximum if shorter.
  - Install the authenticator outside the shared token union. It acts only when RequestInfo is one of the three pod session subresources. TokenReview calls the shared authenticator with a synthetic request that has no RequestInfo, so it cannot validate a grant token; neither can any other endpoint.
  - The resulting identity is `system:workload-access-grant:<request UID>`, never the requester. No groups of the requester are copied.
  - An authorizer guard, placed ahead of every configured mode, denies this identity anything its own request does not cover. This is needed because the authenticator chain adds `system:authenticated`, to which RBAC or a webhook may grant access.
  - Reuse the bearer and WebSocket-subprotocol wrappers, which remove the token from headers before later code logs them. Do not use the token success cache.
- **Cold start**: The guard confirms uncached requests with a live read. If that fails, it returns a typed "state unavailable" error.
- **Alternatives considered**: Authenticating as the requester (conveys all their permissions, violates FR-024); opaque tokens with a stored hash (unauthenticated garbage would cause etcd reads).

## R15. Retryable refusals

- **Decision**: `WithAuthorization` returns HTTP 500 for authorizer errors. Add a sentinel error in `k8s.io/apiserver/pkg/authorization/authorizer`, matched with `errors.Is`, that maps to 503 with `Retry-After`. `Aggregate` implements `Is`, so the sentinel survives the union authorizer. Other errors keep today's response.
- **Rationale**: FR-022 requires a retryable error. Allowing the request provisionally would make SubjectAccessReview lie.

## R16. Workload membership

- **Decision**: Follow live controller owner references: Pod → ReplicaSet → Deployment, or Pod → StatefulSet/DaemonSet/Job. At each step the UID must match and, where the owner has a selector, it must match the pod's labels.
- **Rationale**: Name prefixes and labels alone are forgeable. Live GETs on a rare path avoid ReplicaSet informers in the API server.

## R17. Node debug environments

- **Decision**: The controller creates a pod in the request's namespace, equivalent to `kubectl debug node/<n> --profile=sysadmin`, with these differences:
  - The main process only sleeps, with no stdin or TTY. If the shell were the main process, `pods/log` would expose its output to `view`.
  - No labels, so no Service can select it. Identification uses a reserved annotation plus the pod UID recorded in request status.
  - `automountServiceAccountToken: false`, and `activeDeadlineSeconds` as a backstop if the controller is down.
- **Protection**: The admission plugin reserves the annotation, requires the exact pod shape after mutation, and rejects updates including `ephemeralcontainers` and `resize`, except by the system components that manage pod lifecycle. REST handlers refuse exec, attach, port-forward and `pods/proxy` to these pods for everyone, including `system:masters`, except request-backed exec and attach. Deletion stays allowed: it only reduces access, and blocking it would break drain and namespace deletion.
- **Image**: Set by controller flag, with no default. The project has no production debug image to pin. Until configured, node targets report `ImageNotConfigured`.
- **Windows nodes**: Unsupported in Alpha; reported as a reason.

## R18. Pod Security exemption

- **Findings**: Exempting by username is unsafe. When kube-controller-manager runs without `--use-service-account-credentials`, every controller is `system:kube-controller-manager`; exempting that would exempt every pod created by any Deployment. Shipped defaults are also bypassed by a custom PodSecurity config file.
- **Decision**: The PodSecurity plugin allows a create only if the gate is on, the user is exactly `system:serviceaccount:kube-system:workload-access-controller`, and the pod passes the shared debug-pod shape check. Without per-controller credentials, node targets report `ControllerCredentialsRequired`; everything else works.

## R19. Node delegation and JIT mode

- **Decision**: Cluster-scoped `WorkloadAccessNodeDelegation` lists explicit node names for one namespace. JIT mode is the Namespace label `workloadaccess.k8s.io/mode: jit`.
- **Cluster-wide checks**: Approval on undelegated nodes is authorized with an empty namespace, which RBAC satisfies only through a ClusterRoleBinding. Changing the JIT label is checked as `update namespaces` with an empty namespace, so a RoleBinding that lets a team patch its own Namespace is not enough.
- **Alternatives considered**: Node label selectors (delegation would silently follow label changes).

## R20. Evidence protection

- **Decision**: Delete is refused for everyone except the controller after retention, and namespace deletion. Requests may not carry owner references or finalizers.
- **Rationale**: Without the owner-reference rule, a requester could own the request with an object they control, delete that object, and have the garbage collector erase the evidence.
- **Status**: `/status` accepts only controller identities and only controller-owned fields. Approvals, sessions and history are written in-process and cannot be set over HTTP.

## R21. Events, escalation and notification

- **Decision**: Every transition appends a numbered `status.history` entry in the same write. The controller emits events from entries past `status.notifiedSequence`, then advances it. The operator hook is HTTPS, configured by file, with bounded retries on its own queue.
- **Rationale**: Events survive controller restarts, delivery is at least once, and a dead endpoint cannot delay access decisions. Escalation is a history entry, so it is recorded once.

## R22. kubectl

- **Decision**: `staging/src/k8s.io/kubectl/pkg/cmd/access`, registered only when `KUBECTL_ACCESS=1`, using the existing `cmdutil.FeatureGate`. Amendments use `kubectl edit` or `patch`, since FR-045 fixes the verb list.
- **Replay safety**: `printers.WriteEscaped` handles only ESC and CR, so metadata uses a stricter escaper that also covers C1 controls, newlines and bidirectional overrides. Escaping everything would destroy replay, so replay uses an allow-list terminal filter: printable text, basic control characters, SGR colours, and cursor and erase sequences pass; OSC (clipboard, title), DCS, APC, device queries, window operations and all unknown sequences are dropped. The terminal is reset afterwards.

## R23. Version skew and rollback

- **Decision**: Enable the gate and admission on all API servers first, then the authorizer mode on all, then the controller. Reverse to disable, after revoking active requests and confirming no debug pods remain.
- **Rationale**: An API server without the feature does not protect debug pods. The controller must therefore not create any until all servers are upgraded.

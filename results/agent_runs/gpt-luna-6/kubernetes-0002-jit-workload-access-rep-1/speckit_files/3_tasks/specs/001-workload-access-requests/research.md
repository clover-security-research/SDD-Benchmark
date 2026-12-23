# Research: Just-in-Time Workload Access Requests

## Decision 1: Add a built-in alpha API group

**Decision**: Define `access.k8s.io/v1alpha1` resources for `WorkloadAccessRequest` and `WorkloadAccessPolicy`, with request-scoped subresources for decisions, history, sessions, credentials, and node-session creation. Add the internal API, validation/defaulting/conversion, REST storage, discovery, and generated client plumbing using built-in API group patterns.

**Rationale**: The feature needs durable state, watchable lifecycle transitions, RBAC-controlled approval, and direct integration with existing core streaming endpoints. Kubernetes' built-in group storage pattern is visible in `pkg/registry/authorization/rest/storage_authorization.go` and `pkg/controlplane/apiserver/apis.go`. Public types belong in `staging/src/k8s.io/api/`, the source of truth for `k8s.io/*` APIs. The authorization review request types are one-shot `spec`/`status` objects and do not fit a mutable, persistent request with lifecycle history.

**Alternatives considered**:

- A CRD-only add-on is easier to deploy, but it cannot change the API server authorization decision for existing pod connect subresources or wrap their streams reliably.
- An aggregated API server can own request objects, but the API server's existing `pods/exec`, `pods/attach`, and `pods/portforward` still need an in-process enforcement/recording integration; it also adds a separately operated server.
- Extending `authorization.k8s.io` review objects misuses request/response APIs for durable user workflow state.

## Decision 2: Use two levels of opt-in

**Decision**: Register an alpha `WorkloadAccessRequests` feature gate, disabled by default, and expose the APIs only while enabled. Within an enabled cluster, an enabled namespaced `WorkloadAccessPolicy` opts in that namespace. Missing or disabled policy delegates to the configured authorizer unchanged.

**Rationale**: The spec requires both cluster-wide default-off behavior and per-namespace opt-in. The repository registers versioned feature gates in `pkg/features/kube_features.go`; API group enablement is assembled in `pkg/controlplane/instance.go` and related control-plane setup. Per-namespace policy provides an auditable opt-in point and holds the controls specified by FR-014.

**Alternatives considered**:

- A namespace label is simple but is not a typed API for limits, action restrictions, or node policy.
- A cluster-only gate cannot let individual namespaces opt in.
- An enabled-by-default API violates the alpha/default-off requirement and broadens risk during rollout.

## Decision 3: Make request scope authoritative for opted-in streaming

**Decision**: Wrap the configured authorizer with a JIT authorizer that first checks whether the request is a pod `exec`, `attach`, or `portforward` in a namespace with enabled policy. For those requests, return allow only when an active request matches the authenticated user's stable UID (and name attribution), target, action, expiry, policy, and session limit; otherwise return an explicit deny. Requests outside that surface or namespace delegate to the configured authorizer. Apply the check to both `get` and `create` for WebSocket GET upgrades when the existing `AuthorizePodWebsocketUpgradeCreatePermission` path is active. Do not require standing RBAC to grant the same stream once the JIT request is approved; otherwise this feature would not replace standing access.

**Rationale**: Kubernetes authorization is evaluated before admission, and the authorizer chain returns on the first conclusive decision. Therefore a later authorizer cannot reliably override an earlier RBAC allow. Access controls depending on current stored request state need an authorization-time decision, not a create/update admission check. Existing request identity is provided by authenticated `user.Info`; the caller must not supply it. Pod streaming is handled by `Connecter` implementations in `pkg/registry/core/pod/rest/subresources.go`, with request verbs resolved in `staging/src/k8s.io/apiserver/pkg/endpoints/request/requestinfo.go`.

**Alternatives considered**:

- Admission alone does not protect connect requests using their authorization decision and cannot consistently gate every upgrade method.
- Appending a new authorizer to a union is insufficient: an earlier RBAC allow can short-circuit the chain.
- Checking only `create` misses ordinary POST/GET authorization variants and WebSocket permission checks.

## Decision 4: Record at the API-server stream boundary and fail closed

**Decision**: Wrap upgraded exec, attach, and port-forward streams at the API server's pod REST connect boundary. Record interactive input/output with timestamps and port-forward lifecycle/byte metadata. Force the stream through the recording-capable proxy when a namespace is opted in; do not permit a direct-to-kubelet path that bypasses capture. Create durable session metadata before the stream is admitted. If a recording cannot be initialized or continued, close the stream and mark its session failed. Track active stream handles by request/session and cancel them on completion, revocation, expiry, policy invalidation, or recording failure.

**Rationale**: `pkg/registry/core/pod/rest/subresources.go` resolves and proxies pod streams, including WebSocket translation paths, and is the common server-side location for standard CLI and terminal-service traffic. Audit annotations (`staging/src/k8s.io/apiserver/pkg/audit/context.go`) and Events hold metadata, not replayable terminal bytes. The repository has no generic durable binary session-recording store; etcd API objects are unsuitable for unbounded stream payloads.

**Alternatives considered**:

- Kubelet-side recording would require a coordinated runtime contract across container runtimes and would not naturally own request approval state.
- Audit logs alone lack terminal I/O and replay timing.
- Storing bytes in request/session API objects would create large, frequently updated etcd values and poor retention behavior.
- Best-effort recording conflicts with FR-017 and the explicit fail-closed acceptance scenario.

## Decision 5: Treat the recording sink as a required operator integration

**Decision**: Define an API-server recording sink interface implemented over the HTTPS/mTLS protocol in [contracts/recording-sink.md](contracts/recording-sink.md). Persist only recording references, integrity metadata, and session metadata in Kubernetes API storage. Add a controller cleanup client for deleting expired recordings. The feature reports not-ready and refuses new sessions if the sink is absent or unhealthy. Send configured lifecycle notifications from a durable event/outbox controller; delivery failures do not change access decisions.

**Rationale**: Kubernetes core has no suitable generic object-store abstraction for large, retained binary streams. A narrow HTTPS service contract isolates the storage provider while allowing the session path to enforce fail-closed behavior and avoiding a new storage SDK dependency in Kubernetes. Durable lifecycle events make notification retry independent of the user request path.

**Alternatives considered**:

- A local filesystem is not safe across API-server replicas and restarts without a shared-volume contract.
- API object payloads and Kubernetes Events are not designed for large durable recordings.
- Sending webhooks synchronously from request handling would make access depend on notification availability.

## Decision 6: Model lifecycle and session metadata as separate immutable records

**Decision**: Keep current mutable request scope and state on `WorkloadAccessRequest`; append immutable `WorkloadAccessEvent` and `WorkloadAccessSession` records in namespaced API storage. Record field-level old/new values on scope updates, stable requester/approver identities, timestamps, and transition reasons. Apply scope updates through an API-server subresource that writes the new request version and corresponding event before the update is considered accepted. Store only opaque recording references in session records.

**Rationale**: Status Conditions fit current state, but an indefinitely growing list of updates and sessions in one object would create an unbounded object. Separate records provide list/watch/history and retention boundaries. The request status remains a compact materialized current state for authorization.

**Alternatives considered**:

- Appending all sessions and changes to request status creates an unbounded object and write contention.
- Core Events are intentionally transient and do not preserve the required field-level history or access-controlled session metadata.
- Audit history is an operator-level trail but not a request-scoped API that a request reader can inspect and replay.

## Decision 7: Bind terminal-service credentials to the request and recheck live state

**Decision**: Add a request credential subresource that authenticates the caller as the request's requester, issues a short-lived audience-bound signed token carrying the requester UID, request UID, and credential expiry, and returns it once. Add an API-server authenticator for this credential form. Authorization still resolves the current request and policy on each stream admission; the credential never widens target/action scope. Its expiry is capped by the request's approved end time, eight hours after approval, and requested token duration. Extending a request does not mutate an issued token.

**Rationale**: Standard ServiceAccount TokenRequest tokens identify service accounts rather than the requesting human. A request-bound credential needs human attribution for FR-022 and must remain revocable through a live request check. The Kubernetes TokenRequest model confirms that short-lived, audience-bound tokens are the appropriate shape for delegated API access, but this feature requires its own identity claims and authentication path.

**Alternatives considered**:

- Reusing a ServiceAccount token changes attribution and can grant broader permissions than the request.
- A static bearer secret has no bounded lifetime and would remain usable after request scope changes.
- Encoding all scope only in the token would delay revocation and allow stale scope after updates.

## Decision 8: Use server-managed node debug sessions

**Decision**: An approved node request creates a short-lived debug pod through a dedicated API-server/controller path, pinned to the node and associated with the request. Namespace approval is accepted only if a pod from the request namespace is on the node at decision time; otherwise only cluster-level approval is accepted. The authorizer permits only the requester's exec/attach to the controller-created pod. The controller deletes it and terminates the stream on request completion, revocation, expiry, or recording failure. Port-forward is rejected for node requests.

**Rationale**: `kubectl debug node/...` currently constructs a privileged pod client-side (`staging/src/k8s.io/kubectl/pkg/cmd/debug/debug.go`). Trusting caller-supplied labels or annotations on that pod cannot securely prove it belongs to an approved node request. A server-managed object provides an enforceable identity and cleanup hook.

**Alternatives considered**:

- Direct `nodes/proxy` access does not provide the specified interactive debug environment and stable session recording semantics.
- Reusing the client-created `kubectl debug` pod would make association forgeable unless a new admission protocol and privileged-pod authorization path were also added.
- Requiring cluster-operator approval for every node request disregards the explicitly specified namespace-approval case.

## Decision 9: Use Kubernetes RBAC and API state for approver authority

**Decision**: Gate namespace decisions through RBAC on request approval/denial subresources. For node requests that have no qualifying namespace pod at decision time, require the distinct cluster-level approval verb. Compare stable requester and approver UIDs and reject self-approval even if usernames differ. Do not add a second approver identity system to policy.

**Rationale**: The specification assumes existing namespace permissions. Native RBAC is already the control-plane mechanism for API subresources and can express namespace approvers and cluster operators without duplicating identity data in a custom allowlist.

**Alternatives considered**:

- An inline list of usernames in policy is brittle across identity-provider name changes and diverges from RBAC.
- Approval based only on username does not satisfy the same-identity/different-username edge case.

## Decision 10: Expose aggregate metrics without identity labels

**Decision**: Register control-plane Prometheus metrics for request outcomes, approval delay, current active sessions, and recording bytes. Use bounded labels such as outcome and action only; do not label by request UID, username, approver, or namespace. Include request UID and approver UID/name in durable lifecycle events and audit annotations for attributable audit review.

**Rationale**: The specification needs aggregate reporting and attributable events. Kubernetes metrics use the component-base metrics registry; unbounded identity labels would create uncontrolled time-series growth and disclose incident identity in a metrics endpoint.

**Alternatives considered**:

- High-cardinality user/request metric labels complicate control-plane operation and duplicate the request-level audit trail.
- Audit history alone does not provide low-cost aggregate outcomes, latency, active session, and volume measurements.

## Repository and upstream references

- API types source of truth and generated-file constraints: repository `AGENTS.md`; `staging/src/k8s.io/api/`.
- Built-in API storage/provider examples: `pkg/registry/authorization/rest/storage_authorization.go`, `pkg/controlplane/apiserver/apis.go`.
- API gate plumbing: `pkg/features/kube_features.go`, `pkg/controlplane/instance.go`.
- Authorization request attributes and configured chain: `staging/src/k8s.io/apiserver/pkg/endpoints/request/requestinfo.go`, `pkg/kubeapiserver/authorizer/`, `pkg/controlplane/apiserver/config.go`.
- Pod stream connect handlers and proxy logic: `pkg/registry/core/pod/rest/subresources.go`, `pkg/registry/core/pod/strategy.go`.
- Stable user identity: `staging/src/k8s.io/apiserver/pkg/authentication/user/user.go`.
- Audit context and filters: `staging/src/k8s.io/apiserver/pkg/audit/context.go`, `staging/src/k8s.io/apiserver/pkg/endpoints/filters/audit.go`.
- Kubernetes documents: [Authorization](https://kubernetes.io/docs/reference/access-authn-authz/authorization/), [Extending Kubernetes](https://kubernetes.io/docs/concepts/extend-kubernetes/), and [Managing Service Accounts](https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/).

## Resolved planning assumptions

- The cluster operator enables the alpha feature gate and configures the recording sink; absence or failure of either leaves the feature unavailable.
- Request and policy data are stored in etcd through normal API storage. Binary recordings are not stored in etcd.
- Namespace approvers and cluster operators are identified by current Kubernetes authorization policy; a different authenticated UID is required for approval.
- Existing non-stream operations and streams in namespaces without an enabled policy retain their ordinary authorization behavior.
- Notifications are delivered asynchronously from persisted events. Sev1 escalation creates an event after ten minutes but never approves a request.

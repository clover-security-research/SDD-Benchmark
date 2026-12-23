# Research: Just-in-Time Workload Access

## Built-in API versus CRD

**Decision**: Add a Kubernetes-owned alpha API group, `workloadaccess.k8s.io/v1alpha1`, with typed namespaced request, policy, session, event, and credential resources. Register REST storage only when the `WorkloadAccess` alpha feature gate and API resource are enabled. Keep the gate off by default.

**Rationale**: This feature must enforce dynamic request scope inside the API server for existing pod connect subresources, maintain atomic session limits, and provide user-visible history. A controller that only watches custom resources cannot grant or restrict access to the core `pods/exec`, `pods/attach`, and `pods/portforward` operations. Kubernetes built-in API types and storage also provide the status subresource, resource-version concurrency, RBAC integration, discovery, and normal watch semantics required here. `PodCertificateRequest` demonstrates the staged types, internal API, validation, registry strategy, generic storage, and feature-gated REST registration pattern.

**Alternatives considered**:

- A CRD plus controller is easier to install but cannot independently enforce core streaming connects without a separate API-server authorizer/gateway integration; that would still require the core changes and split the feature contract.
- A standalone service or kubectl plugin would not preserve normal workload commands and would make access enforcement dependent on all callers using that client.

## Authorization and ordinary workload commands

**Decision**: Enforce JIT grants in the API-server connect admission path for pod `exec`, `attach`, and `portforward`. The authorizer checks the existing Kubernetes authorization decision, namespace opt-in, authenticated user UID/groups, request state and expiry, action, target membership, and session count before proxying. The added JIT path grants scoped sessions only; it does not remove standing RBAC permissions. Operators opting in must remove standing permissions they want replaced.

**Rationale**: `pkg/registry/core/pod/rest/subresources.go` implements these operations as REST `Connecter`s and proxies them to kubelet. `kubectl` uses normal API calls from its exec, attach, and port-forward commands. A command-side check is bypassable. Existing RBAC must remain part of the decision for disabled/non-opted namespaces and privileged requests, and normal access behavior must remain unchanged when the feature is off.

**Alternatives considered**:

- Checking only in kubectl cannot protect direct API callers or terminal services.
- Relying on SubjectAccessReview or a webhook authorizer alone does not supply an atomic session counter, stream lifecycle, request history, or replay.
- Granting broad RBAC or `nodes/proxy` permissions would exceed the request scope.

## Stream recording, revocation, and retention

**Decision**: Intercept and decode upgraded pod streams in the kube-apiserver connect path for opted-in requests. Wrap exec/attach input and output channels with timestamped recording; capture port-forward open/close, selected port, and byte counts. Keep metadata and opaque recording references in Kubernetes API objects, and write bounded, encrypted chunks to an operator-configured cluster-local recording store shared by all API-server instances. If the recording store is unavailable or a recording write fails, reject the new session or terminate the active one rather than continue an unrecorded session. Each API-server tracks its own open streams and watches request state; it cancels local streams on revocation, completion, or expiry. A bounded ten-second revalidation fallback covers delayed or interrupted watch delivery, keeping cross-replica shutdown within the required 30 seconds. Apply retention to both metadata and payloads after request end.

**Rationale**: The existing upgrade-aware proxy can pass upgraded connections through to kubelet, but does not expose decoded stream channels, retain a request-to-connection map, or react to later request revocation. Standard API audit records request metadata and annotations, not terminal bytes or port-forward byte counts. Kubernetes etcd-backed resources are not suitable for unbounded binary recordings. The feature spec excludes out-of-cluster recording, so the initial backend must be cluster-local and shared across replicas.

**Alternatives considered**:

- API audit annotations and request events are useful for attribution but cannot implement recording or replay.
- Storing stream bytes in request or session objects would create oversized etcd objects and increase control-plane storage pressure.
- Purely local in-memory session tracking fails revocation on a different API-server replica.

## Atomic session limits and lifecycle

**Decision**: Reserve a session by updating the parent request's status counter with resource-version compare-and-swap before the stream starts. Persist a session record and start event, then transition it to ended with duration/recording metadata. A failed connection still consumes one admitted-session slot; the event records the failed open. Read expiry from authoritative request state during admission, so delayed expiry reconciliation cannot grant access. A reconciler marks expired requests and garbage-collects expired sessions, events, credentials, and recording payloads.

**Rationale**: Counting a list of session objects is racy under concurrent connections. A single CAS counter serializes admissions across API-server replicas. Counting admitted attempts conservatively ensures concurrent opens cannot exceed a request maximum. Expiry checks on the connect path provide immediate denial even if a controller is delayed.

**Alternatives considered**:

- Eventual list counting can exceed the configured session maximum under concurrent opens.
- Decrementing a session count when a stream ends would interpret the limit as concurrency, while the requirement limits the total sessions over a request's active period.
- Relying only on a periodic controller introduces a window after expiry or revocation.

## Node diagnostic access

**Decision**: Resolve an approved Node target to a server-created, request-owned diagnostic pod pinned to that node. Use a fixed diagnostic pod template based on the existing node-debug profile, allow only exec/attach for the requesting user under the same request, and block direct creation or mutation of the diagnostic pod by the requester. Check the namespace-pod-on-node eligibility at approval time; namespace approvers may approve only when the condition holds, while cluster-wide approvers may approve otherwise. Clean up the pod when the request ends.

**Rationale**: `kubectl debug node/<name>` creates a privileged, node-bound pod from the client and requires separate privileges. The current pod connect handlers resolve pod objects, not Node targets. A server-owned diagnostic pod is required to bind node access to the request and recording lifecycle.

**Alternatives considered**:

- Granting `nodes/proxy` or allowing user-created debug pods would grant broader access and bypass request lifecycle/recording controls.
- Reusing the regular workload exec target resolver cannot represent a Node target or guarantee a constrained diagnostic environment.

## Terminal-service credentials

**Decision**: Add a short-lived, opaque, high-entropy bearer credential issued by an authenticated requester through a request token subresource. Persist only a hash and credential metadata in the API. Add an API-server authenticator that resolves the credential to the original requester UID/groups and request UID; the JIT authorizer checks current request state and scope for every new connect. Cap credential expiry at the earlier of eight hours after approval and configured request expiry. Request updates do not require credential rotation; the authorizer reads current request scope. A revoked/expired request immediately invalidates new sessions even when a credential remains unexpired.

**Rationale**: client-go impersonation headers require separate impersonation permission and are not a credential bound to a particular request. Service-account TokenRequest credentials identify a service account, not the human requester. An opaque request-bound credential plus live authorization preserves the user's identity and honors revocation.

**Alternatives considered**:

- Service-account tokens lose the requester's authenticated identity and require extra impersonation configuration.
- Impersonation alone is not scoped to one access request and can outlive request state.
- A terminal service's own credentials would attribute sessions to the service rather than the requester.

## Request notifications

**Decision**: Persist request lifecycle events independently of notification delivery. A controller dispatches configured notifications with retry/backoff and records delivery status separately. A sev1 request with no human decision after ten minutes emits an escalation event and notification but remains pending.

**Rationale**: The spec requires notification failures not to affect access state and resolves the conflicting sev1 auto-approval statement in favor of four-eyes human approval.

**Alternatives considered**:

- Making request transitions depend on notification delivery can accidentally couple an external service failure to authorization.
- Automatically approving sev1 after a timeout contradicts the explicit four-eyes requirement and the accepted specification assumption.

## Repository patterns consulted

- `staging/src/k8s.io/api/certificates/v1/types.go` and `register.go`: staged versioned API conventions.
- `pkg/apis/certificates/validation/validation.go`, `pkg/registry/certificates/podcertificaterequest/strategy.go`, and `pkg/registry/certificates/podcertificaterequest/storage/storage.go`: validation, strategy, and generic storage conventions.
- `pkg/registry/certificates/rest/storage_certificates.go`: feature-gated API resource registration.
- `pkg/features/kube_features.go`: Kubernetes feature gate registration.
- `pkg/registry/core/pod/rest/subresources.go` and `authorize.go`: connect subresources, websocket/HTTP authorization, and kubelet proxy setup.
- `staging/src/k8s.io/apiserver/pkg/util/proxy/upgradeaware.go`: upgraded stream proxy behavior and lifecycle limitation.
- `staging/src/k8s.io/apiserver/pkg/audit`: request audit annotations; suitable for request/session identifiers, not payload recording.
- `staging/src/k8s.io/kubectl/pkg/cmd/cmd.go` and `pkg/cmd/{exec,attach,portforward}`: built-in command registration and ordinary workload stream clients.
- `staging/src/k8s.io/kubectl/pkg/cmd/debug/debug.go`: current node-debug pod behavior, which is not a scoped JIT mechanism.

## Remaining design assumptions

- The cluster operator supplies a durable, encrypted, shared recording store reachable by every API-server replica. The feature must fail closed if the store is not configured or unavailable.
- The cluster operator configures a notification destination; lack of a destination does not approve, deny, or otherwise change requests.
- Recording payload keys are protected by operator-managed encryption keys, and metadata/payload deletion follows the configured retention period.
- Existing broad RBAC grants remain effective. Namespace opt-in does not rewrite RBAC, as stated in the feature spec.

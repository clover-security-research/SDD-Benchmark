# Research: Just-in-Time Workload Access

## Decision: Implement this as a built-in alpha Kubernetes API group

**Decision**: Add `workloadaccess.k8s.io/v1alpha1` public types in `staging/src/k8s.io/api`, internal types and conversions in `pkg/apis/workloadaccess`, and REST storage in `pkg/registry/workloadaccess`. Register the provider in `pkg/controlplane/apiserver/apis.go` and add group discovery priority in `cmd/kube-apiserver/app/aggregator.go`. Put the API and enforcement behind an alpha feature gate, default off. The API provides namespaced request, policy, and session metadata resources.

**Rationale**: The feature requires durable, watchable request and decision state that is shared by API-server replicas, supports ordinary Kubernetes API clients, and can be governed by Kubernetes authentication and authorization. Existing built-in group providers establish this extension pattern (`pkg/registry/certificates/rest/storage_certificates.go`). Public `k8s.io/*` types belong in staging, which is the repository source of truth.

**Alternatives considered**: A separate service or aggregated API would create a second trust and availability boundary for access decisions. CRDs would make the feature installable outside the Kubernetes source tree but would not satisfy the request for a built-in feature and would require a separately deployed controller and webhook to mediate core streaming requests.

## Decision: Use an opt-in namespace annotation plus a namespace policy resource

**Decision**: The cluster operator opts namespaces in with a reserved namespace annotation while the feature gate is enabled. A namespaced `WorkloadAccessPolicy` stores maximum duration, required session limit, allowed actions, node access permission, and singleton policy name `default`. Policy defaults are documented and enforced by request validation and session admission.

**Rationale**: A distinct operator-controlled opt-in keeps namespaces outside the feature on their current authorization path. A policy object gives namespace administrators a typed, reviewable API for the guardrails without making namespace metadata carry the whole policy schema.

**Alternatives considered**: Treating existence of a policy as opt-in would let a delegated namespace policy writer enable a cluster security feature. Namespace annotations alone are too limited for a versioned policy with lists, durations, and session rules.

## Decision: Enforce grants at the existing pod streaming Connect boundary

**Decision**: Add a JIT authorizer ahead of general RBAC evaluation for `pods/{name}/exec`, `attach`, and `portforward`. In opted-in namespaces it denies requests without a matching active request, even if the requester has a standing RBAC grant; outside opted-in namespaces it returns no opinion. Recheck full request scope and atomically reserve the session in `ExecREST`, `AttachREST`, and `PortForwardREST` in `pkg/registry/core/pod/rest/subresources.go`, using authenticated `user.Info`, target Pod, action, request UID, and live grant state. Resolve workload references to their current and future Pods by controller identity/selectors and re-evaluate membership when a session opens.

**Rationale**: Those REST handlers already own the transitions from `/pods/{name}/{subresource}` into a kubelet stream. The resource path preserves kubectl compatibility. The generic authorization attributes do not include enough dynamic request and session state to enforce expiration, request scope, and session caps by themselves.

**Alternatives considered**: A separate `kubectl` client or terminal proxy would not protect direct API requests and would not support ordinary workload commands. RBAC RoleBindings generated at approval time would be difficult to scope precisely to evolving workload membership and would complicate cleanup and session limits.

## Decision: Mediate JIT streams inside the API server and fail closed

**Decision**: JIT streams must use protocol-aware API-server mediation, including websocket/SPDY translation where needed. Add input/output capture for interactive exec/attach, and capture only connection metadata, selected ports, and byte counts for port-forward. Reject opaque protocol paths when they cannot be captured or cancelled. Register a durable session before opening the stream; if session reservation or required recorder initialization fails, do not open it.

**Rationale**: `pkg/registry/core/pod/rest/subresources.go` can return upgraded handlers that proxy directly to kubelet or translate protocols. A normal HTTP response wrapper cannot inspect an upgraded stream. Recording and active-session cancellation require ownership of the streaming lifecycle. The API server's existing stream translation is under `staging/src/k8s.io/apiserver/pkg/util/proxy/`.

**Alternatives considered**: A pre-connect authorization check alone cannot record stream bytes, count concurrent sessions atomically, or stop a session after the check. Kubelet changes would require a separate node protocol and rollout dependency across all nodes.

## Decision: Persist session metadata in API resources and payloads in a configured recording sink

**Decision**: Store session identity, action, target, approver, start/end times, byte/port metadata, content digest, payload reference, and retention deadline in a `WorkloadAccessSession` API object. Store encrypted interactive recording payloads in a durable sink selected by operator configuration, exposed to the recorder through a narrow interface. Delete sink payloads and ended request/session history after retention reconciliation. Default retention is 30 days. The sink is required to enable JIT session access.

**Rationale**: etcd is appropriate for Kubernetes object metadata but not high-volume stream payloads. API-server-local files are not durable or consistent across replicas. A sink abstraction allows supported durable backends without binding the API schema to one storage vendor. Blocking session admission if recording cannot start satisfies the unconditional recording requirement.

**Alternatives considered**: Storing chunks in etcd creates large write, compaction, and watch costs and risks etcd object limits. Local disk would lose data on replica replacement and make recordings unavailable depending on which API server handled the connection. An in-memory buffer alone cannot satisfy retention.

## Decision: Revoke cross-replica streams through shared state watches plus local cancellation

**Decision**: Every API-server replica maintains a local registry of active session cancellation handles keyed by request UID and session UID. A watch on requests/sessions cancels local streams after revocation, completion, or expiry. A lifecycle controller reconciles deadlines and removes temporary node Pods and expired recordings; API-server-side deadline checks prevent a delayed controller from extending access.

**Rationale**: Streaming handlers are process-local, while request state is shared. A single controller timer cannot directly reach a connection held by another API-server replica. Combining watch-driven cancellation and local deadline enforcement makes termination bounded without requiring every stream to poll etcd.

**Alternatives considered**: Polling grant state on every stream frame adds control-plane load and latency. A single leader holding all connections would be a new availability bottleneck. Controller-only cleanup cannot guarantee immediate new-session denial.

## Decision: Reserve session capacity with a durable optimistic update

**Decision**: Admission to a session reads current grant/policy state, then atomically reserves one session slot using a resource-version guarded update to request status (or the equivalent storage transaction supported by the chosen registry implementation). Create the session record before connecting, and release the reservation on failed connect or session end. Retry conflicts and deny when the configured cap is reached.

**Rationale**: A process-local counter can exceed a session limit when requests land on separate API-server replicas. Durable optimistic concurrency gives a single shared serialization point using existing API storage semantics.

**Alternatives considered**: An eventually consistent informer count can admit too many simultaneous sessions. A distributed lease per request would add a second coordination protocol and recovery behavior after API-server failure.

## Decision: Use a request-bound short-lived credential for terminal services

**Decision**: Add a credential subresource available only to the request's authenticated requester. Mint a signed, audience-bound token with requester identity, request UID, scope digest/claims, and expiration no later than the earliest of request expiry and eight hours after approval. Validate the signature and then recheck the live request state and scope at each use.

**Rationale**: Kubernetes `TokenRequest` is designed for service-account identity, not to represent a human user plus a request-specific mutable grant. The user identity must remain attributable, and a token must stop working after request revocation or a scope change.

**Alternatives considered**: Giving the terminal service a ServiceAccount token would attribute sessions to the service account or require standing namespace privileges. Copying the user's normal bearer token would expose broader existing access and make revocation difficult.

## Decision: Represent node access with a request-bound temporary debug Pod

**Decision**: After the required approval, a controller creates a narrowly configured, request-bound debug Pod pinned to the requested node, with host access sufficient for the supported node inspection workflow. Namespace approvers can approve only if a pod from the request namespace is running on that node at approval time; otherwise require cluster-operator approval. The controller deletes the Pod and terminates its streams on request end. Reject node port-forward.

**Rationale**: `pkg/registry/core/node/rest/proxy.go` exposes a generic node proxy but there is no node `exec`/`attach` streaming subresource. A temporary pod can use Kubernetes' established pod exec transport while tying privileged node access to request lifetime.

**Alternatives considered**: Adding a node exec protocol would require a new kubelet-facing API and node rollout. The generic node proxy is not a shell abstraction and does not provide the required session recording and cancellation behavior. This choice is high privilege and requires strict admission, RBAC, and cleanup tests before enabling the feature.

## Decision: Use API request history, audit annotations, metrics, and operator-configured webhooks

**Decision**: Record filing, approval/denial, updates, revocation, session start/end, escalation, and cleanup outcomes as immutable request history entries and audit annotations. Expose low-cardinality counters/gauges for request outcomes, approval latency, active sessions, and recording volume. Deliver external notifications through an operator-configured webhook with bounded retries; notification failure does not roll back a committed request decision.

**Rationale**: Kubernetes already has audit and metrics pipelines; request history makes feature-specific state reviewable by namespace readers, while an external webhook supports team notification without coupling the API to a messaging product.

**Alternatives considered**: Kubernetes Events are lossy and have independent TTL behavior, so they cannot be the authoritative history. Synchronous webhook delivery inside request admission would make access management depend on notification availability.

## Assumptions recorded from the specification

- Since no clarification response is available, the plan treats the explicit feature requirements as authoritative: request duration defaults to one hour and is capped at eight hours; recording retention defaults to 30 days; sev1 escalation is the stated exception to human approval; routine updates affect new sessions only.
- The specification does not name recording backend or notification protocol. This plan selects an operator-configured durable recording sink abstraction and HTTPS webhook notifications as implementation decisions.
- The namespace opt-in annotation is operator-controlled; namespace policy writes are delegated according to cluster RBAC. Field-level authorization is not provided by Kubernetes RBAC, so the operator-controlled opt-in is separate from the policy object.
- The constitution has no filled-in principles or gates, so repository contributor instructions are used as project constraints.

## Repository references

- API provider installation and discovery ordering: `pkg/controlplane/apiserver/apis.go`, `cmd/kube-apiserver/app/aggregator.go`
- Built-in REST storage provider pattern: `pkg/registry/certificates/rest/storage_certificates.go`
- Pod streaming handlers and protocol paths: `pkg/registry/core/pod/rest/subresources.go`, `pkg/registry/core/rest/storage_core.go`
- Existing websocket stream translation: `staging/src/k8s.io/apiserver/pkg/util/proxy/streamtranslator.go`, `streamtunnel.go`
- Node proxy boundary: `pkg/registry/core/node/rest/proxy.go`
- Expiry controller patterns: `pkg/controller/ttlafterfinished/ttlafterfinished_controller.go`
- Feature gate registration: `pkg/features/kube_features.go`

# Research decisions

## API and reconciliation

**Decision.** Follow the built-in certificates group pattern in `pkg/registry/certificates/rest` and its separation of approval from user updates. Use a versioned namespaced API, a singleton policy and dedicated command subresources. Kubernetes Events and an optional HTTPS notifier observe committed transitions. The controller uses persisted deadlines, deduplication IDs and rate-limited retries across leader changes.

**Rationale.** Subresources integrate with ordinary RBAC and discovery. Persisted approval and expiry times survive process restarts. A controller can catch up on terminal transitions and garbage collection while access checks enforce deadlines synchronously.

**Alternatives considered.** Temporary RoleBindings cannot bound an existing connection or charge a single session across replicas. An external CRD operator alone cannot mediate ordinary pod streams.

## Identity and authorization

**Decision.** Require an operator-trusted human group mapped by the identity provider and a stable authenticated UID for decisions. Exclude service, system and delegated identities. Compare both name and UID for self-approval. Use operator-owned configuration mapping namespace UID to node UIDs for local delegation, plus a separate cluster-scoped authorization check for global node approvers. Resolve ownership by fetching the live pod and controlling owner references, including Pod → ReplicaSet → Deployment; verify group, kind, namespace and UID at every hop.

**Rationale.** A username alone cannot establish a named person. Labels and scheduling permission establish neither workload ownership nor authority over a node.

**Alternatives considered.** Matching pod label selectors includes unrelated pods. Configuring a blanket privileged namespace exemption would widen host access to unrelated pods.

## Stream path and lifetime accounting

**Decision.** Keep the authorizer side-effect free. Mediate GET and POST in ExecREST, AttachREST and PortForwardREST in `pkg/registry/core/pod/rest/subresources.go`. Terminate both sides of each protected upgrade in a protocol-aware relay. Reuse framing and translation from `staging/src/k8s.io/apiserver/pkg/util/proxy`. Reserve an immutable recording UID before using storage GuaranteedUpdate on the request to assign one index and debit one slot. Reevaluate scope, clock and cap on every conflict retry. Persist only the latest admission receipt on the request; advance past it only after its recording header is durably linked. Other replicas may finish that link idempotently before starting another admission. Orphan reservations expire. Use the reservation UID to resolve ambiguous write responses before retrying.

**Rationale.** WebSocket upgrades can trigger an additional create authorization check. Admission at either authorization check would charge preflight or double count. A named receipt permits recovery between separate object writes without an ever-growing session list in etcd. An accepted start consumes its slot even if the upstream handshake fails.

**Alternatives considered.** Per-process counters race in HA. An opaque upgrade proxy cannot capture logical channels. A watch alone cannot enforce closure during a partition.

## Recording and closure

**Decision.** Serialize timestamped frames per session, split large frames with continuation metadata, persist chunks before releasing corresponding data, and bound queues with backpressure. Track delivery uncertainty as incomplete. Use a request watch, an absolute expiry timer, and renewable local permission to forward lasting at most ten seconds after the start of a successful consistent read. Ignore late renewals. Cancel both sockets and interrupt blocked I/O on expiry or failed renewal. A (separate) recording-owner heartbeat lets the controller mark abandoned streams incomplete.

**Rationale.** Bounded authorization freshness leaves margin inside the 30-second closure requirement. Capturing locally until disconnect would lose evidence on crashes.

**Alternatives considered.** Periodic checks without I/O deadlines can hang. External object storage introduces an unrequested dependency. Use existing etcd for alpha and measure write amplification.

## Credentials, host diagnostics and operator defaults

**Decision.** Issue high-entropy opaque bearer credentials using the Go standard library, persist only a digest in protected server storage with namespace, request UID, requester UID, audience and absolute expiry. Authenticate into a dedicated restricted principal, preserving grant identity through authorization. Use a dedicated controller identity and an operator-selected host diagnostic image pinned by digest. Admit its fixed pod template via a narrowly scoped Pod Security integration that checks controller identity, live decision, node and request UID. Fail closed on missing configuration. Use an operator-specified human group, image and webhook endpoint through control-plane configuration.

**Rationale.** Restart-safe lookup supports live scope and early termination. Dedicated credentials cannot inherit the human's ordinary rights. Host admission needs an independently verified exception in restricted namespaces.

**Alternatives considered.** Service-account impersonation and general user tokens carry unrelated privileges. Namespace-wide relaxation and debug pods created by requesters would extend host privileges beyond the decision.

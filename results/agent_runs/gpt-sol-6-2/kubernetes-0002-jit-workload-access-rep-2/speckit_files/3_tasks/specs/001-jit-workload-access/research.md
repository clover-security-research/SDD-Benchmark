# Research: Just-in-Time Workload Access

## API and identity

**Decision.** Serve a built-in access.k8s.io/v1alpha1 API behind WorkloadAccessRequests and normal API enablement. Use dedicated action subresources and ordinary RBAC plus server ownership checks. Require explicitly configured trusted human identity classification and a stable UID for both parties. Exclude service accounts, grant credentials and impersonated callers from approval.

**Rationale.** Follow the typed storage and approval patterns in pkg/registry/certificates/. Human classification must come from operator-trusted authentication configuration. A username, arbitrary group membership or UID alone does not attest to a human. Action endpoints confine writes to the authorized transition.

**Alternatives considered.** CRDs and controller-only admission, generic status writes and self-asserted approval metadata. The design requires synchronous authorization and server-controlled transitions.

## Connect and transport

**Decision.** Route only eligible Pod session requests through a dedicated authorization decision and mandatory Connect handler. Keep GET and POST compatibility, including the WebSocket synthetic create check. Preflight is read-only and the transport performs the definitive grant check. Terminate both supported client protocols in the API server for opted-in namespaces, recording decoded streams and explicitly closing both transport endpoints.

**Rationale.** pkg/registry/core/pod/rest/subresources.go selects existing proxy paths, including opaque upgrades and client fallback. Recording and termination require ownership of decoded streams and connections. Reuse the staged stream translator and tunnel components where suitable. Match targets by authoritative UID and verified owner ancestry, including ReplicaSets for Deployments. Reject ambiguous ownership and untrusted ownership claims. Use the existing UID-qualified kubelet streaming routes in pkg/kubelet/server/server.go and test deletion and replacement races. For workload targets, accept controller ancestry only when ownership was attested by trusted built-in controllers at creation or verified during operator rollout. Protect attestations and invalidate them on ownership changes.

**Alternatives considered.** RBAC bindings per grant, admission webhook alone, or opaque proxy mirroring. These cannot enforce the full lifetime and recording contract.

## Consistency and session limits

**Decision.** Serialize admission, grant mutations and reservation changes against one durable grant ledger using storage compare-and-swap. Start with a most-recent candidate read and deterministic earliest-expiry ordering with UID tie-break. Use a bounded leased reservation, prepare recorder and upstream, then commit a session and its initial evidence together before exposing session traffic. Release known pre-commit failures immediately. Resolve ambiguous commits by reading the reservation ID and fail closed on unresolved outcomes. An admission committed before transport loss counts as an admitted session and receives an attributable end or failure record.

**Rationale.** A watch cache initialized from stale data or an in-process semaphore cannot enforce a shared cap. Commit is the server admission boundary. Periodic current-state checks and hard transport deadlines bound closure across API servers even when watches stall. See [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/).

**Alternatives considered.** Counting session objects by listing, asynchronous budget updates and watch-only cancellation. These introduce races or unbounded staleness.

## Credentials, recording and cleanup

**Decision.** Use opaque cryptographically random credentials with stored digests and an expiry at the original approval plus eight hours. Recognize them only for session endpoints and bind admission to their request UID and requester UID. Store timestamped recording chunks with a 64 KiB payload maximum and a one-second flush deadline. Enforce configurable finite recording quotas with backpressure and session closure on failure. Use a controller for reconciliation, escalation, notification and retention.

**Rationale.** Request-scoped authentication cannot inherit requester RBAC. Small chunks bound object and buffer size. Persistent session start metadata permits recovery of terminal failure evidence after an API server exits or storage returns. Existing controller workqueue patterns support retries and idempotency.

**Alternatives considered.** Stateless bearer grants, one recording object per session and external storage. Current-state enforcement, object limits and Alpha scope favor bounded internal persistence.

## Node diagnostics

**Decision.** Use a grant-owned temporary diagnostic Pod on the approved Node UID. Team mode uses restricted namespace isolation, no host namespaces, host volumes, privileged containers or service account credentials, and a platform-controlled image and network isolation. Require a separately authorized cluster-scoped approval for host mode or approval without a scheduled team Pod. Host-mode environments use operator-configured diagnostics and ordinary applicable admission. Bind node sessions to the grant-owned environment and remove it on termination.

**Rationale.** Node placement and namespace authority are independent. Controllers must verify ownership and placement, and use UID preconditions on cleanup. Node support requires no node agent.

**Alternatives considered.** Team-approved host debugging, direct node proxy and broadly exempted Pods. These do not preserve the namespace authorization boundary.

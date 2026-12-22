# Research — Just-in-Time Workload Access

## Authorization and identity

**Decision** — Add a workload-aware authorization wrapper in the kube-apiserver. Evaluate the gate, operator configuration and namespace enrollment before ordinary authorization can allow an enrolled Pod connect operation. Route eligible grant-backed requests to a second, authoritative admission check in the connect handler. Normalize GET and POST connect routes across WebSocket and SPDY. Keep the ordinary authorization chain for unrelated operations and unenrolled namespaces. Use admission and registry strategies for request writes, with dedicated action subresources and ownership-filtered reads before pagination and watch delivery.

**Rationale** — The filter in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/authorization.go` runs before Pod REST handlers. RBAC alone cannot express owner-based reads or override an earlier standing allow. The Pod handlers in `pkg/registry/core/pod/rest/subresources.go` already own the supported streaming entry points. Resolve workload ownership using controller owner references and verified UIDs, including Deployment → ReplicaSet → Pod and CronJob-independent Job → Pod resolution.

**Alternatives considered** — An RBAC allow rule alone cannot enforce enrollment. Admission alone cannot enable a covered request after a standard authorization rejection. Label matching would admit unrelated Pods with matching labels.

## Durable admission and recording

**Decision** — Use existing etcd storage and a compare-and-swap update on a bounded per-request ledger for reservation, final admission, and end-state fencing. Store recording chunks separately in the same backing store. Write a durable recording header before committing admission, and make commit the single point at which the stream can become usable. Stage backend handshakes behind the proxy and suppress client success and byte flow until commit. Reserve allowance before attempting setup, release on pre-commit failure, and use expiring, fenced reservation IDs for crash recovery. Once committed, a session counts even if transport drops before the client observes success.

**Rationale** — Request edits, terminal transitions and admission need a common serialization point across servers. Durable setup keeps recording initialization out of the successful-open failure window. Session ID makes retries idempotent. A replay reader uses committed metadata and never returns orphan setup records.

**Alternatives considered** — Server-local counters race across replicas. Appending all recording bytes to request status would compound watch traffic and hit object limits. Incrementing only after client-visible success would permit overbooking.

## Expiry, retention and notifications

**Decision** — Check authoritative state on every open and supervise established streams with a watch plus bounded periodic revalidation. Use approval-relative expiry as the effective deadline even before reconciliation records it. Use kube-controller-manager leader election and keyed reconciliation for expiry, cleanup and sev1 escalation. Persist action identifiers and retry configured notifications with stable deduplication keys. Store chunks in bounded batches, initially targeting 64 KiB or one second of data, whichever comes first. Apply bounded buffering, quotas and backpressure. Close streams on storage failure and reconcile their terminal history from durable session headers.

**Rationale** — Informer delay must not extend eligibility. Durable identifiers make controller failover and duplicate delivery manageable. The supplied spec mentions a PRD chunk-size input without specifying a value. The initial size is an Alpha design assumption subject to load tests.

**Alternatives considered** — Watching state alone gives no bound during watch loss. External recording storage would expand the Alpha deployment boundary. Kubernetes Events alone cannot provide authoritative history across retention.

## Delegation and node diagnostics

**Decision** — Mint random opaque bearer credentials, store only their verifiers, and authenticate them as a dedicated grant-bound principal carrying requester attribution. Apply a mandatory authorization restriction before RBAC and revalidate grant state at connect. Approve each node UID separately and have a controller create a restricted, API-server-managed diagnostic Pod on that node. Serve read-only namespace-filtered diagnostics through a purpose-built container. Deny host namespace, host filesystem, devices, elevated capabilities and general kubelet credentials. Preserve approved running sessions on target removal and clean up after the final session or request termination.

**Rationale** — A separate principal prevents an issued credential from inheriting unrelated user RBAC. An isolated diagnostic Pod uses the existing stream stack and limits access to the requesting namespace. Approvers require a trusted human identity attestation from operator-configured authentication and distinct nonempty UIDs.

**Alternatives considered** — Impersonation or reusing a user token would broaden delegated privileges. Privileged node debug would break host isolation. Treating arbitrary non-service-account usernames as humans would leave approval identity unverified.

# Research: Cross-Namespace Secret Sharing

## API and admission

- **Decision** — Serve namespaced built-in resources in `sharing.k8s.io/v1alpha1`, with status subresources and normal list/watch, discovery, and RBAC. Gate serving, admission integration, controller startup, and peer operations with `CrossNamespaceSecretSharing`. Use the initial alpha version as the storage version.
- **Rationale** — This follows built-in group storage, registration and code generation conventions and keeps source access inside the control plane. Local import admission uses current export and namespace reads and records the admitted export UID. Protect controller-set fields from user mutation. Treat any immutable authorization snapshot as part of the import, so a reconciliation retry or controller restart cannot turn an existing local pull into a fresh request.
- **Alternatives considered** — A CRD and webhook would require a separate installation and lifecycle. Authorizing local pulls only on reconciliation would lose the specified admission-time rejection and grandfathering semantics.

## Namespace grants and push

- **Decision** — Use namespace names plus a standard LabelSelector. Distinguish a missing selector from an empty selector. Make the three system namespaces the default exclusions for selector grants and all push delivery. Represent push consent and bootstrap as protected namespace metadata. Bootstrap uses an operator-provisioned grant naming the source namespace, owner opt-in, and namespace creation age strictly below 15 minutes.
- **Rationale** — Namespace labels can drive selection and informer events. Security-sensitive opt-ins need a distinct write boundary, including checks on initial namespace creation. Explicit name grants can still authorize pull into an excluded namespace.
- **Alternatives considered** — An ordinary editable label could grant access. Periodic namespace scanning alone would increase rollout latency and API load.

## Ownership and reconciliation

- **Decision** — Use informer indexes, a rate-limited workqueue and a periodic eligibility sweep capped at ten minutes. Model push as a controller-created import with stable identity for the export UID and destination namespace. Use a controller-protected destination marker with import name and UID, delete-event reconciliation, and a bounded orphan repair sweep. Live-read the binding before cleanup and delete with destination UID/resourceVersion preconditions. Gate the sweep with the controller. Use a destination-owner-authorized, single-use adoption grant bound to the existing object's UID and specific publication.
- **Rationale** — One reconciliation path handles materialization, status and cleanup. A full candidate can be validated in memory before a single atomic destination write. UID checks prevent a delayed delete or retry from touching a replacement. Persist the destination UID and verify ownership again on every update or delete.
- **Alternatives considered** — Cross-namespace export owner references are unsuitable and export-driven garbage collection would violate retention. Blind name-based upserts could overwrite unrelated targets. Garbage collection could remove copies during disablement. Import finalizers could block namespace deletion while the controller is disabled.

## Peer fetch and tracking

- **Decision** — Use operator-provisioned bilateral trust and a dedicated authenticated control-plane data operation, with short-lived renewable peer-specific credentials. Trust only the configured peer agent to assert consumer namespace and import identity. Authorize every fetch against the current export UID and remote allowlist. Report successful remote writes separately against a recent authorized delivery receipt.
- **Rationale** — A fetch proves delivery to the controller only. A post-write receipt supports owner usage status without revealing values, and a trusted peer identity prevents ordinary callers from asserting arbitrary namespaces. A retryable acknowledgment avoids rewriting a healthy destination when status delivery fails.
- **Alternatives considered** — Direct remote Secret RBAC would expose unfiltered values. Recording success at fetch time would overstate delivery. Static credentials would require manual renewal.

## Test and scale strategy

- **Decision** — Use table-driven Go unit tests, real API server and etcd integration tests, two control planes for remote acceptance, and a pilot-scale rotation workload. Coalesce updates by import key, bound worker and per-peer concurrency, and jitter remote refreshes without exceeding the configured interval in steady state. Deduplicate owner status rows by cluster and namespace, coalesce status writes, and test serialized status size at pilot scale.
- **Rationale** — Fake clients cannot validate admission, RBAC, quota, or storage behavior. Fan-out and status write amplification dominate at 4,100 namespaces.
- **Alternatives considered** — Per-copy polling for local rotation adds baseline load and delays event-driven delivery. High-cardinality per-import metrics would multiply series unnecessarily.

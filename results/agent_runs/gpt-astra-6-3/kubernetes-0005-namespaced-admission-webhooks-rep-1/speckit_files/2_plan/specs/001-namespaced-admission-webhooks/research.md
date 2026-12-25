# Phase 0 research

## Scope and trust

**Decision** — Use a protected Namespace annotation issued by platform provisioning and a matching team label. Require explicit authorization for changing either ownership field on a verified Namespace or issuing verification. Keep destination and key grants in operator-controlled admission plugin configuration. See [contract](contracts/interfaces.md).

**Rationale** — Namespace labels are mutable. A live Namespace read can verify both parties at dispatch and covers the first request after creation. Provisioning certifies delegation to all participating home admins before enrollment. Reassignment requires reviewing or deleting existing home configurations and draining in-flight calls before re-enrollment.

**Alternatives considered** — Label selectors alone lack provenance. Per-request checks against the submitting user's rights would vary by caller. A separate public membership API would expand the alpha surface.

## Storage and admission

**Decision** — Extend v1alpha1Storage in pkg/registry/admissionregistration/rest/storage_apiserver.go and add a narrow atomic storage operation for shared quota accounting. Require both resources on one etcd backend. Use existing Go modules, generated clients and informer factories.

**Rationale** — GuaranteedUpdate covers one key. Comparing a shared ledger revision alongside each object write serializes competing creates across replicas without leaking reservations on crashes.

**Alternatives considered** — Informer counts and process locks race. ResourceQuota object counts are per resource and require namespace setup.

**Decision** — Register two gated plugins in pkg/kubeapiserver/options/plugins.go. Adapt staging webhook accessors and matching helpers. Isolate dispatch, credentials and audit handling.

**Rationale** — The existing chain separates mutation from validation. staging/src/k8s.io/apiserver/pkg/admission/reinvocation.go provides one extra pass. The cluster mutating dispatcher compares its previous output with later input. Separate context keys preserve that behavior.

**Alternatives considered** — Appending tenant hooks directly to cluster sources risks shared authentication, patch logging and ambiguous identities. Independent retry loops violate reinvocation ordering.

## Delivery and operational state

**Decision** — Use Go net/http with explicit redirects, dedicated TLS configuration and live authorized Secret reads. Use a bounded asynchronous status writer with resourceVersion retries and per-entry durable failure counts.

**Rationale** — Each hop needs fresh authorization. Live reads avoid stale token caches. Status updates must survive replica changes without making the admission response wait for telemetry.

**Alternatives considered** — Default redirects may change POST semantics. Cluster webhook clients can inherit credentials. Replica-local consecutive counts miss alternating failures. Untrusted arbitrary text cannot reliably be redacted, so expose only approved messages.

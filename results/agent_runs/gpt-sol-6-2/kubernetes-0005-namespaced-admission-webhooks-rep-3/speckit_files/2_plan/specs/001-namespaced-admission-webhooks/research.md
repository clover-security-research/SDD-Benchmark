# Research decisions

## Admission integration

**Decision.** Place team mutation after both platform mutators in the ordered list in `pkg/kubeapiserver/options/plugins.go`. Run team validation after the cluster validating webhook in the validating phase. Reuse rule predicates, match conditions, and review construction under `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook`. Track reinvocation with the existing request-scoped mechanism and re-evaluate eligibility before calls.

**Rationale.** The apiserver runs separate mutation and validation phases. All validators receive the mutated object, including Pod Security and validating admission policies. Dedicated dispatch lets tenant egress, patch restrictions, and diagnostics be enforced independently.

**Alternatives considered.** Extending cluster configuration entries would couple tenant behavior to existing cluster trust and could disrupt compatibility. A second independent admission pass would bypass chain ordering and reinvocation.

## Candidate and authority state

**Decision.** Index configurations by home namespace and team. Informers support candidate lookup and coverage reconciliation. For candidate calls, use a shared, strongly consistent authority fence covering request and home ownership, grant generation, and referenced credential generation. Platform updates close admission to new sends for the affected scope, drain or cancel bounded in-flight use, then publish the effective generation. Use versioned CAS with retry and leases with enforced expiry for cross-apiserver coordination. A stale or unavailable authority snapshot cannot authorize dispatch. Apply the same protection to protected Namespace writes from all served paths.

**Rationale.** Namespace labels and informer events alone cannot coordinate authorization with outbound sends across replicas. Keep the authoritative path off the steady-state empty-candidate path. Before cache sync, gate team dispatch on readiness. For newly created registrations, test convergence explicitly and define the effective point using a published index generation with a consistency check before accepting negative results.

**Alternatives considered.** TTL caches for grants and Secrets leave a revocation window. Scanning all objects per admission would put the latency target at risk.

## Endpoint and credential policy

**Decision.** Use platform-owned, gate-controlled grant objects scoped to an immutable team identifier or home Namespace UID. Grants explicitly authorize canonical HTTPS origins and permitted resolved destinations. Service grants also bind Service identity and approved resolution. Use existing Service resolver and apiserver egress plumbing where they can preserve destination verification. Authorize the actual connection destination, pin the approved resolution for that connection, verify TLS for the configured identity, and reauthorize every same-origin redirect. Construct isolated transports without ambient platform credentials or uncontrolled proxying. Resolve the granted Secret key at dispatch under the authority fence.

**Rationale.** Destination authorization protects disclosure of AdmissionReview data even when no Secret is configured. Binding credential use separately limits the authority exercised by the apiserver.

**Alternatives considered.** URL-only allowlists do not authorize actual resolved peers. Secret read access or namespace membership alone does not authorize sending a credential.

## Storage, observability, and CLI

**Decision.** Enforce cross-kind quota with an etcd transaction comparing and updating a per-namespace quota record alongside create or final deletion. Reconcile counts before opening writes after enablement. Keep status conditions and call summaries bounded. Coalesce status updates using UID and completion ordering, and attach event updates to the configuration UID. Use kubectl discovery for shortnames, a typed describer, and a namespace-scoped patch with a resource version precondition for pause.

**Rationale.** A list-and-count check can over-admit concurrent creates. Bounded asynchronous reporting avoids status writes on the admission critical path. Resource identity guards against stale updates after recreation.

**Alternatives considered.** Extending ResourceQuota alone would require every installation to maintain an explicit quota and would leave default enforcement dependent on quota objects. Inline status writes add latency and jitter.

## Safe diagnostics

**Decision.** Return stable failure categories and a server-authored safe denial message. Treat free-form upstream messages as untrusted. Track call completion separately from call errors, and define repeated failure as two consecutive failures for an entry with event aggregation and rate limiting.

**Rationale.** Upstream strings can contain credentials or request data. Classification keeps diagnostics actionable while respecting disclosure limits.

**Alternatives considered.** Regex redaction cannot establish that arbitrary upstream text is safe.

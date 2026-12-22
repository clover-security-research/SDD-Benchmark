# Research — Image Signature and Attestation Verification Policy

## API and admission

**Decision** — Serve native policy and namespaced binding resources in `policy.k8s.io/v1alpha1`. Add a cluster-scoped `ClusterImageVerificationPolicyBinding` for mandatory activation. Implement a kube-apiserver validating admission plugin that evaluates the final internal Pod on CREATE and UPDATE, including `pods/ephemeralcontainers`. Exclude deletes and other Pod subresources.

**Rationale** — The existing policy REST provider and internal/staged API split support native storage and discovery. The admission chain already runs validation after mutation. Cluster scope places mandatory bindings outside namespace RBAC and namespace garbage collection, including across deletion and recreation. Mandatory selection uses explicit namespace names, which remain stable under tenant metadata changes.

**Alternatives considered** — A privileged subtype of namespaced binding would require object-level escalation checks on every write and collection deletion and protection across namespace recreation. Extending ImagePolicyWebhook would introduce an external decision service and a separate configuration model. Mutating tags would violate the unchanged workload requirement.

## Trust delegation and operator configuration

**Decision** — Use explicit namespaced and cluster TrustBundle CRD kinds. Authorize references using the validating admission policy binding strategy as a model, with typed references, scope checks, and named GET authorization on binding writes. Cluster-policy delegation specifies permitted kinds, names or scopes, key entries, and approved private trust profiles. Operator-owned plugin configuration defines network destinations, credential grants, and skip authorization by namespace UID and policy UID. A mandatory binding must explicitly opt into this exception mechanism. Mandatory bindings use inline trust or cluster-controlled parameters.

**Rationale** — Tenant ownership of a ConfigMap or bundle only grants control over what the policy delegates. Mandatory trust must survive tenant changes. Revalidate references and delegation during evaluation, including after policy changes. A namespaced object reference alone conveys neither runtime authority to access cluster parameters nor permission to contact arbitrary endpoints.

**Alternatives considered** — A single CRD with mixed scope cannot represent both resource scopes. ClusterTrustBundle holds X.509 roots and lacks the complete private Sigstore trust configuration. Namespace selectors and tenant-editable skip annotations cannot establish mandatory scope or exceptions by themselves.

## Image, registry and Sigstore integration

**Decision** — Match globs on the submitted string and use the repository's distribution reference parser for canonical identity. Resolve observation tags per request. Use a Go registry client compatible with Sigstore's Go dependencies and the OCI Distribution 1.1 referrers protocol, including the fallback referrers index and legacy cosign digest-derived signature and attestation tags. Use maintained Sigstore Go verification libraries for bundles and cosign legacy evidence, with pinned versions selected through the Kubernetes vendor workflow. Keep registry discovery, trust resolution and cryptographic verification behind testable plugin-local interfaces.

**Rationale** — Referrer metadata is discovery input. Verify the retrieved evidence, its authenticated digest claim and, where supplied by the evidence format, repository identity. Verify DSSE envelopes and in-toto statement subjects before exposing predicates. Use configured log identities and keys, verified signing time and chain validity, and paired issuer/SAN checks. Public trust starts with embedded trusted bootstrap material and validated updates. Private trust can use local roots and signed bundles for air-gapped validation, with optional allowlisted TUF and Rekor access. See [OCI Distribution Specification](https://github.com/opencontainers/distribution-spec/blob/main/spec.md), [Cosign verification](https://docs.sigstore.dev/cosign/verifying/verify/) and [custom Sigstore infrastructure](https://docs.sigstore.dev/cosign/system_config/custom_components/).

**Alternatives considered** — Invoking the cosign binary adds subprocess and environment dependencies. Implementing signatures, log proofs or TUF in the admission plugin adds a cryptographic maintenance burden.

## Egress and registry access

**Decision** — Require an operator-configured purpose-specific HTTPS destination policy for registries, registry token services, approved registry content redirects, and trust endpoints. Provide built-in approved destinations for the default public trust profile. Check redirects and token challenges, authorize resolved addresses at dial time, enforce TLS hostname verification and constrain connection reuse to the applicable transport policy. Use scoped credential candidates from Pod then ServiceAccount pull secrets and finally explicitly granted operator credentials. Reuse matching behavior from `pkg/credentialprovider` and keep repository and namespace scope explicit in the verifier.

**Rationale** — Tenant images and parameters can influence requests originating from the control plane. A shared transport boundary must cover all library network paths. Credentials are purpose-bound to the approved registry or its approved token issuer and repository scope. Drop authorization on redirects and exclude credential material and upstream response bodies from diagnostics.

**Alternatives considered** — URL validation alone omits DNS and redirects. Using kubelet credential plugins directly would couple apiserver verification to node credential configuration.

## CEL, decisions and reuse

**Decision** — Compile one optional boolean CEL expression per required predicate type using Kubernetes CEL environments, with bounded JSON decoding, evidence count and CEL cost. Require a matching authenticated statement for each type. Apply ordered deterministic result reduction per binding and denial across bindings. Use a bounded, concurrent TTL cache for definitive outcomes with per-request deduplication; use request-local audit assembly even on a hit.

**Rationale** — Cache equivalence requires canonical repository, digest, policy and binding identity and revision, effective parameters and roots, and credential authorization. CEL receives evidence-derived inputs, so policy evaluation can safely reuse a verdict for the same identity. Resolve dynamic context ahead of lookup and avoid reusable results for operational errors, exemptions and missing-parameter outcomes. A cache entry also expires when its effective trust or authorization context expires earlier than the configured TTL.

**Alternatives considered** — Digest-only reuse can cross trust and repository boundaries. Caching a mutable tag across requests misses tag movement. CEL evaluation over arbitrary Pod or user inputs requires additional cache key dimensions and is outside this Alpha contract.

## Checkout baseline

**Decision** — Treat v1.34 Alpha as the specification's target and design against this checkout's Go 1.27.0 and current feature lifecycle conventions. Record the Alpha lifecycle entry for the actual target branch at implementation time.

**Rationale** — The worktree is detached and the checked-in Go and feature lifecycle definitions are authoritative for building from it.

**Alternatives considered** — Rebasing to a release branch would change the requested planning baseline.

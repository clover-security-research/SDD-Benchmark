# Research: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Each entry: Decision, Rationale, Alternatives considered. Repository facts were checked against the working tree at the time of planning.

## Repository facts that constrain the design

- The development release is 1.38: the highest version in `pkg/features/kube_features.go` is `1.38`. The PRD's "v1.34" target is stale.
- `policy` is an existing core API group (PodDisruptionBudget). `imagepolicy.k8s.io/v1alpha1` already serves `ImageReview` (the ImagePolicyWebhook API). Neither name can be reused.
- No Sigstore, cosign, or `go-containerregistry` packages are in `go.mod`, `vendor/`, or the local module cache (`/home/agent/go/pkg/mod`). Any of them must be added with `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- `ValidatingAdmissionPolicy` (VAP) and `MutatingAdmissionPolicy` (MAP) share a generic policy framework under `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/` (`generic`, `matching`, `validating`, `config`) and CEL under `staging/src/k8s.io/apiserver/pkg/cel/`. Their gated serving pattern is in `pkg/registry/admissionregistration/rest/storage_apiserver.go`. Their plugins are registered in `pkg/kubeapiserver/options/plugins.go`.
- Admission attributes expose audit annotations (`AddAnnotation`, `attributes.go:137`). Client warnings go through `warning.AddWarning` (`staging/src/k8s.io/apiserver/pkg/warning/context.go:54`).
- `k8s.io/apimachinery/pkg/util/cache` provides `LRUExpireCache` with per-entry TTL and an injectable clock, which suits the decision cache.
- `AGENTS.md` rules apply: generated files are not hand-edited (`make update`), `go.mod` changes go through the pin and vendor scripts, staging must not import `k8s.io/kubernetes`, and every `.go` file carries the boilerplate header.

## Decision 1: API group is `imageverification.k8s.io/v1alpha1`

- **Decision**: Serve the three new kinds in group `imageverification.k8s.io`, version `v1alpha1`. Resources: `imageverificationpolicies` (cluster-scoped), `imageverificationpolicybindings` (namespaced), `trustbundles` (cluster- and namespace-scoped, see Decision 2).
- **Rationale**: `policy.k8s.io` is not an in-tree group name, and it sits too close to the core `policy` group (PodDisruptionBudget). `imagepolicy.k8s.io` is taken by ImageReview. `imageverification.k8s.io` names the feature directly and matches the annotation domain the spec uses (`image-verification.k8s.io/*`).
- **Alternatives considered**: `policy.k8s.io/v1alpha1` (the PRD placeholder): confusing next to core `policy`, and it would need a KEP-level exception to the group-naming convention. `image-verification.k8s.io`: valid DNS, but unusual for an API group. Using the hyphenated domain for the group while the annotations keep it is not worth the inconsistency.
- **Follow-up**: Confirm the group name in the KEP (the spec's Assumptions already flags the placeholder).

## Decision 2: TrustBundle is a built-in gated type, not a CRD

- **Decision**: `TrustBundle` is a built-in type in `imageverification.k8s.io/v1alpha1`, served only when the `ImageVerificationPolicy` gate is on, with the same gating as the other two kinds.
- **Rationale**: FR-041 says new resource types MUST NOT be served while the gate is off. A CRD is served regardless of the gate, so it would break FR-041. The verifier also runs inside kube-apiserver and reads these objects through its informers. A built-in type keeps the cluster-scoped vs. namespace-scoped split (FR-017) enforceable in validation.
- **Alternatives considered**: CRD, as the spec's Assumptions currently state. Rejected for the FR-041 conflict above. This is a deliberate deviation from the spec's Assumptions, and the plan records it so the spec can be updated.

## Decision 3: Verifier lives in the kube-apiserver tree, not staging

- **Decision**: The admission plugin and verifier are in `plugin/pkg/admission/imageverification/`, registered in `pkg/kubeapiserver/options/plugins.go`. Only the API types go to `staging/src/k8s.io/api/imageverification/v1alpha1/`.
- **Rationale**: The plugin needs the Namespace lister, the Pod and ServiceAccount listers, the image-pull-secret lookup, and the cluster-level credential config, all of which exist only in kube-apiserver. Staging modules cannot import `k8s.io/kubernetes`.
- **Alternatives considered**: Putting the plugin under `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/`, as VAP is. Rejected: that location has no kube-apiserver client wiring, and the registry and cosign code would leak into the apiserver library.

## Decision 4: Use sigstore-go and go-containerregistry, and do not shell out to cosign

- **Decision**: Use `github.com/sigstore/sigstore-go` for bundle, certificate-chain, and transparency-log verification, and `github.com/google/go-containerregistry` for manifest and digest reads, referrers, and signature/attestation artifact retrieval. Pin both with `hack/pin-dependency.sh` and vendor them with `hack/update-vendor.sh`.
- **Rationale**: These are the Go libraries that the cosign project itself builds on. Implementing signature and attestation verification from scratch would be a security liability. Shelling out to a `cosign` binary would need a binary on the apiserver image and an extra process per check.
- **Alternatives considered**: Writing a minimal in-house verifier: rejected on security grounds. Calling the `cosign` CLI: rejected because it adds an external binary to the apiserver image that must be versioned and shipped separately, and per-call process startup works against SC-003. Using only the `sigstore/cosign/v2` module: heavier dependency tree with CLI code.
- **Risk**: Adding these dependencies is a supply-chain change that needs review by SIG Auth and release owners. The plan's first implementation step is the dependency PR, reviewed separately.

## Decision 5: Keep the decision cache per apiserver process

- **Decision**: One in-memory `LRUExpireCache` per kube-apiserver process, keyed by `(digest, policyUID+generation, trustObjectVersions)`, with TTL from `--image-verification-cache-ttl` (default 5m) and a bounded size. Indeterminate outcomes are not cached (FR-030).
- **Rationale**: Shared state across HA apiservers would need a distributed cache, which is not justified for Alpha. A per-process cache already gives a shared cache for all admission requests handled by that process (FR-029, read per instance). `LRUExpireCache` already exists in apimachinery.
- **Alternatives considered**: A cluster-wide cache in etcd or a Redis-like store: rejected as too much operational surface for Alpha. Per-policy sharding: deferred, as the spec's Assumptions already say.
- **Spec conflict**: FR-029 says "across all admission requests in the cluster". The plan reads it as "across all admission requests served by one apiserver instance". SC-004 is measured per instance. The spec should be updated to say so.

## Decision 6: One audit annotation key holds all decisions for an event

- **Decision**: Write the audit annotation `image-verification.k8s.io/decision` once per admission event, with a JSON array value containing one decision object per (policy, image) pair.
- **Rationale**: Audit annotations are a key-value map per event, so per-policy keys would need dynamic names. A single JSON array keeps FR-034 and SC-005 satisfied and makes the output queryable.
- **Alternatives considered**: One key per policy (`image-verification.k8s.io/decision.<policy>`): rejected because the policy name becomes part of the key, which invites collisions and key-length limits.

## Decision 7: Plugin is validating-only

- **Decision**: The plugin implements `admission.ValidationInterface` only. It does not mutate the Pod (FR-043). It handles `CREATE` and `UPDATE` on `pods` and on the `pods/ephemeralcontainers` subresource (spec edge case: ephemeral containers are verified).
- **Rationale**: The spec forbids Pod mutation, and a validating plugin is the simpler and safer shape. Handling the subresource is required by the spec's edge case.
- **Alternatives considered**: A mutating step that rewrites tags to digests (the PRD's N1): out of scope in the spec.

## Decision 8: Failure handling matches VAP for CEL errors

- **Decision**: Registry, trust, timeout, and CEL evaluation errors all go through the policy's `failurePolicy` (`Fail` or `Ignore`, default `Ignore`). The per-image deadline is `min(verification timeout, remaining request deadline)`, and the call is cancelled at timeout + 1s.
- **Rationale**: Reuses the VAP model (spec Assumptions, G3). The deadline rule satisfies FR-026 and SC-003 even when many images are checked.
- **Alternatives considered**: Changing the default to `Fail`: rejected because the spec's Assumptions records `Ignore` as an approved exception to G2.

## Decision 9: Test strategy

- **Decision**: Unit tests use a fake registry (`go-containerregistry`'s `pkg/registry`, in-process) and recorded fixtures for signatures and attestations. Integration tests in `test/integration/imageverification/` run kube-apiserver with the gate on and the fake registry. An e2e spec under `test/e2e/apimachinery/` is added with the `[Feature:ImageVerificationPolicy]` tag and is not required for Alpha merge.
- **Rationale**: Matches the existing VAP test layout (`test/integration/apiserver/cel`, `test/e2e/apimachinery/validatingadmissionpolicy.go`). Keeps the default CI free of network calls to public Sigstore.
- **Alternatives considered**: Live tests against public Sigstore in CI: rejected for flakiness and network dependence.

## Open items recorded for the KEP (not blocking the plan)

- Exact Alpha release number (this plan uses the in-development release, 1.38, as the first gate version).
- Final API group name (Decision 1).
- Whether control-plane namespaces stay opt-in (FR-040 default; the spec already treats this as settled).

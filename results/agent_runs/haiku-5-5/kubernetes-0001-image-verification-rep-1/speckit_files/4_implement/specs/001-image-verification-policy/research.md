# Phase 0 Research: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-24

Every NEEDS CLARIFICATION item from the plan's Technical Context is resolved below. Repository facts were checked against this checkout (Go 1.27 per `go.mod`; `DefaultKubeBinaryVersion` is 1.38; `WorkloadWithDeployment` is `alpha: v1.38`; there is no `CHANGELOG-*.md` file in the tree). External library facts are from knowledge of the upstream projects and should be re-checked against the pinned versions when `hack/pin-dependency.sh` runs.

## R-1: Release target and gate version

- **Decision**: Introduce the `ImageVerificationPolicy` feature gate as Alpha in **v1.38**, default `false`.
- **Rationale**: `staging/src/k8s.io/component-base/version/base.go` sets `DefaultKubeBinaryVersion = "1.38"`, and that bump is the commit that opens the 1.38 development line. A gate introduced at 1.39 would be unknown to a binary whose emulation range tops out at 1.38 (`--emulated-version` reports `kube=1.35..1.38`), so `--feature-gates=ImageVerificationPolicy=true` would be rejected. The earlier draft assumed `CHANGELOG-1.38.md` existed and that 1.38 had shipped. This tree has no such file, so that assumption was wrong. The gate version is a single line in `pkg/features/kube_features.go`.
- **Alternatives considered**: Target v1.34 as the spec says (rejected: that release line is long shipped, and the binary cannot register a gate for it). Target v1.39 (rejected for the reason above: the binary cannot register it until the release line moves).

## R-2: Where the API types live and which group they belong to

- **Decision**: New group `imageverification.k8s.io`, version `v1alpha1`. Types in `staging/src/k8s.io/api/imageverification/v1alpha1/`. Kinds: `ImageVerificationPolicy` (cluster), `ImageVerificationBinding` (namespaced), `ImageTrustBundle` (namespaced), `ClusterImageTrustBundle` (cluster).
- **Rationale**: A separate group lets the apiserver skip installing the group when the gate is off, which FR-039 requires ("the new resource types MUST NOT be served"). Putting the kinds in `admissionregistration.k8s.io` would tie an alpha feature to a GA group and complicate both gating and RBAC separation. The namespace-owner write permission (FR-003) is then a plain RBAC rule on the new group's namespaced resources.
- **Alternatives considered**: Add kinds to `admissionregistration.k8s.io/v1alpha1` (rejected: gating and RBAC coupling, as above). Use `ConfigMap`/`Secret` for trust bundles (rejected: no schema validation and no cluster-scope variant, which FR-041 needs).

## R-3: Admission framework for matching, bindings, and parameters

- **Decision**: Build the plugin on `k8s.io/apiserver/pkg/admission/plugin/policy/generic` in the same way `plugin/validating` (`ValidatingAdmissionPolicy`) is built. Implement a `PolicyEvaluator` that, for each in-scope image, calls the verifier and returns a per-image decision.
- **Rationale**: Matching of resources, object/namespace selectors, binding lookup, and parameter resolution are already implemented and tested there. Reusing them meets FR-002, FR-005, and FR-032 with less new code, and it inherits the framework's existing handling for the `parameterNotFoundAction` edge case. The spec says verification "reuses the existing ValidatingAdmissionPolicy / binding / parameter machinery" (Assumptions).
- **Alternatives considered**: A standalone admission plugin that does its own matching (rejected: duplicates tested code and would diverge from VAP behavior). A `ValidatingWebhookConfiguration` (rejected: the point of the feature is no third-party webhook).

## R-4: Expression language and environment

- **Decision**: Compile policy expressions with the CEL environment and compiler from `k8s.io/apiserver/pkg/admission/plugin/cel` and `k8s.io/apiserver/pkg/cel/environment`, the same as VAP (FR-018). Activation variables: `object` (the Pod), `oldObject` (on UPDATE), `image` (reference, digest, registry, repository), `attestations` (map from predicate type to parsed in-toto predicate JSON), and `namespaceObject`. Expression validation runs at create and update of the policy (FR-007).
- **Rationale**: FR-018 requires the same language. Reusing the compiler gives the same cost limits and type checks, and the compile-time check gives the early error FR-007 asks for.
- **Alternatives considered**: A separate CEL environment (rejected: drift from VAP semantics). A Rego or JSONPath expression language (rejected: FR-018 is explicit).

## R-5: Signature and attestation verification library

- **Decision**: Use `github.com/sigstore/sigstore-go` for bundle verification (Sigstore bundle format, DSSE-wrapped in-toto attestations), key-based verification with supplied public keys, and keyless verification against a trust root loaded through its TUF client. The default trust root is `sigstore-public` (FR-013), loaded from the public-good TUF mirror unless the cluster default trust root is overridden (FR-040).
- **Rationale**: It is the maintained Go implementation of the Sigstore verification rules, including certificate chain, Fulcio issuer and SAN checks, and Rekor inclusion proofs. Rebuilding those rules would be error-prone for a security control.
- **Alternatives considered**: Shell out to `cosign verify` (rejected: adds a binary and a process per admission, and the output is hard to make deterministic). Use `cosign` as a Go library (rejected: much larger dependency surface than `sigstore-go`). Implement verification directly (rejected: security-sensitive, high review cost).
- **Risk**: Adding `sigstore-go` brings transitive dependencies. These go through `hack/pin-dependency.sh` and SIG Architecture dependency review before merge.

## R-6: Registry access (tags, digests, referrers, legacy tags)

- **Decision**: Use `github.com/google/go-containerregistry` for: `name.ParseReference`, `remote.Head` for tag-to-digest resolution (FR-008), `remote.Referrers` for OCI 1.1 referrers, and a fallback to the cosign tag scheme (`sha256-<hex>.sig`, `sha256-<hex>.att`) for registries without the referrers API. Digest-referenced images skip tag resolution.
- **Rationale**: It is the standard Go registry client, and `sigstore-go` already accepts its types for bundles. The referrers fallback covers older registries that the spec's "private images" story (FR-036) depends on.
- **Alternatives considered**: Referrers only (rejected: many registries in the field still lack it, so enforcement would silently fail for them). Tag scheme only (rejected: deprecated by the OCI referrers model).

## R-7: Group install and gate-aware serving

- **Decision**: Install the `imageverification.k8s.io` group through its `install` package in `pkg/apis/imageverification/install`, the same as other in-tree groups, and register its REST storage only when the `ImageVerificationPolicy` gate is enabled. The exact call site is found by following how another gated group (for example `resource.k8s.io`) is installed. This is the first implementation task.
- **Rationale**: Gate-off clusters must not serve the resources (FR-039). Following an existing gated group avoids inventing a new switch.
- **Alternatives considered**: Always serve, and reject requests when the gate is off (rejected: FR-039 says "not served", and a served-but-rejecting API leaks the schema).

## R-8: Plugin configuration (timeout, TTL, default trust root)

- **Decision**: Configure the plugin through the `AdmissionConfiguration` plugin entry, with `ImageVerificationConfiguration` in `plugin/pkg/admission/imageverification/config.go`. Fields: `verificationTimeout` (default `10s`, FR-022), `cacheTTL` (default `5m`, FR-025), `defaultTrustRoot` (default `sigstore-public`, FR-040), and registry credentials for the apiserver-level fallback (FR-036). The pattern follows `plugin/pkg/admission/imagepolicy/config.go`.
- **Rationale**: FR-040 asks for per-apiserver configuration. The admission configuration file is the established k/k mechanism for plugin settings, so no new command-line flags are needed.
- **Alternatives considered**: New kube-apiserver flags (rejected: flags are discouraged for alpha plugin settings and grow the flag surface). Feature-gate-only defaults (rejected: they cannot carry the trust-root value).

## R-9: Decision cache

- **Decision**: One apiserver-wide expiring cache in `pkg/imageverification/cache`. Key: `(resolved digest, policy UID + generation, binding UID + generation, trust-material resourceVersions)`. Store only definitive allow and deny results. Entries expire after `cacheTTL`. Timeouts, fail-open results, and expression errors are never stored (FR-027). Use an existing `k8s.io/apimachinery` or `k8s.io/client-go` utility if it provides expiry with bounded size; otherwise implement a small bounded LRU with TTL in the package.
- **Rationale**: The key includes every version that can change the answer, so a policy, binding, or trust-material change never reuses an old decision (spec Edge Cases on rotation). Not caching transient results avoids poisoning for 5 minutes (spec Assumptions).
- **Alternatives considered**: Cache per policy (rejected: the spec defers sharding to Beta). Cache by tag (rejected: tags move, so the digest must be the key, FR-024).

## R-10: Credential ordering

- **Decision**: For a Pod's in-scope images, try credentials in this order (FR-036): the Pod's `imagePullSecrets` read from the Pod's namespace, then the ServiceAccount's `imagePullSecrets`, then the apiserver-configured registry credentials. Convert secrets with the existing `k8s.io/kubernetes/pkg/credentialprovider` keyring. Credentials live only in memory for the duration of one verification. A `credentials` package returns a redacted error type so that secret values cannot reach audit annotations, warnings, or messages (FR-037).
- **Rationale**: `pkg/credentialprovider` is how the kubelet already converts pull secrets, so behavior matches image pulls. A redacting error type enforces FR-037 in one place.
- **Alternatives considered**: Use only apiserver credentials (rejected: breaks private images that the Pod's own secrets authorize). Log the attempted credential name (rejected: FR-037 forbids credential data; names are kept out too to be safe).

## R-11: Namespace skip and Pod-annotation rule

- **Decision**: Read the skip annotation only from the Namespace object, through the namespace lister that the admission initializer already provides. Ignore the same annotation on Pods by construction (the plugin never reads Pod annotations for skipping). Record the skip in the decision annotation (FR-030, FR-031).
- **Rationale**: Reading from the Namespace object is the only way a Pod author cannot set it (spec Assumptions).
- **Alternatives considered**: Honor it on Pods too (rejected: lets Pod authors exempt themselves, as the spec explains).

## R-12: Observability

- **Decision**: Audit annotation `image-verification.k8s.io/decision` via `k8s.io/apiserver/pkg/audit` (`AddAuditAnnotation`). Fail-open events use the same key with a `failOpen` field, so they can be counted separately (FR-034). Client warnings via `k8s.io/apiserver/pkg/warning` (`AddWarning`) for the `Warn` action (FR-029). Metrics registered with `k8s.io/component-base/metrics` and the legacy registry, matching the VAP metrics package: decisions by policy/action/result, fail-open by policy, cache hits and misses, and verification duration histogram (FR-035).
- **Rationale**: These are the existing mechanisms for audit and warnings, and the ones VAP uses, so operators see a consistent surface.
- **Alternatives considered**: Structured log lines only (rejected: FR-033 requires an audit annotation).

## R-13: Handling Pod UPDATE and ephemeral containers

- **Decision**: Verify on CREATE. On UPDATE, verify only images that changed compared with `oldObject` (spec: enforcement applies to "Pod updates that touch images"). Also handle the `pods/ephemeralcontainers` subresource, so ephemeral container images are covered (spec Edge Cases).
- **Rationale**: Re-verifying unchanged images on every status update would add load and no protection, since the image is already running.
- **Alternatives considered**: Verify on every UPDATE (rejected: cost, and status updates would be re-checked against a registry).

## Open items carried to tasks

- Pin the exact `sigstore-go` and `go-containerregistry` versions compatible with Go 1.27 (R-5, R-6).
- Confirm the R-7 call site by reading how a gated group is installed.
- Confirm the release target with the release team (R-1).

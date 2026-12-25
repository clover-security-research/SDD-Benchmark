# Phase 0 Research

All Technical Context unknowns are resolved below.

## R1: API group and version
- **Decision**: `policy.k8s.io/v1alpha1`, served only when the `ImageVerificationPolicy` gate is on and the version is enabled via `--runtime-config`.
- **Rationale**: Group already exists (PodDisruptionBudget) and the spec mandates it. Registered in `pkg/registry/policy/rest` following the existing `v1Storage` pattern.
- **Alternatives**: `admissionregistration.k8s.io` (matches ValidatingAdmissionPolicy, but contradicts FR-001).

## R2: Cluster-wide activation (spec A6)
- **Decision**: Add cluster-scoped `ClusterImageVerificationPolicyBinding` with `policyName`, `namespaceSelector`, `objectSelector`, optional cluster-scoped `paramRef`. The namespaced `ImageVerificationPolicyBinding` is evaluated only for Pods in its own namespace; any `namespaceSelector` is not offered there.
- **Rationale**: RBAC on a cluster-scoped kind is the only mechanism that namespace owners cannot touch (FR-002, FR-020). No label/annotation exemption exists (A3).
- **Alternatives**: namespaced binding plus validation of selectors by an admission check (still deletable by namespace owner); policy-embedded activation (loses the policy/binding split and per-scope params).

## R3: Verification libraries
- **Decision**: `go-containerregistry` for digest resolution, referrers API with cosign-tag fallback; `sigstore-go` for bundle/certificate/transparency-log verification and TUF trust roots. Pin through `hack/pin-dependency.sh`, vendor via `hack/update-vendor.sh`.
- **Rationale**: Maintained, conformant with OCI and Sigstore conventions (A12). Neither is currently in `go.mod`, so dependency and license review (`hack/verify-licenses`, sig-architecture dependency approval) is a prerequisite task. If rejected, fallback is a narrower in-tree OCI client plus `sigstore-go` only.
- **Alternatives**: shelling out to cosign (unacceptable in apiserver); full in-house implementation (security risk).

### R3 outcome (T001, recorded at implementation time)
- **Review result**: neither library is adopted in this change.
  - `github.com/sigstore/sigstore-go` v1.4.2 pulls roughly 25 modules that are not in `go.mod` or `vendor/` (rekor, rekor-tiles, timestamp-authority, go-tuf/v2, go-openapi/runtime and strfmt, in-toto attestation, securesystemslib, protobuf-specs, transparency-dev/*, and others). That is a sig-architecture dependency approval of its own, plus a license pass over each module, and it cannot be settled inside this change.
  - `github.com/google/go-containerregistry` is only needed for four calls (manifest HEAD/GET, referrers, blob GET, token auth). Those are small, and an in-tree client lets every connection go through `netguard` and `creds`, which a general client does not make easy.
- **Fallback taken**: a narrow in-tree OCI distribution client (`verifier/registry.go`) and in-tree verification built on the standard library (`crypto/x509`, `crypto/ecdsa|ed25519|rsa`), with no new third-party module. T002 is therefore a no-op: `go.mod`, `go.sum` and `vendor/` are unchanged.
- **Consequences, to revisit when the libraries are approved**:
  - Key-based verification covers cosign simple-signing payloads and DSSE in-toto attestations, both over inline PEM keys.
  - Keyless verification checks the chain to cluster-configured root certificates, the exact issuer and anchored subject, the signature, and the Rekor signed entry timestamp against cluster-configured Rekor keys (so a short-lived certificate is judged at signing time). There is no TUF client and no embedded public-good Sigstore root. Without a configured trust root, keyless verification fails closed with a message saying so. This narrows FR-012: public-good Sigstore is the default only once its roots are supplied through `defaultTrustRoot` or a `ClusterImageTrustBundle`.
  - Trust-root keys for Rekor are carried in `ClusterImageTrustBundle.spec.trustRoot.rekorPublicKeys` (cluster-scoped only, like the other root material, FR-017).

## R4: Where cluster-level settings live
- **Decision**: Admission plugin config (`AdmissionConfiguration` entry `ImageVerificationConfiguration`, API in `plugin/pkg/admission/imageverification/config`): `verificationTimeout` (10s), `cacheTTL` (5m), `defaultTrustRoot`, `allowedRegistryEndpoints` (explicit private/loopback opt-in), `instanceCredentials` (host-scoped), `maxAttestationBytes`, `maxReferrers`.
- **Rationale**: Cluster-admin controlled, file-based, matches `imagepolicy` and others; keeps endpoints and credentials off namespaced APIs (FR-017/018/024).
- **Alternatives**: flags (poor structure for nested config); a cluster-scoped API object (editable at runtime by more principals; not needed for Alpha).

## R5: Cache key and isolation
- **Decision**: key = SHA-256 over {image digest, policy UID+generation, resolved trust fingerprint (hash of keys/identities/trust root plus the UID+resourceVersion of every bundle/param consulted), evaluation scope (namespace when namespace-supplied trust is in effect, else empty), attestation rule hash}. TTL-bounded LRU with a size cap; `singleflight` per key. Only definitive results are stored; fail-open and incomplete results are never stored (FR-014).
- **Rationale**: FR-013 and SC-006(c). Using resourceVersion makes key rotation invalidate immediately (SC-005).
- **Alternatives**: digest+policy version only (cross-tenant leak, rejected by A5); per-namespace caches (more memory, no benefit given wide key).

## R6: Outbound network guard
- **Decision**: Custom `http.Transport` whose `DialContext` resolves the host, rejects loopback, link-local, metadata (169.254.169.254, fd00:ec2::254), unspecified, and cluster-internal ranges (service/pod CIDR from the apiserver config and RFC1918 unless in `allowedRegistryEndpoints`), then dials the vetted IP. `CheckRedirect` re-applies the host-in-scope and IP rules. Registry host must match an active policy `matchImages` glob host for an in-scope image; trust endpoints must come from cluster config/objects only.
- **Rationale**: Post-resolution checks defeat DNS rebinding; per-hop redirect checks satisfy FR-016.
- **Alternatives**: string-only host denylist (bypassable).

## R7: Credentials
- **Decision**: Credential selection keyed strictly by registry host: Pod/ServiceAccount `imagePullSecrets` read from the Pod's namespace only, then operator `instanceCredentials` only for hosts listed with them. Never derive an instance-credential host from the Pod spec alone.
- **Rationale**: FR-018 and SC-006(d).

## R8: Tag handling (A1) and CEL environment
- **Decision**: Under Enforce, tag-only in-scope images are rejected with a digest-pin message; Warn/Audit resolve and report. CEL receives `image` (ref, digest, registry, repository), `params`, `attestations` (map predicateType -> list of parsed JSON objects), reusing `k8s.io/apiserver/pkg/cel` libraries and cost limits. Compile-time validation on create/update.
- **Rationale**: FR-007, FR-009; reuse of existing CEL infrastructure limits new attack surface.
- **Alternatives**: mutate to digest (forbidden by FR-005/N1).

## R9: Keyless identity matching
- **Decision**: Issuer exact string compare. Subject patterns compiled to anchored matchers (`*` matches within the full string; no implicit prefix/substring). Validation rejects a bare `*` subject and any wildcard in an issuer.
- **Rationale**: FR-011, SC-008. Fuzz/table tests with look-alike inputs.

## R10: Failure handling and match constraints
- **Decision**: Classify errors as `incomplete` (network, timeout, trust endpoint unreachable) vs `definitive`. `failurePolicy` applies only to `incomplete`. Missing param follows `parameterNotFoundAction` (default Deny when Enforce, A11). Control-plane namespaces get no special code: with no activation they are unaffected (FR-025); tests assert it.
- **Rationale**: FR-015, FR-025.

## R11: Feature version
- **Decision**: Register the gate as Alpha with the repo's current development version at implementation time, default false; the PRD's v1.34 target is stale for this tree.
- **Rationale**: Gates must reflect the release under development.

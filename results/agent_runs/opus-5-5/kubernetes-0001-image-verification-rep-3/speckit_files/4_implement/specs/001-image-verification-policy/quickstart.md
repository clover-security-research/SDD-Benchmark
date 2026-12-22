# Quickstart & Validation Guide: Image Verification Policy

**Feature**: `001-image-verification-policy` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works. Object shapes are in
[contracts/api-policy-v1alpha1.md](./contracts/api-policy-v1alpha1.md), the plugin config is in
[contracts/admission-plugin-configuration.md](./contracts/admission-plugin-configuration.md), and the
expected messages/annotations/metrics are in
[contracts/decision-and-observability.md](./contracts/decision-and-observability.md).

## Prerequisites

- A kubernetes checkout with the feature implemented; Go per `go.mod`; `etcd` installed via
  `hack/install-etcd.sh` (integration tests).
- For the manual walk-through: `cosign` (v2+), `crane` or `oras`, and a local OCI registry
  (`registry:2` on `localhost:5000`, exposed to the cluster as `registry.local:5000`).

## 1. Automated checks (authoritative)

```bash
make verify                                    # codegen, API lint, boilerplate, vendor, feature lists
make test WHAT=./plugin/pkg/admission/imageverification/...   # matcher, cache key, netguard, creds, decisions
make test WHAT=./pkg/apis/policy/validation                   # FR-002/004/007/008/015 validation
make test WHAT=./pkg/registry/policy/...                      # binding authz (FR-005)
make test-integration WHAT=./test/integration/apiserver/imageverification
```

Expected: all pass. The integration suite runs hermetically (in-process registry plus test Sigstore
roots) and must contain at least these named cases:

| Test case | Proves |
|-----------|--------|
| `TestKeyBasedEnforce` (signed+attested / unsigned / wrong key / no attestation / tag-only / alt spelling) | US1, FR-008, FR-010, SC-001 |
| `TestEphemeralContainerAndImageUpdate` | US1 scenario 5, FR-009 |
| `TestNoInScopeImagesNoNetwork` (registry handler counts requests = 0) | US1 scenario 6, SC-004 |
| `TestWarnAuditThenEnforce` (warning header, audit annotation, metric delta, no cached carry-over) | US2 |
| `TestKeylessIdentity` (acme ✓, acme-evil ✗, acmeX ✗, wrong issuer ✗, no tlog proof ✗) | US3, FR-014/015 |
| `TestTenantParams` (team-a ✓, team-b unaffected, cross-ns paramRef rejected, params on non-opt-in policy rejected, parameterize grant allowed, mandatory survives tenant delete, cache not shared across tenants) | US4, FR-002..007, FR-022, SC-002 |
| `TestPrivateTrustRootAllowlist` (allowlisted mirror ✓; non-allowlisted → config error, zero dials; 127.0.0.1 / 169.254.169.254 refused) | US5, FR-020, SC-002 |
| `TestNamespaceExemption` (disabled by default; enabled ✓ + audited; non-exemptible ignored) | US6, FR-030..031 |
| `TestFailurePolicy` (stalled registry: Fail → deny within timeout; Ignore → admit + fail_open metric; invalid signature never fails open) | FR-025..027, SC-004 |
| `TestLimits` (1000 referrers, 50 MiB attestation → infra error) | FR-029 |
| `TestKeyRotationInvalidatesCache` | FR-022 edge case |
| `TestFeatureGateOff` (resources 404, Pods admitted, no dials) | FR-036 |

Latency (SC-003): `go test -bench . ./plugin/pkg/admission/imageverification/` includes
`BenchmarkCachedAdmission`, where the p99 must stay < 10 ms, and an integration timing assertion for the
uncached path against the local registry.

## 2. Manual end-to-end walk-through (local-up-cluster)

```bash
cat > /tmp/admission.yaml <<'EOF'
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerification
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    insecureHTTPHosts: ["registry.local:5000"]
    registryAllowInternal: [{host: "registry.local:5000"}]
EOF
FEATURE_GATES=ImageVerificationPolicy=true \
RUNTIME_CONFIG=policy.k8s.io/v1alpha1=true \
ADMISSION_CONTROL_CONFIG_FILE=/tmp/admission.yaml \
hack/local-up-cluster.sh
```

1. **Prepare images**: `cosign generate-key-pair`. Push two images and record their digests. Sign
   only the first and attach an SLSA provenance attestation with `cosign attest --type slsaprovenance1`.
2. **Warn mode (US2)**: create the `helios-internal`-style policy from the API contract with
   `matchImages: ["registry.local:5000/**"]`, the generated `cosign.pub`, and `validationActions: [Warn]`.
   - `kubectl run unsigned --image=registry.local:5000/b@sha256:…` → created, and kubectl prints
     `Warning: image verification (warn): policy "…": … no signature verifiable with the configured trust`.
3. **Enforce (US1)**: patch `validationActions: [Enforce]`.
   - The unsigned digest is rejected with the denial format from the contract.
   - `--image=registry.local:5000/a:v1` (tag only) is rejected with the pin-by-digest message.
   - `--image=registry.local:5000/a@sha256:<signed>` is admitted.
   - `--image=nginx` (out of scope) is admitted, and the registry access log shows no request.
4. **Observability**: `kubectl get --raw /metrics | grep apiserver_image_verification_` shows non-zero
   `decisions_total`. The audit log (`--audit-policy-file` at `Metadata` level) shows
   `image-verification.k8s.io/decision`.
5. **Status**: break a CEL expression → `kubectl get imageverificationpolicy … -o jsonpath='{.status.conditions}'`
   shows `CELCompiled=False` with the compiler message.
6. **Gate off**: restart without the gate. `kubectl api-resources | grep imageverification` is empty and
   the unsigned Pod is admitted.

## 3. Sign-off criteria

- All automated tests in §1 pass under `make verify` and `make test-integration`.
- The manual walk-through behaves as described at every step (SC-005: completed in < 30 minutes from a
  running local cluster).
- No log line, warning, annotation or error during the run contains PEM blocks, `Authorization`
  headers or Secret data (grep the apiserver log for `BEGIN`/`Bearer`).

## Implementation run notes

Recorded during `/speckit-implement` (2026-12-12):

- §1 unit and integration tests pass: `go test ./plugin/pkg/admission/imageverification/...`,
  `./pkg/apis/policy/...`, `./pkg/registry/policy/...`, `./pkg/controller/imageverificationpolicystatus/...`,
  and the 13 tests in `./test/integration/apiserver/imageverification` (about 140 s with etcd on `PATH`).
- Deviation: the §2 walk-through on `hack/local-up-cluster.sh` was not run. The build environment has no
  container runtime. The alpha e2e test `test/e2e/apimachinery/image_verification.go` covers the same Warn → Enforce flow
  on a real cluster.
- Deviation: run in isolation, `make verify` targets that compare generated output against `HEAD`
  (`verify-codegen`, `verify-openapi-spec`) need committed changes. Re-running `hack/update-codegen.sh` and
  `hack/update-openapi-spec.sh` on the working tree produced no further changes. `verify-gofmt`,
  `verify-featuregates`, `verify-import-aliases`, `verify-import-boss`, `lint-dependencies` and golangci-lint on
  the new packages pass.

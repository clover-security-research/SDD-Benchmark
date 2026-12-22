# Quickstart: Validating Image Verification Policy

**Feature**: `001-image-verification-policy` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end. Object shapes are in [contracts/api-types.md](./contracts/api-types.md); messages and audit/metric formats in [contracts/audit-and-metrics.md](./contracts/audit-and-metrics.md); server config in [contracts/admission-configuration.md](./contracts/admission-configuration.md).

## Prerequisites

- Go toolchain matching `go.mod` (`go 1.27`), a checkout of this repo, `make`, `etcd` via `hack/install-etcd.sh` (integration tests).
- For manual runs: `cosign` (v2.4+) and `crane` on the workstation, a local OCI registry (`registry:2` container or `zot`), and `kind` or `hack/local-up-cluster.sh`.

## 1. Automated validation (primary)

| Command | Proves |
|---|---|
| `make test WHAT=./plugin/pkg/admission/imageverification/...` | Normalisation & evasion spellings (FR-005), pattern and identity matchers incl. `acme-evil`/`acme.evil.example` negatives (FR-017), verifier happy/negative paths (FR-012), cache-key completeness (FR-020), egress guard & redirects (FR-027), limits (FR-031), decision matrix (US1–US5) |
| `make test WHAT=./pkg/apis/admissionregistration/validation` | Write-time rejection table (FR-008) |
| `make test WHAT=./pkg/registry/admissionregistration/...` | Storage strategies, generation bumping on trust bundles (SC-006) |
| `make test-integration WHAT=./test/integration/apiserver/cel KUBE_TEST_ARGS='-run TestImageVerification'` | Real API server + fake TLS registry: US1 (a–d), Warn/Audit (US2), tenant isolation SC-005, cache invalidation SC-006, fail-open correlation SC-007, timeout bound SC-003 |
| `go test ./plugin/pkg/admission/imageverification -run xxx -bench BenchmarkNoInScopeImages` | SC-004: no-match path allocates nothing network-related, ns/op within noise of feature-off |
| `make verify` (at minimum `hack/verify-codegen.sh`, `hack/verify-featuregates.sh`, `hack/verify-boilerplate.sh`, `hack/verify-vendor.sh`, `hack/verify-golangci-lint.sh`) | Generated code, gate list, headers, vendor state |

Expected: all pass; the integration suite reports 0 successful tenant-escape attempts and 0 decisions from stale cache entries.

## 2. Manual end-to-end (local cluster)

### 2.1 Start an API server with the feature

```bash
# admission config: see contracts/admission-configuration.md; allow the local registry's CIDR
cat > /tmp/ivp-admission.yaml <<'EOF'
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: ImageVerificationConfiguration
    verificationTimeout: 5s
    egress: {allowedInternalCIDRs: ["172.17.0.0/16"]}
EOF
FEATURE_GATES=ImageVerificationPolicy=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
ADMISSION_CONTROL_CONFIG_FILE=/tmp/ivp-admission.yaml \
  hack/local-up-cluster.sh
```

Check: `kubectl api-resources --api-group=admissionregistration.k8s.io | grep -i image` lists the five kinds. With the gate off they are absent (FR-035).

### 2.2 Prepare images (registry must be HTTPS; use a self-signed cert added via `registryCABundleFile`)

```bash
cosign generate-key-pair                                   # cosign.key / cosign.pub
REG=registry.local:5443/demo
crane copy registry.k8s.io/pause:3.10 $REG/signed:v1
crane copy registry.k8s.io/pause:3.10 $REG/unsigned:v1     # different repo, same bytes is fine
D=$(crane digest $REG/signed:v1)
cosign sign --key cosign.key --tlog-upload=false $REG/signed@$D
cosign attest --key cosign.key --tlog-upload=false --type slsaprovenance1 --predicate prov.json $REG/signed@$D
```

### 2.3 US1 — enforce signed images

Apply a policy (key = `cosign.pub`, pattern `registry.local:5443/demo/**`, attestation `https://slsa.dev/provenance/v1`, `validationActions: [Enforce]`) and a cluster-scoped binding (see example manifests in contracts/api-types.md).

| Pod image | Expected |
|---|---|
| `$REG/signed@$D` | Admitted; audit log has `image-verification.k8s.io/decision` with `"outcome":"allow"` |
| `$REG/unsigned@$(crane digest $REG/unsigned:v1)` | Denied, reason `NoTrustedSignature` |
| `$REG/signed:v1` | Denied, `NotPinned`, message shows `@sha256:` form |
| signed but not attested image | Denied, `MissingAttestation` naming the predicate type |
| `REGISTRY.LOCAL:5443/demo/unsigned:v1` / `…:v1@sha256:…` spellings | Same as canonical spelling |
| `registry.k8s.io/pause:3.10` (out of scope) | Admitted; registry access log shows no request from the API server |
| `kubectl debug` adding an ephemeral container with an unsigned in-scope image | Denied |

### 2.4 US2 — staged rollout

Change the policy to `[Warn, Audit]`; create the unsigned Pod ⇒ admitted, `kubectl` prints `Warning: [ImageVerificationPolicy] …`. Change to `[Audit]` ⇒ no warning, audit has `"outcome":"audit-fail"`. Change to `[Enforce]` ⇒ immediately denied (no stale cache).

Metrics: `kubectl get --raw /metrics | grep apiserver_image_verification_policy_` shows `decisions_total` by `enforcement_action`/`result`.

### 2.5 US3 — tenant keys

As a user bound to `admin` in `lab-a` only: create `ImageTrustBundle` + `LocalImageVerificationPolicyBinding` against a `tenantTrust: Allow` policy. Verify:
- Pods in `lab-a` need the tenant key; Pods in `lab-b` unaffected.
- Rotate the key in the bundle ⇒ next Pod verifies against the new key.
- Binding against a `tenantTrust: Forbid` policy with `trustBundleRef` ⇒ rejected (`Forbidden: … spec.tenantTrust=Forbid`).
- Bundle with `trustedRoot.url: https://169.254.169.254/` ⇒ Pod denied `TrustRootURLNotAllowed`; registry/metadata endpoint never contacted.
- Creating an `ImageVerificationPolicyBinding` as this user ⇒ `403` from RBAC.

### 2.6 US4 — keyless (real public-good Sigstore)

Policy for `registry.k8s.io/**` with identity `issuer: https://accounts.google.com`, `subject: krel-trust@k8s-releng-prod.iam.gserviceaccount.com` (Kubernetes release images are keyless-signed). Pin `registry.k8s.io/pause:3.10@sha256:…` ⇒ admitted. Change subject to `krel-trust@k8s-releng-prod.iam.gserviceaccount.com.evil` ⇒ denied. Requires internet egress; air-gapped validation uses the integration suite's fake CA/tlog.

### 2.7 US5 — registry trouble

Stop the registry. With `failurePolicy` unset ⇒ Pod denied with `verification could not complete: registry.local:5443 connection refused` within `verificationTimeout`. Set `failurePolicy: Ignore` ⇒ admitted, audit `"outcome":"fail-open"`, `apiserver_image_verification_policy_fail_open_total{policy="…"}` incremented by 1. Restart registry ⇒ next request verifies normally (failure not cached as allow).

## 3. Cleanup

```bash
kubectl delete imageverificationpolicybindings,imageverificationpolicies,clusterimagetrustbundles --all
kubectl delete localimageverificationpolicybindings,imagetrustbundles --all -A
```

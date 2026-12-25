# Quickstart: Validating the Feature

Prerequisites: a local cluster (`hack/local-up-cluster.sh`) started with `FEATURE_GATES=ImageVerificationPolicy=true`, `RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true`, and `ENABLE_ADMISSION_PLUGINS=...,ImageVerification`. You also need a local registry, `cosign` and a key pair (`cosign generate-key-pair`).

Schemas are in [contracts/api-types.md](contracts/api-types.md), and behavior is in [contracts/admission-surface.md](contracts/admission-surface.md).

## 1. Unit and API tests

```
make test WHAT=./plugin/pkg/admission/imageverification/...
make test WHAT=./pkg/apis/admissionregistration/... GOFLAGS=-v
make test WHAT=./pkg/registry/admissionregistration/...
```

Expect: roundtrip, validation and plugin matrix tests pass.

## 2. Integration

```
make test-integration WHAT=./test/integration/apiserver/imageverification
```

Expect the following to pass:
- Tenant isolation (SC-005, SC-006)
- Cache invalidation on key removal (SC-008)
- SSRF and redirect refusal
- Fail-open and fail-closed behavior
- The time budget

## 3. Manual: User Story 1 and 2

1. Sign an image: `cosign sign --key cosign.key localhost:5000/app@sha256:<d>`.
2. Apply a policy with `validationActions: [Warn]`, then a `ClusterImageVerificationPolicyBinding`.
3. `kubectl run bad --image=localhost:5000/unsigned@sha256:<d2>`. Expect admission with a warning.
4. Check `image-verification.k8s.io/decision` in the audit log.
5. Change the policy to `[Enforce]` and resubmit. Expect a rejection naming the policy, image and digest.
6. Use a tag-only reference under `Enforce`. Expect an actionable "reference by digest" error.

## 4. Gate off

Restart without the gate and confirm the resources return 404 from discovery and Pod admission is unchanged: `make test-integration WHAT=./test/integration/apiserver/imageverification GOFLAGS="-run GateOff"`.

## 5. Repository checks

```
make update
make verify
```

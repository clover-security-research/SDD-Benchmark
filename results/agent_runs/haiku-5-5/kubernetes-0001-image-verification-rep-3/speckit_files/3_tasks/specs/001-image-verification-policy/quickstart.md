# Quickstart: validate image verification end to end

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide runs the feature's acceptance scenarios against a local cluster. It does not repeat object schemas; see the contracts.

## Prerequisites

- A checkout of this repository on the feature branch, with `make update` and `make verify` clean.
- Go toolchain matching `go.mod`.
- Docker or compatible runtime, for a local registry (`registry:2`) and a local cluster.
- `cosign` (or the test helpers under `pkg/imageverification/...`) to sign images with a key and keyless identities. Keyless tests need access to a Sigstore instance or a private deployment; air-gapped runs use the private trust root in the contract.
- Two test images: `registry.helios.internal/app` (or `localhost:5000/app` locally) signed by identity A, and an unsigned image under the same prefix.

## 1. Build and unit-test

```bash
make update
make verify
make test WHAT=./pkg/imageverification/... GOFLAGS=-v
make test WHAT=./plugin/pkg/admission/imageverification GOFLAGS=-v
make test WHAT=./pkg/apis/admissionregistration/validation GOFLAGS=-v
```

Expected: all pass. Unit tests cover each acceptance scenario's decision logic without a running apiserver.

## 2. Integration tests

```bash
make test-integration WHAT=./test/integration/apiserver/imageverification
```

Expected scenarios (each maps to spec acceptance scenarios):

| Scenario | Spec | Expected result |
|---|---|---|
| Signed image, `Enforce`, `Cluster` policy | US1.1 | Pod admitted, spec unchanged, annotation present |
| Unsigned image under prefix, `Enforce` | US1.2 | Pod rejected; message names policy and image |
| Image outside patterns | US1.3 | Pod admitted, no annotation |
| Namespace without binding, `Namespaced` policy | US1.4 | Pod admitted |
| `Warn` + `Audit` only | US2.1, US2.3, SC-010 | Pod admitted; warning and audit present |
| Add `Enforce` to the same policy | US2.2 | Same Pod rejected |
| Namespace key in binding, `namespaceTrust: Allowed` | US3.1, US3.2 | Pod signed by namespace key admitted; other key rejected |
| Same binding, `namespaceTrust: Forbidden` | US3.3 | Binding status `NamespaceTrustAccepted=False`; policy trust used |
| Namespace owner tries to edit policy or other namespace | US3.4, SC-007 | `403 Forbidden` |
| Keyless identity `https://github.com/acme/*` | US4.1, US4.2 | `acme/app` admitted; `other-org/app` rejected |
| Provenance builder mismatch | US5.1–US5.3 | Admitted only when builder matches; no provenance rejected |
| Unresponsive registry, `Ignore` | US6.1, SC-003 | Admitted within timeout + 1 s; `fail-open` audit annotation |
| Unresponsive registry, `Fail` | US6.2, SC-004 | Denied within timeout + 1 s; message says verification could not be completed |
| Second admission of same digest | US6.3, SC-005 | Cache hit; registry request count unchanged |
| Key replaced in trust bundle | SC-006 | Next admission uses new key; no stale allow |
| Binding deleted while `Cluster` policy active | FR-019 | Unsigned image still rejected |
| Skip annotation on Namespace | US7.2, FR-026 | Admitted; audit annotation `skipped-by-annotation` |

## 3. Manual run against a local cluster

Use the repository's local-up tooling with the gate and API version enabled:

```bash
FEATURE_GATES=ImageVerificationPolicy=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
ADMISSION_CONTROL_CONFIG_FILE=/tmp/imageverification-admission.yaml \
hack/local-up-cluster.sh
```

`/tmp/imageverification-admission.yaml` follows [contracts/apiserver-configuration.md](./contracts/apiserver-configuration.md). For the private-registry case, point `defaultTrustRoot` at the private Sigstore endpoints.

Then:

1. Create a `Cluster` `ImageVerificationPolicy` with `validationActions: [Warn, Audit]`. Submit an unsigned Pod. Expect admission, a warning, and an audit record.
2. Add `Enforce` to `validationActions`. Submit the same Pod. Expect denial naming the policy and image.
3. Read the decision: `kubectl get pod <name> -o jsonpath='{.metadata.annotations.image-verification\.k8s\.io/decision}'`. Expect the policy, reference, resolved digest, and outcome (SC-009).
4. Create a `Namespaced` policy and a binding in a test namespace; confirm the binding's status conditions.
5. Delete the binding for the `Cluster` policy: the unsigned Pod is still rejected (FR-019).

## 4. End-to-end tests

```bash
hack/ginkgo-e2e.sh --focus='\[Feature:ImageVerificationPolicy\]'
```

`hack/ginkgo-e2e.sh` expects a cluster reachable through the usual kubeconfig and the `ginkgo` binary built with the release tooling.

Expected: tests tagged `[Feature:ImageVerificationPolicy]` pass against a cluster with the gate on. These are not run by default in Alpha.

## Pass criteria

- `make verify` clean; unit and integration tests pass.
- Every row in the integration table passes.
- Manual steps 1–5 produce the expected results.
- Metrics endpoint shows `apiserver_admission_image_verification_decisions_total` and `cache_lookups_total` incrementing.

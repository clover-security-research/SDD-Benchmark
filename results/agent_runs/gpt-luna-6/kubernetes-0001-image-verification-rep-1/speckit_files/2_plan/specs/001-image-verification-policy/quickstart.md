# Quickstart: Image Verification Validation

This guide validates the alpha API and admission behavior after implementation. It uses deterministic fake OCI registry and trust-service endpoints in tests; routine validation does not contact public registries or Sigstore services.

## Prerequisites

- A Kubernetes source checkout with the Go toolchain and build prerequisites documented by the repository.
- The implementation's API types, generated files, verifier adapter, and admission tests present in this checkout.
- For API-server integration scenarios, test binaries built by the repository test targets.

## Run focused validation

From the repository root:

```sh
make test WHAT=./pkg/apis/imageverification/... GOFLAGS=-v
make test WHAT=./plugin/pkg/admission/imageverification GOFLAGS=-v
make test-integration WHAT=./test/integration/apiserver
```

The first command checks API conversion, defaults, and validation. The second checks digest resolution, signature and attestation decisions, CEL predicate evaluation, namespace binding, audit/warning results, failure behavior, cache keys/expiry, and Pod immutability. The integration target checks that the alpha API is discoverable and stored and that enabled admission is wired into kube-apiserver. The integration suite must start the test API server with the image-verification gate enabled; the disabled-gate case must confirm that the API/admission capability is unavailable.

## Required end-to-end scenarios

Integration tests should create policies and bindings through the API, then submit Pods through the API server using a deterministic fake registry/trust transport.

| Scenario | Request | Expected result |
|---|---|---|
| Verified image | In-scope tag resolves to a digest with a valid trusted signature and required valid attestation | Admitted; audit decision includes policy, image, digest, and satisfied outcome. |
| Enforce mismatch | In-scope image has no acceptable signature or required predicate | Rejected with the policy and image identified. |
| Multiple images/policies | One image fails any matching Enforce policy | Pod is rejected; each applicable policy is evaluated independently. |
| Warn and Audit | Completed verification mismatch under each action | Both admitted; Warn returns an API warning and both outcomes are recorded in audit data. |
| Registry/trust unavailable | Fake endpoint times out or returns unavailable; exercise Fail and Ignore | Fail rejects; Ignore admits and records a distinguishable fail-open result. |
| Scope and skip | No matching binding/pattern, then a namespace carrying `image-verification.k8s.io/skip: "true"` | First Pod is unaffected; skipped Pod is admitted without verification and the skip is recorded. |
| Parameters and cache | Change a binding's permitted ConfigMap or policy resourceVersion and repeat the same digest request | The new version triggers verification; unchanged versions reuse the cached result until TTL expiry. |
| Pod updates | Add/change regular, init, or ephemeral container images | New admission evaluates every in-scope image and leaves submitted Pod fields unchanged. |

## Manual cluster smoke check

On a disposable test cluster built with the alpha feature gate enabled, apply the policy and binding examples from [the API contract](contracts/image-verification-api.md), then submit a Pod referencing a fixture image served by a test registry. Confirm API warnings and audit events through the configured audit backend. Use a separate policy with `validationAction: Enforce` and an intentionally failing fixture image to verify rejection. Keep the test registry and any credentials isolated to the test cluster; this smoke check is supplemental to deterministic automated tests.

## Expected outcome

All focused tests pass. API-server integration confirms API discovery and persistence, feature-gate behavior, native admission outcomes, warning and audit output, timeout/fail-open handling, and no mutation of submitted workloads.

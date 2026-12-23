# Quickstart: Validate Image Verification

This guide describes validation after the API and plugin are implemented. The API examples are in [contracts/api-examples.yaml](contracts/api-examples.yaml); the admission and observability contract is in [contracts/admission.md](contracts/admission.md).

## Prerequisites

- A Kubernetes source checkout with Go 1.27 and its normal build prerequisites.
- The `ImageVerification` feature gate enabled, the `imageverification.k8s.io/v1alpha1` API explicitly enabled through runtime-config, and the `ImageVerification` validating plugin present in the kube-apiserver admission chain. The feature gate and plugin are disabled by default for Alpha.
- A test registry fixture with one digest-pinned image carrying a valid signature and required provenance predicate, one unsigned or noncompliant image, and, for availability cases, a controllable registry/trust-service endpoint.
- For the manual cluster scenario, set `SIGNED_IMAGE` and `UNSIGNED_IMAGE` to those fixture references and ensure their registry credentials are available to the apiserver in the supported pull-credential order.
- The apiserver build vendors `github.com/google/go-containerregistry` for OCI digest and referrer retrieval and `github.com/sigstore/sigstore-go` for Sigstore bundle verification. Dependency changes must go through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

## Apiserver configuration

Enable the feature gate, API version, and admission plugin together:

```text
--feature-gates=ImageVerification=true
--runtime-config=imageverification.k8s.io/v1alpha1=true
--enable-admission-plugins=ImageVerification
```

The plugin accepts an optional JSON configuration object through the apiserver admission configuration. Its defaults are a 10-second request timeout, a five-minute successful-result cache lifetime, and the `sigstore-public` trusted root:

```json
{
  "timeout": "10s",
  "cacheLifetime": "5m",
  "defaultTrustRoot": "sigstore-public",
  "transparencyLogEndpoint": "https://rekor.example.com",
  "certificateAuthorityEndpoint": "https://fulcio.example.com",
  "metadataMirrorEndpoint": "https://tuf.example.com"
}
```

The metadata mirror is fetched with the admission request context and timeout. Sigstore bundles carry the certificate and transparency proof, which are verified against the selected trusted root.

## Package validation

Run focused tests for policy matching, API validation, decision handling, and admission integration:

```sh
make test WHAT="./pkg/imageverification ./pkg/apis/imageverification/... ./pkg/registry/imageverification/... ./plugin/pkg/admission/imageverification"
```

Expected: tests cover scope and glob matching, Pod updates and ephemeral containers, key/keyless identity checks, attestation expression evaluation, digest cache invalidation, timeout/fail-open behavior, warning/audit output, and metrics. Registry and trust dependencies should be replaced with deterministic fakes for unit tests.

## Manual enforcing-policy scenario

1. Create the `payments` namespace and apply [contracts/api-examples.yaml](contracts/api-examples.yaml), replacing its trust material placeholders with fixture-compatible public material and adjusting the selector labels to match the test Pod.
2. Create a Pod using `$SIGNED_IMAGE` with the required labels. Expected: admitted; the audit event contains a compliant decision and resolved digest.
3. Create a Pod with identical labels and `$UNSIGNED_IMAGE`. Expected: rejected; the response names `payments-release-images` and the failing image, and the audit event records noncompliance.
4. Create a Pod with an image outside `registry.example.com/payments/**`. Expected: admitted without a verification decision for that image.
5. Update a Pod's regular-container image, init-container image, then ephemeral-container image to the noncompliant reference. Expected: each matching update is rejected under the same enforcing policy.

For example, after applying the policy and binding, create the compliant Pod with:

```sh
kubectl -n payments run signed-check --image="$SIGNED_IMAGE" \\
  --labels='app.kubernetes.io/part-of=payments,app.kubernetes.io/managed-by=release-controller'
```

The fixture image's provenance predicate must satisfy the configured CEL rule. Replace image references through a Pod manifest for update and ephemeral-container checks.

## Warning, audit, and availability scenarios

- Set `validationAction: Warn`; submit the noncompliant fixture. Expected: admission succeeds, the client receives a warning, and the audit annotation records noncompliance.
- Set `validationAction: Audit`; repeat. Expected: admission succeeds without a client warning; the audit annotation still records noncompliance.
- Restore `Enforce`, stop the fixture registry or trust endpoint, and submit a matching image. Under `failurePolicy: Ignore`, expected: admission succeeds and the audit annotation and fail-open metric record the availability failure. Under `Fail`, expected: admission is rejected within the configured timeout.
- Repeat the same digest and policy revision inside the five-minute default cache lifetime. Expected: cache hit and no duplicate verification fetch. Change the policy or trust ConfigMap and repeat; expected: cache miss due to revision change.

## API server integration

Run the integration test target covering apiserver admission and built-in API storage:

```sh
make test-integration WHAT=./test/integration/apiserver
```

Expected: the API is unavailable while the Alpha gate is off, appears when enabled, persists policy/binding objects, and produces the documented accept/reject/warn/audit/fail-open outcomes when the plugin is enabled. Confirm the gate-off path admits Pods without invoking image verification.


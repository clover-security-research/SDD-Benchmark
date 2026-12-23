# Quickstart: Image Signature and Attestation Verification

The alpha API is `imageverification.k8s.io/v1alpha1`. Enable the feature gate on every kube-apiserver that admits workloads:

```text
--feature-gates=ImageVerificationPolicy=true
```

The built-in `ImageVerificationPolicy` admission plugin is registered by kube-apiserver and activates with the gate. The policy, binding, and trust-parameter resources are not served while the gate is disabled.

## Configure the API

Create a cluster-scoped `ImageVerificationPolicy` with:

- `spec.imagePatterns`: explicit registry and repository globs. `*` matches within a path component; `**` spans zero or more components.
- Optional `spec.namespaceSelector` and `spec.workloadSelector` label selectors.
- One or more `spec.signatureRequirements`, each selecting a PEM public key or a keyless issuer, identity, and optional trust roots.
- Optional `spec.attestationRequirements` with a predicate type URI and CEL `predicate` expression.
- `spec.action`: `Enforce`, `Warn`, or `Audit`.
- `spec.failureBehavior`: `Fail` or `Ignore` for registry and trust-service outages, timeouts, and unusable delegated parameters. The default is `Ignore`.
- `spec.timeout` and `spec.cacheTTL`. Defaults are 10 seconds and 5 minutes; the maximum timeout is 30 seconds and cache TTL is at most 24 hours.
- Optional `spec.registryConfiguration` for explicitly configured registry/trust roots and registry credentials referenced by Secret name.
- Optional `spec.allowNamespaceTrustParameters`, which allows a binding to reference same-namespace trust inputs.

Create a namespaced `ImageVerificationPolicyBinding` with `spec.policyName`, an optional `spec.workloadSelector`, and an optional name-only `spec.trustParametersRef`. Namespace owners cannot change policy actions, failure behavior, or required attestations.

`ImageVerificationTrustParameters` is namespaced and can contain PEM public keys, trust roots, keyless identities, or an endpoint permitted by the referenced policy. The example YAML under `test/e2e/testing-manifests/imageverification/` is a template: replace its public-key and certificate placeholders before applying it.

## Run unit and integration validation

From the repository root:

```sh
make test WHAT=./pkg/apis/imageverification/...
make test WHAT=./pkg/registry/imageverification/...
make test WHAT=./plugin/pkg/admission/imageverification/...
make test-integration WHAT=./test/integration/apiserver/imageverification
```

The integration tests start kube-apiserver with the feature gate both enabled and disabled. They verify discovery, policy and binding CRUD, and rejection of an unsigned workload under an enforcing policy. Integration tests require `etcd` on `PATH` and a free port 2379.

## Run end-to-end scenarios

Run the `test/e2e/imageverification` package through the Kubernetes e2e runner against a cluster built with the feature gate enabled. Configure test images and public keys before running; the suite skips a scenario when one of its required variables is unset. Use only disposable test registry credentials.

The suite reads these variables:

| Variable | Scenario |
|---|---|
| `IMAGE_VERIFICATION_IMAGE_PATTERN` | Registry/repository glob shared by the supplied image fixtures |
| `IMAGE_VERIFICATION_SIGNED_IMAGE` | Image signed by the configured public key |
| `IMAGE_VERIFICATION_SIGNED_TAG_IMAGE` | Signed tag reference used to verify tag-to-digest resolution |
| `IMAGE_VERIFICATION_SIGNED_DIGEST_IMAGE` | Signed digest-pinned reference |
| `IMAGE_VERIFICATION_UNSIGNED_IMAGE` | Unsigned or incorrectly signed image |
| `IMAGE_VERIFICATION_OUT_OF_SCOPE_IMAGE` | Unsigned image outside the policy's configured registry/repository pattern |
| `IMAGE_VERIFICATION_PUBLIC_KEY_FILE` | PEM public key for public-key signature and attestation scenarios |
| `IMAGE_VERIFICATION_ATTESTED_IMAGE` | Signed image carrying the required in-toto attestation |
| `IMAGE_VERIFICATION_ATTESTATION_PREDICATE_TYPE` | Predicate type URI required by the attested-image policy |
| `IMAGE_VERIFICATION_ATTESTATION_PREDICATE_EXPRESSION` | CEL expression over the attestation predicate |
| `IMAGE_VERIFICATION_DELEGATED_IMAGE` | Image signed by a namespace delegated key |
| `IMAGE_VERIFICATION_DELEGATED_PUBLIC_KEY_FILE` | Initial delegated PEM public key |
| `IMAGE_VERIFICATION_ROTATED_PUBLIC_KEY_FILE` | Replacement delegated PEM key; the old image must fail after rotation |
| `IMAGE_VERIFICATION_KEYLESS_IMAGE` | Image with the configured keyless signature |
| `IMAGE_VERIFICATION_KEYLESS_ISSUER` | Expected certificate issuer |
| `IMAGE_VERIFICATION_KEYLESS_IDENTITY` | Expected certificate identity |
| `IMAGE_VERIFICATION_TRUST_ROOT_FILE` | PEM trust root for the keyless certificate |
| `IMAGE_VERIFICATION_OUTAGE_IMAGE` | Image reference at an unavailable test registry |

The scenarios verify signature enforcement and unchanged Pod image references, a warning in `Warn`, no response warning in `Audit`, promotion to `Enforce`, same-namespace delegated trust and cache invalidation after key rotation, keyless identity checks, and `Fail` versus `Ignore` behavior during registry outages.

## Inspect decisions and metrics

Admission audit events can include the bounded `image-verification.k8s.io/decisions` annotation with matched images, resolved digests, outcomes, failure categories, and fail-open state. The summary omits credentials, trust roots, and predicate payloads. `Warn` sends a Kubernetes warning header; `Audit` does not.

Scrape kube-apiserver metrics for:

- `image_verification_decisions_total{action,outcome,failure_category}`
- `image_verification_fail_open_total`
- `image_verification_cache_uses_total{result}`
- `image_verification_duration_seconds{outcome}`

Metric labels do not contain image, namespace, policy, or binding names.

# Quickstart: Validate Image Verification Admission

This guide describes validation after the implementation tasks add the API, admission plugin, and test packages. The feature is alpha and must be enabled explicitly in the test apiserver.

## Prerequisites

- A Kubernetes checkout with Go and the normal Kubernetes build prerequisites installed.
- A local integration-test environment with `etcd` available on `PATH`.
- For the cluster scenario, a test cluster whose kube-apiserver is built with the feature gate enabled and can reach the test registry and configured trust endpoint.
- A test registry with one image that has a policy-matching signature and required attestation, plus an unsigned or predicate-mismatching image. These fixtures must not use production credentials.

## Run unit and integration validation

From the repository root:

```sh
make test WHAT=./pkg/apis/imageverification/...
make test WHAT=./pkg/registry/imageverification/...
make test WHAT=./plugin/pkg/admission/imageverification/...
make test-integration WHAT=./test/integration/apiserver/imageverification
```

Expected results: API validation rejects invalid globs, selectors, CEL predicates, trust material, and cross-namespace references. Admission tests cover digest resolution, public-key and keyless verification, attestation match/mismatch, credential precedence, cache invalidation after policy/binding/parameter updates, timeout behavior, warning/audit/enforcement actions, namespace skip, and unchanged Pod objects. Integration tests confirm resource discovery/storage and feature-gate behavior. The integration target requires `etcd` as noted above.

## Validate the feature against a cluster

1. Start the test kube-apiserver with `--feature-gates=ImageVerificationPolicy=true`, enable the `imageverification.k8s.io/v1alpha1` API resources, and configure registry/trust endpoint access.
2. Apply the signed-image policy and namespace binding fixtures from `test/e2e/testing-manifests/imageverification/`. Include the registry digest or tag image patterns and the public-key or keyless trust rules used by the fixture.
3. Create a Pod using the signed image and required attestation. Confirm the Pod is admitted and the admission plugin leaves all Pod fields unchanged, including each submitted image reference.
4. Create a Pod using the unsigned or predicate-mismatching image. With `action: Enforce`, confirm admission is rejected with the policy and image identified. Change the fixture to `action: Warn`, repeat, and confirm admission succeeds with a client warning and an audit decision summary. Repeat with `action: Audit` and confirm admission succeeds without a response warning.
5. Submit a tag-based reference and confirm the audit summary reports the resolved digest. Then submit a digest-pinned reference for that same image twice within the cache lifetime and confirm the cache-use metric increases without another registry or trust lookup. Tag references are resolved on every admission so registry tag movement is observed.
6. Make the registry/trust fixture unavailable. Confirm `failureBehavior: Fail` rejects, while `failureBehavior: Ignore` admits and increments the fail-open metric. Apply the namespace skip label and confirm the request is admitted with an exclusion audit summary.

Expected results: all applicable enforcing policies must pass for admission; a denial by any one enforcing policy rejects the request. Warning/audit failures and `Ignore` service failures admit with the respective warning, audit, and metric signals. No path modifies the Pod or writes credentials into logs, warnings, or audit data.

## Inspect operational signals

Scrape kube-apiserver metrics and confirm the feature reports decision count, fail-open count, cache use, and verification duration with bounded labels. Enable request audit logging and confirm annotations contain policy/image/digest/outcome summaries while excluding secret data and full predicate payloads. See [the API contract](contracts/api.md) and [data model](data-model.md) for the result and resource shapes.

# Quickstart: Validate Image Signature & Attestation Verification

**Feature**: `001-image-verification-policy` | **Contracts**: [api](./contracts/api-imageverification-v1alpha1.md), [annotations and metrics](./contracts/admission-decision-annotations.md) | **Model**: [data-model.md](./data-model.md)

This guide runs the feature end to end on a test cluster and checks the outcomes the spec requires. It does not repeat the design. For field definitions and error text, follow the contract links.

## Prerequisites

- A checkout of this branch with `make update` and `make verify` passing.
- A Go toolchain matching `go.mod`.
- A kube-apiserver built from this branch, started with the feature gate and an admission configuration file that enables the plugin:
  - `--feature-gates=ImageVerificationPolicy=true`
  - `--enable-admission-plugins=...,ImageVerificationPolicy` (the plugin name is in `plugin/pkg/admission/imageverification/plugin.go`)
  - `--admission-control-config-file=<path>` with the `ImageVerificationConfiguration` entry (timeout, cache TTL, default trust root)
- Test signing material from `hack/testdata/imageverification/`. These are test keys and offline fixtures only. Do not use production keys here.
- A registry you control that serves the fixture images and their signatures and attestations. For offline unit and integration runs this is not needed.

## 1. Run the unit and integration tests

```bash
make test WHAT=./plugin/pkg/admission/imageverification GOFLAGS=-v
make test WHAT=./pkg/imageverification/... GOFLAGS=-v
make test-integration WHAT=./test/integration/imageverification
```

Expected: all pass. The integration suite covers the decision matrix in spec User Stories 1 through 4, the cache invalidation cases in spec Edge Cases, and the namespace skip rule.

## 2. Confirm the gate is off by default

With the gate off, verify that the group is not served and no verification runs.

```bash
kubectl get --raw /apis/imageverification.k8s.io/v1alpha1
```

Expected: `404 NotFound`. Create a Pod with an unsigned in-scope image: it is admitted, and no `image-verification.k8s.io/decision` audit annotation is written (FR-039).

## 3. Enforce a signed-image policy

1. Create a `ClusterImageTrustBundle` holding the fixture public key, and an `ImageVerificationPolicy` that matches the fixture registry prefix, trusts that key, sets `validationActions: [Enforce]`, and `failurePolicy: Fail`.
2. Create an `ImageVerificationBinding` in namespace `payments` that names the policy.
3. Create a signed Pod in `payments`, and then an unsigned Pod in the same namespace.

Expected:

- The signed Pod is admitted.
- The unsigned Pod is rejected. The message names the image and says that no trusted signature was found (spec US1 scenario 2; contract: rejection message).

## 4. Warn-only rollout

1. Change the policy to `validationActions: [Warn, Audit]`.
2. Create the unsigned Pod again.

Expected: the Pod is admitted, the client sees a warning that names the policy and image, and the audit annotation has `outcome: deny` (spec US3 scenario 1).

## 5. Namespace skip

1. Add `image-verification.k8s.io/skip: "true"` to namespace `payments`, and set the policy back to `Enforce`.
2. Create an unsigned Pod in `payments`.
3. Add the same annotation to a Pod in a namespace that is not skipped, and create an unsigned Pod there.

Expected: step 2 is admitted, and the audit annotation shows `namespaceSkipped: true`. Step 3 is rejected, because a Pod annotation has no effect (FR-031).

## 6. Fail-open versus fail-closed

1. Point the policy at an unreachable registry, with `failurePolicy: Ignore`, and create a Pod.
2. Change the policy to `failurePolicy: Fail` and create another Pod.

Expected: step 1 is admitted within the configured timeout, and the audit annotation carries a fail-open outcome. Step 2 is rejected with a message that verification could not complete and why. Admission in step 2 returns within the timeout plus 1 second (FR-023, SC-003).

## 7. Cache behavior

1. Create two Pods that use the same signed digest within the TTL.
2. Watch `apiserver_image_verification_cache_requests_total` and the registry access logs.

Expected: the second admission is a cache hit and makes no registry or trust-endpoint call (SC-004). After updating the trust bundle, the next admission is a cache miss (Edge Cases on rotation).

## 8. Namespace owner boundary

As an identity with write access only in `team-a`:

1. Create an `ImageVerificationBinding` and an `ImageTrustBundle` (keys only) in `team-a`.
2. Attempt to create or update an `ImageVerificationPolicy` or `ClusterImageTrustBundle`.

Expected: step 1 succeeds. Step 2 is denied (FR-003, SC-006).

## 9. Final gate check

```bash
make verify
```

Expected: pass. This covers generated-file drift, boilerplate headers, and the dependency pinning checks.

## Troubleshooting

- Rejection says "could not verify" with a timeout: raise `verificationTimeout` in the admission configuration only if the registry is genuinely slow. Do not set `Ignore` to hide a slow registry.
- Rejection names an expression error: fix the policy expression. Expression errors always deny, regardless of failure policy (FR-019).

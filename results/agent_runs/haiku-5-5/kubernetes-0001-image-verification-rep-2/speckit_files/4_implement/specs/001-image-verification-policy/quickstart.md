# Quickstart: Validate Image Signature & Attestation Verification

**Feature**: `001-image-verification-policy` | **Plan**: [plan.md](plan.md) | **Contracts**: [api.md](contracts/api.md), [audit-and-warnings.md](contracts/audit-and-warnings.md)

This guide proves the feature works end to end. It assumes the implementation is merged. It does not describe the implementation. Expected outcomes refer to the contracts for exact message and record shapes.

## Prerequisites

- A Linux host with Docker or a compatible OCI tool, `go`, `make`, `etcd` (provided by `hack/local-up-cluster.sh`), and `kubectl` built from this tree.
- A local OCI registry (for example `registry:2`) reachable from the host. Use `localhost:5000` in the commands below.
- `cosign` (any release that supports `sign --key` and keyless bundles) to sign test images.
- Two key pairs (`cosign generate-key-pair`): `trusted.key` and `other.key`.

## Step 1: Verify the code

```bash
make test WHAT=./plugin/pkg/admission/imageverification GOFLAGS=-v
make test WHAT=./pkg/apis/imageverification/...
make test-integration WHAT=./test/integration/imageverification
make verify
```

Expected: all pass. `make verify` includes the generated-code and boilerplate checks.

## Step 2: Start a cluster with the gate and plugin on

```bash
FEATURE_GATES=ImageVerificationPolicy=true \
ENABLE_ADMISSION_PLUGINS=NamespaceLifecycle,LimitRanger,ServiceAccount,DefaultStorageClass,DefaultTolerationSeconds,Priority,MutatingAdmissionWebhook,ValidatingAdmissionWebhook,ResourceQuota,NodeRestriction,ImageVerificationPolicy \
hack/local-up-cluster.sh
```

`ENABLE_ADMISSION_PLUGINS` replaces the script's default list, so the defaults from `hack/local-up-cluster.sh` are repeated above with the new plugin appended.

Check that the API is served:

```bash
kubectl api-resources --api-group=imageverification.k8s.io
```

Expected: `imageverificationpolicies`, `imageverificationpolicybindings`, `trustbundles`.

Repeat with `FEATURE_GATES=ImageVerificationPolicy=false` and confirm that the group is absent (FR-041).

## Step 3: Sign and push test images

```bash
docker pull nginx:1.27
docker tag nginx:1.27 localhost:5000/api:signed
docker push localhost:5000/api:signed
cosign sign --key trusted.key localhost:5000/api:signed
docker tag nginx:1.27 localhost:5000/api:unsigned
docker push localhost:5000/api:unsigned
cosign sign --key other.key localhost:5000/api:unsigned   # wrong key for the policy
```

Record the digests for later checks.

## Step 4: User Story 1 (Enforce with a key)

1. Create a policy that matches `localhost:5000/*`, uses the `trusted.key` PEM inline, and sets `validationActions: [Enforce]`.
2. Create a binding in namespace `payments` referencing that policy.
3. Create three Pods in `payments`: one with `localhost:5000/api:signed`, one with `localhost:5000/api:unsigned`, one with `docker.io/library/nginx:1.27`.

Expected:

- The signed Pod is admitted.
- The unsigned Pod is rejected. The error matches the Enforce denial format in [contracts/audit-and-warnings.md](contracts/audit-and-warnings.md).
- The nginx Pod is admitted with no verification step.

## Step 5: User Story 3 (Warn and Audit before Enforce)

1. Change the policy's `validationActions` to `[Warn, Audit]`.
2. Create the unsigned Pod again.

Expected: the Pod is admitted, the `kubectl` output shows a warning naming the policy and image, and the audit log contains an `image-verification.k8s.io/decision` annotation with `result: deny` and `action: Warn`.

3. Change `validationActions` to `[Enforce, Warn, Audit]` and create the Pod again. Expected: rejected.

## Step 6: User Story 2 (attestation)

Attach a SLSA provenance attestation to `localhost:5000/api:signed` (use `cosign attest` with a provenance predicate naming the builder). Update the policy to require `https://slsa.dev/provenance/v1` with an expression asserting `predicate.builder.id`.

Expected:

- A matching builder id: admitted.
- A signed image with no provenance: rejected, and the reason names the predicate type.
- A different builder id: rejected, and the reason names the failed expression.

## Step 7: User Story 4 (namespace-owned key)

1. Set `allowBindingKeys: true` on the policy.
2. As a user with write access only in `research`, create a namespace-scoped TrustBundle with a PEM key, and a binding in `research` referencing it.
3. Create a Pod signed with that key (admitted) and one signed with another key (rejected).
4. Try to set `spec.trustRoot` on the namespace-scoped TrustBundle. Expected: rejected (see the error table in [contracts/api.md](contracts/api.md)).
5. Set `allowBindingKeys: false` and retry step 2. Expected: the binding is rejected.

## Step 8: User Story 5 (keyless)

Sign an image with keyless signing in a CI environment or with `cosign sign` against a test Fulcio. Create a keyless policy with the matching issuer and a subject pattern. Expected: matching issuer and subject admitted, wrong issuer rejected, wrong organization rejected. Create a policy with subject `*`: expected rejected at create time.

## Step 9: User Story 6 (registry outage)

1. Stop the local registry.
2. With `failurePolicy: Ignore`, create a Pod with `localhost:5000/api:signed`. Expected: admitted within 11 seconds (timeout 10s plus 1s), with a fail-open record in the audit log and `apiserver_image_verification_fail_open_total` incremented.
3. Set `failurePolicy: Fail` and create the same Pod. Expected: rejected within 11 seconds, with the "could not complete verification" message.
4. Create a Pod in a namespace with no binding and an image from the stopped registry. Expected: admitted with no delay.

## Step 10: Skip annotation and control-plane default

1. Annotate a Namespace with `image-verification.k8s.io/skip: "true"`, then create the unsigned Pod in it. Expected: admitted, with a skip record in audit.
2. Annotate a Pod with the same key (not the Namespace). Expected: the annotation has no effect, and the Pod is verified as usual.
3. Confirm `kube-system` has no bindings by default.

## Step 11: Metrics

```bash
kubectl get --raw /metrics | grep image_verification
```

Expected: the counters and histogram named in [contracts/audit-and-warnings.md](contracts/audit-and-warnings.md) are present and move as the steps above run.

## Cleanup

Delete the Pods, bindings, policies, and TrustBundles created above, then stop the cluster. Confirm the audit log has no credential content (search for the registry password if one was used).

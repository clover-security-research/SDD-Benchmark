# Quickstart: Validating Image Verification Policy

How to check that the feature works. Object shapes are in [contracts/api-types.md](./contracts/api-types.md); configuration in [contracts/plugin-configuration.md](./contracts/plugin-configuration.md); expected messages, audit annotation and metrics in [contracts/observability.md](./contracts/observability.md).

## Prerequisites

- This repository checked out; Go toolchain matching `go.mod`.
- For automated runs: `etcd` available (`hack/install-etcd.sh`, then put it on `PATH`).
- For the manual run: `kind` or `hack/local-up-cluster.sh`, `kubectl`, `cosign`, and a registry reachable from the API server over HTTPS at a non-loopback address.

## 1. Generated code and static checks

```bash
make update
hack/verify-boilerplate.sh
make verify WHAT="codegen openapi-spec featuregates api-groups golangci-lint vendor"
```

Expected: `make update` leaves no diff after a second run; the verify targets pass; `go.mod` has no new `require` lines. A full `make verify` is the final check before submitting.

## 2. Unit tests

```bash
make test WHAT=./pkg/apis/admissionregistration/...
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./plugin/pkg/admission/imageverification/...
make test WHAT=./pkg/kubeapiserver/options
```

What they must demonstrate:

| Area | Proof |
|---|---|
| Validation | Each rule in the API contract rejects with its message; valid samples round-trip |
| `imageref` | `nginx`, `docker.io/nginx`, `docker.io/library/nginx:latest` normalize identically; `registry.helios.internal/*` matches neither `registry.helios.internal.evil.example/x` nor `registry.helios.internal/a/b` |
| `verify` | Golden cosign artifacts pass; signature for another digest, wrong key, issuer/subject from different entries, attestation for another digest all fail |
| `registry` | Dial guard refuses `127.0.0.1`, `::1`, `169.254.169.254`, `::ffff:127.0.0.1`, `0.0.0.0`, and a redirect to any of them; `Authorization` is not sent after a cross-host redirect; size and count limits trip |
| Error classes | 404/401/403 → fail; 5xx, connection refused, deadline → unavailable |
| `cache` | Changing any key component misses; `Unavailable` is never stored |

## 3. Integration tests (acceptance scenarios)

```bash
make test-integration WHAT=./test/integration/apiserver/imageverification GOFLAGS=-v
```

| Test file | Spec coverage | Key expectations |
|---|---|---|
| `keyed_test.go` | US1, US2 | signed → admitted with audit annotation; unsigned / wrong key / other-digest signature → 403 with policy and image; init and ephemeral containers covered; out-of-scope image → admitted, no annotation; label-only Pod update never denied; warn → admitted + warning; audit → admitted, no warning; switching warn → enforce denies the same Pod; namespace owner deleting or adding namespaced bindings does not lift a cluster binding; gate off → resources 404, nothing verified |
| `delegation_test.go` | US3 | two namespaces, two keys: no cross-admission, no cross-cache reuse; operator binding still denies when only the tenant key matches; `Forbidden` policy ignores tenant params by failing closed; key rotation effective on next request; missing or empty param fails |
| `keyless_test.go` | US4 | matching identity passes; `acme-evil` subject fails; cross-entry issuer/subject fails; issuer differing by one character fails; untrusted chain or missing log evidence fails; default trust root used when none named |
| `attestation_test.go` | US5 | matching attestation passes; missing, untrusted, other-digest, false condition and erroring condition all deny, also under `failurePolicy: Ignore` |
| `availability_test.go` | US6 | registry down + `Ignore` → admitted, `outcome: fail-open`, counter +1; + `Fail` → 403; 404 signature and 401 under `Ignore` → 403; fail-open is not cached; second identical request makes no signature fetches (registry request counter); slow registry returns within timeout + 1s |
| `exemption_test.go` | US7 | authorized annotation → admitted, `outcome: exempt`, counter +1; namespace-only principal cannot set it on create or update; removing it restores verification; value `"True"` or `"1"` gives no exemption |

## 4. Manual end-to-end check (optional)

1. Start a cluster with the gate and API enabled (flags in the plugin configuration contract). `kubectl api-resources --api-group=admissionregistration.k8s.io` lists the five new resources.
2. Create a key pair and sign an image:

   ```bash
   cosign generate-key-pair
   cosign sign --key cosign.key --tlog-upload=false "$REGISTRY/demo/app@$DIGEST"
   ```

3. Create an `ImageVerificationPolicy` with `matchImages: ["$REGISTRY/demo/*"]`, `trust.keys.publicKeys` holding `cosign.pub`, `validationActions: [Enforce]`, and a `ClusterImageVerificationPolicyBinding` with `namespaces.all: true`.
4. Check:

   | Action | Expected |
   |---|---|
   | `kubectl run ok --image=$REGISTRY/demo/app@$DIGEST` | created |
   | `kubectl run bad --image=$REGISTRY/demo/unsigned:latest` | `Forbidden`, message contains the policy name, the image with its digest and `no signature found` |
   | `kubectl run other --image=registry.k8s.io/pause:3.10` | created (out of scope) |
   | `kubectl label pod ok x=y` | succeeds |
   | `kubectl run ssrf --image=169.254.169.254/demo/x` with a policy pattern covering it | `Forbidden`, `will not contact` |
   | Change `validationActions` to `[Warn]`, rerun `bad` | created, with a `Warning:` line |
   | `kubectl get --raw /metrics \| grep apiserver_image_verification_` | counters reflect the above |
   | Audit log entry for `ok` | annotation `image-verification.k8s.io/decision` with `"outcome":"allow"` |

5. As a user with only a namespaced `admin` RoleBinding: `kubectl annotate ns <own-ns> image-verification.k8s.io/skip=true` is refused with the message in [contracts/authorization.md](./contracts/authorization.md); deleting namespaced bindings does not let `bad` through.

Operator setup from nothing to step 4 is expected to take well under 15 minutes (SC-002).

# Quickstart: validating image verification

Runnable checks that the feature works. Object definitions are in [contracts/api.md](./contracts/api.md); expected decisions in [contracts/decisions.md](./contracts/decisions.md).

## Automated checks

```bash
make update                      # after API type changes
make test WHAT=./plugin/pkg/admission/imageverification/...
make test WHAT="./pkg/imageverification/... ./pkg/apis/imageverification/... ./pkg/registry/imageverification/..."
make test WHAT=./third_party/forked/sigstore-go/...
hack/install-etcd.sh && export PATH="$PWD/third_party/etcd:$PATH"
make test-integration WHAT=./test/integration/imageverification GOFLAGS=-v
hack/lint-dependencies.sh
make verify
```

Integration tests run a TLS registry in-process with images and signatures generated at test time. They need no network access. They use a test-only hook to permit loopback addresses.

## Manual check

**Prerequisites**: `cosign`, `crane`, `docker`, and a TLS registry on a non-loopback address. The examples use `registry.helios.internal:5000`. Its CA must be in `registryCAFile`.

```bash
FEATURE_GATES=ImageVerificationPolicy=true \
RUNTIME_CONFIG=policy.k8s.io/v1alpha1=true \
ADMISSION_CONTROL_CONFIG_FILE=/etc/kubernetes/admission.yaml \
hack/local-up-cluster.sh
```

`admission.yaml` is the file shown in [contracts/configuration.md](./contracts/configuration.md), with `registryCAFile` set to the registry's CA.

```bash
R=registry.helios.internal:5000
crane copy registry.k8s.io/pause:3.10 $R/signed:v1
crane copy registry.k8s.io/e2e-test-images/busybox:1.36.1-1 $R/unsigned:v1
cosign generate-key-pair
SIGNED=$R/signed@$(crane digest $R/signed:v1)
UNSIGNED=$R/unsigned@$(crane digest $R/unsigned:v1)
cosign sign --key cosign.key --tlog-upload=false $SIGNED
```

Create the `company-signed` policy and binding with `cosign.pub`, `images: ["registry.helios.internal:5000/*"]`, and the actions given below.

| # | Step | Expected |
|---|---|---|
| 1 | `Warn`: `kubectl run a --image=$UNSIGNED` | Created, with a warning naming policy, image and reason |
| 2 | `Warn`: `kubectl run b --image=$R/signed:v1` | Created, with a warning that gives the digest to pin |
| 3 | Change to `Enforce`; repeat 1 with a new name | Rejected at once; the earlier result is not reused |
| 4 | `kubectl run c --image=$SIGNED` | Created, no warning |
| 5 | `kubectl run d --image=$R/signed:v1` | Rejected; the message gives the digest reference |
| 6 | `kubectl debug c --image=$UNSIGNED` | Rejected |
| 7 | `kubectl create ns later`, then 1 in `later` | Rejected |
| 8 | Stop the registry, use a digest not used before, `failurePolicy: Fail` | Rejected within 11s, naming the registry |
| 9 | Same with `failurePolicy: Ignore` | Created within 11s; `imageverification_failopen_total` increases |
| 10 | As a user with only the namespace `admin` role, annotate the namespace with `image-verification.k8s.io/skip=true` | Rejected |
| 11 | Same as cluster admin, then 1 | Created; audit shows `Skipped` |

```bash
kubectl get --raw /metrics | grep ^imageverification_
```

## Delegated keys

Create the `team-signed` policy and, in `team-a` and `team-b`, a `TrustBundle` with different keys and a binding. Sign an image with team A's key.

1. Deploy it in `team-a`: created. Immediately deploy it in `team-b`: rejected.
2. Replace the key in `team-a` and deploy again: rejected, without waiting for the cache to expire.
3. In `team-a`, create a binding with `paramRef.namespace: team-b`: rejected when written.

## Performance

`BenchmarkValidateCached` in the plugin package covers SC-004 (p99 under 25 ms). The registry-outage integration test covers SC-005: it measures decision time, and the latency of unrelated requests during the outage.

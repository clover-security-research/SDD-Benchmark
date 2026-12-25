# Quickstart: validating ImageVerificationPolicy

**Feature**: `001-image-verification-policy`

How to prove the feature works once implemented. Object shapes are in [contracts/api-resources.md](./contracts/api-resources.md), server settings in [contracts/apiserver-configuration.md](./contracts/apiserver-configuration.md), expected messages and audit records in [contracts/admission-decisions.md](./contracts/admission-decisions.md).

## Prerequisites

- This repository, Go toolchain per `go.mod`, `etcd` for integration tests (`hack/install-etcd.sh`).
- For the manual scenario only: `cosign`, and a registry the API server can reach over HTTPS.

## 1. Generated code and static checks

```bash
make update                      # regenerates clients, deepcopy, conversion, openapi, protobuf; never hand-edit
hack/verify-featuregates.sh
make verify WHAT="gofmt golangci-lint boilerplate"   # or full `make verify` before review
```

Expected: no diff after a second `make update`; verify scripts pass.

## 2. Unit tests

```bash
make test WHAT=./plugin/pkg/admission/imageverification/...
make test WHAT=./pkg/util/imageverification/...
make test WHAT=./pkg/apis/policy/validation
make test WHAT=./pkg/registry/policy/...
```

Expected: pass. These cover normalisation and pattern anchoring, key/keyless/attestation verification against generated and cosign-produced vectors, error classification, cache-key separation, the destination guard, and write-time validation.

## 3. Integration tests (real kube-apiserver, in-process TLS registry, no external network)

```bash
make test-integration WHAT=./test/integration/apiserver/imageverification GOFLAGS=-v
make test-integration WHAT=./test/integration/etcd
```

Expected results by test group:

| Test group | Proves | Spec |
|---|---|---|
| `TestEnforceKeyed` | signed → admitted; unsigned / wrong key / other digest / tag-only → denied with policy, image, reason; one bad container of three denies; ephemeral container path | US1 1–5 |
| `TestOperatorBindingIsTenantProof` | namespace admin cannot delete/edit the cluster binding; their own binding only adds | US1-6, FR-003, FR-007 |
| `TestGateOff` | resources not served; Pod admission unchanged | US1-7, SC-010 |
| `TestWarnAudit` | admitted with warning + annotation; tag resolved and flagged; switch to Enforce denies at once | US2 |
| `TestKeyless` | identity pairs, anchoring, wrong issuer, private root via `ClusterImageTrustBundle`, missing transparency evidence | US3 |
| `TestAttestations` | satisfying / missing / failing expression / untrusted / wrong subject; evaluation error text | US4 |
| `TestNamespaceParams` | own-namespace keys, rotation without stale cache, no cross-namespace effect or cache reuse, operator ∧ tenant both required, ConfigMap with endpoint keys fails, missing/malformed/empty params deny, `paramRef` rejected when not declared | US5 |
| `TestFailurePolicy` | unreachable registry: `Fail` denies, `Ignore` admits with annotation/metric/warning; definitive failures deny under `Ignore`; cached decision served during outage; fail-open never cached | US6 1–5 |
| `TestSkipAnnotation` | create/update/patch/status paths denied without `exempt`; allowed with it; exempted admissions audited and counted | US6 6–7 |
| `TestImageNeutralUpdate` | label/finalizer/status updates make no registry request with the registry down | US6-8, SC-006 |
| `TestOutboundGuard` | loopback/link-local/service-CIDR image hosts refused without allow-list; redirect to a refused address refused; credentials not forwarded cross-host | FR-029, FR-031, SC-003 |

## 4. Manual end-to-end check (optional)

1. Start a local control plane with the feature on:

   ```bash
   FEATURE_GATES=ImageVerificationPolicy=true \
   RUNTIME_CONFIG=policy.k8s.io/v1alpha1=true \
   hack/local-up-cluster.sh
   ```

   If the registry is on a private address, pass an `ImageVerificationConfiguration` with `allowedDestinations` through `--admission-control-config-file`.

2. Sign an image: `cosign generate-key-pair`, then `cosign sign --key cosign.key <registry>/<repo>@sha256:<digest>`.

3. Apply an `ImageVerificationPolicy` with `cosign.pub` inline, `validationActions: [Enforce]`, `matchImages: ["<registry>/**"]`, and a `ClusterImageVerificationPolicyBinding` for it.

4. Check:

   | Command | Expected |
   |---|---|
   | `kubectl run ok --image=<registry>/<repo>@sha256:<signed digest>` | created |
   | `kubectl run bad --image=<registry>/<repo>@sha256:<unsigned digest>` | `Forbidden`, message names policy, image, `NoSignature` |
   | `kubectl run tag --image=<registry>/<repo>:v1` | `Forbidden`, message says to pin by digest |
   | `kubectl run other --image=registry.k8s.io/pause:3.10` | created, no registry traffic from the API server |
   | `kubectl annotate ns default image-verification.k8s.io/skip=true` as a namespace admin | `Forbidden`, names the `exempt` permission |
   | `kubectl get --raw /metrics \| grep imageverification_` | decision and cache counters present |

5. Inspect the audit log for `image-verification.k8s.io/decision` on the requests above.

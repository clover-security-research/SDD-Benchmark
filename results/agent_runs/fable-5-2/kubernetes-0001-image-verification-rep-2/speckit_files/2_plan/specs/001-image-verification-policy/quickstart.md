# Quickstart: validating Image Verification Policy

How to prove the feature works once implemented. Object shapes: [contracts/api-resources.md](./contracts/api-resources.md). Expected messages, audit and metrics: [contracts/admission-behavior.md](./contracts/admission-behavior.md). Instance options: [contracts/admission-configuration.md](./contracts/admission-configuration.md).

## Prerequisites

- This repository builds (`make all WHAT=cmd/kube-apiserver`); Go as pinned by `go.mod`.
- `etcd` for integration tests: `hack/install-etcd.sh`, then put `third_party/etcd` on `PATH`.
- For the manual path only: `cosign` and a registry you can push to over HTTPS.

## 1. Automated validation

```bash
# Generated code and API rules are in sync
make update && make verify WHAT="codegen openapi-spec vendor featuregates"

# Unit tests: API validation, reference/pattern matching, verifier, registry client, cache, plugin
make test WHAT="./pkg/apis/policy/... ./pkg/registry/policy/... ./plugin/pkg/admission/imageverification/..."

# Parser fuzz targets (short smoke run)
go test ./plugin/pkg/admission/imageverification/verify/ -run=^$ -fuzz=FuzzParseBundle -fuzztime=30s

# End-to-end through a real kube-apiserver and an in-process TLS registry
make test-integration WHAT=./test/integration/imageverification GOFLAGS=-v
```

Expected: all pass. The integration suite maps to the spec as follows.

| Test group | Proves |
|---|---|
| `TestEnforceKeyed` | US1 1–7: signed admitted; unsigned / wrong key / copied signature denied; init, ephemeral and image-volume references covered |
| `TestAttestations` | US2 1–5: missing, untrusted and wrong-image attestations denied; malformed rule rejected at write |
| `TestWarnAuditModes` | US3 1–4: warning text, audit annotation, switch to enforce takes effect on next request, metrics present |
| `TestKeyless` | US4 1–5: issuer/subject pairing, look-alike subjects, default trust root, write-time rejection |
| `TestNamespaceTrust` | US5 1–8 and SC-002: per-namespace keys, no cross-namespace effect or cache reuse, operator pair cannot be relaxed, key rotation immediate, `edit` cannot write trust |
| `TestAvailability` | US6 1–5: cache hit makes no registry request; fail-closed and fail-open on outage; 401/404 are not fail-open; deletes and image-neutral updates unaffected; deadline honoured |
| `TestOutboundGuard` | FR-032–036: no contact for out-of-scope images; loopback/link-local refused; redirect drops credentials; instance credentials only to listed hosts |
| `TestFeatureGateOff` | FR-051: resources not served, zero registry requests |
| `TestPodUnmodified` | SC-010: stored Pod equals submitted Pod |

## 2. Manual validation on a local cluster

```bash
cat > /tmp/admission.yaml <<'EOF'
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
  - name: ImageVerificationPolicy
    configuration:
      apiVersion: imageverification.admission.k8s.io/v1alpha1
      kind: Configuration
EOF

FEATURE_GATES=ImageVerificationPolicy=true \
RUNTIME_CONFIG=policy.k8s.io/v1alpha1=true \
ADMISSION_CONTROL_CONFIG_FILE=/tmp/admission.yaml \
hack/local-up-cluster.sh
```

In another shell (`export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig`):

1. **Sign an image**: `cosign generate-key-pair`, push an image to `$REG/demo/app`, `cosign sign --key cosign.key $REG/demo/app@$DIGEST`. Push a second, unsigned image `$REG/demo/other`.
2. **Policy and binding**: apply an `ImageVerificationPolicy` with `images: ["$REG/demo/**"]`, the contents of `cosign.pub` under `trust.publicKeys`, `validationActions: [Enforce]`, and a `ClusterImageVerificationPolicyBinding` naming it.
3. **Check**:

   | Command | Expected |
   |---|---|
   | `kubectl run ok --image=$REG/demo/app@$DIGEST` | created |
   | `kubectl run bad --image=$REG/demo/other@$DIGEST2` | `Forbidden … SignatureNotFound` naming policy and image |
   | `kubectl run tag --image=$REG/demo/app:latest` | `Forbidden … TagNotAllowed: reference the image by digest` |
   | `kubectl run out --image=registry.k8s.io/pause:3.10` | created (out of scope) |
   | `kubectl debug ok --image=$REG/demo/other@$DIGEST2` | `Forbidden` |
   | `kubectl label pod ok x=y`; `kubectl delete pod ok` | succeed, also with the registry stopped |

4. **Warn mode**: change `validationActions` to `[Warn]`; rerun the `bad` Pod → created, with a `Warning:` line.
5. **Observability**: `kubectl get --raw /metrics | grep apiserver_image_verification_` shows decision and cache counters; with audit logging enabled, the Pod create events carry `image-verification.k8s.io/decision`.
6. **Gate off**: restart without the feature gate; `kubectl get imageverificationpolicies` → resource not found; the `bad` Pod is created.

Steps 1–3 are the SC-003 path and should take well under 15 minutes.

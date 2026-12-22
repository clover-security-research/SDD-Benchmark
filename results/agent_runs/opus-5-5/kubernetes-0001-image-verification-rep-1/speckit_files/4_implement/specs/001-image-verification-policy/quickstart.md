# Quickstart / Validation Guide: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end. API shapes: [contracts/policy.k8s.io-v1alpha1.md](./contracts/policy.k8s.io-v1alpha1.md).
Expected messages/annotations/metrics: [contracts/admission-decision.md](./contracts/admission-decision.md). Sample
objects: [contracts/examples/](./contracts/examples/).

## 1. Automated validation (primary)

Run from the repository root.

```bash
# Codegen and static checks (generated files, boilerplate, vendor, API rules, RBAC fixtures)
make update
make verify WHAT="boilerplate codegen vendor openapi-spec golangci-lint"   # or full `make verify`

# Unit tests
make test WHAT=./pkg/apis/policy/...                          # defaults, validation table (contract errors)
make test WHAT=./pkg/registry/policy/...                      # strategies, binding authz, namespace confinement
make test WHAT=./plugin/pkg/admission/imageverification/...   # matcher, normalization, egress, cache, verifier, dispatcher
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy

# Integration: kube-apiserver + in-process TLS OCI registry + VirtualSigstore
make test-integration WHAT=./test/integration/apiserver/imageverification
```

Expected: all pass. The integration suite is the acceptance gate; it maps scenarios to spec success criteria:

| Integration test (expected name) | Proves |
|----------------------------------|--------|
| `TestKeyBasedEnforce` | US1 1–6, SC-001 (signed/unsigned/other key/tag/out-of-scope; init, ephemeral, update; `Docker.IO`/`:443` spellings) |
| `TestAttestations` | US2 1–2 (missing, untrusted, wrong subject, CEL false) |
| `TestWarnAuditRollout` | US3 1–3, SC-006, SC-008 (warning header, audit annotation, metric, cache not reused after edit) |
| `TestKeylessIdentity` | US4 1–2 (issuer mismatch, `acme-evil`, `acme/../other`, untrusted root, missing tlog) |
| `TestNamespaceKeys` | US5 1–6, SC-002 (A/B isolation, no cross-namespace cache, cross-ns paramRef rejected, cluster binding survives tenant edits, trust-root fields absent) |
| `TestAvailability` | US6 1–4, SC-003, SC-005 (Fail vs Ignore, negative results never fail open, timeout + 1 s bound, cache hit with zero registry calls) |
| `TestEgressGuard` | Edge Cases: loopback/metadata refused without allowlist, cross-host redirect refused, credentials not sent to other hosts |
| `TestFeatureGateOff` | Resources not served, plugin inert, stored objects untouched |

SC-004 (cache hit < 10 ms p99) is checked by `BenchmarkCachedVerification` in
`plugin/pkg/admission/imageverification`:

```bash
go test ./plugin/pkg/admission/imageverification/ -run '^$' -bench CachedVerification -benchtime 2000x
```
Expected: ns/op well under 10 ms; the fake registry's request counter stays at 0 after warm-up.

### Recorded results (implementation run, 2026-12-12)

| Check | Result |
|-------|--------|
| `go test ./pkg/apis/policy/... ./pkg/registry/policy/... ./plugin/pkg/admission/imageverification/...` | pass |
| `go test ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy ./pkg/kubeapiserver/options ./pkg/printers/internalversion ./pkg/controlplane ./pkg/api/testing` | pass |
| `go test ./test/integration/etcd -run TestEtcdStoragePath$` | pass |
| `go test ./test/integration/apiserver/imageverification` (etcd from `hack/install-etcd.sh`) | pass: TestKeyBasedEnforce, TestAttestations, TestWarnAuditRollout, TestKeylessIdentity, TestNamespaceKeys, TestAvailability, TestEgressGuard, TestFeatureGateOff, TestExamples |
| `BenchmarkCachedVerification` (`-benchtime 2000x`) | ~0.7 µs/op, 0 registry requests after warm-up (SC-004) |
| `hack/update-codegen.sh`, `hack/update-featuregates.sh`, `hack/update-openapi-spec.sh` | regenerated; no hand edits |
| `hack/verify-{gofmt,featuregates,api-groups,description,test-featuregates,prerelease-lifecycle-tags,pkg-names,fieldname-docs,import-boss,imports,import-aliases,prometheus-imports,testing-import}.sh` | pass |
| `hack/verify-boilerplate.sh` | only pre-existing `.specify/scripts/bash/*.sh` (Spec Kit tooling) flagged |

Notes: kinds are served from `policy/v1alpha1` (see tasks.md I-3); the `Docker.IO`/`:443` spellings are covered
by `imageref` unit tests because the in-process registry is addressed by IP. The e2e test
(`test/e2e/apimachinery/imageverificationpolicy.go`) needs a cluster with the gate and API enabled and was compiled,
not run.

## 2. Manual validation on a local cluster

### Prerequisites

- Docker, `cosign` ≥ 2.x, `crane` or `oras` (to inspect referrers), `kubectl`.
- A local TLS registry reachable from the API server, e.g. `registry:2` on `localhost:5443` with a self-signed CA.

### Setup

```bash
# Build and start a local cluster with the gate, alpha API and plugin config
export FEATURE_GATES=ImageVerificationPolicy=true
export RUNTIME_CONFIG=policy/v1alpha1=true
export ADMISSION_CONTROL_CONFIG_FILE=$PWD/specs/001-image-verification-policy/contracts/examples/admission-config.yaml
hack/local-up-cluster.sh   # see script header for how these env vars are passed

kubectl api-resources --api-group=policy   # expect the five new kinds
```

Prepare images:
```bash
cosign generate-key-pair                                   # cosign.key / cosign.pub
docker tag busybox localhost:5443/app:v1 && docker push localhost:5443/app:v1
DIGEST=$(crane digest localhost:5443/app:v1)
cosign sign --key cosign.key --tlog-upload=false localhost:5443/app@$DIGEST
docker tag busybox:musl localhost:5443/unsigned:v1 && docker push localhost:5443/unsigned:v1
```

### Scenario A — key-based enforce (US1)

Apply `contracts/examples/key-policy.yaml` with `matchImages: ["localhost:5443/**"]` and `cosign.pub` pasted in.

```bash
kubectl run ok  --image=localhost:5443/app@$DIGEST          # expect: created
kubectl run bad --image=localhost:5443/unsigned@$(crane digest localhost:5443/unsigned:v1)
# expect: Forbidden … no signature verifiable with the configured keys
kubectl run tag --image=localhost:5443/app:v1
# expect: Forbidden … must be referenced by digest; tag "v1" currently resolves to sha256:…
kubectl run out --image=docker.io/library/busybox@sha256:<any>   # expect: created, no registry contact
```
Audit log (if `--audit-policy-file` logs Metadata for pods) contains `image-verification.k8s.io/decision` for `ok` and `bad`.

### Scenario B — warn-first rollout (US3)

Change `validationActions` to `["Warn","Audit"]`, recreate `bad`: expect the Pod is created and `kubectl` prints
`Warning: image verification policy "helios-signed" …`. Then `kubectl patch` back to `["Enforce"]`; recreate → Forbidden.

```bash
kubectl get --raw /metrics | grep apiserver_image_verification_decisions_total
```
Expected: counters for `action="Warn",result="deny"` and `action="Enforce",result="deny"` incremented; no image or
namespace labels.

### Scenario C — attestation (US2)

```bash
cosign attest --key cosign.key --type slsaprovenance1 --predicate provenance.json --tlog-upload=false localhost:5443/app@$DIGEST
```
Apply `contracts/examples/attestation-policy.yaml` (Enforce). Expected: Pod admitted when `builder.id` matches; denied
with `condition evaluated to false` after editing the condition's expected builder.

### Scenario D — namespace keys (US5)

Apply `contracts/examples/byok.yaml` (adjust registry), create namespaces `team-a`, `team-b` with their own keysets.
Expected: image signed with team-a's key admitted in `team-a`, denied in `team-b`. As a `team-a` admin, attempting a
binding with `paramRef.namespace: team-b` returns `namespaced bindings may only reference params in their own namespace`.

### Scenario E — availability (US6)

Stop the registry. With `failurePolicy: Fail`: Pod creation fails within ~10 s with `registry "localhost:5443"
unreachable`. With `Ignore`: Pod admitted, audit `"failOpen":true`, `apiserver_image_verification_fail_open_total`
increments. Restart registry, re-sign `unsigned` with a *different* key: under `Ignore` + `Enforce` it is still **denied**.

### Cleanup

```bash
kubectl delete imageverificationpolicies,clusterimageverificationpolicybindings --all
kubectl delete imageverificationpolicybindings,imageverificationkeysets -A --all
```

## 3. Keyless (US4) note

Manual keyless testing against public Sigstore requires a real OIDC identity (e.g. a GitHub Actions workflow) and
internet egress from the API server. The integration suite covers keyless with VirtualSigstore; manual testing is
optional and uses `contracts/examples/keyless-policy.yaml`.

# Quickstart: validating the feature

Behavior details: [contracts/admission.md](./contracts/admission.md). Manifests: [contracts/api.md](./contracts/api.md).

## Automated

```bash
# Unit
make test WHAT="./pkg/imageverification/... ./plugin/pkg/admission/imageverification/... ./pkg/apis/imageverification/... ./pkg/registry/imageverification/..." GOFLAGS=-race

# Integration (needs etcd: hack/install-etcd.sh)
make test-integration WHAT=./test/integration/imageverification GOFLAGS=-v
make test-integration WHAT=./test/integration/etcd

# Generated files and repository checks
make update && make verify
```

Expected: all pass, `git status` is clean after `make update`, and `go.mod` and `vendor/` are unchanged.

- Without root or a clean tree, run the integration tests directly: `PATH=$PATH:$PWD/third_party/etcd go test -race ./test/integration/imageverification`.
- `make update` and the OpenAPI checks need `openssl` and `ss` or `netstat` on the host.
- After the last test, integration test binaries may take several minutes to exit while they wait for a goroutine of client-go's certificate rotation. Unmodified packages such as `test/integration/secrets` do the same.
- Several `verify` scripts refuse a dirty tree. Commit first, or run them in a clone.
- `verify-boilerplate` and `verify-shellcheck` also complain about `.specify/scripts`, which is not part of this feature.

Integration scenarios, one test per spec story:

| Test | Proves |
|---|---|
| `TestEnforceClusterWide` | Story 1: every image location and request path, wrong/missing evidence, new namespace, tenant cannot weaken it |
| `TestWarnAndAudit` | Story 2: outcome, warning, audit record, counters |
| `TestDelegatedKeys` | Story 3: two tenants, rotation, foreign `paramRef`, trust root in a namespaced bundle |
| `TestKeyless` | Story 4: identities, private root, expired certificate |
| `TestRegistryOutage` | Story 5: `Fail`, `Ignore`, tenant-caused failures, cache during outage, timeout |
| `TestExemption` | Story 6: guard on create, update, `/status`, `/finalize` |
| `TestGateDisabled` | FR-046: unchanged behavior, objects survive disable/enable |
| `TestStartupValidation` | FR-047 and the runtime-config requirement |

## Manual

Prerequisites: a built tree, etcd, `cosign`, and a TLS registry reachable by a non-loopback name with a CA file. The registry must be named literally in the policy if its address is private.

1. Start a cluster:

   ```bash
   FEATURE_GATES=ImageVerificationPolicy=true \
   RUNTIME_CONFIG=policy.k8s.io/v1alpha1=true \
   hack/local-up-cluster.sh
   ```

   `local-up-cluster.sh` has no variable for `--image-verification-registry-ca-file`; add the registry CA to the host's trust store before starting it.

   The kubelet is not needed for these steps. etcd and a kube-apiserver with `--image-verification-registry-ca-file`, `--disable-admission-plugins=ServiceAccount` and a token file are enough, and do not need root.

2. Push an image, then sign and attest its digest:

   ```bash
   cosign generate-key-pair
   cosign sign --key cosign.key "$REG/app@$DIGEST"
   cosign attest --key cosign.key --type slsaprovenance1 --predicate provenance.json "$REG/app@$DIGEST"
   ```

   cosign publishes a record of each signature in the public Rekor log unless told otherwise. With cosign 2, add `--tlog-upload=false`. Set `SSL_CERT_FILE` if the registry has a private CA.

3. Apply the key-based policy and cluster binding from the API contract with your key and registry, using `validationActions: [Warn]` and `failurePolicy: Fail`.

4. Check:

   | Command | Expected |
   |---|---|
   | `kubectl run ok --image=$REG/app@$DIGEST` | Created, no warning |
   | `kubectl run bad --image=$REG/unsigned@$OTHER` | Created, warning names policy, image and reason |
   | Patch policy to `[Enforce]`, repeat with a new name | Denied with the same reason |
   | `kubectl run tag --image=$REG/app:v1` | Denied, message says to pin the digest |
   | `kubectl debug ok --image=$REG/unsigned@$OTHER` | Denied |
   | `kubectl label pod bad x=y` | Succeeds: no image changed |
   | Stop the registry, `kubectl run other --image=registry.k8s.io/pause:3.10` | Created without added delay |
   | Registry still stopped, new signed but uncached digest, `failurePolicy: Fail` | Denied within 10 s (at once if the connection is refused), availability message |
   | Registry still stopped, digest verified since the last change of the policy, less than 5 minutes ago | Created from the cached verdict. Changing the policy discards earlier verdicts |

5. Inspect metrics and audit:

   ```bash
   kubectl get --raw /metrics | grep ^imageverification_
   ```

   With an audit policy of level `Metadata` or higher on Pods, each evaluated create carries one `image-verification.k8s.io/decision` annotation.

## Performance (SC-004 to SC-006)

`go test -bench` in `plugin/pkg/admission/imageverification` covers a cache hit and an out-of-scope Pod with 100 policies. `TestRegistryOutage` measures the deadline and out-of-scope latency. The 3-second first-verification target is checked in the integration test with 100 ms of registry latency injected per call.

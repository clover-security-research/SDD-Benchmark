# Quickstart: Validating Cross-Namespace Secret Sharing

Validation guide for the implementation. API shapes: [contracts/sharing.k8s.io-v1alpha1.md](./contracts/sharing.k8s.io-v1alpha1.md). Field rules: [data-model.md](./data-model.md).

## Prerequisites

- Go toolchain from `.go-version`, etcd from `hack/install-etcd.sh` (integration tests).
- Generated code current: `make update` after API type changes; `make verify` must pass.

## 1. Automated checks

```sh
# unit: API validation, strategies (authz fakes), consent helper, rendering, remote error mapping, config
make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/sharing/... ./pkg/controller/secretsharing/..."

# RBAC golden files and roles
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy

# kubectl create/describe
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/create ./staging/src/k8s.io/kubectl/pkg/describe"

# integration: stories 1–8 and SC-007 security cases (includes the two-apiserver peer test)
make test-integration WHAT=./test/integration/secretsharing

# storage/discovery coverage
make test-integration WHAT=./test/integration/etcd KUBE_TEST_ARGS="-run TestEtcdStoragePath"
```

Expected: all pass. The fan-out integration test logs throughput; it must project ≤60 s for 4,100 namespaces at the default `--secret-sharing-api-qps`.

## 2. Manual single-cluster walk-through

```sh
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

No `--secret-sharing-config` is needed for single-cluster scenarios (defaults apply).

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 import | create ns `payments`, `checkout`, `billing`; Secret `payments/payments-signing-key` with `tls.crt`,`tls.key`,`ca.key`; export with `keys: [tls.crt, tls.key]`, consumers `[checkout]`; `kubectl create secretimport payments-signing-key -n checkout --from=payments/payments-signing-key --map=tls.crt=cert.pem` | within 60 s `checkout/payments-signing-key` has `cert.pem`, `tls.key`, no `ca.key`; import `Synced=True` |
| 2 | US1 reject | same import in `billing` | 403 naming the export and `billing` |
| 3 | US1 immutability | `kubectl patch secretimport ... --type=merge -p '{"spec":{"exportRef":{"name":"other"}}}'` | 422 `field is immutable` |
| 4 | US2 rotate | update source `tls.crt`; `kubectl get secretimport -n checkout -w` | new `sourceResourceVersion` ≤60 s |
| 5 | US2 drift | edit `checkout/payments-signing-key` data by hand | restored; `DriftCorrected` event |
| 6 | US3 view-only | as a user bound to `view` in `checkout`: `kubectl describe secretimport -n checkout`; `kubectl get secret -n checkout payments-signing-key` | describe shows condition/reason/lastSyncTime; secret read forbidden |
| 7 | US6 revoke | remove `checkout` from consumers; rotate source | import `NotAConsumer`; local Secret keeps old value; export status `listed: false`; re-add → resumes |
| 8 | US4 push perm | as `edit` user create Push export | 403 naming `push` verb |
| 9 | US4 push | as cluster-admin: Push export `consumers.namespaceSelector: {}`; label two of three ns `sharing.k8s.io/accept-push=true`; then create a 4th labelled ns | only labelled ns receive target; 4th within one resync; `kube-system` labelled still receives nothing |
| 10 | US4 conflict/adopt | pre-create `regcred` in a labelled ns: once unmarked, once with `sharing.k8s.io/adopt-for=secretexport/platform/registry` | unmarked: untouched + `TargetConflict` in export status; marked: same UID kept, data replaced, `Adopted` event |
| 11 | US5 ConfigMap | import `--as=ConfigMap` against export without/with `allowedRepresentations: [Secret, ConfigMap]` | rejected / ConfigMap with `data`+`binaryData` |
| 12 | US8 bootstrap | create ns with `sharing.k8s.io/bootstrap-from=payments` and an import in the same apply | admitted, `AwaitingConsumerGrant`, no target object; add ns to export → synced ≤60 s |
| 13 | Edge: SA token | export a `kubernetes.io/service-account-token` Secret | 422 |
| 14 | Edge: export recreated | delete + recreate export with same name | imports `ExportMissing`; recreate import → synced |
| 15 | Import deletion | delete import | target object garbage-collected; adopted pre-existing object also removed (documented) |
| 16 | Gate off | restart with gate off | API not served; materialized objects remain |

## 3. Peer clusters (US7)

Covered by `test/integration/secretsharing/peer_test.go`, which starts two test apiservers (A, B) and wires:

- B's `--secret-sharing-config` with peer `a` (server, CA) and `localClusterID: b`;
- A's `--secret-sharing-config` listing peer ID `b`, and A's `--authentication-config` per [contracts/fetch-subresource.md](./contracts/fetch-subresource.md#identity-provisioning-operator-exporting-cluster);
- ClusterRoleBinding `system:sharing:peer-fetch` → group `sharing.k8s.io:peers` on A.

Assertions: remote import syncs ≤2 min and follows rotation; unknown peer ID rejected at create; non-controller SA token from B → 401 on A; namespace not listed → `RemoteRejected` with `HTTP 403` and fixed message; redirect to an unregistered host → `RemoteUnavailable/RedirectRefused` and the test server at that host records zero requests; status never contains peer response text.

## 4. Security acceptance (SC-007)

Each line has a dedicated integration test case; all must fail closed:

- non-consumer namespace obtains data (admission + controller re-check paths);
- removed consumer gets a post-removal rotation;
- `edit`-only user writes into another namespace (Push without verb; export without source read);
- unmarked existing object overwritten;
- non-controller workload in peer fetches data;
- import makes the controller contact an unregistered endpoint.

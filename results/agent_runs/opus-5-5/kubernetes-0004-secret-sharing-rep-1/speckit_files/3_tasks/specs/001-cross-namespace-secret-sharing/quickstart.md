# Quickstart / Validation Guide: Cross-Namespace Secret Sharing

Runnable scenarios proving the feature end to end. Field semantics: [data-model.md](./data-model.md). Wire format and error messages: [contracts/](./contracts/).

## Prerequisites

- Linux host with Docker, Go per `go.mod` (1.27), and etcd installed via `hack/install-etcd.sh`.
- Build from this repository.

## 1. Automated checks

```bash
make update                                                      # generated code: deepcopy, conversion, protobuf, openapi, clients, applyconfigs
make verify WHAT="gofmt golangci-lint codegen generated-files"   # or plain `make verify`

make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/..."
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy  # role fixtures updated
make test WHAT=./staging/src/k8s.io/kubectl/pkg/describe
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create
make test WHAT=./test/declarative_validation/sharing/...

make test-integration WHAT=./test/integration/secretsharing
make test-integration WHAT=./test/integration/etcd             # storage path + round-trip for new types
```

Expected: all pass. `test/integration/secretsharing` contains one test per scenario below, plus the peer scenario using two in-process API servers.

## 2. Local cluster

```bash
FEATURE_GATES=CrossNamespaceSecretSharing=true \
RUNTIME_CONFIG="sharing.k8s.io/v1alpha1=true" \
hack/local-up-cluster.sh
export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig
kubectl api-resources --api-group=sharing.k8s.io    # secretexports, secretimports, peerclusters
```

Setup used by the scenarios:

```bash
kubectl create ns payments; kubectl create ns checkout; kubectl create ns marketing
kubectl -n payments create secret generic payments-signing-key \
  --from-literal=tls.crt=CRT --from-literal=tls.key=KEY --from-literal=ca.key=CAKEY
kubectl -n checkout create rolebinding alice-edit --clusterrole=edit --user=alice
kubectl -n payments create rolebinding owner-edit --clusterrole=edit --user=owner
kubectl -n checkout create rolebinding oncall-view --clusterrole=view --user=oncall
```

## 3. Scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| S1 | US1 pull | `kubectl --as=owner -n payments create secretexport payments-signing-key --secret=payments-signing-key --key=tls.crt --key=tls.key --consumer-namespace=checkout`; `kubectl --as=alice -n checkout create secretimport payments-signing-key --export=payments/payments-signing-key --map-key=tls.key=signing.key` | Within 60 s `kubectl -n checkout get secret payments-signing-key -o jsonpath='{.data}'` shows `tls.crt`, `signing.key` only (no `ca.key`); import `Synced=True`. |
| S2 | US1 non-consumer | `kubectl -n marketing create secretimport x --export=payments/payments-signing-key` | Create succeeds with a `Warning:` naming the export and `marketing`; import `Synced=False/NotAConsumer`; `kubectl -n marketing get secret x` → NotFound. |
| S3 | US1 no source read | Create user `nosecret` with a Role allowing only `secretexports` create in `payments`; try creating an export | `Forbidden` naming `get` on `secrets "payments-signing-key"`. |
| S4 | US2 rotation | Create 50 namespaces listed as consumers with imports (integration test does this); patch source `tls.crt` | All copies updated ≤ 60 s; `lastSyncTime`/`sourceResourceVersion` change. Patching only `ca.key` → no copy `resourceVersion` changes. |
| S5 | US3 observability | `kubectl --as=oncall -n checkout describe secretimport payments-signing-key`; delete the export and describe again | Shows Synced/Last Sync/Source RV; then `ExportMissing` naming the export. No value bytes anywhere (`grep -c CRT` on output and `kubectl get events -o yaml` = 0). |
| S6 | US3 export status | `kubectl --as=owner -n payments describe secretexport payments-signing-key` | Consumers table with `checkout listed=true`. Remove `checkout` from consumers → `listed=false`, import `NotAConsumer`, copy still present, no longer updated after rotation. |
| S7 | US4 push | As cluster-admin: export `regcred` in `platform` with `--push --consumer-selector=''`; `kubectl create ns team-a && kubectl label ns team-a sharing.k8s.io/accept-push=true` | `regcred` appears in `team-a`; absent in unlabelled namespaces and in `kube-system`. |
| S8 | US4 push RBAC | `kubectl --as=owner -n payments patch secretexport payments-signing-key --type=merge -p '{"spec":{"distribution":"Push","pushTarget":{}}}'` | `Forbidden` naming verb `push` and `system:sharing:pusher`. |
| S9 | US4/US5 conflict & adoption | Pre-create unrelated `regcred` in labelled `team-b` → export status `team-b conflict=TargetConflict`, object untouched. Annotate it `sharing.k8s.io/adopt-from=platform/regcred` | Object updated in place: same `metadata.uid`, `Adopted` event, no delete in audit log. |
| S10 | US5 import adoption | Pre-create `payments-signing-key` in `refunds`; import without then with `adoptExisting: true` | First `TargetConflict` (object untouched); then adopted in place (same UID). |
| S11 | US6 ConfigMap | Import with `--representation=ConfigMap` against export without `--allow-configmap` → `RepresentationNotAllowed`; enable it and add a non-UTF-8 key to the source | ConfigMap created; UTF-8 keys under `data`, the binary key under `binaryData`. |
| S12 | Lifecycle | Delete the import → copy deleted by GC. Recreate export with same name → import stays `ExportMissing` until import recreated. Restart apiserver+KCM with gate off → copies remain. | As described. |
| S13 | US7 peer | Integration test only (two API servers, JWT authenticator per [contracts/peer-fetch.md](./contracts/peer-fetch.md), `system:sharing:peer` bound to `sharing.k8s.io:peers`) | Data arrives; rotation ≤ 2 min with `--secret-sharing-remote-sync-period=60s`; unlisted namespace → `NotAConsumer`; unregistered `PeerCluster` → create rejected; redirecting test server → `RemoteUnavailable` naming the redirect host; token for peer A rejected by peer B (audience). |

## 4. E2E (alpha job)

```bash
make WHAT="test/e2e/e2e.test"
_output/bin/e2e.test --ginkgo.label-filter='Feature: containsAny CrossNamespaceSecretSharing' --kubeconfig=$KUBECONFIG
```

Expected: S1, S2, S4 (reduced to 5 imports), S7 and S12 (import deletion) pass.

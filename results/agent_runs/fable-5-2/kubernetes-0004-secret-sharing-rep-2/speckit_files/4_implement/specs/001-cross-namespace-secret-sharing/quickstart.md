# Quickstart: Validating Cross-Namespace Secret Sharing

A run guide for proving the feature works. Object shapes are in [contracts/api-examples.md](./contracts/api-examples.md); reasons in [contracts/status-events-metrics.md](./contracts/status-events-metrics.md); permissions in [contracts/rbac.md](./contracts/rbac.md).

## Prerequisites

- This repository, built at the feature branch. Go as pinned by `.go-version`.
- etcd for integration tests: `hack/install-etcd.sh`, then `export PATH="$(pwd)/third_party/etcd:${PATH}"`.
- For manual runs: a local cluster with the gate and API enabled.

  ```bash
  FEATURE_GATES=CrossNamespaceSecretSharing=true \
  RUNTIME_CONFIG=sharing.k8s.io/v1alpha1=true \
  hack/local-up-cluster.sh
  ```

  kube-controller-manager must run with `--use-service-account-credentials` (see research R8).

## Automated checks

```bash
# After changing API types, gates or RBAC
make update
hack/verify-codegen.sh && hack/verify-api-groups.sh && hack/verify-featuregates.sh && hack/verify-openapi-spec.sh

# Unit
make test WHAT="./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/secretsharing/... \
  ./pkg/controller/secretsharing/... ./plugin/pkg/admission/secretsharing/... \
  ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/..."
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/create/... ./staging/src/k8s.io/kubectl/pkg/describe/..."

# Integration (apiserver + controller in-process; fleet cases start two apiservers)
make test-integration WHAT=./test/integration/secretsharing
make test-integration WHAT=./test/integration/etcd          # storage paths for the new kinds
make test-integration WHAT=./test/integration/auth          # bootstrap policy fixtures
```

Expected: all pass. `make verify` must show no diff in generated files.

## Manual scenarios

Set up three namespaces and a source Secret:

```bash
kubectl create ns payments; kubectl create ns checkout; kubectl create ns marketing
kubectl -n payments create secret generic signing-key --from-literal=k=v1
```

### 1. Share with a named namespace (US1)

```bash
kubectl -n payments create secretexport signing-key --to-namespace=checkout
kubectl -n checkout create secretimport signing-key --export=payments/signing-key
kubectl -n checkout get secret signing-key -o jsonpath='{.data.k}' | base64 -d      # v1
kubectl -n marketing create secretimport signing-key --export=payments/signing-key
```

Expected: the copy exists in `checkout` and the import shows `SYNCED True`. The `marketing` create fails with `does not exist or does not list namespace "marketing" as a consumer`, and `kubectl -n marketing get secretimports` is empty. Repeat the `marketing` create with a non-existent export name: same message.

### 2. Export requires Secret read; Push requires `push` (US1 scenario 5, US4 scenario 3)

```bash
kubectl -n payments create role exporter --verb=create,update --resource=secretexports.sharing.k8s.io
kubectl -n payments create rolebinding exporter --role=exporter --user=nosecrets
kubectl -n payments create secretexport x --secret=signing-key --to-namespace=checkout --as=nosecrets
kubectl -n payments create rolebinding dev --clusterrole=admin --user=dev
kubectl -n payments create secretexport y --secret=signing-key --to-all-namespaces --distribution=Push --as=dev
```

Expected: both refused, the first naming `get` on the Secret, the second naming the `push` verb.

### 3. Rotate and revoke (US2)

```bash
kubectl -n payments create secret generic signing-key --from-literal=k=v2 --dry-run=client -o yaml | kubectl apply -f -
# checkout has v2 within 60 s
kubectl -n payments patch secretexport signing-key --type=merge -p '{"spec":{"consumers":{"namespaces":[]}}}'
kubectl -n payments create secret generic signing-key --from-literal=k=v3 --dry-run=client -o yaml | kubectl apply -f -
kubectl -n checkout get secret signing-key -o jsonpath='{.data.k}' | base64 -d      # still v2
kubectl -n checkout describe secretimport signing-key                                # NotAConsumer
kubectl -n payments describe secretexport signing-key                                # checkout LISTED false
```

Re-add `checkout`: the same import returns to `Synced` with `v3`. Delete and recreate the export: the import reports `ExportMissing` and stays there. Delete the import: the copy is gone.

### 4. Read-only health check (US3)

```bash
kubectl -n checkout create rolebinding oncall --clusterrole=view --user=oncall
kubectl -n checkout describe secretimport signing-key --as=oncall     # status, reason, times
kubectl -n checkout get secret signing-key --as=oncall                 # Forbidden
kubectl -n checkout get secretimport signing-key -o yaml --as=oncall | grep -c "$(printf v3 | base64)"   # 0
```

### 5. Push (US4)

```bash
kubectl create ns platform && kubectl -n platform create secret generic registry-pull --from-literal=a=b
kubectl label ns checkout sharing.k8s.io/accept-push=true
kubectl label ns kube-public sharing.k8s.io/accept-push=true
kubectl -n platform create secretexport registry-pull --to-all-namespaces --distribution=Push    # as cluster-admin
kubectl create ns later && kubectl label ns later sharing.k8s.io/accept-push=true
```

Expected: `registry-pull` appears in `checkout` and `later`; not in `marketing` (no label) and not in `kube-public` (excluded). Removing the label from `checkout` leaves the copy in place with label `sharing.k8s.io/orphaned=true`.

### 6. Conflict and takeover (US7)

```bash
kubectl create ns team-a && kubectl label ns team-a sharing.k8s.io/accept-push=true
kubectl -n team-a create secret generic registry-pull --from-literal=old=1
kubectl -n team-a label secret registry-pull sharing.k8s.io/managed-by=secret-sharing-controller   # hand-set label
# wait a sync: data still old=1; export status shows team-a TargetConflict
kubectl -n team-a annotate secret registry-pull sharing.k8s.io/adopt-by=SecretExport/other/registry-pull
# still untouched
kubectl -n team-a annotate --overwrite secret registry-pull sharing.k8s.io/adopt-by=SecretExport/platform/registry-pull
```

Expected: only after the last command is the Secret updated in place (same UID before and after), with an `Adopted` event on the export.

### 7. ConfigMap representation (US5)

Create an import with `--representation=ConfigMap` against an export without `--allow-configmap`: refused. Set `allowConfigMap: true`: a ConfigMap appears; binary values land in `binaryData`. Set it back to `false`: the import reports `RepresentationNotPermitted` and the ConfigMap stops updating.

### 8. Fleet (US6)

Covered end to end by `test/integration/secretsharing` (two apiservers). For a manual run, bring up two clusters and follow "Operator setup" in [contracts/peer-data-endpoint.md](./contracts/peer-data-endpoint.md), then:

| Step | Expected |
|---|---|
| In A: export listing `cluster-b` / `n1`. In B `n1`: `kubectl create secretimport … --from-cluster=cluster-a` | Synced; source change visible within 2 minutes |
| Same import in B `n2` | `NotAConsumer`, no copy |
| Import with `--from-cluster=unknown` | Refused at create; message has no endpoint |
| From any pod in B, request a token with A's audience and call A's `peerdata` | `401` |
| Stop A's API server | Import keeps data; `RemoteUnavailable` with an error class; no response text anywhere in status or events |
| Point a registered endpoint at a server that redirects to an unregistered host | `RedirectNotAllowed`; the unregistered host receives no request |

### 9. Disable (FR-048, FR-049)

Restart the control plane without the gate. Expected: `kubectl api-resources --api-group=sharing.k8s.io` is empty, existing copies are still readable Secrets/ConfigMaps, and nothing is updated.

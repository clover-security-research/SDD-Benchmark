# Validate the alpha implementation

Use disposable clusters running the implemented kube-apiserver and kube-controller-manager with CrossNamespaceSecretSharing=true, matching operator policy and the default controller selection. Run the shell examples with Bash, kubectl, and a test administrator context. Use synthetic data. The examples assume fresh namespaces.

## Pull, rotate, delist and clean up

```bash
set -eu
kubectl api-resources --api-group=sharing.k8s.io
for ns in payments checkout refunds; do kubectl create namespace "$ns"; done
kubectl -n payments create secret generic signing --from-literal=public=v1 --from-literal=private=hidden
kubectl apply -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: signing, namespace: payments}
spec:
  secretName: signing
  keys: [public]
  consumers: {namespaces: [checkout]}
  allowConfigMap: true
YAML
subscribe() {
  kubectl create -f - <<YAML
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: "$2", namespace: "$1"}
spec:
  exportRef: {namespace: payments, name: signing}
  targetName: "$2"
  representation: ConfigMap
  keyMapping: {public: ca}
YAML
}
subscribe checkout bundle
if subscribe refunds denied; then exit 1; fi
kubectl -n checkout wait --for=condition=Synced secretimport/bundle --timeout=60s
test "$(kubectl -n checkout get cm bundle -o go-template='{{len .data}}/{{.data.ca}}')" = 1/v1
kubectl -n payments patch secretexport signing --type=merge -p '{"spec":{"consumers":{"namespaces":[]}}}'
if subscribe checkout second; then exit 1; fi
kubectl -n payments patch secret signing --type=merge -p '{"stringData":{"public":"v2"}}'
kubectl -n checkout wait --for=jsonpath='{.data.ca}'=v2 cm/bundle --timeout=60s
kubectl -n payments get secretexport signing -o yaml
kubectl -n payments delete secretexport signing
kubectl -n checkout wait --for=jsonpath='{.status.reason}'=ExportMissing secretimport/bundle --timeout=60s
kubectl -n checkout describe secretimport bundle
test "$(kubectl -n checkout get cm bundle -o jsonpath='{.data.ca}')" = v2
kubectl -n checkout delete secretimport bundle
kubectl -n checkout wait --for=delete cm/bundle --timeout=60s
```

The export should show checkout with listed=false and a successful post-rotation timestamp. Describe should retain the successful source version and identify the missing export.

## Integration and pilot checks

From the repository root after implementation, run the planned suites with a working Kubernetes build environment and integration etcd.

```bash
make test WHAT='./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy'
make test-integration WHAT=./test/integration/secretsharing
```

| Fixture in integration suite | Expected checks |
|---|---|
| Real API server, namespace editor/viewer, provisioning identity and controlled clock | Enforce exact source/target permissions on create and apply. Viewer can diagnose without reading data. Check fresh and expired bootstrap, unauthorized label mutations, UID replacement, failed mapping, invalid text, concurrent target replacement and retry. |
| Existing dockerconfigjson Secret, stopped former writer, push export and authorized adoption | Compare UID and type before/after rotation, observe Adopted and uninterrupted pulls. Check consent removal, protected/excluded namespaces, namespace creation and ten-minute repair discovery. |
| Two API servers, separate issuers, dedicated controller identities and synthetic TLS peers | Create offline, connect and rotate, observe committed value and acknowledgement within 120 s. Revoke grant and break connectivity. Check last-good data, distinct safe reasons and diagnostic byte limit. Verify untrusted redirects receive no credential. |
| Feature gate and controller selector toggles | Test disabled discovery, explicitly disabled controller, preserved targets through rollback and resumption from stored declarations. |

For pilot acceptance, prepopulate roughly 4,100 namespaces, quiesce the previous writer, record target UIDs, then rotate registry and CA fixtures while watching target writes and workload pulls. Measure p99 ≤60 s locally and every healthy pilot target <120 s, with no identity gaps, workload edits or restarts. Monitor continuous unsynced periods longer than ten minutes (<1% of imports). Record zero consumer change requests for the payments rotation. Track the three documented replicator migrations separately as a beta adoption milestone.

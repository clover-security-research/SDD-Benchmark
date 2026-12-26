# Validate the alpha implementation

Run after implementation from the repository root with the repository Go toolchain, etcd, kubectl and a disposable cluster built from the change. Configure both components per the [contract](contracts/sharing.md), enable service account credentials for controllers and set apiserver `--runtime-config=sharing.k8s.io/v1alpha1=true`. Use synthetic data only.

```sh
make test WHAT='./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/... ./plugin/pkg/admission/secretsharing/...'
make test-integration WHAT=./test/integration/secretsharing
kubectl api-resources --api-group=sharing.k8s.io
for ns in payments checkout refunds unrelated; do kubectl create namespace "$ns"; done
kubectl -n payments create secret generic signing --from-literal=key=v1 --from-literal=extra=omit
kubectl apply -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: signing, namespace: payments}
spec: {secretName: signing, keys: [key], namespaces: [checkout, refunds]}
YAML
request_import() {
  kubectl -n "$1" create -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: signing}
spec:
  exportRef: {namespace: payments, name: signing}
  targetName: local-signing
  keyMapping: {key: current}
YAML
}
request_import checkout
request_import refunds
for ns in checkout refunds; do kubectl -n "$ns" wait --for=condition=Synced secretimport/signing --timeout=60s; done
request_import unrelated # expect NotAConsumer
kubectl -n payments patch secretexport signing --type=merge -p '{"spec":{"namespaces":["checkout"]}}'
kubectl -n payments patch secret signing --type=merge -p '{"stringData":{"key":"v2"}}'
for ns in checkout refunds; do
  kubectl -n "$ns" wait --for=jsonpath='{.data.current}'=djI= secret/local-signing --timeout=60s
  kubectl -n "$ns" get secret local-signing -o go-template='{{len .data}}'
  kubectl -n "$ns" describe secretimport signing
done
kubectl -n payments get secretexport signing -o yaml
kubectl -n payments delete secretexport signing
kubectl -n checkout wait --for=condition=Synced=False secretimport/signing --timeout=60s
kubectl -n checkout delete secretimport signing
kubectl -n checkout wait --for=delete secret/local-signing --timeout=60s
kubectl -n refunds get secret local-signing
```

Wait for both initial imports to report Synced before rotation if measuring v1 to v2. Expect one key, matching source versions, refunds listed=false and ExportMissing after deletion with prior success intact.

## Additional acceptance runs

Use these planned integration test groups with the integration target above. Run each independently with fresh namespaces.

| Group | Setup and assertion |
|---|---|
| Binding | Fake clock immediately before and at 15m, selector expressions, exclusions, explicit overrides, patch/apply spoof attempts, export and namespace recreation. Check [identity rules](data-model.md) and immediate admission after addition. |
| Migration | Stop legacy writer, watch existing registry Secret by UID, enable consenting Push with empty selector and target override. Verify Adopted, unchanged UID/type, no delete, new consent within 10m, no excluded copies. Withdraw consent and rotate. Repeat with Pull and delete import. Inject restart between claim and write, conflicts and unrelated replacements. |
| Projection | Push and pull only a public CA as ConfigMap. Rotate, remove a key, introduce invalid text, collisions and immutable targets. Verify exact replacement, failure isolation and recovery. |
| Peers | Configure two TLS test servers and one approved namespace. Admit both imports offline. Restore service, verify only approved delivery and receipt. Exercise three redirects, fourth-hop rejection, unknown origin, invalid CA, removal, outage and recovery. Assert no credentials reach untrusted listeners and no sentinel payload appears in diagnostics. |
| Operations | Impersonate view, edit and admin. Check verb matrix and denied peer access. Diagnose healthy, missing, refused and offline states as view without Secret reads. Inspect metrics and audit identity. Disable push then sharing and verify preserved copies. |

For SC-01–04 repeat with four teams and then 4,100 namespaces receiving registry and CA rotations. Timestamp successful source saves and destination watch observations with one clock. Compare projected data in memory. Report local p99, remote maximum and pilot maximum against [plan thresholds](plan.md). Require zero missing intervals, workload changes or required restarts. Sample condition histories daily and require fewer than 1% continuously unsynced over ten minutes. Destroy disposable clusters after validation.

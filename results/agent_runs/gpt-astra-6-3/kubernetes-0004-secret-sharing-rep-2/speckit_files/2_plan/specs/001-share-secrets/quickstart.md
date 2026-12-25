# Validation after implementation

Use a disposable cluster with matching built kubectl, controller service account credentials, operator-protected namespace labels and both gates enabled per [operator surface](contracts/api.md). Use synthetic data only. From repository root with Go and integration etcd available run

```sh
make test WHAT='./pkg/apis/sharing/... ./pkg/registry/sharing/... ./pkg/controller/secretsharing/...'
make test-integration WHAT=./test/integration/secretsharing
```

## Local continuity and cleanup

```sh
for ns in payments checkout refunds third; do kubectl create namespace "$ns"; done
kubectl -n payments create secret generic source --from-literal=cert=v1 --from-literal=id=A --from-literal=private=excluded
kubectl -n payments create secretexport public --source-secret source --keys cert,id --consumers checkout,refunds
for ns in checkout refunds; do
  kubectl -n "$ns" create secretimport copy --export payments/public --target local --map cert=bundle
  kubectl -n "$ns" wait --for=condition=Synced secretimport/copy --timeout=60s
  kubectl -n "$ns" describe secret local
done
kubectl -n third create secretimport denied --export payments/public --target local
```

Expect only bundle and id, then a denied request. Mount local in a test Pod and check the two files. Continue after the expected denial.

```sh
kubectl -n payments patch secretexport public --type=merge -p '{"spec":{"consumers":{"namespaces":["refunds"]}}}'
kubectl -n payments patch secret source --type=merge -p '{"stringData":{"cert":"v2"}}'
for ns in checkout refunds; do
  kubectl -n "$ns" wait --for=jsonpath='{.data.bundle}'=djI= secret/local --timeout=60s
done
kubectl -n payments describe secretexport public
kubectl -n payments delete secretexport public
kubectl -n checkout describe secretimport copy
kubectl -n checkout delete secretimport copy
kubectl -n checkout get secret local
```

Expect Checkout unlisted, eventual ExportMissing with unchanged success history, then NotFound only for the deleted import's copy. Integration cases must cover bootstrap immediately before and at 15 minutes, selector loss, same-name replacements, claim races, immutable targets, withdrawn keys and restart during cleanup.

## Migration and text

```sh
kubectl -n checkout create secret generic fleet --from-literal=old=yes
kubectl -n checkout get secret fleet -o jsonpath='{.metadata.uid}'
kubectl -n checkout label namespace checkout sharing.k8s.io/accept-push=true
kubectl -n payments create secretexport fleet --source-secret source --keys id --mode Push --target fleet --consumers checkout,refunds
kubectl -n checkout describe secret fleet
kubectl -n checkout get secret fleet -o jsonpath='{.metadata.uid}'
kubectl -n payments create secretexport ca --source-secret source --keys cert --consumers refunds
kubectl -n refunds create secretimport ca --export payments/ca --target trust --kind ConfigMap
kubectl -n refunds get configmap trust -o yaml
kubectl -n payments patch secret source --type=merge -p '{"data":{"cert":"/w=="}}'
kubectl -n refunds describe secretimport ca
```

Allow convergence between writes and reads. Expect stable UID, managed label, Adopted event and no Refunds fleet copy. Add Refunds consent and verify creation within ten minutes. Remove consent and rotate id to verify retention. Expect only cert=v2 in trust and InvalidProjection after invalid UTF-8.

## Peer and rollout

Configure two test contexts per [peer protocol](contracts/peer.md). Set PEER to the approved Edge origin. Create payments and the source fixture on Edge and checkout on West.

```sh
kubectl --context=edge apply -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {namespace: payments, name: cdn}
spec:
  sourceSecretName: source
  keys: [id]
  consumers:
    peers:
    - clusterID: west
      namespaces: [checkout]
YAML
kubectl --context=west -n checkout create secretimport cdn --target cdn --export payments/cdn --server-url "$PEER" --cluster-id eu-central
kubectl --context=west -n checkout describe secretimport cdn
```

Start disconnected, reconnect and rotate id. Expect RemoteUnavailable then convergence within 120s. Remove each grant independently and expect NotAConsumer with no data returned. Test redirect limits, certificate errors and diagnostic redaction with TLS fixtures. As a view-only user describe all four states and verify Secret and fetch denial. Check controller identity in audit and counters on metrics. Repeat with controller opted out then gates disabled. Expect no further writes, retained copies and absent discovery when unserved.

For SC-001–006 timestamp source and destination changes across 4,100 namespaces with real registry and CA fixtures. Verify uninterrupted image pulls, unchanged workload specs and four-team signing rotation. Track consecutive failure duration from creation or first failure by import UID for 30 days including outages. Require under 1% exceeding ten minutes. Record four correct support diagnoses, replicator retirement readiness by v1.40 and three published migration guides by v1.41 separately from automated results.

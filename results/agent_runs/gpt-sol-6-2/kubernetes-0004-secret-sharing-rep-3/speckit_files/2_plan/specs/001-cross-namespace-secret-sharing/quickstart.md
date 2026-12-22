# Validation Guide: Cross-Namespace Secret Sharing

Run these scenarios after implementation from the repository root. Build the control-plane binaries and kubectl with `make WHAT="cmd/kube-apiserver cmd/kube-controller-manager cmd/kubectl"`. Start a disposable cluster with etcd, enable `CrossNamespaceSecretSharing=true` on the API server and controller manager, and set the API server runtime config from the [interface contract](contracts/interfaces.md). Use the resulting kubectl with the disposable cluster's kubeconfig and cluster administrator credentials. Use only fixture data.

## Local authorization, projection and lifecycle

```sh
kubectl create namespace payments
kubectl create namespace checkout
kubectl create namespace refunds
kubectl create namespace unrelated
kubectl label namespace refunds sharing-team=refunds
kubectl -n payments create secret generic signing --from-literal=key=fixture-one --from-literal=private=unused
kubectl apply -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: signing
  namespace: payments
spec:
  sourceSecretName: signing
  keys: [key]
  consumerNamespaces: [checkout]
  consumerNamespaceSelector:
    matchLabels:
      sharing-team: refunds
YAML
kubectl -n checkout create secretimport signing --export-namespace payments --export-name signing --target-name signing-local
kubectl apply -f - <<'YAML'
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: signing
  namespace: refunds
spec:
  exportRef:
    namespace: payments
    name: signing
  targetName: signing-local
  targetKind: ConfigMap
  keyRenames:
    key: bundle
YAML
kubectl -n checkout wait --for=condition=Synced secretimport/signing --timeout=60s
kubectl -n refunds wait --for=condition=Synced secretimport/signing --timeout=60s
kubectl -n refunds get configmap signing-local -o jsonpath='{.data.bundle}'
kubectl -n unrelated create secretimport signing --export-namespace payments --export-name signing --target-name signing-local
```

Expect `fixture-one` and a Forbidden error on the final command. Rotate and revoke the checkout list grant.

```sh
kubectl -n payments patch secretexport signing --type=merge -p '{"spec":{"consumerNamespaces":[]}}'
kubectl -n payments patch secret signing --type=merge -p '{"stringData":{"key":"fixture-two"}}'
kubectl -n refunds get configmap signing-local -w
```

Expect `fixture-two` under `bundle` within the rotation objective. The checkout copy also rotates and its export consumer row becomes unlisted. A fresh checkout import fails. Patch `data.key` on the source to `/w==`, then verify refunds reports InvalidProjection and retains `fixture-two`. Delete the export and wait for ExportMissing. Recreate the export under the original name and verify old imports remain bound to the original UID. Delete the checkout import and verify its managed Secret is eventually removed.

## Integration and scale validation

After implementation, run `make test WHAT="./pkg/apis/sharing/... ./pkg/controller/sharing/..."` and `make test-integration WHAT=./test/integration/sharing`. The integration suite should configure real API servers, share fixture credentials only, and cover these scenarios.

| Scenario | Expected result |
|---|---|
| Local create, server-side apply, dry-run, bootstrap and copy failure | Matching grants work immediately. Unauthorized bootstrap metadata, expired bootstrap grants and binding mutations fail. A failed write retains the previous UID and data. |
| Push and migration | Seed a prior replica and authorize adoption for its UID. Verify UID preservation, rotation, excluded and opted-out namespaces, and a new consenting namespace delivered within ten minutes. Suspend consent, verify retention, then restore consent and verify convergence. Race two bindings for one target and verify a single owner. Replace a copy before delayed cleanup and verify the replacement survives. |
| Two connected control planes | Configure bilateral trust and one permitted namespace. Rotate and confirm local copies and acknowledged remote usage. Remove authorization or interrupt peer connectivity and confirm retention. Exercise unknown credentials, wrong audience, invalid certificates, redirect bounds and hostile error bodies. Peer operations never disclose values to a denied requester. |
| RBAC, diagnostics and gate | Use a subject bound only to namespace view to describe both objects and observe status. Verify Secret get and peer fetch fail for that subject. Inspect controller audit attribution and safe metrics/events. Restart with the gate off, rotate a source and confirm the existing copy remains usable without refreshing. |
| Rotation load | Run the sharing benchmark under `test/integration/benchmark` at approximately 4,100 namespaces. Measure elapsed time from source commit to each eligible destination write. Check local p99 ≤60s, peer p99 ≤120s at default refresh, pilot rotation under two minutes, and out-of-sync duration tracking. Record the replicator handoff separately with workload continuity and unchanged workload specs. |

Beta migration documentation and pilot retirement milestones require external project and fleet follow-through.

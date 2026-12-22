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

## Peer fixture configuration

Supply a separate `--secret-sharing-config` file to each control-plane component. Set the same cluster ID and namespace exclusions on the API server and controller manager for each cluster. The receiving API server accepts remote import references to IDs in `outboundPeerIDs`. The exporting API server verifies tokens issued for its own `sharing.k8s.io:<clusterID>` audience using the configured peer issuer, subject and public keys.

An exporting API server configuration for a fixture peer looks like this.

```yaml
clusterID: owner
receiptKeyFile: /etc/kubernetes/sharing/receipt-key
inboundPeers:
- clusterID: consumer
  issuer: https://consumer.example
  subject: system:serviceaccount:kube-system:cross-namespace-secret-sharing-controller
  publicKeyFile: /etc/kubernetes/sharing/consumer-public-keys.pem
```

Use the same receipt key on every API server replica of the exporting cluster. The key file must contain at least 32 bytes. The peer verifier accepts credentials with a lifetime of at most 15 minutes.

Set `clusterID: consumer` and `outboundPeerIDs: [owner]` in the consuming API server configuration. Its controller manager uses the following settings.

```yaml
clusterID: consumer
remoteRefresh: 1m
peers:
- clusterID: owner
  origin: https://owner.example
  caFile: /etc/kubernetes/sharing/owner-serving-ca.pem
  credentialFile: /etc/kubernetes/sharing/owner-audience-token
```

Replace the credential file atomically before its token expires. Use a token issued for `sharing.k8s.io:owner`. Omit `caFile` to use system roots. Supply `redirectEndpoints` only for approved redirects, each with an exact HTTPS origin and path.

## Scoped grant authorization

Grant namespace provisioning authority with an `update` rule on `namespacegrants` in the `sharing.k8s.io` API group. Set the authorized namespace names in `resourceNames`. Grant adoption authority through a namespaced Role and RoleBinding using `update` on `secrets/adoptiongrants` or `configmaps/adoptiongrants` in the same API group. Set `resourceNames` to the intended destination names.

## Implementation verification

- Built kube-apiserver, kube-controller-manager, and kubectl from the working tree with version stamp `v1.39.0-alpha.0`.
- Passed the sharing API, projection, peer transport, receipt, RBAC, and kubectl tests. The real API server and etcd suite passed scoped grants, apply-create, dry-run, pull and push, ConfigMap quota and invalid-text retention, viewer diagnostics, controller audit attribution, two-plane peer rotation and revocation, outage retention, and replacement-safe cleanup.
- Ran a disposable API server, controller manager, and etcd with the built kubectl. Confirmed name and selector grants, rotation after a pull grant was revoked, safe describe output, rejection of invalid ConfigMap data, export UID pinning, cleanup, and retention of the last good ConfigMap after a gate-off restart. The migration fixture preserved the adopted Secret UID and the Pod UID and volume reference.
- Ran `make update` through API, client, feature, compatibility, and docs generation. Completed the OpenAPI snapshot, formatting, and lint configuration generators after supplying a temporary `netstat` executable for the repository's port check.

The rotation benchmark used 4,100 consumer namespaces per run. The remote fixture used separate etcd processes and the default 60-second poll interval. The remote export status sample includes all 4,100 acknowledged consumers.

| Delivery | p99 | Last copy | Serialized export status | Imports out of sync for over ten minutes |
|---|---:|---:|---:|---:|
| Local | 16.10 s | 17.49 s | 471,521 bytes | 0 |
| Remote | 58.98 s | 59.90 s | 623,221 bytes | 0 |

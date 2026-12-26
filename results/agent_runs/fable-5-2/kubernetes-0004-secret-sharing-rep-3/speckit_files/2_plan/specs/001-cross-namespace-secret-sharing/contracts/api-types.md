# Contract: `sharing.k8s.io/v1alpha1` resources

Served only when the `CrossNamespaceSecretSharing` feature gate is on and `--runtime-config=sharing.k8s.io/v1alpha1=true`.

| Resource | Scope | Verbs | Subresources |
|----------|-------|-------|--------------|
| `secretexports` | Namespaced | get, list, watch, create, update, patch, delete, deletecollection | `status` (get, update, patch), `fetch` (create) |
| `secretimports` | Namespaced | same | `status` (get, update, patch) |
| `secretsharingpeers` | Cluster | same | — |

Rules, limits and condition reasons: [../data-model.md](../data-model.md).

## SecretExport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: payments-signing-key
  namespace: payments
spec:
  secretName: payments-signing-key      # required, immutable, same namespace
  keys: [signing.key, signing.pub]      # optional; default all keys
  consumers:
    namespaces: [checkout, refunds]     # optional
    namespaceSelector:                  # optional; {} = all non-excluded namespaces
      matchLabels: {team-tier: payments}
  remoteConsumers:                      # optional
  - cluster: eu-central
    namespaces: [edge]
  distribution: Pull                    # Pull (default) | Push
  push:                                 # only with distribution: Push
    targetName: payments-signing-key    # default: spec.secretName
    representation: Secret              # Secret (default) | ConfigMap
    adoptExisting: false
  allowedRepresentations: [Secret]      # Secret always implied; add ConfigMap to allow it
status:
  observedGeneration: 3
  conditions:
  - type: Ready
    status: "True"
    reason: Ready
  consumerCount: 2
  truncated: false
  consumers:
  - namespace: checkout
    lastSyncTime: "2026-12-26T10:00:00Z"
    listed: true
  - namespace: refunds
    lastSyncTime: "2026-12-20T08:12:44Z"
    listed: false
  - cluster: eu-central
    namespace: edge
    lastSyncTime: "2026-12-26T09:59:30Z"
    listed: true
```

## SecretImport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: payments-signing-key
  namespace: checkout
spec:
  exportRef:                            # required, immutable
    namespace: payments
    name: payments-signing-key
  sourceCluster: ""                     # optional, immutable; SecretSharingPeer name
  targetName: payments-signing-key      # required, immutable
  representation: Secret                # Secret (default) | ConfigMap; immutable
  keyMapping:                           # optional, rename only
  - from: signing.key
    to: key.pem
  adoptExisting: false
status:
  boundExportUID: 7d0c0f0e-...          # system-set; never accepted from users
  observedGeneration: 1
  lastSyncTime: "2026-12-26T10:00:00Z"
  sourceVersion: "184467"
  conditions:
  - type: Synced
    status: "True"
    reason: Synced
    message: Copy matches source version 184467.
```

## SecretSharingPeer

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretSharingPeer
metadata:
  name: eu-central                      # the cluster ID
spec:
  endpoints:
  - https://api.eu-central.example.com:6443
  caBundle: <PEM, base64>
  audience: sharing.k8s.io/us-east-to-eu-central
  identity:
    username: "peer-eu-central:system:serviceaccount:kube-system:secret-sharing-controller"
```

## Refusal messages (create/update)

HTTP 403 for missing permissions, 422 for everything else. Messages name the object and the reason; they never contain data.

| Case | Message shape |
|------|---------------|
| Namespace not listed | `namespace "marketing" is not a consumer of SecretExport "payments/payments-signing-key"` |
| Export absent | `SecretExport "payments/x" does not exist` |
| Export is push | `SecretExport "platform/registry" uses Push distribution and cannot be imported` |
| Representation | `SecretExport "obs/ca" does not allow ConfigMap representation` |
| Cannot read source | `user "alice" cannot get secret "payments-signing-key" in namespace "payments"` |
| Cannot write target | `user "bob" cannot create/update secrets in namespace "checkout"` |
| No push permission | `Push distribution requires the "push" verb on secretexports.sharing.k8s.io in namespace "platform"` |
| Unknown peer | `sourceCluster "ap-south" is not a registered SecretSharingPeer` |
| User-set binding | status is ignored on create; nothing to refuse |

## Component flags

| Component | Flag | Default |
|-----------|------|---------|
| kube-apiserver | `--secret-sharing-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` |
| kube-controller-manager | `--secret-sharing-excluded-namespaces` | same |
| kube-controller-manager | `--concurrent-secret-sharing-syncs` | `10` |
| kube-controller-manager | `--secret-sharing-remote-sync-period` | `60s` (min `10s`) |

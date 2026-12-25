# Contract: API Objects (`sharing.k8s.io/v1alpha1`)

Field-level rules are in [../data-model.md](../data-model.md). These are the canonical shapes.

## Endpoints

| Resource | Scope | Verbs | Subresources |
|---|---|---|---|
| `secretexports` | namespaced | standard | `status` (get, update, patch), `peerdata` (get) |
| `secretimports` | namespaced | standard | `status` |
| `secretsharingpeers` | cluster | standard | none |
| `secretsharingconfigurations` | cluster | standard; only the name `cluster` validates | none |

Served only with the `CrossNamespaceSecretSharing` gate on and `--runtime-config=sharing.k8s.io/v1alpha1=true`.

## Pull export

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: payments-signing-key, namespace: payments}
spec:
  secretName: payments-signing-key
  keys: [tls.crt, tls.key]              # optional
  consumers:
    namespaces: [checkout, refunds]
  remoteConsumers:
  - clusterID: cluster-b
    namespaces: [n1]
  allowConfigMap: false
status:
  conditions:
  - {type: Ready, status: "True", reason: SourceAvailable}
  sourceVersion: "184467"
  consumers:
  - {namespace: checkout, mode: Import, listed: true,  lastSyncTime: "2026-12-25T10:02:11Z"}
  - {namespace: refunds,  mode: Import, listed: false, lastSyncTime: "2026-12-24T18:40:03Z"}
```

## Push export (requires the `push` verb)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: registry-pull, namespace: platform}
spec:
  secretName: registry-pull
  consumers:
    namespaceSelector: {}               # every non-excluded namespace
  distribution: Push
  push:
    targetName: registry-pull
    representation: Secret
```

Delivered only to namespaces labelled `sharing.k8s.io/accept-push: "true"`.

## Local import

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: payments-signing-key, namespace: checkout}
spec:
  exportRef: {namespace: payments, name: payments-signing-key}
  targetName: payments-signing-key
  representation: Secret
  keyMapping:
  - {from: tls.crt, to: cert.pem}
  - {from: tls.key, to: key.pem}
status:
  conditions:
  - {type: Synced, status: "True", reason: Synced, lastTransitionTime: "2026-12-25T10:02:11Z"}
  boundExportUID: 5d0c…
  lastSyncTime: "2026-12-25T10:02:11Z"
  sourceVersion: "184467"
  target: {kind: Secret, name: payments-signing-key, uid: 9a1e…, adopted: false}
```

## Remote import

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: cdn-credential, namespace: n1}
spec:
  exportRef: {namespace: edge, name: cdn-credential}
  source: {clusterID: cluster-a}        # an ID only; endpoints and CA come from SecretSharingPeer/cluster-a
```

## Operator objects

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretSharingConfiguration
metadata: {name: cluster}
spec:
  excludedNamespaces: [kube-system, kube-public, kube-node-lease, istio-system]
```

`SecretSharingPeer`: see [peer-data-endpoint.md](./peer-data-endpoint.md).

## Takeover approval on an existing object

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: registry-pull
  namespace: team-a
  annotations:
    sharing.k8s.io/adopt-by: SecretExport/platform/registry-pull   # or SecretImport/<name>
```

## Behavioural guarantees

| Guarantee | Requirement |
|---|---|
| `spec.exportRef` and `spec.source` on an import never change after creation | FR-012 |
| `status` supplied on create or through the main resource is discarded | FR-012 |
| An export can only name a Secret in its own namespace | FR-001 |
| A copy is updated or deleted only if its UID is recorded in the reconciling object's status | FR-022 |
| A refused import create leaves no object behind | US1 scenario 2 |

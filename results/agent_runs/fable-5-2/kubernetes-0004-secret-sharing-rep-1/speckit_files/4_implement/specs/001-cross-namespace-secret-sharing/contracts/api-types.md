# Contract: `sharing.k8s.io/v1alpha1` resources

Served only when feature gate `CrossNamespaceSecretSharing` is on and
`--runtime-config=sharing.k8s.io/v1alpha1=true`. Field rules are in
[../data-model.md](../data-model.md).

| Resource | Scope | Verbs | Subresources |
|----------|-------|-------|--------------|
| `secretexports` | Namespaced | get, list, watch, create, update, patch, delete, deletecollection | `status`, `peerfetch` (create only) |
| `secretimports` | Namespaced | get, list, watch, create, update, patch, delete, deletecollection | `status` |
| `clusterpeers` | Cluster | get, list, watch, create, update, patch, delete, deletecollection | `status` |

## SecretExport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: signing-key
  namespace: payments
spec:
  secretName: signing-key
  keys: [tls.crt, tls.key]            # optional; omitted = all keys
  consumers:
    namespaces: [checkout, refunds]
    namespaceSelector:                # optional; {} = all non-excluded namespaces
      matchLabels: {team: payments}
    clusters:
    - clusterID: eu-west-2
      namespaces: [edge]
  distribution: Pull                  # Pull (default) | Push
  allowedRepresentations: [Secret]    # default; add ConfigMap to allow it
status:
  observedGeneration: 3
  sourceVersion: "81234"
  conditions:
  - type: Ready
    status: "True"
    reason: Ready
  consumers:
  - namespace: checkout
    lastSyncTime: "2026-12-24T10:00:05Z"
    listed: true
  - namespace: legacy
    lastSyncTime: "2026-12-20T08:11:40Z"
    listed: false
```

Push variant:

```yaml
spec:
  secretName: registry-pull
  consumers:
    namespaceSelector: {}
  distribution: Push
  push:
    targetName: registry-pull         # default: secretName
    representation: Secret
    adoptExisting: true               # default false
```

### Create and update responses

| Condition | Response |
|-----------|----------|
| Requester may not `get` Secret `spec.secretName` | `403`: `cannot export secret "<ns>/<name>": requester is not allowed to get it` |
| `distribution: Push` (or change to push settings/consumers of a Push export) without verb `push` | `403`: `push distribution requires the "push" verb on secretexports.sharing.k8s.io in namespace "<ns>"` |
| Source is a service-account token Secret or a managed copy | `422` on `spec.secretName`: `secret is a <service account token \| copy managed by secret sharing> and cannot be exported` |
| `spec.push` set while `distribution: Pull`; `push.representation` not allowed; `secretName` changed | `422` with field path |
| Source Secret does not exist | Accepted; `Ready=False`, reason `SourceMissing` |

## SecretImport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: payments-signing-key
  namespace: checkout
spec:
  exportRef:
    namespace: payments
    name: signing-key
    # clusterID: us-east-1            # remote import; names a ClusterPeer
    # uid: set by the API server; client values are discarded
  targetName: signing-key             # default: metadata.name
  representation: Secret              # Secret (default) | ConfigMap
  keyMapping:
  - from: tls.crt
    to: cert.pem
  adoptExisting: false
status:
  observedGeneration: 1
  lastSyncTime: "2026-12-24T10:00:05Z"
  sourceVersion: "81234"
  conditions:
  - type: Synced
    status: "True"
    reason: Synced
    message: target Secret "signing-key" is up to date
```

### Create and update responses

| Condition | Response |
|-----------|----------|
| Local import; namespace is not a consumer, or export does not exist | `403`: `no SecretExport "<ns>/<name>" is shared with namespace "<importing ns>"; ask its owner to add this namespace to spec.consumers` (identical text in both cases) |
| `representation: ConfigMap` not allowed by a local export the namespace is entitled to | `403`: `SecretExport "<ns>/<name>" does not allow the ConfigMap representation` |
| `exportRef.clusterID` names no `ClusterPeer` | `403`: `cluster ID "<id>" is not a connected peer` |
| `adoptExisting: true` and requester may not `update` the target | `403`: `adoptExisting requires permission to update <secrets\|configmaps> "<targetName>" in namespace "<ns>"` |
| Mapping collision, or mapping for a key a local export does not share | `422` with field path |
| Change to `exportRef`, `targetName` or `representation` | `422`: `field is immutable` |

`exportRef.uid` in the stored object always equals the UID of the export checked at creation.

## ClusterPeer

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: ClusterPeer
metadata:
  name: us-east-1                     # the cluster ID
spec:
  endpoints:
  - https://api.us-east-1.example.internal:6443
  caBundle: <base64 PEM>
  audience: sharing.k8s.io/peer/us-east-1
  identity:
    username: "peer:us-east-1:system:serviceaccount:kube-system:secret-sharing-controller"
status:
  conditions:
  - type: Accepted
    status: "True"
    reason: Accepted
```

Not granted by any bootstrap role.

## Labels and annotations

| Key | On | Set by | Meaning |
|-----|----|--------|---------|
| `sharing.k8s.io/accept-push` (label, value `"true"`) | Namespace | Namespace owner / platform template | Namespace accepts pushed copies |
| `sharing.k8s.io/managed-by` (label) | Secret, ConfigMap | Controller | Object is a materialized copy |
| `sharing.k8s.io/owner-kind`, `owner-namespace`, `owner-name`, `owner-uid` (annotations) | Secret, ConfigMap | Controller | Which import or push export manages the copy |
| `sharing.k8s.io/origin` (annotation) | Secret, ConfigMap | Controller | `Created` or `Adopted` |
| `sharing.k8s.io/source-version` (annotation) | Secret, ConfigMap | Controller | Source resourceVersion applied |
| `sharing.k8s.io/import-cleanup` (finalizer) | SecretImport | Controller | Copy cleanup on import deletion |

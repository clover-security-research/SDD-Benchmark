# Contract: `sharing.k8s.io/v1alpha1` API

Wire contract for the new API group. Semantics and validation are in [../data-model.md](../data-model.md). Go types follow the shape below in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` with `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, protobuf tags, and list-type markers.

## Resources

| Kind | Resource | Scope | Subresources | Short name |
|---|---|---|---|---|
| `SecretExport` | `secretexports` | Namespaced | `status`, `fetch` (create only) | `sexp` |
| `SecretImport` | `secretimports` | Namespaced | `status` | `simp` |
| `PeerCluster` | `peerclusters` | Cluster | `status` | — |

Served only when feature gate `CrossNamespaceSecretSharing` is enabled **and** `--runtime-config=sharing.k8s.io/v1alpha1=true`.

## Examples

### SecretExport (pull)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: payments-signing-key
  namespace: payments
spec:
  secretName: payments-signing-key
  keys: ["tls.crt", "tls.key"]           # optional; default all keys
  consumers:
    namespaces: ["checkout", "refunds"]
    # namespaceSelector: {matchLabels: {team: payments-consumers}}
  remoteConsumers:                        # optional
  - cluster: us-east
    namespaces: ["checkout"]
  distribution: Pull                      # default
  allowConfigMapRepresentation: false     # default
status:
  observedGeneration: 1
  consumers:
  - namespace: checkout
    mode: Import
    listed: true
    lastSyncTime: "2026-12-12T10:00:00Z"
  - cluster: us-east
    namespace: checkout
    mode: Import
    listed: true
    lastSyncTime: "2026-12-12T10:00:30Z"
  conditions:
  - type: Ready
    status: "True"
    reason: SourcePresent
```

### SecretExport (push)

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: regcred, namespace: platform}
spec:
  secretName: regcred
  consumers:
    namespaceSelector: {}                 # all namespaces except the excluded set
  distribution: Push                      # requires verb "push" on secretexports
  pushTarget:
    name: regcred                         # default: spec.secretName
    representation: Secret                # default
status:
  consumers:
  - namespace: team-a
    mode: Push
    listed: true
    lastSyncTime: "2026-12-12T10:00:00Z"
  - namespace: team-b
    mode: Push
    listed: true
    conflict: TargetConflict
```

### SecretImport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: payments-signing-key, namespace: checkout}
spec:
  export:
    namespace: payments
    name: payments-signing-key
    # cluster: eu-central                 # remote import; must name a PeerCluster
  targetName: payments-signing-key
  representation: Secret                  # or ConfigMap
  keyMapping:
  - {from: tls.key, to: signing.key}
  adoptExisting: false
status:
  observedGeneration: 1
  boundExport: {namespace: payments, name: payments-signing-key, uid: 3f0c…}
  lastSyncTime: "2026-12-12T10:00:00Z"
  sourceResourceVersion: "918273"
  conditions:
  - type: Synced
    status: "True"
    reason: Synced
    message: ""
```

### PeerCluster

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: PeerCluster
metadata: {name: eu-central}
spec:
  server: https://eu-central.api.example.internal:6443
  caBundle: <base64 PEM>
```

## API-server behaviour

| Operation | Behaviour |
|---|---|
| create/update `secretexports` | `403 Forbidden` unless user may `get secrets/<secretName>` in the namespace: `user "<u>" cannot share Secret "<ns>/<name>": requires "get" on secrets "<name>" in namespace "<ns>"`. |
| create/update `secretexports` with `distribution: Push` (set or kept) | `403 Forbidden` unless user may `push` `secretexports.sharing.k8s.io` in the namespace: message names verb, resource and the `system:sharing:pusher` ClusterRole. |
| create/update `secretexports` whose source is a service-account token | `422 Invalid` on `spec.secretName`: `Secrets of type kubernetes.io/service-account-token cannot be exported`. |
| create `secretimports` (local), export missing | `201 Created` + `Warning` header: `SecretExport "<ns>/<name>" does not exist yet; import will stay pending (ExportMissing) until it is created`. |
| create `secretimports` (local), not a consumer | `201 Created` + `Warning`: `namespace "<ns>" is not a listed consumer of SecretExport "<ens>/<name>"; ask its owners to add it. Import will stay pending (NotAConsumer)`. |
| create `secretimports` (remote), unregistered peer | `422 Invalid` on `spec.export.cluster`: `peer cluster "<id>" is not registered; a cluster administrator must create PeerCluster "<id>"`. |
| update `secretimports` changing `export`, `targetName`, `representation` | `422 Invalid` (immutable). |
| update `secretimports/status` changing a set `boundExport` | `422 Invalid` (immutable once set). |
| create `secretexports/fetch` | See [peer-fetch.md](./peer-fetch.md). |

## Table columns (server-side printing)

| Kind | Columns |
|---|---|
| SecretExport | Name, Secret, Distribution, Consumers (count listed), Age |
| SecretImport | Name, Export (`[cluster/]ns/name`), Target, Synced, Reason, Last Sync, Age |
| PeerCluster | Name, Server, Age |

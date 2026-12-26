# Contract: `sharing.k8s.io/v1alpha1`

Served only with the `CrossNamespaceSecretSharing` gate and `--runtime-config=sharing.k8s.io/v1alpha1=true`.

## SecretExport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {name: signing-key, namespace: payments}
spec:
  secretName: payments-signing-key
  keys: [tls.crt, tls.key]            # omit for all keys
  consumers:
    namespaces: [checkout, refunds]
    namespaceSelector:                # permitted label keys only
      matchLabels: {platform.example.com/tier: trusted}
    remote:
    - clusterID: us-east
      namespaces: [checkout]
  distribution: Pull                  # Pull | Push
  configMapPolicy: Deny               # Deny | Allow
status:
  observedGeneration: 3
  conditions: [{type: Ready, status: "True", reason: Ready}]
  consumers:
  - {namespace: checkout, lastSyncTime: "2027-01-10T09:00:00Z", listed: true}
  remoteConsumers:
  - {clusterID: us-east, namespace: checkout, lastSyncTime: "2027-01-10T09:00:30Z",
     lastRequestTime: "2027-01-10T09:00:30Z", listed: true}
```

Push form: `distribution: Push`, `push: {targetName, targetKind, adoptionPolicy}`.

## SecretImport

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {name: signing-key, namespace: checkout}
spec:
  source: {clusterID: "", namespace: payments, name: signing-key}
  target: {name: payments-signing-key, kind: Secret, adoptionPolicy: Never}
  keyMappings: [{from: tls.crt, to: cert.pem}]
status:
  exportUID: 6f1c...
  conditions: [{type: Synced, status: "True", reason: Synced}]
  lastSyncTime: "2027-01-10T09:00:00Z"
  sourceVersion: "184467"
  target: {uid: 0b7e..., adopted: false}
```

## Rejections

| Case | Response |
|---|---|
| Export missing or namespace not listed | `403`: `namespace "marketing" may not import SecretExport "payments/signing-key": it does not exist or does not list this namespace; ask the owners of namespace "payments"` |
| No read access to source | `403` naming `get secrets/<name>` |
| No push permission | `403` naming verb `push` on `secretexports.sharing.k8s.io` at cluster scope |
| No write access to target | `403` naming the missing verb and resource |
| Selector uses an unpermitted key | `422` on the field, listing permitted keys |
| Source is a received copy or token Secret | `422` on `spec.secretName` |
| Unregistered `clusterID` | `422` on `spec.source.clusterID`; nothing is contacted |
| Immutable field changed | `422` on the field |

The first case must be byte-identical, given the same request, whether the export is missing or merely unlisted.

## `POST /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/shareddata`

Authorization: verb `create` on `secretexports/shareddata`, **and** the caller must be a peer:
username `sharing-peer:<clusterID>` and UID `system:serviceaccount:kube-system:secret-sharing-controller`.

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SharedDataRequest
spec:
  consumerNamespace: checkout
  targetKind: Secret
  exportUID: 6f1c...                  # empty on first fetch
status:                               # response only; request status is ignored
  result: Available
  exportUID: 6f1c...
  sourceVersion: "184467"
  type: kubernetes.io/tls
  data: {tls.crt: <base64>, tls.key: <base64>}
```

| Outcome | HTTP | Body |
|---|---|---|
| Authorized, data ready | 201 | `result: Available` |
| Authorized, source problem | 201 | `result: SourceSecretMissing`, `SourceKeyMissing` or `SourceNotExportable`; no data |
| Authorized, ConfigMap refused | 201 | `result: ConfigMapNotPermitted`; no data |
| Export missing, unlisted, or UID differs | 404 | Identical in all three cases |
| Caller is not a peer | 403 | Decided before any lookup; applies to cluster-admin too |

Server rules:

- The calling cluster comes only from the username. The body has no cluster field.
- Read order is export, Secret, export (research R5).
- Only shared keys are returned, before renaming. Renaming happens in the importing cluster.
- Audit annotations: `sharing.k8s.io/peer-cluster` and `sharing.k8s.io/consumer-namespace`.

Client rules:

- Unknown `result` values, or a UID other than the bound one, are treated as failures and nothing is written.
- `result` source problems map to the import reason of the same name.

## Default roles (only when the gate is on)

| Role | Rules |
|---|---|
| `view` | read `secretexports`, `secretimports`, and their `/status` |
| `edit` | write `secretexports`, `secretimports`; no status, no `push`, no `shareddata` |
| `system:sharing-peer` | `create` on `secretexports/shareddata`. No default binding, not aggregated |
| `system:controller:secret-sharing-controller` | `get,list,watch,create,update` `secrets`, `configmaps`; `get,list,watch` `namespaces`, `secretexports`, `secretimports`; `update,patch` both `/status`; `update` `secretimports/finalizers` (for the ownerReference); events. No `delete` |

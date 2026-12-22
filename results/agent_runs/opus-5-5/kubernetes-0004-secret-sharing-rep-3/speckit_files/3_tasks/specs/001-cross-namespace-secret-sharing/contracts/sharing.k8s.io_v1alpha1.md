# Contract: `sharing.k8s.io/v1alpha1` REST API

Served by kube-apiserver only when `--feature-gates=CrossNamespaceSecretSharing=true` **and** `--runtime-config=sharing.k8s.io/v1alpha1=true`. Field tables and validation limits: [../data-model.md](../data-model.md).

## Resources

| Resource | Scope | Kind | Verbs | Subresources |
|---|---|---|---|---|
| `secretexports` | Namespaced | `SecretExport` | get, list, watch, create, update, patch, delete, deletecollection; custom `broadcast` (authz only) | `status` (get, update, patch), `fetch` (create) |
| `secretimports` | Namespaced | `SecretImport` | get, list, watch, create, update, patch, delete, deletecollection | `status` (get, update, patch) |
| `sharingpeers` | Cluster | `SharingPeer` | get, list, watch, create, update, patch, delete, deletecollection | — |

Short names: `sexp`, `simp`. Categories: none (kept out of `all`).

## Server-side behaviour on write

### SecretExport create / spec update

1. Defaulting: `distribution=Pull`; if Push: `push.targetName=secretName`, `push.representation=Secret`.
2. Validation (422 `Invalid`) per data-model.
3. Authorization (403 `Forbidden`), evaluated against the requesting user:
   - `get` `secrets` `<secretName>` in `<ns>`. Message: `user "<u>" cannot share secret "<ns>/<name>": requires get on secrets/<name> in namespace "<ns>"`.
   - If `consumers.namespaceSelector != nil` or `distribution == Push`: `broadcast` `secretexports.sharing.k8s.io` in `<ns>`. Message: `selector-based consumers and Push distribution require the "broadcast" verb on secretexports.sharing.k8s.io in namespace "<ns>"; namespace edit/admin roles do not include it`.
4. If the source Secret exists and its type is not shareable → 422 listing shareable types.
5. Warnings (HTTP `Warning` header, no failure): Push explicitly listing a default-excluded namespace; remote consumer `clusterID` with no `SharingPeer`.
6. Status updates through the main resource are ignored (`PrepareForUpdate` copies old status).

### SecretImport create

1. Defaulting: `targetName=export.name`, `representation=Secret`.
2. `status` cleared (including `boundExportUID`).
3. Authorization (403): `create` and `update` on `secrets` (or `configmaps`) in `<ns>`. Message: `creating a SecretImport with representation <R> requires create and update on <resource> in namespace "<ns>"`.
4. If `clusterID != ""` and `SharingPeer/<clusterID>` does not exist → 422 `spec.clusterID: Not found: peer cluster "<id>" is not registered; ask a cluster administrator to create SharingPeer "<id>"`.
5. If `clusterID == ""` and the export exists but does not currently authorize `<ns>` → accepted, with warning `namespace "<ns>" is not a consumer of SecretExport "<ens>/<ename>"; no data will be written until namespace "<ens>" adds it`.
6. If `clusterID == ""` and the export does not exist → accepted, with warning `SecretExport "<ens>/<ename>" does not exist yet; the import will bind when it is created`.

### SecretImport update

- `spec.export`, `spec.clusterID`, `spec.targetName`, `spec.representation` immutable (422 `field is immutable; delete and recreate the SecretImport`).
- Status subresource: `boundExportUID` may go from `""` to a value, never change afterwards (422).

## Subresource `secretexports/fetch` (peer data endpoint)

`POST /apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}/secretexports/{name}/fetch`

Request:
```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
spec:
  consumerNamespace: cdn
  representation: Secret
```

Response 201:
```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExportFetch
spec: {consumerNamespace: cdn, representation: Secret}
status:
  exportUID: 6f1c...
  sourceResourceVersion: "184467"
  type: Opaque
  data: {token: <base64>}
```

Server checks, in order (all failures are `metav1.Status` with fixed messages; no source data or internal detail):

| Check | Failure |
|---|---|
| RBAC `create secretexports/fetch` (only via `system:sharing:peer`) | 403 |
| Feature gate on | 404 |
| Username has prefix `sharing.k8s.io:peer:` and group `sharing.k8s.io:peers` | 403 `caller is not a sharing peer controller` |
| `SharingPeer/<derived clusterID>` exists | 403 `peer cluster not registered` |
| Export exists | 404 |
| `remoteConsumers[clusterID].namespaces` contains `consumerNamespace` | 403 `namespace "<ns>" in cluster "<id>" is not a consumer` |
| `representation=ConfigMap` requires `allowConfigMapDelivery` | 403 `ConfigMap delivery not allowed by owner` |
| Source Secret exists, is shareable, has all `spec.keys` | 404 `source missing` / 409 `source key missing` / 422 `source type not shareable` |

Side effect: upserts `status.consumers[{clusterID, namespace, type: Import, name: ""}]` with `listed`, `lastSyncTime`, `sourceResourceVersion` (throttled, research R9). Remote import names are not known to the exporter; `name` is empty for remote entries.

## Example objects

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {namespace: payments, name: signing-key}
spec:
  secretName: payments-signing-key
  keys: [tls.crt, tls.key]
  consumers:
    namespaces: [checkout, refunds]
  remoteConsumers:
  - clusterID: us-east
    namespaces: [cdn]
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata: {namespace: platform-shared, name: registry}
spec:
  secretName: registry-pull
  distribution: Push
  push: {targetName: regcred, representation: Secret}
  consumers:
    namespaceSelector: {}
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata: {namespace: checkout, name: payments-signing-key}
spec:
  export: {namespace: payments, name: signing-key}
  targetName: payments-signing-key
  keyMappings:
  - {from: tls.key, to: private.pem}
status:
  boundExportUID: 1b2c...
  target: {uid: 9a8b...}
  lastSyncTime: "2026-12-12T10:00:00Z"
  sourceResourceVersion: "184467"
  conditions:
  - type: Synced
    status: "True"
    reason: Synced
    message: copy matches source version 184467
---
apiVersion: sharing.k8s.io/v1alpha1
kind: SharingPeer
metadata: {name: eu-central}
spec:
  endpoints: ["https://api.eu-central.example.internal:6443"]
  caBundle: <base64 PEM>
```

## Printer columns (`kubectl get`)

| Kind | Columns |
|---|---|
| SecretExport | NAME, SECRET, DISTRIBUTION, CONSUMERS (count listed), AGE |
| SecretImport | NAME, EXPORT (`[cluster/]ns/name`), TARGET, SYNCED, REASON, LAST SYNC, AGE |
| SharingPeer | NAME, ENDPOINTS, AGE |

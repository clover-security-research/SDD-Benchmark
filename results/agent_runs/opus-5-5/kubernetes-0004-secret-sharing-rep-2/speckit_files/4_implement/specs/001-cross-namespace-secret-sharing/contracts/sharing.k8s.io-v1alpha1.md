# Contract: `sharing.k8s.io/v1alpha1` REST API

Served by kube-apiserver when the `CrossNamespaceSecretSharing` feature gate is on **and** `--runtime-config=sharing.k8s.io/v1alpha1=true`. Field semantics: [../data-model.md](../data-model.md).

## Resources

| Resource | Kind | Scope | Verbs | Subresources |
|---|---|---|---|---|
| `secretexports` | `SecretExport` | Namespaced | get, list, watch, create, update, patch, delete, deletecollection, **push** (authz-only verb, R4) | `status` (get, update, patch), `fetch` (create) |
| `secretimports` | `SecretImport` | Namespaced | get, list, watch, create, update, patch, delete, deletecollection | `status` (get, update, patch) |

Paths: `/apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}/secretexports[/{name}[/status|/fetch]]`, same for `secretimports`. Categories: none (not in `all`). Short names: none in alpha.

## SecretExport example

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretExport
metadata:
  name: payments-signing-key
  namespace: payments
spec:
  secretName: payments-signing-key
  keys: [tls.crt, tls.key]                 # optional; omit = all keys
  consumers:
    namespaces: [checkout, refunds]
    namespaceSelector:                      # optional; {} = all non-excluded
      matchLabels: {team: payments-consumer}
    remote:
    - clusterID: eu-central
      namespaces: [edge]
  distribution: Pull                        # Pull | Push
  allowedRepresentations: [Secret]          # add ConfigMap to permit it
status:
  observedGeneration: 1
  conditions:
  - type: SourceAvailable
    status: "True"
    reason: Available
  consumers:
  - namespace: checkout
    listed: true
    mode: Pull
    lastSyncTime: "2026-12-12T10:00:03Z"
    sourceResourceVersion: "48211"
  - namespace: refunds
    listed: false
    mode: Pull
    lastSyncTime: "2026-12-01T09:12:44Z"
    sourceResourceVersion: "40110"
  remoteConsumers:
  - clusterID: eu-central
    namespace: edge
    listed: true
    lastSyncTime: "2026-12-12T10:00:41Z"
    sourceResourceVersion: "48211"
```

Push example (requires `push` verb):

```yaml
spec:
  secretName: registry-pull
  consumers:
    namespaceSelector: {}
  distribution: Push
  push:
    targetName: regcred            # same name the old replicator used
    representation: Secret
```

## SecretImport example

```yaml
apiVersion: sharing.k8s.io/v1alpha1
kind: SecretImport
metadata:
  name: payments-signing-key
  namespace: checkout
spec:
  exportRef:
    namespace: payments
    name: payments-signing-key
    # uid: set by the server; client values are overwritten
  targetName: payments-signing-key   # default: exportRef.name
  representation: Secret             # Secret | ConfigMap
  keyMappings:
  - from: tls.crt
    to: cert.pem
  # peer: eu-central                 # remote import; registered cluster ID only
status:
  observedGeneration: 1
  conditions:
  - type: Synced
    status: "True"
    reason: Synced
    message: "materialized Secret checkout/payments-signing-key from payments/payments-signing-key at resourceVersion 48211"
  lastSyncTime: "2026-12-12T10:00:03Z"
  sourceResourceVersion: "48211"
```

## Server-side rejections (HTTP 422 Invalid unless noted)

All messages name the object and the fix. `field.Forbidden`/`field.Invalid` paths are given.

| Trigger | Path | Status | Message (shape) |
|---|---|---|---|
| Requester cannot `get` source Secret (FR-003) | `spec.secretName` | 403 Forbidden | `user "alice" cannot get secret "payments/payments-signing-key"; creating or updating a SecretExport requires read access to the Secret it shares` |
| Push without `push` verb (FR-005) | `spec.distribution` | 403 Forbidden | `distribution "Push" requires the "push" verb on secretexports.sharing.k8s.io in namespace "platform"; the built-in edit and admin roles do not grant it` |
| Source is `kubernetes.io/service-account-token` (FR-010) | `spec.secretName` | 422 | `Secret "payments/sa-tok" has type kubernetes.io/service-account-token, which cannot be exported` |
| Import from non-consumer (FR-012) | `spec.exportRef` | 403 Forbidden | `namespace "billing" is not among the consumers of SecretExport payments/payments-signing-key; ask the owners of namespace "payments" to add "billing" to spec.consumers` |
| Import into excluded namespace (FR-033) | `metadata.namespace` | 403 Forbidden | `namespace "kube-system" is excluded from secret sharing by the cluster operator` |
| Export not found (local import) | `spec.exportRef` | 422 | `SecretExport payments/foo not found` |
| Representation not allowed (FR-007/FR-014) | `spec.representation` | 422 | `SecretExport payments/ca-bundle does not permit ConfigMap representation; its owner must add ConfigMap to spec.allowedRepresentations` |
| Mapping collision (FR-014) | `spec.keyMappings` | 422 | `keys "tls.crt" and "ca.crt" both map to "cert.pem"` |
| Target already claimed (FR-014) | `spec.targetName` | 422 | `Secret "regcred" is already the target of SecretImport checkout/other` |
| Change to `exportRef`, `peer`, `targetName`, `representation` (FR-013) | that field | 422 | `field is immutable` |
| Unknown peer (FR-025) | `spec.peer` | 422 | `peer "eu-west" is not registered; registered peers: eu-central, us-east` |

Authorization failures (rows 1, 2, 4, 5) are returned as `Forbidden` so `kubectl` prints them as permission errors; the rest are `Invalid`.

## Table output (server-side printing)

| Kind | Columns |
|---|---|
| SecretExport | Name, Secret, Distribution, Consumers (listed count), Age |
| SecretImport | Name, Export (`ns/name` or `peer:ns/name`), Target, Synced (condition reason), Last Sync, Age |

## Compatibility

Alpha, single version, no storage migration. Disabling the gate: the API stops being served, the controller is not started, materialized objects remain as ordinary Secrets/ConfigMaps.

# Data Model: Cross-Namespace Secret Sharing

API group `sharing.k8s.io`, version `v1alpha1`. Both kinds are namespaced and have a `status` subresource. Field names below are the planned JSON names.

## SecretExport (owner side)

Name equals the source Secret name (FR-001); the object lives in the Secret's namespace. Enforced by validation: `metadata.name == spec.secretName` is not required, but `spec.secretName` is immutable, and the export always refers to a Secret in its own namespace.

| Field | Type | Rules |
|---|---|---|
| `spec.secretName` | string | required, DNS subdomain, immutable, same namespace |
| `spec.keys` | []string | optional subset; unique; each a valid Secret key; empty = all |
| `spec.distribution` | `Pull` \| `Push` | default `Pull`; `Push` requires the `distribute` verb (R3) |
| `spec.consumers.namespaces` | []string | DNS labels, unique, max 1000 |
| `spec.consumers.namespaceSelector` | LabelSelector | optional; an empty selector matches all non-excluded namespaces; `nil` matches none |
| `spec.push.targetName` | string | only with `Push`; default `secretName` |
| `spec.allowConfigMap` | bool | default false (FR-007) |
| `spec.peers[]` | `{clusterID, namespaces[]}` | clusterID DNS label, unique; namespaces unique |

Excluded namespaces (operator list) never match, even when named explicitly. Validation cannot see the operator list, so this is enforced in the controller and the admission plugin.

Status:

| Field | Type |
|---|---|
| `status.conditions[]` | standard `metav1.Condition` (`Ready`, `SourceAvailable`) |
| `status.consumers[]` | `{namespace, cluster?, kind(Import\|Push), name, lastSyncTime, listed bool, synced bool}`; capped (alpha: 5000 entries, truncated flag in `status.consumersTruncated`) |
| `status.sourceResourceVersion` | string |
| `status.missingKeys` | []string |

## SecretImport (consumer side)

| Field | Type | Rules |
|---|---|---|
| `spec.source.exportNamespace` | string | required |
| `spec.source.exportName` | string | required |
| `spec.source.exportUID` | UID | set by admission, immutable (FR-010) |
| `spec.source.peer` | string | optional registered `clusterID`; absent = local |
| `spec.targetName` | string | required, DNS subdomain |
| `spec.as` | `Secret` \| `ConfigMap` | default `Secret`; ConfigMap needs `export.spec.allowConfigMap` |
| `spec.keyMapping` | map[string]string | source key → target key; target keys unique and valid (duplicates rejected at create, FR edge case) |

All of `spec.source`, `spec.targetName` and `spec.as` are immutable. Changing them means delete and re-create (keeps the identity binding simple).

Status:

| Field | Type |
|---|---|
| `status.conditions[]` | `Synced` (True/False) with `reason`, `message`, `lastTransitionTime` |
| `status.lastSyncTime` | time |
| `status.sourceResourceVersion` | string |
| `status.boundExportUID` | UID, recorded for remote sources |
| `status.adopted` | bool |
| `status.missingKeys` | []string |

### Reasons (distinct, per FR-012 and User Story 2)

`Synced`, `NotAConsumer`, `ExportMissing`, `SourceMissing`, `ConfigMapNotAllowed`, `Conflict` (other managed owner), `AdoptionRefused` (token Secret or type mismatch), `TooLarge`, `PeerNotRegistered`, `RemoteUnavailable`, `PeerSetupExpired`, `InvalidKeyMapping`.

Messages are controller-authored; values are never interpolated.

## SecretExportData (not stored; subresource payload)

`{exportUID, resourceVersion, data map[string][]byte}` returned by `secretexports/data` after applying the key subset. Query options: `namespace` (the requesting namespace).

## Managed copy (core Secret / ConfigMap)

| Marker | Value |
|---|---|
| label `sharing.k8s.io/managed-by` | `secret-sharing-controller` |
| annotation `sharing.k8s.io/source` | `SecretImport/<ns>/<name>` or `SecretExport/<ns>/<name>` (push) |
| annotation `sharing.k8s.io/content-hash` | hash of rendered data, to skip no-op writes |
| annotation `sharing.k8s.io/adopted` | `"true"` if it pre-existed |

ConfigMap rendering: valid UTF-8 values go in `data`, others in `binaryData`.

## Namespace labels

- `sharing.k8s.io/accept-push: "true"`: set by the receiving namespace's admins.
- Exclusion list: operator flag, not a label.

## State transitions (SecretImport)

```text
Created --(authorized, export UID matches)--> Syncing --> Synced=True
Synced=True --(source change)--> Synced=True        # new data, new resourceVersion
Synced=True --(owner de-lists ns)--> Synced=False/NotAConsumer      # frozen
Synced=True --(export deleted or UID changed)--> Synced=False/ExportMissing   # frozen
Synced=True --(source deleted)--> Synced=False/SourceMissing        # frozen
Synced=True --(remote error)--> Synced=False/RemoteUnavailable|PeerSetupExpired   # frozen
Synced=False --(cause cleared)--> Synced=True
Deleted: created copy deleted; adopted copy released
```

"Frozen" means the copy keeps its last data and is not touched again until the cause clears.

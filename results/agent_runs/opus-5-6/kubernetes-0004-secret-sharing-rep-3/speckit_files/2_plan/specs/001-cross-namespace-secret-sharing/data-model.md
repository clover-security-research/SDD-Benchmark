# Data Model: Cross-Namespace Secret Sharing

Field-level contract: [contracts/api.md](./contracts/api.md). Reasons for the design: [research.md](./research.md).

## SecretExport (namespaced, persisted)

| Field | Rules |
|---|---|
| `spec.secretName` | Required, Secret name. Mutable; every change re-checks read access |
| `spec.keys[]` | Optional set, max 1,024, valid Secret keys. Omitted means all keys. An explicitly empty list is invalid |
| `spec.consumers.namespaces[]` | Set, max 1,000, DNS labels. Names need not exist; missing ones produce a warning |
| `spec.consumers.namespaceSelector` | Nil matches nothing, `{}` matches all but excluded. Only permitted label keys |
| `spec.consumers.remote[]` | Map by `clusterID`; each has explicit `namespaces[]` (min 1). Max 1,000 pairs in total |
| `spec.distribution` | `Pull` (default) or `Push` |
| `spec.push` | Allowed only with `Push`: `targetName` (default source name), `targetKind`, `adoptionPolicy` |
| `spec.configMapPolicy` | `Deny` (default) or `Allow`. Does not affect the export's own ConfigMap push |
| `status.observedGeneration`, `status.conditions[]` | `Ready`, `ConsumersTruncated` |
| `status.consumers[]` | Local consumer entries. Controller only |
| `status.remoteConsumers[]` | Remote consumer entries. Shared-data endpoint only |

**Consumer entry**: `namespace`, `lastSyncTime`, `listed`, and `reason` when unhealthy. Remote entries add `clusterID` and
`lastRequestTime`. An entry exists while an import or push copy exists; remote entries expire 24 h after the last request.

## SecretImport (namespaced, persisted)

| Field | Rules |
|---|---|
| `spec.source.clusterID` | Optional, immutable. Must be a registered peer. Empty means this cluster |
| `spec.source.namespace`, `spec.source.name` | Required, immutable |
| `spec.target.name` | Required, immutable. May not be the source Secret itself |
| `spec.target.kind` | `Secret` (default) or `ConfigMap`, immutable |
| `spec.target.adoptionPolicy` | `Never` (default) or `IfExists`, mutable |
| `spec.keyMappings[]` | Map by `from`, with `to`. Max 1,024, `to` unique. Unmapped keys keep their names |
| `status.exportUID` | System-set, immutable once set |
| `status.conditions[]` | `Synced` |
| `status.lastSyncTime`, `status.sourceVersion` | Last time the copy was written or confirmed current; source resourceVersion |
| `status.target` | `uid`, `adopted` |
| `status.remoteFailure` | `category`, `httpStatus`; only on remote failure |

`lastSyncTime` advances on writes and on successful periodic checks, at most once per 5 minutes when nothing changed.

## Managed copy (existing Secret or ConfigMap)

| Metadata | Import, created | Import, adopted | Push |
|---|---|---|---|
| Label `sharing.k8s.io/managed-by: secret-sharing-controller` | yes | yes | yes |
| Annotation `sharing.k8s.io/manager` | yes | yes | yes |
| Annotation `sharing.k8s.io/adopted: "true"` | no | yes | if adopted |
| Controller ownerReference to import | yes | no | no |
| When its manager is deleted | garbage collected | released | released |

Source labels, annotations and `immutable` are never copied.

## Operator policy and peers (file, not an API object)

`SecretSharingConfiguration`: `excludedNamespaces`, `administratorLabelKeys`, `remoteRefreshPeriod`, `peers[]`.
See [contracts/configuration.md](./contracts/configuration.md).

## Relationships

```text
Secret (source) 1 ── * SecretExport 1 ── * SecretImport 1 ── 1 managed copy
                              └── push ── * managed copy (one per eligible namespace)
SecretImport * ── 0..1 Peer (by clusterID)
```

## Authorization function

Pure, shared by the storage wrapper, controller and endpoint (`pkg/secretsharing/policy`):

```text
local(export, namespace)  = name listed
                         or (selector set and uses only permitted keys and namespace not excluded and labels match)
push(export, namespace)   = distribution is Push and local(...) and not excluded
                            and label accept-push == "true" and namespace != export.namespace
remote(export, id, ns)    = (id, ns) listed explicitly
configMap(export, isPush) = isPush and push.targetKind == ConfigMap, or configMapPolicy == Allow
```

A deleting export or terminating namespace is not authorized.

## Import sync states

`Synced=True` has reason `Synced`. Otherwise `Synced=False`, and an existing copy is always kept:

| Reason | Condition | Recovers when |
|---|---|---|
| `ExportMissing` | Bound export gone, or its UID differs | Import is recreated |
| `NotAConsumer` | Export exists, namespace not authorized | Owner lists it again |
| `SourceSecretMissing` | Source Secret absent | Source returns |
| `SourceKeyMissing` | A listed key is absent, or the source is empty | Key returns |
| `SourceNotExportable` | Source is a received copy or a forbidden type | Owner changes the source |
| `NameConflict` | Target unmanaged, managed by another, immutable, or of another type | Conflict removed or adoption allowed |
| `ConfigMapNotPermitted` | ConfigMap requested, owner has not allowed it | Owner allows it |
| `InvalidKeyMapping` | Mapping names an unshared key, or two keys share a name | Mapping corrected |
| `WriteRefused` | Quota, policy, size limit or terminating namespace | Cause removed |
| `RemoteUnavailable` | Any peer failure; see `remoteFailure.category` | Next successful fetch |

Checks run in table order, so an unauthorized consumer learns nothing about the source.
Push failures use the same reasons in the export's consumer entry.

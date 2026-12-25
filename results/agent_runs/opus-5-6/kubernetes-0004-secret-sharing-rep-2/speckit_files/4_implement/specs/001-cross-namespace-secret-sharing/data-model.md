# Data Model: Cross-Namespace Secret Sharing

Group `sharing.k8s.io`, version `v1alpha1`. Decisions are cited as R*n* from [research.md](research.md). Examples are in [contracts/api.md](contracts/api.md).

## SecretExport (namespaced)

| Field | Type | Rules |
|---|---|---|
| `spec.secretName` | string | Required. Secret name in the same namespace. |
| `spec.keys` | set of string | Optional; omitted shares all keys. If present, non-empty valid Secret keys. |
| `spec.configMapKeys` | set of string | Keys that may be published in ConfigMaps. Default none. Subset of `keys` when `keys` is set. |
| `spec.consumers.namespaces` | set of string | Valid namespace names. |
| `spec.consumers.namespaceSelector` | LabelSelector | Omitted matches nothing. `{}` matches all non-excluded namespaces and cannot be combined with `namespaces`. Other selectors use trusted keys only. |
| `spec.consumers.remote` | list, key `cluster` | `cluster` plus a non-empty `namespaces` set. `cluster` is a `SecretSharingPeer` name; it need not exist yet. |
| `spec.distribution` | `Pull` \| `Push` | Default `Pull`. Immutable. |
| `spec.push.targetName` | string | Only with `Push`. Default `spec.secretName`, persisted at creation. Immutable. |
| `spec.push.targetKind` | `Secret` \| `ConfigMap` | Only with `Push`. Default `Secret`. Immutable. |
| `spec.push.adopt` | bool | Only with `Push`. Default `false`. |
| `status.observedGeneration` | int64 | |
| `status.conditions` | conditions | `Ready`, with reasons such as `SourceMissing`, `SourceNotShareable`, `PushNotAllowed`, `SelectorKeyNotTrusted`. |
| `status.consumers` | list, max 500 | See below. |
| `status.consumerCount`, `unlistedCount`, `failingCount` | int32 | Totals before truncation. |
| `status.consumersTruncated` | bool | |

An empty `consumers` is valid and shares with nobody. If a trusted key later loses that designation, a selector using it matches nothing. Updates that leave an existing invalid selector unchanged are accepted, so the owner can still edit other consumers.

**Consumer entry**: `cluster` (empty if local), `namespace`, `targetName` (empty if remote), `mode` (`Import`, `Push`, `Remote`), `listed`, `lastSyncTime`, `reason` (empty if healthy). Truncation keeps unlisted, then failing, then healthy entries, each sorted by cluster, namespace and target.

## SecretImport (namespaced)

| Field | Type | Rules |
|---|---|---|
| `spec.exportRef.namespace`, `.name` | string | Required. Immutable. |
| `spec.sourceCluster` | string | Optional `SecretSharingPeer` name. Omitted means local. Immutable. |
| `spec.target.name` | string | Required. Immutable. `kube-root-ca.crt` is refused for ConfigMaps because another controller owns it. |
| `spec.target.kind` | `Secret` \| `ConfigMap` | Default `Secret`. Immutable. |
| `spec.target.adopt` | bool | Default `false`. |
| `spec.target.deletionPolicy` | `Delete` \| `Orphan` | Default `Delete`. Adopted objects are always kept. |
| `spec.keyMappings` | list, key `from` | `from` and `to` are valid keys; `to` values are unique. Mutable. |
| `status.exportUID` | UID | System-set, then immutable (R8). |
| `status.conditions` | conditions | `Synced`. |
| `status.lastSyncTime` | time | Last time the copy reached the current source version. |
| `status.sourceVersion` | string | Opaque; the source Secret's `resourceVersion`. |
| `status.target` | object | `uid`, `origin` (`Created` or `Adopted`). |
| `status.withheldKeys` | set | Shared keys not permitted in a ConfigMap. |
| `status.remoteFailure` | object | `category`, `httpStatus` (0 if none). |
| `status.observedGeneration` | int64 | |

Finalizer: `sharing.k8s.io/release-target`, added before the first write.

### `Synced` reasons

| Reason | Meaning |
|---|---|
| `Synced` | Status `True`; the copy is current. |
| `AwaitingApproval` | Never bound. Same message whether or not the export exists. |
| `ExportMissing` | The bound local export is gone or has a different UID. |
| `NotAConsumer` | Not listed now. For remote imports the export may instead not exist (R12). |
| `SourceMissing` | The source Secret does not exist. |
| `SourceNotShareable` | Forbidden type, or the source is a managed copy. |
| `KeyMissing` | A key named by the export is absent from the source. |
| `KeyMappingInvalid` | Mapping names an unshared key, or two keys resolve to one name. |
| `SecretTypeKeysMissing` | Shared keys do not satisfy the Secret type (R13). |
| `Conflict` | Target exists and cannot be used. |
| `RepresentationNotAllowed` | No key may be published in a ConfigMap. |
| `RepresentationFailed` | A permitted value is not valid UTF-8. |
| `PeerNotConfigured` | No outbound configuration for `sourceCluster`. No request is made. |
| `RemoteUnavailable` | See `remoteFailure.category`: `Connection`, `Certificate`, `Authentication`, `Access`, `Redirect`, `Server`, `InvalidResponse`. |
| `InternalError` | A local API failure; retried. |

### State transitions

```text
create ── listed ───────────────► Bound ──► Synced ◄──► failing (copy keeps last data)
   │                                          ▲ │
   ├─ not listed, valid bootstrap ► AwaitingApproval ── owner lists ► Bound
   ├─ remote ► Unbound ── first successful fetch ► Bound
   └─ not listed ► rejected
Synced ── unlisted ► NotAConsumer ── relisted ► Synced
Bound ── export deleted or replaced ► ExportMissing   (never rebinds)
deletion ► Created + Delete: delete the copy | Adopted or Orphan: remove markers ► drop finalizer
```

An `AwaitingApproval` import binds whenever the owner lists it; the 15-minute limit applies only to creation.

## SecretSharingPeer (cluster-scoped)

`metadata.name` is the cluster ID. At least one direction must be set.

| Field | Rules |
|---|---|
| `spec.outbound.server` | HTTPS URL. No user info, query or fragment. |
| `spec.outbound.caBundle` | Required PEM. System roots are never used. |
| `spec.outbound.redirectServers` | Optional HTTPS origins. The original `server` is always permitted. |
| `spec.inbound.issuer` | HTTPS issuer URL, exactly as in the token. If two peers share an issuer, both are refused. |

There is no status. Write access is limited to cluster administrators.

## SharedDataRequest (not persisted)

Defined in [contracts/shared-data.md](contracts/shared-data.md).

## Managed copy

| Metadata | Value |
|---|---|
| Label `sharing.k8s.io/managed-by` | `secret-sharing-controller` |
| Annotation `sharing.k8s.io/origin` | `import/<namespace>/<name>` or `export/<namespace>/<name>` |
| Annotation `sharing.k8s.io/origin-uid` | UID of that import or export |
| Annotation `sharing.k8s.io/target` | `<namespace>/<name>`, so markers copied elsewhere do not match |
| Annotation `sharing.k8s.io/adopted` | `"true"` if adopted |
| Annotations `sharing.k8s.io/source-version`, `sharing.k8s.io/last-sync-time` | Written only when data changes; used for push reporting |

- Data is exactly the computed key set; keys no longer shared are removed. Unrelated labels and annotations are preserved.
- Release removes this metadata and leaves the data.
- **Adoption is allowed** when `adopt` is true, the kind and Secret type match, the object is mutable, it has no controller ownerReference, and it has no markers from another live import or export.
- For FR-007, a Secret counts as a managed copy if it has the markers, or if an import in its namespace records its UID.

## Key computation

1. Start with `keys`, or all source keys. A missing named key gives `KeyMissing`.
2. For ConfigMaps, keep only `configMapKeys` and record the rest as withheld. An empty result gives `RepresentationNotAllowed`.
3. Apply mappings. Mapping a withheld key has no effect; mapping an unshared key or a collision gives `KeyMappingInvalid`.
4. Check the Secret type's required keys, or UTF-8 validity.

Any failure writes nothing.

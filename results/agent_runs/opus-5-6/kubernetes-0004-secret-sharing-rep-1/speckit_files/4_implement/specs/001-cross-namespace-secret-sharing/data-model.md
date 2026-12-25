# Data Model: Cross-Namespace Secret Sharing

Group `sharing.k8s.io`, version `v1alpha1`. Both kinds are namespaced and have a `status` subresource. See [the API contract](contracts/api.md) for examples and [research](research.md) for rationale.

## SecretExport

### Spec

| Field | Type | Rules |
|---|---|---|
| `secretName` | string | Required. Secret in the same namespace. Mutable, subject to the requester check. |
| `keys` | set of strings | Optional; omitted means all keys. Up to 256 valid Secret keys. An explicit empty list is invalid. |
| `consumers.namespaces` | set of strings | Up to 5,000 DNS labels. |
| `consumers.namespaceSelector` | `*LabelSelector` | Omitted matches nothing. `{}` matches every non-excluded namespace and cannot be combined with `namespaces`. Keys must be trusted by the operator. |
| `distribution` | enum | `Pull` (default) or `Push`. |
| `push` | `*PushOptions` | Only with `Push`; defaulted when omitted. |
| `push.targetName` | string | Defaults to `secretName` and is then persisted. |
| `push.as` | enum | `Secret` (default) or `ConfigMap`. `ConfigMap` requires `configMapPolicy: Allow`. |
| `push.adoptionPolicy` | enum | `Never` (default) or `Adopt`. |
| `configMapPolicy` | enum | `Deny` (default) or `Allow`. `Allow` requires non-empty `keys`. |
| `remoteConsumers` | list, key `clusterID` | Up to 64. Each has 1 to 1,000 explicit `namespaces`. |

Excluded namespaces never match a selector and never receive pushes. An owner may still name one in `consumers.namespaces` for pull. The export's own namespace is never a push target.

`push.targetName` and `push.as` are immutable while `distribution` stays `Push`, so a rename cannot silently orphan copies.

### Status

| Field | Description |
|---|---|
| `observedGeneration` | Last spec generation processed. |
| `conditions` | `Ready`, with the reasons below. |
| `consumerCounts` | `total`, `listed`, `unlisted`, `failing`. Always complete, even when the list is truncated. |
| `consumers` | Up to 1,000 entries, keyed by `namespace`. |
| `consumersTruncated` | `true` when entries were omitted. |

Each consumer entry has `namespace`, `listed`, `lastSyncTime` (newest successful sync, if any) and `reason` when failing. Several imports in one namespace share an entry, which shows the first failing reason in name order.

Truncation order is: unlisted with a previous sync, failing, unlisted without a sync, then healthy. Ties sort by namespace. This stops a flood of waiting imports from hiding a removed consumer.

### Export reasons

`Ready`, `SourceMissing`, `KeyMissing`, `NotShareable`, `SelectorKeyNotTrusted`, `ConfigMapNotPermitted`, `PushSourceNotDesignated`.

## SecretImport

### Spec

| Field | Type | Rules |
|---|---|---|
| `source.type` | enum | `Local` (default) or `Remote`. Immutable. |
| `source.remote.clusterID` | string | DNS label. Required for `Remote`, forbidden for `Local`. Immutable. |
| `exportRef.namespace`, `exportRef.name` | string | Required. Immutable. |
| `exportUID` | UID | Set by the system. Immutable once set (research R15). |
| `targetName` | string | Required. Immutable. |
| `as` | enum | `Secret` (default) or `ConfigMap`. Immutable. |
| `keyMapping` | list, key `from` | Up to 256 `{from, to}` pairs. `to` values must be unique valid keys. |
| `adoptionPolicy` | enum | `Never` (default) or `Adopt`. |

### Status

| Field | Description |
|---|---|
| `observedGeneration` | Last spec generation processed. |
| `conditions` | `Synced`, with the reasons below. |
| `lastSyncTime` | Last time the copy was confirmed to match the source. Remote imports refresh it at most every 5 minutes when nothing changed. |
| `sourceResourceVersion` | Opaque version of the source Secret last delivered. |
| `target.uid` | UID of the managed object. |
| `target.adopted` | Whether the object existed before the import. |

### Import reasons

| Reason | Meaning | Next step in message |
|---|---|---|
| `Synced` | Copy matches the source | None |
| `AwaitingApproval` | Accepted by the bootstrap label, not yet listed | Ask the owner to list the namespace |
| `NotAConsumer` | Previously bound, no longer listed | Ask the owner; the copy is kept |
| `ExportMissing` | Export deleted or recreated | Recreate the import if a new export exists |
| `SourceMissing` | Source Secret absent | Owner restores the Secret |
| `KeyMissing` | A named or mapped key is absent | Names the key |
| `KeyConflict` | Two keys map to one name | Names the key |
| `NotShareable` | Prohibited Secret type, or the source is itself a copy | Owner shares the original |
| `ConfigMapNotPermitted` | Owner does not allow ConfigMaps | Ask the owner, or import as a Secret |
| `SelectorKeyNotTrusted` | Controller does not trust a selector key | Owner uses explicit namespaces |
| `TargetConflict` | Target is not owned, or cannot be adopted | Rename it or enable adoption |
| `InvalidContent` | Non-text ConfigMap value, missing typed key, or excess size | Names the key or limit |
| `WriteFailed` | The local API refused the write | States the category, such as quota or admission |
| `UnknownPeer` | Cluster ID not registered | Ask the operator |
| `RemoteUnavailable` | Connection, TLS or peer error | States the category and HTTP status |
| `RemoteUnauthorized` | Peer rejected the identity (401 or 403) | Operator checks the peer setup |
| `RemoteNotFoundOrNotShared` | Peer returned 404 | Ask the remote owner |
| `RemoteRedirectRefused` | Redirect not approved, or more than 3 | Operator checks approved endpoints |

`AwaitingApproval` is reported identically whether or not the export exists.

## Local copy

A Secret or ConfigMap with the shared data and, for Secrets, the source type.

| Marker | Import, created | Import, adopted | Push |
|---|---|---|---|
| Label `sharing.k8s.io/managed-by: secret-sharing-controller` | Yes | Yes | Yes |
| Controller `ownerReference` to the import | Yes | No | No |
| `sharing.k8s.io/import-name`, `sharing.k8s.io/import-uid` | Yes | Yes | No |
| `sharing.k8s.io/source-export` (`namespace/name`) | Yes | Yes | Yes |
| `sharing.k8s.io/export-uid` | No | No | Yes |
| `sharing.k8s.io/last-sync-time` | No | No | Yes |

Labels and annotations that a consumer adds are kept. Data is replaced as a whole, including extra keys on an adopted object.

A Secret with **any** of these markers is refused as an export source. Refusal can safely rely on a hint; overwriting cannot.

Adoption is refused with `TargetConflict` when the existing object:

- is managed by another import or export that still exists;
- is immutable, or is a ServiceAccount or bootstrap token;
- has a different Secret type;
- is the export's own source Secret.

An object marked by an owner that no longer exists counts as unmanaged, but still needs adoption enabled.

## SecretExportData

Response of `secretexports/data`. It is never stored. See [the peer contract](contracts/peer-data.md).

## Import state transitions

```text
create, namespace listed ───────────────► Bound ──► Synced ◄──► failure reason
create, bootstrap label, not listed ────► AwaitingApproval ──(owner lists)──► Bound
create, remote ─────────────────────────► Unbound ──(first successful fetch)─► Bound
create, not listed, no bootstrap ───────► refused

Synced ──(removed)───────────────► NotAConsumer ──(listed again)──► Synced
Synced ──(export deleted)────────► ExportMissing   (permanent: a new export has a new UID)
```

Every failure state leaves an existing copy untouched. A copy deleted by hand is recreated only while the import is authorized.

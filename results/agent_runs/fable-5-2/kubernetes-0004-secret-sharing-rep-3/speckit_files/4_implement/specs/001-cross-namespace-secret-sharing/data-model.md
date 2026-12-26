# Data Model: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-26

API group `sharing.k8s.io`, version `v1alpha1`. Field-level schemas are in [contracts/api-types.md](./contracts/api-types.md); this file describes entities, rules and state. Reasons behind the choices are in [research.md](./research.md).

## Entities

### SecretExport (namespaced)

The owner's declaration that one Secret in the same namespace is shared.

| Field | Type | Notes |
|-------|------|-------|
| `spec.secretName` | string, required, immutable | Always the export's own namespace (FR-001). |
| `spec.keys` | []string, optional, set | Empty = all keys. Max 256. |
| `spec.consumers.namespaces` | []string, optional, set | Names need not exist yet. Max 1024. |
| `spec.consumers.namespaceSelector` | LabelSelector, optional | `nil` = none; `{}` = all non-excluded namespaces. |
| `spec.remoteConsumers[]` | `{cluster, namespaces[]}` | Map-list keyed by `cluster`. Max 64 clusters, 256 namespaces each. |
| `spec.distribution` | `Pull` (default) \| `Push` | Switching to or editing under `Push` needs the `push` verb. |
| `spec.push.targetName` | string, optional | Default: `spec.secretName`. |
| `spec.push.representation` | `Secret` (default) \| `ConfigMap` | Must be in `allowedRepresentations`. |
| `spec.push.adoptExisting` | bool, default false | |
| `spec.allowedRepresentations` | set of `Secret` \| `ConfigMap` | `Secret` is always implied. |
| `status.conditions` | []Condition | Type `Ready`. |
| `status.observedGeneration` | int64 | |
| `status.consumers[]` | `{cluster?, namespace, lastSyncTime, listed, conflict?}` | Map-list keyed by `cluster`+`namespace`. Max 5,000. |
| `status.consumerCount` | int32 | Exact even when truncated. |
| `status.truncated` | bool | |

Validation:

- `spec.push` may be set only when `distribution: Push`.
- `push.targetName`, `secretName`: DNS subdomain. `keys[]`: valid Secret keys.
- `push.targetName` must not be `kube-root-ca.crt` when the representation is `ConfigMap`.
- No consumers at all is valid and shares with nobody (FR-002).
- Status is reset on create and on spec updates; writable only through `secretexports/status`.

Create/update checks (registry, as the requester): see [contracts/rbac.md](./contracts/rbac.md).

### SecretImport (namespaced)

A consuming namespace's request for a copy.

| Field | Type | Notes |
|-------|------|-------|
| `spec.exportRef.namespace` / `.name` | string, required, immutable | |
| `spec.sourceCluster` | string, optional, immutable | Name of a `SecretSharingPeer`. Empty = this cluster. |
| `spec.targetName` | string, required, immutable | DNS subdomain. |
| `spec.representation` | `Secret` (default) \| `ConfigMap`, immutable | |
| `spec.keyMapping[]` | `{from, to}` | Map-list keyed by `from`. Rename only. Max 256. |
| `spec.adoptExisting` | bool, default false | |
| `status.boundExportUID` | UID | System-set; immutable once set (FR-010). |
| `status.conditions` | []Condition | Type `Synced`. |
| `status.lastSyncTime` | Time | Last time content was written. |
| `status.sourceVersion` | string | Source Secret resourceVersion last delivered. |
| `status.observedGeneration` | int64 | |

Validation:

- `keyMapping`: `from` unique; `to` unique; `to` must be a valid Secret/ConfigMap key. A `to` equal to another entry's `from` is fine, since that key is itself renamed away.
- When `export.spec.keys` is non-empty, a `to` equal to an unmapped exported key is refused at creation.
- Local create is refused when the export does not exist, is not `Pull`, does not authorize the namespace, or does not allow the representation (FR-009).
- Remote create is refused when `sourceCluster` names no `SecretSharingPeer`.
- A local import that would be stored without `status.boundExportUID` is refused.

### SecretSharingPeer (cluster-scoped)

Operator registration of a peer cluster. `metadata.name` is the cluster ID.

| Field | Type | Notes |
|-------|------|-------|
| `spec.endpoints[]` | []string, 1–8 | `https://host[:port]`, optional path prefix; no userinfo, query or fragment. |
| `spec.caBundle` | []byte, required | PEM; the only trust roots used for this peer. |
| `spec.audience` | string, required | Audience of tokens this cluster presents to the peer. Must be unique across peers to be used. |
| `spec.identity.username` | string, required | Username the peer's sharing component authenticates as in this cluster. Must be unique across peers to be accepted. |

No status in alpha; health is in metrics.

### SecretExportFetch (subresource body, not stored)

Request and response of `secretexports/fetch`. See [contracts/fetch-subresource.md](./contracts/fetch-subresource.md).

### Materialized copy (existing kinds: Secret, ConfigMap)

| Marker | Where | Value |
|--------|-------|-------|
| `sharing.k8s.io/managed` | label | `"true"` |
| `sharing.k8s.io/export` | annotation | `<ns>/<name>` or `<cluster>/<ns>/<name>` |
| `sharing.k8s.io/export-uid` | annotation | UID of the export |
| `sharing.k8s.io/source-version` | annotation | source Secret resourceVersion |
| `sharing.k8s.io/synced-at` | annotation | RFC 3339 time of last content write |
| controller `ownerReference` → `SecretImport` | metadata | import copies only |
| `sharing.k8s.io/push` | annotation | `"true"`, push copies only |
| `sharing.k8s.io/released-export-uid` | annotation | only after release; replaces all of the above |

Data is the rendered key set only. Nothing else is copied from the source.

### Namespace (existing kind)

- Label `sharing.k8s.io/accept-push: "true"`: push acceptance.
- Arbitrary labels: matched by `namespaceSelector`.
- Excluded set: component flags, not stored in the API.

## Relationships

```text
Secret (source) 1 ── 0..n SecretExport        same namespace, by name
SecretExport    1 ── 0..n SecretImport        by exportRef + status.boundExportUID
SecretImport    1 ── 0..1 copy                ownerReference (same namespace)
SecretExport    1 ── 0..n push copy           export-uid annotation, one per qualifying namespace
SecretSharingPeer 1 ── 0..n SecretImport      by spec.sourceCluster
SecretSharingPeer 1 ── 0..n remoteConsumers   by cluster ID
```

## Authorization predicate

Evaluated at import creation (API server) and at every sync (controller). Data moves only if both say yes.

```text
localConsumer(export, ns) =
    ns.name ∈ export.consumers.namespaces
 or (export.consumers.namespaceSelector ≠ nil
     and selector matches ns.labels
     and ns.name ∉ excluded)

pushTarget(export, ns) =
    localConsumer(export, ns)
and ns.name ∉ excluded
and ns.labels[sharing.k8s.io/accept-push] = "true"
and ns not terminating

remoteConsumer(export, cluster, nsName) =
    ∃ rc ∈ export.remoteConsumers : rc.cluster = cluster and nsName ∈ rc.namespaces
```

## SecretImport `Synced` condition

| Status | Reason | Meaning | Copy |
|--------|--------|---------|------|
| True | `Synced` | Copy equals rendered source at `sourceVersion`. | written |
| False | `ExportMissing` | Export absent, or its UID is not `boundExportUID`. | kept |
| False | `NotAConsumer` | Namespace not authorized now. | kept, not updated |
| False | `ExportNotPull` | Export is `Push`. | kept |
| False | `RepresentationNotAllowed` | Owner does not allow this representation. | kept |
| False | `SourceMissing` | Source Secret absent. | kept |
| False | `SourceNotExportable` | Source is a system-managed credential. | kept |
| False | `KeyMissing` | A shared or mapped key is absent; message names the key. | kept |
| False | `KeyCollision` | Mapping collides with an unmapped key. | kept |
| False | `TooLarge` | Rendered copy exceeds the kind's size limit. | kept |
| False | `Conflict` | Target name held by an unmanaged or differently managed object. | untouched |
| False | `AdoptionRefused` | Adoption requested but the object may not be adopted. | untouched |
| False | `PeerUnknown` | `sourceCluster` is not a usable peer. No request made. | kept |
| False | `RemoteUnavailable` | Fetch failed; message has class and status code. | kept |

Transitions: any `False` state returns to `Synced` on the next successful sync without recreating the import, except `ExportMissing` after the bound export is gone (terminal for that import, FR-010).

## Push copy lifecycle

```text
absent ──pushTarget──▶ managed ──source/keys change──▶ managed (updated)
existing unmanaged ──pushTarget + adoptExisting──▶ managed
existing unmanaged ──pushTarget, no adopt──▶ untouched (status.consumers[].conflict)
managed ──not pushTarget / export deleted / export→Pull──▶ released (data kept, markers removed)
released ──pushTarget again, same export UID──▶ managed
```

## Import copy lifecycle

```text
absent ──authorized sync──▶ managed ◀──out-of-band edit/delete restored on next sync
existing unmanaged ──adoptExisting──▶ managed (same object, event Adopted)
managed ──not authorized / export missing / source problem──▶ managed, frozen
managed ──import deleted──▶ deleted by garbage collector
```

## SecretExport `Ready` condition

| Status | Reason |
|--------|--------|
| True | `Ready` |
| False | `SourceMissing`, `SourceNotExportable`, `KeyMissing` |

`status.consumers[].listed` is `false` for a namespace that holds a copy but is not currently authorized. `conflict` carries the push conflict message for that namespace. Remote entries carry `cluster`; they are written by the fetch handler (first fetch, any `listed` change, otherwise at most every 5 minutes) and pruned after 24 hours without a fetch.

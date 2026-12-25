# Data Model: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-24

API group `sharing.k8s.io`, version `v1alpha1`. External types live in
`staging/src/k8s.io/api/sharing/v1alpha1`, internal types in `pkg/apis/sharing`. Field-level
contracts with examples are in [contracts/api-types.md](./contracts/api-types.md).

## SecretExport (namespaced)

| Field | Type | Rules |
|-------|------|-------|
| `spec.secretName` | string | Required. DNS subdomain. Immutable. Always resolved in the export's own namespace (FR-001). |
| `spec.keys` | []string (set) | Optional. Empty means all keys. Each a valid Secret key; no duplicates; max 256. |
| `spec.consumers.namespaces` | []string (set) | Optional. DNS labels; max 1024. May name namespaces that do not exist yet. |
| `spec.consumers.namespaceSelector` | *LabelSelector | Optional. nil: no selector. Empty: every non-excluded namespace. |
| `spec.consumers.clusters` | []ClusterConsumer (map on `clusterID`) | Optional; max 64. |
| `spec.consumers.clusters[].clusterID` | string | Required. Name of a `ClusterPeer` in this cluster. |
| `spec.consumers.clusters[].namespaces` | []string (set) | Required, at least 1. Explicit names only; no selector for peers. |
| `spec.distribution` | enum `Pull` \| `Push` | Default `Pull`. Setting `Push` requires verb `push` (FR-026). |
| `spec.push` | *PushSpec | Allowed only when `distribution` is `Push`. |
| `spec.push.targetName` | string | Default `spec.secretName`. DNS subdomain. |
| `spec.push.representation` | enum `Secret` \| `ConfigMap` | Default `Secret`. Must be in `allowedRepresentations`. |
| `spec.push.adoptExisting` | bool | Default false. |
| `spec.allowedRepresentations` | []enum (set) | Default `[Secret]`. Must contain `Secret`. |
| `status.observedGeneration` | int64 | |
| `status.conditions` | []Condition | `Ready` (reasons: `Ready`, `SourceMissing`, `SourceNotExportable`, `KeyMissing`, `TargetTooLarge`); `ConsumersTruncated`. |
| `status.sourceVersion` | string | resourceVersion of the source Secret last rendered. |
| `status.consumers` | []ConsumerStatus (map on `namespace`) | Max 8,000. Same-cluster receivers only. |
| `status.consumers[].namespace` | string | |
| `status.consumers[].lastSyncTime` | *Time | |
| `status.consumers[].listed` | bool | Whether the namespace is currently a consumer. |
| `status.consumers[].conflict` | string | Empty, or a fixed reason such as `TargetConflict`, `NotAcceptingPush`. Never free text from another namespace's object. |

Creation and update rules enforced in the registry (not expressible as field validation):

- Requester must be authorized to `get` the source Secret (FR-007).
- `Push` requires verb `push` on `secretexports` in the namespace; so does changing `spec.push` or
  `spec.consumers` of a Push export (FR-026).
- If the source Secret exists and is a service-account token Secret or carries the managed marker,
  the export is refused (FR-008). The controller repeats this check at sync and reports
  `SourceNotExportable`, covering Secrets created or marked later.

## SecretImport (namespaced)

| Field | Type | Rules |
|-------|------|-------|
| `spec.exportRef.namespace` | string | Required. Immutable. |
| `spec.exportRef.name` | string | Required. Immutable. |
| `spec.exportRef.clusterID` | string | Optional. Immutable. When set, must name an existing `ClusterPeer`, else refused with "cluster ID is not a connected peer". |
| `spec.exportRef.uid` | UID | System-set at creation for local imports; client value discarded. Immutable. Empty for remote imports. |
| `spec.targetName` | string | Default: the import's name. DNS subdomain. Immutable. |
| `spec.representation` | enum `Secret` \| `ConfigMap` | Default `Secret`. Immutable. |
| `spec.keyMapping` | []KeyMapping (map on `from`) | Optional. `from` and `to` valid keys; `to` values unique and not colliding with an unmapped shared key. Mappings for keys outside `spec.keys` of a local export are refused at creation; for remote exports they fail the sync with `KeyMissing`. |
| `spec.adoptExisting` | bool | Default false. Setting true requires `update` on the target object (FR-022). |
| `status.observedGeneration` | int64 | |
| `status.conditions` | []Condition | `Synced`; reasons below. |
| `status.lastSyncTime` | *Time | Last successful sync. |
| `status.sourceVersion` | string | Source resourceVersion last applied. |
| `status.remoteExportUID` | UID | Remote imports only; set by the controller on first successful fetch. |

There is no field for a peer address, CA or credential (FR-031).

`Synced` reasons: `Synced`, `ExportMissing`, `NotAConsumer`, `SourceMissing`, `SourceNotExportable`,
`KeyMissing`, `RepresentationNotAllowed`, `TargetConflict`, `TargetTooLarge`, `RemoteUnavailable`,
`RemoteUnauthorized`, `RemoteTLSFailure`, `RemoteInvalidResponse`, `PeerNotConfigured`.

Creation rules enforced in the registry:

- Local import: the importing namespace must currently be a consumer of the referenced export and
  the representation must be allowed; otherwise `403` with one fixed message regardless of whether
  the export exists (FR-011).
- Subresource `status` is separate; `edit` does not get `secretimports/status`.

## ClusterPeer (cluster-scoped)

Name is the cluster ID.

| Field | Type | Rules |
|-------|------|-------|
| `spec.endpoints` | []string (set) | 1 to 8. `https` scheme, host, optional port; no userinfo, query or fragment. |
| `spec.caBundle` | []byte | Required. PEM, at least one CA certificate. The only trust roots for this peer. |
| `spec.audience` | string | Required. Audience requested for tokens presented to this peer. Must be unique among peers and differ from this API server's audiences; the controller refuses to use a peer that violates this. |
| `spec.identity.username` | string | Required. Exact username this cluster's authenticator yields for the peer's sharing controller. |
| `status.conditions` | []Condition | `Accepted` (reasons: `Accepted`, `DuplicateAudience`, `DuplicateIdentity`, `InvalidCABundle`). |

## SecretExportPeerFetch (subresource payload, not stored)

| Field | Type | Rules |
|-------|------|-------|
| `spec.consumerNamespace` | string | Required. Namespace in the calling cluster. |
| `spec.representation` | enum | Default `Secret`. |
| `status.exportUID` | UID | |
| `status.sourceVersion` | string | |
| `status.type` | SecretType | Source Secret type. |
| `status.data` | map[string][]byte | Shared keys after the export's key filter. Renaming is done by the importer. |

## Materialized copy (ordinary Secret or ConfigMap)

| Metadata | Value |
|----------|-------|
| label `sharing.k8s.io/managed-by` | `secret-sharing-controller` |
| annotation `sharing.k8s.io/owner-kind` | `SecretImport` or `SecretExport` |
| annotation `sharing.k8s.io/owner-namespace`, `owner-name`, `owner-uid` | Identity of the import, or of the push export |
| annotation `sharing.k8s.io/origin` | `Created` or `Adopted` |
| annotation `sharing.k8s.io/source-version` | Source resourceVersion applied |

Content: the export's shared keys, renamed by the import's `keyMapping`. Secret copies keep the
source `type`. ConfigMap copies put valid UTF-8 in `data`, everything else in `binaryData`. Rendered
size over 1 MiB fails with `TargetTooLarge`.

## Namespace inputs

- Label `sharing.k8s.io/accept-push: "true"`: required to receive pushed copies (FR-025). It does
  not grant entitlement; the export must also list or select the namespace.
- Excluded set (operator flags): never matches a selector, never receives a push; may still be
  named explicitly for pull imports.

## Relationships

```text
SecretExport (ns A) --spec.secretName--> Secret (ns A)
SecretExport --consumers--> Namespace*            (names or selector, minus excluded set)
SecretExport --consumers.clusters--> ClusterPeer* (by name, in the exporting cluster)
SecretImport (ns B) --exportRef{ns,name,uid}--> SecretExport (ns A)
SecretImport (ns B) --exportRef.clusterID--> ClusterPeer (in the importing cluster)
SecretImport --owner annotations--< Secret|ConfigMap (ns B, targetName)
SecretExport (Push) --owner annotations--< Secret|ConfigMap (each accepting consumer ns)
```

## State transitions

### SecretImport

```text
(create refused: not a consumer / peer unknown / representation not allowed / adopt not permitted)

Pending --sync ok--------------------------> Synced
Pending|Synced --target held by other------> TargetConflict      (target untouched)
Synced --export deleted or UID changed-----> ExportMissing       (copy kept, no writes)
Synced --namespace no longer consumer------> NotAConsumer        (copy kept, no writes)
NotAConsumer --namespace listed again------> Synced              (same import, no re-create)
Synced --source missing / key missing------> SourceMissing|KeyMissing (copy kept)
Synced --remote fetch fails----------------> Remote*             (copy kept)
any --import deleted-----------------------> copy deleted if origin=Created,
                                             marker removed if origin=Adopted; finalizer removed
```

### Push target (per export and namespace)

```text
Not qualifying --selected/listed + accept-push + not excluded--> Synced (created, or adopted if allowed)
Qualifying --unmanaged same-named object, no adoptExisting-----> conflict reported, object untouched
Synced --stops qualifying or export deleted--------------------> retained, listed=false, no writes
Retained --qualifies again-------------------------------------> Synced
```

### Materialized copy

```text
absent --> Created (managed)                 unmanaged --adopt (in-place Update)--> Adopted (managed)
managed + entitled --local edit or delete--> restored on next event
managed + not entitled --> never written
Adopted --import deleted--> unmanaged (marker stripped, data kept)
Created --import deleted--> deleted
```

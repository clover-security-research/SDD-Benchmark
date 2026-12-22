# Data Model: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

API group `sharing.k8s.io`, version `v1alpha1`. Go types live in `staging/src/k8s.io/api/sharing/v1alpha1/types.go` (external) and `pkg/apis/sharing/types.go` (internal). Field-level wire contract: [contracts/sharing.k8s.io_v1alpha1.md](./contracts/sharing.k8s.io_v1alpha1.md).

## Entity overview

```text
            Secret (source)                    Namespace (consumer)
                 ▲ spec.secretName              │ label sharing.k8s.io/accept-push
                 │                              ▼
 SharingPeer ◄── SecretExport ───────────── Push copy (Secret|ConfigMap)
 (cluster ID)    │  ▲  status.consumers[]       annotations managed-by-export(+uid)
     ▲           │  │ boundExportUID
     │ spec.     │  │
     │ clusterID ▼  │
             SecretImport ──────────────── Import copy (Secret|ConfigMap)
                                             ownerReference → SecretImport
```

## SecretExport (namespaced)

Lives in the source Secret's namespace.

| Field | Type | Req | Default | Mutable | Validation / notes |
|---|---|---|---|---|---|
| `spec.secretName` | string | yes | — | yes | DNS subdomain. Storage checks `get secrets/<name>` on create and every spec change (FR-004). |
| `spec.keys` | []string (set) | no | all keys | yes | ≤ 256 items; each a valid Secret key (`IsConfigMapKey`). Empty = all. |
| `spec.consumers.namespaces` | []string (set) | no | — | yes | ≤ 5,000; each DNS label. |
| `spec.consumers.namespaceSelector` | *LabelSelector | no | nil | yes | Non-nil requires verb `broadcast` (FR-003). `{}` matches all non-excluded namespaces. |
| `spec.remoteConsumers[]` | list map, key `clusterID` | no | — | yes | ≤ 64 clusters; `clusterID` DNS label; `namespaces` ≤ 1,000 DNS labels, non-empty (explicit names only, FR-008). |
| `spec.distribution` | enum `Pull`/`Push` | no | `Pull` | yes | `Push` requires verb `broadcast`. |
| `spec.push.targetName` | string | no | `spec.secretName` | yes | Only allowed when `distribution: Push`. DNS subdomain. |
| `spec.push.representation` | enum `Secret`/`ConfigMap` | no | `Secret` | yes | `ConfigMap` requires `allowConfigMapDelivery: true`. |
| `spec.allowConfigMapDelivery` | bool | no | false | yes | FR-007. |
| `status.observedGeneration` | int64 | | | ctrl | |
| `status.sourceResourceVersion` | string | | | ctrl | RV of source Secret last observed. |
| `status.conditions[]` | []metav1.Condition | | | ctrl | `SourceAvailable` (reasons `SourceFound`, `SourceMissing`, `SourceKeyMissing`, `SourceTypeNotShareable`), `ConsumersTruncated`. |
| `status.consumers[]` | list map, keys `clusterID`,`namespace`,`type`,`name` | | | ctrl / fetch handler | ≤ 10,000 entries. See ConsumerStatus. |

Cross-field rules:
- Source Secret type must be one of `Opaque`, `kubernetes.io/dockerconfigjson`, `kubernetes.io/dockercfg`, `kubernetes.io/tls`, `kubernetes.io/basic-auth`, `kubernetes.io/ssh-auth` (FR-005). Checked by storage on create/update when the Secret exists (error lists shareable types), and by the controller on every sync (condition `SourceTypeNotShareable`, nothing written) because the Secret may be created or replaced later.
- At least one of `consumers.namespaces`, `consumers.namespaceSelector`, `remoteConsumers` must be set.
- `push` must be nil unless `distribution: Push`.

### ConsumerStatus

| Field | Type | Notes |
|---|---|---|
| `clusterID` | string | `""` = local cluster. |
| `namespace` | string | |
| `type` | enum `Import`/`Push` | |
| `name` | string | Import name, or push target name. |
| `listed` | bool | Currently authorized by the export (FR-009, FR-020). |
| `lastSyncTime` | *metav1.Time | Last successful write (local) or successful fetch (remote). |
| `sourceResourceVersion` | string | Version delivered at `lastSyncTime`. |
| `targetUID` | types.UID | Push only: UID of the managed copy (ownership proof, research R5). |
| `conflict` | enum `""`/`TargetNameConflict`/`Excluded`/`QuotaExceeded`/`WriteFailed` | Per-namespace problem, value-free. |

Lifecycle of entries: added on first successful delivery or first conflict; `listed` set false when de-authorized (copy kept, updates stop); removed when the import is deleted (local), when the push copy no longer exists and the namespace is not listed, or after 24 h without a remote fetch from a de-listed remote consumer.

## SecretImport (namespaced)

| Field | Type | Req | Default | Mutable | Validation / notes |
|---|---|---|---|---|---|
| `spec.export.namespace` | string | yes | — | **no** | DNS label. |
| `spec.export.name` | string | yes | — | **no** | DNS subdomain. |
| `spec.clusterID` | string | no | `""` (local) | **no** | DNS label; if set, `SharingPeer/<clusterID>` must exist at create (FR-016). No server URL, CA or credential fields exist. |
| `spec.targetName` | string | no | `spec.export.name` | **no** | DNS subdomain. |
| `spec.representation` | enum `Secret`/`ConfigMap` | no | `Secret` | **no** | Storage checks `create`+`update` on the matching kind in this namespace (FR-013). |
| `spec.keyMappings[]` | list map, key `from` | no | — | yes | ≤ 256; `from`,`to` valid keys; `to` values unique; a `to` may not collide with an unmapped shared key name (FR-010, edge case). |
| `spec.adoptExisting` | bool | no | false | yes | FR-025(b). |
| `status.boundExportUID` | types.UID | | | ctrl, write-once | Cleared on create; once non-empty, status updates that change it are rejected (FR-012, R4). |
| `status.target.uid` | types.UID | | | ctrl | UID of the managed copy (ownership proof). |
| `status.lastSyncTime` | *metav1.Time | | | ctrl | |
| `status.sourceResourceVersion` | string | | | ctrl | |
| `status.observedGeneration` | int64 | | | ctrl | |
| `status.conditions[]` | []metav1.Condition | | | ctrl | `Synced` — see reasons. |
| `status.remote.lastHTTPStatusCode` | int32 | | | ctrl | Remote only; 0 if no HTTP response. |
| `status.remote.lastAttemptTime` | *metav1.Time | | | ctrl | |

### `Synced` condition reasons (FR-017, FR-036, US3-4)

| Reason | Status | Meaning (message template, never contains values) |
|---|---|---|
| `Synced` | True | Copy matches source version `<rv>`. |
| `ExportMissing` | False | Export `<ns>/<name>` not found, or recreated with a different UID; last data kept. |
| `SourceMissing` | False | Export exists, its source Secret does not. |
| `SourceKeyMissing` | False | Key(s) `<k>` listed by the export are absent from the source. No partial write. |
| `SourceTypeNotShareable` | False | Source Secret type `<t>` cannot be shared. |
| `NotAConsumer` | False | Namespace `<ns>` is not a consumer of `<ns>/<name>`; contact namespace `<owner-ns>`. |
| `ConfigMapNotAllowed` | False | Owner has not allowed ConfigMap delivery. |
| `TargetNameConflict` | False | `<kind>/<name>` exists and is not managed by this import; set `adoptExisting` to take it over. |
| `QuotaExceeded` | False | ResourceQuota in this namespace rejected the write. |
| `WriteFailed` | False | Other API error; HTTP code and reason, no body. |
| `PeerNotRegistered` | False | `SharingPeer/<id>` was deleted after creation. |
| `RemoteDNSFailure`, `RemoteConnectionRefused`, `RemoteTLSVerificationFailed`, `RemoteRedirectRefused`, `RemoteUnauthenticated`, `RemoteForbidden`, `RemoteExportNotFound`, `RemoteTimeout`, `RemoteUnavailable` | False | Categorized remote failure (FR-036). `RemoteForbidden` covers "not a consumer" at the peer. |

### SecretImport state transitions

```text
              create
                │  (status cleared; boundExportUID="")
                ▼
          ┌──────────────┐ export appears, ns listed   ┌────────┐
          │ ExportMissing│ ───────────────────────────►│ Synced │◄─┐ source change /
          └──────────────┘   bind UID (write-once)     └────────┘  │ resync / hand edit
            ▲   │ export appears,                        │  │  └────┘ (rewrite)
            │   │ ns not listed: bind UID                │  │
            │   ▼                                        │  │ ns de-listed
            │ ┌─────────────┐  owner lists ns            │  ▼
            │ │ NotAConsumer│ ──────────────────────────►│ NotAConsumer (copy kept, frozen)
            │ └─────────────┘                            │
            │                     export deleted / UID ≠ bound
            └────────────────────────────────────────────┘ (copy kept)
  Other False reasons (SourceMissing, SourceKeyMissing, TargetNameConflict, ConfigMapNotAllowed,
  QuotaExceeded, Remote*) are entered from any bound state and left on the next successful sync.
  delete import → GC deletes the copy via ownerReference (FR-022).
```

## SharingPeer (cluster-scoped)

| Field | Type | Req | Notes |
|---|---|---|---|
| `metadata.name` | string | yes | Peer cluster ID, DNS label, ≤ 63 chars. |
| `spec.endpoints` | []string | yes | 1–3 absolute `https://host[:port]` URLs, no path/query/userinfo. Defines the registered hosts for redirects (FR-034). |
| `spec.caBundle` | []byte | yes | PEM, ≥ 1 certificate, ≤ 64 KiB. |
| `status` | — | | None in alpha. |

Derived identity: the peer's controller is accepted only as user `sharing.k8s.io:peer:<metadata.name>` in group `sharing.k8s.io:peers` (research R8). Writes restricted to `cluster-admin` (no aggregation).

## SecretExportFetch (subresource body, not persisted)

`POST .../secretexports/{name}/fetch`

| Field | Type | Notes |
|---|---|---|
| `spec.consumerNamespace` | string | Namespace in the calling cluster; must be listed under `remoteConsumers[clusterID]`. |
| `spec.representation` | enum `Secret`/`ConfigMap` | `ConfigMap` refused unless `allowConfigMapDelivery`. |
| `status.exportUID` | types.UID | Used by the caller as `boundExportUID`. |
| `status.sourceResourceVersion` | string | |
| `status.type` | core SecretType | Source type, so the consumer copy has the same type. |
| `status.data` | map[string][]byte | Rendered key set after `spec.keys` filtering; key mapping is applied by the consumer. |

## Managed copy (core Secret or ConfigMap in consumer namespace)

| Aspect | Import copy | Push copy |
|---|---|---|
| Name | `SecretImport.spec.targetName` | `SecretExport.spec.push.targetName` |
| Ownership marker | `ownerReferences[controller=true]` → SecretImport | annotations `sharing.k8s.io/managed-by-export: <ns>/<name>`, `sharing.k8s.io/managed-by-export-uid: <uid>` |
| Ownership proof | `SecretImport.status.target.uid == copy.uid` | `SecretExport.status.consumers[...].targetUID == copy.uid` |
| Label | `sharing.k8s.io/managed: "true"` (discoverability only, never trusted) | same |
| Type | source type (Secret); n/a (ConfigMap) | same |
| Data | rendered keys; ConfigMap: UTF-8 → `data`, else `binaryData` (FR-011) | same |
| Source labels/annotations | never copied (FR-029) | never copied |
| Deleted by controller | never (GC via ownerRef on import delete) | never |

## Namespace-level markers

| Marker | Kind | Set by | Meaning |
|---|---|---|---|
| `sharing.k8s.io/accept-push: "true"` | Namespace label | namespace owner / template | Namespace accepts push copies (FR-006). |
| `sharing.k8s.io/adopt-by-export: <ns>/<name>` | Annotation on an existing Secret/ConfigMap | consumer namespace owner / platform team | That push export may adopt this object in place (FR-025a). Ignored in excluded namespaces. |

## Controller configuration (`SecretSharingControllerConfiguration`)

| Field | Default | Flag |
|---|---|---|
| `ConcurrentSyncs` | 20 | `--concurrent-secret-sharing-syncs` |
| `ExcludedNamespaces` | `kube-system,kube-public,kube-node-lease` | `--secret-sharing-excluded-namespaces` |
| `RemoteSyncPeriod` | 60s | `--secret-sharing-remote-sync-period` |
| `ResyncPeriod` | 10m | `--secret-sharing-resync-period` |
| `ClusterID` | `""` (remote disabled) | `--secret-sharing-cluster-id` |
| `KubeAPIQPS` / `KubeAPIBurst` | 200 / 400 | `--secret-sharing-kube-api-qps` / `-burst` |

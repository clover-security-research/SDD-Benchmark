# Data Model: Cross-Namespace Secret Sharing

API group `sharing.k8s.io`, version `v1alpha1`. Versioned types in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`, internal types in `pkg/apis/sharing/types.go`. Decisions referenced as R*n* are in [research.md](./research.md).

## SecretExport (namespaced)

Subresources: `status`, `peerdata` (read-only, see [contracts/peer-data-endpoint.md](./contracts/peer-data-endpoint.md)).

### spec

| Field | Type | Default | Rules |
|---|---|---|---|
| `secretName` | string | required | DNS subdomain. Always resolved in the export's own namespace; there is no namespace field (FR-001). |
| `keys` | []string | all keys | Optional subset; unique; valid Secret keys; max 256 (FR-002). |
| `consumers.namespaces` | []string | empty | DNS labels; unique; max 5,000. Need not exist (FR-003). |
| `consumers.namespaceSelector` | *LabelSelector | nil | nil selects nothing; `{}` selects every non-excluded namespace. |
| `remoteConsumers` | []RemoteConsumer | empty | List-map keyed by `clusterID`; max 64. |
| `remoteConsumers[].clusterID` | string | required | DNS subdomain; must not contain `*`. |
| `remoteConsumers[].namespaces` | []string | required, min 1 | DNS labels, unique, no wildcards (FR-006). |
| `distribution` | enum `Pull`/`Push` | `Pull` | `Push` needs the `push` verb (R4). |
| `push.targetName` | string | `secretName` | DNS subdomain. Only valid with `Push`. |
| `push.representation` | enum `Secret`/`ConfigMap` | `Secret` | `ConfigMap` requires `allowConfigMap: true`. Only valid with `Push`. |
| `allowConfigMap` | bool | `false` | Owner's permission for ConfigMap materialization (FR-007). |

Create/update preconditions enforced outside validation: requester may `get` the Secret; requester holds `push` when the result is a Push export (R4); the Secret is not a ServiceAccount token Secret (R5, re-checked by the controller).

### status (controller only)

| Field | Type | Notes |
|---|---|---|
| `conditions` | []metav1.Condition | `Ready` (reasons `SourceAvailable`, `SourceSecretMissing`, `SourceNotExportable`), `ConsumersTruncated`. |
| `sourceVersion` | string | `resourceVersion` of the source Secret last observed. |
| `consumers` | []ConsumerStatus | List-map keyed by `namespace`; max 5,000 (FR-008). |
| `consumers[].namespace` | string | |
| `consumers[].mode` | enum `Import`/`Push` | |
| `consumers[].listed` | bool | Result of the entitlement check at the last sync. |
| `consumers[].lastSyncTime` | *metav1.Time | Last time data was delivered. |
| `consumers[].reason` | string | Empty when healthy; for push: `TargetConflict`, `TargetImmutable`, `TargetWriteRejected`, `NotAccepting`. |
| `consumers[].targetUID` | types.UID | Push only: UID of the copy this export manages in that namespace. This is the ownership record (R7). |
| `consumers[].adopted` | bool | Push only. |

Remote consumers do not appear in status; the serving cluster keeps no per-peer state.

## SecretImport (namespaced)

Subresource: `status`. Finalizer: `sharing.k8s.io/import-cleanup`.

### spec

| Field | Type | Default | Rules |
|---|---|---|---|
| `exportRef.namespace` | string | required | **Immutable.** |
| `exportRef.name` | string | required | **Immutable.** |
| `source.clusterID` | string | empty (local) | **Immutable**, including empty to set and set to empty. DNS subdomain. Must name an existing `SecretSharingPeer` at admission (FR-032). No URL or CA field exists. |
| `targetName` | string | the import's `metadata.name` | DNS subdomain. Mutable; re-validated. |
| `representation` | enum `Secret`/`ConfigMap` | `Secret` | Mutable; `ConfigMap` requires the export's `allowConfigMap`. |
| `keyMapping` | []KeyMapping `{from, to}` | none | Rename only. `from` unique; `to` unique across the resulting key set; each `from` must be a key the export shares (checked at admission for local imports, at sync always). With a mapping present only mapped keys are copied (US1 scenario 4). |

### status (controller only)

| Field | Type | Notes |
|---|---|---|
| `conditions` | []metav1.Condition | `Synced`; reason from the fixed set in [contracts/status-events-metrics.md](./contracts/status-events-metrics.md). |
| `boundExportUID` | types.UID | Set once at first successful sync; any later change is refused by status validation (R6). |
| `lastSyncTime` | *metav1.Time | |
| `sourceVersion` | string | Source Secret `resourceVersion`; never a content hash (R11). |
| `target.kind` | enum `Secret`/`ConfigMap` | |
| `target.name` | string | |
| `target.uid` | types.UID | Ownership record (R7). |
| `target.adopted` | bool | Decides delete versus release on import deletion. |

### State transitions (`Synced` condition)

```text
(created, admitted) ──first sync ok──▶ True/Synced  [boundExportUID set, target recorded]
True/Synced ──delisted / excluded────▶ False/NotAConsumer      (copy kept, not updated)
False/NotAConsumer ──listed again────▶ True/Synced             (same import, same binding)
any ──export gone or UID differs─────▶ False/ExportMissing     (terminal for this import; copy kept)
any ──source Secret gone─────────────▶ False/SourceSecretMissing
any ──allowConfigMap withdrawn───────▶ False/RepresentationNotPermitted
any ──name taken, no approval────────▶ False/TargetConflict
remote ──peer object deleted─────────▶ False/PeerNotConfigured
remote ──transport/5xx───────────────▶ False/RemoteUnavailable
remote ──401/403─────────────────────▶ False/PeerRefusedCredentials
deletionTimestamp set ──▶ created copy deleted | adopted copy released ──▶ finalizer removed
```

In every `False` state the existing copy keeps its last data.

## SecretSharingPeer (cluster-scoped)

`metadata.name` is the cluster ID used in `SecretImport.spec.source.clusterID`, in `SecretExport.spec.remoteConsumers[].clusterID`, and (on the serving side) as the value the operator maps into the peer's `sharing.k8s.io/cluster-id` extra.

| Field | Type | Rules |
|---|---|---|
| `spec.endpoints` | []string | 1 to 8; `https` URLs with host and optional port and path prefix; no userinfo, query or fragment; unique. The only addresses the controller will contact or follow redirects to for this peer (FR-033). |
| `spec.caBundle` | []byte | Required; PEM; at least one CA certificate. The only roots used for this peer. |
| `spec.audience` | string | Optional; default `sharing.k8s.io/peer/<name>`. Must match what the peer's authenticator requires. |

No status in alpha. A peer object is needed on both sides: on the requesting side to reach the peer, on the serving side to accept its requests (`endpoints` may then point at the peer's API server even if this cluster imports nothing from it).

## SecretSharingConfiguration (cluster-scoped singleton)

Validation requires `metadata.name == "cluster"`.

| Field | Type | Rules |
|---|---|---|
| `spec.excludedNamespaces` | []string | DNS labels; unique; max 1,024. Replaces the default set (`kube-system`, `kube-public`, `kube-node-lease`) when the object exists (FR-018, FR-050). |

## SecretExportPeerData (not stored)

Response body of the `peerdata` subresource. Fields in [contracts/peer-data-endpoint.md](./contracts/peer-data-endpoint.md).

## Materialized copy (existing kinds: `Secret`, `ConfigMap`)

| Marker | Where | Meaning |
|---|---|---|
| `sharing.k8s.io/managed-by: secret-sharing-controller` | label | Informational (FR-025). Never used as evidence. |
| `sharing.k8s.io/owner: SecretImport/<uid>` or `SecretExport/<uid>` | annotation | Set at creation; used only to recover from a crash between create and status write (R7). |
| `sharing.k8s.io/orphaned: "true"` | label | Pushed copy no longer maintained (FR-021). |
| `sharing.k8s.io/adopt-by: SecretImport/<name>` or `SecretExport/<namespace>/<name>` | annotation | Takeover approval, set by a human on a pre-existing object; removed on adoption (FR-024). |

Content rules:

- As a Secret: `type` equals the source's type (FR-028); `data` is the shared key set after the export's `keys` filter and the import's `keyMapping`.
- As a ConfigMap: valid UTF-8 values go to `data`, everything else to `binaryData`, byte-identical (US5 scenario 4).
- Labels and annotations of the source Secret are not copied.

## Namespace (existing kind)

| Marker | Meaning |
|---|---|
| label `sharing.k8s.io/accept-push: "true"` | Namespace opts in to pushed copies (FR-020). |

## Relationships

```text
Secret ◀──secretName── SecretExport ──consumers──▶ Namespace(s) ∖ SecretSharingConfiguration.excludedNamespaces
                           ▲    └──remoteConsumers──▶ (clusterID, namespace) ── clusterID names a SecretSharingPeer
                           │
        exportRef + status.boundExportUID
                           │
                     SecretImport ──status.target.uid──▶ Secret | ConfigMap (copy)
                           └──source.clusterID──▶ SecretSharingPeer
```

# Data Model: Cross-Namespace Secret Sharing

Group/version `sharing.k8s.io/v1alpha1`. Field names are a proposal; the wire contract is in [contracts/sharing.k8s.io-v1alpha1.md](./contracts/sharing.k8s.io-v1alpha1.md).

## SecretExport (namespaced)

| Field | Type | Rules |
|-------|------|-------|
| `spec.secretName` | string | Required; DNS subdomain; Secret must be in the export's namespace (FR-001). Immutable. |
| `spec.keys` | []string | Optional; each a valid Secret key; unique; empty means all keys. |
| `spec.consumers.namespaces` | []string | Optional; DNS labels; unique; max 1000. |
| `spec.consumers.selector` | LabelSelector | Optional. Empty selector (`{}`) matches all namespaces except the excluded set (FR-002). Absent means no selector match. |
| `spec.mode` | `Pull`\|`Push` | Default `Pull` (FR-003). Setting `Push` needs the `push` verb (FR-021). |
| `spec.push.targetName` | string | Push only; default `spec.secretName`. |
| `spec.push.as` | `Secret`\|`ConfigMap` | Push only; default `Secret` (FR-007). |
| `spec.remote[]` | `{clusterID, namespaces[]}` | Peer cluster IDs, each with importing namespaces (FR-004). `clusterID` unique in list. |
| `status.consumers[]` | `{namespace, lastSyncTime, listed}` | At most 500 entries (research R10). |
| `status.consumerCount`, `status.unlistedCount` | int32 | Totals. |
| `status.truncated` | bool | True when `consumers` was cut. |
| `status.conditions[]` | Condition | `Ready`, `Conflict` (push conflicts, FR-014), `PushAuthorized`. |

Validation: `Push`-only fields rejected under `Pull`; `remote` entries need non-empty namespaces; combined size bounded.

## SecretImport (namespaced)

| Field | Type | Rules |
|-------|------|-------|
| `spec.exportRef` | `{namespace, name, uid}` | Local source. `uid` set by admission on create; whole `exportRef` immutable (FR-011). Mutually exclusive with `spec.remote`. |
| `spec.remote` | `{clusterID, server, exportNamespace, exportName, caBundle}` | Peer source (FR-008). `server` must be `https`. Immutable. Controller only contacts a registered peer matching `clusterID` and `server`. |
| `spec.target.name` | string | Required; DNS subdomain. |
| `spec.target.as` | `Secret`\|`ConfigMap` | Default `Secret` (FR-007). |
| `spec.keyMapping` | map[string]string | Source key to local key; local keys unique (duplicates fail sync with the names listed). |
| `status.conditions[]` | Condition | `Synced` with reason: `Synced`, `ExportMissing`, `NotAConsumer`, `KeyMissing`, `Conflict`, `InvalidKeyMapping`, `TooLarge`, `NotText`, `RemoteUnavailable`, `PeerNotRegistered`. Message is actionable (FR-009, FR-027). |
| `status.lastSyncTime` | Time | |
| `status.sourceResourceVersion` | string | Source Secret's resourceVersion at last sync. |
| `status.targetRef` | `{kind, name}` | Object being managed. |

Finalizer: `sharing.k8s.io/cleanup`.

## Materialized object

An ordinary Secret or ConfigMap in the import's (or push target's) namespace.

| Marker | Where | Meaning |
|--------|-------|---------|
| `sharing.k8s.io/managed-by=<owner UID>` label | materialized object | Controller owns it (FR-015). |
| `sharing.k8s.io/adopt="true"` annotation | pre-existing object | Namespace owner permits takeover (FR-014). |
| `sharing.k8s.io/accept-push="true"` label | Namespace | Opt in to push (FR-003). |
| `sharing.k8s.io/push-authorized-by` annotation | SecretExport | Set by admission when a `Push` export is accepted; absent means inert. |

## Peer (operator configuration, not an API object)

`clusterID`, `url` (https), `caBundleFile`, `audience`. Loaded from the controller config file ([contracts/controller-configuration.md](./contracts/controller-configuration.md)).

## State transitions (SecretImport sync)

```text
create ──admission──▶ bound (uid set)
bound ──sync ok──▶ Synced=True
Synced ──de-listed──▶ NotAConsumer   (object kept, no writes)
NotAConsumer ──re-listed──▶ Synced=True
any ──export deleted/uid mismatch──▶ ExportMissing (object kept)
any ──delete import──▶ finalizer removes managed object (adopted: unlabel only)
```

Failures other than these keep the previous object unchanged and retry on the normal period.

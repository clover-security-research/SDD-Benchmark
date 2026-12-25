# Data Model: Cross-Namespace Secret Sharing

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **API contract**: [contracts/sharing-api.md](./contracts/sharing-api.md)

Entities are taken from spec.md "Key Entities". Field names are the proposed API names; final casing follows Kubernetes JSON conventions.

## SecretExport (`sharing.k8s.io/v1alpha1`, namespaced, owner side)

| Field | Type | Required | Rules |
|---|---|---|---|
| `metadata.name` | string | yes | DNS subdomain |
| `spec.secretName` | string | yes | Name of a Secret in the export's own namespace (FR-001). Must exist for sync, not for create. |
| `spec.keys` | []string | no | Unique, valid key names. Absent means all keys (FR-002). |
| `spec.consumers.namespaces` | []string | no | DNS labels, unique (FR-003) |
| `spec.consumers.selector` | *LabelSelector | no | Nil means no selector grant. Non-nil empty means all namespaces outside the excluded set (research §4). |
| `spec.consumers.peers` | []PeerGrant | no | `clusterID` plus `namespaces []string`. Unique cluster IDs. Used in phase F only (FR-008). |
| `spec.distribution` | enum `Pull` \| `Push` | no | Default `Pull` (FR-005) |
| `spec.push.targetName` | string | when `Push` | DNS subdomain. Default is `spec.secretName` (FR-006). |
| `spec.push.as` | enum `Secret` \| `ConfigMap` | when `Push` | Default `Secret` (FR-007) |
| `spec.bootstrapWindow` | enum `Enabled` \| `Disabled` | no | Default `Enabled`. `Disabled` is the owner's opt-out (FR-046). |
| `status.consumers` | []ConsumerEntry | output | One entry per consuming namespace or remote cluster (FR-009) |
| `status.conditions` | []Condition | output | `Ready`, reason `SourceMissing` when the Secret is gone |

**Validation**
- `spec.push` must be set when `distribution` is `Push` and must be unset for `Pull`.
- `spec.keys` and `spec.push.as: ConfigMap` together do not change validation. Text-only is checked at sync time (FR-030), because the Secret's values are not visible to validation.
- An update that changes `spec.consumers` is allowed only for the export's owner. Consumers are not authorized to edit it (User Story 2, scenario 5; SC-005). This follows from RBAC: the export is in the owner's namespace.

**State**
- Export exists, source exists: consumers sync.
- Export exists, source missing: `Ready=False`, reason `SourceMissing`. Consumers keep last values (User Story 4, scenario 3).
- Export deleted: imports report `ExportMissing`; push copies remain (FR-022).

## ConsumerEntry (export status row)

| Field | Type | Rules |
|---|---|---|
| `namespace` | string | Consuming namespace |
| `cluster` | string | Omitted for local consumers; set for peer clusters (FR-008) |
| `lastSyncTime` | time | Time of last successful sync (FR-009) |
| `listed` | bool | Still on the owner's list (FR-009, FR-021) |

Consumer entries are kept for namespaces that were listed or have a copy, so removal from the list shows as `listed: false` rather than disappearing (User Story 2, scenario 4).

## SecretImport (`sharing.k8s.io/v1alpha1`, namespaced, consumer side)

| Field | Type | Required | Rules |
|---|---|---|---|
| `metadata.name` | string | yes | DNS subdomain |
| `spec.exportRef.namespace` | string | yes | Owner namespace |
| `spec.exportRef.name` | string | yes | SecretExport name |
| `spec.targetName` | string | yes | DNS subdomain. Unique per consuming namespace (FR-025, Conflict on clash). |
| `spec.as` | enum `Secret` \| `ConfigMap` | no | Default `Secret` (FR-012) |
| `spec.keyMapping` | []KeyRename | no | `{from, to}`. `from` must be a shared key. `to` values unique after rename. Rename-only (no templating, spec assumption). |
| `spec.source.cluster` | string | no | Set for remote imports only (phase F). Address and CA are operator-owned, not in this object (research §13). |
| `status.conditions` | []Condition | output | Type `Synced`; reasons per FR-042 |
| `status.lastSyncTime` | time | output | FR-014 |
| `status.sourceResourceVersion` | string | output | Source Secret resource version observed (FR-014) |
| `status.bootstrapWindowUsed` | bool | output | True when created under the bootstrap window (FR-047) |

**Validation (create time, admission)**
- Export must exist. Failure: reject, message names the export (FR-013, Edge Cases).
- Namespace must be allowed (listed, selector-matched, bootstrap window open, not excluded). Failure: reject with `NotAConsumer`, message names the export and namespace (SC-003).
- `targetName` must not clash with a managed object of another owner in the namespace. This check is in the controller, not admission, because the local object may be created after the import. Failure: `Conflict` condition.

**Validation (object, static)**
- `spec.keyMapping.from` values duplicated: reject.
- Renamed keys produce duplicate `to` values: reject.
- `spec.source` present without phase F enabled: reject with a message naming the feature gate.

**State machine (per import)**

```text
Created ──admission ok──> Pending
Pending ──export ok, keys ok, target free──> Synced (reason Synced | Adopted)
Synced ──source change──> Synced (new sourceResourceVersion)
Synced ──export deleted──> ExportMissing (keeps values)
Synced ──namespace unlisted──> Synced (export status listed: false; values kept)
Synced ──export recreated, namespace still allowed──> Synced (rebinds)
Synced ──export recreated, namespace not allowed──> NotAConsumer (keeps values)
Any ──key missing──> KeyMissing (keeps values, names the key)
Any ──target managed by other owner──> Conflict
Any ──remote fails──> RemoteUnavailable (phase F)
Any ──delete──> Released or Deleted (finalizer; research §8)
```

Rules that keep this state machine safe:
- Failures never write a partial copy (FR-029, FR-030).
- Failures never delete the last good values (User Story 4).

## Local copy (Secret or ConfigMap, consumer namespace)

| Field | Rules |
|---|---|
| `metadata.name` | Import `spec.targetName`, or export `spec.push.targetName` |
| `metadata.labels["sharing.k8s.io/managed"]` | `"true"` when managed by sharing (research §7) |
| `metadata.annotations["sharing.k8s.io/source"]` | `<kind>/<namespace>/<name>/<uid>` of the owning object |
| `type` (Secret) | Same as the source Secret (spec assumption). If the filtered key set does not satisfy the type's required keys, the write fails with a condition, not an invalid object. |
| `data` / `binaryData` | Shared keys after filter and rename. ConfigMap representation is text only (FR-030). |

**Ownership**
- Created by sharing: deleted when the importing object is deleted (research §8).
- Adopted (a pre-existing unmanaged object): released on delete. Managed label and annotation are removed, data is kept (FR-023, FR-024).
- Push copies: never deleted by sharing (FR-027).

## Peer cluster (phase F, operator configuration)

Not an API object in v1alpha1. Held in operator-supplied configuration that maps a cluster ID to an address, a CA bundle, and a cluster identity (FR-015, FR-032). Consumers reference it by `cluster` ID only.

## Relationships

- SecretExport 1 ── many SecretImport (by exportRef, across namespaces)
- SecretExport 1 ── many push copies (by consumer selection and accept-push label)
- SecretImport 1 ── 1 local copy (by targetName)
- SecretExport 1 ── many ConsumerEntry (status)

## Validation rules traced to spec

| Rule | Source |
|---|---|
| Export is in the owner's namespace and names a Secret there | FR-001 |
| Key filter applied before rename | FR-011 |
| Excluded namespaces never match | FR-004 |
| Empty selector matches all outside excluded set | FR-003, US2-2 |
| Removal from list keeps copies | FR-021, FR-027 |
| Bootstrap window creation-only, opt-out per export | FR-045 to FR-047 |
| Managed marker and adoption rules | FR-023 to FR-025 |

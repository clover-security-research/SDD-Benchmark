# Data Model: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

API group `sharing.k8s.io`, version `v1alpha1`, both kinds namespaced, both with a `status` subresource. Go field names follow API conventions; JSON names shown in parentheses where they differ only by case are omitted. Wire-level schemas are in [contracts/sharing.k8s.io-v1alpha1.md](./contracts/sharing.k8s.io-v1alpha1.md).

Shared enums:

| Type | Values | Default |
|---|---|---|
| `Distribution` | `Pull`, `Push` | `Pull` |
| `Representation` | `Secret`, `ConfigMap` | `Secret` |
| `SyncReason` (import condition reasons) | `Synced`, `ExportMissing`, `SourceMissing`, `NotAConsumer`, `AwaitingConsumerGrant`, `KeyMissing`, `TargetConflict`, `InvalidRepresentation`, `TooLarge`, `RemoteUnavailable`, `RemoteRejected` | — |

Common limits (validation constants in `pkg/apis/sharing/validation`): max 256 keys, 256 key mappings, 256 explicit namespaces, 16 remote clusters × 256 namespaces each, 10,000 status consumers (R11).

---

## 1. SecretExport

Lives in the namespace that owns the source Secret.

### Spec (`SecretExportSpec`)

| Field | Type | Req | Default | Mutable | Validation |
|---|---|---|---|---|---|
| `secretName` | string | yes | — | yes (re-runs FR-003/FR-010 checks) | DNS-1123 subdomain |
| `keys` | []string, `listType=set` | no | empty = all keys | yes | each a valid Secret key (`IsConfigMapKey`), ≤256 |
| `consumers` | `SecretExportConsumers` | yes | — | yes | at least one of `namespaces`, `namespaceSelector`, `remote` set |
| `distribution` | `Distribution` | no | `Pull` | yes (Push requires `push` verb, FR-005) | enum |
| `push` | `*PushTarget` | iff `distribution=Push` | — | yes | forbidden when `Pull` |
| `allowedRepresentations` | []`Representation`, `listType=set` | no | `[Secret]` | yes | must contain `Secret`; values enum |

`SecretExportConsumers`:

| Field | Type | Notes |
|---|---|---|
| `namespaces` | []string, `listType=set` | DNS-1123 labels, ≤256 |
| `namespaceSelector` | `*metav1.LabelSelector` | `nil` = none; `{}` = all non-excluded namespaces (FR-002) |
| `remote` | []`RemoteConsumer`, `listType=map`, key `clusterID` | ≤16; rejected when `distribution=Push` (Push is local only) |

`RemoteConsumer`: `clusterID` (string, required, DNS-1123 label, ≤63), `namespaces` ([]string, `listType=set`, required, ≥1).

`PushTarget`: `targetName` (string, default `spec.secretName`, DNS-1123 subdomain), `representation` (`Representation`, default `Secret`; `ConfigMap` requires it to be in `allowedRepresentations`).

### Status (`SecretExportStatus`)

| Field | Type | Notes |
|---|---|---|
| `observedGeneration` | int64 | |
| `conditions` | []`metav1.Condition`, `listType=map` key `type` | `SourceAvailable` (reasons `Available`, `SourceMissing`, `UnsupportedSecretType`, `KeyMissing`), `ConsumersTruncated` |
| `consumers` | []`ConsumerStatus`, `listType=map` key `namespace` | local consumers, sorted, ≤10,000 |
| `remoteConsumers` | []`RemoteConsumerStatus`, `listType=map` keys `clusterID`,`namespace` | |

`ConsumerStatus`: `namespace` (required), `listed` (bool, required: currently authorized), `mode` (`Pull`|`Push`), `lastSyncTime` (`*metav1.Time`), `sourceResourceVersion` (string), `problem` (`*ConsumerProblem`).
`RemoteConsumerStatus`: `clusterID`, `namespace`, `listed`, `lastSyncTime`, `sourceResourceVersion` (written by the fetch handler, R11).
`ConsumerProblem`: `reason` (`TargetConflict` | `InvalidRepresentation` | `TooLarge` | `KeyMissing`), `message` (controller-authored, ≤1024 chars, never values).

"Consuming namespace" entries include namespaces that were once consumers and are no longer authorized (`listed: false`) for as long as a materialized object or import remains there (FR-009, story 4.6 / 6.1).

### Server-side rules (strategy)

- `PrepareForCreate`: clear status, `generation=1`. `PrepareForUpdate`: keep status, bump generation on spec change.
- `Validate`/`ValidateUpdate` (in addition to field validation): FR-003 source-read authz, FR-005 `push` authz when result is Push, FR-010 SA-token type rejection (R6). The excluded set restricts consumers, not exporters; explicitly listing an excluded namespace is accepted with a warning (`namespace "kube-system" is excluded and will never receive data`).
- Status subresource: resets `spec` and metadata except labels/annotations rules per `ResetObjectMetaForStatus`.

---

## 2. SecretImport

Lives in the consuming namespace.

### Spec (`SecretImportSpec`)

| Field | Type | Req | Default | Mutable | Validation |
|---|---|---|---|---|---|
| `exportRef` | `ExportReference` | yes | — | **no** (FR-013) | |
| `peer` | string | no | empty = local | **no** | DNS-1123 label; must be a configured peer cluster ID (R8) |
| `targetName` | string | no | `exportRef.name` | **no** | DNS-1123 subdomain; not claimed by another import in this namespace for the same representation (FR-014) |
| `representation` | `Representation` | no | `Secret` | **no** | must be in export's `allowedRepresentations` (local: at create; remote: at sync) |
| `keyMappings` | []`KeyMapping`, `listType=map` key `from` | no | none | yes | `from`,`to` valid keys; no two `to` equal (FR-014, names both keys) |

`ExportReference`: `namespace` (required), `name` (required), `uid` (`types.UID`, **server-set** in `PrepareForCreate` for local imports from the export lister; any client value is overwritten; empty for remote imports).

`KeyMapping`: `from` (source key after filtering), `to` (local key).

### Status (`SecretImportStatus`)

| Field | Type | Notes |
|---|---|---|
| `observedGeneration` | int64 | |
| `conditions` | []`metav1.Condition` | `Synced` (True/False/Unknown); reason ∈ `SyncReason`; message actionable (FR-017) |
| `lastSyncTime` | `*metav1.Time` | last successful write or no-op confirmation |
| `sourceResourceVersion` | string | source Secret RV currently materialized |
| `boundExportUID` | `types.UID` | remote imports only; pinned on first successful fetch (R3) |
| `remote` | `*RemoteSyncStatus` | `lastAttemptTime`, `httpStatusCode` (int32, optional), `errorCategory` (enum `DialError`,`Timeout`,`TLSError`,`RedirectRefused`,`HTTPError`) |

### Server-side rules (strategy)

- Local import create: export must exist (else `SecretExport "payments/x" not found`); namespace must be a consumer (R7) or qualify for bootstrap (R16), and not excluded (else `namespace "billing" is not among the consumers of SecretExport payments/payments-signing-key; ask the owners of namespace "payments" to add "billing" to spec.consumers.namespaces`).
- Remote import create: `peer` must be a configured cluster ID (else `peer "eu-west" is not registered; registered peers: eu-central, us-east`).
- `targetName`+`representation` not used by another SecretImport in the namespace (lister check; race resolved by controller ownership).

### State transitions (`Synced` condition)

```text
            create (consumer)                       create (bootstrap, not consumer)
                  │                                              │
                  ▼                                              ▼
        Unknown/Pending ──sync ok──► True/Synced ◄──grant── False/AwaitingConsumerGrant
                  │                   ▲   │
                  │      fixed/resumed│   │ export deleted / UID mismatch ─► False/ExportMissing
                  │                   │   │ source deleted / SA-token type ─► False/SourceMissing
                  └──────────────────►│   │ removed from consumers / ns excluded ─► False/NotAConsumer
                                      │   │ key absent ─► False/KeyMissing
                                      │   │ foreign object at target ─► False/TargetConflict
                                      │   │ type keys missing / mapping collision ─► False/InvalidRepresentation
                                      │   │ > 1 MiB ─► False/TooLarge
                                      │   │ (remote) transport/5xx ─► False/RemoteUnavailable
                                      │   │ (remote) 401/403 ─► False/RemoteRejected
                                      └───┘ every False state retries; returns to True when the cause clears
```

In every `False` state the materialized object keeps its last synced data (FR-020, FR-021); `ExportMissing` after export recreation is terminal for that import (UID mismatch) and the message says to recreate the import.

---

## 3. Materialized object (core/v1 Secret or ConfigMap)

Not a new type; the controller writes these with:

| Metadata | Pull | Push |
|---|---|---|
| label `sharing.k8s.io/managed-by` | `secret-sharing-controller` | same |
| ownerReference | SecretImport, `controller: true` | none |
| annotation `sharing.k8s.io/export` | `<ns>/<name>` | `<ns>/<name>` |
| annotation `sharing.k8s.io/export-uid` | export UID | export UID (ownership proof) |
| annotation `sharing.k8s.io/source-resource-version` | source RV | source RV |
| `type` (Secret only) | source type | source type |

Ownership test before any write: Pull — controller ownerRef UID == import UID; Push — `export-uid` == export UID. Otherwise adopt only if `sharing.k8s.io/adopt-for` equals `secretimport/<name>` (Pull) or `secretexport/<ns>/<name>` (Push); else `TargetConflict`, untouched.

Lifecycle: created/updated by controller; deleted only by GC via the import ownerRef (Pull). Push copies and copies in revoked namespaces persist and stop updating.

---

## 4. Namespace labels (consent inputs)

| Label | Value | Effect |
|---|---|---|
| `sharing.k8s.io/accept-push` | `"true"` | namespace accepts Push exports it matches |
| `sharing.k8s.io/bootstrap-from` | exporting namespace name | bootstrap admission within 15 min of creation |

---

## 5. SecretExportFetch (virtual, subresource `secretexports/fetch`)

Not persisted. Request `spec.consumerNamespace` (DNS-1123 label, required). Response `status`: `exportUID`, `sourceResourceVersion`, `type`, `data` (map[string][]byte, filtered keys only), `allowedRepresentations`. See [contracts/fetch-subresource.md](./contracts/fetch-subresource.md).

---

## 6. SecretSharingConfiguration (operator file, `sharing.config.k8s.io/v1alpha1`)

| Field | Type | Default | Used by |
|---|---|---|---|
| `excludedNamespaces` | []string | `[kube-system, kube-public, kube-node-lease]` | KAS, KCM |
| `remoteSyncPeriod` | duration | `60s` (min `10s`, max `10m`) | KCM |
| `peers[]` | `Peer` | none | KAS (IDs only), KCM (all) |

`Peer`: `clusterID` (unique, DNS-1123 label), `server` (https URL, required), `alternateServers` ([]https URL, redirect targets), `certificateAuthority` (path) xor `certificateAuthorityData` (bytes), `tlsServerName` (optional). This cluster's own ID: `localClusterID` (required if `peers` non-empty; used to build the audience other clusters expect, R13).

Format and examples: [contracts/secret-sharing-config.md](./contracts/secret-sharing-config.md).

---

## 7. Controller component config

Added to `KubeControllerManagerConfiguration` as `SecretSharingController` (`pkg/controller/secretsharing/config`, `staging/src/k8s.io/kube-controller-manager/config/v1alpha1`):

| Field | Flag | Default |
|---|---|---|
| `ConcurrentSecretSharingSyncs` | `--concurrent-secret-sharing-syncs` | 10 |
| `APIQPS` / `APIBurst` | `--secret-sharing-api-qps` / `--secret-sharing-api-burst` | 100 / 200 |
| `ConfigFile` | `--secret-sharing-config` | "" (defaults apply) |

## Relationships

```text
Secret (source) 1 ──< SecretExport (same ns, by spec.secretName)
SecretExport 1 ──< SecretImport (any ns, by exportRef ns/name + uid)
SecretImport 1 ── 1 materialized Secret|ConfigMap (ownerRef)
SecretExport(Push) 1 ──< pushed Secret|ConfigMap (one per qualifying ns, annotation export-uid)
Peer config 1 ──< SecretImport(remote) (by spec.peer)
```

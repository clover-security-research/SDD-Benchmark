# Data Model: Cross-Namespace Secret Sharing

**Feature**: `001-secret-sharing` | **Date**: 2026-12-24 | **Inputs**: [spec.md](spec.md), [research.md](research.md)

Field names are the proposed API names under `sharing.k8s.io/v1alpha1`. The exact Go shape, JSON
tags and generated code come from `make update` after the types are written, and the types are
the source of truth for this document once they exist.

## SecretExport (namespaced, owner side)

Lives in the namespace that owns the source Secret. Only users with edit rights in that namespace
can change it (FR-004, FR-041).

| Field | Type | Rule |
|---|---|---|
| `metadata` | ObjectMeta | Standard. Name is a DNS subdomain. |
| `spec.sourceSecretName` | string | Required. Names a Secret in the same namespace (FR-001). |
| `spec.keys` | []string | Optional. When empty, every key of the source is shared (FR-002). Duplicates refused. |
| `spec.distribution` | enum `Pull` \| `Push` | Default `Pull` (FR-005). |
| `spec.pushTargetName` | string | Push only. Defaults to `sourceSecretName` (FR-017). Refused on Pull. |
| `spec.consumers.namespaces` | []string | Optional explicit namespace list. |
| `spec.consumers.namespaceSelector` | LabelSelector | Optional. Matches namespace labels. Empty selector (`{}`) matches all namespaces except excluded ones (FR-003). |
| `spec.consumers.clusters` | []PeerCluster | Optional. Each entry: `clusterID` string and `namespaces` []string (FR-033). |
| `spec.as` | enum `Secret` \| `ConfigMap` | Default `Secret` (FR-012). |
| `status.sourceReady` | Condition | False with reason `SourceMissing` when the source is absent (FR-007). |
| `status.consumers` | []ConsumerStatus | See below (FR-006). |
| `status.conditions` | []Condition | Standard. |

Validation rules:

- Consumer list is at least one of: `namespaces`, `namespaceSelector` set, or `clusters` set. An export
  with no consumers is valid but distributes nothing.
- `keys` values are valid Secret key names.
- `pushTargetName` is a valid object name, and is refused when `distribution: Pull`.
- Changing `spec.sourceSecretName` is allowed; imports stay bound to the export object, not to the
  source name.

State transitions (export):

```text
Created ──source present──▶ Active ──source deleted──▶ SourceMissing ──source recreated──▶ Active
   │                          │
   └──deleted──▶ Gone          └──deleted──▶ Gone   (bound imports keep data; they report ExportMissing)
```

## ConsumerStatus (status row on SecretExport)

| Field | Type | Meaning |
|---|---|---|
| `cluster` | string | Empty for same-cluster consumers. Otherwise the peer cluster ID. |
| `namespace` | string | Receiving namespace. |
| `lastSyncTime` | time | Last successful write or remote fetch (FR-006). |
| `listed` | bool | `false` when the namespace has an import but is no longer in the consumers (FR-022). Also `false` for bootstrap-admitted namespaces until listed (FR-021). |
| `excluded` | string | Set to the reason when the namespace is on the operator's excluded list (FR-045). |

## SecretImport (namespaced, consumer side)

Lives in the consuming namespace. Created with edit rights in that namespace (FR-041).

| Field | Type | Rule |
|---|---|---|
| `spec.export.namespace` | string | Required. Owner namespace of the export (FR-008). |
| `spec.export.name` | string | Required. Export name. |
| `spec.export.cluster` | string | Optional. Empty for same-cluster imports. Otherwise the peer cluster ID (FR-034). |
| `spec.server` | string | Required when `cluster` is set. Must be an `https` URL (FR-035). |
| `spec.caBundle` | []byte | Optional. Trust roots for the peer. Default: system roots (FR-034). |
| `spec.targetName` | string | Required. Name of the local object (FR-008). |
| `spec.as` | enum `Secret` \| `ConfigMap` | Default `Secret` (FR-012). |
| `spec.keyMapping` | []KeyRename | Optional. Each entry: `from` and `to`. Duplicate `to` values and `from` keys missing from the source are refused at creation (FR-013). |
| `status.conditions` | []Condition | Includes `Synced` (FR-027). |
| `status.lastSyncTime` | time | Last successful sync (FR-027). |
| `status.sourceVersion` | string | Source Secret `resourceVersion` at last success (research Decision 6). |
| `status.copyKind` | enum `Secret` \| `ConfigMap` | Kind written. |

Validation rules:

- `targetName` is a valid object name. Two imports in one namespace with the same `targetName` are
  refused or conflict; the second never overwrites the first (edge case).
- `keyMapping` `to` values are unique and valid key names. Each `from` must be a key the export shares
  (the source's keys filtered by the export's `keys`). The admission plugin checks this at creation
  against the source Secret it reads, so a bad mapping is refused up front (FR-013).
- `server` must be `https` when `cluster` is set (FR-035).
- `export` names an export; the bound identity is the export's UID after first sync (FR-011).

Condition reasons (`Synced` condition; FR-028):

| Reason | Status | When |
|---|---|---|
| `Synced` | True | Last sync succeeded. |
| `ExportMissing` | False | The bound export is gone or was replaced by a different UID (FR-011, FR-023). |
| `NotAConsumer` | n/a | Named in the admission refusal message only. A refused import is never created, so no object carries this reason. Delisting does not set it on existing imports (FR-022). |
| `RemoteUnavailable` | False | Dial, TLS or non-success HTTP error for a remote import. Message carries the status and up to 512 bytes of the response body (FR-039). |
| `Conflict` | False | Target name exists and is managed by another export, or is of a different kind (FR-020). |
| `SourceMissing` | False | The source Secret is absent; the copy keeps its last data (FR-025). |

## Local copy (Secret or ConfigMap in the consuming namespace)

An ordinary object of that namespace. The feature adds metadata:

| Field | Value |
|---|---|
| `metadata.annotations["sharing.k8s.io/managed-by"]` | `SecretExport/<namespace>/<name>` of the source export. |
| `metadata.annotations["sharing.k8s.io/source-uid"]` | Export UID, to detect export replacement (FR-011). |
| `metadata.finalizers` (import-owned copies only) | `sharing.k8s.io/import-cleanup` on the SecretImport; the copy has no finalizer (research Decision 5). |
| `data` / `binaryData` | ConfigMap only: valid UTF-8 values go to `data`, other values to `binaryData` (FR-014). Secret: all values go to `data`. |

Copy lifecycle:

```text
(absent) ──import sync / push──▶ Owned ──source change──▶ Owned (updated)
   │                              │
   │                              ├──source/export deleted──▶ Owned (frozen, last data; FR-023, FR-025)
   │                              ├──import deleted──▶ (absent)  (FR-024)
   │                              └──gate off──▶ Owned (frozen, no deletion; FR-043)
(name exists, unmanaged, same kind) ──push / import──▶ Adopted ──▶ Owned   (FR-019, Adopted event)
(name exists, other manager or other kind) ──▶ Conflict (no write; FR-020)
```

## PeerCluster (operator configuration, not an API object)

Held in the operator's peer file (research Decision 11).

| Field | Meaning |
|---|---|
| `clusterID` | Identity of the peer. Matched against the client-certificate identity on the serving side. |
| `serverAddress` | `https` address of the peer's apiserver (consuming side). |
| `caBundle` | Trust roots for the peer (consuming side). |
| `clientCertFile`, `clientKeyFile` | Client identity presented to the peer (consuming side). |
| `allowedNamespaces` | Not stored here: namespace listings live on each export (FR-033). |

## Relationships

- SecretExport 1 ── * SecretImport (bound by namespace, name, and UID). Deleting an export does not
  delete imports; each import reports `ExportMissing`.
- SecretExport 1 ── * Local copy (one per consumer namespace, plus push copies).
- SecretImport 1 ── 1 Local copy (the object it created or adopted).
- SecretExport * ── * PeerCluster (through `spec.consumers.clusters`).

## Excluded namespaces

Not an object. A flag on kube-controller-manager and the apiserver's admission plugin, default
`kube-system`, `kube-public`, `kube-node-lease` (FR-044).

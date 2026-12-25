# Data Model: Cross-Namespace Secret Sharing

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Field names follow Kubernetes JSON conventions (camelCase). The wire contract is in [contracts/secretsharing-api.md](./contracts/secretsharing-api.md).

## Entities

### SecretExport (`sharing.k8s.io/v1alpha1`, namespaced)

Owner-side declaration. Lives in the namespace of the source Secret.

| Field | Type | Required | Notes |
|---|---|---|---|
| `metadata.name` | string | yes | DNS subdomain. |
| `spec.secretName` | string | yes | Name of a Secret in the same namespace. Cross-namespace references are not representable (FR-001). |
| `spec.keys` | []string | no | Subset of source keys to share. Absent means all keys. |
| `spec.distribution` | enum `Pull` \| `Push` | no | Default `Pull` (FR-003). |
| `spec.consumers.namespaces` | []string | no | Explicitly listed consumer namespaces. |
| `spec.consumers.namespaceSelector` | LabelSelector pointer | no | Nil means no selector. A non-nil empty selector matches every namespace (FR-002). Consumer set is the union of explicit and selector matches. |
| `spec.remoteConsumers` | []RemoteConsumer | no | `{clusterID, namespaces[]}` (FR-007). |
| `spec.push.targetName` | string | no | Push only. Defaults to `secretName` (FR-006). |
| `spec.push.as` | enum `Secret` \| `ConfigMap` | no | Push only. Default `Secret` (FR-011). |
| `status.consumers` | []ConsumerStatus | — | Controller-written (FR-008). |
| `status.conditions` | []Condition | — | Includes a condition for explicitly listed excluded namespaces (Edge Cases). |

**Validation rules**
- `secretName` and `push.targetName` are DNS subdomains, whatever `push.as` is, because the source is always a Secret.
- `keys` entries are valid Secret data keys, no duplicates.
- `distribution: Push` requires `consumers` to be set (an explicit list, a selector, or both). `push` is rejected with `Pull`.
- `remoteConsumers[].clusterID` is a DNS label. `namespaces` non-empty per entry.
- An explicitly listed namespace that is also excluded is accepted, reported with a status condition, and never receives a copy (Edge Cases).

**Relationships**
- One export → zero or more `SecretImport` (pull, same cluster), zero or more remote imports in peer clusters, and zero or more push copies.
- One export → one source Secret (same namespace, by name).

### SecretImport (`sharing.k8s.io/v1alpha1`, namespaced)

Consumer-side declaration. Lives in the consuming namespace.

| Field | Type | Required | Notes |
|---|---|---|---|
| `metadata.name` | string | yes | DNS subdomain. |
| `spec.source.namespace` | string | local only | Namespace of the export. Required for local imports. |
| `spec.source.name` | string | yes | Export name. |
| `spec.source.clusterID` | string | no | When set, the import is remote; `source.namespace` names the peer's export namespace. |
| `spec.target.name` | string | no | Local object name. Defaults to `metadata.name`. |
| `spec.target.as` | enum `Secret` \| `ConfigMap` | no | Default `Secret` (FR-010). |
| `spec.keyMapping` | map[string]string | no | Rename-only: source key → local key (FR-009, Assumptions). |
| `status.conditions` | []Condition | — | `Synced` with reasons `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Conflict` (FR-033). |
| `status.lastSyncTime` | time | — | Updated on every successful sync, including no-op syncs (Story 2.3). |
| `status.sourceResourceVersion` | string | — | Source Secret resource version used for the last sync (FR-032). |

**Validation rules**
- `source.clusterID` set ⇒ `target.as` may be either; `source.namespace` required.
- `source.clusterID` unset ⇒ `source.namespace` required. A same-namespace import is allowed.
- `keyMapping` keys and values are valid Secret data keys; values unique (no two source keys renamed to the same target key).
- Create-time check (not field validation; see research §8): export must exist, namespace must be a consumer or bootstrap-covered, and not excluded.

**Relationships**
- One import → one export (local or remote).
- One import → one local copy (`target.name` in the importing namespace).

### Local copy (Secret or ConfigMap, controller-written)

Ordinary object in a consuming namespace. Created by a pull import or a push export.

| Aspect | Rule |
|---|---|
| Name | Import `target.name`, or the push `targetName`. |
| Type | Secret: source type preserved when the source is a Secret (Edge Cases). ConfigMap: no type; data entries only. |
| Data | Rendered keys: selected by `keys`, renamed by `keyMapping` (pull only). |
| Labels | `sharing.k8s.io/managed: "true"`. |
| Annotations | `sharing.k8s.io/source-namespace`, `sharing.k8s.io/source-name`, `sharing.k8s.io/source-resource-version`. |
| Owner reference | Pull: the `SecretImport` (`blockOwnerDeletion: false`). Push: none. |

**Write rules**: Writes happen only if rendered data or type differ from the existing object (FR-018). Pull never writes to an object without the managed label (FR-023). Push writes to an unmanaged object only as an adoption, which emits `Adopted`.

### Consumer (derived, not stored)

A namespace in an export's consumer set. Derived by the controller each sync.

| State | Condition | Shown in status as |
|---|---|---|
| `listed` | In explicit list, or selector matches, not excluded | `listed: true` |
| `bootstrap` | Not listed; namespace younger than 15 min with `sharing.k8s.io/bootstrap-from` = export namespace | `listed: false` (FR-024) |
| `unlisted` | Had an import or copy; no longer listed | `listed: false` (FR-019) |
| `excluded` | In the operator excluded list | Not shown as a consumer; condition on export if explicitly listed |

### Peer cluster (operator configuration, not a Kubernetes object)

| Field | Notes |
|---|---|
| `clusterID` | DNS label. Matches `remoteConsumers[].clusterID` and `source.clusterID`. |
| `server` | HTTPS base URL of the peer API server. Redirects are followed, up to 3 hops (FR-015). |
| `caBundle` | Optional trust anchor for the peer. System roots when absent (FR-015). |
| `audience` | Token audience the peer's authentication config accepts. |

## State transitions

### SecretImport `Synced` condition

```text
            create (passes creation check)
                    │
                    ▼
               ┌─────────┐   local source present, target free or managed
               │ Pending │ ─────────────────────────────────────────────┐
               └─────────┘                                              ▼
                    │ export missing     ┌──────────────┐  source changes  ┌────────────┐
                    ├──────────────────► │ ExportMissing │ ◄──────────────► │ Synced=True │
                    │ not a consumer     └──────────────┘  export restored  └────────────┘
                    ├──────────────────► NotAConsumer          │
                    │ target unmanaged   Conflict              │ peer error (remote)
                    ├──────────────────► (pull only)           ▼
                    │ peer unreachable   RemoteUnavailable ◄──┘ (recovers on next sync)
                    └──────────────────►
```

- `ExportMissing` keeps the last synced data in the local copy (FR-020).
- `NotAConsumer` and `ExportMissing` never delete a local copy (FR-019, FR-022).
- `RemoteUnavailable` never deletes a local copy (FR-022).
- `Conflict` leaves an unmanaged object untouched (FR-023).

### Import deletion

`SecretImport` deleted → garbage collector removes its owned pull copy (FR-021). Push copies and objects without the managed label are untouched.

### Consumer lifecycle (export status)

```text
listed ──(removed from list)──► listed:false ──(copy/import removed by team)──► gone from status
   ▲                                  │
   └──(re-added)──────────────────────┘
bootstrap window (listed:false) ──(window ends, not listed)──► listed:false stays until removed
```

## Key invariants

1. Nothing a consumer does (labels, imports, namespace creation) widens an export's receiving set beyond the owner's consumer rule (FR-005, Story 4, Edge Cases bootstrap).
2. The controller never deletes an object it did not create, and never adopts an object in pull mode.
3. A local copy's data is a pure function of (source data at `sourceResourceVersion`, `keys`, `keyMapping`, `as`).
4. Secret values never appear in status, events, metrics, or error messages (FR-029, FR-034, FR-036).

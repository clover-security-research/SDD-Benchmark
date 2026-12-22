# Data Model: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

API group `sharing.k8s.io`, version `v1alpha1`. External types live in `staging/src/k8s.io/api/sharing/v1alpha1/types.go`; internal types in `pkg/apis/sharing/types.go`. Field-level wire contract: [contracts/sharing-v1alpha1-api.md](./contracts/sharing-v1alpha1-api.md).

## Entity overview

```text
PeerCluster (cluster-scoped, operator)
      ▲ referenced by cluster ID
      │
SecretImport (ns: consumer) ──binds (UID, immutable)──► SecretExport (ns: owner) ──names──► Secret (ns: owner, source)
      │ owns (ownerReference + owner annotation)                │ owns (owner annotation) [Push]
      ▼                                                         ▼
Materialized Secret/ConfigMap (ns: consumer)        Materialized Secret/ConfigMap (ns: each opted-in namespace)
```

---

## 1. SecretExport (namespaced)

Lives in the source Secret's namespace. Subresources: `status`, `fetch` (create-only, peer clusters).

### Spec

| Field | Type | Default | Rules |
|---|---|---|---|
| `secretName` | string | — (required) | DNS-1123 subdomain; Secret in the same namespace. Requesting user must be authorized to `get` it on create/update (FR-003). Must not be type `kubernetes.io/service-account-token` (FR-009). Immutable. |
| `keys` | []string (set) | empty = all keys | Each a valid Secret key; ≤ 256 entries. |
| `consumers.namespaces` | []string (set) | — | DNS-1123 labels; ≤ 1,000. May include excluded namespaces (pull only). |
| `consumers.namespaceSelector` | `*metav1.LabelSelector` | nil = none | `{}` = all namespaces except operator-excluded set. Never matches excluded namespaces. |
| `remoteConsumers` | []`RemoteConsumer` (map, key `cluster`) | — | ≤ 100. |
| `remoteConsumers[].cluster` | string | — (required) | DNS-1123 label; the calling cluster ID as authenticated by this cluster (see contracts/peer-fetch.md). |
| `remoteConsumers[].namespaces` | []string (set) | — (required, ≥1) | DNS-1123 labels. |
| `distribution` | enum `Pull`\|`Push` | `Pull` | `Push` set or kept requires verb `push` on `secretexports` (FR-004). |
| `pushTarget.name` | string | `secretName` | Required struct when `distribution=Push`; forbidden otherwise. DNS-1123 subdomain. |
| `pushTarget.representation` | enum `Secret`\|`ConfigMap` | `Secret` | `ConfigMap` requires `allowConfigMapRepresentation=true` (FR-007). |
| `allowConfigMapRepresentation` | bool | `false` | Owner consent to lower protection level. |

At least one of `consumers.namespaces`, `consumers.namespaceSelector`, `remoteConsumers` must be set (an export with no consumers is rejected as useless).

### Status

| Field | Type | Notes |
|---|---|---|
| `observedGeneration` | int64 | |
| `consumers` | []`ConsumerStatus` (map, keys `cluster`,`namespace`) | ≤ 5,000; FR-008. |
| `consumers[].cluster` | string | empty = local cluster. |
| `consumers[].namespace` | string | |
| `consumers[].mode` | enum `Import`\|`Push` | |
| `consumers[].listed` | bool | false once de-listed (FR-018). |
| `consumers[].lastSyncTime` | `metav1.Time` | |
| `consumers[].conflict` | string, optional | `TargetConflict` when present. |
| `consumersTruncated` | bool | true if > 5,000 consumers. |
| `conditions` | []`metav1.Condition` | `Ready` (export valid, source present, shareable type). |

### Consumer membership function

`isConsumer(export, cluster, ns, nsLabels, excluded)`:
- local (`cluster==""`): `ns ∈ consumers.namespaces` **or** (`ns ∉ excluded` **and** `namespaceSelector` matches `nsLabels`).
- remote: `∃ rc ∈ remoteConsumers: rc.cluster==cluster ∧ ns ∈ rc.namespaces`.
- push target eligibility additionally requires `nsLabels["sharing.k8s.io/accept-push"]=="true"` and `ns ∉ excluded`, and `ns` must not be terminating.

Evaluated on every sync (FR-013).

---

## 2. SecretImport (namespaced)

Lives in the consuming namespace. Subresource: `status`.

### Spec

| Field | Type | Default | Rules |
|---|---|---|---|
| `export.namespace` | string | — (required) | DNS-1123 label. Immutable. |
| `export.name` | string | — (required) | DNS-1123 subdomain. Immutable. |
| `export.cluster` | string | empty = local | When set, must name an existing `PeerCluster` at create (FR-024). Immutable. |
| `targetName` | string | — (required) | DNS-1123 subdomain; name of the local Secret/ConfigMap. Immutable. |
| `representation` | enum `Secret`\|`ConfigMap` | `Secret` | Immutable. |
| `keyMapping` | []`KeyMapping{from,to}` (map, key `from`) | — | ≤ 256; `from`,`to` valid keys; all resulting names unique including unmapped keys; rejection names the conflicting keys. Mutable. |
| `adoptExisting` | bool | `false` | Authorizes in-place adoption of an existing same-named object in this namespace (FR-022). Mutable. |

### Status

| Field | Type | Notes |
|---|---|---|
| `observedGeneration` | int64 | |
| `boundExport` | `BoundExport{cluster, namespace, name, uid}` | Set once by the controller; immutable thereafter (status strategy). |
| `lastSyncTime` | `metav1.Time` | Time of last successful write or confirmed no-op. |
| `sourceResourceVersion` | string | Source Secret `resourceVersion` (local) or peer-reported version (remote). |
| `conditions` | []`metav1.Condition` | `Synced` condition; see reasons below. |

### `Synced` condition reasons

| Status | Reason | When |
|---|---|---|
| True | `Synced` | Copy matches rendered source. |
| True | `KeysMissing` | Synced, but selected keys absent from source; message lists key names. |
| False | `ExportMissing` | Export not found, or found with a UID ≠ `boundExport.uid`. |
| False | `SourceMissing` | Export exists, source Secret does not. |
| False | `SourceTypeNotShareable` | Source is a service-account-token Secret. |
| False | `NotAConsumer` | Namespace not a current consumer (also before first binding). |
| False | `RepresentationNotAllowed` | `ConfigMap` requested, export disallows. |
| False | `TargetConflict` | Target exists, not owned by this import, no `adoptExisting`. |
| False | `ObjectTooLarge` | Rendered object exceeds 1 MiB. |
| False | `RemoteUnauthorized` | Peer returned 401. |
| False | `RemoteUnavailable` | Dial/TLS error, redirect, 5xx, or other remote failure. |

### State transitions

```text
            create
              │
              ▼
         [Unbound] ──export missing──► Synced=False/ExportMissing ─┐
              │   ──not consumer────► Synced=False/NotAConsumer ───┤ (re-evaluated on export/ns/resync events)
              │◄───────────────────────────────────────────────────┘
              │ consumer & export present → set boundExport.uid (once)
              ▼
          [Bound] ──render OK & target free/owned/adoptable──► Synced=True
              │  ──de-listed──────────► NotAConsumer (copy kept, no writes)
              │  ──export deleted / UID changed──► ExportMissing (copy kept, never re-binds)
              │  ──source deleted─────► SourceMissing (copy kept)
              │  ──conflict───────────► TargetConflict (target untouched)
              ▼
           delete ──► GC deletes copy iff ownerReference to this import still present
```

---

## 3. PeerCluster (cluster-scoped)

Operator-managed registration of a peer cluster this cluster may fetch from. `metadata.name` is the peer's cluster ID as referenced by `SecretImport.spec.export.cluster`.

| Field | Type | Default | Rules |
|---|---|---|---|
| `metadata.name` | string | — | DNS-1123 label. |
| `spec.server` | string | — (required) | Absolute `https://` URL, no userinfo, no query/fragment. |
| `spec.caBundle` | []byte | — (required) | PEM, ≥1 certificate. |
| `status.conditions` | []`metav1.Condition` | | `Reachable` (last fetch outcome), set by the controller. |

Token audience used when calling this peer: `sharing.k8s.io/peer/<metadata.name>` (derived, not configurable, guaranteeing one audience per registration — FR-025).

---

## 4. Materialized copy (core `Secret` or `ConfigMap`, not a new type)

| Metadata | Value | Purpose |
|---|---|---|
| label `sharing.k8s.io/managed` | `"true"` | Listing/metrics only; never used for ownership decisions. |
| annotation `sharing.k8s.io/owner` | `SecretImport/<ns>/<name>/<uid>` or `SecretExport/<ns>/<name>/<uid>` | Ownership record (FR-021). |
| annotation `sharing.k8s.io/source-resource-version` | source RV | Debugging; not a value. |
| `ownerReferences` | controller ref → `SecretImport` (import-owned only) | GC on import deletion (FR-020). |

Content:
- Secret: `type` = source type if all its required keys survive rendering, else `Opaque`; `data` = rendered keys.
- ConfigMap: `data` for UTF-8 values, `binaryData` otherwise.

Ownership predicate `ownedBy(obj, owner)`: annotation equals `<Kind>/<ns>/<name>/<owner.uid>`.

Write decision for target `(ns, name)`:

| Live object | Condition | Action |
|---|---|---|
| absent | — | Create. |
| present | `ownedBy(obj, owner)` | Update if rendered differs (restores consumer edits). |
| present | import & `adoptExisting` | Adopt: update in place, set owner annotation (+ownerReference), event `Adopted`. |
| present | push & annotation `sharing.k8s.io/adopt-from == "<exportNs>/<exportName>"` | Adopt (same). |
| present | otherwise | Leave untouched; `TargetConflict`. |

Two owners for one target: the first to create/adopt holds the owner annotation; the other always sees "present, not owned" → `TargetConflict`; no flapping.

---

## 5. Namespace opt-ins (labels/annotations on existing objects)

| Key | On | Value | Meaning |
|---|---|---|---|
| `sharing.k8s.io/accept-push` | Namespace label | `"true"` | Namespace receives push exports. |
| `sharing.k8s.io/adopt-from` | Secret/ConfigMap annotation | `<ns>/<export>` | Allows that push export to adopt this object. |

# Data Model: Cross-Namespace Secret Sharing

Group `sharing.k8s.io/v1alpha1`. Field-level contract with validation lives in [contracts/api.md](contracts/api.md); this file records entities, relations and state.

## SecretExport (namespaced)

| Field | Type | Rules |
|-------|------|-------|
| `spec.secretName` | string | Required. Secret in the export's own namespace (FR-001); existence is not required at creation (edge case). |
| `spec.keys` | []string | Optional subset; unique, valid secret keys. Empty = all. |
| `spec.consumers.namespaces` | []string | Explicit namespace names, DNS labels, unique. |
| `spec.consumers.namespaceSelector` | LabelSelector | Optional; empty selector (non-nil) = all except excluded (FR-002). |
| `spec.consumers.clusters[]` | {clusterID, namespaces[]} | Remote consumers (FR-005); clusterID must be a registered peer at serve time. |
| `spec.distribution` | `Pull` (default) \| `Push` | Push requires `push` verb (FR-004). |
| `spec.push.targetName` | string | Default `spec.secretName`; only with Push. |
| `spec.push.representation` | `Secret` (default) \| `ConfigMap` | Push chooses its own form (FR-007). |
| `spec.allowConfigMap` | bool | Pull only; owner opt-in (FR-007/FR-009). |
| `status.consumers[]` | {namespace, lastSyncTime, listed, kind(Import\|Push), message} | FR-006; bounded by a list-map key on `namespace`+`kind`. |
| `status.conditions[]` | metav1.Condition | e.g. `SourceAvailable`. |

Validation: `push` block only when distribution is Push; `allowConfigMap` only when Pull; selector parses; excluded namespaces in the explicit list are accepted but surfaced in status as `ExcludedNamespace`.

## SecretImport (namespaced)

| Field | Type | Rules |
|-------|------|-------|
| `spec.exportRef.namespace/name` | string | Required for local imports. |
| `spec.exportRef.uid` | UID | Set by admission at create; immutable (FR-010, A5). |
| `spec.targetName` | string | Required; valid object name. |
| `spec.representation` | `Secret` (default) \| `ConfigMap` | ConfigMap needs `allowConfigMap` on export. |
| `spec.keyMappings[]` | {from, to} | `from` unique, `to` unique and valid key; collisions rejected (edge case). |
| `spec.remote` | {peerID, endpoint, caBundle?} | Mutually exclusive with local semantics for `exportRef` resolution; must match an operator-registered peer (FR-012). |
| `status.conditions[]` | metav1.Condition | `Synced` with reasons per R11 (FR-013). |
| `status.lastSyncTime` | Time | Last success. |
| `status.sourceResourceVersion` | string | Source Secret's resourceVersion at last sync (never data). |
| `status.observedExportGeneration` | int64 | Diagnostic. |

## Materialized copy (core Secret/ConfigMap)

- Labels: `sharing.k8s.io/managed=true`.
- Annotations: `sharing.k8s.io/owner-kind` (`SecretImport`\|`SecretExport`), `sharing.k8s.io/owner-uid`, `sharing.k8s.io/owner-ref` (`namespace/name`, informational).
- Type: Secret copies the source `type`; adoption requires equal type.

## Operator config (not API objects)

Excluded namespaces, peer registry (ID, endpoint, CA, service identity), remote sync period. See [contracts/operator-config.md](contracts/operator-config.md).

## Relationships

```text
Secret (src) <-1:1- SecretExport (same ns) <-0..N- SecretImport (bound by exportRef.uid)
SecretExport -push-> N copies (labelled namespaces)
SecretImport -1:1-> copy (Secret|ConfigMap) via owner-uid
Peer cluster -> peer endpoint -> rendered export data (read-only)
```

## State: SecretImport sync

```text
Pending -> Synced(True)
Synced -> Synced(False: SourceMissing|MissingKeys|NonTextValue|Conflict|RemoteUnavailable) [last good data kept]
Synced -> NotAConsumer | ExportMissing   [copy kept, no updates]
any failure -> Synced(True) on recovery
Import deleted -> copy deleted iff owner-uid matches
```

Export recreate changes UID, so bound imports stay `ExportMissing` until recreated (A5). Revoked state is terminal for updates until the namespace is re-listed.

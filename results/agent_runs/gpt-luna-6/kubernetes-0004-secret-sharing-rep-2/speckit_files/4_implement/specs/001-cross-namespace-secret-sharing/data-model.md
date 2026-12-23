# Data Model: Cross-Namespace Secret Sharing

The resources below are namespace-scoped objects in `sharing.k8s.io/v1alpha1`. Their status subresources contain synchronization metadata only; Secret values are never copied into these API objects.

## SecretExport

An owner's publication rule for one Secret in the export's namespace.

### Identity and ownership

- Kubernetes object identity: namespace, name, UID, resource version, labels, and annotations.
- The export owner is the user authorized by Kubernetes RBAC to create or update the export in its namespace.
- `spec.source.secretName` must resolve to a Secret in the same namespace as the export. Cross-namespace source references are invalid.

### Spec fields

| Field | Meaning and validation |
|---|---|
| `source.secretName` | Required Secret name in the export namespace. |
| `source.keys` | Omitted means all current Secret data keys. If present, it must be non-empty, unique, and each named key must exist in the source Secret at reconciliation. An explicit empty list fails clearly rather than widening to all keys. |
| `consumers.namespaces` | Optional explicit namespace names. Combined with the selector as a union. |
| `consumers.selector` | Optional namespace label selector. An empty selector matches all namespaces except configured exclusions. |
| `consumers.peerClusters[]` | Named peer cluster identity plus the explicit remote namespaces authorized to fetch. No peer namespace selector is used in alpha. |
| `delivery.mode` | `Pull` by default or `Push`. |
| `delivery.push.targetName` | Push target object name; defaults to the source Secret name. Ignored for pull mode. |
| `delivery.push.representation` | `Secret` by default, or `ConfigMap`. One target and representation apply to every push recipient. |

### Status fields

- `conditions`: current export readiness and reconciliation errors.
- `consumerStatuses[]`: consumer namespace, optional peer cluster identity, whether the consumer remains authorized/selected, and last successful synchronization time.
- `observedGeneration`: export generation last processed.
- No source values, key bytes, or complete Secret objects are stored in status.

### State and transitions

- Valid export with a readable source Secret is ready for pull or push reconciliation.
- Missing source Secret, empty explicit key selection, or invalid key selection sets a failed condition and does not publish unintended keys.
- Adding an authorized namespace allows new imports and causes eligible push targets to be reconciled.
- Removing a namespace from selection or removing its push-acceptance label marks its consumer status as no longer eligible. Existing pull imports continue to sync. Existing push targets remain unchanged and stop receiving updates.
- Deleting an export makes bound imports report the missing source and retain their last successful data. A replacement export with the same namespace/name has a different UID and does not resume those imports.

## SecretImport

A consumer's request to materialize an authorized export under a local name.

### Identity and ownership

- Kubernetes object identity: namespace, name, UID, and resource version.
- The import is created and managed by users with edit rights in its namespace.
- The import controller writes the materialized Secret or ConfigMap in the import namespace. Cross-namespace owner references are not used; management identity is recorded with labels/annotations tied to the import UID.

### Spec fields

| Field | Meaning and validation |
|---|---|
| `source.clusterID` | Omitted for a local export; required for a remote peer export. Must identify a configured peer for remote imports. |
| `source.namespace` | Required namespace containing the export. |
| `source.name` | Required export name. |
| `source.exportUID` | Set by request admission when an import is created and immutable thereafter. Prevents a same-name replacement export from silently taking over. |
| `target.name` | Required local Secret or ConfigMap name. |
| `target.representation` | `Secret` by default, or `ConfigMap`. |
| `keyMappings[]` | Optional source-to-target key renames. Every source key must be included in the export and exist in the selected data; target keys must be unique and valid for the chosen representation. No mapping can widen source key selection. |

### Status fields

- `conditions`: `Ready` and authorization/source conditions with stable reason codes and actionable messages.
- `lastSyncTime`: last successful local materialization.
- `sourceRevision`: opaque source Secret resource version or remote revision token. It identifies changes without including values.
- `observedExportUID`: the bound source identity for status diagnostics, matching the immutable admitted UID.
- Remote failure details include HTTP status and at most 512 bytes of known-safe structured reason text, or an actionable transport/TLS reason. The client drops arbitrary peer response text. Successful response bodies and secret values are never copied into status.

### State and transitions

- Admission rejects a new unauthorized import before storage. The bootstrap exception is allowed only when the consumer namespace is younger than 15 minutes and carries `sharing.k8s.io/bootstrap-from=<source namespace>`; this exception does not modify the export's consumer rules.
- Reconciliation fetches only the export-selected keys, then applies import mappings and writes the local target representation.
- A successful sync updates the target in place and advances `lastSyncTime` and `sourceRevision`.
- A failed later sync leaves the last good target in place and marks the import unsynchronized with a reason.
- If the export is missing or its UID differs from `source.exportUID`, the import reports `ExportMissing`/identity mismatch and keeps the last good target.
- Deleting the import removes only a target that still carries the controller's management identity for that import UID. An unrelated object at the same name is not deleted.

## Consumer status entry

An export's per-consumer summary keyed by peer cluster identity (if remote) and namespace.

- `namespace`: consumer namespace name.
- `clusterID`: absent for local consumers.
- `authorized`: whether the namespace currently matches the explicit list/selector or peer allow-list.
- `lastSyncTime`: most recent successful delivery/import status observed by the export controller.
- Entries that stop matching remain visible as unauthorized until their import/target is no longer tracked, as required for owner follow-up.

## Materialized Secret or ConfigMap

The normal Kubernetes object consumed by workloads in the destination namespace.

- Kind is `Secret` by default or `ConfigMap` when selected.
- Data contains only exported keys after import mapping. A ConfigMap representation accepts only valid UTF-8 values; invalid conversions fail without writing partial or unintended data.
- Secret materialization preserves the source Secret type while keeping the target mutable for future refreshes. ConfigMap materialization writes string `data` values only.
- Reconciliation updates data and feature-owned management metadata in place and preserves unrelated user metadata.
- Import deletion removes only an object whose management identity still matches that import UID. Gate disable leaves these ordinary objects untouched.

## Operator peer configuration

Controller-manager component configuration contains:

- excluded namespace names, defaulting to `kube-system`, `kube-public`, and `kube-node-lease`;
- remote refresh interval, default 60 seconds and bounded above by 60 seconds;
- peer entries keyed by stable cluster ID with HTTPS endpoint, peer-scoped trust roots, and client identity/credentials.

Trust roots and credentials are configuration inputs, not API resource fields or status values. A peer controller is trusted to assert the namespace of the actual local import represented by its request.

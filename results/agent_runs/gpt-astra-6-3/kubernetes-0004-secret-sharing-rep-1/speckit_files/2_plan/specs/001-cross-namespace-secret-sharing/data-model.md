# Sharing state

All public resources use ObjectMeta and namespace scope. UIDs identify incarnations. Resource versions are opaque strings. Times use metav1.Time.

## SecretExport

- spec.secretName references a local Secret. spec.keys is an optional nonempty unique list of valid Secret keys. Absence selects all. spec.distribution defaults to Pull or takes Push. Both fields secretName and distribution are immutable.
- spec.namespaces and spec.bootstrapNamespaces are unique namespace names. spec.namespaceSelector uses metav1.LabelSelector restricted to operator-controlled sharing.k8s.io/grant-* keys. Absent matches none, {} matches all. Named pull grants override exclusions. Exclusions suppress selector, bootstrap and every push. Bootstrap additionally requires matching bootstrap-from and age in [0,15m) by server clock.
- spec.remoteConsumers contains unique (clusterID, namespace) pairs for Pull. spec.publicKeys must equal the explicit keys set to authorize ConfigMap rendering. An edit changing that set requires matching renewed consent or clears disclosure permission.
- Push alone accepts spec.push.name (defaults to secretName) and kind (Secret by default or ConfigMap). Freeze push destination. Require public consent for ConfigMap push. Match named or selected namespaces plus accept-push=true.
- status holds observedGeneration, conditions and aggregated recipient counts. One export has many recipient records exposed by [the API](contracts/api.md).

## SecretImport

- Immutable spec contains exportRef.namespace, exportRef.name, optional peer, target.name, target.kind (default Secret) and rename (source key to output key). Validate DNS names and key syntax. Reject unknown mappings and collisions including unchanged keys when selection is known, repeat after every fetch. A peer contains clusterID, server and optional caBundle (base64 PEM). Never accept private keys.
- Server-owned binding stores consumer namespace UID, local export UID and initial grant type. Remote binding pins the first successful export UID via status CAS before target write. Reject client-supplied bindings and strip status on ordinary writes. Recreating the import requires new approval.
- status includes observedGeneration, targetUID, remoteExportUID, lastSyncTime, sourceResourceVersion and conditions keyed by type. Synced starts Unknown, becomes True after successful delivery or verified equality, False on failure. Preserve successful fields on failure. Set transition time only on change.

## Delivery lifecycle

Internal recipient records key on export UID, cluster, namespace UID and import UID (push uses export UID as delivery ID). Store namespace and import names, grant type, listed, active, target UID where local, lastSyncTime, sourceResourceVersion and conditions. No values. Recompute listed from current policy independently of successful delivery. Bootstrap starts unlisted. Local delisting retains active pulls. Lost push consent pauses delivery. Remote denial pauses immediately. Authenticated release on remote deletion is best effort. Mark silent peers stale after three advertised poll periods and retain last success since absence cannot prove deletion.

Prepare the whole payload before writing. Filter then rename, replace the entire data map, validate required type keys and core size constraints. Preserve compatible types, use Opaque for incompatible projections and reject controller-populated token types. ConfigMap requires valid UTF-8 and empty binaryData. Missing source/key, invalid mapping/text, immutable target, ownership conflict and source overlap yield distinct failures with no partial write.

Target metadata includes managed-by label and protected annotations for delivery UID, namespace UID and export UID. Require matching recorded target UID after first sync. A new object after deletion needs a fresh claim. A foreign replacement never inherits ownership. Import finalization checks identity and deletes with UID and resourceVersion preconditions, treating missing or foreign targets as complete. Export deletion retires its records and retains copies. A missing or replaced export suspends old bindings until import recreation. Namespace replacement invalidates old bindings.

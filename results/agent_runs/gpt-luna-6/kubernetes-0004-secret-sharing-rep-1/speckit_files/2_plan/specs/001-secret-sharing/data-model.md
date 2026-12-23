# Data Model: Cross-Namespace Secret Sharing

The public resources are namespaced built-in API objects in `sharing.k8s.io/v1alpha1`. API types contain declarations and status only; materialized values remain in core/v1 Secrets or ConfigMaps.

## SecretExport

Owner namespace declaration selecting a source Secret and the local or remote consumers that may receive its selected data.

### Spec fields

- `source.secretName` (required): Secret name in the export's own namespace. An export cannot name a source Secret in another namespace.
- `source.keys` (optional list): source keys to publish. Omitted or empty means all source keys. Every listed key must exist in the Secret at synchronization time; a missing key reports a failure and does not partially update a target.
- `consumers.namespaceNames` (optional list): explicit local consumer namespace names.
- `consumers.namespaceSelector` (optional `metav1.LabelSelector`): nil disables selector matching; an explicit empty selector matches all namespaces. If names and selector are both present, either rule is sufficient.
- `consumers.remoteNamespaces` (optional list): peer name plus allowed namespace names in that peer. Peer names must exist in operator-managed kube-controller-manager configuration.
- `distribution.mode` (required enum): `Pull` or `Push`.
- `distribution.push.targetName` (push only): target object name; defaults to the source Secret name.
- `distribution.push.representation` (push only): `Secret` or `ConfigMap`; defaults to `Secret`.

For push mode, a namespace must satisfy the local consumer rules, carry `sharing.k8s.io/accept-push=true`, and not match the operator-configured excluded namespace selector. Exclusion wins over all export consumer rules. Push targets are materialized in matching namespaces without a SecretImport.

### Status fields

- `observedGeneration` and source Secret resource version.
- Conditions with stable `type`, machine-readable `reason`, human-readable `message`, and transition time.
- Per-consumer summaries identifying namespace, target name/kind, last successful sync time, current consumer-rule eligibility, and synchronization condition.
- Aggregate consumer count and sync outcome summaries for operational inspection.

No source data or data-derived values are stored in status. Consumer summaries may grow with consumer count; object-size implications are an alpha scale risk to measure.

### Validation and transitions

- Source and target names use Kubernetes object-name validation. Keys use Secret key validation; push fields are required only for Push mode.
- Selector syntax is validated by standard label-selector validation. Empty selector is distinct from nil.
- A SecretExport's namespace scopes the source Secret. Its source reference and distribution mode are immutable after creation in alpha; consumers, keys, and push options may be updated.
- Missing source Secret or missing selected keys yields a failed condition; creating/fixing the source permits a later reconcile to recover.
- Deleting an export marks associated pull imports as source-missing and preserves their targets. Push targets are removed only if their export UID ownership marker matches.

## SecretImport

Consumer namespace request to materialize one export under a local name and representation.

### Spec fields

- `source.exportNamespace`, `source.exportName` (required): namespace and name of the source export.
- `source.peerName` (optional): configured peer name. Omitted means local export. A remote import must name a configured peer.
- `source.exportUID` (server-bound): local admission populates this immutable field from the source export on create. Remote import manifests provide the UID observed from the peer metadata endpoint. The field cannot change after creation.
- `target.name` (required): local Secret or ConfigMap name.
- `target.representation` (optional enum): `Secret` by default, or `ConfigMap`.
- `keyMappings` (optional list): one-to-one source-key to target-key renames. Keys not present in the export selection are rejected. Duplicate target keys are invalid.

Local admission accepts creation only if the export allows the import namespace or the namespace meets the one-time bootstrap rule. The bootstrap label is `sharing.k8s.io/bootstrap-export-namespace=<export namespace>` and the Namespace must have been created within the preceding 15 minutes. This rule permits import creation but does not change ordinary consumer eligibility or revoke an existing import when the 15-minute period expires.

### Status fields

- Conditions including `Synchronized`, `SourceMissing`, `NotAuthorized`, `TargetConflict`, `PeerUnavailable`, and `InvalidSource` as appropriate.
- Last successful synchronization time and observed source Secret resource version/export UID.
- Human-readable, value-free failure reason and message.

### Validation and transitions

- Target name and key mappings use Kubernetes key/name validation. Representation defaults to Secret.
- Source identity, target name, representation, and key mappings are immutable after creation in alpha.
- The import and its same-namespace target share lifecycle: target has an owner reference to the import. Deleting the import causes garbage collection of that target.
- Export deletion leaves the last successful target in place and marks the import as source-missing. Recreating the export under the same name does not change the import's bound UID.
- A wrong-kind target or a target controlled by another object is left untouched and reported as a conflict. A same-kind unowned target can be adopted and updated in place.

## Materialized target

Core `v1.Secret` or `v1.ConfigMap` in the consumer namespace. Data consists only of export-selected keys after import renaming. Secret targets preserve source `type` and remain mutable. ConfigMap text values use `data`, and non-UTF-8 values use `binaryData`. Metadata contains only the target name, API-required metadata, and sharing ownership markers; source labels and annotations are not copied.

For import targets, ownership is the import UID and same-namespace owner reference. For push targets, ownership is the export UID marker because the export and target are in different namespaces. The controller adopts only same-kind targets that are not controlled by another object, and updates them in place to avoid a missing-object interval.

## Peer cluster configuration

Operator configuration for each peer contains a stable peer name, HTTPS API endpoint, optional CA roots, and client authentication material referenced from protected files. Import authors may reference only a configured peer name. The peer operator is trusted to assert the consumer namespace for requests authenticated as that peer.

## Relationships

```text
SecretExport (owner namespace) ──selects──> Secret (same namespace)
       │
       ├── authorizes local consumers ──> SecretImport (consumer namespace)
       │                                      │
       │                                      └──owns──> Secret or ConfigMap target
       │
       └── authorizes peer + remote namespaces ──> remote SecretImport

SecretExport push mode ──materializes──> namespace Secret/ConfigMap targets
```

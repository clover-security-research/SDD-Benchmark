# Data Model: Cross-Namespace Secret Sharing

All persisted API resources use `secretsharing.k8s.io/v1alpha1`. `SecretExport` and `SecretImport` are namespaced. Status is served through `/status` and contains no materialized values.

## SecretExport

An offer owned by the namespace that contains the source Secret.

| Field | Meaning and validation |
|---|---|
| `metadata.namespace/name/uid/generation` | Namespace is the owner namespace. UID is the immutable identity used to prevent same-name replacement from taking over existing imports. |
| `spec.secretName` | Required name of a Secret in the same namespace. The export owner needs the normal permission to manage the source Secret. |
| `spec.keys` | Optional source-key allowlist. Omitted means all keys. Every requested key must exist before a sync can be healthy. |
| `spec.consumers.namespaces` | Optional list of exact local namespace names. |
| `spec.consumers.selector` | Optional Kubernetes label selector for local namespaces. An empty selector matches all namespaces except operator exclusions. |
| `spec.remoteConsumers[]` | Optional pairs of configured peer-cluster name and allowed remote namespace name. The cluster name must exist in operator peer configuration. |
| `spec.distribution.mode` | `Pull` or `Push`. Pull requires a consumer-created `SecretImport`; push creates/updates the configured target for matching, opted-in namespaces. |
| `spec.distribution.targetName` | Required for push; stable target object name used in each eligible local namespace. |
| `spec.distribution.targetKind` | Required for push; `Secret` or `ConfigMap`. Pull consumers choose their own local representation on `SecretImport`. |
| `status.observedGeneration` | Export generation last processed. |
| `status.conditions[]` | Standard conditions for source availability, policy validity, and readiness. Messages are bounded and must not contain Secret values. |
| `status.sourceSecretUID/resourceVersion` | Source identity and last observed revision. A changed UID after initial binding is a source replacement and must not silently rebind existing imports. |
| `status.consumers[]` | Owner-visible namespace, import/push mode, last successful sync time, and current-policy membership. Contains no values. Entries are updated in batches; implementation must bound status size and write rate for the 4,100-namespace target. |

## SecretImport

A consumer-owned request to materialize one export in its own namespace.

| Field | Meaning and validation |
|---|---|
| `metadata.namespace/name/uid/generation` | Namespace is the consuming namespace; UID is the target ownership identity. |
| `spec.exportRef.name` | Required name of a `SecretExport` in the source namespace. |
| `spec.exportRef.namespace` | Required source namespace for a local import. For a remote import, namespace is interpreted in the selected peer cluster. |
| `spec.peerCluster` | Optional configured peer name. Omitted means the local cluster. Consumers cannot specify a URL or credentials. |
| `spec.target.name` | Required local Secret or ConfigMap name to create/update. |
| `spec.target.kind` | Required `Secret` or `ConfigMap`. Only selected export keys are materialized. ConfigMap targets require every selected Secret value to be valid UTF-8. |
| `spec.keyMappings[]` | Optional one-to-one source key to target key rename list. Source and destination keys must be valid for the selected target type; duplicate source or destination keys are rejected. Values are never transformed. |
| `status.observedGeneration` | Import generation last processed. |
| `status.boundExportUID/sourceSecretUID` | Identity of the export and source Secret bound on first successful sync. A different UID at the same name is a replacement and causes a failure. |
| `status.targetRef` | Local target API kind, namespace, and name managed by this import. |
| `status.sourceRevision/lastSyncTime` | Opaque API resource version and last successful sync timestamp. No content hash derived from values is exposed. |
| `status.conditions[]` | Standard `Ready` plus stable failure reasons such as `ExportNotFound`, `SourceNotFound`, `SourceReplaced`, `KeyUnavailable`, `Unauthorized`, `PeerUnavailable`, and `PeerRedirectLimit`. Messages are actionable and value-free. |

## Namespace opt-in and exclusions

- Push opt-in is the namespace label `secretsharing.k8s.io/accept-push: "true"`.
- The operator-configured exclusion set is checked before label selectors, explicit namespace entries, and push opt-in. It defaults to `kube-system`, `kube-public`, and `kube-node-lease`.
- The bootstrap exception uses namespace annotation `secretsharing.k8s.io/bootstrap-export-namespace` containing the source namespace name. Admission permits an otherwise-unlisted import only while the consumer namespace is younger than 15 minutes and the annotation matches that source namespace. It grants no other namespace or export access.

## Shared target Secret or ConfigMap

The target lives in the importing namespace or a namespace selected for push. Its data map contains exactly the selected and renamed key/value pairs, so previously present unshared keys are removed during adoption. Reconciliation updates an existing target in place and preserves its object identity and unrelated metadata. A non-UTF-8 value cannot be represented in a ConfigMap; that sync fails without publishing a partial target. The controller sets an ownership annotation containing the relevant export UID and, for pull targets, import UID. Import deletion removes the target only if the import UID marker still matches. Source/export deletion and remote failures leave the last successful target data intact.

## Peer configuration

Peer entries are operator configuration, not namespace API objects. Extend `KubeControllerManagerConfiguration` with `secretSharingController.excludedNamespaces` and `secretSharingController.peers[]`. Each peer entry contains a stable `name`, HTTPS `server`, `caBundle`, and `credentialSecretRef` (namespace/name); the referenced Secret contains a bounded bearer token in its `token` key. On the source cluster, the authenticated identity maps to a configured peer name. The peer checks that identity and the requested consumer namespace against its `SecretExport.spec.remoteConsumers` policy. Credentials are never stored in `SecretImport`.


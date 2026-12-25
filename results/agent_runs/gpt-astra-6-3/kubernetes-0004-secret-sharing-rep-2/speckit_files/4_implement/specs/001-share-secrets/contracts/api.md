# sharing.k8s.io/v1alpha1

Under /apis/sharing.k8s.io/v1alpha1/namespaces/{namespace}, serve secretexports and secretimports with standard Kubernetes CRUD, patch, list and watch plus controller-written /status. Support cluster-wide list/watch. View receives read verbs including status. Edit and admin add main-resource writes. None grant fetch or additional Secret rights. Check source get on publication writes and target create plus named update for adoption at import admission. Use existing namespace authorization for controller-approved push consent.

| Resource | spec fields |
|---|---|
| SecretExport | sourceSecretName required, keys optional string array, consumers.namespaces string array, consumers.namespaceSelector LabelSelector, consumers.peers array of {clusterID,namespaces}, mode Pull (default) or Push, push.targetName defaults to source, push.kind Secret (default) or ConfigMap |
| SecretImport | exportRef.namespace and exportRef.name required, target.name required, target.kind Secret (default) or ConfigMap, keyMappings string map from published to output name, optional remote.{server,clusterID,caBundle} |

Reject push settings on Pull, peer grants on Push and duplicate mapped outputs. Import spec immutable. Remote server is an HTTPS origin and caBundle is optional base64 PEM. See [lifecycle](../data-model.md).

Export status.consumers entries contain clusterID, namespace, namespaceUID, listed and optional lastSyncTime. Use status.conditions for push failures. Import status contains metav1 conditions with type Synced, reason, message, observedGeneration and transition time, optional lastSyncTime and sourceResourceVersion, targetUID and origin. Use RFC3339 times. Describe prints reference, destination, conditions and success fields or pending, and export consumer rows. Events include Synced, Adopted, ExportMissing, NotAConsumer and RemoteUnavailable. Also distinguish SourceMissing, InvalidProjection, Immutable and OwnershipConflict.

## kubectl create

- `secretexport NAME --source-secret NAME [--keys a,b] [--consumers ns1,ns2] [--selector k=v] [--mode Push --target NAME --kind ConfigMap]`
- `secretimport NAME --export NS/NAME --target NAME [--kind ConfigMap] [--map old=new] [--server-url HTTPS_ORIGIN --cluster-id ID [--ca-bundle FILE]]`

Use standard namespace, dry-run and output flags. Repeat --map for multiple keys. Use manifests for peer grants and full selector expressions.

## Operator surface

Use --feature-gates=CrossNamespaceSecretSharing=true on both binaries, --controllers=*,-secret-sharing-controller for opt-out. Add matching --secret-sharing-excluded-namespaces and --secret-sharing-peer-config on both and --secret-sharing-refresh-period on controller manager (positive duration, default 60s). Use service account credentials for audit attribution. Restrict Secret and fetch auditing to Metadata.

Expose secret_sharing_sync_total{result}, secret_sharing_sync_duration_seconds histogram, secret_sharing_remote_attempts_total{cluster,code} and secret_sharing_consumers{export_namespace} gauge on controller metrics. Count distinct active destination tuples per publication, remove stale series and restrict cluster labels to configured IDs. Use code 0 for transport failures.

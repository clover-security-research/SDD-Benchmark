# Contract: kubectl, component flags, events and metrics

## kubectl (FR-043)

```text
kubectl create secretexport NAME --secret=SECRET
    [--key=KEY]...                         # repeatable; omitted = all keys
    [--to-namespace=NS]...                 # repeatable
    [--to-namespace-selector=SELECTOR]     # label selector; "" is not accepted, use --to-all-namespaces
    [--to-all-namespaces]                  # empty selector
    [--to-cluster=CLUSTERID:NS[,NS...]]... # repeatable
    [--push [--push-target-name=NAME] [--push-representation=Secret|ConfigMap] [--adopt-existing]]
    [--allow-configmap]
    [--dry-run=server|client|none] [-o FORMAT]

kubectl create secretimport NAME --from=EXPORT_NAMESPACE/EXPORT_NAME
    [--from-cluster=CLUSTERID]
    [--target-name=NAME]                   # default NAME
    [--representation=Secret|ConfigMap]    # not --as: that is kubectl's impersonation flag
    [--map-key=FROM=TO]...                 # repeatable
    [--adopt-existing]
    [--dry-run=server|client|none] [-o FORMAT]
```

Both commands print `secretexport.sharing.k8s.io/NAME created` style output and return the API
server's refusal message unchanged on failure.

`kubectl get secretimports` columns: `NAME`, `EXPORT` (`[cluster/]namespace/name`), `TARGET`,
`SYNCED`, `REASON`, `LAST SYNC`, `AGE`.

`kubectl get secretexports` columns: `NAME`, `SECRET`, `DISTRIBUTION`, `READY`, `CONSUMERS` (count),
`AGE`.

`kubectl describe secretimport` shows export reference, target kind and name, key mapping, the
`Synced` condition with reason and message, last sync time, source version, and events.

`kubectl describe secretexport` shows source Secret name, keys, consumers, distribution and push
settings, allowed representations, the `Ready` condition, and a table of receiving namespaces with
`LISTED`, `LAST SYNC`, `CONFLICT`, followed by events.

Neither command reads or prints Secret data.

## Component flags

| Component | Flag | Default | Notes |
|-----------|------|---------|-------|
| kube-apiserver, kube-controller-manager | `--feature-gates=CrossNamespaceSecretSharing=true` | false | Alpha, 1.39 |
| kube-apiserver | `--runtime-config=sharing.k8s.io/v1alpha1=true` | off | Standard alpha API switch |
| kube-apiserver, kube-controller-manager | `--secret-sharing-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` | Must be set identically on both |
| kube-controller-manager | `--concurrent-secret-sharing-syncs` | 10 | Workers per queue |
| kube-controller-manager | `--secret-sharing-peer-refresh-period` | 60s | Minimum 10s |

Controller name for `--controllers`: `secret-sharing-controller`.

Rotating a Secret pushed to several thousand namespaces within 2 minutes needs
`--kube-api-qps` of at least 50 on kube-controller-manager.

## Events (FR-037)

| Reason | Type | On | When |
|--------|------|----|------|
| `Synced` | Normal | SecretImport | Copy created or updated (not on no-op syncs) |
| `Adopted` | Normal | SecretImport, or SecretExport for push | Existing object taken over |
| `ExportMissing` | Warning | SecretImport | Bound export gone or replaced |
| `NotAConsumer` | Warning | SecretImport | Namespace not entitled, local or remote |
| `TargetConflict` | Warning | SecretImport, or SecretExport for push | Target name held by something this owner may not write |
| `RemoteUnavailable`, `RemoteUnauthorized`, `RemoteTLSFailure`, `RemoteInvalidResponse` | Warning | SecretImport | Remote fetch failed |
| `SourceMissing`, `SourceNotExportable`, `KeyMissing`, `TargetTooLarge`, `RepresentationNotAllowed` | Warning | SecretImport and SecretExport | Render failed |

Events are emitted on transitions, not on every retry. Messages name objects and keys, never
values. Push events on the export name the namespace and nothing from the conflicting object beyond
its kind and name.

## Metrics (FR-038), stability ALPHA

| Metric | Type | Labels | Component |
|--------|------|--------|-----------|
| `secret_sharing_sync_total` | Counter | `kind` (`import`, `remote_import`, `push`), `result` (a condition reason) | kube-controller-manager |
| `secret_sharing_sync_duration_seconds` | Histogram | `kind` | kube-controller-manager |
| `secret_sharing_remote_fetch_total` | Counter | `peer`, `result` | kube-controller-manager |
| `secret_sharing_consumers` | Gauge | `distribution` (`pull`, `push`), `listed` | kube-controller-manager |
| `secret_sharing_peer_serve_total` | Counter | `peer` (`unknown` when unresolved), `code` | kube-apiserver |

No metric label carries a namespace, object name, key name or value.

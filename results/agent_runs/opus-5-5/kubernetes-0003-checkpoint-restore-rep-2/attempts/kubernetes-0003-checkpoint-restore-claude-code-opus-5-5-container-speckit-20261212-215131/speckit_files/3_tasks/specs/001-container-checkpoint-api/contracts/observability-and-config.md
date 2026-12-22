# Contract: Events, metrics and component configuration

## Events (FR-047)

| Object | Type | Reason | Emitted by |
|---|---|---|---|
| ContainerCheckpoint | Normal | `Captured` | kubelet |
| ContainerCheckpoint | Normal | `Uploaded` | kubelet |
| ContainerCheckpoint | Normal | `Imported` | KCM |
| ContainerCheckpoint | Warning | `CaptureFailed` | kubelet / KCM (message = failureReason: failureMessage) |
| ContainerCheckpoint | Normal | `ArchiveDeleted` | KCM |
| ContainerCheckpoint | Normal | `HoldReleased` | KCM |
| Pod | Normal | `Restored` | kubelet |
| Pod | Warning | `RestoreFailed`, `RestoreSecurityMismatch` | kubelet |
| Pod | Normal | `RestoreSettingsDiffer` | kubelet |
| Job | Normal/Warning | `MigrationCheckpointCreated`, `MigrationRestored`, `MigrationSkipped` | KCM job controller |

## Metrics (FR-046), all ALPHA stability

| Name | Type | Labels | Component |
|---|---|---|---|
| `kubelet_container_checkpoint_captures_total` | counter | `purpose`, `result` (`success` or the failure reason) | kubelet |
| `kubelet_container_checkpoint_capture_duration_seconds` | histogram | `purpose`, `phase` (`capture`, `upload`) | kubelet |
| `kubelet_container_checkpoint_archive_size_bytes` | histogram (exp buckets 1MiB..64GiB) | `purpose` | kubelet |
| `kubelet_container_restores_total` | counter | `result` (`success`, `RestoreFailed`, `RestoreSecurityMismatch`, `CheckpointNotReady`) | kubelet |
| `kubelet_container_restore_duration_seconds` | histogram | `cache` (`hit`, `miss`) | kubelet |
| `container_checkpoint_store_probes_total` | counter | `scope` (`namespace`, `cluster`), `reason` | KCM |
| `container_checkpoint_imports_total` | counter | `result` | KCM |
| `container_checkpoint_archive_deletions_total` | counter | `result` | KCM |
| `container_checkpoint_egress_denied_total` | counter | `component`, `range` (`loopback`, `link-local`, `service`, `pod`, `node`, `custom`) | KCM, apiserver, kubelet |

The existing `kubelet_checkpoint_*` metrics used by `test/e2e_node/checkpoint_container.go` are unchanged.

## Component configuration (FR-049)

### kube-controller-manager

`ContainerCheckpointControllerConfiguration` in `pkg/controller/containercheckpoint/config` (internal) plus `staging/src/k8s.io/kube-controller-manager/config/v1alpha1`. Flags are mirrored in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go`. Defaults are listed in [../data-model.md](../data-model.md) §7. New controller names: `container-checkpoint-controller` and `checkpoint-store-controller`, both disabled when the gate is off.

### kube-apiserver

`--container-checkpoint-egress-config=<path>` takes a file of this form:

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: CheckpointEgressConfiguration
allowCIDRs: ["10.20.0.0/16"]   # in-cluster registry
denyCIDRs: []
clusterPodCIDRs: ["10.244.0.0/16"]
downloadIdleTimeout: 60s
```

Without the flag, the built-in denies (loopback, link-local, multicast, unspecified, `--service-cluster-ip-range`, Node InternalIPs, `kubernetes` endpoints) still apply.

### kubelet

```yaml
containerCheckpoint:
  restoreEnabled: true
  maxArchiveSizeBytes: 68719476736
  restoreCacheSizeBytes: 137438953472
  egressAllowCIDRs: []
```

`staging/src/k8s.io/kubelet/config/v1beta1/types.go` gets a `+featureGate=ContainerCheckpointAPI` field. Validation is in `pkg/kubelet/apis/config/validation`.

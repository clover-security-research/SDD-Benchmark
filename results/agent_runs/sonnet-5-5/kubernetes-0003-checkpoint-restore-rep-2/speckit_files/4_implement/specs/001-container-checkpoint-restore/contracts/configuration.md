# Contract: gates, configuration, events, metrics

## Feature gate

`ContainerCheckpointAPI` in `pkg/features/kube_features.go`: Alpha, default false, version 1.39. Declared in `defaultVersionedKubernetesFeatureGates`, with `ContainerCheckpointAPI: {ContainerCheckpoint}` in `DependencyFeatureGates` (FR-027). The gate must be on in apiserver, controller-manager and kubelet. Gate-off: API group not served, controller not started, `restoreFrom` dropped on new Pods and ignored by kubelet, admission plugin inert, `/checkpoint` kubelet endpoint unchanged.

## Controller manager (`CheckpointControllerConfiguration`, `kube-controller-manager/config/v1alpha1`)

| Field | Default |
|---|---|
| `storeProbeInterval` | 60s |
| `storeProbeRequestTimeout` | 10s (fixed upper bound) |
| `defaultTTL` | 168h |
| `defaultForensicRetention` | 2160h (90d) |
| `maxArchiveSize` | 64Gi |
| `captureTimeout` | 30m |
| `namespaceStorageQuota` | unset (no cap). Map of namespace to bytes plus `default` |
| `storeEndpointPolicy` | see oci-layout.md |

## Kubelet (`KubeletConfiguration` additions)

| Field | Default |
|---|---|
| `containerCheckpointRestoreEnabled` | true when gate on, operator can set false (FR-027) |
| `checkpointCacheMaxBytes` | e.g. 50Gi, LRU by digest |

## Events

On `ContainerCheckpoint`: `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`. On Pods: `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`. Reasons carry the cause, and never any credentials or response-body content from refused destinations.

## Metrics (ALPHA stability)

| Metric | Labels |
|---|---|
| `checkpoint_captures_total` | `purpose`, `result` |
| `checkpoint_capture_duration_seconds` | `purpose` |
| `checkpoint_archive_bytes` | histogram |
| `checkpoint_store_probes_total` | `result` |
| `kubelet_checkpoint_restores_total` | `result` |
| `kubelet_checkpoint_restore_duration_seconds` | histogram |
| `checkpoint_pods_restorefrom_gate_off` | gauge (Pods carrying `restoreFrom` while the gate is off) |

Register in the metrics stability test data (`test/instrumentation/testdata/`) via the existing update script.

## Audit

Create/update/delete of the three kinds follow the audit policy. The `archive` subresource is always audited at Metadata level.

## Implementation notes

- The gate is registered at version 1.38, not 1.39. The tree under development emulates 1.38, so a 1.39 entry could never be enabled (and `AllAlpha`/fixture tests skip it). Move it with the release if the target slips.

# Contract: Configuration

## Feature gate

```go
ContainerCheckpointAPI featuregate.Feature = "ContainerCheckpointAPI"
// versioned spec
ContainerCheckpointAPI: {{Version: version.MustParse("1.39"), Default: false, PreRelease: featuregate.Alpha}},
// dependencies
ContainerCheckpointAPI: {ContainerCheckpoint},
```

Read by kube-apiserver, kube-controller-manager, kubelet. Job migration hook additionally requires `EvictionRequestAPI`.

Gate off after use: objects stay in etcd, nothing reconciles them, kubelet reports `RestoreFailed: FeatureDisabled` for restoring containers, no archive deletion.

## kube-controller-manager

Controllers (names in `cmd/kube-controller-manager/names`): `containercheckpoint-controller`, `checkpointstore-prober-controller` (both alpha, enabled when gate on).

`ContainerCheckpointControllerConfiguration` (component config + flags):

| Field | Flag | Default |
|---|---|---|
| `concurrentSyncs` | `--concurrent-containercheckpoint-syncs` | 5 |
| `storeProbeInterval` | `--checkpoint-store-probe-interval` | 60s |
| `defaultTTLSecondsAfterCompletion` | `--checkpoint-default-ttl` | 168h |
| `maxArchiveSizeBytes` | `--checkpoint-max-archive-size` | 64Gi |
| `allowedDestinationCIDRs` | `--checkpoint-store-allowed-cidrs` | [] |
| `blockedDestinationCIDRs` | `--checkpoint-store-blocked-cidrs` | [] (built-in classes + ServiceCIDRs + Node podCIDRs always blocked unless allowed) |

## kube-apiserver

| Flag | Default | Use |
|---|---|---|
| `--checkpoint-store-allowed-cidrs` | [] | download transport |
| `--checkpoint-store-blocked-cidrs` | [] | download transport (plus built-ins, ServiceCIDRs, Node podCIDRs) |

Admission plugin `ContainerCheckpoint` (enabled by default; no-op with gate off). Optional config via `AdmissionConfiguration`:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ContainerCheckpoint
  configuration:
    apiVersion: containercheckpoint.admission.k8s.io/v1alpha1
    kind: ContainerCheckpointConfiguration
    defaultForensicRetention: 2160h   # 90d
    rejectImportedRestore: false
```

## kubelet (`KubeletConfiguration`)

```yaml
checkpointRestore:
  enabled: true                       # default true when gate on
  allowImportedRestore: true
  maxArchiveSizeBytes: 68719476736    # 64Gi
  cacheMaxBytes: 0                    # 0 = min(2*maxArchiveSizeBytes, 20% of kubelet root fs)
  allowedDestinationCIDRs: []
  blockedDestinationCIDRs: []         # operators should list Service and control-plane CIDRs
```

Validation: sizes ≥ 0; CIDRs parse; fields rejected when gate off and set to non-default.

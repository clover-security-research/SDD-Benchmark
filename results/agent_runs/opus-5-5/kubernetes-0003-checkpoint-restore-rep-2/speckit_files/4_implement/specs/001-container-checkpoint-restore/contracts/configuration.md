# Contract: Feature gate and component configuration

## Feature gate (`pkg/features/kube_features.go`)

```go
// owner: @sig-node
// kep: https://kep.k8s.io/2008
ContainerCheckpointAPI featuregate.Feature = "ContainerCheckpointAPI"

ContainerCheckpointAPI: {
	{Version: version.MustParse("1.39"), Default: false, PreRelease: featuregate.Alpha},
},
// dependencies
ContainerCheckpointAPI: {ContainerCheckpoint},
```

Read by kube-apiserver, kube-controller-manager and kubelet. `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
regenerated via `hack/update-featuregates.sh`.

## kube-controller-manager (`k8s.io/kube-controller-manager/config/v1alpha1`)

```go
type ContainerCheckpointControllerConfiguration struct {
	ConcurrentSyncs            int32           // default 5
	ConcurrentImportSyncs      int32           // default 2
	StoreProbeInterval         metav1.Duration // default 60s, min 10s
	StoreProbeTimeout          metav1.Duration // default 10s
	DefaultTTL                 metav1.Duration // default 168h
	DefaultForensicRetention   metav1.Duration // default 2160h (90d)
	MaxArchiveSize             resource.Quantity // default 64Gi
	CaptureDeadline            metav1.Duration // default 30m
	ForensicStoreName          string          // ClusterCheckpointStore name; "" = default store
	StoreEgress                CheckpointStoreEgressConfiguration
}
type CheckpointStoreEgressConfiguration struct {
	AllowCIDRs []string // overrides deny rules
	DenyCIDRs  []string // added to built-in loopback/link-local/unspecified/multicast; defaults to service + cluster CIDRs
	ProxyURL   string   // optional HTTPS proxy; env proxies ignored
}
```

Wired into `KubeControllerManagerConfiguration`, flags in `cmd/kube-controller-manager/app/options/containercheckpointcontroller.go`
(`--checkpoint-store-probe-interval`, `--checkpoint-default-ttl`, `--checkpoint-default-forensic-retention`,
`--checkpoint-max-archive-size`, `--checkpoint-capture-deadline`, `--checkpoint-forensic-store`,
`--checkpoint-store-egress-allow-cidrs`, `--checkpoint-store-egress-deny-cidrs`, `--checkpoint-store-proxy-url`).
Controller names: `containercheckpoint-controller`, `checkpointstore-controller`, both gated.

## kube-apiserver

Flags (only effective with the gate): `--checkpoint-store-egress-allow-cidrs`, `--checkpoint-store-egress-deny-cidrs`,
`--checkpoint-store-proxy-url`. Default deny CIDRs include `--service-cluster-ip-range`.

## kubelet (`k8s.io/kubelet/config/v1beta1.KubeletConfiguration`)

```go
// +featureGate=ContainerCheckpointAPI
// +optional
CheckpointRestore *CheckpointRestoreConfiguration `json:"checkpointRestore,omitempty"`

type CheckpointRestoreConfiguration struct {
	Enabled     *bool                               `json:"enabled,omitempty"` // default true
	StoreEgress *CheckpointStoreEgressConfiguration `json:"storeEgress,omitempty"`
}
```

`enabled: false` disables restore only (capture still works); restoring containers fail `RestoreFailed`
(`RestoreDisabledOnNode`: `checkpointRestore.enabled is false in the kubelet configuration of node "n1"`).
Maximum archive size is taken from `status.maxArchiveSizeBytes` set by the controller.

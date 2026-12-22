# Contract: `restoreFrom` on `core/v1` Container

```go
// staging/src/k8s.io/api/core/v1/types.go — Container
	// restoreFrom starts this container from a ContainerCheckpoint instead of the image
	// entrypoint. image is still required and provides the root filesystem base.
	// Requires the ContainerCheckpointAPI feature gate.
	// +featureGate=ContainerCheckpointAPI
	// +optional
	RestoreFrom *ContainerCheckpointReference `json:"restoreFrom,omitempty" protobuf:"bytes,NN,opt,name=restoreFrom"`

type ContainerCheckpointReference struct {
	// name of the ContainerCheckpoint.
	Name string `json:"name" protobuf:"bytes,1,opt,name=name"`
	// namespace of the ContainerCheckpoint. Defaults to the Pod's namespace.
	// A different namespace requires a CheckpointRestoreGrant there.
	// +optional
	Namespace string `json:"namespace,omitempty" protobuf:"bytes,2,opt,name=namespace"`
}
```

The field type is in `core/v1`, so `core` does not import `checkpoint.k8s.io`.

## Rules

| Rule | Where enforced |
|---|---|
| Allowed on `containers[]` and `initContainers[]`. Forbidden on `ephemeralContainers[]`, with the message `restoreFrom is not supported for ephemeral containers`. | `pkg/apis/core/validation` |
| Immutable on Pods. Mutable in templates, like any template field. | Pod update validation |
| Dropped on create when the gate is off. Preserved when the old Pod used it. | `pkg/api/pod.dropDisabledPodFields` (and template equivalents) |
| A cross-namespace reference needs a grant at Pod CREATE. | Admission plugin `ContainerCheckpoint` |
| The node can read the checkpoint only through a permitted edge. | Node authorizer graph |
| The kubelet never cold-starts a container that has `restoreFrom`. | kubelet `kuberuntime` |

## Kubelet-observable behaviour

| Situation | Container status | Event on Pod |
|---|---|---|
| Checkpoint missing or not `Completed` | `waiting.reason=CheckpointNotReady` | — (normal) |
| Node authorizer Forbidden | `waiting.reason=CheckpointAccessDenied` | `Warning CheckpointAccessDenied`: `no CheckpointRestoreGrant in <src> lists namespace <dst> for checkpoint <name>` |
| Archive image ≠ `container.image` | (continues) | `Normal RestoreImageDiffers`: `archive image <a>, container image <b>` |
| Pre-check fails | `waiting.reason=RestoreSettingsExceedPod` | `Warning RestoreSettingsExceedPod`: `archive exceeds admitted pod: privileged (archive=true, pod=false); capabilities +SYS_ADMIN; mount /host not backed by a pod volume` |
| Digest mismatch, runtime error, `Unimplemented`, gate off | `waiting.reason=RestoreFailed` | `Warning RestoreFailed`: the specific cause |
| Success | running | `Normal Restored`: `restored from <ns>/<name> (sha256:…)` |

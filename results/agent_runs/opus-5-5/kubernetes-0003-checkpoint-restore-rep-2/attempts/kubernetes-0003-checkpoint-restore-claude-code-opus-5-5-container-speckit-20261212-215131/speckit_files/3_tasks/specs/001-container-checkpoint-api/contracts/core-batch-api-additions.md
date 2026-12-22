# Contract: `core/v1` and `batch/v1` additions

## `core/v1.Container.restoreFrom`

```go
// staging/src/k8s.io/api/core/v1/types.go
type Container struct {
    ...
    // restoreFrom names a ContainerCheckpoint whose archive this container is restored from
    // instead of starting the image entrypoint. Requires the ContainerCheckpointAPI feature gate.
    // +featureGate=ContainerCheckpointAPI
    // +optional
    RestoreFrom *ContainerRestoreSource `json:"restoreFrom,omitempty" protobuf:"bytes,<next>,opt,name=restoreFrom"`
}

type ContainerRestoreSource struct {
    Name      string `json:"name"`                // required
    Namespace string `json:"namespace,omitempty"` // optional; default = Pod namespace
}
```

| Rule | Where | Error |
|---|---|---|
| Field dropped unless the gate is on or the old object uses it | `pkg/api/pod/util.go` `dropDisabledFields` | (silent drop) |
| Forbidden on `ephemeralContainers` | `pkg/apis/core/validation` | `Forbidden: may not be set for ephemeral containers` |
| `name` is a DNS subdomain; `namespace` is a DNS label | validation | `Invalid` |
| Forbidden in static pods | `NodeRestriction` (mirror pods) | `Forbidden: static pods may not use restoreFrom` |
| Cross-namespace reference needs a `CheckpointRestoreGrant` | `ContainerCheckpoint` admission, Pod CREATE | `Forbidden: container "<c>" restoreFrom <ns>/<name>: namespace "<ns>" has no CheckpointRestoreGrant allowing namespace "<podns>"` |
| Immutable | existing container-immutability validation | `Forbidden: pod updates may not change fields other than ...` |

### Container states reported by kubelet

| State | Reason | Message example |
|---|---|---|
| Waiting | `CheckpointNotReady` | `checkpoint match-staging/warm-1 is in phase Uploading` / `checkpoint team-a/foo not found` |
| Terminated (exit 128) | `RestoreSecurityMismatch` | `archive is more privileged than the container spec: runAsUser archive=0 spec=1000; capabilities added by archive: NET_ADMIN,SYS_PTRACE; hostPath mount /var/run/docker.sock not in spec` |
| Terminated (exit 128) | `RestoreFailed` | `runtime restore failed: criu: (00.012) Error (criu/cr-restore.c:...)` / `archive digest sha256:aa.. does not match status.archive.digest sha256:bb..` / `restore disabled on node node-3` |

Pod Events: `Restored` (Normal), `RestoreFailed` (Warning), `RestoreSecurityMismatch` (Warning), `RestoreSettingsDiffer` (Normal, lists the differences).

## `batch/v1.JobSpec.nodeTerminationPolicy`

```go
// +featureGate=ContainerCheckpointAPI
// +optional
NodeTerminationPolicy *NodeTerminationPolicy `json:"nodeTerminationPolicy,omitempty"`

// +enum
type NodeTerminationPolicy string
const (
    NodeTerminationPolicyRestart              NodeTerminationPolicy = "Restart"
    NodeTerminationPolicyCheckpointAndRestore NodeTerminationPolicy = "CheckpointAndRestore"
)
```

- It is dropped when the gate is off and not in use (`pkg/registry/batch/job/strategy.go`). It is mutable only while `spec.suspend=true`.
- The Job controller's behaviour is described in [../research.md](../research.md) R13. Pods that end with `DisruptionTarget` reason `CheckpointMigration` don't count against `backoffLimit`.
- Job Events: `MigrationCheckpointCreated`, `MigrationRestored`, `MigrationSkipped` (Warning; the reason names `PolicyNever`, `Timeout`, or the checkpoint failure reason).

## Pod annotation

`checkpoint.k8s.io/policy: Never`. It is a well-known annotation documented in `staging/src/k8s.io/api/core/v1/annotation_key_constants.go`.

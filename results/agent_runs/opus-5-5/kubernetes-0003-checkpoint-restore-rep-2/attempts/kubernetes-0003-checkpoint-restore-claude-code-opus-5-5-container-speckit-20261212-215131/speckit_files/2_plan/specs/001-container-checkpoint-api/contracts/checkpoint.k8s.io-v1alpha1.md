# Contract: `checkpoint.k8s.io/v1alpha1` API types

Source of truth once implemented: `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. The internal types mirror it in `pkg/apis/checkpoint/types.go`. All types carry `+k8s:prerelease-lifecycle-gen:introduced=1.39`. Field semantics, validation and state machine are in [../data-model.md](../data-model.md). This file fixes the wire shape.

## Resources

| Kind | Resource | Scope | Short name | Subresources | Verbs |
|---|---|---|---|---|---|
| `ContainerCheckpoint` | `containercheckpoints` | Namespaced | `ckpt` | `status`, `archive` (connect GET) | standard + custom `capture`, `forensic` (authorization-only) |
| `CheckpointStore` | `checkpointstores` | Namespaced | `ckptstore` | `status` | standard |
| `ClusterCheckpointStore` | `clustercheckpointstores` | Cluster | `cckptstore` | `status` | standard |
| `CheckpointRestoreGrant` | `checkpointrestoregrants` | Namespaced | `ckptgrant` | — | standard |

Storage: etcd, `/registry/checkpoint.k8s.io/<resource>/...`, protobuf. All are listed in `test/integration/etcd/data.go`.

## Type shapes (abridged Go; JSON names are lowerCamel of field names)

```go
type ContainerCheckpoint struct {
    metav1.TypeMeta; metav1.ObjectMeta
    Spec   ContainerCheckpointSpec   // +required
    Status ContainerCheckpointStatus // +optional
}

type ContainerCheckpointSpec struct {
    Source                    CheckpointSource           // +required, +union
    StoreRef                  *CheckpointStoreReference  // +optional; nil = default ClusterCheckpointStore
    Purpose                   CheckpointPurpose          // +optional, default Diagnostic, +enum
    TTLSecondsAfterCompletion *int64                     // +optional; mutable (non-Forensic)
    Forensic                  *ForensicRetention         // +optional; required iff Purpose=Forensic
}

type CheckpointSource struct { // +union
    Pod    *PodContainerSource // +optional, +unionMember
    Import *ImportSource       // +optional, +unionMember
}
type PodContainerSource struct { Name string; Container string }
type ImportSource       struct { Reference string }

type CheckpointStoreReference struct {
    Kind CheckpointStoreKind // "CheckpointStore" | "ClusterCheckpointStore"
    Name string
}

type CheckpointPurpose string // "Diagnostic" | "Migration" | "Forensic"

type ForensicRetention struct {
    RetainFor   *metav1.Duration // +optional, immutable, >= 24h
    RetainUntil *metav1.Time     // +optional; unset->set once, then increase-only
}

type ContainerCheckpointStatus struct {
    Phase          CheckpointPhase       // "Pending"|"Capturing"|"Uploading"|"Completed"|"Failed"
    NodeName       string
    PodUID         types.UID
    CaptureTime    *metav1.Time
    CompletionTime *metav1.Time
    Archive        *CheckpointArchive
    Summary        *CheckpointSummary
    FailureReason  CheckpointFailureReason // fixed enum, see data-model §1
    FailureMessage string
    Conditions     []metav1.Condition    // +listType=map, +listMapKey=type, maxItems=16
}

type CheckpointArchive struct {
    Location  string // host/repo@sha256:<manifest>
    Digest    string // sha256:<layer>
    SizeBytes int64
    Imported  bool
}

type CheckpointSummary struct {
    SourceImage    string
    Runtime        ComponentVersion // {Name, Version}
    CheckpointTool ComponentVersion
    ProcessCount   int32
}

type CheckpointStore struct {
    metav1.TypeMeta; metav1.ObjectMeta
    Spec   CheckpointStoreSpec
    Status CheckpointStoreStatus
}
type CheckpointStoreSpec struct {
    Endpoint             string                      // https://host[:port]
    Repository           string
    CredentialsSecretRef LocalSecretReference         // {Name}
    CABundle             []byte                      // +optional
}

type ClusterCheckpointStore struct {
    metav1.TypeMeta; metav1.ObjectMeta
    Spec   ClusterCheckpointStoreSpec
    Status CheckpointStoreStatus
}
type ClusterCheckpointStoreSpec struct {
    Endpoint             string
    Repository           string
    CredentialsSecretRef SecretReference              // {Namespace, Name}
    CABundle             []byte
    NodeCredentials      NodeCredentialsSource        // "KubeletCredentialProvider" (default) | "Secret"
    Default              bool
    AllowedNamespaces    []string                     // +listType=set
}

type CheckpointStoreStatus struct {
    Conditions         []metav1.Condition // Ready
    LastProbeTime      *metav1.Time
    ObservedGeneration int64
    LastProbe          *StoreProbeResult  // only on failure
}
type StoreProbeResult struct { URL string; HTTPStatus int32; BodyExcerpt string } // excerpt <= 1024 bytes

type CheckpointRestoreGrant struct {
    metav1.TypeMeta; metav1.ObjectMeta
    Spec CheckpointRestoreGrantSpec
}
type CheckpointRestoreGrantSpec struct {
    TargetNamespaces []string // +listType=set, 1..64
    CheckpointNames  []string // +listType=set, <=256; empty = all
}
```

## Field selectors (registered in `pkg/registry/checkpoint/containercheckpoint/strategy.go`)

- `status.nodeName`: used by kubelet list/watch and required by the node authorizer.
- `spec.purpose`, `status.phase`: for `kubectl get` filtering.

## Printer columns (`pkg/printers/internalversion/printers.go`)

| Kind | Columns |
|---|---|
| ContainerCheckpoint | NAME, POD, CONTAINER, PURPOSE, PHASE, NODE, SIZE, AGE (+wide: STORE, DIGEST, RETAIN-UNTIL) |
| CheckpointStore / ClusterCheckpointStore | NAME, ENDPOINT, REPOSITORY, READY, REASON, AGE (+DEFAULT for cluster) |
| CheckpointRestoreGrant | NAME, TARGET-NAMESPACES, CHECKPOINTS, AGE |

## Compatibility

- Gate off: the group is not served (`pkg/controlplane` resource config gates `checkpoint.k8s.io/v1alpha1` on `ContainerCheckpointAPI`). The group is also off by default as an alpha API and needs `--runtime-config=checkpoint.k8s.io/v1alpha1=true`.
- No conversion is needed (single external version).

# Contract: `checkpoint.k8s.io/v1alpha1` and `core/v1` type additions

Type sketch for `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go` and the `core/v1` addition. Protobuf tags,
`+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, declarative-validation tags and full doc comments are
added during implementation; generated code comes from `make update`. Semantics: [data-model.md](../data-model.md).

```go
// +genclient
// +k8s:deepcopy-gen:interfaces=k8s.io/apimachinery/pkg/runtime.Object
type ContainerCheckpoint struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec   ContainerCheckpointSpec   `json:"spec"`
	Status ContainerCheckpointStatus `json:"status,omitempty"`
}

type ContainerCheckpointSpec struct {
	// +optional  (defaults to Diagnostic)
	Purpose CheckpointPurpose `json:"purpose,omitempty"`
	// +required
	Source CheckpointSource `json:"source"`
	// +optional
	StoreRef *CheckpointStoreReference `json:"storeRef,omitempty"`
	// +optional
	TTLSecondsAfterCompletion *int64 `json:"ttlSecondsAfterCompletion,omitempty"`
	// +optional
	RetainUntil *metav1.Time `json:"retainUntil,omitempty"`
}

type CheckpointPurpose string // Diagnostic | Migration | Forensic

// +union
type CheckpointSource struct {
	Pod    *PodCheckpointSource    `json:"pod,omitempty"`
	Import *ImportCheckpointSource `json:"import,omitempty"`
}

type PodCheckpointSource struct {
	Name          string    `json:"name"`
	UID           types.UID `json:"uid,omitempty"`
	ContainerName string    `json:"containerName"`
}

type ImportCheckpointSource struct {
	Reference string `json:"reference"` // digest-pinned
}

type CheckpointStoreReference struct {
	Kind string `json:"kind"` // CheckpointStore | ClusterCheckpointStore
	Name string `json:"name"`
}

type ContainerCheckpointStatus struct {
	Phase          CheckpointPhase    `json:"phase,omitempty"`
	Reason         string             `json:"reason,omitempty"`
	Message        string             `json:"message,omitempty"`
	NodeName       string             `json:"nodeName,omitempty"`
	CaptureTime    *metav1.Time       `json:"captureTime,omitempty"`
	CompletionTime *metav1.Time       `json:"completionTime,omitempty"`
	Archive        *CheckpointArchive `json:"archive,omitempty"`
	Summary        *CheckpointSummary `json:"summary,omitempty"`
	RetainUntil    *metav1.Time       `json:"retainUntil,omitempty"`
	Hold           *CheckpointHold    `json:"hold,omitempty"`
	// +listType=map
	// +listMapKey=type
	Conditions []metav1.Condition `json:"conditions,omitempty"`
}

type CheckpointPhase string // Pending | Capturing | Uploading | Completed | Failed

type CheckpointArchive struct {
	Reference string        `json:"reference"`
	Digest    string        `json:"digest"`
	SizeBytes int64         `json:"sizeBytes"`
	Origin    ArchiveOrigin `json:"origin"` // Captured | Imported
}

type CheckpointSummary struct {
	Image          string `json:"image,omitempty"`
	Runtime        string `json:"runtime,omitempty"`
	RuntimeVersion string `json:"runtimeVersion,omitempty"`
	Architecture   string `json:"architecture,omitempty"`
	ProcessCount   *int32 `json:"processCount,omitempty"`
}

type CheckpointHold struct {
	Active bool `json:"active"`
}

// +genclient
type CheckpointStore struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec   CheckpointStoreSpec   `json:"spec"`
	Status CheckpointStoreStatus `json:"status,omitempty"`
}

type CheckpointStoreSpec struct {
	Endpoint             string                 `json:"endpoint"`
	Repository           string                 `json:"repository"`
	CredentialsSecretRef LocalSecretReference   `json:"credentialsSecretRef"`
	CABundle             []byte                 `json:"caBundle,omitempty"`
	Insecure             bool                   `json:"insecure,omitempty"`
}

// +genclient
// +genclient:nonNamespaced
type ClusterCheckpointStore struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec   ClusterCheckpointStoreSpec `json:"spec"`
	Status CheckpointStoreStatus      `json:"status,omitempty"`
}

type ClusterCheckpointStoreSpec struct {
	Endpoint             string          `json:"endpoint"`
	Repository           string          `json:"repository"`
	CredentialsSecretRef SecretReference `json:"credentialsSecretRef"` // namespace + name
	CABundle             []byte          `json:"caBundle,omitempty"`
	Insecure             bool            `json:"insecure,omitempty"`
	Default              bool            `json:"default,omitempty"`
	Forensic             bool            `json:"forensic,omitempty"`
}

type CheckpointStoreStatus struct {
	LastProbeTime *metav1.Time `json:"lastProbeTime,omitempty"`
	// +listType=map
	// +listMapKey=type
	Conditions []metav1.Condition `json:"conditions,omitempty"`
}

// +genclient
type CheckpointShare struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec CheckpointShareSpec `json:"spec"`
}

type CheckpointShareSpec struct {
	// Exactly one of CheckpointNames, CheckpointSelector.
	// +listType=set
	CheckpointNames    []string              `json:"checkpointNames,omitempty"`
	CheckpointSelector *metav1.LabelSelector `json:"checkpointSelector,omitempty"`
	// +listType=set
	ConsumerNamespaces []string `json:"consumerNamespaces"`
}
```

## `core/v1` addition (`staging/src/k8s.io/api/core/v1/types.go`)

```go
type Container struct {
	// ... existing fields ...

	// restoreFrom starts this container from a ContainerCheckpoint instead of the image entrypoint.
	// Only valid for regular containers. Alpha, requires the ContainerCheckpointAPI feature gate.
	// +featureGate=ContainerCheckpointAPI
	// +optional
	RestoreFrom *ContainerRestoreSource `json:"restoreFrom,omitempty"`
}

type ContainerRestoreSource struct {
	CheckpointName string `json:"checkpointName"`
	// +optional  (defaults to the Pod's namespace at use time; not defaulted in the object)
	Namespace string `json:"namespace,omitempty"`
}
```

`Container` is shared with `EphemeralContainerCommon` by field copy; the field is **not** added to
`EphemeralContainerCommon`, and validation rejects it on `initContainers`.

## Resources served

| Resource | Scope | Subresources | Short name |
|---|---|---|---|
| `containercheckpoints` | Namespaced | `status`, `archive` (GET, stream) | `ckpt` |
| `checkpointstores` | Namespaced | `status` | `ckptstore` |
| `clustercheckpointstores` | Cluster | `status` | `cckptstore` |
| `checkpointshares` | Namespaced | — | `ckptshare` |

Printer columns (`pkg/printers/internalversion`): ContainerCheckpoint `Purpose, Pod, Container, Phase, Reason, Node,
Size, Age`; stores `Endpoint, Repository, Ready, Reason, Age`; shares `Consumers, Age`.

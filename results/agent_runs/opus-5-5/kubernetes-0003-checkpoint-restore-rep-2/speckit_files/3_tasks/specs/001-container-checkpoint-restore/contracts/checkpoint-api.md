# Contract: `checkpoint.k8s.io/v1alpha1` REST API and Pod `restoreFrom`

Field semantics and validation: [data-model.md](../data-model.md). Authorization: [authorization.md](./authorization.md).

## Resources

| Resource | Scope | Verbs | Subresources |
|---|---|---|---|
| `containercheckpoints` | Namespaced | create, get, list, watch, update, patch, delete, deletecollection | `status` (get, update, patch), `retention` (get, update, patch), `archive` (get), `forensicarchive` (get) |
| `checkpointstores` | Namespaced | all standard | `status` |
| `clustercheckpointstores` | Cluster | all standard | `status` |

Field selectors on `containercheckpoints`: `metadata.name`, `metadata.namespace`, `status.nodeName`,
`spec.purpose`. Short names: `ccp`, `cps`, `ccps`. Printer columns for `containercheckpoints`: Purpose, Pod,
Container, Phase, Node, Size, Age.

## Versioned Go types (sketch, `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`)

```go
// +genclient
// +k8s:prerelease-lifecycle-gen:introduced=1.39
type ContainerCheckpoint struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec   ContainerCheckpointSpec   `json:"spec"`
	Status ContainerCheckpointStatus `json:"status,omitempty"`
}

type ContainerCheckpointSpec struct {
	Source                    CheckpointSource         `json:"source"`
	StoreRef                  *LocalStoreReference     `json:"storeRef,omitempty"`
	Purpose                   CheckpointPurpose        `json:"purpose,omitempty"`
	TTLSecondsAfterCompletion *int32                   `json:"ttlSecondsAfterCompletion,omitempty"`
	RestoreGrant              *RestoreGrant            `json:"restoreGrant,omitempty"`
	RetentionPeriod           *metav1.Duration         `json:"retentionPeriod,omitempty"`
	RetainUntil               *metav1.Time             `json:"retainUntil,omitempty"`
}

// +union
type CheckpointSource struct {
	Pod    *PodContainerSource `json:"pod,omitempty"`
	Import *ImportSource       `json:"import,omitempty"`
}
type PodContainerSource struct { Name, ContainerName string }
type ImportSource      struct { Reference string }
type LocalStoreReference struct { Name string }
type RestoreGrant      struct { Namespaces []string } // +listType=set

type ContainerCheckpointStatus struct {
	Phase               CheckpointPhase
	NodeName            string
	SourcePodUID        types.UID
	MaxArchiveSizeBytes int64
	CapturedAt, CompletedAt *metav1.Time
	Archive             *ArchiveStatus
	Summary             *CheckpointSummary
	Conditions          []metav1.Condition // +listType=map +listMapKey=type
}

type CheckpointStoreSpec struct {
	Endpoint             string
	Repository           string
	CredentialsSecretRef LocalSecretReference
	CABundle             []byte
}
type ClusterCheckpointStoreSpec struct {
	Endpoint             string
	Repository           string
	CredentialsSecretRef SecretReference // {Namespace, Name}
	CABundle             []byte
	Default              bool
}
```

JSON tags follow lowerCamel field names; all optional fields `omitempty`. Declarative validation tags
(`+k8s:required`, `+k8s:maxItems`, `+k8s:enum`) are used where the generator in this tree supports them; the rest is
hand-written in `pkg/apis/checkpoint/validation`.

## Subresource behaviour

### `containercheckpoints/status`
Standard status update. Written by the controller and by the assigned kubelet (NodeRestriction rules in
[authorization.md](./authorization.md#noderestriction)).

### `containercheckpoints/retention`
Body is a full `ContainerCheckpoint`; only `spec.retainUntil` is copied from the request (pattern of `/status`).
Errors:
- non-forensic object → `400 BadRequest`: `retention can only be changed on Forensic checkpoints; use spec.ttlSecondsAfterCompletion`.
- earlier `retainUntil` without `release` verb → `403 Forbidden`: `shortening retainUntil requires the "release" verb on containercheckpoints`.

### `containercheckpoints/archive` and `/forensicarchive` (GET)
- Streams the archive layer (`application/octet-stream`) with headers `Content-Length`,
  `X-Checkpoint-Digest: sha256:…` (the layer digest = `status.archive.digest`).
- `409 Conflict` if phase ≠ `Completed`: `checkpoint "x" is Capturing; the archive is available once it is Completed`.
- Wrong subresource for the purpose → `403 Forbidden` naming the correct subresource.
- Store errors → `502 BadGateway`: `store ClusterCheckpointStore/default: GET https://reg.example/v2/…/blobs/sha256:…: 401 Unauthorized`.
- The apiserver verifies the digest while streaming and aborts the response (connection reset, no trailing success)
  on mismatch; the client independently verifies.
- Implemented as a `rest.Connecter`-style streaming handler (like `pods/log`), no request body.

## Pod API change (`staging/src/k8s.io/api/core/v1/types.go`)

```go
type Container struct {
	// ...
	// restoreFrom starts this container from a checkpoint archive instead of the image entrypoint.
	// +featureGate=ContainerCheckpointAPI
	// +optional
	RestoreFrom *ContainerRestoreSource `json:"restoreFrom,omitempty" protobuf:"bytes,<next>,opt,name=restoreFrom"`
}
type ContainerRestoreSource struct {
	Checkpoint *ContainerCheckpointReference `json:"checkpoint,omitempty"`
}
type ContainerCheckpointReference struct {
	Name      string `json:"name"`
	Namespace string `json:"namespace,omitempty"`
}
```

Pod validation errors:
- `spec.initContainers[0].restoreFrom: Forbidden: may only be set on spec.containers`
- `spec.containers[0].restoreFrom.checkpoint.name: Required value`

Admission errors (Pod CREATE): see [authorization.md](./authorization.md#containercheckpoint-admission-plugin).

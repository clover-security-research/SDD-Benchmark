# Contract: `checkpoint.k8s.io/v1alpha1` REST API

The semantics and validation rules are in [../data-model.md](../data-model.md). This file fixes the wire shape,
endpoints and verbs.

## Resources

| Resource | Scope | Kind | Subresources | Short name |
|---|---|---|---|---|
| `containercheckpoints` | Namespaced | `ContainerCheckpoint` | `status`, `archive` (GET, streaming), `forensic` (virtual: authz only) | `ckpt` |
| `checkpointstores` | Namespaced | `CheckpointStore` | `status` | `ckptstore` |
| `clustercheckpointstores` | Cluster | `ClusterCheckpointStore` | `status` | `cckptstore` |
| `checkpointrestoregrants` | Namespaced | `CheckpointRestoreGrant` | — | `ckptgrant` |

Every resource supports the standard verbs (`get list watch create update patch delete deletecollection`).
`containercheckpoints` additionally has:

- Field selectors: `status.nodeName`, `status.phase`, `spec.source.pod.name`.
- Printer columns: `Purpose`, `Pod`, `Container`, `Phase`, `Node`, `Size`, `Age`.

## Go types (external, abridged)

```go
// +genclient
// +k8s:prerelease-lifecycle-gen:introduced=1.39
// +k8s:supportsSubresource="/status"
type ContainerCheckpoint struct {
	metav1.TypeMeta
	metav1.ObjectMeta
	Spec   ContainerCheckpointSpec
	Status ContainerCheckpointStatus
}

type ContainerCheckpointSpec struct {
	Source                    CheckpointSource
	StoreRef                  *StoreReference   // +optional
	Purpose                   CheckpointPurpose // +optional; default Diagnostic
	TTLSecondsAfterCompletion *int64            // +optional; non-forensic
	RetentionSeconds          *int64            // +optional; forensic, extend-only
}

// +k8s:union
type CheckpointSource struct {
	Pod    *PodContainerSource   // +k8s:unionMember +optional
	Import *ImportCheckpointSource // +k8s:unionMember +optional
}
type PodContainerSource struct{ Name, Container string }
type ImportCheckpointSource struct{ Reference string } // must include @sha256:

type StoreReference struct {
	Kind string // "CheckpointStore" | "ClusterCheckpointStore"
	Name string
}

type CheckpointPurpose string // "Diagnostic" | "Migration" | "Forensic"
type CheckpointPhase string   // "Pending" | "Capturing" | "Uploading" | "Completed" | "Failed"
type ArchiveOrigin string     // "Captured" | "Imported"

type ContainerCheckpointStatus struct {
	Phase                 CheckpointPhase
	NodeName              string
	Store                 *ResolvedStoreReference
	ArchiveSizeLimitBytes *int64
	CaptureTime           *metav1.Time
	CompletionTime        *metav1.Time
	RetainUntil           *metav1.Time
	Archive               *CheckpointArchive
	Summary               *CheckpointSummary
	Conditions            []metav1.Condition // +listType=map +listMapKey=type
}
type ResolvedStoreReference struct{ Kind, Name, Endpoint, Repository string }
type CheckpointArchive struct {
	Reference string
	Digest    string
	SizeBytes int64
	MediaType string
	Origin    ArchiveOrigin
}
type CheckpointSummary struct {
	Image        string
	Runtime      string
	ProcessCount int32
}

type CheckpointStore struct {
	metav1.TypeMeta; metav1.ObjectMeta
	Spec   CheckpointStoreSpec
	Status CheckpointStoreStatus
}
type CheckpointStoreSpec struct {
	Endpoint             string // https only
	Repository           string
	CredentialsSecretRef LocalSecretReference
	CABundle             []byte // +optional
}
type CheckpointStoreStatus struct {
	LastProbeTime *metav1.Time
	Conditions    []metav1.Condition
}

type ClusterCheckpointStore struct {
	metav1.TypeMeta; metav1.ObjectMeta
	Spec   ClusterCheckpointStoreSpec
	Status CheckpointStoreStatus
}
type ClusterCheckpointStoreSpec struct {
	Endpoint         string
	RepositoryPrefix string
	CABundle         []byte // +optional
	Default          bool   // +optional; at most one
	Forensic         bool   // +optional; at most one
}

type CheckpointRestoreGrant struct {
	metav1.TypeMeta; metav1.ObjectMeta
	Spec CheckpointRestoreGrantSpec
}
type CheckpointRestoreGrantSpec struct {
	From            []RestoreGrantFrom // +listType=map +listMapKey=namespace; 1..64
	CheckpointNames []string           // +listType=set; empty = all
}
type RestoreGrantFrom struct{ Namespace string }
```

## Archive download subresource

```text
GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive
Authorization: get containercheckpoints/archive
```

| Outcome | Response |
|---|---|
| Success | `200 OK` with `Content-Type: application/vnd.k8s.checkpoint.v1.tar`, `Content-Length: <status.archive.sizeBytes>`, `Docker-Content-Digest: <status.archive.digest>`, and the body streamed from the store. |
| Checkpoint not `Completed` | `409 Conflict`, message `checkpoint <ns>/<name> is <phase>; only Completed checkpoints can be downloaded`. |
| Store or egress error | `502 Bad Gateway`. The message includes the redacted URL, status and sanitized excerpt; for `DestinationNotAllowed` it includes the rule. |
| Digest mismatch detected mid-stream | The connection is aborted (HTTP/2 RST or HTTP/1 close). kubectl reports a mismatch. |

The endpoint is registered as long-running, and it is audited like any other request.

## Virtual authorization subresources `containercheckpoints/capture` and `containercheckpoints/forensic`

Neither subresource has a REST handler: requests to them return 404. The admission plugin `ContainerCheckpoint`
evaluates them with the authorizer, in addition to the normal check on `containercheckpoints`. RBAC rules on
`containercheckpoints` do not cover subresources, so each role lists the ones it gets explicitly.

| Action | Required check (besides the normal verb on `containercheckpoints`) |
|---|---|
| Create, update or delete a **non-Forensic** checkpoint | `<verb> containercheckpoints/capture` |
| Create a checkpoint with `purpose: Forensic` | `create containercheckpoints/forensic` |
| Increase `retentionSeconds` on a Forensic checkpoint | `update containercheckpoints/forensic` |
| Delete a Forensic checkpoint before `retainUntil`, remove `forensic-hold`, decrease retention, or change other spec fields | `release containercheckpoints/forensic` |

## Admission plugin `ContainerCheckpoint`

The plugin is on by default and no-ops when the gate is off. It intercepts:

| Request | Checks |
|---|---|
| `containercheckpoints` CREATE | forensic permission; store resolution and forensic-store rule; import prefix; default-store existence |
| `containercheckpoints` UPDATE/DELETE | forensic hold rules |
| `clustercheckpointstores` CREATE/UPDATE | uniqueness of `default` and `forensic` |
| `pods` CREATE | for each `restoreFrom` with another namespace, a matching `CheckpointRestoreGrant` must exist |

Pod rejection message:

```text
container "app": restoreFrom match-staging/warm-1 requires a CheckpointRestoreGrant in namespace "match-staging" listing namespace "match-prod" (and checkpoint "warm-1" or all checkpoints)
```

## Default RBAC (bootstrap policy, aggregated)

| ClusterRole | Rules (group `checkpoint.k8s.io`) |
|---|---|
| `view` (aggregate) | `get list watch` on `containercheckpoints`, `checkpointstores`, `checkpointrestoregrants`. **No** `containercheckpoints/archive` (spec D4). |
| `edit` (aggregate) | `create update patch delete deletecollection get list watch` on `containercheckpoints`; `create update patch delete` on `containercheckpoints/capture`; `get` on `containercheckpoints/archive`; `get list watch` on `checkpointstores`, `checkpointrestoregrants` |
| `admin` (aggregate) | as `edit`, plus all verbs on `checkpointstores` and `checkpointrestoregrants` |
| `checkpoint-responder` (new, not aggregated, bound cluster-wide by the operator) | `create get list watch update patch` on `containercheckpoints`; `create update` on `containercheckpoints/forensic`; `get` on `containercheckpoints/archive`; core `get` on `pods`. No `capture`, so it cannot create or modify Diagnostic or Migration checkpoints. No `delete`, no grants, no stores, no node permissions. It cannot restore, because it has no Pod `create`. |
| `system:controller:checkpoint-controller` | all verbs on all checkpoint resources, plus `status`, `capture` and `release` on `containercheckpoints/forensic`; `get list watch` on pods, nodes, namespaces, secrets; `patch` on pods; `create` on `pods/eviction`; events |
| `system:node` (via the Node authorizer, not RBAC) | `get list watch` on `containercheckpoints` (field selector `status.nodeName=<self>` for list/watch; `get` per graph edge); `update patch` on `containercheckpoints/status`; `get` on graph-reachable `checkpointstores`, `secrets`, `namespaces` |
| `cluster-admin` | unchanged (`*`), so it can `release` |

`clustercheckpointstores` writes are not granted to any aggregated role (FR-040).

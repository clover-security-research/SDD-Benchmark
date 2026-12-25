# Contract: Kubernetes API

Fields are defined in [data-model.md](../data-model.md).

## Resources

| Path (`/apis/checkpoint.k8s.io/v1alpha1/...`) | Verbs | Notes |
|---|---|---|
| `namespaces/{ns}/containercheckpoints` | standard | |
| `.../containercheckpoints/{name}/status` | get, update, patch | Controller and assigned node |
| `.../containercheckpoints/{name}/hold` | get, update, patch | Changes `spec.retainUntil` only |
| `.../containercheckpoints/{name}/release` | create | Body: `{uid, reason}`, both required |
| `.../containercheckpoints/{name}/archive` | get | Streams `application/x-tar` with `Content-Length` and `Digest` |
| `namespaces/{ns}/checkpointstores`, `/status` | standard | |
| `clustercheckpointstores`, `/status` | standard | |
| `checkpointdestinationreviews` | create | Not granted to tenants |

The group is served only with the `ContainerCheckpointAPI` gate and `--runtime-config=checkpoint.k8s.io/v1alpha1=true`.

## Example

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: match-server-warm, namespace: match-staging}
spec:
  source: {pod: {name: match-server-0, containerName: server}}
  allowedNamespaces: [match-prod]
---
# In a Pod template in match-prod
containers:
- name: server
  image: registry.example.com/match-server@sha256:...
  restoreFrom: {namespace: match-staging, name: match-server-warm}
```

## Authorization

`capture` and `capture-forensic` are verbs on `containercheckpoints`, checked in storage after the plain `create`.

| Role | Rules |
|---|---|
| `view` | read `containercheckpoints`, `checkpointstores` |
| `edit` | `view`, plus write `containercheckpoints`, `capture`, get `/archive` |
| `admin` | `edit`, plus write `checkpointstores` |
| `checkpoint-responder` (new ClusterRole) | read and create `containercheckpoints`, `capture-forensic`, update and patch `/hold`, get `/archive` |
| Cluster operators | `/release`, `clustercheckpointstores`. In no default role except `cluster-admin` |
| `system:nodes` | create `checkpointdestinationreviews`; all else through the node authorizer |

No default role except those of the controllers and nodes includes `/status`.

### Nodes

| Request | Allowed when |
|---|---|
| list, watch `containercheckpoints` | Field selector `status.nodeName=<self>` |
| get `containercheckpoints` | Assigned and not terminal, or a non-mirror Pod bound to the node references it and the checkpoint allows that Pod's namespace |
| update, patch `/status` | Assigned and not terminal |
| get `checkpointstores`, `clustercheckpointstores`, namespace-store Secret | Reached through a readable checkpoint. A cluster store's Secret is never readable by nodes |

`NodeRestriction` additionally limits a node's status writes to the fields marked "node" in the data model, and to forward phase transitions.

## Behaviour that must hold

1. Delete, delete-collection, and finalizer removal on a held checkpoint return `403` with the hold's end date, for every user including `cluster-admin` and system controllers.
2. A node's request for a missing checkpoint and for one that is not allowed give the same status code and message.
3. A `retainUntil` change on the main resource is rejected with a message pointing to `/hold`.
4. Changing or removing `checkpoint.k8s.io/policy` is rejected on every Pod write path, including binding.
5. A Pod with `restoreFrom` cannot be created on, or bound to, a node that does not declare `ContainerRestore`.
6. `/archive` returns `409` unless the checkpoint is `Completed`, `429` with `Retry-After` over the limit, and never a redirect to the store.
7. Audit events carry `checkpoint.k8s.io/purpose`, and for sharing and release also the namespaces or the reason. Other identities come from the standard audit fields.

## Failure reasons

**Checkpoint**: `PolicyNever`, `PolicyUnknown`, `PodNotFound`, `PodNotRunning`, `ContainerNotFound`, `ContainerNotRunning`, `StaticPodNotSupported`, `NodeNotSupported`, `StoreNotConfigured`, `StoreNotReady`, `ReferenceNotAllowed`, `ArchiveNotFound`, `UnsupportedArchive`, `ArchiveInvalid`, `ArchiveTooLarge`, `InsufficientDisk`, `DeadlineExceeded`, `KubeletRestarted`, `RuntimeError`, `RuntimeStoppedContainer`, `UploadFailed`

**Store `Ready`**: `Ready`, `NameResolutionFailed`, `ConnectionFailed`, `Timeout`, `CertificateInvalid`, `AuthFailed`, `AccessDenied`, `EndpointNotAllowed`, `NotARegistry`, `PushDenied`, `CredentialNotFound`, `TooManyRedirects`

**Container `Waiting`**: `CheckpointNotReady`, `CheckpointUnavailable` (missing or not allowed), `RestoreFailed`

**Container `Terminated`**: `Migrated`

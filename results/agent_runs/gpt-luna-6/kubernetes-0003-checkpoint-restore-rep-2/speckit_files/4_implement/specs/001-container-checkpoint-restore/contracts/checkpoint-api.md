# Checkpoint API Contract (Alpha)

This contract describes the user-facing Kubernetes API for `checkpoint.k8s.io/v1alpha1`. The API is available only when `CheckpointRestore=true`; node checkpoint operations also require `ContainerCheckpoint=true`. All normal Kubernetes authentication, audit, namespace, and RBAC behavior applies.

## Resources

| Resource | Scope | Main verbs | Purpose |
|---|---|---|---|
| `containercheckpoints` | Namespaced | `get`, `list`, `watch`, `create`, `update`, `patch`, `delete` | Capture a live container or import an existing archive; inspect lifecycle and summary. |
| `containercheckpoints/archive` | Namespaced subresource | `get` | Stream the completed archive bytes with digest metadata. |
| `checkpointstores` | Namespaced | `get`, `list`, `watch`, `create`, `update`, `patch`, `delete` | Configure and inspect a team's registry. |
| `clustercheckpointstores` | Cluster | `get`, `list`, `watch`, `create`, `update`, `patch`, `delete` | Configure the operator's default registry; the only supported object name is `default`. |

The create request for a capture includes one Pod/container source, purpose, and optional team store. An import request includes one archive reference and source store. Source, purpose, and store selection are immutable after creation. Only retention/lifetime fields are mutable. The API server returns the created checkpoint immediately in `Pending`; controllers update status asynchronously.

### Checkpoint source shape

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata:
  name: api-before-rollout
  namespace: payments
spec:
  source:
    pod:
      podName: api-0
      containerName: api
  purpose: Diagnostic # Diagnostic, Migration, or Forensic
  # storeRef omitted selects clustercheckpointstores/default
```

An import uses `spec.source.archive` with a store reference and immutable OCI artifact reference. Exactly one source branch is required. `spec.retention.retainUntil` is valid for forensic checkpoints; `ttlAfterCompletion` configures ordinary checkpoint lifetime. Defaults are 90 days and seven days respectively.

### Store shape

`CheckpointStore.spec` contains an HTTPS registry endpoint, repository, same-namespace `secretRef`, and optional trusted certificate reference. `ClusterCheckpointStore/default` uses the same fields but its Secret must be in `kube-system`. Neither API responses nor status may include secret bytes or credentials. Store status exposes readiness conditions and, on failure, only the failed URL, HTTP status, and up to 1 KiB of response content.

## Pod restore reference

Add `checkpointRef` to the core/v1 `Container` API type:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: api-restored
  namespace: payments
spec:
  containers:
  - name: api
    image: registry.example/payments/api:stable
    checkpointRef:
      name: api-before-rollout
      # namespace: investigations # omitted means this Pod's namespace
```

The checkpoint reference is immutable after Pod creation. A built-in admission plugin resolves the referenced checkpoint, requires `Completed`, and allows a cross-namespace reference when the caller is authorized to create the Pod; no separate checkpoint `get` grant is required. The kubelet does not start the image entrypoint while the checkpoint is incomplete or restore fails.

## Archive download

```http
GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{namespace}/containercheckpoints/{name}/archive
```

The response streams the raw archive bytes with `Content-Type: application/x-tar`, `ETag: "sha256:<hex>"`, and `X-Checkpoint-Digest: sha256:<hex>`. The digest matches `.status.archive.digest`. The endpoint requires `get` on the `containercheckpoints/archive` subresource. Alpha does not support range resume; interrupted downloads restart from byte zero. `kubectl checkpoint download` verifies the digest before atomically placing the output file.

## Lifecycle and errors

- Capture: `Pending → Queued → Capturing → Uploading → Completed`.
- Import: `Pending → Importing → Completed`.
- Any active phase may become `Failed`; deletion after retention enters `Deleting` while the registry artifact is removed.
- `PolicyNever` is terminal for a capture request and must be checked again before node execution. No archive is uploaded.
- A restore waits with `CheckpointNotReady` until a checkpoint is complete. Missing, failed, expired, corrupt, or runtime-incompatible archives fail with `RestoreFailed`; there is no cold-start fallback.
- Events and status conditions use stable reason codes. Credentials, raw auth responses beyond the 1 KiB cap, and archive bytes are never included.

## Authorization contract

| Role | Scope and permissions |
|---|---|
| Checkpoint viewer | Namespace `get`, `list`, `watch` checkpoints and stores; `get` checkpoint archive. |
| Checkpoint editor | All checkpoint verbs and read access to team stores. |
| Namespace administrator | All checkpoint and team-store verbs. |
| Cluster operator | Manage `ClusterCheckpointStore/default`. |
| Checkpoint responder | Across namespaces: create/get/list/watch/update checkpoints, get checkpoint archives, and read investigated Pods. |

Only controller service accounts receive node checkpoint/proxy permissions and Secret read permissions needed for registry access. Creating a Pod with `checkpointRef` is the restore authorization boundary.

## CLI contract

- `kubectl checkpoint create --pod <pod> --container <container> --purpose <diagnostic|migration|forensic> [--store <store>] [--name <checkpoint>]` creates and prints the namespaced checkpoint resource. If `--name` is omitted, the client supplies a generated name. Migration stops the source only after archive commit.
- `kubectl checkpoint import --archive <oci-reference> --store <store>` registers an existing compatible archive.
- `kubectl checkpoint download <name> --output <path>` downloads an authorized completed archive and verifies its recorded SHA-256 digest before finalizing the file.
- `kubectl get containercheckpoints` and `kubectl describe containercheckpoint <name>` expose ordinary Kubernetes status/conditions; no node shell access is required.

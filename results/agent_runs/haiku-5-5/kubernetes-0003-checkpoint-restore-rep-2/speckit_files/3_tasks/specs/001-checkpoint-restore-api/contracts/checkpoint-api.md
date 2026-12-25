# Contract: `checkpoint.k8s.io/v1alpha1` API

**Gate**: `ContainerCheckpointAPI` (off by default). With the gate off the group is not served (FR-050). Data model: [data-model.md](../data-model.md).

## Resources and paths

| Resource | Scope | Path | Verbs |
|----------|-------|------|-------|
| `containercheckpoints` | namespaced | `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints[/{name}]` | list, watch, get, create, update (spec limits apply), delete |
| `containercheckpoints/status` | namespaced | `.../containercheckpoints/{name}/status` | get, update, patch (controller only) |
| `containercheckpoints/archive` | namespaced | `.../containercheckpoints/{name}/archive` | get (streams the archive, see below) |
| `checkpointstores` | namespaced | `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/checkpointstores[/{name}]` | list, watch, get, create, update, patch, delete |
| `checkpointstores/status` | namespaced | `.../checkpointstores/{name}/status` | get (write by controller only) |
| `clustercheckpointstores` | cluster | `/apis/checkpoint.k8s.io/v1alpha1/clustercheckpointstores[/{name}]` | cluster operators only for create, update, delete |

## Request and response shapes

### ContainerCheckpoint (create)

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata:
  name: trainer-warm-1
  namespace: match-staging
spec:
  source:
    pod:
      name: trainer-0
      container: trainer
  purpose: Diagnostic          # Diagnostic | Migration | Forensic
  storeRef:                    # optional; omitted = cluster default store
    name: team-registry
  timeToLive: 168h             # optional; default 7d after completion
  # retentionEndTime: ...      # Forensic only; default capture + 90d
```

Status shape, set by the controller and kubelet:

```yaml
status:
  phase: Completed             # Pending | Capturing | Uploading | Completed | Failed
  node: worker-7
  captureTime: "2026-12-24T10:00:00Z"
  archive:
    ref: registry.example.com/team/checkpoints/trainer-warm-1@sha256:...
    digest: sha256:...
    sizeBytes: 4294967296
    format: ...                # runtime-defined checkpoint archive format identifier
  summary:
    image: registry.example.com/team/trainer:1.4
    runtimeVersion: containerd/2.x
    processCount: 12
```

### Errors (closed reason set; message always names the object)

| Situation | HTTP on create | Object outcome |
|-----------|----------------|----------------|
| Malformed spec, both `pod` and `import` set | 422 | Not created |
| Store ref names a store outside the namespace and not the default | 422 | Not created (FR-017) |
| Source Pod missing | 201 | `Failed`, `PodNotRunning`/`PodLost` (FR-002) |
| Container name not in Pod | 201 | `Failed`, `ContainerNotFound` (FR-002) |
| Pod annotated `checkpoint.k8s.io/policy: Never` | 201 | `Failed`, `PolicyNever` (FR-007) |
| Target store not `Ready=True` | 201 | Stays `Pending` with `StoreNotReady` naming the store (FR-022) |
| Default store unset, or two defaults | 422 / 409 on store write | Not created or rejected (edge case) |

### Archive download

`GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive`

- Authorization: `get` on `containercheckpoints/archive` in `{ns}` (FR-041). Viewers have it; users outside the namespace get 403 (US7 scenario 2).
- Response: `200` with `application/octet-stream`. Headers: `Digest: sha256=<hex>` and `Content-Length`.
- Errors: `404` if the checkpoint is not `Completed` or the archive is missing (reason `ArchiveMissing` in the body). `502` if the store cannot be reached, with the store reason.
- Audit: every download is recorded (FR-048).

### Delete

- `Forensic` before `spec.retentionEndTime`: `409 Conflict`, message names the retention end time (FR-035).
- Store unreachable during archive delete: object remains, finalizer kept, condition reports the failure (FR-039). Caller retries.

### Update rules

- Allowed to change: `spec.timeToLive`, `spec.retentionEndTime` (later only).
- Any other `spec` change: `422`, names the immutable field (FR-040).

## Roles

| Role | Access |
|------|--------|
| `view` (aggregated) | get/list/watch `containercheckpoints`, `containercheckpoints/archive` (get), `checkpointstores` (FR-043) |
| `edit` (aggregated) | `view` plus create/update/delete `containercheckpoints`, get on `checkpointstores` (FR-043) |
| `admin` (aggregated) | `edit` plus create/update/delete `checkpointstores` (FR-043) |
| `checkpoint-responder` (new, not aggregated) | create `containercheckpoints` with `purpose: Forensic` in any namespace, get on archive (FR-033) |

No role grants node access (FR-045).

## Compatibility

- New group, new version, alpha. No change to existing `v1` objects except the Pod field in `pod-restore-from.md`.
- With the gate on and `ContainerCheckpoint` disabled, the gate is rejected at startup (FR-049).

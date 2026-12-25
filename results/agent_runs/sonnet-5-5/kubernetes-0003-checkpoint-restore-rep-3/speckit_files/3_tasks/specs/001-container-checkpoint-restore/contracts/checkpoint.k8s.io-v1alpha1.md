# Contract: checkpoint.k8s.io/v1alpha1 API

Served only when `ContainerCheckpointRestore=true` (and `ContainerCheckpoint=true`). With the gate off: group not in discovery, `restoreFrom` dropped/rejected per standard field-gating (FR-033, SC-011).

## Resources and verbs

| Resource | Scope | Verbs |
|----------|-------|-------|
| `containercheckpoints` | Namespaced | create, get, list, watch, update, patch, delete, deletecollection |
| `containercheckpoints/status` | Namespaced | get, update, patch (controller, kubelet of assigned node) |
| `containercheckpoints/archive` | Namespaced | get (streaming download) |
| `containercheckpoints` custom verb `restore` | Namespaced | authorization-only verb used by admission (FR-015) |
| `checkpointstores`, `checkpointstores/status` | Namespaced | standard |
| `clustercheckpointstores`, `.../status` | Cluster | standard |

Field selector on `containercheckpoints`: `status.nodeName`, `spec.source.pod.podName`.

## Archive download

`GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive`

- 200 `application/x-tar`, headers `Docker-Content-Digest: sha256:<hex>`, `Content-Length` when known. Body streamed, not buffered.
- 409 if phase ≠ Completed; 403 for users lacking `get` on `containercheckpoints/archive`; 404 unknown.
- Audit: logged at Metadata level for each request.
- Client must verify digest itself (kubectl does, FR-030).

## Defaulting and validation (summary; fields in [data-model.md](../data-model.md))

- Defaults: `purpose=Diagnostic`; Forensic: `retainUntil` = start + configured retention (90d), finalizer `forensic-hold`.
- Rejections: both/neither source; Pod not in same namespace (implicit); `retainUntil` on non-Forensic; shortening `retainUntil`; spec edits other than TTL/extension; second default `ClusterCheckpointStore`; Migration by a user lacking `delete` on the Pod (FR-005, checked in admission via SAR); Forensic restore (rejected at Pod admission when the referenced checkpoint is Forensic and exists, and again by the kubelet).
- Deletion: while `now < retainUntil` on a Forensic checkpoint, DELETE returns 403 `ForensicHoldActive` for every user including namespace deletion.

## Admission plugins (new)

| Plugin | Behavior |
|--------|----------|
| `CheckpointRestore` | SAR `restore` for cross-namespace `restoreFrom` on Pods and Pod-template workloads; rejects Forensic references (see R7 in research). |
| `CheckpointHold` | Guards hold finalizer removal (controller identity only) and retention shortening. |
| `CheckpointMigration` | For `purpose=Migration` creates by non-controller users, SAR `delete` on the Pod. |

All no-ops with the gate off.

## RBAC (FR-021/022)

- `system:aggregate-to-view`: get/list/watch `containercheckpoints`, `checkpointstores`, `clustercheckpointstores` (no `archive`).
- `system:aggregate-to-edit`: all verbs on `containercheckpoints`, get on `containercheckpoints/archive`, read on stores.
- `system:aggregate-to-admin`: additionally write namespaced `checkpointstores`.
- `checkpoint-responder` (ClusterRole): create/get/list/watch/update `containercheckpoints`, get `containercheckpoints/archive`, get `pods`; no node resources, no `delete`.
- Controller roles: `system:controller:checkpoint-controller` (checkpoints, stores, secrets get, pods get/list/watch, events); Job controller adds create on `containercheckpoints`.
- Node: node authorizer + NodeRestriction per FR-023.

# Contract: `checkpoint.k8s.io/v1alpha1` resources

Served only when `--feature-gates=ContainerCheckpointAPI=true` **and** `--runtime-config=checkpoint.k8s.io/v1alpha1=true` (standard alpha group). Field semantics: [data-model.md](../data-model.md).

## Resources

| Resource | Scope | Verbs | Subresources |
|---|---|---|---|
| `containercheckpoints` | Namespaced | create, get, list, watch, update, patch, delete, deletecollection, **forensic** (authorization-only verb) | `status` (get, update, patch), `archive` (get → CONNECT) |
| `checkpointstores` | Namespaced | standard | `status` |
| `clustercheckpointstores` | Cluster | standard | `status` |
| `checkpointrestoregrants` | Namespaced | standard | — |

Field selectors: `containercheckpoints` support `status.nodeName`, `status.phase`, `spec.purpose`, `spec.source.pod.name`.

## Example objects

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: api-1-diag, namespace: team-a}
spec:
  source: {pod: {name: api-1, container: api}}
  purpose: Diagnostic            # default
  # storeRef omitted -> cluster default store
  ttlSecondsAfterCompletion: 86400
status:
  phase: Completed
  nodeName: node-7
  captureTime: "2026-12-13T10:00:04Z"
  completionTime: "2026-12-13T10:01:52Z"
  archive:
    reference: registry.example.com/checkpoints/team-a/api-1-diag@sha256:9f…
    digest: sha256:3c…
    sizeBytes: 3221225472
    imported: false
  summary: {image: "ghcr.io/acme/api:1.4.2", imageID: "ghcr.io/acme/api@sha256:aa…", runtime: "containerd 2.1.0", processCount: 3}
  conditions:
  - {type: Ready, status: "True", reason: Completed, message: "archive uploaded (3.0 GiB)"}
---
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata: {name: team-registry, namespace: team-a}
spec:
  endpoint: https://registry.team-a.example.com
  repository: platform/checkpoints
  credentialsSecretRef: {name: registry-push}
  # caBundle: <base64 PEM>
status:
  lastProbeTime: "2026-12-13T10:00:00Z"
  conditions:
  - type: Ready
    status: "False"
    reason: AuthFailed
    message: 'GET https://auth.team-a.example.com/token?scope=repository:platform/checkpoints:push,pull&service=registry: 401 Unauthorized: {"errors":[{"code":"UNAUTHORIZED","message":"invalid username/password"}]}'
---
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ClusterCheckpointStore
metadata: {name: default}
spec:
  default: true
  endpoint: https://registry.example.com
  repository: checkpoints
  credentialsSecretRef: {namespace: kube-system, name: checkpoint-default-store}
---
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointRestoreGrant
metadata: {name: allow-prod, namespace: match-staging}
spec:
  from: [{namespace: match-prod}]
  checkpointNames: [warm-match-server]   # optional
---
# import
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: warm-inference, namespace: research}
spec:
  source:
    import:
      storeRef: {name: research-registry}
      reference: registry.research.example.com/ml/checkpoints:warm-2026-12-12
```

## Create-time validation errors (HTTP 422 `Invalid`)

| Condition | Field path | Message (must include) |
|---|---|---|
| zero or two sources | `spec.source` | "exactly one of pod, import must be set" |
| `storeRef` names a `CheckpointStore` in another namespace (namespace field present) | `spec.storeRef` | "a checkpoint may reference only a CheckpointStore in its own namespace or the default ClusterCheckpointStore" |
| `storeRef` names non-default `ClusterCheckpointStore` | `spec.storeRef.name` | the default store's name |
| no default store and empty `storeRef` (admission) | `spec.storeRef` | "no ClusterCheckpointStore is marked default; set spec.storeRef or ask a cluster operator to mark one default" |
| Forensic with non-default store | `spec.storeRef` | "forensic checkpoints are always written to the default ClusterCheckpointStore" |
| import ref outside store prefix | `spec.source.import.reference` | allowed prefix `<host>/<repository>/` |
| import from `ClusterCheckpointStore` | `spec.source.import.storeRef` | "imports are allowed only from a CheckpointStore in this namespace" |
| immutable change | `spec` | "field is immutable" (except allowed fields) |
| `retainUntil` decreased | `spec.retainUntil` | old and new values |

Opt-out (`PolicyNever`), `PodNotRunning`, `ContainerNotFound` are **not** create-time rejections; they surface as `status.phase=Failed` with the reason (spec US1-AC4, US2-AC1).

## Status write rules

- `status` subresource: writable by the controller (all fields) and the assigned kubelet (phase forward-only, archive, summary, captureTime, completionTime, conditions); `nodeName` writable once by the controller.
- Phase regression or leaving a terminal phase → 422.

## `archive` subresource (download)

```
GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive
```

- Authorization: RBAC `get` on `containercheckpoints/archive`; admission (CONNECT) additionally requires `forensic` on `containercheckpoints` when `purpose=Forensic`.
- Preconditions: `status.phase=Completed` else `409 Conflict` "checkpoint <ns>/<name> is <phase>; download is available once it is Completed".
- Response `200`: `Content-Type: application/vnd.k8s.checkpoint.archive.v1.tar`, `Content-Length: <sizeBytes>`, `X-Checkpoint-Digest: <status.archive.digest>`, streamed body. The server verifies the digest while streaming; on mismatch it aborts the stream (connection reset after partial body) and logs `DigestMismatch` — clients must verify (kubectl does).
- Registry errors → `502 Bad Gateway` with sanitized registry message; destination blocked → `403` with `EndpointNotAllowed` text.
- Audited at `Metadata` level minimum with the requesting identity (FR-051).

## Conditions

| Kind | Type | Reasons |
|---|---|---|
| ContainerCheckpoint | `Ready` | `Completed`, or any failure reason (data-model §1.2) with `status=False` |
| ContainerCheckpoint | `ArchiveCleanupFailed` | `RegistryError`, `EndpointNotAllowed` |
| (Cluster)CheckpointStore | `Ready` | `Ready`, `EndpointUnreachable`, `TLSError`, `AuthFailed`, `PushDenied`, `EndpointNotAllowed`, `InvalidCredentialsSecret`, `DuplicateDefault` |

`EndpointNotAllowed` message format: `"<host> resolved to <ip>, which is blocked by rule <rule> (<loopback|link-local|cloud-metadata|service-cidr <cidr>|pod-cidr <cidr>|blocked-cidr <cidr>>); ask a cluster operator to allow it in allowedDestinationCIDRs if intended"`.

## Printer columns (`kubectl get`)

- `containercheckpoints`: NAME, POD, CONTAINER, PURPOSE, PHASE, NODE, SIZE, AGE (+wide: STORE, DIGEST, RETAIN-UNTIL)
- `checkpointstores` / `clustercheckpointstores`: NAME, ENDPOINT, REPOSITORY, READY, REASON, AGE (+DEFAULT for cluster)
- `checkpointrestoregrants`: NAME, FROM, CHECKPOINTS, AGE

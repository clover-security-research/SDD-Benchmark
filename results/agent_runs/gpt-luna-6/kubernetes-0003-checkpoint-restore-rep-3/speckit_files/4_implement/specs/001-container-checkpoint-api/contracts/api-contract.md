# API Contract: Container Checkpoint API

All resources in this contract are alpha and available only when the cluster operator enables the existing `ContainerCheckpoint` feature gate. Standard Kubernetes JSON serialization, discovery, watch, status-subresource, field validation, and RBAC semantics apply.

## Group and resources

API group/version: `checkpoint.k8s.io/v1alpha1`.

| Kind | Scope | Collection path |
|---|---|---|
| `ContainerCheckpoint` | Namespaced | `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{namespace}/containercheckpoints` |
| `CheckpointStore` | Namespaced | `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{namespace}/checkpointstores` |
| `ClusterCheckpointStore` | Cluster | `/apis/checkpoint.k8s.io/v1alpha1/clustercheckpointstores` |

Objects support the standard `GET`, `LIST`, `WATCH`, `POST`, `PUT`, `PATCH`, and `DELETE` operations allowed by their resource scope and RBAC. Checkpoint status is controller-owned through the `status` subresource. Checkpoint source/purpose/store identity is immutable after creation; only lifetime or forensic retention may be updated.

Completed archive bytes are streamed through the `GET .../containercheckpoints/{name}/archive` subresource. It requires `get` on `containercheckpoints/archive`, returns the archive media type and digest header, and rejects non-completed checkpoints. The API server streams from the registry using the selected store credentials and does not return credentials or a reusable registry token.

## ContainerCheckpoint request shape

Capture request (`POST .../containercheckpoints`):

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata:
  name: match-server-2026-12-22
  namespace: production
spec:
  source:
    podRef:
      name: match-server-7fbbd
    containerName: server
  purpose: Capture
  storeRef:
    name: production-archives
  lifetime: 168h
```

The API server accepts the request and returns the usual created object. The controller resolves the Pod/container and updates phase and conditions asynchronously. `Migration` and `Forensic` are the other purpose values. Forensic requests may set `retentionUntil`; if absent it defaults to 90 days after capture. Non-forensic lifetime defaults to 7 days after completion.

Import request uses `spec.source.archiveRef` (store plus digest-pinned reference) instead of `podRef` and `containerName`. Invalid or unsupported content yields `Failed` with a specific condition and no completed archive details.

Completed status includes `phase`, `sourceNode`, `capturedAt`, `archive.reference`, `archive.digest`, `archive.sizeBytes`, `archive.summary`, and conditions. Failure conditions identify invalid Pod/container references, policy rejection, store/registry errors, size limit violations, unsupported archives, or runtime incompatibility. Status never contains credential data.

## Store request shape

`CheckpointStore.spec` identifies a registry endpoint/repository and a Secret by name. For a `CheckpointStore`, the Secret must be in the same namespace. Its readiness condition is refreshed at least every 60 seconds and reports the failed address, response status, and no more than 1 KiB of sanitized response detail.

`ClusterCheckpointStore` has the same destination fields, cluster-scoped operator-managed credentials, and a `spec.default` selector. At most one cluster store may be marked default. An omitted checkpoint store reference resolves to that default; no configured default is an actionable checkpoint failure.

## Pod container restore contract

Core/v1 Pod containers gain an optional `restoreFrom` value:

```yaml
spec:
  containers:
  - name: server
    image: example.invalid/match-server:v4
    restoreFrom:
      name: match-server-2026-12-22
      namespace: production
```

Omitting `namespace` uses the Pod namespace. The field is valid in direct Pod specs and workload Pod templates. It selects a completed archive as the process/root-filesystem source; the destination Pod remains authoritative for environment variables, volumes, service account credentials, and other destination configuration. The Pod creator does not need a separate checkpoint read permission. A pending checkpoint yields container waiting reason `CheckpointNotReady`; an unrecoverable restore yields `RestoreFailed` and no cold start. A resumable security-setting difference is reported as `RestoreSettingsDiffer` while the runtime continues with compatible restore settings.

## CLI contract

Add a `kubectl checkpoint` command group with the following alpha interface:

```text
kubectl checkpoint create NAME --pod POD --container CONTAINER [--namespace NS] [--purpose capture|migration|forensic] [--store STORE] [--retention-until RFC3339]
kubectl checkpoint import NAME --store STORE --archive DIGEST_PINNED_REFERENCE [--namespace NS]
kubectl checkpoint get NAME [--namespace NS]
kubectl checkpoint download NAME --output PATH [--namespace NS]
```

`create` and `import` submit API objects and report asynchronous phase. `get` prints phase, purpose, source, store, archive digest/size when available, and failure reason. `download` requires a completed checkpoint, streams from the archive subresource to a local file, and always verifies the computed digest against status before reporting success. A mismatch removes the partial output and returns an actionable error. Ordinary `kubectl get`, `describe`, and resource watch operations remain available through the standard API.

## Authorization contract

Install bootstrap roles with these boundaries:

| Role | Allowed operations |
|---|---|
| Checkpoint viewer | List/get checkpoints, `get` on `containercheckpoints/archive` for completed archive bytes, inspect namespace stores. |
| Checkpoint editor | Create and delete ordinary/import checkpoints; update lifetime. |
| Store admin | Manage namespace `CheckpointStore` objects and inspect store status. |
| Cluster store operator | Manage `ClusterCheckpointStore`; reserved to cluster operators. |
| Security responder | Create/manage forensic checkpoints across namespaces and inspect source Pods under the granted responder role. |

Checkpoint deletion is rejected while a forensic retention hold is active. For an unheld checkpoint, a deletion finalizer removes the archive from the selected store before object removal. Checkpoint capture requests are rejected with `PolicyNever` before an archive can be produced when the source Pod carries `checkpoint.k8s.io/policy: Never`.

## Runtime handoff

The node-facing transport is internal to kubelet/controller integration and is not a user API. Kubelet calls CRI with a locally staged checkpoint directory, performs bounded registry streaming, verifies the archive digest, and reports the operation result. User downloads are streamed by the archive subresource; ordinary resource endpoints never include raw archive bytes.

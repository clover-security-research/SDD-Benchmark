# API Contract: Container Checkpoint & Restore

## API group and resources

- API group/version: `checkpoint.k8s.io/v1alpha1`.
- `ContainerCheckpoint`: namespaced resource with `spec` and a writable `status` subresource.
- `CheckpointStore`: namespaced resource with `spec` and controller-owned readiness `status`.
- `ClusterCheckpointStore`: cluster-scoped resource with `spec` and controller-owned readiness `status`.
- Pod restore input: optional `restoreFrom` reference on a container in `core/v1`.
- All resource APIs and Pod restore behavior require `ContainerCheckpointRestore=true` and the existing `ContainerCheckpoint=true` capability. The new gate defaults to false.

## Object behavior

- A checkpoint request selects exactly one live source (Pod/container) or one imported archive.
- `source`, `storeRef`, `purpose`, and import identity are immutable after create. Only permitted TTL/forensic-retention fields can change.
- Create returns an asynchronous object. Clients watch `.status.phase` and `.status.conditions`; `Ready` means the archive is durable and digest-verified. `Failed` includes a stable reason and safe detail.
- Restore can reference only a Ready, unexpired checkpoint. A not-ready checkpoint leaves its container waiting with a specific reason. An incompatible or failed restore is terminal for that attempt and does not start the image entrypoint.
- Deletion uses a finalizer while an archive exists. A forensic checkpoint cannot be removed before its retention deadline. Successful deletion removes the artifact before final object deletion.
- A store's readiness status exposes the failed destination, HTTP response status, and a sanitized response excerpt capped at 1 KiB. It never includes auth headers, Secret values, or tokens.

## Archive subresource

The API server exposes a streaming `archive` subresource for an authorized kubelet/controller or user client. The subresource supports upload, download, and delete operations associated with one checkpoint. It does not persist request/response bodies in etcd. Upload is accepted only for an active request and is bounded by the configured maximum size. The server resolves the selected store and credentials internally. A successful upload records the immutable registry reference, digest, size, and verification result in status. Download verifies the complete artifact against the recorded digest before returning success; the transfer uses bounded memory and does not emit partial content after a digest mismatch.

The operation is covered by Kubernetes authentication, authorization, audit, and API-server request limits. Archive download permission follows checkpoint view permission; checkpoint mutation permission is separately enforced for create/update/delete. The implementation must define explicit request timeouts and streaming size limits compatible with the configured 64 GiB default maximum.

## Pod reference behavior

`restoreFrom` identifies a checkpoint name and optional namespace. If namespace is omitted, it is the Pod namespace. Pod creation remains authorized by the normal Pod create permission, as specified; the admission path validates reference syntax and the kubelet revalidates state before staging the archive. A reference to a non-Ready checkpoint does not authorize a cold start. Restore uses the destination Pod's supported restore-time settings, subject to CRI compatibility checks for captured process state.

## CLI contract

`kubectl checkpoint` provides purpose-specific capture, import, wait/status, archive download, and deletion workflows. The CLI creates/watches Kubernetes API objects and uses the archive subresource; it does not address a node IP or invoke the node-local kubelet endpoint. Download output is written only after digest verification completes.

## Authorization contract

- Viewers: get/list/watch and download checkpoint archives; cannot create or modify checkpoint/store objects.
- Editors: manage namespaced checkpoints.
- Namespace administrators: manage CheckpointStore objects and their same-namespace Secret references.
- Responders: create/manage forensic checkpoints across namespaces and view/download them; no node permissions.
- Cluster operators: manage ClusterCheckpointStore objects and operator credentials.
- Restore: authorized by the caller's ability to create the destination Pod, with no independent checkpoint-read check at Pod admission.


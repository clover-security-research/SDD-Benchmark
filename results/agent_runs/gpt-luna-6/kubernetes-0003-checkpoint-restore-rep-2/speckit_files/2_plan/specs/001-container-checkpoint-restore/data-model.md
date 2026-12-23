# Data Model: Container Checkpoint and Restore

The public API is `checkpoint.k8s.io/v1alpha1`. Public types are defined under `staging/src/k8s.io/api/checkpoint/v1alpha1`; internal types and validation follow the existing `pkg/apis/<group>` conventions. Archive bytes remain outside etcd in an OCI registry.

## ContainerCheckpoint

Namespaced API object representing one capture or one import. A live source checkpoint is created in the source Pod's namespace. Import records are created in the registering team's namespace.

### Spec

- `source` — required tagged union containing exactly one of:
  - `pod`: `podName` and `containerName`; container may be regular, running init, or ephemeral. Source Pod must be running when capture begins and must not have policy `Never`.
  - `archive`: selected store reference plus immutable OCI artifact reference/digest to import.
- `purpose` — required enum: `Diagnostic`, `Migration`, `Forensic`.
- `storeRef` — optional selected team store in the same namespace; omitted means cluster store `default`. A store reference becomes immutable on creation.
- `retention` — the only mutable part of the spec. `retainUntil` applies to forensic checkpoints; `ttlAfterCompletion` applies to ordinary checkpoints. Defaults are 90 days from capture and seven days from completion respectively.

### Status

- `phase` — `Pending`, `Queued`, `Capturing`, `Uploading`, `Importing`, `Completed`, `Deleting`, or `Failed`.
- `conditions[]` — standard Kubernetes conditions with stable reason values such as `PolicyNever`, `SourceUnavailable`, `CheckpointNotReady`, `StoreUnavailable`, `ArchiveTooLarge`, `ImportFailed`, and `RestoreFailed`.
- `captureNode`, `capturedAt` — set for live capture when known.
- `archive` — registry/repository reference by immutable OCI manifest digest, plus payload tar digest, media type, and byte size. The payload digest is the SHA-256 of the bytes returned by the archive download subresource. Present only after the artifact has been committed and verified.
- `workloadSummary` — source image, runtime handler/compatibility identifier, container name, capture time, and sanitized runtime summary. It does not contain credentials, volume contents, or process memory.
- `storeCheck` — for store objects only (see below); checkpoint status never exposes registry auth details.

### Validation and transitions

- Exactly one source branch is set. Pod source is in the checkpoint namespace. Store refs and source/purpose are immutable after creation; only retention fields can be patched.
- `Completed` requires an archive digest, byte size, summary, and a successful upload/import condition. `Failed` never contains a successful archive reference unless a completed artifact already existed before a later deletion error.
- Normal transitions are `Pending → Queued → Capturing → Uploading → Completed`; imports use `Pending → Importing → Completed`. Any nonterminal phase may transition to `Failed`. A completed object enters `Deleting` only after retention permits deletion and artifact cleanup begins.
- Captures for the same Pod UID/container ID are serialized by the controller. A pending request remains queued until the active request terminates.
- Migration requests do not stop/delete the source until the registry artifact has committed and digest verification succeeds. Diagnostic captures leave the source running.
- Forensic retention blocks ordinary deletion until `retainUntil`; an authorized update may extend that date.

## CheckpointStore

Namespaced team registry configuration.

### Spec

- `endpoint` — registry origin; HTTPS is required by default.
- `repository` — OCI repository path.
- `secretRef` — required name of a Secret in the same namespace containing registry credentials.
- `trustedCA` — optional reference to trusted certificate data (or an allowed Secret key); trust data is never copied to status.

### Status

- `conditions[]` — `Ready=True` only after connectivity, authentication, and push authorization checks succeed.
- `lastChecked`, `observedGeneration`, and sanitized `failure` with failed URL, HTTP status, and at most the first 1 KiB of response content.

Store checks run at creation and recur at least once every 60 seconds. A check probes registry access, authentication, and push authorization by starting and canceling a registry blob-upload session; it leaves no probe artifact. Credentials, authorization headers, response bodies beyond the cap, and secret data are excluded from events/logs/status. Failure URLs omit userinfo, query parameters, and fragments.

## ClusterCheckpointStore

Cluster-scoped singleton named `default`, managed only by cluster operators. It has the same endpoint, repository, trust, and status concepts as `CheckpointStore`, but its credential Secret must be in `kube-system`. It is selected whenever a checkpoint omits `storeRef`.

## Pod container checkpoint reference

Add optional `checkpointRef` to the core/v1 container configuration. It contains `name` and optional `namespace`; namespace defaults to the Pod namespace. The reference is immutable after Pod creation. Admission resolves it and requires a `Completed` checkpoint. When the checkpoint is not complete, kubelet reports `CheckpointNotReady` and does not execute the image entrypoint. Restore failure reports `RestoreFailed`; it must not cold-start.

The runtime checkpoint owns process, memory, open-file, and root-filesystem state. The destination Pod supplies environment, mounts, volumes, and service identity according to the runtime restore contract. Volumes are not archived. Runtime-owned security settings remain authoritative; declared mismatches produce a `RestoreSettingsDiffer` event.

## Relationships

```text
ContainerCheckpoint --uses--> CheckpointStore (same namespace)
ContainerCheckpoint --defaults to--> ClusterCheckpointStore/default
ContainerCheckpoint --captures--> Pod/container (same namespace)
Pod/container --restores from--> ContainerCheckpoint (same or another namespace)
CheckpointStore --reads credentials from--> Secret (same namespace)
ClusterCheckpointStore/default --reads credentials from--> Secret (kube-system)
```

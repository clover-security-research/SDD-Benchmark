# Data Model: Container Checkpoint & Restore API

This model describes the alpha API contract at a design level. Exact Go field names, serialization tags, defaults, and validation markers belong in the API types and validation implementation generated/maintained with normal Kubernetes workflows.

## ContainerCheckpoint

Namespaced immutable request and result record for a captured or imported container archive.

### Spec

- `source`: source Pod reference, including namespace and UID, plus container name. A normal request resolves to a running Pod in the checkpoint namespace. A responder request may name a source Pod in another namespace.
- `purpose`: `Diagnostic`, `Migration`, or `Forensic`.
- `storeRef`: optional immutable reference to a CheckpointStore or ClusterCheckpointStore. If omitted, resolve the cluster default at creation and persist the selected reference.
- `import`: optional import source containing the configured store reference and immutable archive locator/digest. Mutually exclusive with live `source`.
- `ttlSecondsAfterFinished`: ordinary checkpoint lifetime, defaulted to seven days after Ready. Mutable after creation for non-forensic checkpoints.
- `retentionUntil`: forensic hold deadline, defaulted to 90 days after Ready. Mutable only to extend/adjust retention through authorized responder access; deletion is blocked before this time.

### Status

- `phase`: `Pending`, `Capturing`, `Uploading`, `Importing`, `Ready`, `Failed`, or `Deleting`.
- `conditions`: typed readiness/progress/failure conditions with stable reason codes, transition times, and actionable messages.
- `sourceNodeName`, `sourcePodUID`, `containerName`, and `captureTime`: capture provenance; import records the producer metadata available in the archive.
- `archive`: immutable registry artifact reference, SHA-256 digest, byte size, media type, and verification time. No credentials or archive bytes.
- `image`, `runtimeSummary`, and runtime compatibility metadata: enough information to explain and validate restore compatibility without exposing process memory or secrets.
- `completionTime` and `expirationTime`: controller-computed lifecycle timestamps.

### Validation and transitions

- Exactly one of `source` or `import` is set. Source/container/store/purpose cannot change after creation.
- At most one non-terminal capture may own a `(source Pod UID, container name)` key. Further requests remain Pending and are reconciled after the active request terminates.
- A source must exist, be running, and contain the named regular/init/ephemeral container. `checkpoint.k8s.io/policy: Never` rejects all purposes before archive creation.
- `Ready` requires an uploaded/readable artifact whose observed digest and size match recorded status. `Failed` records a typed reason and never authorizes restore.
- State progression: `Pending → Capturing → Uploading → Ready`; import uses `Pending → Importing → Ready`. Any active state may transition to `Failed`; deletion may enter `Deleting` and stays until the archive deletion finalizer completes.
- Migration may stop its source only after the Ready transition. Diagnostic and forensic captures keep the source running.
- Forensic deletion is rejected/held before `retentionUntil`. Ordinary expiration and eligible forensic deletion remove the registry artifact before final object removal.

## CheckpointStore

Namespaced registry configuration managed by namespace administrators.

- `spec.registry`: registry endpoint and trust configuration; credentials are not embedded.
- `spec.secretRef`: Secret name and key mapping in the same namespace.
- `spec.probeIntervalSeconds`: readiness probe period, default 60 seconds.
- `status.conditions`: usable/unusable state, last probe time, sanitized failed destination, response status and at most 1 KiB of safe response text. Secret data and auth headers are excluded.
- The referenced Secret must be in the store namespace. Store configuration and credentials are readable by the checkpoint control-plane component only.

## ClusterCheckpointStore

Cluster-scoped registry configuration managed by cluster operators.

- Fields parallel `CheckpointStore` but reference operator-managed credentials/configuration.
- `spec.default`: whether this store is the default destination. Validation/storage must enforce that no more than one object has this value set.
- Status follows the same sanitized readiness contract as CheckpointStore.
- Namespace users can select the default by omission but cannot read its credential material or modify the object.

## Pod container restore reference

An optional immutable `restoreFrom` reference on a container specification.

- Contains checkpoint name and optional namespace; omission of namespace means the Pod namespace.
- Applies to regular/init/ephemeral container schema only where runtime restore is supported; Pod templates preserve the reference without a separate controller API.
- The checkpoint must be Ready and not expired. Missing, pending, failed, expired, corrupt, or incompatible checkpoints produce an explicit waiting or failure status; the kubelet must never fall through to image entrypoint startup.
- The restore uses captured process state. CRI currently requires process-defining values such as environment and process credentials to match; restore-time Pod configuration supplies supported mounts, resource settings, and security constraints.

## Checkpoint archive

Opaque CRI payload stored as a digest-pinned OCI artifact outside etcd.

- Identified by registry artifact reference, digest, size, and media type.
- May include process tree, memory, open files, and root filesystem changes; it never includes persistent or ephemeral volume contents.
- Secret bytes and registry credentials are not part of the artifact metadata exposed through the Kubernetes API.
- Archive transfer and deletion are external side effects tracked through checkpoint status and a finalizer.

## Relationships

```text
ContainerCheckpoint --source--> Pod/container
ContainerCheckpoint --storeRef--> CheckpointStore | ClusterCheckpointStore
Pod container --restoreFrom--> Ready ContainerCheckpoint
ContainerCheckpoint --archive--> digest-pinned OCI artifact
CheckpointStore --secretRef--> Secret (same namespace)
ClusterCheckpointStore --credentialRef--> operator-managed credential source
```

# Alpha Interface Contract

## API discovery and writes

The base path is `/apis/checkpoint.k8s.io/v1alpha1`. Namespaced resources are `namespaces/{namespace}/containercheckpoints` and `namespaces/{namespace}/checkpointstores`. The cluster resource is `clustercheckpointstores`. Support standard list/watch, object CRUD and system-only status writes. Mutations use Kubernetes validation and conflict semantics. The feature is discoverable only when ContainerCheckpointAPI and ContainerCheckpoint are enabled.

A capture specifies `spec.source.pod.name` and `spec.source.pod.container`. An import specifies `spec.source.import.reference` and an authorized store containing that repository. Optional `spec.purpose` is Diagnostic (default), Migration or Forensic. Optional `spec.storeName` selects a team store. System status contains phase, conditions, assigned node and capture time where applicable, and completed `status.archive.reference`, `digest`, `sizeBytes` and available summary. The reference pins the OCI manifest. The digest is the SHA-256 of the tar bytes.

A team store specifies `spec.endpoint`, `spec.repository`, `spec.credentialSecretRef.name` and optional `spec.caBundle`. A cluster store uses operator-configured credentials and `spec.default` for designation. Use Ready=False reasons AuthenticationFailed, PermissionDenied, ConnectivityFailed or ProbeTimeout as applicable. Publish only safe URL components, HTTP status and at most 1 KiB of sanitized response text when available.

## Restore and node operations

Set a container's `restoreFrom.checkpoint.name` and optionally `namespace` in a Pod or workload template. For cross-namespace releases, the source owner manages grant entries through the checkpoint's dedicated `restoregrants` subresource. Each entry names a destination namespace and ServiceAccount. Grant revocation affects subsequent restore attempts and cached reuse. A new workload supplies its own image, security context, mounts, environment for runtime setup and ServiceAccount material. The runtime uses destination credential mounts and rejects a captured configuration it cannot safely remap. Captured process memory retains its original contents.

Node-facing operation endpoints take an assigned checkpoint UID for capture or a bound Pod UID and container for restore. Authenticate node identity, resolve current objects server-side, and enforce node assignment, source identity, grant and destination policy as applicable. Return scoped operation handles backed by bounded pins. Completion/status writes require the active attempt identity. Team store secrets remain with the broker. Broad checkpoint list and Secret read permissions are unnecessary for kubelets.

CRI restore must negotiate support, validate format/runtime/host/image compatibility and report effective settings for destination policy review before starting anything. The restore operation consumes the same verified archive and validated destination configuration as preflight. If unavailable or unsuccessful, kubelet never calls the normal image-start path for that reference.

## Archive download and CLI

`GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{namespace}/containercheckpoints/{name}/archive` requires independent `get` permission on `containercheckpoints/archive`. Return the original tar stream for a completed checkpoint, with length and digest metadata tied to the immutable object identity. Use 403 for authorization denial, 404 for an absent checkpoint, 409 for unavailable checkpoint state and a server error for upstream transfer failure detected before streaming. Abort a corrupted or interrupted stream. Keep credentials and signed registry URLs server-side.

- `kubectl checkpoint POD -c CONTAINER [--store STORE] [--migrate | --forensic [--retain DURATION]]` submits a checkpoint and prints its resource name. Migration requests require scoped stop authorization. The retention duration resolves from capture time. Without `--retain`, forensic retention defaults to 90 days.
- `kubectl checkpoint download NAME -o PATH` reads checkpoint metadata and the independently authorized archive, hashes stream bytes against the published digest and publishes the file atomically only after verification. A retry starts a new download.

Metadata viewers, ordinary checkpoint editors, team store administrators, responders and cluster operators receive the permissions described in the spec via scoped RBAC. Audit resource writes and archive reads through existing policy. Emit checkpoint events Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted, and Pod events Restored, RestoreFailed and RestoreSettingsDiffer. Publish bounded-cardinality result and purpose counters and capture/restore duration and archive-size histograms.

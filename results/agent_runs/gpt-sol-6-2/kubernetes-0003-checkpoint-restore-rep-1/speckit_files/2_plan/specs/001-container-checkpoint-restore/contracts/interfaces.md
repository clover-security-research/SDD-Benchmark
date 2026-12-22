# External Interfaces

## Kubernetes API

Under /apis/checkpoint.k8s.io/v1alpha1, serve namespaced containercheckpoints and checkpointstores and cluster-scoped clustercheckpointstores, with status subresources. Checkpoint capture and import share the creation endpoint and use the source union in the [data model](../data-model.md). Explicit storeRef selects a same-namespace store. Omission resolves to the operator default. Users cannot set assignment or completion via spec.

GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{namespace}/containercheckpoints/{name}/archive returns an unchanged tar stream, Content-Type application/vnd.k8s.checkpoint.v1.tar, Content-Length and X-Kubernetes-Checkpoint-Digest containing the tar digest. Require explicit get permission on containercheckpoints/archive and completed, accessible artifact state. Return a Kubernetes Status on failure before streaming and terminate the stream on a mid-transfer failure. Keep registry URLs and credentials out of response headers.

Metadata access aggregates to view. Edit adds ordinary checkpoint management, admin adds namespace store management and operators control cluster store writes. The independently bound checkpoint-responder ClusterRole adds forensic create/read, protected hold extension, archive read and Pod read. Check caller authorization separately for purpose, import/store use and grant mutations. Give nodes access to their assigned capture work and narrowly scoped data for live bound-Pod restore. Only the assigned node writes capture progress and the API validates each transition. Keep normal audit policy for archive, resource and subresource access.

## Pod, Job and runtime

Use restoreFrom.checkpoint.name and optional namespace in supported container and workload template entries. A restore access request identifies a bound Pod UID and container. The server resolves the Pod's submitted reference and validates its node and source grant before providing access. Grant removal or namespace UID mismatch blocks subsequent starts even on a cache hit. Missing or incomplete checkpoints surface CheckpointNotReady. Integrity, capability, policy and runtime failure surface RestoreFailed. A permitted effective-settings difference emits RestoreSettingsDiffer.

Use a Job template's parent Job annotation checkpoint.k8s.io/migrate-on-preemption: "true" for the bounded notice integration. A replacement inherits the handoff from the same Job UID and completion slot. Unsupported ambiguous slots use ordinary Job behavior.

Extend staged CRI with explicitly advertised prepare/restore capability. Pass the verified local archive, expected base image identity and destination sandbox/container config to prepare. Return an opaque prepared handle and effective security settings before process execution. Start only the admitted handle. Abort must remove prepared state and retries must be fenced by attempt. Destination mounts, environment configuration and ServiceAccount projection come from the destination Pod. Memory retains capture-time values already present in the process.

## OCI and operator settings

Each capture uses a single OCI image manifest with artifactType application/vnd.k8s.checkpoint.v1.tar and a single layer of that media type. Imports validate manifest and layer digests, byte length, format and runtime metadata. Store probes surface Ready and actionable reasons for credential, TLS, connectivity or repository write failures, with last probe time, sanitized URL and HTTP status where available, and at most 1 KiB of safely disclosable response text.

Component configuration exposes probe interval (60 seconds), ordinary TTL (seven days), forensic retention (90 days), archive size cap (64 GiB), kubelet checkpoint directory and restore enablement (true with the API gate). Both gates are required. Existing kubelet checkpoint authorization continues to apply and the Never annotation applies to both capture paths when the API gate is active.

## kubectl

- kubectl checkpoint POD -c CONTAINER creates a Diagnostic request and prints its checkpoint name.
- kubectl checkpoint POD -c CONTAINER --migrate requests Migration.
- kubectl checkpoint POD -c CONTAINER --forensic --retain=400d requests a forensic duration. Reject conflicting purpose flags.
- kubectl checkpoint download NAME -o file.tar writes a same-directory temporary file, checks length and digest, and publishes it atomically on success. On failure, remove the temporary file and return an error. Retry starts at byte zero.

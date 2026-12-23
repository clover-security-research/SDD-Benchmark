# Data Model: Container Checkpoint API

This design adds built-in Kubernetes resources in `checkpoint.k8s.io/v1alpha1`. The versioned API structs live under `staging/src/k8s.io/api`; validation, conversion, storage, and generated clients follow the normal Kubernetes API machinery layers.

## ContainerCheckpoint

Namespaced record of a capture or imported archive. Its spec is immutable after creation except for the appropriate expiry/retention field. Status is controller-owned.

| Field | Shape | Validation and behavior |
|---|---|---|
| `metadata.namespace/name` | Kubernetes object identity | Created in the source Pod namespace for captures and forensic captures; import uses the requested namespace. |
| `spec.source.podRef` | `{namespace?, name}` | Set for a capture. Namespace defaults to the checkpoint namespace. Controller resolves the Pod and records its UID to prevent name reuse from changing the source. |
| `spec.source.containerName` | string | Required for capture; must identify a regular, init, or ephemeral container on the referenced running Pod. |
| `spec.source.archiveRef` | `{storeRef, reference}` | Set for import instead of `podRef`; archive reference is digest-pinned. |
| `spec.purpose` | `Capture`, `Migration`, or `Forensic` | Required for Pod capture. `checkpoint.k8s.io/policy: Never` rejects all three before node/registry work. Import is an operation, not a capture purpose. |
| `spec.storeRef` | namespaced or cluster store reference | Optional; namespace store must be in the checkpoint namespace. Omitted means the one cluster default store. |
| `spec.lifetime` | duration | Non-forensic only; defaults to 7 days from completion. Can be changed after creation. At expiry, archive is removed and status becomes `Expired`. |
| `spec.retentionUntil` | timestamp | Forensic only; defaults to 90 days after capture. Can be changed by an authorized responder. Delete is rejected while the timestamp is in the future. |
| `status.phase` | `Pending`, `Capturing`, `Importing`, `Completed`, `Failed`, `Expired` | Controller transition. Reconciliation retries transient failures; a terminal failure has an actionable condition and no completed archive reference. |
| `status.sourceNode` | string | Set once source Pod placement is resolved. |
| `status.capturedAt` | timestamp | Set after successful capture; absent for imports unless archive metadata supplies a capture time. |
| `status.archive.reference` | digest-pinned registry reference | Set only after successful push/import and digest verification. |
| `status.archive.digest` | `sha256:<hex>` | Digest of the archive payload; checked during upload, download, and CLI download. |
| `status.archive.sizeBytes` | non-negative integer | Enforced against the configured maximum (64 GiB default) while streaming. |
| `status.archive.summary` | bounded structured summary | Source image, runtime handler/format identity, and supported summary metadata. Never includes environment values, credentials, or archive contents. |
| `status.conditions` | standard Kubernetes conditions | Includes operation success/failure and actionable reason/message. Registry response detail is capped at 1 KiB. |

The status archive reference and digest are unavailable until data is safely present in the registry. For migration, the source is stopped only after this point. Failed and not-ready checkpoint references cannot trigger cold-start fallback.

The node operation coordinator keys active capture work by source Pod UID and container name. A second request for the same container remains pending and is not sent to CRI until the first operation finishes.

## CheckpointStore

Namespaced registry destination managed by a namespace admin.

| Field | Shape | Validation and behavior |
|---|---|---|
| `metadata.namespace/name` | Kubernetes object identity | Namespace scope is the credential boundary. |
| `spec.registry` | OCI registry endpoint | HTTPS by default; only explicit supported endpoint configuration is accepted. |
| `spec.repository` | registry repository name | Must be a valid OCI repository reference. |
| `spec.credentialSecretRef.name` | Secret name | Required for authenticated stores; Secret must be in the same namespace. Secret data is never copied to status. |
| `status.conditions[Ready]` | boolean condition | Refreshed at least once per minute; includes reason, failed address, response status, and at most 1 KiB of sanitized response detail. |
| `status.observedGeneration` | integer | Identifies the spec generation last probed. |
| `status.lastProbeTime` | timestamp | Time of latest successful or failed probe. |

## ClusterCheckpointStore

Cluster-scoped registry destination managed by cluster operators. It uses the same endpoint, repository, credential, and readiness fields as `CheckpointStore`, but credentials are operator-managed. Admission/storage validation ensures there is at most one object marked as the default. A checkpoint with no explicit store resolves to that default; if none is ready/configured, the checkpoint fails with a store configuration condition.

## Pod restore reference

Add optional `spec.containers[].restoreFrom` to the core/v1 container API:

| Field | Shape | Validation and behavior |
|---|---|---|
| `name` | checkpoint name | Required DNS subdomain resource name. |
| `namespace` | namespace name | Optional; omitted means the Pod's namespace. Cross-namespace references are allowed under the spec's Pod-create authorization model. |

The reference is usable from a direct Pod or any Pod template. If its checkpoint is not `Completed`, kubelet keeps the selected container waiting with reason `CheckpointNotReady`. If runtime restore fails, the container reports `RestoreFailed`; kubelet does not invoke the image entry point as a fallback. A security settings difference emits `RestoreSettingsDiffer` and restore continues only if the runtime can resume the process.

## State transitions

```text
Pending ── capture request ──> Capturing ── upload verified ──> Completed
   │                               │                              │
   └── import request ──> Importing ── verification passed ──────┘
                                   └── permanent error ──> Failed
Completed ── non-forensic lifetime passed; archive cleanup ──> Expired
```

Forensic objects use `Completed` until retention has elapsed; they remain protected from deletion while the hold is active. A successful explicit delete then removes the archive through a finalizer. Store readiness is an independent condition and does not rewrite completed checkpoint status when a registry later becomes unavailable.

## Relationships

- A `ContainerCheckpoint` refers to one source container and exactly one selected store.
- A `CheckpointStore` refers only to credentials in its own namespace.
- A `ClusterCheckpointStore` is the optional default for checkpoints without `spec.storeRef`.
- A Pod container may reference a completed checkpoint in the same or another namespace.
- An OCI artifact carries the runtime-defined archive payload and the metadata needed for digest, size, source-image, and format reporting.

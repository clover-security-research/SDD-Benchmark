# Phase 1 data model

All resources have TypeMeta, ObjectMeta and a separate status strategy. Use metav1.Time, observedGeneration and conditions keyed by type. Ignore caller status at creation. Guard transitions with UID and resourceVersion preconditions.

## ContainerCheckpoint

Namespaced. Immutable spec except lifetime. Exactly one of the following sources is required.

- `spec.source.pod.{name,containerName}` identifies a local regular, init or ephemeral container. Server resolves and pins Pod UID at submission. Persist missing-source failure without later name lookup. Record nodeName and containerID for a running instance of a Running Pod.
- `spec.source.import.{storeRef,artifact}` selects an existing in-repository manifest by tag or digest. Resolve once to a digest. For local captures use optional `spec.storeRef`. Omission selects the cluster default. Reject duplicate selectors, traversal and foreign repositories.

Purpose is Diagnostic by default, Forensic or Migration. Reject Migration on import because there is no source to stop. Non-forensic `ttlSecondsAfterCompletion` is nonnegative and defaults to 604800. Forensic `retainUntil` is an absolute minimum, extend-only. Optional immutable `retainSeconds` expresses a duration from capture (registration for imports), default 7776000 when no deadline supplied. Reject mixed or overflowing lifetime forms on creation. Allow later absolute extensions. Labels remain mutable.

Status contains phase, conditions, source binding, resolved store kind/name/UID and repository, attempt ID, captureTime, completionTime, effective hold deadline, archive {reference, manifestDigest, digest, sizeBytes}, summary {image, runtime, processCount}. Keep private cleanup coordinates for staged uploads separate from published archive. Never persist credentials.

| Transition | Owner and invariant |
|---|---|
| Pending → Capturing | Controller binds store and node. Assigned kubelet locks Pod UID/container through upload, live-reads Pod and verifies UID, running ID and policy immediately before CRI. Contenders stay Pending and repeat checks. Never yields PolicyNever for all purposes. |
| Capturing → Uploading | Node records capture time, emits Captured, inspects unchanged tar and enforces size. Diagnostic and Forensic leave source running. |
| Uploading → Completed | Verify committed manifest and blob, emit Uploaded. Migration first persists stop intent, suppresses restart of that instance and confirms stop after upload. Publish complete metadata atomically. |
| Pending → Completed | Import controller verifies manifest, size, blob hash and summary, emits Imported. No node assignment. |
| Active → Failed | Record specific cause and CaptureFailed for capture errors. No usable reference. On restart reconcile committed uploads and stop intents by attempt ID before retry. Fail ambiguous lost captures. Always cancel partial uploads and remove scratch files, including startup scavenging. |

## Stores and shared archives

CheckpointStore is namespaced. ClusterCheckpointStore is cluster-scoped. Spec includes HTTPS endpoint, repository prefix, optional caBundle, secretRef and cluster-only default flag and pullSecretRef. Team Secret namespace is implicit. Operator references include namespace. Status contains lastProbeTime and Ready reason/message. Pin location while referenced, allow credential rotation and block premature store removal with cleanup finalizers. Serialize default assignment by atomic creation of one well-known operator Lease keyed to store identity before accepting a default. Reconcile abandoned reservations against live writes and fail closed during uncertainty.

Install cleanup and forensic-hold finalizers at creation as applicable. Reject deletion, collection bypass, hold stripping, replacement or shortening during protection, including pending forensic work. Release failed captures without evidence. At expiry re-read extensions under optimistic concurrency, remove hold only and permit authorized deletion. Schedule TTL deletion from completion for other purposes.

Serialize registration and cleanup by canonical registry/repository/manifest digest using operator Leases. Persist claims before publishing, recheck live references under lock including pending claims and deleting peers. Elect one last cleanup owner for concurrent deletions. Release shared claims without deleting live content. Delete last manifest including imports, leave shared layers to registry GC. Treat absence as success, emit ArchiveDeleted on confirmed removal. Preserve location and finalizer with CleanupPending and backoff on outages. Recover interrupted work before admitting competing claims.

## Workload state

Regular Container.restoreFrom.checkpoint has name and optional namespace. Resolve omitted namespace at Pod use. Require image and valid names. Reject init and ephemeral restore. Bind an attempt to checkpoint UID and digest. Keep each replica's writable state private.

Job spec.checkpointOnPreemption selects a regular container by name. A trusted notice adapter sets a protected Pod annotation `checkpoint.k8s.io/preemption-deadline` in RFC3339 UTC. Job status records source UID, optional completion index, checkpoint UID/name, deadline and replacement claim. Deduplicate notices, reserve that slot during upload, then retire source and inject the reference into one replacement Pod after completion. Reconcile by owner and claim before retrying creation. Respect parallelism, podFailurePolicy and podReplacementPolicy. On timeout or failed upload release reservation, report failure and leave source running unless independently evicted.

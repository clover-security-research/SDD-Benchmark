# Data Model

## ContainerCheckpoint

Namespaced. Spec contains exactly one of source.pod (name and container) or source.import (repository-relative immutable manifest digest), optional storeRef (scope and name), purpose (Diagnostic by default, Migration or Forensic), ttlSecondsAfterCompletion, retainUntil and allowedRestoreNamespaces (name and UID entries). Source, store selection and purpose are immutable. Imports use Diagnostic and can never trigger a stop. Hold changes require responder permission and may only extend the persisted deadline. Grant mutations require separate authorization in the source namespace.

Status contains phase, conditions and timestamps, resolved store UID/repository, source Pod UID/node/container ID, attempt identity and completion time. Archive metadata contains canonical digest-qualified manifest reference, tar digest and byte size. Summary contains available source image identity, runtime and process count. Capture status includes node and capture time. Summary excludes captured runtime config and process data.

- Capture transitions Pending → Capturing → Uploading → Completed. Import transitions Pending → Completed after streaming verification. A terminal error transitions an unfinished checkpoint to Failed with a stable reason and safe message.
- Publish and confirm the durable artifact claim before exposing Completed. Migration records publication and stop progress durably while Uploading. Recovery reconciles the same fenced attempt before allowing further work.
- Set forensic default deadline to capture time plus 90 days. Reject early deletion, including collection deletion and namespace cleanup paths, or retain the protected object and archive through a finalizer where deletion is already pending. Protect in-flight forensic publication until the deadline is established.
- For other checkpoints, default to a seven-day TTL measured from completion. TTL edits recalculate eligibility. A deleting object's finalizer releases its claim and retries safe cleanup, surfacing errors in a condition and Event.

## CheckpointStore and ClusterCheckpointStore

Store spec contains HTTPS registry URL, repository, registry Secret reference and optional CA bundle. A namespace Secret reference resolves in the store namespace. Operators configure cluster store credential sources with separate node and control-plane policy. Only the cluster store named default may set the default flag. Its repository prefix expands by namespace and checkpoint name. Store status holds observedGeneration, Ready condition and lastProbeTime. Probe results update the same generation only and discard stale credential results.

## Artifact and reference claims

Use canonical registry/repository plus manifest digest as the durable ledger key. Track managed or external ownership, immutable tar digest/size, checkpoint UID claims and any active publication or deletion reservation. Commit claim transitions with optimistic concurrency. A cleanup reservation blocks new claims until the manifest delete is reconciled. A surviving claim protects the entire manifest and tar. Treat uncertain ownership as external. Alpha imports always preserve external ownership.

## Restore reference and migration handoff

Container restoreFrom.checkpoint contains name and optional namespace, defaulted to the Pod namespace. Bind each attempt to Pod UID, container and assigned node, plus the resolved checkpoint UID and archive digest. Name reuse must not redirect an in-flight attempt. Node cache entries are byte caches and carry no authorization. Record a migration handoff keyed by Job UID and completion slot with source Pod UID, attempt, notice deadline and completed checkpoint UID. Only a completed handoff can be selected for replacement.

# Phase 1 data model

## ContainerCheckpoint

Namespaced metadata.uid identifies a request. No source owner reference. Validate the following union at admission and reject unknown purposes, empty names, malformed digests and incompatible lifetime fields.

| Field | Rule |
|---|---|
| spec.source.pod | name and containerName in the request namespace. Resolve live Pod UID, node and runtime container ID once at submission into server-owned binding data. Require Running and a running regular, init or ephemeral status. |
| spec.source.import | Mutually exclusive with pod. Require a repository-relative reference within the resolved store. No node binding. Diagnostic registration only. |
| spec.storeName | Local name or omitted for cluster default. Freeze store UID, endpoint, repository, trust and credential reference at admission. Rotate Secret contents by name. |
| spec.purpose | Diagnostic by default, Migration or Forensic for Pod sources. |
| spec.ttlSecondsAfterCompletion | Nonnegative integer for ordinary records, default 604800. Zero schedules immediate cleanup. |
| spec.retentionSeconds | Positive forensic duration, default 7776000. Extensions only, relative to original capture. |
| status | phase, conditions with reason/message and transition time, nodeName, capturedAt, completedAt, retainUntil, archive and summary. Reserve binding and controller fields against user writes. |

Freeze spec except the applicable lifetime. Permit authorized labels. Protect binding, hold, cleanup finalizer and controller metadata on every update, patch and apply. Install cleanup and forensic protection before work. Derive retainUntil from capturedAt plus duration. Recompute from latest spec before release even if status lags. Failed captures without evidence release provisional holds after confirming no upload.

## Transitions

- Pending waits for the instance claim. Revalidate identity, policy and store on dispatch. Missing, replaced, stopped or excluded sources fail with distinct reasons. Never rebind.
- Capturing records capture time and owns the instance through Uploading. Persist the upload intent before publishing. Completed requires verified publication, durable archive claim and, for Migration, confirmation the original instance stopped. Retry uncertain stop outcomes against that ID only.
- Import goes Pending → Completed after manifest validation and claim, or Failed. Use registration time for completion. Missing or invalid manifests never expose usable state.
- Failed includes reason and safe message. Reconcile interrupted uploads before releasing claims. Terminal records never restart capture.
- deletionTimestamp is orthogonal to phase. Keep held Completed records readable. At expiry remove the hold and continue any pending deletion. Ordinary expiry enqueues deletion from completedAt plus current TTL.

## Archive and store

Archive contains immutable repository@manifestDigest, tar digest (sha256), sizeBytes, media type and available image, runtime, processCount and recorded settings summary. Require complete capture summary. Multiple checkpoint UIDs may claim one canonical registry/repository/manifest digest. Persist claim set, transfer intents and deleting state in private API-server storage with resource-version comparisons. Block new claims during deletion and revalidate existence after waiting. Keep location and access references until cleanup succeeds.

CheckpointStore is namespaced. ClusterCheckpointStore is operator scoped. Both specify an HTTPS endpoint with repository prefix and optional PEM caBundle. Team secretName selects a local kubernetes.io/dockerconfigjson Secret. Cluster pullSecretRef includes operator namespace and name. Status includes Ready condition, reason, message and lastProbeTime. Protect referenced store configuration from removal or retargeting while in use. Allow default changes via a new endpoint revision with old bindings retained.

## Destination and Job

Regular Container.restoreFrom.checkpoint holds name and optional namespace, defaulting at Pod use. Require image. Resolve to checkpoint UID and immutable digest per container attempt. Each replica has independent writable state. Job migration associates Job UID, source Pod UID, container, completion index if present and checkpoint UID with one replacement slot. Persist the association across controller restarts and consume it only after replacement creation is observed.

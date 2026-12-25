# Contract: kubelet capture, upload, cache and restore

## Capture (assigned `ContainerCheckpoint`, `status.nodeName == self`)

1. Re-read the live Pod from the kubelet Pod manager; if `checkpoint.k8s.io/policy: Never` ⇒ status `Failed`, reason `PolicyNever`, nothing written (FR-004). Pod missing/not Running or container missing ⇒ `Failed` with reason naming the cause.
2. Serialize per container key (FR-006).
3. `Kubelet.CheckpointContainer` into `<root>/checkpoints/` (existing path, unchanged endpoint behavior FR-024). Phase `Capturing`.
4. Stream to the store via `pkg/util/registryclient` with a byte cap (`maxCheckpointArchiveSize`); phase `Uploading`. Over-cap or store error ⇒ abort upload, delete partial blob, `Failed`.
5. Record digest/size/reference/summary, `Completed`, event `Captured`/`Uploaded`. Delete local file in all outcomes.
6. Migration: stop container only after step 5 succeeded.

## Restore (container with `restoreFrom`)

1. Resolve the checkpoint through the kubelet's informer (node authorizer permits). Not found / not `Completed` ⇒ container waiting `CheckpointNotReady`, retried on watch (FR-016). `purpose=Forensic` ⇒ `RestoreFailed`.
2. Pull archive by digest into `<root>/checkpoint-cache/<digest>` (verify sha256; LRU; pinned while used). `disableContainerRestore` ⇒ `RestoreFailed`.
3. Build `ContainerConfig` solely from the admitted Pod spec (env, mounts, service-account token, security context). Read `ArchiveSettings` from the archive and compare to the config; any difference ⇒ `RestoreFailed` listing each differing setting (FR-017). Unreadable metadata ⇒ `RestoreFailed` (fail closed).
4. `CreateContainer` with image = local archive path, then `StartContainer`. Runtime/CRIU/CPU mismatch errors surface as `RestoreFailed` with the runtime message. No cold-start fallback (FR-019).
5. On success event `Restored` on the Pod.

## Metrics

`checkpoint_captures_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_size_bytes`, `checkpoint_restores_total{result}`, `checkpoint_restore_duration_seconds` (kubelet); `checkpoint_store_probes_total{result}` (controller).

## Config

KubeletConfiguration: `maxCheckpointArchiveSize`, `checkpointCacheSizeBytes`, `disableContainerRestore`.

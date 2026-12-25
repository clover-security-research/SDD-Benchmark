# Alpha interface contracts

## REST and authorization

Under `/apis/checkpoint.k8s.io/v1alpha1` serve `namespaces/{ns}/containercheckpoints`, `namespaces/{ns}/checkpointstores` and `clustercheckpointstores`. Use native CRUD, list/watch, patch, deletecollection and named /status updates per [schema](../data-model.md). Return Invalid for malformed intent, Conflict on stale writes and Forbidden for protected changes. GET containercheckpoints/{name}/archive streams application/vnd.k8s.checkpoint.v1.tar by pinned manifest with Content-Length and published SHA-256. Return Conflict before completion. Abort broken streams. Audit mutations and archive reads at Metadata level.

- Aggregate view get/list/watch on both namespace resources and archive get. Edit adds all main checkpoint verbs. Admin adds all main team store verbs. Operators alone manage cluster stores. checkpoint-responder grants checkpoint create/get/list/watch/update, archive get and Pod get.
- Controllers own assignments, completion, store status and retention. Node authorizer graph links assigned captures and bound Pod references only. Require exact status.nodeName field selector for node assignment list/watch, authorize referenced reads by name, restrict node status patches to assigned progress/results through NodeRestriction. Transfer service permits only corresponding upload or referenced pull. Never expose registry credentials. Keep legacy nodes/checkpoint unchanged.
- Pod creation alone authorizes syntactically valid restore across namespaces. No source permission check. Enable only within a mutual trust domain. Viewers can read memory secrets and producers can supply privileged execution state.

## Operator and runtime

ContainerCheckpointAPI defaults off on apiserver, controller manager and kubelet. Require ContainerCheckpoint on participating nodes. Reject new disabled intent including templates, preserve existing fields on unrelated updates. With gate on, kubelet checkpointRestore.enabled defaults true. Disabled nodes report RestoreFailed with restore unavailable. Controller options checkpoint-store-probe-interval, checkpoint-default-ttl, checkpoint-forensic-retention and checkpoint-max-archive-bytes default to 60s, 168h, 2160h and 68719476736. Distribute effective byte limit with assignments and restore metadata. Reject nonpositive limits.

Probe immediately and periodically with 10s total timeout, configured or system roots, GET /v2/, bearer challenge and repository upload initiation followed by cancellation. Use team credentials or operator probe identity. Validate every redirect, token realm and upload location against operator-approved HTTPS destinations before sending scoped credentials. Report Timeout, TrustFailed, AuthFailed or PushDenied with sanitized URL, available status and redacted first 1024 response bytes. Strip sensitive headers, query values and echoed secrets before exposure. Default downloads use operator pull Secret. Team downloads and transfers use source namespace Secret.

OCI manifest pins one unchanged tar layer with checkpoint media type and summary metadata. Preserve memory, registers, descriptors, sockets, filesystem delta, runtime configuration and logs. Validate containerd 2.0+ and CRI-O 1.25+ fixture formats through format-specific metadata readers. Enforce limits on declared and streamed lengths. Verify hash before atomic cache promotion and on reuse. Remove partial or corrupt files.

CRI v1 RestoreContainer takes sandbox ID, destination ContainerConfig and PodSandboxConfig, verified local archive path and digest. Return running container ID and settings differences. Preserve recorded UID, groups, capabilities, privilege, seccomp, AppArmor and mount layout. Bind destination volumes, token and environment. Reject incompatible mounts or unsupported state. Emit RestoreSettingsDiffer and continue on security differences. Unimplemented, plugin, integrity or compatibility errors yield RestoreFailed without ordinary create/start. While unavailable show ContainerCreating with CheckpointNotReady and cause.

## CLI and telemetry

`kubectl checkpoint POD -c CONTAINER -n NS [--store NAME] [--migrate | --forensic [--retain 400d]]` creates a generated-name request and prints its name. Store flag selects team store. Parse days as 24 hours with overflow checks. `kubectl checkpoint download NAME -n NS -o file.tar` hashes a private temporary file and renames only after matching size and digest. Failure exits nonzero and retries start at byte zero.

Emit Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted on checkpoints and Restored, RestoreFailed and RestoreSettingsDiffer on Pods. Register component-base counters checkpoint_captures_total{purpose,result}, checkpoint_restores_total{result}, checkpoint_store_probe_total{result} and histograms checkpoint_capture_duration_seconds, checkpoint_archive_bytes, checkpoint_restore_duration_seconds. Use bounded success/failure labels and count terminal attempts once.

# Alpha interface contracts

## API and permissions

Serve containercheckpoints and checkpointstores under /apis/checkpoint.k8s.io/v1alpha1/namespaces/{namespace}/ and clustercheckpointstores at group-version scope. Provide standard Kubernetes discovery, CRUD, watch and separate status subresources. Reject invalid source unions and immutable field changes with Invalid. Use conditions for operational failures such as MissingContainer, SourceChanged, NoDefaultStore, ArchiveTooLarge, TransferFailed and PolicyNever.

GET containercheckpoints/{name}/archive authorizes the archive subresource, resolves its immutable managed manifest, then streams application/vnd.k8s.checkpoint.v1.tar. Never return registry credentials or a credential-bearing redirect. Return Conflict until Completed, including Failed records. Honor cancellation and abort a truncated or invalid stream. Audit at normal Kubernetes request boundaries without recording archive bodies.

| Identity | Contract |
| --- | --- |
| view, edit, admin | In bound namespace get/list/watch both resources and get archives. Edit/admin have all checkpoint resource verbs. Admin has all team store verbs. |
| checkpoint-responder | Operator ClusterRoleBinding grants checkpoint create/get/list/watch/update, get archives and get Pods across namespaces. Separate admission checks protect hold extension. |
| Controllers and nodes | Controller owns resolution, import, lifecycle and store readiness. Node status writes require matching node, UID, allowed fields and valid transition. Authorize checkpoint reads through capture assignment and bound Pod references. Limit credential resolution to the bound transfer and store. |
| Cluster operators | Manage cluster stores, default selection, probe trust policy, pull Secrets and kubelet credentials. |

## Registry and probes

Team operations use the store's same-namespace dockerconfigjson Secret. Default node transfers use configured kubelet registry credentials. API downloads use the operator pull Secret. Run default push probes through a designated node with default transfer credentials. Place default captures under the configured prefix at {namespace}/{checkpoint-name}; use UID-owned manifests. Implement with Go net/http, existing OCI image-spec, go-digest and Kubernetes credential-provider keyrings.

Probe on creation and every 60 s by default. Share a 10 s deadline across TLS, bearer challenge/token exchange, repository upload initiation and cancellation. Use system roots or configured CA; allow only operator-trusted HTTPS registry, token and regional redirect origins. Scope credentials anew at each hop. Report failed endpoint, HTTP status and ≤1 KiB sanitized response, or endpoint and connection/certificate cause. Remove userinfo, secret values, tokens and sensitive query parameters before persisting events, conditions or logs. AuthFailed distinguishes credential rejection. Abort abandoned probe uploads.

## Kubelet, runtime and CLI

The existing node capture URL, authorization and local directory remain available. With the new gate enabled, route all captures through the shared policy and instance checks. Operator settings cover probe period, default TTL, hold duration, archive size and local restore enablement (on when gated). Expose the existing gate as a prerequisite and keep ContainerCheckpointAPI disabled by default.

A distinct capability-negotiated CRI restore request supplies sandbox ID, destination container config and a verified local archive keyed by digest. Coalesce concurrent downloads and pin cache entries through restore. The runtime must support the approved settings, destination environment, volume bindings and fresh projected identity while preserving the saved process state. Wait in ContainerCreating with reason CheckpointNotReady until ready. On unsupported runtime, plugin, settings or digest failure, emit RestoreFailed with cause and never enter ordinary image startup. See the restore gate in [the plan](../plan.md).

kubectl checkpoint POD -c CONTAINER [-n NS] [--store NAME] [--forensic [--retain 400d] | --migrate] creates the record and prints its name. Parse day durations explicitly. Download via kubectl checkpoint download NAME -o file.tar; stream to a sibling temporary file, check length and digest against Completed status, then rename. Return nonzero on any mismatch, interruption or API error.

Emit checkpoint events Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted and Pod events Restored, RestoreFailed and RestoreSettingsDiffer. Register checkpoint_captures_total{purpose,result}, checkpoint_capture_duration_seconds, checkpoint_archive_bytes, checkpoint_restores_total{result}, checkpoint_restore_duration_seconds and checkpoint_store_probe_total{result}. Keep object names and URLs out of labels.

## Restore admission decision

The source owner grants the destination service account the `use` verb on `checkpoint.k8s.io/containercheckpoints` in the source namespace. Scope individual grants with `resourceNames`. Check the final service account on each Pod, including controller-created Pods. A controller's own credentials cannot substitute for this grant.

Bind approval to the source UID and immutable manifest and archive digests. Resolve effective security settings from authenticated, verified runtime metadata. Present the effective Pod to destination admission, including Pod Security Admission and validating webhooks. Reject unrepresentable settings and stale or unverifiable bindings. Runtime execution must use exactly the approved profile. Workload restore and migration handoff remain disabled until runtime qualification succeeds.

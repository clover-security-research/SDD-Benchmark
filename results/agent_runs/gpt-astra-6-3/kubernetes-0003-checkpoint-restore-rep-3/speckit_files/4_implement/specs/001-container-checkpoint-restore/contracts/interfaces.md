# Alpha interface contracts

## Kubernetes API

Enable ContainerCheckpointAPI (off by default) with ContainerCheckpoint on apiserver, controller manager and kubelet. Refuse inconsistent dependencies. Serve `/apis/checkpoint.k8s.io/v1alpha1` only when enabled. Support Kubernetes JSON, protobuf, discovery, CRUD, list/watch, patch/apply and status updates on:

- `namespaces/{namespace}/containercheckpoints`
- `namespaces/{namespace}/checkpointstores`
- `clustercheckpointstores`

See [fields and transitions](../data-model.md). Invalid fields return 422, protected writes 403 and stale writes 409. Gate-off rejects new operations and restore-bearing writes. Drain active operations and holds before downgrade. Never alter nodes/checkpoint or its authorization.

GET `namespaces/{namespace}/containercheckpoints/{name}/archive` requires get on containercheckpoints/archive. Return 404 for absent records, 409 until Completed, 502 for upstream failure before headers. Stream 200 application/vnd.k8s.checkpoint.v1.tar with Content-Length and recorded digest in Docker-Content-Digest. Abort on upstream truncation. No redirects to clients, range resume or registry credentials.

| Principal | Rights |
|---|---|
| view | get/list/watch namespaced checkpoints and stores, get archive |
| edit | view plus all main checkpoint verbs |
| admin | edit plus all main namespace store verbs |
| operators | manage cluster stores and bind checkpoint-responder |
| checkpoint-responder | cluster-wide checkpoint create/get/list/watch/update, Pod get and archive get only |
| Pod creator including controllers | ordinary destination admission, no source authorization check even across namespaces |
| node | named get for assigned captures or bound Pod references only, capture status writes only for current assignment |
| controllers | respective status fields, lifecycle metadata, required source, Secret and coordination operations |

Use graph edges removed on unbind/deletion and live assignment validation for writes. Dispatch captures via node-filtered list/watch requiring exact status.nodeName selector with server-side filtering. Resolve restore references by named GET. Enforce status and protected metadata ownership independently of broad RBAC grants. Audit main resource creates, updates, patches and deletes and archive GET at Metadata level including user, object and outcome. Exclude response bytes and credentials.

## Registry and runtime

Team operations use same-namespace kubernetes.io/dockerconfigjson. For nodes broker short-lived repository tokens after live assignment checks, proxy transfers where delegation is unsupported. Default node operations use local operator credentials, default downloads use designated pull Secret, controller probes and cleanup use operator service credentials. Default endpoint includes any configured prefix, then append namespace/checkpoint-name. Team writes use configured repository with unique attempt tag. Imports stay within selected prefix.

Probe immediately and every 60 s with a 10 s total deadline. Verify supplied CA or system roots, GET /v2/, follow bounded HTTPS redirects, validate Bearer realm/service/scope, acquire scoped token and retry. Initiate and cancel a blob upload in a probe repository to verify push. Restrict egress and token destinations to operator-approved origins, revalidate redirects, strip cross-origin authorization and reject downgrade. Report ConnectivityFailed, CertificateFailed, AuthFailed or PushDenied with sanitized failing URL, status when available and redacted first 1024 response bytes. Strip query secrets, tokens and echoed credentials before conditions, events or logs. Recheck after correction.

Use OCI image manifest with checkpoint artifact type and one unchanged tar layer of that type. Verify manifest digest separately from SHA-256 layer digest. Parse metadata without unpacking arbitrary paths. Preserve memory, registers, descriptors, sockets, root changes, runtime config and logs. Limit streams even without declared length.

For missing or unfinished references keep ContainerCreating with CheckpointNotReady and requeue. Fetch by pinned digest, verify cached and fresh bytes before each use. Corruption fails the attempt and evicts bad cache. RestoreContainer takes sandbox ID, destination container and sandbox configs, verified private archive path, digest and attempt ID. Return running ID idempotently. Apply saved user, groups, capabilities, privilege, seccomp, AppArmor and mount layout. Warn RestoreSettingsDiffer on drift. Require destination environment, mounted contents and service account token. Resume process tree and open files. Disabled restore, unsupported RPC, incompatible mounts/image or failed verification emit RestoreFailed. Never invoke ordinary create/start for this path. Emit Restored on success.

## CLI and operations

`kubectl checkpoint POD -c CONTAINER [-n NS] [--forensic [--retain 400d] | --migrate] [--store NAME]` creates and watches to terminal state. Parse days as 24 hours. Print name, phase, location, bytes and digest or exit nonzero with reason. Import through ordinary API create. `kubectl checkpoint download NAME -o PATH [-n NS]` streams to a private sibling temporary file, checks length and SHA-256 against the fetched record and atomically publishes only on success. Remove failed output and restart from zero.

Expose controller probe interval, API default TTL and retention, common archive byte limit (68719476736), kubelet checkpoint directory and restore switch (on with gate). Validate positive intervals, safe absolute directory and consistent limits. Use component-base counters for captures by purpose/result, restores and probes by result, histograms for capture/restore seconds and archive bytes. Keep names and URLs out of labels. Checkpoint event milestones are defined in the [data model](../data-model.md).

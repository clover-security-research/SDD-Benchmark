# Proposed Alpha interfaces

## Kubernetes REST

Under `/apis/checkpoint.k8s.io/v1alpha1` serve namespaced `containercheckpoints`, `checkpointstores` and cluster-scoped `clustercheckpointstores`. Use standard Kubernetes CRUD, list/watch, patch, discovery, OpenAPI and status conventions. See [field rules](../data-model.md). Reject invalid input with Invalid, stale updates with Conflict and unauthorized operations with Forbidden. Persist asynchronous failures in conditions.

`GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive` returns 200 application/octet-stream, Content-Length and the unchanged tar stream for Completed records including pending held deletions. Return 404 for missing records, 409 for incomplete records and a sanitized upstream error before streaming for unavailable data. Abort partial streams. No registry redirects to clients, credentials, range resume or archive bodies in logs.

| Binding | Checkpoints | archive | Team stores |
|---|---|---|---|
| view | get/list/watch | get | get/list/watch |
| edit | all | get | get/list/watch |
| admin | all | get | all |
| checkpoint-responder | get/list/watch/create/update | get | none |

Bind responders cluster-wide with Pod get. Reserve cluster store management for operators. Separate main resources from status and finalizer authority. Controller owns assignment reconciliation, import, completion, retention and store status. Assigned kubelet may report capture progress and results only for its bound instance. Node get and archive access require live assignment or a bound Pod reference, including explicit foreign namespaces. Recheck relationships at request time. No node-wide listing or Secret grants. Use normal audit policy for reads and writes.

## CLI and Pod input

- `kubectl checkpoint POD -c NAME -n NS [--store NAME] [--migrate | --forensic [--retain 400d]]` creates a generated-name request and prints its name. Accept positive integer days or positive Go durations in whole seconds. Reject conflicting flags and overflow.
- `kubectl checkpoint download NAME -n NS -o file.tar` reads status first, streams into a private sibling temporary file, verifies length and SHA-256, closes and atomically publishes on success. On error remove temporary output, preserve existing files and exit nonzero. Retry from byte zero.
- Regular Pod and template containers accept `restoreFrom: {checkpoint: {name: warm, namespace: staging}}`. Reject invalid DNS names and init/ephemeral use. No source read authorization for Pod creators. Missing or incomplete references yield waiting reason ContainerCreating and message CheckpointNotReady.
- Job annotation `checkpoint.k8s.io/migrate-container` names one regular container. Operator Pod annotation `checkpoint.k8s.io/preemption-deadline` carries an RFC3339 deadline. Restrict notice writes to trusted operator identities in admission. Ignore expired notices. Deduplicate with scheduler signals.

## Registry and runtime

Resolve tags once. Require an OCI image manifest with artifactType `application/vnd.k8s.checkpoint.v1.tar` and exactly one tar layer of that type. Verify manifest digest, descriptor size and SHA-256 syntax, layer existence and size. Read optional image, runtime and process count annotations under checkpoint.k8s.io/. Hash actual bytes during upload, download and restore. Delete manifests by digest. Registry garbage collection reclaims unreferenced blobs.

Controller dispatches a checkpoint UID and namespaced name over a new authenticated kubelet POST route protected by a dedicated controller-only nodes subresource permission. Node fetches authoritative binding. Team upload uses a streaming internal PUT keyed by checkpoint UID with assignment checks. Broker derives target and credentials server-side. Team reads and operator archive downloads use the same broker. Default node transfers use node credentials. For default imports and cleanup configure operator registry access with required repository rights separately from pull-only downloads.

Extend CRI v1 with inspection of a local archive and RestoreContainer(sandbox ID, destination ContainerConfig, PodSandboxConfig, verified local archive path, expected digest, attempt ID). Return running container ID and effective settings differences. Require idempotency by attempt, compatible plugins and layout, recorded process/security state, destination environment and mounted sources. Unimplemented, mismatches preventing reproduction and corrupt archives fail closed. Never call normal CreateContainer or StartContainer for that attempt.

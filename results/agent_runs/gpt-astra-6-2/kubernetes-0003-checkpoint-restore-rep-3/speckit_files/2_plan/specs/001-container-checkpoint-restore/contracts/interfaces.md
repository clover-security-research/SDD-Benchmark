# Alpha interface contracts

## API, access and gating

Under `/apis/checkpoint.k8s.io/v1alpha1`, serve namespaced `containercheckpoints` and `checkpointstores`, and cluster-scoped `clustercheckpointstores`. Support standard resource verbs, watches, optimistic concurrency and status subresources. Validate creates/updates against the [model](../data-model.md). Allow label and applicable lifetime edits. Reserve internal state, finalizers and status for the responsible actors. Surface invalid unions as Invalid and authorization denials as Forbidden.

GET `namespaces/{namespace}/containercheckpoints/{name}/archive` streams the Completed tar with its media type and byte length. Return Conflict until ready, NotFound for missing objects and an actionable upstream error on registry failure. Cancel the upstream request on disconnect. Downloads restart from byte zero.

| Principal | Grant or restriction |
| --- | --- |
| view / edit / admin | All get/list/watch checkpoints and namespace stores and get archive. Edit/admin manage checkpoints. Admin manages namespace stores. |
| checkpoint-responder | Operator-bindable cluster role for checkpoint create/get/list/watch/update, archive get and Pod get. |
| Node | Exact-node filtered capture list/watch and assigned object reads; named GET for checkpoints referenced by Pods bound to that node. NodeRestriction verifies UID, assignment and allowed capture status transitions. Broker team transfers with credentials scoped to the resolved repository and operation. |
| Controllers / operators | Controller-specific status, membership, Job handoff and lifecycle permissions. Operators manage cluster stores and bind responder. Preserve existing nodes/checkpoint authorization. |

A Pod creator may explicitly reference a checkpoint in another namespace without a separate source read grant. Apply normal destination Pod admission. Audit identity and object reference for create/update/delete/archive reads. Exclude archive bodies and registry secrets from audit payloads.

ContainerCheckpointAPI defaults off and depends on ContainerCheckpoint in API server, controller manager and kubelet. Enable alpha group serving through runtime-config. Disabled servers reject new restore intent on Pods and templates; preserve stored fields on unrelated updates. Never start a previously admitted restore as an ordinary image when support is disabled. Keep unconditional Never enforcement on the legacy endpoint when checkpoint capture is available. Controller config owns probe interval (60s), default TTL (7d) and hold (90d); distribute a consistent maximum archive size (64 GiB) to transfer participants. Kubelet restore defaults on behind the alpha gate and supports local disable.

## Registry and runtime

Use TLS system roots plus configured CA. Authorize discovery, bearer realm, service, repository scope and regional redirect host against operator trust configuration; reauthorize each hop, strip inherited authorization on origin changes and reject downgrade. On creation and each interval, bound the entire probe to 10 seconds. Discover /v2/, negotiate the authorized challenge and initiate then cancel a disposable repository upload. Record separate connection, TLS, authentication and push-denied reasons. Strip tokens, credentials, userinfo and query values before truncating diagnostics to 1 KiB.

Upload exactly one layer of type `application/vnd.k8s.checkpoint.v1.tar`. Persist the pinned manifest reference and layer digest separately. Bound both declared and streamed sizes. Import validates descriptor structure, content type, digest, size and runtime metadata on externally produced artifacts. For restore, safely inspect untrusted tar metadata within limits and reject unsafe paths, links, unsupported descriptors or unresolved security settings.

Runtime prepare accepts the verified tar location, destination sandbox ID and admitted container configuration including destination environment, identity, seccomp/LSM settings, mounts and projections. Runtime and kubelet compare captured settings to effective destination restrictions, pinned base image, host and runtime support. A runtime must enforce these constraints, rebind destination mounts/credentials and apply destination environment to resumed processes, or fail explicitly. On permitted differences retain compatible captured settings and emit RestoreSettingsDiffer. An unsupported or failed prepare/start yields RestoreFailed and no entrypoint invocation. Waiting for a missing or non-Completed checkpoint exposes ContainerCreating with CheckpointNotReady detail and a watch-driven retry. Successful start emits Restored. Cache only verified bytes, protect node files and evict unused entries under disk pressure.

## CLI and telemetry

`kubectl checkpoint POD -c NAME [-n NS] [--store STORE] [--forensic --retain 400d | --migrate]` creates the request and watches it to terminal status, printing the checkpoint name, digest and size or a specific failure. Parse day units explicitly. `kubectl checkpoint download NAME -o FILE` streams to a temporary sibling, verifies status.archive.digest, then atomically publishes FILE. Interrupted or corrupt downloads exit nonzero.

Use component-base counters for capture by purpose/result, restore/probe by result and transferred archive bytes, and histograms for capture and restore duration. Keep names and digests out of metric labels. Emit Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted on checkpoint transitions and the restore events on the destination Pod.

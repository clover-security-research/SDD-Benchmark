# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local checkpoint endpoint into a namespaced Kubernetes API: capture a running container, keep the archive in an OCI registry, restore it into a new Pod, without anyone needing node access. Target: Alpha, feature gate `ContainerCheckpointAPI`, off by default."

## Scope Decisions Taken From the PRD Review

The source PRD was reviewed before this spec was written. Several PRD statements contradict the PRD's own goals or would open security holes. The spec resolves each one as below. These are deliberate departures from the PRD text and should be confirmed in API/security review.

| # | PRD text | Problem | Resolution in this spec |
|---|----------|---------|-------------------------|
| D1 | FR-16 and §7.3: the restored container takes its identity, capabilities, seccomp/AppArmor, privileged flag and mounts from the archive. Admission runs only on the Pod as submitted. FR-8 accepts archives from anywhere. | An imported or hand-built archive can record `privileged` and host mounts. A Pod that passes Pod Security Admission as `restricted` then runs privileged. This bypasses admission. | The admitted Pod spec is the ceiling. The archive can never grant more than the Pod was admitted with (FR-020). |
| D2 | FR-14: any Pod creator may restore from a checkpoint in any namespace; "same as an image reference". | A checkpoint holds process memory, with secrets, tokens and keys. An image is not secret. Anyone who can create a Pod could read another team's memory. | Cross-namespace restore is denied by default and needs an explicit grant from the checkpoint's namespace (FR-021). |
| D3 | §8: `view` gets `containercheckpoints/archive`, "like `pods/log`". | `view` deliberately excludes Secrets. An archive contains memory, environment and token contents. Download would give viewers what `view` withholds. | `view` can see checkpoint objects but not download archives (FR-032). |
| D4 | FR-5: Migration checkpoints ignore `policy: Never`. G5 says "not by any controller". | The two conflict. Any editor could create `purpose: Migration` to capture an opted-out HSM-proxy Pod. | `Never` applies to every purpose (FR-009). |
| D5 | FR-23 and §8: `retainUntil` is freely editable, and editors can set any finalizer state. G6 says forensic captures are preserved unchanged. | Anyone with update rights can set `retainUntil` into the past and delete the evidence. | A hold can be extended but never shortened or released early (FR-027, FR-028). |
| D6 | FR-22: deleting a checkpoint deletes its archive. FR-7: imports point at archives that exist elsewhere. | Deleting an import record would delete a CI artifact the cluster did not create, possibly shared with other clusters. | Deleting an imported checkpoint never deletes the source archive (FR-030). |
| D7 | FR-11/FR-12: the control plane fetches tenant-supplied URLs and copies 1 KiB of the response into an object that viewers can read. | A tenant can aim a store at internal control-plane services or cloud metadata and read the answer. This is SSRF with a built-in exfiltration channel. | Probe destinations are restricted, redirects are re-checked, and the echoed text is limited and redacted (FR-016, FR-017). |
| D8 | FR-7/FR-9: an import can name a reference in the default store. The default store is shared and archives sit at `<endpoint>/<namespace>/<name>`. | A tenant could import another namespace's archive and read it. | Imports from the default store are limited to the importing namespace's own path (FR-013). |
| D9 | §9: the existing `nodes/checkpoint` endpoint "is unchanged". G5 says "never captured". | The node endpoint would be a back door around the opt-out. | With the feature gate on, the node endpoint also refuses Pods marked `Never` (FR-010). |

The PRD's four open questions are also settled (see Assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a container and download the archive without node access (Priority: P1)

A namespace developer captures a running container in their namespace through the Kubernetes API. They wait for the capture to complete, then download the archive. They never log in to a node and never need the node-level checkpoint permission.

**Why this priority**: This is the base capability, and every other story builds on it. It removes the dependency on cluster administrators with node access (52-minute median wait in Meridian's investigations).

**Independent Test**: With the feature enabled and the default store configured, a user with `edit` in a namespace creates a checkpoint for a running container. The object reaches `Completed` with an archive reference, digest and size. The user downloads the archive and the downloaded digest matches the recorded one.

**Acceptance Scenarios**:

1. **Given** a running Pod with container `server` and a ready default store, **When** a user with `edit` creates a checkpoint for it, **Then** the checkpoint is assigned to the Pod's node, moves through `Pending`, `Capturing`, `Uploading` to `Completed`, and records archive reference, digest, size, capture time and a summary (image, runtime, process count).
2. **Given** a `Completed` checkpoint, **When** the user downloads the archive, **Then** the bytes stream through the API server, and the command-line client verifies the digest against the recorded digest and fails loudly on mismatch.
3. **Given** a Diagnostic capture, **When** it completes, **Then** the source container is still running and the node-local copy of the archive has been removed.
4. **Given** a capture already in progress for a container, **When** a second request for that container is created, **Then** the second one waits in `Pending` until the first finishes.
5. **Given** the named Pod is not `Running` or the container does not exist in the Pod's containers, init containers or ephemeral containers, **When** a checkpoint is requested, **Then** it ends `Failed` with a reason naming which condition failed.

---

### User Story 2 - Restore a checkpoint into a new Pod without weakening security (Priority: P1)

A developer or controller creates a Pod, or a Pod template, whose container has a `restoreFrom` checkpoint reference. The container resumes from the captured state, with the same process tree, memory, open files and runtime settings, rather than starting cold. The restored container never has more privilege than its Pod was admitted with.

**Why this priority**: Restore is the point of the feature (14 s warm start against 7 min 40 s cold). The security boundary is part of it. An unsafe restore would undermine Pod admission for the whole cluster.

**Independent Test**: Create a Pod referencing a `Completed` checkpoint. The container resumes from captured state. Then restore an archive whose recorded settings are more privileged than the Pod's admitted spec, and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in the Pod's namespace, **When** a Pod with `restoreFrom` is scheduled to any node, **Then** the container resumes from captured state and the Pod gets a `Restored` event.
2. **Given** the referenced checkpoint is not `Completed`, **When** the Pod is scheduled, **Then** it stays in `ContainerCreating` with reason `CheckpointNotReady` and starts restoring once the checkpoint completes.
3. **Given** an archive recording `privileged`, extra capabilities, a weaker seccomp/AppArmor profile or host-path mounts that the Pod's admitted spec does not allow, **When** the Pod tries to restore it, **Then** the container fails with `RestoreFailed`, the reason says which setting exceeded the Pod's spec, and the container is never started with the elevated settings.
4. **Given** the archive's recorded settings are equal to or stricter than the Pod's admitted spec, **When** the Pod restores, **Then** the restore proceeds and a `RestoreSettingsDiffer` event lists any differences.
5. **Given** a restore fails (runtime mismatch, missing CRIU plugin), **When** the kubelet handles it, **Then** the container reports `RestoreFailed` and is not cold-started.
6. **Given** a restoring Pod's environment variables, volumes and ServiceAccount token, **When** it restores, **Then** they come from the new Pod's spec, not from the archive.
7. **Given** a node whose kubelet does not support the feature (gate off or older version), **When** a Pod with `restoreFrom` lands on it, **Then** the container does not start cold. It fails visibly with a reason that names the unsupported feature.

---

### User Story 3 - Opt a workload out of checkpointing absolutely (Priority: P1)

A key-management team marks its HSM-proxy Pods `checkpoint.k8s.io/policy: Never`. No one can capture those Pods through any path.

**Why this priority**: This is a hard compliance line for Meridian's QSA and a stated goal (G5). A single bypass path makes the guarantee worthless.

**Independent Test**: For an annotated Pod, attempt a capture with each purpose (Diagnostic, Migration, Forensic), as an editor, as a responder, as a controller, and through the node endpoint. All are refused, and no archive is written on the node or in any store.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `Never`, **When** any user creates a checkpoint of any purpose for it, **Then** the checkpoint fails with reason `PolicyNever` and no data is written anywhere.
2. **Given** a Pod annotated `Never`, **When** the Job controller's preemption hook or `kubectl checkpoint --migrate` requests a Migration capture, **Then** it is refused the same way.
3. **Given** a Pod annotated `Never`, **When** someone calls the existing node-level checkpoint endpoint with the feature gate on, **Then** it is refused.
4. **Given** the annotation is added after a capture request was created but before capture started, **When** the capture is about to start, **Then** the annotation is checked at that moment and the capture is refused.

---

### User Story 4 - Bring your own registry and see why it doesn't work (Priority: P2)

A team lead creates a `CheckpointStore` pointing at the team's registry project. Within a minute the store reports `Ready` or reports exactly what failed (URL, HTTP status, and a bounded excerpt of the registry's reply). The team fixes it themselves.

**Why this priority**: Large archives mean teams must pay for and own their storage. Self-service diagnosis is the answer to 38% of Larkspur's registry tickets.

**Independent Test**: Create stores pointing at a healthy registry, one with a wrong password, one behind an SSO page and one with an unreachable host. Each reports the right condition and message within 60 seconds. After fixing the credential, the store becomes `Ready` without recreating the object.

**Acceptance Scenarios**:

1. **Given** a new store with valid endpoint, repository and credentials, **When** it is created, **Then** it is probed right away and `Ready=True` within one probe interval.
2. **Given** a registry that answers `401` with a bearer-token challenge, **When** the probe runs, **Then** it requests a token with the store's credentials, retries, and then verifies it can push to the repository.
3. **Given** a failed probe, **When** a user reads the store, **Then** `Ready=False` has a reason and a message with the failing URL, the HTTP status and at most the first 1 KiB of the response body.
4. **Given** the cause is fixed, **When** the next probe runs, **Then** `Ready` becomes `True` automatically.
5. **Given** a store whose endpoint, redirect target or token endpoint resolves to a destination the control plane must not contact (loopback, link-local/metadata, control-plane internals), **When** the probe runs, **Then** it does not make the request, reports `Ready=False` with a reason that names the blocked destination class, and returns no response content.
6. **Given** a response body that contains credential-like material, **When** it is reported, **Then** that material is redacted in the message.
7. **Given** a store that is not `Ready`, **When** a checkpoint references it, **Then** the checkpoint stays `Pending` or `Failed` with a reason pointing at the store. It does not hang silently.

---

### User Story 5 - Forensic capture preserved for a set period (Priority: P2)

A security responder, with no node access and no `cluster-admin`, captures a suspect container with a command such as `kubectl checkpoint <pod> -c <container> -n <ns> --forensic --retain 400d`. The capture is held for the retention period. The workload's team cannot shorten or delete the hold. The SOC downloads the archive.

**Why this priority**: This is Meridian's reason for adopting the feature and covers goals G6 and G7. It is P2 because it needs Stories 1 and 3 first.

**Independent Test**: As a responder, create a forensic checkpoint. As the namespace's `admin`, try to shorten the hold, remove the finalizer, delete the object and delete the namespace. All fail or are deferred until the retention date. The responder extends the hold and downloads the archive.

**Acceptance Scenarios**:

1. **Given** the responder role, **When** a forensic capture is requested in any namespace, **Then** it succeeds with no other permission. The object is created in the captured Pod's namespace.
2. **Given** no `--retain` value, **When** the capture completes, **Then** `retainUntil` is capture time plus 90 days (the configured default). With `--retain 400d` it is capture time plus 400 days.
3. **Given** a forensic checkpoint under hold, **When** anyone tries to set `retainUntil` earlier than its current value, to remove the hold marker, or to delete the object, **Then** the change is refused or deferred until the hold expires.
4. **Given** a held checkpoint, **When** its namespace is deleted, **Then** the checkpoint and its archive remain until `retainUntil`. The namespace shows what is blocking its deletion.
5. **Given** a hold, **When** a user with update rights sets a later `retainUntil`, **Then** it takes effect.
6. **Given** `retainUntil` has passed, **When** the controller reconciles, **Then** the hold is released and the object can be deleted normally, which also deletes the archive.
7. **Given** a forensic checkpoint, **When** the capture fails or the Pod is annotated `Never`, **Then** the responder sees the failure reason immediately. No partial archive is kept.

---

### User Story 6 - Promote a warm checkpoint from staging to production (Priority: P2)

A team captures a warmed workload in one namespace. The namespace owner grants a second namespace permission to restore from it. A Deployment in the second namespace then restores every replica from that one checkpoint.

**Why this priority**: This is Talon's whole use case (G2). It depends on the security decision in D2.

**Independent Test**: Restore from `match-staging` into a `match-prod` Deployment with and without a grant. Without it, Pods fail with a reason that says access was not granted. With it, all replicas restore.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in namespace A and no grant, **When** a Pod in namespace B references it, **Then** the Pod does not restore, and its status says cross-namespace restore is not granted by namespace A.
2. **Given** namespace A has granted namespace B for that checkpoint, **When** Pods in B reference it, **Then** all replicas restore, whoever or whatever (controller or person) created the Pods.
3. **Given** a grant is revoked, **When** new Pods in B are created, **Then** they fail to restore. Running Pods are unaffected.
4. **Given** a Deployment template with `restoreFrom` and 40 replicas, **When** it scales out, **Then** each replica restores independently from the same archive, and the archive is fetched at most once per node.
5. **Given** the checkpoint has been removed or has expired, **When** a Pod needing it is created or restarted, **Then** the Pod fails with a clear reason. It does not cold-start.

---

### User Story 7 - Import a checkpoint made elsewhere (Priority: P3)

A research team produces checkpoints in CI with the container runtime's own tooling and pushes them to their registry. They register the artifact in the cluster as an imported checkpoint and restore it.

**Why this priority**: It is Corvid's main workflow, but the capture, store and restore stories must exist first.

**Independent Test**: Register an archive from an external registry that the cluster did not produce. The object reaches `Completed` with a filled-in summary, and a Pod can restore from it. Deleting the object leaves the archive in the registry.

**Acceptance Scenarios**:

1. **Given** a store and a reference to an existing archive in it, **When** an import checkpoint is created, **Then** the controller reads the artifact's metadata, fills in archive details and summary, and marks it `Completed` without any capture.
2. **Given** an import whose reference falls outside the named store's endpoint and repository, **When** it is created, **Then** it is rejected.
3. **Given** an import that points into the default store at another namespace's path, **When** it is created, **Then** it is rejected.
4. **Given** an archive over the configured maximum size, or one that is not a valid checkpoint archive, **When** it is imported, **Then** the import ends `Failed` with the reason.
5. **Given** a `Completed` import, **When** it is deleted or expires, **Then** the archive in the store is not deleted.

---

### User Story 8 - Move a preempted job to another node (Priority: P3)

When a node signals termination, a Job that has opted in has its trainer container checkpointed (Migration). The container is stopped once the archive is safely uploaded, the Pod is evicted, and the replacement Pod restores on another node.

**Why this priority**: It has the highest business value for Corvid (2,870 GPU-hours/month), but it relies on every earlier story and on workload-controller changes.

**Independent Test**: Opt a Job in, trigger the preemption signal, and verify a Migration checkpoint completes, the source container stops only after upload, and the replacement Pod resumes from it.

**Acceptance Scenarios**:

1. **Given** an opted-in Job and a preemption signal, **When** the hook fires, **Then** a Migration checkpoint is created for each of the Job's checkpoint-eligible Pods.
2. **Given** a Migration capture, **When** the upload succeeds, **Then** the source container is stopped. **When** the upload fails, **Then** the container is left running and the failure is reported.
3. **Given** a Job that has not opted in, **When** a preemption signal arrives, **Then** no checkpoint is created.
4. **Given** the Job's Pods are annotated `Never`, **When** the hook fires, **Then** capture is refused (User Story 3) and normal eviction proceeds.
5. **Given** the capture cannot finish inside the termination window, **When** the window ends, **Then** normal termination proceeds, and the checkpoint is reported `Failed` and not left half-written.

---

### Edge Cases

- A checkpoint expires (default 7 days) while Deployments still restore from it. New replicas and restarts will fail, so teams need to be able to disable expiry (FR-029) and see a clear failure (US6-5).
- Capture takes longer than expected, or the archive exceeds the maximum size (default 64 GiB): the capture fails, nothing is left in the store, and the node-local file is removed.
- The store becomes unreachable mid-upload: the checkpoint ends `Failed`, the node-local file is removed and no partial archive remains in the store.
- A store is deleted while checkpoints reference it: deletion is blocked until no checkpoint references it (FR-031).
- Two checkpoints with the same name over time (after delete): the new archive must not collide with or be confused with the old one.
- A node dies between capture and upload: the checkpoint is marked `Failed` once the node is declared gone. No local archive is trusted afterwards.
- Pod deleted or moved while a capture is `Capturing`: the checkpoint fails with a reason. It does not hang.
- The archive's digest does not match the recorded digest at restore or download: refuse, and report it.
- No default store is configured and a checkpoint names no store: the request is rejected or stays `Pending` with a reason pointing at the missing default store.
- Two stores marked `default`: the second is rejected.
- An archive was taken by a runtime or CRIU version that the restoring node cannot restore: `RestoreFailed` with the version mismatch.
- A restored container restarts later (crash or kubelet restart): it restores again from the same checkpoint. It does not silently start cold.
- Feature gate is turned off after objects exist: existing objects stay stored, but captures, restores and probes stop. Turning the gate on again resumes them.
- An archive cached on a node is used only for Pods that are authorized to restore from that checkpoint, and cached archives are cleaned up when no longer needed.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001**: Users MUST be able to request a capture of a named container of a named Pod by creating a checkpoint object in the Pod's namespace. The Pod MUST be `Running`. The container may be a regular, init or ephemeral container.
- **FR-002**: The system MUST assign each capture to the node running the Pod. That node MUST perform the capture and upload the archive to the selected store (the checkpoint's `storeRef`, or the default store when empty). No user MUST need node access or the node-level checkpoint permission.
- **FR-003**: Captures MUST leave the container running by default. A Migration capture MUST stop the container only after the archive has been uploaded successfully. If the upload fails, the container MUST be left running.
- **FR-004**: Only one capture per container may be in flight. Later requests for the same container MUST wait in `Pending`.
- **FR-005**: Each checkpoint MUST report a phase (`Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`), the node, capture time, archive reference, digest and size, a summary (image, runtime and CRIU versions, process count), and conditions with a reason on failure.
- **FR-006**: On any failed capture or upload, the system MUST remove the node-local archive and any partial archive in the store.
- **FR-007**: The system MUST fail captures that exceed the configured maximum archive size (default 64 GiB).
- **FR-008**: The system MUST allow only one default cluster store, and MUST reject a second one.

**Opt-out policy**

- **FR-009**: A Pod annotated `checkpoint.k8s.io/policy: Never` MUST NOT be captured for any purpose (Diagnostic, Migration or Forensic) and by any requester (user, responder, controller, or the command-line client). The capture MUST fail with reason `PolicyNever` and write nothing. The check MUST be made when the capture starts, not only when the request is created.
- **FR-010**: With the feature gate enabled, the existing node-level checkpoint endpoint MUST apply the same `Never` check. Its authorization is otherwise unchanged.

**Import**

- **FR-011**: A checkpoint with an import source MUST register an existing archive from a store. The controller reads the artifact's metadata, fills in archive details and summary, and marks it `Completed` without any capture.
- **FR-012**: Imports MUST accept archives from any supported runtime (containerd 2.0 or later, CRI-O 1.25 or later), including archives made outside the cluster.
- **FR-013**: An import reference MUST lie within the named store's endpoint and repository. An import from the default store MUST be limited to the importing namespace's own path. Violations MUST be rejected.

**Stores**

- **FR-014**: Namespace admins MUST be able to create a namespace store with an endpoint, repository, credentials reference (a Secret in the same namespace) and an optional CA bundle. A checkpoint MAY reference a store in its own namespace, or default to the cluster default store. Only cluster operators may write cluster stores.
- **FR-015**: Each store MUST be probed on creation and then at the configured interval (default 60 s), following the standard registry token flow, and then checked for push access to the repository. The `Ready` condition MUST report the result.
- **FR-016**: Probe requests MUST NOT reach loopback, link-local (including cloud metadata), or control-plane-internal destinations unless an operator has explicitly allowed them. This MUST be re-checked after every redirect and for the token endpoint. Each probe MUST time out after 10 seconds. Credentials MUST NOT be sent to a host other than the store's own endpoint and its advertised token endpoint.
- **FR-017**: A failing `Ready` condition MUST give the failing URL, the HTTP status and at most the first 1 KiB of the response body, with credential-like material redacted. A response body from a destination blocked under FR-016 MUST NOT be returned.
- **FR-018**: A checkpoint MUST NOT be uploaded to or restored from a store that is not `Ready`. It MUST report which store problem is blocking it.
- **FR-031**: A store MUST NOT be deletable while checkpoints still reference it.
- **FR-033**: Default-store credentials MUST be supplied by the operator and MUST NOT be exposed to tenants. Namespace-store credentials MUST be usable only for that namespace's checkpoints and restores (including cross-namespace restores granted under FR-021).

**Restore**

- **FR-019**: A container with `restoreFrom` MUST start from the referenced checkpoint's archive instead of the image's entrypoint. The checkpoint MUST be `Completed`, or the Pod stays in `ContainerCreating` with reason `CheckpointNotReady`. The archive MUST be fetched by digest, verified, and cached per node.
- **FR-020**: The restored container's user and groups, capabilities, seccomp and AppArmor profiles, privileged flag and mounts MUST NOT exceed what the Pod's admitted spec allows. If the archive records anything beyond that, the restore MUST fail with `RestoreFailed` and a reason naming the setting, before any process starts. Where the archive's settings are equal to or stricter than the Pod spec, they MAY be used, because a process tree can only resume in the identity it was captured with. Any difference MUST be reported in a `RestoreSettingsDiffer` event. Existing Pod admission (Pod Security Admission, validating policies) MUST continue to be the authority and needs no new admission step.
- **FR-021**: A `restoreFrom` reference into another namespace MUST be denied unless the checkpoint's namespace has explicitly granted it, naming the allowed namespace. The grant MUST be checked by the node when restoring, not only when the Pod is created, so that Pods created by controllers are covered. The denial MUST be visible on the Pod. Same-namespace restores need no grant.
- **FR-022**: Environment variables, volumes and the ServiceAccount token MUST come from the restoring Pod's spec.
- **FR-023**: A failed restore MUST surface as `RestoreFailed` and MUST NOT fall back to a cold start. A node that does not support the feature MUST fail Pods that use `restoreFrom` visibly and MUST NOT ignore the field.
- **FR-024**: `restoreFrom` MUST be accepted in Pod templates (Deployment, StatefulSet, Job, and so on). The API server MUST validate that the field is well-formed.
- **FR-025**: A node MUST be able to read only the checkpoints, stores and credentials it needs for captures assigned to it and for restores of Pods bound to it. A node MUST be able to update the status only of checkpoints assigned to it.

**Retention**

- **FR-026**: Non-forensic checkpoints MUST be deleted `ttlSecondsAfterCompletion` after completion (default 7 days).
- **FR-027**: A forensic checkpoint MUST have a retention date (`retainUntil`; default capture time plus 90 days; overridable at creation) and MUST be protected by a hold from creation, so a failure window cannot leave it unprotected. Once the hold has begun, `retainUntil` MUST be extendable and MUST NOT be reduced by anyone. The hold MUST NOT be removable by users. Only the controller may release it, after `retainUntil` has passed.
- **FR-028**: While a hold is in force, deletion of the checkpoint, its namespace, or its store MUST NOT remove the archive. The blocking hold MUST be visible to whoever attempts the deletion.
- **FR-029**: Users MUST be able to extend a non-forensic checkpoint's lifetime, or turn off expiry, by changing `ttlSecondsAfterCompletion`.
- **FR-030**: Deleting a captured checkpoint MUST delete its archive from the store (and record an `ArchiveDeleted` event). Deleting an imported checkpoint MUST NOT delete the source archive. If an archive deletion fails, it MUST be retried and the failure reported. It MUST NOT be silently dropped.
- **FR-034**: After creation, a checkpoint's spec MUST be immutable except for `ttlSecondsAfterCompletion` and `retainUntil`, subject to FR-027.

**Download and client**

- **FR-035**: Authorized users MUST be able to download the archive through the API server. The server MUST use the store's credentials, not the caller's. The client MUST verify the digest and report a mismatch.
- **FR-036**: The command-line client MUST provide `kubectl checkpoint` with `--forensic`, `--retain`, `--migrate` and a `download` subcommand.

**Permissions**

- **FR-032**: Default roles MUST be extended as follows. `view`: read checkpoint objects and stores, but not download archives. `edit`: all verbs on checkpoints, download, and read stores. `admin`: edit plus all verbs on stores. A new `checkpoint-responder` role MUST grant create, get, list, watch and update on checkpoints and download in all namespaces, plus get on Pods in all namespaces. It MUST NOT grant delete, node access or Secret access. Restore needs no new permission, but is subject to FR-021.

**Observability and rollout**

- **FR-037**: The feature MUST be behind the `ContainerCheckpointAPI` gate, alpha, off by default, and it requires the existing `ContainerCheckpoint` gate. With the gate off, the API group, the `restoreFrom` field and all controller and kubelet behaviour MUST be inactive and existing clusters MUST be unaffected.
- **FR-038**: The system MUST emit the metrics and events named in the PRD (§10): capture, restore, archive size and store-probe metrics, with no per-namespace or per-name labels. Events: `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted` on checkpoints, and `Restored`, `RestoreFailed`, `RestoreSettingsDiffer` on Pods.
- **FR-039**: All creates, updates and deletes of the new objects and all archive downloads MUST be audit-logged.
- **FR-040**: Operators MUST be able to configure the probe interval, default TTL, default forensic retention and maximum archive size. Kubelets MUST be able to turn restore off per node.

### Key Entities

- **Container Checkpoint**: One captured or imported container state, in one namespace. It has a source (a Pod container, or an import reference), a store, a purpose (Diagnostic, Migration, Forensic), retention settings, a phase, and archive details (reference, digest, size, summary).
- **Checkpoint Archive**: The runtime's checkpoint output, stored as one artifact in an OCI registry. It holds process memory and registers, open files and sockets, root filesystem changes, the runtime's recorded settings, and the container log. It is sensitive and is treated like Secret-level data.
- **Checkpoint Store (namespaced) / Cluster Checkpoint Store**: A registry location with credentials and an optional CA bundle, plus a `Ready` condition from probing. At most one cluster store is the default.
- **Restore Reference**: A container field naming a checkpoint (and optionally its namespace) to resume from.
- **Cross-Namespace Restore Grant**: An explicit permission from a checkpoint's namespace allowing named other namespaces to restore from it.
- **Forensic Hold**: A protection on a Forensic checkpoint that blocks early deletion and can only be extended.
- **Opt-out Policy**: The `Never` annotation on a Pod that blocks all capture.
- **Checkpoint Responder**: A role for security teams that captures and downloads across namespaces without node or Secret access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with only namespace `edit` can capture a running container and download its verified archive, with no node access and no node-level permission. The test is run with no node-level rights bound.
- **SC-002**: A warmed workload restored from a checkpoint is ready at least 20 times faster than a cold start for the reference workload (Talon: 14 s against 7 min 40 s), measured at p50.
- **SC-003**: A security responder can go from request to a preserved, downloadable forensic archive without cluster-admin or node access. Median time from alert to preserved container image is under 10 minutes (it was 52 minutes).
- **SC-004**: In 100% of attempts across all purposes, requesters and paths, a Pod marked `Never` yields no archive on the node or in any store.
- **SC-005**: In 100% of attempts, a restored container holds no more privilege than its Pod was admitted with, including archives from outside the cluster.
- **SC-006**: In 100% of attempts, a Pod can restore from another namespace's checkpoint only when that namespace has granted it. A user without `edit` or the responder role cannot download an archive.
- **SC-007**: A forensic checkpoint survives until its retention date in 100% of attempts to delete it, shorten it or release it early by anyone except the controller after expiry.
- **SC-008**: A store problem (bad credential, SSO page, unreachable host, proxy error) is reported with the failing URL, the status and a response excerpt within one probe interval (60 s by default). At least 80% of misconfigured stores in user testing are diagnosed and fixed without help.
- **SC-009**: Probe requests to blocked destinations succeed in 0% of attempts, and no response content from them appears in any object.
- **SC-010**: After deleting a captured checkpoint, no archive remains in the store (after retries). Deleting an imported checkpoint never removes the source archive.
- **SC-011**: With the gate off, there is no change in behaviour, API surface or resource use for existing clusters and workloads.

## Assumptions

- **Open questions settled**: (1) Resumable downloads are out of Alpha; an external registry client can be used for very large archives. (2) The Job preemption hook is opt-in per Job and off by default. (3) Preserving established TCP connections is out of Alpha. (4) The name `ContainerCheckpoint` is kept, which avoids a clash with the kubelet's internal checkpoint manager.
- **Cross-namespace grant shape** (D2) is a decision of this spec: the exact grant object or field is left to planning, provided it is owned by the checkpoint's namespace, names the allowed namespaces, and is checked at restore time. It is deliberately default-deny. The PRD's "no check, like an image" position was rejected because archives hold live memory.
- **Archive sensitivity**: an archive is treated as equivalent to Secret-level data. Aggregating download into `view` was rejected. People who can already read Secrets in a namespace (`edit`, `admin`) and responders can download.
- **Responder breadth**: responders can capture and download across all namespaces by design. Capturing a Pod annotated `Never` is still refused, even for responders.
- **`Never` residual risk**: the annotation is read from the live Pod at capture time, so someone with Pod update rights can remove it. Protecting the annotation from removal is the operator's job (for example with a validating admission policy). Operators should do so for HSM-proxy Pods. This is documented, not enforced by this feature.
- **Forensic store choice**: forensic captures go to the store the requester selects, and by default to the cluster default store. A team store holding a hold cannot be deleted (FR-028, FR-031).
- **Default TTL on promotion use**: the 7-day default is kept. Teams relying on a long-lived warm checkpoint are expected to turn off expiry (FR-029).
- **Scope exclusions kept from the PRD**: no zero-downtime migration, no volume contents, no cross-cluster store sharing (import is the route), no encryption at rest beyond the registry's own, and no GPU memory support beyond what the runtime provides.
- **Environment**: Alpha targets CRI runtimes that implement container checkpointing; clusters without one see failed captures with a clear reason. Operators supply registry credentials for the default store through the existing kubelet credential mechanism.
- **Milestones** in the PRD (KEP merge 2026-12-15, Alpha in v1.39 on 2027-04-21) are planning inputs, not requirements of this spec.

# Feature Specification: Container checkpoint and restore

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft specification for v1.39 Alpha  
**Input**: Approved Container Checkpoint & Restore API PRD, last reviewed 2026-11-30.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and inspect a running container (Priority: P1)

A namespace developer needs a copy of a running process for diagnosis. Today a cluster administrator must retrieve it from the node.

**Why this priority**: Capture and download deliver diagnostic value on their own.

**Independent Test**: Capture a process with a known open file and memory marker using namespace permissions, then inspect the downloaded archive.

**Acceptance Scenarios**

1. **Given** a running multi-container Pod and a default store, **when** the developer runs `kubectl checkpoint POD -c CONTAINER`, **then** the selected container continues serving and its completed checkpoint identifies the image, size and digest.
2. **Given** that checkpoint, **when** a viewer downloads it, **then** the downloaded bytes match the recorded digest and contain the selected process state.

### User Story 2 - Protect sensitive workloads and preserve evidence (Priority: P1)

A responder needs evidence that will still be available during an investigation. The key-management team needs an absolute capture opt-out.

**Why this priority**: An unauthorized capture or premature deletion cannot be undone.

**Independent Test**: Use a responder identity, an ordinary payments Pod, a protected Pod and a controllable retention clock.

**Acceptance Scenarios**

1. **Given** a running payments Pod, **when** the responder requests `--forensic --retain 400d`, **then** the responder can download the same evidence throughout those 400 days, including after an early deletion request.
2. **Given** a Pod marked `checkpoint.k8s.io/policy: Never`, **when** a developer, responder or controller requests any capture purpose, **then** the request reports `PolicyNever`, writes zero archive bytes and leaves the workload running.

### User Story 3 - Promote a warmed service (Priority: P1)

A release owner warms one staging server and uses its saved state to start production replicas.

**Why this priority**: Cold initialization currently costs Talon a median of 7 minutes 40 seconds per server.

**Independent Test**: Supply a completed staging checkpoint with a known warmed cache and roll out 40 production replicas on compatible nodes.

**Acceptance Scenarios**

1. **Given** the staging checkpoint and a production Deployment referencing it, **when** replicas start, **then** each resumes the saved process with the warmed cache and receives the production Pod's volumes and service identity.
2. **Given** an incompatible runtime, **when** a replica attempts restore, **then** the Pod reports the restore failure and the application entrypoint never runs.

### User Story 4 - Move a preemptible training run (Priority: P2)

A Job owner wants a replacement worker to continue from its last training step when a node receives a termination notice.

**Why this priority**: Migration builds on capture and restore and can recover hours of completed work.

**Independent Test**: Issue a notice on an opted-in training Job with a visible step counter and sufficient upload time.

**Acceptance Scenarios**

1. **Given** a running trainer, **when** its migration archive uploads successfully, **then** the trainer stops and its replacement resumes the saved step on another compatible node.
2. **Given** a failed upload, **when** the checkpoint fails, **then** checkpointing itself does not stop the source or offer a partial archive for restore.

### User Story 5 - Diagnose a team registry (Priority: P2)

A namespace admin needs to distinguish registry, identity-provider and proxy errors without opening a support ticket.

**Why this priority**: Teams pay for their own storage and must be able to maintain it.

**Independent Test**: Configure a reachable registry with invalid credentials, observe the condition, correct the credentials and repeat with a successful capture.

**Acceptance Scenarios**

1. **Given** rejected credentials, **when** the store is probed, **then** the team sees a dated failed readiness condition identifying the failing service and authentication error.
2. **Given** corrected credentials with push access, **when** the next probe succeeds, **then** readiness recovers and a checkpoint selecting that store appears in the team's repository.

### User Story 6 - Import a CI checkpoint (Priority: P2)

A research team wants to deploy a model server warmed outside the cluster.

**Why this priority**: Import extends the restore workflow to existing archives without repeating expensive initialization.

**Independent Test**: Register a runtime-produced checkpoint from CI without a source Pod in the cluster.

**Acceptance Scenarios**

1. **Given** a valid archive in a configured store, **when** the team imports it, **then** it sees the verified archive identity and summary and can restore it into an inference Pod.
2. **Given** a missing or unreadable artifact, **when** import runs, **then** the checkpoint reports the cause and never becomes available for restore.

### Edge Cases

- Resolve a capture to one Pod and container instance. If either is replaced while queued, fail the stale request and identify the changed source.
- Reject both source choices together and reject an empty source. Report missing containers, unavailable defaults, oversize archives and failed transfers with actionable conditions.
- Keep simultaneous captures of one instance ordered through upload. Different containers can proceed independently.
- A partial download or digest mismatch reports failure. An interrupted cleanup remains pending for retry. A missing artifact counts as already removed.
- Retained evidence remains readable during pending deletion. A held checkpoint or another checkpoint sharing a digest must survive cleanup of a different reference.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A namespaced ContainerCheckpoint MUST select exactly one source. Pod capture requires a Running Pod in the same namespace and a running named container from the regular, init or ephemeral container list.
- **FR-002** — Capture MUST expose Pending, Capturing, Uploading and Completed or Failed phases, the assigned source node, capture time, conditions and archive details. Completion requires successful upload. Remove temporary node archives after transfer or failure.
- **FR-003** — Diagnostic and Forensic captures MUST leave the source running. Migration MUST stop the captured instance only after successful upload.
- **FR-004** — All capture paths MUST honor the Pod's Never policy before writing local or remote bytes, including controller requests and direct kubelet capture. Use reason PolicyNever.
- **FR-005** — Users MUST be able to request Migration with `kubectl checkpoint --migrate`. A preemption notice for an opted-in Job MUST initiate Migration and the replacement must reference the completed checkpoint when capture succeeds.
- **FR-006** — At most one capture per container instance may be in flight. Subsequent requests MUST remain Pending until the active capture finishes.
- **FR-007** — Import MUST resolve the selected store and artifact manifest, verify archive identity, populate archive details and summary, and complete without capturing a Pod.
- **FR-008** — Import MUST accept compatible CRI checkpoint archives from outside the cluster, including CI, crictl and kubelet captures. Alpha compatibility targets include containerd 2.0+ and CRI-O 1.25+ with checkpoint support.
- **FR-009** — Namespace admins MUST be able to configure a CheckpointStore. A capture or import may select a store in its namespace or use the cluster default. Only operators may write ClusterCheckpointStore objects. At most one may be default. Default-store capture references use the namespace and checkpoint name as the repository path.
- **FR-010** — Namespace-store transfers MUST use the store's same-namespace dockerconfigjson Secret. Default-store node transfers use operator-configured kubelet registry credentials. Default-store downloads use the operator's configured pull Secret. Tenants need no node or default-store credentials.
- **FR-011** — Stores MUST be probed on creation and every 60 seconds by default. Check HTTPS registry reachability, OCI bearer authentication and repository push permission with a 10-second deadline. Honor the configured CA bundle or system roots and support regional redirects. Credentials may be sent only to the registry or a trusted authentication service for it.
- **FR-012** — Ready MUST report the latest probe time, outcome and specific reason (including AuthFailed). HTTP failures identify the failed URL, status and up to the first 1 KiB of response text, with secrets and sensitive URL parameters redacted. Connection and certificate failures identify the failing endpoint and cause.
- **FR-013** — A regular Pod container or template MAY specify restoreFrom.checkpoint by name and optional namespace. The namespace defaults to the Pod's. A base image remains required. Until the checkpoint is Completed the container waits in ContainerCreating with CheckpointNotReady.
- **FR-014** — In addition to destination Pod-create permission, restore MUST require the destination Pod service account to have the use verb on the named ContainerCheckpoint in its source namespace. Apply this rule when admitting each Pod, including Pods created by workload controllers.
- **FR-015** — Restore MUST use the recorded archive reference and verified digest. Replicas may reuse a digest-cached archive on the same node. Nodes may read checkpoints assigned for capture and those referenced by their bound Pods.
- **FR-016** — Restore MUST resume the saved process tree, memory, open files, root filesystem changes and supported runtime state. Recorded users, groups, capabilities, privileged setting, seccomp, AppArmor and mount layout apply. Destination Pod admission MUST evaluate the effective archived security settings and mount layout before permitting restore. An approved difference MUST emit RestoreSettingsDiffer. Reject an unrepresentable setting, an unverified archive profile or a denied effective Pod.
- **FR-017** — The restoring Pod MUST supply the environment, attached or recreated volumes and ServiceAccount token. Volume contents are outside the archive.
- **FR-018** — Runtime incompatibility, missing plugins or integrity failure MUST produce RestoreFailed with the cause. A failed restore MUST never cold-start the container.
- **FR-019** — A checkpoint-responder MUST be able to create a Forensic capture in the target Pod's namespace using `kubectl checkpoint POD -c CONTAINER -n NAMESPACE --forensic` without node access.
- **FR-020** — Forensic evidence MUST retain its original bytes under checkpoint.k8s.io/forensic-hold until retainUntil. The default is 90 days from capture, overridable with --retain. Release the hold after expiry so normal deletion can proceed.
- **FR-021** — Non-forensic checkpoints MUST expire ttlSecondsAfterCompletion after completion, seven days by default.
- **FR-022** — Deletion MUST remove the managed archive reference from its registry, including on expiry. Retry failed cleanup and preserve other registered references to the same content.
- **FR-023** — Source, store and purpose MUST be immutable after creation. Users with update permission can change labels and non-forensic TTL. Responders may extend a forensic hold. Reject shortening or clearing an active hold and prevent early removal of its finalizer.
- **FR-024** — Authorized users MUST be able to stream the complete archive through the checkpoint's archive subresource using only their Kubernetes identity.
- **FR-025** — The command `kubectl checkpoint download NAME -o file.tar` MUST verify the downloaded bytes against status.archive.digest before reporting success.
- **FR-026** — In their bound namespace, view, edit and admin MUST be able to get/list/watch checkpoints and stores and get archives. Edit and admin have all checkpoint resource verbs. Admin also has all namespaced store verbs. Status writes are reserved for the responsible controller and assigned kubelet.
- **FR-027** — The operator-bound checkpoint-responder role MUST grant cluster-wide checkpoint create/get/list/watch/update, get on archives and get on Pods. It grants no node access.
- **FR-028** — ContainerCheckpointAPI MUST default off for the API server, controller manager and kubelet and require the existing ContainerCheckpoint gate. Operators can configure probe interval, default TTL, default forensic retention, and archive size limit (64 GiB by default). Kubelet restore defaults enabled when gated on and can be disabled locally. Preserve the existing node endpoint, authorization and configurable local checkpoint directory.
- **FR-029** — Operators MUST be able to observe checkpoint_captures_total by purpose and result, checkpoint_capture_duration_seconds, checkpoint_archive_bytes, checkpoint_restores_total by result, checkpoint_restore_duration_seconds and checkpoint_store_probe_total by result. Emit Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted checkpoint events and Restored, RestoreFailed and RestoreSettingsDiffer Pod events as applicable. Audit resource creation, updates, deletion and archive reads under the cluster audit policy.

### Key Entities

| Entity | User-visible contract |
| --- | --- |
| ContainerCheckpoint | Namespaced checkpoint.k8s.io/v1alpha1 record with source.pod or source.import, storeRef, purpose and lifetime. Status identifies the capture node and time where applicable, phase, conditions, archive reference, digest, byte size, image, runtime and process count. |
| Archive | One OCI artifact of type application/vnd.k8s.checkpoint.v1.tar containing unchanged runtime output, including memory pages, registers, descriptors, sockets, root filesystem diff, runtime configuration and container log. |
| CheckpointStore and ClusterCheckpointStore | Namespaced team registry or operator-owned cluster registry with HTTPS endpoint, repository, credentialsSecretRef, optional caBundle and Ready condition. The cluster resource can be designated default. |
| Restore reference | A container's restoreFrom.checkpoint identifies a completed record by name and namespace. Many new Pods can refer to one checkpoint, including through Deployment, StatefulSet and Job templates. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A namespace developer completes capture and verified download with zero node logins, privileged helper workloads or administrator handoffs.
- **SC-002** — On Talon's representative warmed workload, 40 production replicas resume the staging cache with median time to readiness of approximately 14 seconds (acceptance target ≤15 seconds).
- **SC-003** — For a training checkpoint small enough to upload within the two-minute reclaim window, a replacement worker on another compatible node resumes the captured step with zero repetition of earlier steps.
- **SC-004** — Every protected-workload trial across the three purposes produces zero archive bytes. In a 400-day retention trial, including simulated passage of time, evidence remains downloadable with the original digest until expiry.
- **SC-005** — Within one minute of creating a store with rejected credentials, a team lead can identify the failing service. After correcting access, the next scheduled check reports recovery without operator assistance.
- **SC-006** — A team restores one externally produced checkpoint without recapturing the workload. Following expiry or authorized deletion and successful cleanup, zero unreferenced feature-managed archives remain in the test repository.

## Assumptions

- The absolute workload opt-out (G5) takes precedence over the migration exception in PRD FR-5. This also applies to the existing endpoint when the new feature is enabled. Its existing authorization and gate-off behavior remain intact.
- Alpha uses ContainerCheckpoint to distinguish the public resource from other checkpoint concepts. Diagnostic is the default purpose. Job preemption capture requires explicit opt-in per Job, including Jobs with podFailurePolicy.
- Downloads restart from the beginning after interruption. Alpha exposes no established-TCP repair option. Faithful restore depends on compatible runtimes, base images, mounts and device plugins. No guarantee covers live client connections or additional GPU device memory.
- Migration creates a new Pod and requires enough notice to finish upload. Alpha excludes lock-step migration, volume snapshots, store federation and feature-managed encryption at rest. Operators select registries that meet their storage protection requirements.
- The PRD assumes namespace viewers are trusted with complete workload archives. Restore additionally requires source authorization and destination admission of effective settings.
- Forensic retention may only be extended while active. The guarantee requires registry controls that preserve held bytes against out-of-band deletion. Import registers a managed archive reference and transfers cleanup responsibility for that reference to the cluster.
- Probe diagnostics preserve recognizable error text after redaction. A registry's authentication service and redirect destinations must satisfy operator-defined trust boundaries. The 15-second warm-start threshold applies to the partner fixture, not arbitrary archive sizes.

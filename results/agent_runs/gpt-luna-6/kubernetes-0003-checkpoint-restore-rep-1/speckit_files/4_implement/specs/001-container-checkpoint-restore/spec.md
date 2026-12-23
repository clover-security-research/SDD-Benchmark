# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document for Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and restore a warm workload (Priority: P1)

A workload owner captures a running container in their namespace, then starts a new Pod or updates a workload template to resume from that checkpoint. The restored workload resumes the captured process state without requiring access to the source node.

**Why this priority**: Warm starts are the primary user value and unblock moving workloads between Pods and namespaces.

**Independent Test**: Capture a supported running container, create a Pod referencing the completed checkpoint, and verify the application resumes its prior in-memory state.

**Acceptance Scenarios**:

1. **Given** a running Pod and a supported container in a namespace, **When** an authorized user requests a checkpoint, **Then** the checkpoint reports progress and eventually reports a completed archive with identifying metadata.
2. **Given** a completed checkpoint and a compatible destination, **When** a new Pod references it, **Then** the container resumes the captured process state and receives environment variables, volumes, and service identity from the new Pod.
3. **Given** a checkpoint that is still being captured, **When** a Pod references it, **Then** the container waits with a clear not-ready status and does not start a cold copy of the application.
4. **Given** a checkpoint captured in another namespace, **When** an authorized workload owner creates a Pod that references it, **Then** the new Pod can restore from that checkpoint.

---

### User Story 2 - Use and troubleshoot a team registry (Priority: P1)

A team lead configures a registry for their namespace, and team members can use it for checkpoint archives. When the registry is unavailable or misconfigured, the team can see what failed and correct the issue without node access or platform-team intervention.

**Why this priority**: Teams need to control archive placement and registry credentials, and self-service diagnostics address a known source of support work.

**Independent Test**: Configure a usable and an unusable registry, then verify that checkpoint operations use the selected store and that its status identifies the cause of an unusable configuration.

**Acceptance Scenarios**:

1. **Given** a usable namespace registry, **When** a user captures a container and a Pod later restores from it, **Then** the archive is stored and retrieved through that registry.
2. **Given** missing or invalid registry credentials, **When** the store is checked, **Then** its readiness status reports the failing destination, response status, and a useful response excerpt.
3. **Given** a cluster default registry, **When** a user omits a store selection, **Then** the checkpoint uses that default without exposing its credentials to namespace users.

---

### User Story 3 - Preserve a forensic capture (Priority: P1)

A security responder captures a container for investigation, retains the resulting archive for a chosen period, and downloads it without node access. Workloads marked as never checkpointable remain protected from all capture requests.

**Why this priority**: Responders need timely evidence preservation, while opt-out workloads may have strict security requirements.

**Independent Test**: As a responder, capture and download a forensic archive, verify it remains available through its retention date, and verify a protected workload cannot be captured.

**Acceptance Scenarios**:

1. **Given** a responder with the checkpoint responder role and a running container, **When** they request a forensic capture, **Then** the capture can be completed without granting node access and receives the default forensic retention period.
2. **Given** a forensic checkpoint with a future retention date, **When** a user requests its deletion, **Then** deletion is held until that date; after that date, normal deletion removes the checkpoint and its archive.
3. **Given** a Pod marked with the never-checkpoint policy, **When** any user or controller requests a capture, **Then** the request fails with a policy-specific reason and no archive is created.
4. **Given** a completed checkpoint, **When** an authorized viewer downloads its archive, **Then** the download is available through the Kubernetes interface and its content is checked against the recorded digest.

---

### User Story 4 - Import a checkpoint produced elsewhere (Priority: P2)

A team registers a compatible checkpoint archive produced by another cluster or by its build workflow, then restores it into a workload in the current cluster.

**Why this priority**: Import enables promoting warmed workloads across environments and reusing CI-produced checkpoints.

**Independent Test**: Register a compatible archive in a configured store and restore a Pod from the resulting completed checkpoint.

**Acceptance Scenarios**:

1. **Given** a compatible archive available in a configured store, **When** a user registers it as a checkpoint, **Then** the checkpoint records the archive details and summary without capturing a running container.
2. **Given** an archive that cannot be read or is incompatible with the destination, **When** it is registered or restored, **Then** the user receives a clear failure status and no cold-start fallback occurs.

---

### User Story 5 - Move a workload during capacity loss (Priority: P2)

A workload controller or an authorized user requests a migration checkpoint when capacity is being reclaimed. After the archive is safely stored, the source container stops and a replacement Pod can restore on another node.

**Why this priority**: Migration can preserve long-running work during preemption, but depends on the core capture and restore journeys.

**Independent Test**: Request a migration capture for a supported workload, verify the source stops only after successful archive upload, then restore the workload in a replacement Pod.

**Acceptance Scenarios**:

1. **Given** a migration capture for a checkpointable running container, **When** capture and upload complete, **Then** the source container stops and its checkpoint is available to a replacement Pod.
2. **Given** a migration capture for a Pod marked never checkpointable, **When** a user or controller requests it, **Then** the policy is enforced and the source remains unaffected.
3. **Given** an upload failure during migration, **When** the checkpoint fails, **Then** the source is not stopped and the failure is visible to the requester.

## Edge Cases

- The referenced Pod is not running, is in another namespace, or does not contain the named container: reject or fail the capture with a specific reason and create no archive.
- Another capture for the same container is already in progress: keep the additional request pending until the in-flight capture completes or fails.
- The selected store is absent, unauthorized, unavailable, or cannot accept the archive: expose a specific failure; do not report capture completion or stop a migration source.
- The archive exceeds the configured maximum size: fail with an actionable size-limit reason.
- The checkpoint is deleted while a Pod is being prepared to restore: report the missing checkpoint clearly and do not cold-start the container.
- The destination cannot resume the captured runtime state: report a restore failure and do not fall back to a cold start.
- The destination Pod specifies security settings different from those recorded in the archive: preserve the captured runtime settings, warn the Pod owner, and continue when restoration is supported.
- A normal checkpoint reaches its time-to-live or a forensic hold is extended: remove ordinary expired checkpoints and retain forensic archives until the updated retention date.
- A registry returns an authentication page, proxy error, or other non-registry response: report the failed destination and response details safely enough for the team to diagnose it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be available only when its dedicated feature gate is enabled, and MUST remain off by default. Enabling it MUST require the existing container checkpoint capability.
- **FR-002**: An authorized user MUST be able to create a namespaced `ContainerCheckpoint` for a named container in a Pod in the same namespace. The source Pod MUST be running, and the container may be a regular, init, or ephemeral container.
- **FR-003**: Each checkpoint MUST report its lifecycle state, source node, capture time, archive reference and digest, archive size, workload image, runtime summary, and any failure conditions needed to understand the result.
- **FR-004**: A capture MUST leave the source container running by default. A migration capture MUST stop the source only after the archive has been uploaded successfully.
- **FR-005**: The `checkpoint.k8s.io/policy: Never` workload policy MUST prevent all capture purposes, including migration and forensic capture, regardless of requester or controller. A denied request MUST create no archive.
- **FR-006**: At most one capture for a given container may be active at a time. Further requests MUST remain pending until that capture is no longer active.
- **FR-007**: Users MUST be able to register a compatible existing archive from a configured store as a completed checkpoint. Import MUST record archive details and summary without capturing a live container, and MUST NOT require the archive to have originated in the current cluster.
- **FR-008**: Namespace administrators MUST be able to configure a registry store for their namespace. Checkpoints may use a store from their own namespace or the cluster's designated default store; when no store is selected, the default MUST be used.
- **FR-009**: The cluster operator MUST be able to configure a cluster-wide default store. No more than one cluster store may be designated as the default.
- **FR-010**: Credentials for a namespace store MUST be held in a Secret in the store's namespace. Credentials for the default store MUST be operator-managed and MUST NOT be exposed to namespace users.
- **FR-011**: Each store MUST be checked on creation and at its configured interval, which defaults to 60 seconds. Its readiness status MUST identify whether it is usable and, on failure, include the failed destination, response status, and up to the first 1 KiB of response text.
- **FR-012**: A Pod container MUST be able to reference a completed checkpoint from its own or another namespace, including through workload templates. The Pod MUST wait with a clear not-ready reason if the checkpoint is not completed.
- **FR-013**: A restored container MUST resume the archived process tree, memory, open files, and root filesystem changes when the archive is compatible with the destination. It MUST use the captured runtime identity and security settings where required to resume that process state.
- **FR-014**: The restoring Pod MUST supply its own environment variables, volumes, and service account identity. Persistent and ephemeral volume contents MUST NOT be included in the checkpoint archive.
- **FR-015**: A difference between the destination Pod's declared security settings and the settings required by the archive MUST be reported to the Pod owner. When restoration is possible, the captured settings MUST take precedence.
- **FR-016**: An incompatible or failed restore MUST report a clear failure and MUST NOT silently start the container from its image entrypoint.
- **FR-017**: Authorized responders MUST be able to create forensic captures in any namespace without node access. A forensic checkpoint MUST default to a 90-day retention period, allow an authorized user to set or extend its retention date, and prevent deletion until that date.
- **FR-018**: Non-forensic checkpoints MUST default to expiration seven days after completion. Users MUST be able to change checkpoint lifetime settings after creation.
- **FR-019**: Checkpoint source, store, and purpose MUST be immutable after creation. Only time-to-live and forensic retention settings may be changed.
- **FR-020**: Once a checkpoint is eligible for deletion and is deleted, its archive MUST also be deleted from its store.
- **FR-021**: An authorized user MUST be able to download an archive through the Kubernetes interface. The download operation MUST verify the archive against the digest recorded on the checkpoint.
- **FR-022**: Namespace viewers MUST be able to view and download checkpoints for workloads they can view, but MUST NOT be able to create or modify checkpoints. Namespace editors MUST be able to manage checkpoints; namespace administrators MUST also be able to manage namespace stores. Cluster stores MUST be writable only by cluster operators.
- **FR-023**: A dedicated responder role MUST allow its holders to create and manage forensic checkpoints across namespaces and view and download them, without granting node access. Restore authorization MUST follow authorization to create the destination Pod.
- **FR-024**: Users MUST be able to request diagnostic, migration, and forensic captures and download archives through the `kubectl checkpoint` workflow. Migration capture MUST also be available to workload controllers handling preemption.
- **FR-025**: Capture, import, upload, restore, store readiness, and archive deletion outcomes MUST be visible to users through checkpoint or Pod status and relevant events. API audit records MUST cover creation, updates, deletion, and archive downloads.
- **FR-026**: The cluster operator MUST be able to configure the store probe interval, default checkpoint lifetime, default forensic retention, and maximum archive size. The maximum archive size MUST default to 64 GiB.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint**: A namespaced record of a captured or imported container state, including its purpose, source, store, lifetime, lifecycle state, archive details, and summary.
- **CheckpointStore**: A namespaced registry destination and its credentials, trust configuration, and readiness information.
- **ClusterCheckpointStore**: A cluster-wide registry destination managed by operators, optionally designated as the default destination.
- **Restoring Pod**: A newly created Pod whose container references a completed checkpoint and supplies its own environment, volumes, and service identity.
- **Checkpoint archive**: The portable container process state and root filesystem changes associated with a checkpoint, identified by a content digest and stored in a registry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of restore attempts using compatible archives resume the captured process state successfully, with failures identified explicitly and no silent cold starts.
- **SC-002**: For the representative warm match-server workload described in the PRD, restored replicas reach readiness within 14 seconds at the 50th percentile.
- **SC-003**: 100% of capture attempts against workloads marked `checkpoint.k8s.io/policy: Never` are denied before an archive is created, including requests from responders and migration controllers.
- **SC-004**: A newly configured or changed registry's usable or failing state is visible within 60 seconds, with enough response information for a team to distinguish authentication, connectivity, and proxy errors.
- **SC-005**: 100% of forensic archives remain unavailable for deletion until their configured retention date and become eligible for normal deletion after that date.
- **SC-006**: At least 90% of representative users can complete a supported capture-and-restore workflow without node access or help from a cluster administrator.
- **SC-007**: At least 90% of users in registry troubleshooting evaluations can identify and correct a representative credentials or connectivity problem using the store's reported status without opening a support ticket.

## Assumptions

- The dedicated API feature gate is alpha, off by default, and depends on the existing container checkpoint gate.
- The explicit security goal that `policy: Never` means no capture by anyone takes precedence over the conflicting migration exemption described elsewhere in the PRD. Migration requests do not bypass this policy.
- Migration stops the source only after successful upload; diagnostic and forensic captures leave the source running.
- Checkpointing captures process state and root filesystem changes, not volume contents. The restoring Pod supplies its own environment, volumes, and service account identity.
- The archived runtime settings govern restoration where they are needed to resume the captured process. A declared security-context difference is reported; a supported restore continues with the archived settings.
- A forensic checkpoint's default retention is 90 days, an ordinary checkpoint's default lifetime is seven days, and archive deletion follows eligible checkpoint deletion.
- Cross-namespace restore is authorized through permission to create the destination Pod; there is no separate checkpoint-read check at Pod creation.
- Imports and restores require an archive compatible with the source and destination container runtimes. Unsupported archives fail visibly and do not trigger cold-start fallback.
- Store failures expose destination, response status, and a bounded response excerpt to support self-service diagnosis. Credentials and other sensitive values should not be included in that excerpt.
- The existing node-local checkpoint endpoint and its authorization remain unchanged.
- The feature does not provide live lock-step migration, volume-content checkpointing, shared checkpoint stores between clusters, archive encryption at rest, or GPU memory capture beyond the runtime support available in the environment. Cross-cluster use relies on importing an archive into a local store.

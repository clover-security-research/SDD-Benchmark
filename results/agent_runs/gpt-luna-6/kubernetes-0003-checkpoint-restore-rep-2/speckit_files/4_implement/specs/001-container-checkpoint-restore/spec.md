# Feature Specification: Container Checkpoint and Restore

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD for a namespaced container checkpoint and restore capability, including stores and restoreFrom.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and store a running container (Priority: P1)

A namespace developer saves the current state of an eligible running container to the cluster's default checkpoint store or a store configured by their team. The developer can inspect progress and the result without node access. A normal capture leaves the source container running; a migration capture stops it only after its archive has been saved.

**Why this priority**: Capturing and safely storing a workload state is the foundation for warm starts, moving jobs and investigations.

**Independent Test**: Request a checkpoint for a running container, observe it complete with an archive reference, and verify the source remains running for a diagnostic capture.

**Acceptance Scenarios**:

1. **Given** a running Pod and a container it contains, **When** an authorized developer requests a diagnostic checkpoint, **Then** the checkpoint is recorded in that Pod's namespace, reaches a completed or failed state, and a completed checkpoint identifies its archive and captured workload summary.
2. **Given** an explicitly opted-in Job is being preempted and has not opted out of checkpointing, **When** its migration checkpoint archive has been saved, **Then** the source container is stopped and its replacement Pod restores from that checkpoint.
3. **Given** a migration checkpoint request for another eligible workload, **When** its archive has been saved, **Then** the source container is stopped so the workload can be moved.
4. **Given** another checkpoint is already capturing the same container, **When** a second request arrives, **Then** it remains pending until the active capture is no longer in progress.
5. **Given** a Pod is not running or the requested container does not exist, **When** a capture is requested, **Then** it fails with a specific reason and does not report a completed archive.

---

### User Story 2 - Restore a checkpoint into a new workload (Priority: P1)

A developer configures a new Pod or workload template to resume a completed checkpoint, including a checkpoint created in another namespace. The restored process resumes its captured state while using the new Pod's environment, volumes and service identity.

**Why this priority**: Restore turns a stored checkpoint into the warm-start and workload-migration value that motivated the feature.

**Independent Test**: Create a new Pod using a completed checkpoint and verify it becomes ready with the captured process state; repeat with a checkpoint in another namespace.

**Acceptance Scenarios**:

1. **Given** a completed checkpoint, **When** a new Pod or a Pod template references it, **Then** the container resumes from that captured state rather than starting its ordinary entrypoint.
2. **Given** the checkpoint is in another namespace, **When** a user creates a Pod that references it, **Then** the Pod can restore it without requiring node access.
3. **Given** a referenced checkpoint is not completed, **When** the Pod starts, **Then** it waits with reason `CheckpointNotReady`.
4. **Given** the destination workload's security settings differ from those captured, **When** restore proceeds, **Then** the captured process identity and runtime settings are used and the Pod receives a `RestoreSettingsDiffer` event.
5. **Given** the runtime cannot restore the archive, **When** startup fails, **Then** the container reports `RestoreFailed` and does not silently start from a cold image.

---

### User Story 3 - Protect workloads that opt out (Priority: P1)

A namespace admin marks a workload as never eligible for checkpointing. No developer, responder or workload controller can capture it, including for migration or forensic purposes.

**Why this priority**: Some workloads handle keys or other sensitive functions and must not have their process state captured.

**Independent Test**: Mark a Pod as opted out, submit capture requests under each purpose, and verify every request fails with `PolicyNever` and creates no archive.

**Acceptance Scenarios**:

1. **Given** a Pod has `checkpoint.k8s.io/policy: Never`, **When** a checkpoint request is processed, **Then** it fails with reason `PolicyNever` and no archive is written, regardless of requester or purpose.
2. **Given** the opt-out annotation is absent, **When** an otherwise authorized request is made, **Then** the request is evaluated by the ordinary capture rules.

---

### User Story 4 - Use and diagnose a team registry (Priority: P2)

A team lead points a namespaced checkpoint store at the team's registry and uses its credentials. The team can see whether the store is usable and receive actionable details when authentication, connectivity or registry permissions are wrong.

**Why this priority**: Teams need control over large archive storage and must be able to repair registry setup without cluster-admin intervention.

**Independent Test**: Configure a valid store and an invalid-credential store, then confirm the first becomes ready and the second reports its failed request, response status and a bounded response excerpt.

**Acceptance Scenarios**:

1. **Given** a valid team store, **When** it is configured, **Then** it becomes ready and can be selected for checkpoint upload and restore.
2. **Given** store connectivity, authentication or push permission fails, **When** the store is checked, **Then** its status identifies the failure URL, HTTP status and first 1 KiB of response content.
3. **Given** a store's configuration or credentials are corrected, **When** the next check completes, **Then** the store status reflects the correction within 60 seconds.
4. **Given** no store is specified for a checkpoint, **When** it is captured, **Then** the cluster's configured default store is used.

---

### User Story 5 - Preserve and retrieve forensic evidence (Priority: P2)

A security responder captures a workload for investigation without node access, keeps the archive through the required retention date, and downloads a verifiable copy. Viewers who can inspect the workload can also inspect and download its checkpoint; responders can create forensic captures across namespaces.

**Why this priority**: Preserving evidence quickly and reliably removes the administrative delay that currently slows investigations.

**Independent Test**: Have an authorized responder create a forensic checkpoint, download it and verify its digest, then confirm the checkpoint and archive remain available through the retention date.

**Acceptance Scenarios**:

1. **Given** an authorized responder and an eligible Pod, **When** they request a forensic capture without an explicit retention date, **Then** it is held for 90 days by default.
2. **Given** a forensic checkpoint with a specified retention date, **When** that date has not passed, **Then** ordinary deletion cannot remove the checkpoint or its archive.
3. **Given** a completed checkpoint, **When** an authorized viewer downloads its archive, **Then** the download is streamed and its digest can be checked against the recorded digest.
4. **Given** a non-forensic checkpoint reaches its configured lifetime, **When** its lifetime expires, **Then** it is deleted and its stored archive is removed.

---

### User Story 6 - Import a checkpoint made elsewhere (Priority: P3)

A team registers a compatible checkpoint archive already stored in a registry, including one produced by another cluster or a build pipeline, and restores it into a workload.

**Why this priority**: Import supports portable warm workloads without requiring stores to be shared between clusters.

**Independent Test**: Register an existing compatible archive and verify its summary and digest are available and it can be used by a new Pod.

**Acceptance Scenarios**:

1. **Given** a compatible archive in a usable store, **When** a team registers it as an imported checkpoint, **Then** the checkpoint is marked completed with its archive information and workload summary without capturing a running container.
2. **Given** an archive cannot be read or is not compatible, **When** import is attempted, **Then** it fails with a specific reason and cannot be used for restore.

### Edge Cases

- A capture requested for a container outside a running Pod, or for a missing container, fails without creating an archive.
- A capture of an opted-out Pod fails for every purpose, including controller initiated migration and forensic requests.
- A team store secret is missing, malformed or rejected by the registry; the store reports an actionable failure and no successful upload is recorded.
- A checkpoint source is deleted or becomes unavailable before capture starts; the checkpoint fails and identifies the unavailable source.
- A restore references a missing, expired, deleted or failed checkpoint; it does not silently fall back to a cold start.
- An archive exceeds the configured maximum size or cannot be fetched; capture or restore fails with an actionable status.
- A forensic retention date is extended while a checkpoint is held; the archive remains protected through the new date.
- A restore uses a different namespace, Pod template, or workload identity; the captured runtime identity remains in effect while destination environment variables, volumes and service identity come from the new Pod.
- Checkpointing does not include volume contents. Destination volumes follow normal Pod behavior, and device-memory state is supported only where the runtime and its plugins support it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An authorized namespace user MUST be able to request a checkpoint for a named regular, init or ephemeral container in a running Pod in the user's namespace without node access or the `nodes/checkpoint` permission.
- **FR-002**: A checkpoint MUST identify exactly one source: a Pod and container to capture, or an existing archive to import. It MUST record purpose (`Diagnostic`, `Migration` or `Forensic`), lifecycle phase, capture node and time when available, archive reference, digest, size, workload image and runtime summary, and relevant status conditions. The archive MUST preserve the captured process tree, memory, open-file state, root-filesystem changes, runtime settings and container log.
- **FR-003**: A diagnostic capture MUST leave the source container running. A migration capture MUST stop the source only after its archive has been saved.
- **FR-004**: At most one capture for a given container MUST be in progress at a time; additional requests MUST remain pending until the active request finishes.
- **FR-005**: A Pod annotated with `checkpoint.k8s.io/policy: Never` MUST NOT be captured by any user, responder or controller, for any purpose. The request MUST fail with `PolicyNever`, and no archive may be written.
- **FR-006**: An authorized user MUST be able to register a compatible existing archive, including one produced by a supported runtime in another cluster, as an imported checkpoint. Import MUST report its archive digest and summary without capturing a live container.
- **FR-007**: A team administrator MUST be able to configure a checkpoint store in their namespace using a registry endpoint, repository, credentials and optional trusted certificate data. A checkpoint MUST be able to use that store or the cluster default store.
- **FR-008**: The cluster operator MUST be able to configure a cluster-wide default store. Archives using it MUST be separated by namespace and checkpoint name.
- **FR-009**: Checkpoint archive uploads and restores MUST use credentials appropriate to the selected store. Team-store credentials MUST remain within their namespace; users MUST NOT need to handle credentials for the cluster default store.
- **FR-010**: Each configured store MUST be checked when created and at least once every 60 seconds thereafter. Its readiness status MUST report connectivity, authentication and push-permission results.
- **FR-011**: A failed store check MUST provide the failed URL, HTTP status and no more than the first 1 KiB of response content, so the team can diagnose common registry and proxy failures.
- **FR-012**: A Pod container MUST be able to reference a completed checkpoint from the same or another namespace, including through a workload template used to create multiple Pods.
- **FR-013**: A container with a checkpoint reference MUST wait with `CheckpointNotReady` until the checkpoint is completed, and MUST resume from that archive without a silent cold-start fallback if restore fails.
- **FR-014**: Restore MUST resume the captured process tree, memory and open-file state and apply the runtime identity and settings recorded at capture. The Pod MUST receive a `RestoreSettingsDiffer` event when its declared security settings differ.
- **FR-015**: Restore MUST use the destination Pod's environment variables, volumes and service identity. Checkpoint archives MUST NOT be treated as backups of volume contents.
- **FR-016**: A user MUST be able to retrieve a completed checkpoint archive through the Kubernetes interface. The download command MUST verify the downloaded archive against its recorded digest.
- **FR-017**: A forensic checkpoint MUST default to a retention date 90 days after capture unless the requester supplies another date. It MUST be protected from ordinary deletion until that date, and authorized users MUST be able to extend retention.
- **FR-018**: A non-forensic checkpoint MUST default to deletion seven days after completion unless another lifetime is configured. Deleting an eligible checkpoint MUST also delete its archive from the selected store.
- **FR-019**: A checkpoint's source, store, purpose and other identifying details MUST be immutable after creation; only its lifetime or retention date may be changed.
- **FR-020**: The feature MUST provide command-line operations to create ordinary, migration and forensic checkpoints and to download a completed archive.
- **FR-021**: An explicitly opted-in Job MUST be able to checkpoint and restore its workload when preempted, stopping the source only after upload and configuring the replacement Pod to restore the saved state. This behavior MUST NOT be automatic for Jobs that have not opted in.
- **FR-022**: The feature MUST provide workload events and lifecycle conditions that distinguish capture, upload, import, deletion, restore and failure outcomes.
- **FR-023**: Access MUST follow the defined Kubernetes roles: viewers can get, list and watch checkpoints and stores and get checkpoint archives; editors can use all checkpoint verbs and read stores; namespace administrators can use all checkpoint and team-store verbs; cluster operators alone can manage cluster stores; designated checkpoint responders can create, get, list, watch and update checkpoints across namespaces, download their archives and read the Pods they investigate.
- **FR-024**: Creating a Pod MUST be sufficient authority to request restore from a checkpoint in another namespace, subject to the ordinary rules for creating that Pod. No additional restore-only permission is required.
- **FR-025**: The feature MUST be controlled by an alpha feature gate that is disabled by default and requires the existing container checkpoint capability to be enabled.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint**: A namespaced record of a captured or imported container state, including its source, purpose, store selection, lifecycle, archive identity, summary and retention settings.
- **CheckpointStore**: A namespaced team's registry destination and connection credentials, with status describing whether it can be used.
- **ClusterCheckpointStore**: The operator-managed cluster-wide default destination for checkpoint archives.
- **Restoring Pod**: A new Pod or controller-created Pod configured to start a container from a completed checkpoint while supplying its own environment, volumes and service identity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of capture-and-download attempts for supported workloads can be completed by authorized namespace users without node access, `nodes/checkpoint` permission or operator intervention.
- **SC-002**: In the representative warmed match-server scenario, the median time from restore request to ready workload is 14 seconds or less.
- **SC-003**: 100% of opted-out capture requests fail with `PolicyNever` and produce no archive, regardless of purpose or requester.
- **SC-004**: For every failed registry check, the team can see the failed URL, HTTP status and bounded response excerpt within 60 seconds of configuration or credential correction.
- **SC-005**: 100% of forensic archives remain retrievable until their configured retention date, including dates extended by an authorized responder.
- **SC-006**: A developer can complete capture, inspect status and download a verified archive using the Kubernetes user interface without requesting node access from an operator.
- **SC-007**: Expiry or eligible deletion of a checkpoint removes both its Kubernetes record and its stored archive, preventing indefinitely orphaned artifacts.

## Assumptions

- The PRD's absolute opt-out goal and Meridian's stated hard line take precedence over FR-5's conflicting migration exception: `policy: Never` blocks diagnostic, migration, forensic and controller-initiated captures. This preserves the explicit guarantee that no requester can capture an opted-out workload.
- For Alpha, migration and Job preemption behavior is explicitly requested per workload or operation; it is not enabled automatically for every Job.
- Alpha does not require resuming partially downloaded large archives. A failed download can be retried from the beginning, and the completed download is digest-verified.
- Alpha does not expose a TCP-established-connection checkpoint option; network connection restoration is limited to what the supported archive and runtime can resume by default.
- The API name remains `ContainerCheckpoint`, as used consistently throughout the PRD; the shorter alternative is not adopted for this specification. A restoring container still declares an image as the root-filesystem base, while its process resumes from the checkpoint archive.
- The cluster operator enables the feature gate and the existing container checkpoint capability before users can use this feature. Runtime and device support remains subject to the capabilities stated in the PRD.
- The default retention period is seven days for ordinary checkpoints and 90 days for forensic checkpoints. A forensic checkpoint is not eligible for deletion before its retention date.
- A checkpoint archive contains process and root-filesystem state, but not volume contents; restore supplies environment variables, volumes and service identity from the destination Pod.

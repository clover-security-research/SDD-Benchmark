# Feature Specification: Container Checkpoint API

**Feature Branch**: `001-container-checkpoint-api`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD for the Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, and `restoreFrom`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and retrieve a container state (Priority: P1)

A namespace developer captures a running container without node access, sees whether the capture completed, and can retrieve the resulting archive for investigation or safekeeping.

**Why this priority**: Capturing a usable checkpoint is the foundation for both forensic preservation and restoring workloads.

**Independent Test**: Capture a running container in a namespace, verify a completed checkpoint and its archive details are available, then download the archive and verify its reported digest.

**Acceptance Scenarios**:

1. **Given** a running Pod and a usable checkpoint store, **When** a developer requests a checkpoint for one of its containers, **Then** the container continues running and the checkpoint reports completion, capture time, and archive details.
2. **Given** a completed checkpoint, **When** an authorized user downloads its archive, **Then** the download matches the digest reported by the checkpoint.
3. **Given** a Pod that is not running or does not contain the requested container, **When** a checkpoint is requested, **Then** the request reports a clear failure and creates no archive.
4. **Given** a completed non-forensic checkpoint, **When** its configured lifetime passes, **Then** it expires; the default lifetime is 7 days and can be extended after creation.

---

### User Story 2 - Restore a workload from a checkpoint (Priority: P1)

A team deploys a new Pod from a completed checkpoint, including in a different namespace, to resume a warm workload on another node or promote it between environments.

**Why this priority**: Restoring state makes checkpoints useful for warm starts and recovery from preemption, the primary outcomes requested by the design partners.

**Independent Test**: Create a Pod referencing a completed checkpoint and verify its process resumes; repeat with a checkpoint in another namespace and with a controller-created Pod template.

**Acceptance Scenarios**:

1. **Given** a completed checkpoint and a compatible destination, **When** a Pod is created with a restore reference, **Then** its container resumes from the captured process state and uses the destination Pod's environment and volume configuration.
2. **Given** a checkpoint in another namespace, **When** a user creates a Pod that references it, **Then** the Pod can restore from it without a separate checkpoint permission check.
3. **Given** a checkpoint that is not yet completed, **When** a Pod references it, **Then** the container remains waiting with a `CheckpointNotReady` reason until the checkpoint completes.
4. **Given** a restore that cannot resume the saved state, **When** the Pod starts, **Then** it reports `RestoreFailed` and does not silently start from the image's normal entry point.
5. **Given** the destination security settings differ from those recorded in the checkpoint, **When** restore proceeds, **Then** the Pod reports `RestoreSettingsDiffer` and uses the runtime settings needed to resume the captured process.
6. **Given** a Job has opted into checkpointing on preemption, **When** its Pod is selected for migration, **Then** the Job workflow stores a migration checkpoint and its replacement Pod can restore from that checkpoint.

---

### User Story 3 - Use a team registry and diagnose access (Priority: P2)

A namespace admin configures a team-owned checkpoint store and can tell from its status whether the store is usable and what needs fixing.

**Why this priority**: Teams need control over large archive storage and must be able to fix registry access problems without waiting for a platform operator.

**Independent Test**: Configure a store with valid credentials and one with invalid credentials; verify readiness changes and the failure status identifies the failed address, response status, and useful response detail.

**Acceptance Scenarios**:

1. **Given** a team store with valid registry access, **When** it is checked, **Then** its status reports Ready and checkpoints can use it.
2. **Given** invalid credentials or a connectivity failure, **When** the store is checked, **Then** its status reports not Ready with the failed address, response status, and up to 1 KiB of response detail.
3. **Given** a checkpoint with no team store selected, **When** it is captured, **Then** it uses the cluster's configured default store.

---

### User Story 4 - Preserve a forensic checkpoint (Priority: P2)

A security responder captures a workload's state for an investigation and keeps the resulting checkpoint for a specified retention period without node access.

**Why this priority**: Responders need to preserve evidence quickly while maintaining separation from node administration.

**Independent Test**: As a responder, capture a container, verify the retention hold prevents deletion before its expiry, then verify deletion and archive cleanup are allowed after expiry.

**Acceptance Scenarios**:

1. **Given** a responder authorized across namespaces, **When** they request a forensic capture, **Then** the checkpoint is created in the workload's namespace and receives the requested retention date or the default of 90 days after capture.
2. **Given** a forensic checkpoint whose retention date has not passed, **When** deletion is requested, **Then** it and its archive remain preserved.
3. **Given** a forensic checkpoint whose retention date has passed, **When** it is deleted, **Then** its archive is removed from its store.
4. **Given** a forensic checkpoint, **When** an authorized responder changes its retention date, **Then** the updated date controls when the checkpoint becomes eligible for deletion.

---

### User Story 5 - Import and reuse an existing checkpoint (Priority: P3)

A team registers an existing compatible checkpoint archive, including one produced outside the cluster, and restores it into a workload.

**Why this priority**: Import supports CI-built warm states and movement between clusters without requiring the source archive to have been created through this API.

**Independent Test**: Register an existing supported archive from a configured store, verify the checkpoint becomes completed with archive details, and restore a Pod from it.

**Acceptance Scenarios**:

1. **Given** a compatible archive in a configured store, **When** a team imports it, **Then** the checkpoint becomes completed and reports the archive's digest, size, and summary.
2. **Given** an invalid or unsupported archive reference, **When** a team imports it, **Then** the checkpoint reports a specific failure and cannot be used for restore.

---

### User Story 6 - Protect workloads that opt out (Priority: P1)

A workload owner marks a workload as never checkpointable, and all checkpoint requests are rejected, including requests for migration.

**Why this priority**: Some workloads, including key-management and HSM proxy services, must never have their process state captured.

**Independent Test**: Mark a Pod as opted out and attempt ordinary, forensic, and migration captures; verify each fails with `PolicyNever` and produces no archive.

**Acceptance Scenarios**:

1. **Given** a Pod marked `checkpoint.k8s.io/policy: Never`, **When** any capture is requested for one of its containers, **Then** it fails with `PolicyNever` and no archive is written.
2. **Given** a Pod without the opt-out policy, **When** a migration capture completes, **Then** the source container stops only after the archive has been uploaded.

## Edge Cases

- A second request for a container already being captured waits pending and does not start a concurrent capture.
- An imported checkpoint may have been created in another cluster; a store reference must identify where its archive can be read.
- If a store becomes unavailable after a successful probe, capture, import, restore, and download report actionable failures rather than claiming success.
- An archive larger than the configured maximum (64 GiB by default) fails with a clear size-limit error and is not reported as completed.
- Deleting a checkpoint removes its archive, except while a forensic retention hold is active.
- Checkpoints include container process state and root filesystem changes; Pod volumes are supplied or recreated according to the destination Pod and are not checkpointed.
- If no default store is configured and no namespace store is selected, capture fails with a clear store configuration error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A namespace user with permission to create checkpoints MUST be able to request capture of a named regular, init, or ephemeral container in a running Pod in that namespace without node access or the `nodes/checkpoint` permission.
- **FR-002**: A checkpoint MUST report its phase, source node, capture time, archive reference, digest, size, summary, and actionable failure conditions as those values become available.
- **FR-003**: A normal capture MUST leave the source container running. A migration capture MUST stop the source container only after its archive is safely stored.
- **FR-004**: At most one capture for a given container may be active at once; later requests remain pending until the active capture finishes.
- **FR-005**: A workload marked `checkpoint.k8s.io/policy: Never` MUST reject every capture purpose, including migration, with `PolicyNever`, and MUST NOT produce an archive.
- **FR-006**: A user MUST be able to select an existing namespace checkpoint store or use the cluster default store. Namespace stores MUST use credentials held in the store's namespace; the default store MUST use operator-managed credentials.
- **FR-007**: The system MUST report store readiness and refresh the result at least once per minute. A failure MUST identify the failed address, response status, and up to 1 KiB of response detail so users can diagnose connectivity and authentication problems.
- **FR-008**: A user MUST be able to register an existing supported archive from a configured store without capturing a running Pod. A successful import MUST report archive identity, digest, size, and summary.
- **FR-009**: A container MUST be able to reference a completed checkpoint when created directly or through a workload template. The checkpoint MAY be in a different namespace from the destination Pod.
- **FR-010**: A Pod referencing a checkpoint that is not completed MUST wait with `CheckpointNotReady`; a failed restore MUST report `RestoreFailed` and MUST NOT fall back to a cold start.
- **FR-011**: A successful restore MUST resume the captured process and runtime settings needed for that process to continue. Destination environment variables, volumes, and service account credentials MUST come from the destination Pod specification.
- **FR-012**: When the destination's declared security settings differ from the saved settings, restore MUST report `RestoreSettingsDiffer` and continue when the runtime can resume the captured process.
- **FR-013**: Users with view access MUST be able to view checkpoints and download their archives. Download MUST verify the archive against the checkpoint's reported digest.
- **FR-014**: A user authorized to respond to security incidents MUST be able to create forensic checkpoints in any namespace without node access. A forensic checkpoint MUST be retained until its configured date, defaulting to 90 days after capture, and MUST prevent deletion during that period.
- **FR-015**: Non-forensic checkpoints MUST expire after their configured lifetime, defaulting to 7 days after completion. Users MUST be able to change checkpoint lifetime and forensic retention date after creation; other checkpoint details MUST remain unchanged.
- **FR-016**: Deleting an unheld checkpoint MUST delete its archive from the selected store. Expired forensic checkpoints MUST be deletable with the same archive cleanup.
- **FR-017**: The system MUST provide actionable failure status for invalid Pod or container references, unsupported or unavailable archives, unavailable stores, and restore incompatibilities.
- **FR-018**: The checkpoint API MUST be usable only when enabled by the cluster operator.
- **FR-019**: Users MUST be able to request ordinary, migration, and forensic captures and download completed archives through the Kubernetes command-line experience; downloads MUST verify the reported digest. A Job that opts into checkpointing on preemption MUST be able to use a migration checkpoint for its replacement Pod.
- **FR-020**: Viewers MUST be able to list, inspect, and download checkpoints and inspect namespace stores but not change them. Editors MUST be able to manage checkpoints, admins MUST be able to manage namespace stores, and only cluster operators MUST be able to manage cluster stores. An operator-designated security responder MUST be able to create and manage forensic checkpoints across namespaces and inspect the Pods being investigated.
- **FR-021**: A cluster MUST have at most one default cluster store at a time. Namespace stores MUST reference credentials from their own namespace.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint**: A namespaced record of a captured or imported container state, its purpose, selected store, lifecycle, archive information, and retention settings.
- **CheckpointStore**: A namespaced registry destination and credential reference managed by a team.
- **ClusterCheckpointStore**: An operator-managed registry destination used as the cluster-wide default.
- **Checkpoint archive**: The stored container process and root filesystem state, identified by a content digest and associated with its source image and runtime summary.
- **Restore reference**: A Pod container's reference to a completed checkpoint, optionally in another namespace.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An authorized namespace developer can capture and download a container checkpoint without SSH, a privileged node workload, or node checkpoint privileges in every successful end-to-end trial.
- **SC-002**: For the warm match-server workload described in the PRD, at least 95% of successful restores reach application readiness within 14 seconds of Pod start.
- **SC-003**: A store readiness result reflects a newly created or changed store within 60 seconds, and registry failures include enough response detail for a team to identify authentication or connectivity misconfiguration without a support ticket in at least 80% of usability trials.
- **SC-004**: 100% of capture attempts against opted-out workloads, including migration attempts, are rejected before an archive is produced.
- **SC-005**: 100% of forensic checkpoints remain undeletable before their retention date and become eligible for deletion after it passes.
- **SC-006**: At least 50% of registry authentication and connectivity issues are resolved by teams using store status diagnostics without opening a platform support ticket.

## Assumptions

- The alpha release requires an operator to enable the checkpoint API; it is off by default.
- The workload opt-out is a hard policy for every capture purpose. This follows the PRD's security goal and Meridian's explicit requirement that protected workloads never be captured, and resolves the conflicting migration exception in FR-5.
- The Job controller's migration checkpoint behavior is opt-in per Job to avoid unexpected workload interruption. A migration capture stops the source only after upload.
- Alpha downloads are single-stream and non-resumable; integrity is established by digest verification. Users with very large archive workflows may use an external registry client.
- Checkpoint archives are limited to 64 GiB by default; operators may configure a different maximum.
- Checkpoint support covers only process state and root filesystem changes. Persistent and ephemeral volume contents are not included.
- Archives from supported container runtimes can be imported across clusters when the destination runtime can restore them; compatibility is reported as a user-visible restore result.
- `ContainerCheckpoint` is the API resource name for this release, matching the PRD's chosen name. The API creates a new Pod on restore and does not provide live migration.
- Archive encryption at rest is provided by the selected registry, and cross-cluster workflows use explicit import rather than shared cluster stores.
- The target warm-start outcome is the partner's stated 14-second restore time; the usability target for store diagnostics is an informed target based on the PRD's registry support-ticket goal.

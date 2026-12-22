# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: Detached worktree checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Approved Container Checkpoint & Restore API PRD targeting Kubernetes v1.39 Alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container (Priority: P1)

A namespace developer captures a running container in the default store and retrieves the archive without node access.

**Why this priority** — Teams can preserve diagnostic state through Kubernetes without waiting for an operator.

**Independent Test** — Capture a running fixture, download the archive, and verify its digest while the source continues serving requests.

**Acceptance Scenarios**

1. **Given** an authorized developer and a running container, **When** the developer requests a diagnostic capture, **Then** the checkpoint reaches Completed with an archive digest and the source keeps running.
2. **Given** a workload marked Never, **When** a developer, responder, or controller requests any capture purpose, **Then** the attempt fails with PolicyNever before creating an archive.
3. **Given** a completed checkpoint, **When** an authorized downloader saves it, **Then** the command verifies the digest and reports failure if the bytes differ.

### User Story 2 - Promote a warmed workload (Priority: P1)

A release team uses one staging checkpoint to start production replicas on compatible nodes.

**Why this priority** — Replicas can resume warmed application state and become ready sooner.

**Independent Test** — Use a completed staging fixture with known in-memory state and authorize a production workload template to restore it.

**Acceptance Scenarios**

1. **Given** an authorized production template and a compatible checkpoint, **When** the workload controller creates replacement Pods, **Then** each replica resumes the captured state using its destination workload's resources.
2. **Given** a pending checkpoint, **When** the Pod attempts to start, **Then** it waits with CheckpointNotReady. An incompatible completed checkpoint produces RestoreFailed without a cold start.
3. **Given** a source namespace that has granted no restore access to the destination, **When** a destination user submits a referencing workload, **Then** its containers cannot resume the checkpoint.

### User Story 3 - Preserve forensic evidence (Priority: P1)

A security responder captures a suspect container in its namespace and preserves a verified archive for investigation.

**Why this priority** — An incident responder can collect evidence without standing node access and retain it for the approved period.

**Independent Test** — Use a responder account to request 400 days of retention and verify download, digest stability, and enforcement of the hold.

**Acceptance Scenarios**

1. **Given** a responder and an eligible container, **When** they request a forensic capture, **Then** the archive is retrievable through the responder's archive permission and remains unchanged for the hold.
2. **Given** an active hold, **When** a namespace editor tries to delete the checkpoint or shorten the deadline, **Then** the archive remains available through the original deadline. An authorized responder can extend it.

### User Story 4 - Configure a team registry (Priority: P2)

A namespace administrator configures a team store and uses its readiness report to repair authentication or connectivity problems.

**Why this priority** — Teams can manage storage and diagnose common registry issues without operator intervention.

**Independent Test** — Configure a registry with invalid credentials, check its reported failure, correct them, and verify a subsequent successful capture.

**Acceptance Scenarios**

1. **Given** a store with invalid credentials, **When** the readiness check runs, **Then** a store reader sees AuthFailed with actionable, sanitized diagnostics.
2. **Given** corrected credentials and write access, **When** the next check completes, **Then** the store reports Ready and a capture can use it.

### User Story 5 - Resume preempted training (Priority: P2)

An opted-in Job uses a migration checkpoint to resume progress on a replacement node.

**Why this priority** — Teams can preserve compute already spent when capacity is reclaimed.

**Independent Test** — Trigger a termination notice for an opted-in Job with a compatible spare node and sufficient time to upload.

**Acceptance Scenarios**

1. **Given** sufficient notice, **When** preemption triggers capture and upload succeeds, **Then** the source container stops and the replacement resumes its saved progress on the spare node.
2. **Given** upload failure, **When** the migration attempt ends, **Then** it reports failure and does not stop the source on account of the checkpoint request.

### User Story 6 - Register an externally captured archive (Priority: P2)

A team registers a compatible archive produced in CI or another cluster and restores its workload from it.

**Why this priority** — Teams can promote prepared workloads across environments through registries they already manage.

**Independent Test** — Register a compatible external fixture by digest in a configured store and restore a new Pod from the resulting checkpoint.

**Acceptance Scenarios**

1. **Given** a readable, valid archive, **When** a developer imports it, **Then** the checkpoint becomes Completed with archive metadata and no source container is captured.
2. **Given** missing, malformed, or unsupported content, **When** a team imports it, **Then** registration fails with an actionable reason.

### Edge Cases

- A missing source Pod, replaced source Pod, missing or inactive container, unsupported runtime, or archive over the configured size limit fails with an actionable reason. Bind capture to the resolved Pod identity so reuse of a name cannot select another workload.
- A second request for the same container waits while capture or upload is in progress. Failures release the slot and clean up incomplete artifacts.
- A denied cross-namespace reference, missing dependency, corrupt archive, or incompatible security setting cannot start the restored container. A cached archive is subject to the same authorization and integrity requirements.
- Namespace deletion, a normal TTL expiry, or store deletion cannot bypass an active forensic hold. An unavailable registry leaves archive cleanup pending with an observable reason and retry.
- A digest referenced by multiple checkpoint records is retained while any live record or hold requires it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A namespace user with create permission MUST be able to request a checkpoint with exactly one source, a named container of a Running Pod in the same namespace or an existing artifact to import. Pod capture supports regular, init, and ephemeral containers that are running.
- **FR-002** — Checkpoints MUST expose Pending, Capturing, Uploading, Completed, or Failed as applicable, assigned node and capture time for captures, and an archive reference, digest, byte size, and available image, runtime, and process summary on completion. Failures MUST expose a reason without sensitive archive data.
- **FR-003** — Diagnostic and Forensic captures MUST leave the source running. Migration MUST stop the source only after successful durable upload. An opted-in Job preemption flow and the explicit CLI migration option MUST support migration capture.
- **FR-004** — The Never policy MUST block every capture purpose, including migration, responder and controller requests, before writing checkpoint data. The policy MUST also be honored by the existing direct capture path while preserving its existing authorization.
- **FR-005** — The system MUST permit at most one in-flight capture per container and queue concurrent requests in Pending. Successful capture MUST publish the runtime archive unchanged as a digest-addressed OCI artifact and remove its temporary local copy.
- **FR-006** — Authorized developers MUST be able to register archives from compatible CRI checkpoint producers, including other clusters and CI, through a store they may use. Import MUST validate the artifact and populate the archive and summary metadata without capturing a Pod. Compatibility includes archives produced by supporting containerd 2.0+ and CRI-O 1.25+ installations.
- **FR-007** — Namespace admins MUST be able to configure a namespace store with an HTTPS registry endpoint, repository, namespace-local registry credential reference and optional custom trust roots. Cluster operators MUST be able to configure at most one active default store. Captures use their namespace store or the default, whose archive locations are scoped by namespace and checkpoint name.
- **FR-008** — Store readiness MUST report on initial setup and every 60 seconds by default, including whether registry authentication and repository push access work. Each check has a 10-second default deadline. Checks MUST protect credentials and respect operator-approved destinations and network boundaries throughout authentication and redirects.
- **FR-009** — Store readiness failures MUST identify the failing stage, a sanitized destination, and HTTP status when available. A bounded diagnostic of up to 1 KiB MAY include explicitly safe response detail. Credentials, tokens, and untrusted raw response content MUST be excluded from visible status, Events, and logs.
- **FR-010** — Pods and controller templates MUST support an optional per-container restore reference while still requiring a compatible base image. The checkpoint namespace defaults to the Pod namespace. A completed checkpoint MAY serve multiple replicas on compatible nodes.
- **FR-011** — Restore MUST require authorization independently of archive download. Cross-namespace use requires explicit source-namespace approval scoped to the checkpoint and destination workload identity. Controller-created Pods MUST honor that approval without inheriting broader access from the controller. Restore MUST verify the expected digest before use.
- **FR-012** — Restore MUST resume the compatible process tree, memory, open files, and captured root filesystem changes while enforcing destination admission and runtime security constraints. Archived identity, capabilities, security profiles, and mount expectations MUST be compatible with the destination's effective policy and configuration. Conflicts MUST produce RestoreSettingsDiffer and fail closed with RestoreFailed.
- **FR-013** — Destination volumes, configured environment, and ServiceAccount credentials MUST be sourced from the restoring Pod. An application may already have copied values or credentials into its captured memory. When source-bound state cannot safely be resumed, restore MUST fail. Pending archives MUST yield CheckpointNotReady while the container waits. Restore failures MUST be visible and MUST never silently start the image entrypoint.
- **FR-014** — Authorized responders MUST be able to request forensic capture and set its retained-through deadline. Default retention is 90 days from capture. Ordinary workload access MUST NOT allow users to change evidence or release a hold. Authorized responders MAY extend a hold. Expiry makes the record eligible for ordinary deletion.
- **FR-015** — Non-forensic checkpoints MUST expire after a configurable TTL, default seven days from completion. Source, purpose, and store selection MUST be immutable. Authorized users MAY update the ordinary TTL or extend a forensic deadline within their role.
- **FR-016** — Deleting a checkpoint MUST reclaim its unreferenced, feature-managed archive, with visible progress and retries on registry failure. Externally owned imported artifacts remain under their owner's lifecycle. Retained or shared archives MUST remain available for their required lifetime.
- **FR-017** — Authorized users MUST be able to stream archives through Kubernetes and save them with a digest-verifying download command. Archive retrieval MUST require the dedicated archive permission. A failed verification MUST be reported and the output MUST NOT be presented as a verified archive.
- **FR-018** — View MUST grant read access to checkpoint and store metadata only. Edit MUST grant checkpoint management and store metadata access. Admin MUST additionally grant namespace store management. Archive access MUST be explicitly granted and forensic capture and hold management MUST require responder authority. The checkpoint-responder role MUST allow cross-namespace Pod lookup, checkpoint create/read/update and archive retrieval without node access. Only operators manage cluster stores.
- **FR-019** — Namespace store credentials MUST be scoped to the referenced store and its authorized operations. Default store credentials MUST be operator-controlled, with node registry credentials for capture and restore and a separate operator-provided pull credential for archive downloads. Nodes MUST have checkpoint access only for assigned captures or authorized restores for Pods bound to them.
- **FR-020** — Alpha MUST ship off by default for v1.39 under ContainerCheckpointAPI, requiring ContainerCheckpoint for operation. Operators MUST be able to configure probe cadence, default TTL, forensic retention, maximum archive size (64 GiB by default), and node restore enablement (enabled by default with the gate) and local checkpoint directory.
- **FR-021** — The user-facing command MUST support ordinary capture, forensic capture with a retention override, explicit migration, and verified download. Operators MUST be able to observe capture, restore and probe outcomes, capture and restore latency, and archive sizes. Events MUST report capture, upload, import, capture failure, archive deletion, restore, restore failure, and settings conflicts. Standard audit policy MUST apply to resource mutations and archive access.
- **FR-022** — The Alpha contract MUST expose ContainerCheckpoint, CheckpointStore and ClusterCheckpointStore in checkpoint.k8s.io/v1alpha1, a per-container restoreFrom checkpoint reference, and a separately authorized archive download operation.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint** — Namespaced capture or import record. Tracks source, purpose, store, state, archive identity and summary, and lifecycle dates.
- **CheckpointStore** — Namespace-owned registry destination with credential and trust configuration and a readiness result.
- **ClusterCheckpointStore** — Operator-owned store configuration eligible to serve as the cluster default.
- **Checkpoint archive** — Sensitive, immutable-by-digest capture of process state, runtime settings, root filesystem changes, and container logs.
- **Restore reference** — A container's link to a checkpoint, including an optional source namespace.
- **Forensic hold** — A deadline during which a forensic record and its archive remain protected from deletion through Kubernetes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In a reference cluster, all six user journeys can be completed using their assigned roles with zero SSH sessions, privileged helper workloads, or grants of node checkpoint permission.
- **SC-002** — In the warmed match-server reference workload, 40 replicas can resume from one checkpoint, with median time to ready under 30 seconds and preserved fixture state in all replicas.
- **SC-003** — In a preemption drill where the archive can be uploaded within the two-minute notice, the replacement resumes the fixture's saved progress on a different compatible node.
- **SC-004** — In a simulated 400-day forensic hold, the original digest remains verifiable throughout the hold and deletion becomes eligible only after the deadline. Every attempted capture of an opted-out workload produces zero archive bytes.
- **SC-005** — At the default check cadence, corrected registry authentication is reflected within 70 seconds in a healthy reference cluster. At least four of five representative namespace admins can use the reported reason to repair a seeded registry issue without operator help.
- **SC-006** — All acceptance cases for unauthorized restore and download, integrity mismatch, and destination-policy conflict are denied across both fresh and previously retrieved archives.

## Assumptions

- Keep the ContainerCheckpoint name. Alpha downloads restart from the beginning after interruption. Automatic Job preemption capture is opt-in independently of podFailurePolicy. An explicit established-TCP repair control is deferred.
- The absolute opt-out in G5 takes precedence over FR-5's migration exception. Direct node capture keeps its existing permission boundary and also honors the opt-out when the new feature is enabled.
- Cross-namespace promotion requires scoped delegation and dedicated permission to download. This revises the PRD's permissive restore and default viewer download rules because archives can carry credentials and workload data. Edit and admin can request ordinary captures and manage their lifecycle. Forensic authority and raw archive access are separately delegated.
- Faithful restore applies within compatible runtime, node, base image, and destination security constraints. Destination policy wins on mismatch. Captured memory can contain source secrets and application state, so cross-environment use requires an authorized checkpoint suitable for the destination. Environment values already embedded in process state are not rewritten.
- Store health reports use sanitized diagnostic details in place of the PRD's raw response excerpts. Operator-approved destination boundaries apply to registry access, including authentication and redirects, across all feature operations.
- Forensic deadlines can only be extended during a hold. The retention guarantee assumes operator-controlled storage prevents out-of-band mutation or deletion during the hold. Imported archives are externally owned by default, and deletion respects shared references.
- The destination runtime must support restoration of the archive and any required devices or runtime extensions. Volume contents, zero-downtime migration, cross-cluster store federation, registry encryption, and additional GPU device-memory support are outside Alpha scope.
- The 30-second warm-start benchmark and four-of-five troubleshooting target are proposed acceptance thresholds based on the PRD's partner observations. Timing depends on fixture size, network throughput, and node compatibility.

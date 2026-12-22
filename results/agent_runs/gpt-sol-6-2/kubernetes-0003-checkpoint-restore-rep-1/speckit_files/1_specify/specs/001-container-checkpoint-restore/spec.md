# Feature Specification: Container Checkpoint & Restore API

**Feature Branch** — Detached checkout  
**Created** — 2026-12-09  
**Status** — Draft, targeting Kubernetes v1.39 Alpha  
**Input** — Container Checkpoint & Restore API PRD

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and download a running container (Priority: P1)

A namespace developer captures a running container and downloads its archive using namespace permissions.

**Why this priority** — Removes the node-access dependency for diagnostics.  
**Independent Test** — Capture a running test container to the default store and download the resulting artifact using a namespace developer account.

1. **Given** a running container and a ready default store, **when** the developer requests a diagnostic capture, **then** the checkpoint completes, the source keeps running, and the downloaded archive matches the recorded digest.
2. **Given** an active capture, **when** another capture is requested for the same container, **then** it remains Pending until the first capture finishes.

### User Story 2 - Promote a warmed workload (Priority: P1)

A release owner references a staging checkpoint from a production Deployment template so each new replica resumes the warmed process.

**Why this priority** — Preserves minutes of startup work per replica.  
**Independent Test** — Restore a prepared checkpoint into a workload in another namespace and on another compatible node.

1. **Given** a completed checkpoint and an authorized destination, **when** the workload creates replicas, **then** each replica resumes the captured process state with destination Pod resources.
2. **Given** an incomplete checkpoint or incompatible runtime, **when** a Pod attempts restore, **then** it reports the applicable failure reason and never starts cold.
3. **Given** a destination without source approval or an archive that violates destination security policy, **when** a restore is attempted, **then** the archive remains unavailable to the workload and the container does not start.

### User Story 3 - Configure a team registry (Priority: P2)

A namespace admin configures a team-owned store and diagnoses connectivity or authentication failures from its status.

**Why this priority** — Lets teams manage storage costs and fix registry errors themselves.  
**Independent Test** — Configure a store with invalid credentials, then rotate them.

1. **Given** a registry that rejects credentials, **when** the store is probed, **then** its Ready condition reports an actionable authentication failure with safe diagnostic details.
2. **Given** valid replacement credentials and repository access, **when** the next probe runs, **then** the store becomes Ready and accepts a capture.

### User Story 4 - Preserve forensic evidence (Priority: P2)

A responder preserves a container archive for a defined period without node access.

**Why this priority** — Reduces delays in collecting evidence and protects it during investigation.  
**Independent Test** — Capture an eligible workload as a responder, then attempt early deletion and download the archive.

1. **Given** a forensic capture with a 400-day hold, **when** a user attempts to shorten the hold or delete the object early, **then** the checkpoint and its archive remain available with the original digest.
2. **Given** a workload marked Never, **when** a responder, developer or controller requests any capture purpose, **then** the request fails with PolicyNever and produces no archive.

### User Story 5 - Restore an externally produced checkpoint (Priority: P2)

A team registers a warm checkpoint prepared by CI or another cluster and uses it in a new workload.

**Why this priority** — Lets teams prepare reusable warm state outside the destination cluster.  
**Independent Test** — Import a compatible fixture from a team store and restore it without a source Pod.

1. **Given** a valid external artifact, **when** a developer imports it, **then** the checkpoint completes with verified digest and available summary metadata, without capturing a container.
2. **Given** a corrupt or unauthorized artifact, **when** import is attempted, **then** the checkpoint fails with an actionable reason and cannot be restored.

### User Story 6 - Resume a preempted Job (Priority: P3)

An opted-in Job preserves progress when a node provides enough notice to capture and publish its trainer state.

**Why this priority** — Reduces repeated computation after a spot reclaim.  
**Independent Test** — Trigger a supported preemption notice for an opted-in Job and observe its replacement on another compatible node.

1. **Given** sufficient notice and a ready store, **when** the migration upload succeeds, **then** the source container stops and a new Pod restores its checkpoint.
2. **Given** an upload failure or a notice that expires before completion, **when** preemption proceeds, **then** an incomplete checkpoint is never selected for restore and the Job follows its normal failure handling.

### Edge Cases

- A missing, replaced or non-Running source Pod, a missing container, or a container that has already exited yields an actionable failure. Capture stays bound to the originally resolved Pod and container instance.
- Missing default store, missing Secret, failed TLS validation, insufficient repository permission and archives larger than the configured maximum are reported without exposing credentials.
- A missing or incomplete checkpoint leaves the destination container waiting with CheckpointNotReady. A failed integrity or runtime check yields RestoreFailed.
- Shared digests remain available while another checkpoint still references them. A failed archive deletion is visible and retried.
- A deleted or revoked source grant prevents new restores, including when the archive is cached on the node.
- A registry outage during a download fails the transfer. The download command returns an error and does not report success for partial or digest-mismatched output.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — The opt-in `ContainerCheckpointAPI` Alpha feature MUST default to off and depend on `ContainerCheckpoint`. It MUST expose `checkpoint.k8s.io/v1alpha1` resources `ContainerCheckpoint`, `CheckpointStore` and `ClusterCheckpointStore`, and the optional `restoreFrom.checkpoint` field on containers and workload templates.
- **FR-002** — Each checkpoint MUST select exactly one source, a named container in a Running Pod in the same namespace or an external archive import. Pod captures MUST accept running regular, init and ephemeral containers. Source and store selection and purpose MUST be immutable after creation.
- **FR-003** — A capture MUST be assigned to the source node and report Pending, Capturing, Uploading, Completed or Failed as applicable. The system MUST serialize active captures of the same container through upload and remove temporary local archives after processing.
- **FR-004** — The system MUST enforce `checkpoint.k8s.io/policy: Never` before capture, for Diagnostic, Migration and Forensic requests from any actor. A blocked request MUST produce no archive.
- **FR-005** — Diagnostic and Forensic captures MUST leave the source running. Migration MUST stop it only after successful archive publication. Developers MUST be able to request migration explicitly, and participating Jobs MUST use completed migration checkpoints for replacement Pods when eligible.
- **FR-006** — The store MUST preserve runtime checkpoint output unchanged as a single OCI artifact of media type `application/vnd.k8s.checkpoint.v1.tar`. The archive contains process state, root filesystem changes, captured runtime configuration and container logs. Completed checkpoints MUST record the archive reference, digest and size, and report source image, runtime and process count when available. Captures MUST also report source node and capture time.
- **FR-007** — A developer MUST be able to import a compatible external checkpoint by immutable reference, using an authorized store. The system MUST validate the artifact and report its archive metadata and available summary before marking it Completed. The system MUST support compatible artifacts produced outside the cluster, including supported containerd and CRI-O versions described in the PRD.
- **FR-008** — Namespace admins MUST be able to configure an HTTPS registry endpoint, repository, same-namespace registry Secret and optional CA bundle. Captures and imports MUST use an eligible same-namespace store or the operator's default store as applicable. At most one cluster store may be default, with default archive paths scoped by namespace and checkpoint name.
- **FR-009** — Store access MUST use scoped store credentials. The operator MUST be able to supply node credentials for default-store operations and separate credentials for control-plane operations. Node identities MUST access only checkpoints assigned to them or authorized for Pods bound to them, with status writes limited to assigned captures.
- **FR-010** — A store MUST be probed at creation and at a configurable interval defaulting to 60 seconds, with a 10-second deadline. Readiness MUST cover connectivity, registry authentication and repository push permission. The Ready condition MUST include probe time and an actionable reason on failure, with a sanitized failing URL, HTTP status and up to 1 KiB of safe response text when available. Registry and authentication requests MUST prevent access to disallowed endpoints and protect credentials across redirects and authentication exchanges.
- **FR-011** — A new Pod MUST be able to restore a completed checkpoint on a compatible node using the required base image and the recorded archive digest. Same-namespace references default to the Pod namespace. Cross-namespace promotion MUST require explicit authorization from the source namespace for the destination. Authorization MUST work for controller-created replicas.
- **FR-012** — Restore MUST preserve compatible process state, including memory, process identity and supported open files, and validate the effective restored settings against destination workload security policy before starting. A permitted difference from the submitted security context MUST emit RestoreSettingsDiffer. Destination volumes, environment configuration and ServiceAccount credentials MUST come from the destination Pod. Capture-time environment values already present in process memory remain part of that memory.
- **FR-013** — Checkpoints MUST be verified by digest before restore, including reuse of cached artifacts. Missing or incomplete checkpoints MUST surface CheckpointNotReady. Unsuccessful restores MUST surface RestoreFailed with an actionable reason and MUST avoid cold fallback.
- **FR-014** — Forensic checkpoints MUST have an enforceable hold through retainUntil, defaulting to capture time plus 90 days. Authorized responders MAY extend the hold. Early deletion, archive cleanup and hold shortening MUST be prevented. After expiry, the checkpoint becomes eligible for normal deletion.
- **FR-015** — Non-forensic checkpoints MUST support an editable TTL after completion, defaulting to seven days. Deletion MUST remove the artifact when it is safe to do so, preserving artifacts shared with other checkpoints and respecting ownership of external imports. Cleanup failures MUST be reported and retried.
- **FR-016** — Authorized users MUST be able to stream a completed archive through the Kubernetes API. `kubectl checkpoint` MUST support normal capture, `--migrate`, `--forensic --retain` and `download <name> -o file.tar`. The download command MUST verify the digest.
- **FR-017** — The namespace view role MUST have get, list and watch on checkpoints and stores. Edit MUST manage ordinary checkpoints, and admin MUST additionally manage namespace stores. Archive reads MUST require explicit archive permission. The `checkpoint-responder` role MUST allow forensic capture, read, hold extension and archive download across namespaces, with Pod read access. Cluster store writes MUST be restricted to operators. No persona MUST require standing node access to use these workflows.
- **FR-018** — Operators MUST be able to configure probe interval, default TTL, default forensic retention, archive size limit (64 GiB by default), local checkpoint directory and whether restore is enabled (defaults to enabled with the feature). Existing kubelet endpoint authorization MUST be preserved.
- **FR-019** — Operators MUST be able to observe capture counts by purpose and outcome, capture duration, archive sizes, restore counts and durations, and probe outcomes. Checkpoints MUST report capture, upload, import, failure and archive deletion events. Pods MUST report restore success, failure and settings differences. Create, update and delete operations on the new resources and archive reads MUST be subject to normal audit policy.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint** — Namespaced record of a capture or import with a source, purpose, retention policy, progress and archive identity.
- **CheckpointStore** — Namespace-owned repository configuration, credential reference and readiness record.
- **ClusterCheckpointStore** — Operator-owned store configuration eligible to serve as the cluster default.
- **Checkpoint archive** — Digest-addressed container state containing sensitive process and filesystem data.
- **Restore reference** — A container's reference to a checkpoint, including source namespace when different from its own.
- **Forensic hold** — A retention deadline that protects the checkpoint and archive from Kubernetes-managed deletion.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In every acceptance run, a namespace developer captures and downloads a running container using namespace credentials alone, and the source remains running with an intact archive.
- **SC-002** — One approved warm checkpoint starts 40 replicas across compatible nodes in another namespace. For the representative warmed match-server workload, median time to readiness is at most 30 seconds under matched test conditions.
- **SC-003** — A store with invalid credentials displays an actionable failure within 70 seconds of creation under normal controller availability and becomes ready within 70 seconds of valid credentials being supplied.
- **SC-004** — All capture attempts against opted-out workloads are blocked across all three purposes. Every tested pre-expiry deletion or hold-shortening attempt leaves the forensic archive intact with its original digest.
- **SC-005** — At least four of five representative namespace admins diagnose and correct seeded registry authentication or connectivity failures without operator assistance.
- **SC-006** — In controlled preemption trials with sufficient notice, the replacement Job resumes from the last captured application progress. Every failed or incomplete archive trial produces zero restores from that archive.

## Assumptions

- Keep the name `ContainerCheckpoint`. Alpha downloads start from byte zero on retry. Job preemption capture is explicitly opt-in per Job. Established TCP repair is outside Alpha.
- The Never policy takes precedence over the Migration exception in the PRD. It applies to the legacy capture path as well when the Alpha gate is enabled, preserving that path's authorization.
- Pod creation alone does not grant cross-namespace access to process memory. Source-approved sharing and destination security enforcement take precedence over unconditional restore and archive settings override. View retains metadata access, while archive access is explicitly granted.
- Treat endpoint, redirect, token service and response data as untrusted. Status retains only safely disclosable diagnostics. Default-store probes and imports use operator-managed credentials appropriate to their operations.
- Captured artifacts are feature-managed. Imported archives remain externally owned unless ownership is explicitly transferred. Holds cover Kubernetes-managed operations and rely on registry protection against out-of-band modification or deletion.
- Compatible runtimes, base images, node hardware and required runtime plugins are prerequisites. Incompatible identity, mount or security settings fail restore. A destination can supply new environment configuration, but arbitrary changes to an already running process's captured environment are outside the fidelity guarantee.
- Scope excludes zero-downtime live migration, volume-content capture, cross-cluster store federation, archive encryption by Kubernetes and GPU device-memory support beyond existing runtime capabilities.
- The 30-second readiness threshold, registry recovery window and self-service trial target are Alpha acceptance assumptions for the stated test conditions.

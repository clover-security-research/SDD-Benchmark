# Feature Specification: Container Checkpoint and Restore

**Feature Branch**: Detached checkout at `d576041686e`
**Created**: 2026-12-24
**Status**: Draft for v1.39 Alpha
**Input**: Approved Container Checkpoint & Restore API PRD

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container (Priority: P1)

A developer saves a running process for diagnosis without asking an operator to retrieve files.

**Why this priority**: Every local recovery workflow depends on reliable capture and workload consent.

**Independent Test**: Capture a counter with an open file using only namespace edit access and compare the downloaded archive digest with the published digest.

**Acceptance Scenarios**:

1. **Given** a running container and default store, **When** a developer requests a diagnostic capture, **Then** the counter continues and a verified archive becomes available.
2. **Given** a Pod marked Never, **When** a developer, responder or controller requests any capture purpose, **Then** the result is PolicyNever and no archive data is written.
3. **Given** a capture in progress, **When** another targets the same container, **Then** it stays Pending until the first finishes.

### User Story 2 - Promote a warm server (Priority: P1)

A release manager uses one staging checkpoint to start 40 production replicas.

**Why this priority**: Reusing warm state removes minutes of startup work per release.

**Independent Test**: Restore a completed staging fixture on another compatible node and inspect process state and destination resources.

**Acceptance Scenarios**:

1. **Given** a completed checkpoint, **When** the production Deployment rolls out, **Then** every replica resumes the saved counter and file offset with production volumes and credentials supplied by its Pod.
2. **Given** an uploading checkpoint, **When** a replica starts, **Then** it waits with CheckpointNotReady and resumes after completion.
3. **Given** an incompatible runtime, **When** restore fails, **Then** the Pod reports RestoreFailed without starting the image entrypoint.

### User Story 3 - Preserve forensic evidence (Priority: P1)

A responder preserves a payments process for 400 days and downloads it for investigation.

**Why this priority**: Early deletion or alteration invalidates evidence.

**Independent Test**: Use a controlled clock and compare downloads before and after attempted deletion and hold changes.

**Acceptance Scenarios**:

1. **Given** a held capture, **When** a namespace admin requests deletion or attempts to shorten the hold, **Then** evidence remains unchanged and downloadable until expiry.
2. **Given** an extended hold, **When** the original deadline passes, **Then** protection continues until the revised deadline, after which pending deletion completes.

### User Story 4 - Configure team storage (Priority: P2)

A namespace admin diagnoses registry access without opening a support ticket.

**Why this priority**: Teams need control over storage cost and access.

**Independent Test**: Configure invalid credentials, correct them and observe readiness without recreating the store.

**Acceptance Scenarios**:

1. **Given** rejected credentials, **When** the store is checked, **Then** the admin sees AuthFailed, the failed destination, status and diagnostic excerpt.
2. **Given** corrected credentials, **When** the next check confirms push access, **Then** Ready becomes true and captures use the selected repository.

### User Story 5 - Resume a preempted Job (Priority: P2)

A training team opts into migration on termination notice.

**Why this priority**: Recovering progress saves hours of repeated training.

**Independent Test**: Signal preemption to an opted-in Job with a progress counter and a compatible replacement node.

**Acceptance Scenarios**:

1. **Given** sufficient notice, **When** upload succeeds, **Then** the trainer stops and its replacement resumes the saved progress on another node.
2. **Given** a failed upload, **When** migration fails, **Then** checkpointing does not stop the source or offer an incomplete archive for recovery.

### User Story 6 - Import a warmed workload (Priority: P3)

A research team registers a checkpoint produced in CI for its inference Deployment.

**Why this priority**: Import extends reuse to workloads prepared outside the cluster.

**Independent Test**: Register an external runtime archive without a source Pod and restore a known model state.

**Acceptance Scenarios**:

1. **Given** a compatible external artifact, **When** import completes, **Then** its summary and digest are visible and the model resumes without a new capture.
2. **Given** a missing or malformed manifest, **When** registration is attempted, **Then** the checkpoint reports Failed with the cause and cannot be used for restore.

### Edge Cases

- If the source disappears, restarts or is replaced while queued, fail the original request without capturing its replacement. Recheck policy before capture.
- If no default exists and no store was selected, report the missing default. Never silently substitute another store after an explicit selection.
- Reject oversized archives and digest mismatches. Discard partial local data and identify the failure. A failed download must never be reported as verified.
- A missing or failed checkpoint remains unavailable. Show the cause alongside CheckpointNotReady so the owner can correct the reference.
- If registry deletion fails, keep cleanup pending, report the cause and retry. Preserve content still referenced by another checkpoint through its last applicable hold.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and capture

- **FR-01**: Operators MUST be able to enable `ContainerCheckpointAPI` across the API server, controller manager and kubelet. Alpha defaults off and requires `ContainerCheckpoint` on participating nodes. Disabled clusters must reject new restore intent without silently cold-starting it. Existing `nodes/checkpoint` authorization and behavior remain unchanged.
- **FR-02**: The `checkpoint.k8s.io/v1alpha1` group MUST accept exactly one source per ContainerCheckpoint, either a local Pod name and container name or an import store and artifact reference. Reject ambiguous sources, unknown purposes and malformed references.
- **FR-03**: `kubectl checkpoint POD -c CONTAINER -n NAMESPACE` MUST default to Diagnostic. Capture requires a Running Pod in that namespace and a running regular, init or ephemeral container. Invalid targets must fail with a specific reason.
- **FR-04**: The system MUST serialize captures per container through upload, publish the assigned node and show Pending, Capturing, Uploading and Completed or Failed with explanatory conditions. Only the assigned node may perform that capture. Remove temporary capture files after success or failure.
- **FR-05**: All feature capture paths MUST honor `checkpoint.k8s.io/policy: Never` before writing any data, including Migration and Forensic. Report `PolicyNever` regardless of requester.
- **FR-06**: Diagnostic and Forensic MUST leave the source running. Migration via `--migrate` or an opted-in Job preemption notice MUST stop the source only after successful upload. The Job replacement must reference the completed checkpoint. Ordinary Jobs must retain existing behavior.
- **FR-07**: Each capture MUST store one unchanged OCI artifact of type `application/vnd.k8s.checkpoint.v1.tar` containing runtime process state, memory, registers, descriptors, socket state, root filesystem changes, runtime configuration and logs. Publish capture time, immutable reference, digest, byte size, image, runtime and process count on completion.
- **FR-08**: Import MUST register existing compatible runtime output regardless of producing cluster, including containerd 2.0+ and CRI-O 1.25+ artifacts. Resolve manifest metadata and summary, pin the digest and transition from Pending to Completed or Failed without running a source container.

#### Storage and diagnostics

- **FR-09**: Namespace admins MUST be able to configure a CheckpointStore with HTTPS endpoint, repository, local dockerconfigjson Secret reference and optional PEM trust bundle. Only operators may manage ClusterCheckpointStores. Reject a second default. Omitted store selection uses the default at `<endpoint>/<namespace>/<checkpoint-name>`. Explicit team stores must belong to the checkpoint namespace.
- **FR-10**: Team transfers MUST use the source store’s namespace credentials. Default node transfers use operator-provided registry credentials and default downloads use the operator’s pull Secret. Tenants must never receive these credentials through store diagnostics or transfer responses.
- **FR-11**: Stores MUST be checked on creation and every 60 seconds by default with a 10-second timeout, configured trust roots or system roots, registry discovery, redirects, bearer authentication and repository push verification. Only approved destinations may receive credentials. Report Ready, reason, last probe time and actionable message including failed URL, HTTP status when available and up to the first 1 KiB of response text with sensitive values removed. Distinguish timeout, trust, authentication and push authorization failures.
- **FR-12**: Operators MUST be able to set probe interval, default lifetime, forensic retention and archive size limit (64 GiB by default). Node restore defaults enabled with the gate via `checkpointRestore.enabled`. A disabled node must report restore unavailable. Preserve the existing local checkpoint directory default.

#### Restore

- **FR-13**: Regular Pod containers and workload templates MUST accept `restoreFrom.checkpoint.name` and optional namespace defaulting to the destination namespace. Require the base image. Support repeated use across Deployments, StatefulSets and Jobs with normal admission and scheduling.
- **FR-14**: Pod creation permission MUST suffice for same- and cross-namespace restore under the PRD access model. Validate reference syntax at admission. Until Completed, keep the container in ContainerCreating with `CheckpointNotReady`.
- **FR-15**: Restore MUST use the recorded archive reference and verified digest, allowing node-local reuse by digest. Resume the saved process tree, memory, open files and root changes on a compatible node. Never invoke the normal entrypoint on failure. Report `RestoreFailed` for integrity, runtime, plugin or compatibility failures.
- **FR-16**: Restore MUST preserve recorded user, groups, capabilities, privilege, seccomp, AppArmor and mount layout. When the submitted security context differs, emit `RestoreSettingsDiffer` and continue with recorded settings. Supply environment, volume contents and ServiceAccount token from the destination Pod. Fail incompatible mount layouts explicitly.

#### Retention, access and accountability

- **FR-17**: `kubectl checkpoint --forensic --retain 400d` MUST support a custom hold in the source namespace. Default `retainUntil` to capture time plus 90 days. Protect both the record and unchanged archive with `checkpoint.k8s.io/forensic-hold` until expiry. Reject premature release and shortening. Expiry permits ordinary deletion.
- **FR-18**: Non-forensic checkpoints MUST expire `ttlSecondsAfterCompletion` after completion, default seven days. Allow metadata updates and changes only to the applicable lifetime field within the spec. Reject purpose, source and store changes. Deletion must remove the associated archive when its last reference is released.
- **FR-19**: Authorized users MUST be able to stream a completed archive through the `archive` subresource without node access. `kubectl checkpoint download NAME -o file.tar` must verify the published digest and report incomplete or corrupt transfers.
- **FR-20**: In each bound namespace, view MUST grant get/list/watch on checkpoints and stores plus archive get. Edit adds all checkpoint verbs. Admin adds all team store verbs. Status writes are reserved for responsible controllers and assigned kubelets. Nodes may read only assigned checkpoints and those referenced by Pods bound to them.
- **FR-21**: Operators MUST be able to bind `checkpoint-responder` across namespaces for checkpoint create/get/list/watch/update, archive get and Pod get without granting deletion, store administration or node access.
- **FR-22**: Users MUST see Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted events on checkpoints and Restored, RestoreFailed and RestoreSettingsDiffer on Pods as applicable. Audit records must cover resource creation, updates, deletion and archive reads.
- **FR-23**: Operators MUST be able to observe `checkpoint_captures_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_bytes`, `checkpoint_restores_total{result}`, `checkpoint_restore_duration_seconds` and `checkpoint_store_probe_total{result}`.

### Key Entities

- **ContainerCheckpoint** represents one namespaced capture or import, its purpose, lifecycle, evidence hold or expiry, summary and archive identity.
- **CheckpointStore** identifies a team repository and its readiness. **ClusterCheckpointStore** provides an operator-managed alternative selectable as the cluster default.
- **Archive** contains sensitive executable state. Its digest identifies the bytes shared by downloads and replicas.
- **Restore reference** links a new Pod container to one checkpoint, independently of the source Pod’s lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: A namespace developer completes capture and verified download without operator help or node access in every supported target category.
- **SC-02**: In the partner match-server trial, all 40 replicas resume the warmed state across namespaces with median time to readiness at most 15 seconds against the 460-second cold baseline.
- **SC-03**: In a representative training trial with a two-minute notice, saved progress reaches durable storage before eviction and the replacement resumes at that progress.
- **SC-04**: Across all three purposes and manual and automated requests, protected workloads produce zero captures. Evidence remains byte-identical throughout a simulated 400-day hold, including deletion attempts.
- **SC-05**: A team admin identifies and corrects a rejected registry account without support, sees the initial diagnosis within one minute and sees recovery within one probe interval plus its timeout.
- **SC-06**: A team restores an externally prepared model with the expected warmed state. Every corrupt or incompatible fixture fails visibly with zero cold starts.

## Assumptions

- The absolute opt-out in G5 and Meridian’s requirement take precedence over PRD FR-5’s migration exemption. This applies to all new workflows. The independently authorized legacy endpoint remains outside this guarantee.
- Alpha keeps the name ContainerCheckpoint, makes preemption capture opt-in per Job even with podFailurePolicy, restarts interrupted downloads from byte zero and excludes established TCP repair controls.
- The approved viewer download, Pod-create-only cross-namespace restore and recorded privilege rules assume mutual trust among participating namespaces, viewers and archive producers. Memory may contain source secrets even after new credentials are supplied. Submitted Pod settings alone cannot guarantee effective isolation. These are explicit security review concerns for multi-tenant rollout.
- Store operators provide trusted registry and authentication destinations, access for probes and cleanup, and preservation through holds. Import implies consent to lifecycle deletion of the registered artifact. Holds may only be extended by authorized updaters. Failed requests without completion require explicit cleanup.
- Performance targets are partner acceptance trials with compatible images, runtime support, storage throughput and available capacity. Migration cannot prevent forced termination. The 15-second threshold rounds the reported 14-second median up for trial tolerance.
- Alpha excludes lock-step live migration, volume snapshots, cross-cluster federation, archive encryption by Kubernetes and additional GPU memory support beyond installed runtime plugins. Volumes follow ordinary Pod provisioning. Registry operators own encryption at rest.

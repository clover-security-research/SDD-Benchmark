# Feature Specification: Container Checkpoint and Restore

**Feature Branch**: Detached checkout, feature directory `001-container-checkpoint-restore`  
**Created**: 2026-12-25  
**Status**: Draft for v1.39 Alpha  
**Input**: Approved Container Checkpoint & Restore API PRD, reviewed 2026-11-30

Teams can preserve a running container, move its state to a registry and resume it in a new Pod without node access. A checkpoint can contain secrets from memory, files and logs. Access to an archive carries that exposure.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and download a running workload (Priority: P1)

A developer saves a running server for diagnosis while it continues serving.

**Why this priority**: Every locally produced checkpoint depends on reliable capture.

**Independent Test**: Use namespace edit access and the default store to capture a server with a known in-memory counter and download the result.

**Acceptance Scenarios**:

1. **Given** a running server, **When** the developer runs `kubectl checkpoint POD -c server`, **Then** the checkpoint reports completion, location, size and digest and the server keeps running.
2. **Given** a completed checkpoint, **When** a viewer runs `kubectl checkpoint download NAME -o file.tar`, **Then** the file matches the published digest or the command reports failure.

### User Story 2 - Exclude sensitive workloads (Priority: P1)

A team lead excludes key-management Pods from all feature captures.

**Why this priority**: A single capture would violate the team's protection requirement.

**Independent Test**: Request each purpose against an opted-out Pod, including a controller request.

**Acceptance Scenarios**:

1. **Given** a Pod marked Never, **When** a developer, responder or controller requests capture, **Then** each request fails with `PolicyNever`, writes no archive and leaves the container running.
2. **Given** a queued request, **When** the team adds Never before capture starts, **Then** the same refusal applies.

### User Story 3 - Promote a warm server (Priority: P1)

A release owner starts production replicas from one staging checkpoint.

**Why this priority**: Reusing warm state removes minutes of startup time per release.

**Independent Test**: Restore a completed staging checkpoint on another compatible node and compare process state and destination configuration.

**Acceptance Scenarios**:

1. **Given** a warm server, **When** a production Deployment requests 40 replicas, **Then** each resumes independently at the saved state with production environment, volumes and service account.
2. **Given** an unfinished checkpoint, **When** a replica starts, **Then** it waits and retries after completion without running the image entrypoint.

### User Story 4 - Preserve evidence (Priority: P1)

A responder preserves a payments container for 400 days without involving a node administrator.

**Why this priority**: Early loss or alteration invalidates evidence.

**Independent Test**: Exercise a 400-day hold with a controlled clock and compare downloaded digests.

**Acceptance Scenarios**:

1. **Given** a running payments Pod, **When** a responder requests `--forensic --retain 400d`, **Then** the evidence stays downloadable unchanged through day 399 despite deletion or shortening attempts.
2. **Given** an expired hold, **When** an authorized user deletes the checkpoint, **Then** the archive and record are removed.

### User Story 5 - Diagnose a team registry (Priority: P2)

A namespace administrator configures a team registry and fixes authentication independently.

**Why this priority**: Teams need control over storage costs and support requests.

**Independent Test**: Configure invalid credentials, correct them and capture to the selected repository.

**Acceptance Scenarios**:

1. **Given** rejected credentials, **When** the store is checked, **Then** the team sees `Ready=False`, `AuthFailed` and diagnostic context.
2. **Given** corrected credentials and push access, **When** the next check succeeds, **Then** readiness becomes true and the team can upload there.

### User Story 6 - Resume a preempted Job (Priority: P2)

A training team opts into saving progress on a termination notice.

**Why this priority**: Completed saves prevent repeated training work.

**Independent Test**: Give a running Job a simulated two-minute notice and track its progress counter across nodes.

**Acceptance Scenarios**:

1. **Given** sufficient time to upload, **When** preemption triggers migration, **Then** the source stops after upload and its replacement resumes from the saved counter on another node.
2. **Given** an upload failure, **When** migration fails, **Then** the feature reports failure and does not stop the source or advertise a usable replacement checkpoint.

### User Story 7 - Import externally prepared state (Priority: P2)

A research team registers an existing model server checkpoint from its build pipeline.

**Why this priority**: Import lets teams reuse work across clusters.

**Independent Test**: Register an external archive without a source Pod and resume the saved model server.

**Acceptance Scenarios**:

1. **Given** a compatible artifact in the team's store, **When** import completes, **Then** its summary and digest are visible and a new Pod resumes without another capture.
2. **Given** an unreadable manifest, **When** registration fails, **Then** the team sees the cause and no restorable record is published.

### Edge Cases

- A missing, replaced or stopped source before capture fails visibly. A reused Pod name must never redirect a queued capture.
- Missing default store, unavailable credentials, oversized archives and interrupted uploads must produce specific failures without publishing partial results.
- A missing checkpoint waits as unavailable. A corrupt completed archive or incompatible runtime fails restore, even on a node with a cached copy that fails verification.
- A registry outage during deletion leaves cleanup visibly pending for retry. An already absent artifact counts as removed.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and capture

- **FR-01** — Operators must explicitly enable `ContainerCheckpointAPI` across the API server, controller manager and kubelet with the existing `ContainerCheckpoint` prerequisite enabled. With the new gate off, new operations are unavailable and restore requests must never silently cold-start. Existing `nodes/checkpoint` behavior and authorization remain unchanged.
- **FR-02** — The Alpha group `checkpoint.k8s.io/v1alpha1` must accept exactly one source per ContainerCheckpoint, either a local Pod name and container name or an import store and artifact reference. Reject ambiguous sources and invalid purposes.
- **FR-03** — Capture must target a running regular, init or ephemeral container of a Running Pod in the checkpoint namespace. Record its node and serialize captures per container through upload, keeping later requests Pending.
- **FR-04** — Before any capture, enforce `checkpoint.k8s.io/policy: Never` for every purpose and requester as in Story 2. Report Pending, Capturing, Uploading, Completed or Failed with conditions explaining failures.
- **FR-05** — Diagnostic and Forensic captures must leave the source running. Migration via `kubectl checkpoint --migrate` or an opted-in Job preemption notice must stop it only after successful upload and make the completed state available for replacement.
- **FR-06** — Preserve the unchanged runtime archive as one OCI artifact of type `application/vnd.k8s.checkpoint.v1.tar`. Include process memory, registers, file descriptors, sockets, root filesystem changes, runtime configuration and logs. Remove temporary capture files after transfer or failure.
- **FR-07** — Imports must register existing compatible runtime archives regardless of originating cluster or tool, including containerd 2.0+ and CRI-O 1.25+ checkpoint output. Read the manifest and publish archive details and summary before completion without capturing a Pod.

#### Storage and diagnostics

- **FR-08** — Allow only a same-namespace CheckpointStore or the operator's default ClusterCheckpointStore. Permit at most one default. An omitted store selects that default and writes under `<endpoint>/<namespace>/<checkpoint-name>`. Imports must resolve within the selected store.
- **FR-09** — Team transfers must use the store namespace's `kubernetes.io/dockerconfigjson` Secret. Default transfers on nodes use operator-provided registry credentials. Default archive downloads use the operator's designated pull Secret. Tenants never receive default credentials.
- **FR-10** — Check each store on creation and every 60 seconds by default with a ten-second timeout. Verify HTTPS trust using supplied CA certificates or system roots, registry discovery at `/v2/`, redirects, Bearer token challenge and retry, and repository push permission. Keep credentials confined to trusted destinations.
- **FR-11** — Publish Ready, last probe time, reason and message. On failure identify the failing URL, available HTTP status and first 1 KiB of response text with sensitive values redacted. Distinguish connectivity, certificate, authentication and push denial. Recover automatically after correction.

#### Restore

- **FR-12** — Regular Pod containers and Deployment, StatefulSet and Job templates must support `restoreFrom.checkpoint` with required name and optional namespace defaulting to the destination. Require a base image. Validate reference structure and retain ordinary Pod admission and scheduling.
- **FR-13** — Pod creation authority permits same- and cross-namespace restore without a separate source permission, including controller-created Pods. Nodes may read only checkpoints assigned to them or referenced by Pods bound to them.
- **FR-14** — Until Completed, show `ContainerCreating` with `CheckpointNotReady`. Fetch the recorded artifact by reference and verify its digest, allowing reuse by digest on the same node. Resume the saved process tree, memory, open files and root changes instead of executing the entrypoint.
- **FR-15** — Apply recorded user, groups, capabilities, privilege, seccomp, AppArmor and mount layout. If the destination security context differs, emit `RestoreSettingsDiffer` and continue with recorded settings. Supply destination environment, volume contents and service account token. Report `RestoreFailed` on incompatible layout, missing runtime support or other restore failure without cold fallback.

#### Evidence and lifecycle

- **FR-16** — Support `kubectl checkpoint POD -c CONTAINER -n NAMESPACE --forensic` with optional `--retain`. Protect evidence with `checkpoint.k8s.io/forensic-hold` until retainUntil, defaulting to capture time plus 90 days. Prevent early removal, replacement and shortening, including by namespace admins. Release the hold at expiry for normal deletion.
- **FR-17** — Keep checkpoint specifications immutable except for applicable lifetime fields. Allow authorized lifetime updates and hold extensions. Permit ordinary label changes. Automatically delete non-forensic checkpoints after ttlSecondsAfterCompletion, default seven days from completion.
- **FR-18** — Deletion must remove the corresponding stored archive, including registered imports, subject to active holds and shared references. Retry failed cleanup without losing the archive location.
- **FR-19** — Authorized readers must be able to stream completed evidence through `containercheckpoints/{name}/archive` without registry or node access. The download command must verify the recorded digest and report interrupted or mismatched downloads as unsuccessful.

#### Access and operations

- **FR-20** — Aggregate checkpoint and store read access (get, list, watch) and archive get into view. Edit adds all checkpoint verbs. Admin adds all namespace store verbs. Reserve cluster store writes for operators and status writes for responsible controllers and assigned kubelets.
- **FR-21** — The operator-bound `checkpoint-responder` role must grant checkpoint create, get, list, watch and update, Pod get and archive get across namespaces without granting delete, store management or node access.
- **FR-22** — Operators must be able to adjust probe interval, default lifetimes, maximum archive size (64 GiB default), local checkpoint directory and node restore availability (enabled by default with the gate). Disabled restore must report failure.
- **FR-23** — Audit creation, updates and deletion of all three resources and archive reads. Expose capture totals by purpose and result, restore and probe totals by result, capture and restore durations and archive sizes.
- **FR-24** — Publish checkpoint events Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted at the corresponding milestones and Pod events Restored, RestoreFailed and RestoreSettingsDiffer for restore outcomes and discrepancies.

### Key Entities

- **ContainerCheckpoint** — Namespaced record of one source, purpose, store and lifetime. Status includes phase, node and capture time where applicable, conditions, archive reference, digest, byte count and summary of image, runtime and process count.
- **CheckpointStore and ClusterCheckpointStore** — Team and operator registry configurations with endpoint, repository, credential reference, optional CA bundle and readiness history through the latest condition.
- **Archive** — Sensitive saved state identified by digest. Multiple replicas may read the same state independently.
- **Restoring Pod** — A new workload instance linking each restoring container to one checkpoint and supplying its destination resources.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** — A namespace developer completes capture and verified download without administrator intervention or node privileges in every supported container category.
- **SC-02** — In the partner match-server trial, all 40 replicas resume the warm state and median time to readiness is at most 15 seconds against the 7 minute 40 second cold baseline.
- **SC-03** — In a two-minute reclaim trial sized to finish upload within the notice, the replacement resumes at the saved training step with no earlier steps repeated.
- **SC-04** — Every opted-out capture trial produces zero archive bytes. Evidence remains byte-identical throughout a simulated 400-day hold and becomes deletable at expiry.
- **SC-05** — A team lead identifies invalid credentials within one minute of store creation and restores readiness without a support ticket by the first successful scheduled recheck.
- **SC-06** — External and local checkpoints both resume known process and file state in compatibility trials. No failed restore runs the cold entrypoint and no expired unshared archive remains after successful cleanup.

## Assumptions

- The unconditional opt-out in G5 and FR-4 overrides the contradictory migration exemption in PRD FR-5. This guarantee covers the new feature. The separately authorized legacy endpoint remains outside its scope.
- Alpha keeps ContainerCheckpoint to avoid naming collisions. Diagnostic is the default purpose. Jobs opt in individually even with podFailurePolicy. Interrupted downloads restart from zero. Alpha offers no TCP repair switch or established-connection continuity guarantee.
- The 15-second trial threshold rounds the partner's 14-second observation up for acceptance testing. Timing depends on comparable workload, storage and node capacity.
- Imported artifacts are entrusted to the checkpoint lifecycle. Shared content remains until the last managed reference expires or is deleted. Registries must support retention and deletion and operators must ensure independent registry actions cannot invalidate holds.
- The PRD grants viewers full archive contents and Pod creators cross-namespace use. Recorded privileges can differ from admitted settings and saved memory can retain source secrets despite destination token replacement. These trust assumptions apply to imports as well and require explicit operator consideration before enabling Alpha.
- Restore requires compatible runtime, plugins, base image and mount layout. Volumes are reattached or recreated normally. Live migration, volume snapshots, cluster federation, archive encryption by Kubernetes and additional GPU memory support are outside scope. Registry operators own encryption at rest.

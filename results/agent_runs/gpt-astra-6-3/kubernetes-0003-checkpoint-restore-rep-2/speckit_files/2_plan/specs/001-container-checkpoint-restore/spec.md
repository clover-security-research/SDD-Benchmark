# Feature Specification: Container Checkpoint and Restore

**Feature Branch**: Detached checkout at `d576041686e`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved v1.39 Alpha PRD for ContainerCheckpoint, CheckpointStore and restoreFrom

Teams need to preserve running work before eviction, reuse warmed processes across releases and collect evidence without waiting for a node administrator.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and download running state (Priority: P1)

A developer selects one container and saves its state in the cluster default store.

**Why this priority**: Capture and retrieval deliver immediate diagnostic value without node access.

**Independent Test**: Use an editor account and a running two-container Pod with distinguishable logs.

**Acceptance Scenarios**:

1. **Given** a default store, **When** the developer runs `kubectl checkpoint POD -c NAME -n NS`, **Then** only the selected container is archived and it continues running.
2. **Given** a completed capture, **When** a viewer runs `kubectl checkpoint download NAME -o file.tar`, **Then** the downloaded bytes match the published digest and the viewer cannot edit the record.

### User Story 2 - Protect excluded workloads (Priority: P1)

A team lead excludes a key-management Pod from capture.

**Why this priority**: One unauthorized snapshot could disclose protected keys.

**Independent Test**: Request each capture purpose against a running excluded Pod with an empty store.

**Acceptance Scenarios**:

1. **Given** the Never annotation, **When** an editor, responder or Job controller requests capture, **Then** each request fails with PolicyNever, writes no archive and leaves the container running.
2. **Given** a queued capture, **When** the exclusion takes effect before capture starts, **Then** the queued request also fails with PolicyNever.

### User Story 3 - Preserve forensic evidence (Priority: P1)

A responder preserves a payments process for an investigation.

**Why this priority**: Evidence must survive routine cleanup and attempted changes.

**Independent Test**: Capture a test workload with a controlled clock and compare downloads before and near expiry.

**Acceptance Scenarios**:

1. **Given** a responder binding, **When** the responder uses `--forensic --retain 400d`, **Then** the evidence remains downloadable unchanged in the source namespace for 400 days.
2. **Given** an active hold, **When** a namespace admin attempts early deletion or a shorter hold, **Then** evidence remains protected. **When** a responder extends the hold, **Then** ordinary deletion becomes possible only after the new deadline.

### User Story 4 - Promote a warm release (Priority: P1)

A release owner starts production replicas from a warmed staging server.

**Why this priority**: Each replica avoids minutes of repeated initialization.

**Independent Test**: Use a completed staging checkpoint with a known memory marker and open file offset.

**Acceptance Scenarios**:

1. **Given** a production Deployment referencing staging, **When** 40 replicas start across compatible nodes, **Then** each resumes independently with the marker and offset intact and production volumes and identity token.
2. **Given** an incomplete checkpoint, **When** a Pod starts, **Then** it waits and resumes once complete. **Given** an incompatible runtime, **When** restore fails, **Then** the normal entrypoint never runs.

### User Story 5 - Recover a preempted Job (Priority: P2)

A trainer owner opts into saving progress on termination notice.

**Why this priority**: Recovery saves training time but depends on time remaining before eviction.

**Independent Test**: Deliver a simulated notice to a Job recording an in-memory step counter.

**Acceptance Scenarios**:

1. **Given** sufficient notice, **When** migration succeeds, **Then** upload precedes source stop and the replacement continues from the saved step on another node.
2. **Given** an upload failure, **When** migration fails, **Then** checkpointing does not stop the source or offer partial state for recovery.

### User Story 6 - Diagnose a team registry (Priority: P2)

A namespace admin configures storage billed to their team.

**Why this priority**: Self-service diagnosis reduces support delays.

**Independent Test**: Configure a registry with an invalid account and correct it without recreating the store.

**Acceptance Scenarios**:

1. **Given** rejected credentials, **When** the store is checked, **Then** Ready is false with AuthFailed and actionable registry context.
2. **Given** corrected access, **When** the next check succeeds, **Then** Ready becomes true and a capture lands in the team repository.

### User Story 7 - Reuse externally prepared state (Priority: P2)

A research team imports a model server warmed in CI.

**Why this priority**: Teams can distribute prepared state without repeating expensive preparation.

**Independent Test**: Supply a compatible external artifact and no running source Pod.

**Acceptance Scenarios**:

1. **Given** a valid manifest, **When** registered, **Then** the checkpoint reports its digest and summary and an inference Pod can resume it without a new capture.
2. **Given** a missing or malformed manifest, **When** imported, **Then** registration fails with a specific reason and no usable checkpoint.

### Edge Cases

- A missing target, replaced Pod, stopped container or unavailable default store fails explicitly. Never retarget a queued request to a replacement instance.
- A missing checkpoint keeps a restoring Pod waiting. A missing archive for a completed checkpoint or digest mismatch fails restore, including on cached reads.
- A failed registry deletion remains visible and retries until absence is confirmed. Repeated deletion of an absent artifact succeeds.
- An oversized archive fails before completion. Interrupted downloads and digest mismatches report failure and leave no file presented as verified.

## Requirements *(mandatory)*

### Functional Requirements

#### Capture and import

- **FR-01** A namespaced ContainerCheckpoint MUST select exactly one source, a Pod in its own namespace or an import. Pod capture requires a Running Pod and a running named regular, init or ephemeral container.
- **FR-02** Capture MUST progress from Pending through Capturing and Uploading to Completed or report Failed with a reason. Show assigned node, capture time, conditions, archive reference pinned by digest, digest, byte count, image, runtime and process count on successful capture. Remove temporary local archives after processing.
- **FR-03** Diagnostic (default) and Forensic captures MUST leave the container running. Migration MUST stop it only after successful upload.
- **FR-04** Every new capture path MUST honor `checkpoint.k8s.io/policy: Never` immediately before capture and return PolicyNever without writing any snapshot.
- **FR-05** Support manual `--migrate` and automatic Migration on preemption notice for opted-in Jobs. The replacement MUST reference the completed checkpoint. Jobs without opt-in retain ordinary behavior.
- **FR-06** Only one capture per container instance MAY be active through upload. Additional requests MUST wait in Pending and recheck eligibility.
- **FR-07** Import MUST register an existing artifact by store and reference, populate archive details and available summary from its manifest, and complete without capturing or requiring a source node.
- **FR-08** Accept compatible external runtime archives including containerd 2.0+ and CRI-O 1.25+ regardless of cluster of origin. Preserve unchanged runtime output as one OCI artifact of type `application/vnd.k8s.checkpoint.v1.tar`, including memory, registers, descriptors, sockets, filesystem changes, runtime configuration and log.

#### Stores

- **FR-09** Permit only a same-namespace CheckpointStore or the operator default ClusterCheckpointStore. Reject a second default. Omitted selection uses the default at `<endpoint>/<namespace>/<checkpoint-name>`. Keep the resolved location stable across default changes.
- **FR-10** Team stores MUST use a same-namespace dockerconfigjson Secret for transfers. Default transfers use operator-provided node registry credentials and downloads use the operator's pull Secret. Tenants need no default credentials.
- **FR-11** Check each HTTPS store at creation and every 60 seconds by default with a 10-second timeout, optional PEM trust bundle or system roots, registry redirects, bearer authentication challenge and retry, and repository push permission verification.
- **FR-12** Publish Ready, reason, last probe time and message. Distinguish authentication, push denial, trust, connectivity and timeout failures. Include failing URL, HTTP status and up to the first 1 KiB of response text where available, redacting sensitive values. Refresh automatically after correction.

#### Restore

- **FR-13** Support `restoreFrom.checkpoint` by name on regular Pod containers and Deployment, StatefulSet and Job templates. Require the base image. Reject malformed references. Until Completed, show ContainerCreating with CheckpointNotReady.
- **FR-14** Default the reference namespace to the new Pod's namespace. Allow explicit cross-namespace references using Pod creation permission alone, including controller-created replicas. Apply normal admission to the submitted Pod and normal scheduling.
- **FR-15** On any compatible node, resume the recorded archive in a new Pod in place of running the entrypoint. Allow reuse by digest on each node. Verify integrity before use.
- **FR-16** Preserve process tree, memory, open files, user, groups, capabilities, privileged setting, seccomp, AppArmor and mount layout. When the submitted security context differs, emit RestoreSettingsDiffer and continue with recorded settings.
- **FR-17** Supply environment, volume contents and ServiceAccount token from the destination Pod. Reattach or recreate volumes normally.
- **FR-18** Runtime incompatibility, unavailable required plugins or inability to reproduce the layout MUST yield RestoreFailed without cold start.

#### Retention and retrieval

- **FR-19** Responders MUST be able to use `kubectl checkpoint POD -c NAME -n NS --forensic` across namespaces without node permissions.
- **FR-20** Forensic records MUST carry retainUntil and `checkpoint.k8s.io/forensic-hold`. Default to 90 days from capture with a positive duration override via `--retain`. Preserve record and bytes through the deadline despite deletion, cleanup or attempted hold removal. Release the hold at expiry without forcing a new deletion request if already pending.
- **FR-21** Automatically delete non-forensic checkpoints after ttlSecondsAfterCompletion, default seven days from completion.
- **FR-22** Deletion MUST remove the corresponding stored artifact, including imports, once no remaining checkpoint requires it. Preserve shared and held evidence until its last reference is released.
- **FR-23** Only the applicable lifetime field MAY change in the specification after creation. Permit ordinary TTL changes and forensic extensions only. Allow authorized label changes without changing archive identity.
- **FR-24** Authorized users MUST be able to stream a completed archive through the Kubernetes archive subresource without registry or node access.
- **FR-25** The download command MUST compare the entire file against the published digest before reporting success.

#### Access and operations

- **FR-26** Apply the following grants within binding scope. Read means get, list and watch. All means all resource verbs. Only the controller and assigned kubelet may write checkpoint status within their responsibilities.

| Role | Checkpoints | Archive | Team stores |
|------|-------------|---------|-------------|
| view | Read | get | Read |
| edit | All | get | Read |
| admin | All | get | All |
| checkpoint-responder | Read, create, update | get | None |

  The operator binds responders across namespaces with additional get on Pods. Only operators manage cluster stores. Node checkpoint reads MUST be limited to assigned captures and references from Pods bound to that node. Grant no new standing node access.

- **FR-27** Serve `checkpoint.k8s.io/v1alpha1` only with Alpha ContainerCheckpointAPI enabled, off by default across control plane and nodes, requiring ContainerCheckpoint. Disabled installations MUST perform no new operations or silently cold-start requested restores. Preserve existing nodes/checkpoint behavior and authorization.
- **FR-28** Operators MUST be able to configure probe interval, default TTL, default hold and maximum archive size (64 GiB by default). Node restore defaults on with the gate and can be disabled locally. Retain the existing checkpoint directory default.
- **FR-29** Expose capture counts by purpose and result, restore and probe counts by result, capture and restore durations and archive bytes. Report Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted on checkpoints and Restored, RestoreFailed and RestoreSettingsDiffer on Pods as applicable. Audit creation, updates, deletion and archive reads under normal audit policy.

### Key Entities

- **ContainerCheckpoint** connects one source and purpose to one immutable snapshot, its progress and its lifetime.
- **Archive** is the sensitive, digest-identified state shared by downloads and independent restores.
- **CheckpointStore and ClusterCheckpointStore** describe a repository, trust and credential references, scope and observed readiness.
- **Restore reference** links a destination container to a named checkpoint independently of source Pod lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** In a rehearsal, a developer and responder each independently capture and retrieve a verified sample without administrator intervention or node access.
- **SC-02** All 40 replicas resume the expected warm state. Median readiness is under 30 seconds on the partner workload with a 7 minute 40 second cold baseline.
- **SC-03** In a two-minute notice drill with a representative trainer that fits the window, the replacement resumes at the saved step with no repeated training from the beginning.
- **SC-04** Across every purpose and requester in the exclusion tests, zero excluded containers yield snapshot bytes. A simulated 400-day hold survives every early deletion attempt with identical evidence.
- **SC-05** A team lead identifies rejected credentials within one minute of registration and corrects them without support. The next successful check confirms recovery.
- **SC-06** Both supported external sample formats resume correctly. Every deliberately corrupted sample fails verification with zero cold starts.
- **SC-07** After successful cleanup, zero unreferenced managed archives remain and every still-held archive remains retrievable.

## Assumptions

- G5 and the explicit exclusion story take precedence over the conflicting migration exemption in PRD FR-5. This applies to the new feature. The independent legacy endpoint remains unchanged.
- Keep ContainerCheckpoint to distinguish container state from internal checkpoints. Job automation requires per-Job opt-in even with podFailurePolicy. Alpha downloads restart from zero and expose no established TCP repair option.
- Diagnostic is the default purpose. Imports register existing artifacts in place and imply permission to manage their deletion. Import retention begins at registration. Shared artifacts are counted across managed records.
- Registry operators must provide durable storage and prevent out-of-band changes during holds. Registry diagnostics exclude credentials even in returned error text. External archives must be trusted by the deploying organization.
- The approved access model permits viewers to obtain process memory and Pod creators to consume cross-namespace state. Recorded privileges can differ from admitted settings. Operators must account for these exposures when enabling Alpha. Digest checks establish byte integrity only.
- Compatible runtime, base image, volume layout and sufficient time before eviction are prerequisites. Destination inputs do not erase secrets already present in captured memory. Timing targets are acceptance benchmarks for the partner scenarios.
- Scope excludes live migration, volume snapshots, cross-cluster federation, built-in encryption at rest and device-memory support beyond existing runtime plugins.

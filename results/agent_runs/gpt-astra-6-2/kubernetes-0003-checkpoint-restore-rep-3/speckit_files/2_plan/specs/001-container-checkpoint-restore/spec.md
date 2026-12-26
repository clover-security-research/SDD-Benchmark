# Feature Specification: Container Checkpoint and Restore

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for v1.39 Alpha planning  
**Input**: Approved Container Checkpoint & Restore API PRD, design-partner review 2026-11-30.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and retrieve a running container (Priority: P1)

A namespace developer needs a point-in-time copy of a container while the service continues serving traffic. This is the smallest independently useful release.

**Independent test.** Start a process with a known value in memory and a modified file. As a namespace editor, capture it in the default store and download it without node access.

**Acceptance scenarios**

1. **Given** a running container, **when** the developer runs `kubectl checkpoint POD -c CONTAINER -n NAMESPACE`, **then** the checkpoint reports its digest and size after upload and the original process continues running.
2. **Given** a completed capture, **when** a permitted user downloads it, **then** the file matches the recorded digest. A damaged transfer reports failure.
3. **Given** a Pod annotated with the Never policy, **when** any actor requests any capture purpose, **then** the request reports PolicyNever and produces no archive.

### User Story 2 - Promote a warmed service (Priority: P1)

A release owner wants to warm a server once in staging and start production replicas with the same cached data. Slow cold starts make this a primary release outcome.

**Independent test.** Supply a completed staging checkpoint and deploy a production template referencing it on a compatible node.

**Acceptance scenarios**

1. **Given** a compatible base image and an admitted production template, **when** 40 replicas start, **then** each sees the captured in-memory value and filesystem change and receives its own destination volumes and service account projection.
2. **Given** a checkpoint still uploading, **when** a replica is created, **then** it waits with CheckpointNotReady and can proceed after completion.
3. **Given** an unsupported runtime, **when** restore is attempted, **then** the replica reports RestoreFailed and never executes the image entrypoint.

### User Story 3 - Preserve forensic evidence (Priority: P1)

A responder needs to preserve evidence before a suspect workload changes. Losing evidence during the hold would defeat the purpose of capture.

**Independent test.** As a responder without node access, run `kubectl checkpoint POD -c api -n payments --forensic --retain 400d` and exercise deletion on both sides of expiry using a controlled clock.

**Acceptance scenarios**

1. **Given** a completed capture under hold, **when** a namespace editor requests deletion or shortens retention, **then** the original evidence remains retrievable by digest through the full hold.
2. **Given** a pending deletion, **when** the hold expires, **then** deletion proceeds and removes the owned archive.

### User Story 4 - Move an interrupted training Job (Priority: P2)

A team wants a replacement worker to resume its training step after a spot notice. This builds on capture and restore.

**Independent test.** Signal preemption for an opted-in Job with a counter in memory.

**Acceptance scenario.** **Given** enough notice to finish uploading, **when** migration succeeds, **then** the source stops after upload and the replacement resumes the counter on another compatible node. A failed upload must never trigger a migration stop.

### User Story 5 - Diagnose a team registry (Priority: P2)

A namespace admin wants the team to own its storage bill and diagnose access errors without a platform ticket.

**Independent test.** Configure a registry with a robot account lacking push access, then correct its permissions.

**Acceptance scenario.** **Given** this store, **when** the first probe completes, **then** the team sees the failed operation and authorization error. After correction the next successful probe reports Ready and a capture can be pushed to the selected repository.

### User Story 6 - Use a checkpoint produced outside the cluster (Priority: P2)

A research team wants to distribute a model server already warmed in CI. Import enables this without keeping the original process or cluster available.

**Independent test.** Register a compatible archive from CI using only its store and digest reference.

**Acceptance scenario.** **Given** a readable artifact, **when** import completes, **then** the team sees its digest and summary and can restore a Pod from it. A missing or invalid manifest yields a failed import with a reason.

### Edge Cases

- A queued request targeting a replaced Pod or container fails if its original instance no longer exists. Concurrent requests never capture the replacement by accident.
- An unavailable default store, missing credentials, an oversized archive or interrupted upload yields an actionable failure. Partial data never becomes a completed checkpoint.
- A missing checkpoint cannot start a replica. A terminal restore error remains visible even if the original image could have started successfully.
- Archive cleanup retries registry outages and preserves data referenced by another checkpoint or an active hold.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-01 | Serve namespaced ContainerCheckpoint and CheckpointStore and cluster-scoped ClusterCheckpointStore in checkpoint.k8s.io/v1alpha1. Require exactly one source, a Pod container in the same namespace or an imported artifact. |
| FR-02 | Accept a running Pod and a running named regular, init or ephemeral container. Assign the source node and expose Pending, Capturing, Uploading, Completed or Failed as applicable. Serialize captures of the same container instance through upload, leaving later requests Pending. |
| FR-03 | Check the Pod's checkpoint.k8s.io/policy immediately before capture. Never denies Diagnostic, Migration and Forensic alike, including controller requests, with PolicyNever before any data is written. Diagnostic and Forensic captures leave the source running. |
| FR-04 | Support manual migration with --migrate and opt-in Job migration on preemption. Stop a migrating container only after successful durable upload. Reference the completed checkpoint from the replacement Pod. |
| FR-05 | Store the unchanged runtime archive as one application/vnd.k8s.checkpoint.v1.tar artifact. Include process memory, registers, descriptors, sockets, runtime configuration, root filesystem changes and container log. Publish node, capture time, digest-pinned reference, digest, byte size, base image, runtime, process count and conditions when available. Remove temporary node files after transfer or failure. |
| FR-06 | Import a compatible CRI checkpoint by store and artifact reference without capturing a Pod or requiring cluster provenance. Read the manifest, resolve and record its digest and available summary, and report Completed only after validating the artifact. Support outputs from checkpoint-capable containerd 2.0+ and CRI-O 1.25+. |
| FR-07 | A request selects its own namespace's store or the cluster default. Operators alone configure cluster stores and at most one default. Place default captures under <namespace>/<checkpoint-name> at the default endpoint. Reject ambiguous import and destination store selections. |
| FR-08 | Team stores specify HTTPS endpoint, repository, same-namespace dockerconfigjson Secret and optional PEM trust bundle. Use system roots by default. Use team credentials for team transfers, operator-provided node registry credentials for default-store node transfers, and the operator's cluster-store pull credential for default-store downloads. |
| FR-09 | Probe on creation and every 60 seconds by default with a 10-second timeout. Check registry discovery, authorized bearer-token exchange and repository push permission. Support trusted regional redirects. Record Ready, reason, failed URL, HTTP status when available, up to 1 KiB of sanitized diagnostic text and last probe time. Distinguish connectivity, certificate, authentication and repository permission failures. Limit credential transmission to authorized destinations and exclude secrets from diagnostics. |
| FR-10 | Allow restoreFrom.checkpoint on regular containers in new Pods and templates, including Deployments, StatefulSets and Jobs. Require the base image and checkpoint name. Default the checkpoint namespace to the Pod namespace. Allow explicit cross-namespace promotion under the PRD's Pod-creation authorization model. Apply ordinary Pod admission and scheduling. |
| FR-11 | Require a Completed checkpoint, otherwise keep the waiting container in ContainerCreating with CheckpointNotReady. Fetch the recorded archive, verify its digest and reuse it on the same node by digest. Resume captured process state on compatible nodes without application changes. Fail closed if recorded privileges, identities, profiles or mounts would violate destination admission or isolation requirements. For permitted differences emit RestoreSettingsDiffer and preserve the compatible captured settings. Supply destination Pod environment, volumes and service account projection. |
| FR-12 | Report RestoreFailed for incompatible runtime, base image, unsupported state or integrity failure. Never silently cold start. Report Restored on success. |
| FR-13 | Set forensic retention to capture time plus 90 days by default or the requested hold. Protect the object and archive with checkpoint.k8s.io/forensic-hold through retainUntil, including pending deletions. Permit authorized extensions only. Release the hold at expiry. |
| FR-14 | Expire ordinary checkpoints seven days after completion by default. Allow edits to labels and applicable lifetime fields. Keep other spec fields immutable. Delete archive data with its checkpoint once no remaining reference or hold protects it. Report cleanup failures and retry. |
| FR-15 | Stream the archive through the authorized archive subresource. Provide kubectl checkpoint download NAME -o FILE and verify against status.archive.digest before reporting success. |
| FR-16 | Aggregate checkpoint metadata get/list/watch and archive get into view. Grant edit and admin checkpoint management and archive get. All three may read namespace stores, and admin may manage them. Reserve status writes for the responsible controller and kubelet. Limit node checkpoint reads to assigned captures and checkpoints referenced by Pods bound to that node. |
| FR-17 | Provide operator-bindable checkpoint-responder with cluster-wide checkpoint create/get/list/watch/update, archive get and Pod get. Enforce holds even for identities with ordinary update or deletion rights. The feature requires no SSH, privileged DaemonSet or nodes/checkpoint grant. |
| FR-18 | Gate the Alpha surfaces in the API server, controller manager and kubelet on ContainerCheckpointAPI, disabled by default and dependent on ContainerCheckpoint. Keep existing node endpoint authorization. Support configurable probe interval, ordinary TTL, forensic retention and maximum archive size (64 GiB default). Restore is enabled by default on participating kubelets and can be disabled there. Use the configured local checkpoint directory. |
| FR-19 | Expose capture counts by purpose/result, restore and probe counts by result, capture and restore durations and archive bytes. Publish Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted checkpoint events and the restore events above. Audit object creation, updates, deletion and archive reads with the requesting identity. |

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint** represents one capture or import. Its namespace identifies the owner, its source identifies the input and its completed digest identifies the preserved bytes.
- **CheckpointStore and ClusterCheckpointStore** describe registry access, repository and readiness. A namespace admin manages the former and a cluster operator manages the latter.
- **Restoring Pod** identifies a checkpoint per container. Many Pods can share a checkpoint while retaining distinct Pod identities and volume lifecycles.
- **Forensic hold** binds evidence to a minimum preservation date independent of the source Pod's lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** A namespace developer completes capture and verified download with zero node privileges or platform-team interventions. The downloaded bytes match the retained capture.
- **SC-02** In Talon's representative warm-server trial, all 40 replicas recover the warmed state, with median time to ready at or below 14 seconds against the recorded 7m40s cold baseline.
- **SC-03** In a two-minute notice trial with a workload sized to complete transfer within the notice, the replacement resumes the captured training step on a different node without restarting training from the beginning.
- **SC-04** Across all three purposes and both human and automated requesters, protected workloads produce zero archives. A 400-day forensic hold preserves identical evidence through day 400 despite early deletion requests.
- **SC-05** On a responsive registry the first diagnosis appears within one minute of creation. A team lead identifies and corrects each seeded authentication and push-permission error without a support ticket and sees recovery within one probe interval plus its timeout.

## Assumptions

- Resolve G5 versus PRD FR-5 in favor of the unconditional workload opt-out. Apply the same Never rule to captures via the existing node endpoint while preserving its authorization.
- Resolve faithful restore versus destination security by requiring compatibility with destination policy. An event alone cannot authorize broader privileges. Destination volume contents and projected credentials come from the new Pod. Bytes already captured in application memory remain part of the sensitive archive.
- Keep the PRD's explicit viewer download and cross-namespace restore grants. Enabling Alpha therefore requires an operator trust decision covering who can read workload memory and who can create restoring Pods across the participating namespaces.
- Resolve mutable retention versus evidence preservation in favor of extension-only forensic holds. Evidence preservation assumes a registry that honors retention and protects content against independent deletion. A registered import is subject to the same deletion contract, so teams must import from a repository where they authorize lifecycle management.
- Default purpose is Diagnostic. Alpha uses the name ContainerCheckpoint, requires per-Job opt-in even with podFailurePolicy, restarts interrupted downloads from the beginning and exposes no established-TCP repair option.
- Compatibility depends on the runtime, base filesystem, host and available checkpoint plugins. Alpha excludes live migration, volume-content snapshots, store federation, cluster-managed archive encryption and new GPU device-memory support. External checkpoints enter through import.

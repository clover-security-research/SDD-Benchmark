# Feature Specification: Container Checkpoint & Restore

**Feature Branch**: Detached HEAD at creation

**Created**: 2026-12-09

**Status**: Draft

**Input**: Approved Container Checkpoint & Restore API PRD targeting Kubernetes v1.39 Alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container (Priority: P1)

A namespace developer captures a running container in the cluster default store and retrieves the archive without node access.

**Why this priority** is that capture and retrieval replace the administrator handoff.

**Independent Test** — Use a developer account and a running container with a known process state.

1. **Given** a running source and a ready default store, **when** the developer requests a diagnostic checkpoint, **then** it completes with a downloadable, digest-verifiable archive and the source keeps running.
2. **Given** a capture in progress, **when** another capture targets the same container instance, **then** it waits Pending until the first capture releases the slot.

### User Story 2 - Promote a warmed workload (Priority: P1)

A release owner restores a warmed staging workload into production through a workload template.

**Why this priority** is that one capture can save startup time for every replica.

**Independent Test** — Use a completed checkpoint fixture and create replicas on compatible nodes in a second namespace.

1. **Given** an authorized destination and compatible source state, **when** the owner deploys 40 replicas, **then** each resumes the captured workload and uses its destination volumes and ServiceAccount identity.
2. **Given** a pending checkpoint or an incompatible archive, **when** a replica tries to start, **then** it reports CheckpointNotReady or RestoreFailed respectively and never cold starts.
3. **Given** a reference without a release grant or an archive whose effective settings violate destination policy, **when** a replica requests restore, **then** it is blocked with a policy or authorization reason.

### User Story 3 - Preserve evidence and honor capture exclusions (Priority: P1)

A responder captures evidence without node access and extends its hold when an investigation requires it. Workload owners can exclude sensitive Pods from the new capture workflow.

**Why this priority** is that evidence must survive ordinary cleanup and capture exclusions must hold for every caller.

**Independent Test** — Use responder, editor and controller identities, an ordinary Pod, an opted-out Pod and a controlled clock.

1. **Given** a forensic request with a 400-day hold, **when** a user attempts early deletion or shortening, **then** the object and original archive remain available for authorized retrieval throughout the hold.
2. **Given** a Pod annotated with `checkpoint.k8s.io/policy: Never`, **when** any actor requests a capture through the feature, **then** the request reports PolicyNever and produces no archive.

### User Story 4 - Diagnose a team registry (Priority: P2)

A namespace administrator configures a team-owned registry and diagnoses connectivity or permission issues from store status.

**Why this priority** is that teams own their registry costs and can fix configuration without a support ticket.

**Independent Test** — Configure a store with an invalid credential, then replace it with a valid one.

1. **Given** a failed registry or token request, **when** the probe finishes, **then** the store shows Ready=False with an actionable reason and safe diagnostic details.
2. **Given** corrected credentials and available push access, **when** the next probe finishes, **then** the store shows Ready=True.

### User Story 5 - Import a checkpoint (Priority: P2)

A developer registers a checkpoint produced in CI or another cluster and deploys it to compatible nodes.

**Why this priority** is that teams can prepare reusable warm state outside the destination cluster.

**Independent Test** — Import a compatible repository artifact while no source Pod exists.

1. **Given** a supported, authorized artifact, **when** import finishes, **then** the completed checkpoint exposes its immutable digest and available summary and can serve as a restore source.
2. **Given** an invalid, inaccessible or oversized artifact, **when** import is attempted, **then** the checkpoint reports a specific failure and is unavailable for restore.

### User Story 6 - Resume an opted-in Job after preemption (Priority: P2)

A Job owner opts in to checkpoint-based recovery to preserve progress on preemptible nodes.

**Why this priority** is that interruption can otherwise discard hours of work.

**Independent Test** — Send a supported termination notice to an opted-in Job with a known progress marker.

1. **Given** sufficient notice and a compatible replacement node, **when** migration capture succeeds, **then** the archive becomes available before the source stops and the replacement resumes at the saved progress marker.
2. **Given** upload failure or insufficient notice, **when** preemption proceeds, **then** migration reports failure and does not advertise a usable checkpoint or independently stop the source before upload.

### Edge Cases

- A missing, replaced or non-running Pod, or a missing or stopped container, fails with a specific source error. A replacement with the same name is a different source.
- A missing default store, unavailable registry or rejected credential results in a specific status and never yields a completed checkpoint with an unusable archive.
- A digest mismatch fails verification. Download reports failure and restore never starts from the mismatched bytes.
- Concurrent cleanup preserves a digest while a live checkpoint still references it or an accepted transfer needs it. Registry deletion failure remains visible and is retried.
- An opted-out Pod must still be excluded if the policy is added while a request is waiting. The capture decision uses the current policy immediately before capture begins.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Expose namespaced `checkpoint.k8s.io/v1alpha1` ContainerCheckpoint and CheckpointStore resources, cluster-scoped ClusterCheckpointStore and a container `restoreFrom.checkpoint` field in Pods and workload templates. Alpha targets v1.39 with ContainerCheckpointAPI off by default and dependent on ContainerCheckpoint. Disabled clusters cannot use the new workflow. The legacy node endpoint keeps its existing authorization.
- **FR-002** — A checkpoint requires exactly one source, a Pod in its own namespace or an authorized import. Capture requires a Running Pod and a live named regular, init or ephemeral container. Diagnostic, Migration and Forensic are supported purposes. Diagnostic is the default.
- **FR-003** — Report Pending, Capturing, Uploading, Completed or Failed, with conditions, the assigned node for captures, capture time, immutable archive reference, digest, size and available image, runtime and process summary. Assignment follows the source Pod. Only one capture per container instance can run through upload at a time.
- **FR-004** — Reject all new workflow captures of Pods marked Never, regardless of purpose or requester. Diagnostic and Forensic captures leave the source running. Migration is available to an opted-in Job controller and through `kubectl checkpoint --migrate`, with source stop only after successful upload.
- **FR-005** — Store the original runtime output as one OCI artifact of media type `application/vnd.k8s.checkpoint.v1.tar`. It includes process state, root filesystem changes, captured runtime settings and logs. Remove temporary node-local capture files after upload or terminal failure. Enforce a configurable maximum archive size, default 64 GiB.
- **FR-006** — Import authorized OCI artifacts from supported checkpoint-capable CRI runtimes, including containerd 2.0+ and CRI-O 1.25+ where checkpoint support is available. Resolve to an immutable digest, validate supported format and size, populate archive metadata and available summary, and complete without capture. Compatibility is checked again at restore.
- **FR-007** — Operators may designate at most one default cluster store. Capture selects a store in the checkpoint namespace or uses the default, whose archive paths include namespace and checkpoint name. A team store declares an HTTPS endpoint, repository, same-namespace registry credential Secret and optional CA bundle. Nodes use operator-provided credentials for default store transfers and the archive service uses a separately configured default store pull credential. Registry credentials are scoped to authorized destinations and never exposed through statuses or download responses.
- **FR-008** — Probe new stores and repeat at a configurable interval defaulting to 60 seconds, with a 10-second timeout per probe. Readiness requires successful registry authentication and repository push authorization. Report a reason for failures including authentication, permission, connectivity or timeout. When applicable include a safe URL, HTTP status and up to the first 1 KiB of response text after sanitization. Apply registry destination and credential restrictions to redirects and authentication endpoints. Updates to configuration or credentials are reflected by the next successful probe.
- **FR-009** — Restore into a new Pod on any compatible node. The image is still required as the root filesystem base. The reference defaults to the Pod namespace. Cross-namespace restore requires source-owner authorization scoped to the destination and honored for controller-created replicas. Restore uses verified immutable archive bytes, with digest-based node reuse scoped by current authorization. Nodes can access only assigned captures and authorized restore references from their bound Pods, with credentials limited to the corresponding store operations.
- **FR-010** — Resume the captured process tree, memory, open files and compatible runtime settings when they satisfy destination policy and security constraints. Report RestoreSettingsDiffer on differences and block incompatible or disallowed configurations with RestoreFailed. Supply destination environment for runtime setup, attach destination volumes at compatible paths and supply destination ServiceAccount credentials. Exclude source credential mounts from reuse and protect access to archives that may contain sensitive data in memory or logs.
- **FR-011** — A checkpoint awaiting completion leaves the container in ContainerCreating with CheckpointNotReady. Missing, terminally failed, unauthorized, incompatible or corrupt sources produce actionable failures. Restore failures never invoke the image entrypoint as a fallback.
- **FR-012** — Support `kubectl checkpoint --forensic --retain`. Forensic checkpoints hold the original archive and object until retainUntil, default capture time plus 90 days. Authorized responders may extend a hold. Ordinary deletion and lifecycle changes cannot bypass it. Release the forensic hold automatically upon expiry.
- **FR-013** — Expire non-forensic checkpoints after a configurable TTL defaulting to seven days from terminal completion. Only the applicable TTL or retention deadline is mutable in checkpoint spec. Delete managed archives on checkpoint removal once unreferenced and surface pending cleanup on failure.
- **FR-014** — Provide an independently authorized archive read subresource that streams the archive without node access or exposing registry credentials. `kubectl checkpoint download <name> -o file.tar` verifies the result against the published digest.
- **FR-015** — Namespace viewers can get, list and watch checkpoint and team store metadata. Editors also manage ordinary checkpoints, restore as authorized and download archives they are authorized to access. Namespace administrators also manage team stores. Authorize sensitive archive access separately from metadata. The operator-managed checkpoint-responder role can get Pods, create, get, list, watch and update checkpoints and download evidence across namespaces subject to capture policy and holds. Cluster store writes require operator permissions. Status updates are restricted to authorized system actors. None of these user workflows require node permissions.
- **FR-016** — Publish counts by result for captures, restores and store probes, capture counts by purpose, durations for capture and restore, and archive sizes. Emit Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted checkpoint events and Restored, RestoreFailed and RestoreSettingsDiffer Pod events. Audit new resource create, update and delete and archive reads under cluster audit policy.
- **FR-017** — Operators can control node restore enablement, defaulting to enabled where the feature gate is on, and configure the local checkpoint directory. Scope excludes live migration, persistent or ephemeral volume contents, cross-cluster federation, feature-managed encryption at rest and GPU device state beyond runtime and plugin support.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint** — A namespaced record of a capture or import, its purpose, lifecycle, and digest-pinned archive.
- **CheckpointStore and ClusterCheckpointStore** — Team and operator registry configurations with independent readiness and scoped credentials.
- **Checkpoint archive** — Immutable, potentially sensitive captured process and root filesystem state and associated metadata.
- **Restore reference** — The checkpoint selected by a container, with authorization for the destination workload.
- **Forensic hold** — An extendable deadline protecting evidence and its archive from feature-managed deletion.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In an acceptance exercise, a namespace developer can complete capture and verified retrieval without administrator involvement or node access in every supported test case.
- **SC-002** — Forty replicas resume from one authorized staging checkpoint, and on the representative warmed match-server workload median readiness is within 30 seconds on compatible nodes with the archive available locally.
- **SC-003** — In a controlled preemption test with adequate notice, every successful migration preserves the workload progress marker on the replacement node.
- **SC-004** — Every new workflow capture request for an opted-out source yields zero archives. Captured forensic evidence remains byte-identical and retrievable by an authorized responder throughout a simulated 400-day hold.
- **SC-005** — A store configuration change is reflected within 70 seconds in a healthy control plane using defaults. At least 90% of administrators in a representative usability exercise can distinguish credential, permission and connectivity failures without a support ticket.
- **SC-006** — Every approved fixture for external import can restore on its compatible destination. All digest mismatch, revoked authorization and destination policy rejection fixtures fail without starting the workload.

## Assumptions

- Alpha keeps the ContainerCheckpoint name, uses opt-in per Job independent of podFailurePolicy, starts interrupted downloads over, and leaves explicit established TCP connection repair controls out of scope.
- G5 and FR-4 govern the FR-5 conflict. Never applies to Migration in the new feature. Cluster operators must restrict legacy node access separately where the same guarantee is required across legacy entry points.
- Restore policy and artifact authorization take precedence over the PRD's unconditional archive settings and Pod-create-only permission model. A source-owner grant can cover controller-created replicas without requiring the submitting person to create each Pod. View grants metadata access alone by default. Diagnostics expose sanitized excerpts and registry requests follow operator-defined destinations.
- Faithfulness requires compatible runtime, host, base image and mount layout. Existing process memory remains as captured and may include old environment values or sensitive data. Destination environment is supplied for runtime setup. Volume bytes remain external.
- Forensic purpose requires responder or operator authorization. Holds can only move later. Registry administrators and direct registry deletion are outside the feature's control. Forensic stores must support the requested retention and prevent out-of-band alteration or removal for that period.
- Import registers authorized existing artifacts without acquiring ownership of independently managed copies. Feature-managed archives are eligible for deletion only after their last live reference. An import leaves missing optional summary fields unset.
- The warm readiness and registry troubleshooting targets are Alpha acceptance assumptions based on partner examples. Migration requires a supported notice path and time to upload. An unsuccessful checkpoint does not extend the node's termination deadline.

# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore` (not created in this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`). Target: KEP Alpha in v1.39, feature gate `ContainerCheckpointAPI`, off by default, requires the existing `ContainerCheckpoint` kubelet gate."

## User Scenarios & Testing *(mandatory)*

Personas are those defined in the PRD: namespace developer (`edit`), namespace admin (`admin`), viewer (`view`), cluster operator, security responder (`checkpoint-responder`), and workload controllers.

### User Story 1 - Capture a running container and restore it into a new Pod (Priority: P1)

A namespace developer takes a checkpoint of a warmed container in their own namespace, without any node access, and later starts a new Pod that resumes from that checkpoint instead of starting cold. This is the core warm-start value: Talon's match servers take 6–9 minutes to warm and restore in about 14 seconds.

**Why this priority**: Capture and restore together are the minimum useful product. Either alone delivers no value to the warm-start use case, and everything else (stores, forensics, migration) builds on them.

**Independent Test**: In one namespace, create a checkpoint of a running container using only namespace-scoped permissions, wait for it to reach `Completed`, then create a Pod that references it. The new container reaches ready without running its normal startup work, and its process state matches the captured one.

**Acceptance Scenarios**:

1. **Given** a Running Pod with container `server` in namespace `match-staging` and a default store configured, **When** a developer with `edit` in that namespace creates a checkpoint of `server`, **Then** the checkpoint moves through `Pending` and `Capturing` to `Completed`, with the node name, capture time, archive reference, digest and size recorded.
2. **Given** a `Completed` checkpoint, **When** the developer creates a Pod with a container that references it, **Then** the container starts from the checkpoint and not from the image entrypoint, and the Pod becomes ready.
3. **Given** a `Completed` checkpoint, **When** capture happens with the default `Diagnostic` purpose, **Then** the source container keeps running afterwards.
4. **Given** a Pod that is not `Running`, or a container name that does not exist in the Pod, **When** a checkpoint is requested, **Then** the checkpoint fails immediately with a message naming the Pod, the container and the current Pod phase or the list of valid container names.

---

### User Story 2 - Faithful restore of runtime identity and settings (Priority: P1)

A restored container runs with the same user, groups, capabilities, security profiles and mounts that it had when captured, so the application needs no checkpoint awareness and the restore does not silently change its security posture.

**Why this priority**: Restore that changes identity or runtime settings either fails or weakens security. This is a correctness requirement for every restore, so it is P1 alongside capture and restore.

**Independent Test**: Capture a container running as a non-root user with dropped capabilities and a specific seccomp profile. Restore it into a Pod whose `securityContext` differs. Verify the restored process reports the captured identity and settings, and that a `RestoreSettingsDiffer` event appears on the Pod.

**Acceptance Scenarios**:

1. **Given** a checkpoint captured from a container running as user 1000 with specific capabilities, **When** a Pod restores it, **Then** the restored process runs as user 1000 with the same capabilities, seccomp and AppArmor profiles, and mounts as at capture.
2. **Given** a restoring container whose `securityContext` differs from the archive, **When** the Pod starts, **Then** the archive's settings are applied, the Pod emits a `RestoreSettingsDiffer` event, and the Pod continues to start.
3. **Given** a restoring Pod that supplies its own environment variables, volumes and ServiceAccount token, **When** the container restores, **Then** those values come from the restoring Pod's spec, not from the archive.
4. **Given** a checkpoint whose archive cannot be restored on the target node (for example, a missing checkpoint/restore plugin or a runtime mismatch), **When** the Pod starts, **Then** the container fails with reason `RestoreFailed` and the Pod does not start a cold container in its place.

---

### User Story 3 - Opt-out workloads are never captured (Priority: P1)

A key-management team marks its HSM-proxy Pods so that no checkpoint can be taken of them, by the owning team, by a security responder, or by any controller. This is a hard compliance line.

**Why this priority**: It is a stated compliance requirement and a gate on whether capture can be enabled for regulated workloads at all. Violating it is a compliance failure, not a degraded experience.

**Independent Test**: Annotate a Pod with the opt-out annotation. Request checkpoints for it with each purpose (`Diagnostic`, `Forensic`, `Migration`) from a developer, a responder and a controller. Verify every request fails with reason `PolicyNever` and that no archive is written to any store.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** any user or controller requests a checkpoint of any of its containers with any purpose, **Then** the checkpoint fails with reason `PolicyNever` and no archive is created or uploaded.
2. **Given** a Pod with the opt-out annotation that is being evicted through the Job preemption path, **When** the preemption hook runs, **Then** no checkpoint is created for it and the eviction proceeds without a checkpoint.
3. **Given** a Pod with the opt-out annotation, **When** the annotation is removed later, **Then** new checkpoints are allowed from that point on; previously refused requests are not retried automatically.

---

### User Story 4 - Bring your own registry with self-service diagnostics (Priority: P2)

A team lead creates a namespace `CheckpointStore` pointing at the team's own registry project. The store reports whether it is usable and, when it is not, says exactly why, so the team can fix the robot account or the network route without opening a support ticket.

**Why this priority**: Teams pay for their own storage and Larkspur reports that 38% of registry-integration tickets were self-fixable misconfigurations. The default store (User Story 1) works without this, so this is P2.

**Independent Test**: Create a store with deliberately wrong credentials. Within 60 seconds, the store shows `Ready=False` with the failing URL, the HTTP status and the first part of the registry's response body. Correct the credentials; within 60 seconds the store shows `Ready=True`. Then capture a checkpoint into the store and verify it completes.

**Acceptance Scenarios**:

1. **Given** a namespace `CheckpointStore` with valid credentials, **When** it is created, **Then** within 60 seconds its `Ready` condition is `True`.
2. **Given** a store whose registry returns `401` and whose token endpoint returns `403`, **When** the store is probed, **Then** `Ready` is `False` with reason `AuthFailed` and a message that names both URLs, both HTTP statuses, and up to the first 1 KiB of the response body.
3. **Given** a store whose endpoint cannot be reached or whose TLS certificate is not trusted, **When** the store is probed, **Then** `Ready` is `False` with a reason that distinguishes unreachable from TLS failure, and the message names the URL and the underlying error.
4. **Given** a store whose registry redirects `/v2/` to a regional host, **When** the store is probed, **Then** the redirect is followed and the store can become `Ready`.
5. **Given** a checkpoint that references a store that is not `Ready`, **When** the checkpoint is requested, **Then** the checkpoint fails with reason `StoreNotReady` that names the store and includes the store's current failure message.

---

### User Story 5 - Forensic capture with retention and no node access (Priority: P2)

A security responder, who has no node access and no cluster-admin rights, freezes the exact state of a suspected compromised container, keeps it for the retention period the security team sets, and downloads it into an analysis sandbox.

**Why this priority**: It addresses the Meridian time-to-preserve problem (median 52 minutes, dominated by waiting for node access) and is a regulated requirement, but it depends on capture, storage and download working first.

**Independent Test**: As a user bound to `checkpoint-responder` only, create a forensic checkpoint of a container in a namespace where the responder has no other rights, with a 400-day retention. Verify the checkpoint carries the hold, cannot be deleted before its retention ends, and that the archive can be downloaded with a digest that matches the recorded digest.

**Acceptance Scenarios**:

1. **Given** a responder bound to `checkpoint-responder`, **When** they create a `Forensic` checkpoint of a container in any namespace, **Then** the checkpoint is created in that Pod's namespace and does not require node access.
2. **Given** a `Forensic` checkpoint created without an explicit retention, **When** it is created, **Then** its retention ends 90 days after capture time.
3. **Given** a `Forensic` checkpoint with retention set to 400 days, **When** a user tries to delete it before the retention end, **Then** deletion does not complete and the checkpoint and its archive remain.
4. **Given** a `Forensic` checkpoint, **When** a responder extends its retention, **Then** the extension is accepted; **When** anyone tries to shorten it, **Then** the request is rejected.
5. **Given** a `Forensic` checkpoint, **When** its archive is downloaded and its digest checked, **Then** the digest matches the recorded digest, and the archive is unchanged for the whole retention period.

---

### User Story 6 - Download an archive without node access (Priority: P2)

A viewer or responder downloads a checkpoint archive to debug a crash or to hand to analysis tooling, without SSH to the node and without copying files by hand.

**Why this priority**: It replaces the SSH-and-copy step that dominated forensic response time. It is needed for Meridian's sandbox workflow, so it sits at P2 alongside forensics.

**Independent Test**: As a viewer in a namespace, download a `Completed` checkpoint's archive through the API. Verify that the bytes match the recorded digest and that the same user cannot modify or delete the checkpoint.

**Acceptance Scenarios**:

1. **Given** a viewer with `view` in a namespace, **When** they download the archive of a checkpoint in that namespace, **Then** the archive streams through the API and matches the recorded digest.
2. **Given** a viewer, **When** they attempt to create, update or delete a checkpoint or a store, **Then** the request is rejected.
3. **Given** a checkpoint whose archive is not yet `Completed`, **When** a download is requested, **Then** the request fails with a message stating the current phase.

---

### User Story 7 - Import a checkpoint produced elsewhere (Priority: P3)

A research team produces a warm checkpoint of a large model server in CI with the container runtime's own checkpoint tooling, pushes it to their registry, registers it in the cluster, and restores it into their inference Deployment.

**Why this priority**: It is Corvid's main cross-cluster workflow, but it extends the core capture and restore path and does not block the warm-start or forensics stories.

**Independent Test**: Push an archive produced outside the cluster to a namespace store. Create a checkpoint that imports it by reference. Verify it reaches `Completed` with archive details and a runtime summary filled in without any capture happening, then restore a Pod from it.

**Acceptance Scenarios**:

1. **Given** a valid archive in a store, **When** a checkpoint imports it by reference, **Then** no capture occurs, the checkpoint reaches `Completed`, and its archive reference, digest, size and summary (image, runtime, process count) are filled in.
2. **Given** an import reference that does not exist or is not a checkpoint archive, **When** it is requested, **Then** the checkpoint fails with reason `ArchiveNotFound` or `InvalidArchive` and a message naming the reference.
3. **Given** an archive produced by a different cluster, **When** it is imported, **Then** it is accepted as long as it was produced by a supported container runtime version.

---

### User Story 8 - Migrate a preemptible workload on spot reclaim (Priority: P3)

A training Job running on a spot node receives a termination notice. The Job controller takes a `Migration` checkpoint of the trainer, the Pod is evicted, and the replacement Pod restores from that checkpoint on another node.

**Why this priority**: It is Corvid's headline use case, but it depends on capture, restore, stores and Job controller integration all being in place. Job controller behavior is opt-in for Alpha (see Assumptions).

**Independent Test**: Run a Job whose Pod is opted in to migration. Simulate a termination notice on its node. Verify a `Migration` checkpoint completes, the container stops after upload, the replacement Pod restores on a different node, and the trainer's progress continues from the checkpoint.

**Acceptance Scenarios**:

1. **Given** a Job opted in to migration on a node that receives a termination notice, **When** the preemption hook runs, **Then** a `Migration` checkpoint is captured, the container stops after upload, and the Pod is evicted.
2. **Given** a `Migration` checkpoint of a Pod whose workload is not opted in, **When** a user requests it, **Then** the checkpoint is allowed only if the Pod is not annotated `checkpoint.k8s.io/policy: Never`.
3. **Given** a replacement Pod that references the migration checkpoint, **When** it is scheduled on another node, **Then** it restores on that node and the checkpoint archive is fetched there.

---

### Edge Cases

- **Pod deleted or container exits during capture**: the checkpoint moves to `Failed` with reason `PodGone` or `ContainerExited`. No partial archive is recorded as `Completed`.
- **Node becomes unreachable during `Capturing`**: after 10 minutes without progress, the checkpoint moves to `Failed` with reason `NodeUnavailable`. A later retry creates a new checkpoint object.
- **Archive exceeds the configured maximum size (default 64 GiB)**: the upload is stopped and the checkpoint fails with reason `ArchiveTooLarge`, naming the size and the limit.
- **Many restores from one checkpoint** (for example, 40 replicas): all of them succeed, and the archive is fetched at most once per node per digest.
- **Checkpoint deleted before a dependent Pod starts**: a Pod that has not yet started restoring fails with reason `CheckpointNotFound`. A Pod already restoring is not affected.
- **Store credentials Secret deleted or edited while captures are in flight**: the store's `Ready` condition becomes `False` on the next probe. Captures already uploading finish or fail with a message naming the store; no credentials appear in status, events or logs.
- **Store reference points to another namespace's store**: rejected at creation. A checkpoint may reference only its own namespace's store or the default cluster store.
- **Two default cluster stores**: the second `ClusterCheckpointStore` marked `default: true` is rejected with a message naming the current default.
- **Namespace containing a `Forensic` checkpoint under hold is deleted**: the namespace stays in `Terminating` until the hold ends. This is a deliberate consequence of G6 (see Assumptions).
- **Restore into a Pod with a container name absent from the checkpoint**: the restore reference is per container, so each restoring container is matched to its own checkpoint reference; a mismatch fails at Pod validation.
- **Feature gate disabled**: the new types are not served, `restoreFrom` is rejected at validation, and the existing node checkpoint endpoint behaves exactly as today.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001**: A user with permission to create checkpoints in a namespace MUST be able to checkpoint a named container of a Pod in that same namespace, without node access and without any node-level permission. (PRD FR-1, G1, G7)
- **FR-002**: A checkpoint request MUST be rejected with a specific reason when the Pod is not `Running` or the container is not found in regular, init or ephemeral containers. The message MUST name the Pod, the container and the valid container names or current phase. (PRD FR-1)
- **FR-003**: By default, capture MUST be non-disruptive: the container keeps running after the checkpoint is stored. (PRD FR-3)
- **FR-004**: A `Migration` checkpoint MUST stop the container after the archive is stored, so the Pod can be evicted. (PRD FR-3)
- **FR-005**: A Pod annotated `checkpoint.k8s.io/policy: Never` MUST never be captured, for any purpose and by any requester or controller, including `Migration`. The request MUST fail with reason `PolicyNever` and no archive is written. (PRD FR-4, G5; resolves PRD FR-5 conflict, see Assumptions)
- **FR-006**: At most one capture MUST be in progress per container. Further requests for that container MUST wait in `Pending` until the in-flight capture finishes. (PRD FR-6)
- **FR-007**: A checkpoint MUST be stored in the store named by its store reference, or in the default cluster store when no reference is given. If the chosen store is not `Ready`, the checkpoint MUST fail with reason `StoreNotReady`, not fall back to another store. (PRD FR-2, FR-9)
- **FR-008**: A checkpoint MUST report phases `Pending`, `Capturing`, `Uploading`, `Completed` and `Failed`. It MUST reach `Completed` only after the archive is stored and its digest is recorded. (PRD §4.1, §7.2)
- **FR-009**: A failed capture MUST NOT leave a usable partial archive recorded against the checkpoint, and MUST report a reason and a message. No copy of the archive MAY remain on the node after the upload attempt ends. (PRD §7.2)
- **FR-010**: A capture whose archive exceeds the configured maximum size MUST fail with reason `ArchiveTooLarge` and the message MUST state the size and the limit. (PRD §9)

**Import**

- **FR-011**: A checkpoint MAY be created from an archive that already exists in a store, identified by reference. Import MUST NOT capture anything; it MUST read the archive's details and fill in the archive reference, digest, size and runtime summary before reaching `Completed`. (PRD FR-7)
- **FR-012**: Import MUST accept archives produced by any container runtime version that supports checkpointing (containerd 2.0 or later, CRI-O 1.25 or later), whether or not this cluster produced them. (PRD FR-8)
- **FR-013**: An import whose reference does not exist MUST fail with reason `ArchiveNotFound`; one that is not a valid checkpoint archive MUST fail with reason `InvalidArchive`. Both messages MUST name the reference. (PRD FR-7)

**Stores**

- **FR-014**: Namespace admins MUST be able to create, update and delete `CheckpointStore` objects in their namespace. A checkpoint MAY reference only a store in its own namespace or the default cluster store. (PRD FR-9)
- **FR-015**: Only cluster operators MUST be able to create, update or delete `ClusterCheckpointStore` objects. Exactly one may be marked `default: true`; creating or marking a second one MUST be rejected with a message naming the current default. (PRD §4.2, §8)
- **FR-016**: A namespace store MUST authenticate using the Secret named in its credentials reference, read from the store's namespace. The default store MUST use node-level credentials supplied by the operator. Tenants MUST never be able to read default-store credentials. (PRD FR-10, §7.5)
- **FR-017**: Credential values MUST NOT appear in store status, events, checkpoint status, or logs. (PRD §7.5; security)
- **FR-018**: Every store MUST be probed when it is created and at least every 60 seconds afterwards. The probe MUST follow the standard registry authentication flow and then confirm that the configured repository is writable. (PRD FR-11, §7.4)
- **FR-019**: The probe MUST follow redirects, MUST trust a custom CA bundle when one is set and system roots otherwise, and MUST time out after 10 seconds. (PRD §7.4)
- **FR-020**: The store's `Ready` condition MUST be `True` when the probe succeeds. When it fails, `Ready` MUST be `False` with a reason that distinguishes at least authentication failure, unreachable endpoint, TLS trust failure and repository not writable. (PRD FR-11, FR-12)
- **FR-021**: The failure message MUST include the URL that failed, the HTTP status when one was received, and the first 1 KiB of the response body, so a team can tell a wrong credential from an SSO login page or a proxy error without contacting the platform team. (PRD FR-12, Larkspur)

**Restore**

- **FR-022**: A container in a Pod MAY declare a restore reference naming a checkpoint and, optionally, a namespace (defaulting to the Pod's namespace). The reference MUST be valid in Pod templates so that controllers can create replicas that restore. (PRD §4.3)
- **FR-023**: A restoring container MUST start from the referenced checkpoint instead of the image's entrypoint. The container image MUST still be specified; it supplies the base root filesystem. (PRD §4.3, FR-13)
- **FR-024**: If the referenced checkpoint is not `Completed`, the Pod MUST stay in `ContainerCreating` with reason `CheckpointNotReady` and start automatically once the checkpoint completes. If the referenced checkpoint does not exist, the Pod MUST stay in `ContainerCreating` with reason `CheckpointNotFound`. (PRD FR-13; not-found reason is an added decision, see Assumptions)
- **FR-025**: A restore reference MAY name a checkpoint in another namespace. Authorization for restore MUST be the same as for creating the Pod; no separate check is added. (PRD FR-14, G2; see Assumptions for the risk this carries)
- **FR-026**: The restored process MUST run with the user and groups, capabilities, seccomp and AppArmor profiles, and mounts recorded in the archive. (PRD FR-16, G4)
- **FR-027**: When the restoring container's security settings differ from the archive, the archive's settings MUST be applied, a `RestoreSettingsDiffer` event MUST be emitted on the Pod, and the Pod MUST continue to start. (PRD FR-16)
- **FR-028**: Environment variables, volumes and the ServiceAccount token MUST come from the restoring Pod's spec, as for any Pod. (PRD FR-17)
- **FR-029**: If restore fails for any reason, the container MUST fail with reason `RestoreFailed`. The system MUST NOT start a cold container from the image in its place. (PRD FR-18)
- **FR-030**: The archive MUST be fetched once per node per digest and reused for later restores on that node. (PRD FR-15)
- **FR-031**: A node MUST be able to read only checkpoints assigned to it for capture and checkpoints referenced by Pods scheduled to it for restore. (PRD §7.1, security)

**Forensics & retention**

- **FR-032**: A user bound to the `checkpoint-responder` role MUST be able to create `Forensic` checkpoints of containers in any namespace, with no node access and no cluster-admin rights. (PRD §8, G7)
- **FR-033**: A `Forensic` checkpoint MUST carry a retention end time, defaulting to 90 days after capture and overridable at creation. It MUST carry a deletion hold that prevents removal until the retention end has passed. (PRD FR-20)
- **FR-034**: The retention end of a `Forensic` checkpoint MAY be extended by a user with update rights, but MUST NOT be shortened by anyone. (PRD FR-23; see Assumptions)
- **FR-035**: The archive of a `Forensic` checkpoint MUST NOT be modified or replaced during its retention period, and its digest MUST remain the recorded digest. (G6)
- **FR-036**: A non-forensic checkpoint MUST be deleted after its time-to-live from completion (default 7 days). The time-to-live MAY be changed after creation. (PRD FR-21, FR-23)
- **FR-037**: Deleting a checkpoint MUST delete its archive from the store. If the archive cannot be deleted, the checkpoint MUST remain with a reason explaining why, so no archive is orphaned. (PRD FR-22)
- **FR-038**: After creation, a checkpoint's specification MUST be immutable except for its time-to-live and retention end. (PRD FR-23)

**Download**

- **FR-039**: Users with read access to a checkpoint's archive MUST be able to download the archive through the API. The download MUST use the same store credentials that the system already uses for restore and capture. (PRD FR-24)
- **FR-040**: A download of an archive that is not `Completed` MUST fail with a message stating the current phase. (PRD §6.6)
- **FR-041**: The command-line tool MUST provide capture, forensic capture, migration capture, and download. Download MUST verify the archive digest against the recorded digest and fail if they differ. (PRD FR-25, §7.1)

**Permissions & rollout**

- **FR-042**: The `view` role MUST be able to read checkpoints and stores and download archives, but MUST NOT be able to change anything. The `edit` role MUST be able to create, update and delete checkpoints and read stores, but not change stores. The `admin` role MUST be able to manage stores. (PRD §8)
- **FR-043**: `checkpoint-responder` MUST be a cluster-wide role granting the create, read, list, watch and update rights on checkpoints, read on their archives, and read on Pods, in all namespaces. (PRD §8)
- **FR-044**: The feature MUST be off by default, behind the `ContainerCheckpointAPI` gate, and MUST require the existing `ContainerCheckpoint` gate. With the gate off, no new behavior is visible, and the existing node checkpoint endpoint keeps its current authorization. (PRD §9, G7)
- **FR-045**: Events and metrics MUST be emitted as listed in PRD §10. Create, update, delete and archive-read requests MUST appear in the API audit log. (PRD §10)

**Migration trigger**

- **FR-046**: The Job controller's preemption hook MUST be able to request `Migration` checkpoints of Pods belonging to Jobs that have opted in. It MUST NOT request them for Pods annotated `checkpoint.k8s.io/policy: Never`. (PRD FR-5, FR-5 conflict resolved; see Assumptions)

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint**: A captured or imported container state. Belongs to the namespace of the Pod it captured. Holds the source (a Pod container or an imported archive reference), the store reference, the purpose (`Diagnostic`, `Migration`, `Forensic`), the time-to-live or retention end, and the status (phase, node, capture time, archive details, runtime summary, conditions).
- **Archive**: The stored artifact of one checkpoint: process state, root filesystem changes, the container's runtime configuration at capture, and its log. Identified by a digest and size. Immutable once recorded.
- **CheckpointStore**: A namespaced registry location and credential reference used to hold archives for one namespace. Its status reports readiness and the reason when it is not ready.
- **ClusterCheckpointStore**: The cluster-wide equivalent, managed by cluster operators. Exactly one may be the default.
- **Restore reference**: The optional per-container reference in a Pod (checkpoint name and optional namespace) that makes the container start from an archive.
- **Policy annotation**: `checkpoint.k8s.io/policy: Never` on a Pod. Its presence blocks all captures of that Pod.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A warmed reference workload restored from a completed checkpoint reaches ready in under 30 seconds, measured from the moment the restoring Pod is created, in at least 95% of trials.
- **SC-002**: A namespace developer can complete a capture and a restore in their own namespace without any cluster-level or node-level permission, in 100% of acceptance trials.
- **SC-003**: Captures of Pods annotated for opt-out are refused in 100% of trials across all purposes and all requester types (developer, responder, controller).
- **SC-004**: Store misconfigurations (wrong credentials, unreachable endpoint, untrusted certificate, non-writable repository) are visible on the store within 60 seconds in 100% of trials.
- **SC-005**: A store operator who sees a failing store can identify the cause from the status message alone in at least 90% of scripted failure cases, without contacting the platform team.
- **SC-006**: From an alert to a preserved forensic capture takes under 5 minutes, with no node access, for the reference forensic scenario. The baseline is a median of 52 minutes.
- **SC-007**: A restored container reports the same user, groups, capabilities, security profiles and mounts as the captured one in 100% of restore trials.
- **SC-008**: A `Forensic` checkpoint cannot be deleted before its retention end in 100% of trials, and its archive digest is unchanged for the full retention period in 100% of trials.
- **SC-009**: Deleting a checkpoint leaves zero archives behind in the store in 100% of trials.
- **SC-010**: With the feature gate off, existing node checkpoint behavior and authorization are unchanged in 100% of regression runs.
- **SC-011**: Archive downloads match the recorded digest in 100% of trials, and downloads fail loudly when the digest differs.

## Assumptions

The following decisions were made without clarification, because no one was available to answer. Each one is a reasonable default taken from the PRD and its stated goals. Where the PRD is internally inconsistent, the decision that protects the stated goals (G5, G6, G7) is chosen.

**Scope**

- Alpha scope is the PRD's Alpha scope. Out of scope for this feature: live migration with zero downtime (N1), checkpointing of volume contents (N2), cross-cluster store sharing (N3), encryption of archives at rest (N4) and GPU device-memory checkpointing beyond what the runtime already supports (N5).
- Existing kubelet `nodes/checkpoint` endpoint is not changed (PRD §9).
- Imports and captures are per-container; a Pod with several containers is checkpointed one container at a time.

**Decisions that resolve PRD inconsistencies**

- **Opt-out wins over migration.** PRD FR-5 exempts `Migration` captures from the opt-out policy, while G5 says opted-out workloads are never captured by any controller, and Meridian's requirement is a hard line. The spec follows G5: `Never` blocks every capture. The consequence is that a Job preemption on an opted-out Pod is evicted without a checkpoint. This needs confirmation from the sig-node and sig-apps liaisons.
- **Retention can only be extended.** PRD FR-23 allows `retainUntil` to be changed so "a responder can extend a hold". This spec allows extension only. Shortening a forensic retention would break G6.

**Decisions on PRD open questions**

- **Download resume (PRD Q1):** Alpha does not add resumable downloads. Downloads are a single stream through the API. Large archives (50+ GiB) can be fetched with standard OCI tooling directly from the store, using the same credentials, as a fallback.
- **Job preemption default (PRD Q2):** The Job preemption hook is opt-in per Job for Alpha, not on by default for Jobs with `podFailurePolicy`. Opting in is a Job-level setting.
- **TCP connection state (PRD Q3):** Preserving established TCP connections is left out of Alpha. Restored processes with live TCP connections may find them reset. Documented as a known limitation.
- **Naming (PRD Q4):** The name `ContainerCheckpoint` is kept, as fixed in the PRD. The collision concern with the kubelet's internal checkpoint manager is an implementation detail and is not a user-facing requirement.

**Decisions where the PRD is silent**

- **Store unavailable at capture time:** the capture fails (FR-007) rather than waiting or choosing another store.
- **Node unreachable during capture:** the checkpoint fails after 10 minutes without progress (Edge Cases).
- **Missing checkpoint on restore:** the Pod waits with `CheckpointNotFound` rather than starting cold (FR-024).
- **Maximum archive size:** 64 GiB default, configurable (PRD §9).
- **Default time-to-live and retention:** 7 days and 90 days as in the PRD. Both configurable.
- **Store probe frequency:** every 60 seconds, as in the PRD.

**Risks flagged for the security review (not changed by this spec)**

- **Cross-namespace restore (FR-025):** whoever can create a Pod can restore any checkpoint whose name they know, in any namespace, which gives them the archive's process memory and runtime state. This is the PRD's deliberate choice (FR-14). It is kept as written, but sig-auth should confirm it before the design is accepted.
- **Viewer download of archives (FR-039, FR-042):** viewers can download archives, which contain process memory. This follows the PRD's aggregation with `pods/log`. Its consequences for regulated workloads should be reviewed with the security team.
- **Forensic holds and namespace deletion:** a namespace with a forensic checkpoint under hold cannot finish terminating until the hold ends (Edge Cases). This is intended by G6 but needs an operator runbook.

**Dependencies**

- Container runtimes that support checkpoint and restore (containerd 2.0 or later, CRI-O 1.25 or later) with the checkpoint/restore plugin available on nodes that will run restores.
- An OCI-compatible registry reachable from nodes and from the API server, for each store.
- The existing `ContainerCheckpoint` kubelet gate, already on by default.
- Operator-provided kubelet credential provider configuration for the default store's host.

# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local `/checkpoint` endpoint into a first-class, namespaced Kubernetes API: teams capture a running container, store the archive in an OCI registry, and restore it into a new Pod, for warm starts, moving preemptible jobs, promoting a warmed workload between environments, and security forensics, without anyone needing node access. Alpha in v1.39 behind feature gate `ContainerCheckpointAPI`."

PRD requirement numbers are cited as "PRD FR-n" / "PRD G-n" / "PRD §n". Where this specification deliberately differs from the PRD, the requirement is marked **(differs from PRD)** and the reason is recorded under Assumptions → Deviations from the PRD.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container and download it, without node access (Priority: P1)

A namespace developer asks the cluster to checkpoint one container of a running Pod in their namespace. The cluster captures it without disturbing the workload, stores the archive in the cluster's default store, and shows progress and the result on a checkpoint object. The developer downloads the archive through the cluster API and checks its integrity. Nobody logs in to a node or holds node-level permissions.

**Why this priority**: Everything else (restore, forensics, migration, import) builds on a checkpoint object and a stored archive. On its own it already replaces "ask a cluster admin to SSH to the node".

**Independent Test**: With only the `edit` role in one namespace, request a checkpoint of a running container, watch it reach `Completed`, download the archive and confirm its digest matches the one reported, while the container keeps serving.

**Acceptance Scenarios**:

1. **Given** a running Pod and a user with `edit` in its namespace and no node permissions, **When** the user requests a checkpoint of one of its containers, **Then** the checkpoint reaches `Completed`, reports the node, capture time, archive location, digest and size, and the container is still running.
2. **Given** a `Completed` checkpoint, **When** a user with `edit` downloads it, **Then** the file's digest equals the reported digest.
3. **Given** a `Completed` checkpoint, **When** a user with only `view` tries to download it, **Then** the download is refused, while the checkpoint's metadata remains visible to them.
4. **Given** a Pod that is not running, or a container name that does not exist in it, **When** a checkpoint is requested, **Then** the checkpoint ends `Failed` with a reason naming the problem, and nothing is stored.
5. **Given** a capture is in progress for a container, **When** a second checkpoint of the same container is requested, **Then** the second waits in `Pending` until the first finishes.
6. **Given** a capture that fails during upload, **When** it ends, **Then** no copy of the archive remains on the node.

---

### User Story 2 - Opt a workload out of checkpointing (Priority: P1)

A team running key-management workloads marks its Pods as never-checkpoint. From then on no request — from the team itself, a security responder, or a workload controller, for any purpose — captures those Pods.

**Why this priority**: A checkpoint is a copy of process memory. Capture must not ship without a dependable way to exclude workloads whose memory must never leave the process; for one design partner this is an audit hard line.

**Independent Test**: Mark a Pod `checkpoint.k8s.io/policy: Never`, then request Diagnostic, Forensic and Migration checkpoints as a developer, a responder and a controller; all fail with `PolicyNever`, nothing is written anywhere, and the container keeps running.

**Acceptance Scenarios**:

1. **Given** a Pod marked never-checkpoint, **When** a Diagnostic checkpoint is requested by a namespace developer, **Then** it fails with reason `PolicyNever` and no archive exists on the node or in any store.
2. **Given** the same Pod, **When** a responder requests a Forensic checkpoint, **Then** the result is the same.
3. **Given** the same Pod, **When** a Migration checkpoint is requested (by a user or by the Job preemption hook), **Then** the result is the same and the container is not stopped by the checkpoint request.
4. **Given** a running Pod marked never-checkpoint, **When** anyone tries to remove or change the marking on that Pod, **Then** the change is refused.

---

### User Story 3 - Restore a warm checkpoint into new Pods, including in another namespace (Priority: P2)

A developer warms a slow-starting server in staging and checkpoints it. The staging team shares that checkpoint with the production namespace. The release pipeline points the production Deployment's Pod template at the checkpoint; each new replica resumes from the warm state instead of starting cold.

**Why this priority**: Restore is the reason most partners want the feature (minutes of warm-up reduced to seconds). It depends on Story 1.

**Independent Test**: Checkpoint a warmed container, create a workload whose template restores from it, and confirm replicas become ready from the captured state; repeat from a second namespace before and after the checkpoint is shared with it.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint and a Pod in the same namespace whose container restores from it and declares the same security settings as the captured container, **When** the Pod starts, **Then** the container resumes from the captured state and a `Restored` event is recorded.
2. **Given** a checkpoint in namespace A that has been shared with namespace B, **When** a Deployment in B creates Pods restoring from it, **Then** every replica restores.
3. **Given** a checkpoint in namespace A that has not been shared with namespace B, **When** a Pod in B references it, **Then** the Pod does not start, shows reason `CheckpointNotShared`, and no archive content is delivered for that Pod.
4. **Given** a Pod whose declared security settings differ from those recorded in the archive (for example the archive was captured from a privileged or root container and the Pod declares neither), **When** the Pod starts, **Then** the container fails with reason `RestoreSettingsMismatch` naming the differing settings, and nothing from the archive runs.
5. **Given** a referenced checkpoint that is not yet `Completed`, **When** the Pod is scheduled, **Then** it waits with reason `CheckpointNotReady` and starts once the checkpoint completes.
6. **Given** a node whose runtime cannot restore the archive, **When** restore is attempted, **Then** the container fails with `RestoreFailed` and is not cold-started instead.

---

### User Story 4 - Bring your own registry and see why it does not work (Priority: P2)

A team lead registers the team's own registry project as a checkpoint store in their namespace. Within a minute the store shows whether the cluster can reach it, authenticate and push, and if not, what failed, clearly enough to fix without a support ticket.

**Why this priority**: Large-archive tenants pay for their own storage, and registry misconfiguration is the dominant support cost for comparable integrations.

**Independent Test**: Create stores with a wrong password, an untrusted certificate, a wrong repository and an unreachable host; each shows a distinct, actionable not-ready status within a minute, and turns ready after the fix without recreating it.

**Acceptance Scenarios**:

1. **Given** a store whose credentials the registry rejects, **When** it is created, **Then** within 60 seconds it shows `Ready=False`, reason `AuthFailed`, the URL that failed, the HTTP status and the registry's own error text.
2. **Given** that store, **When** the credentials are fixed, **Then** it shows `Ready=True` within 60 seconds.
3. **Given** a store whose endpoint answers with something that is not a registry (an SSO login page, a proxy error page), **When** it is probed, **Then** the status says so (URL, HTTP status, kind of response) without reproducing the page content.
4. **Given** a store whose endpoint, redirect target or token service resolves to an address inside the cluster's control plane, a loopback or link-local address, or another operator-blocked destination, **When** it is probed, **Then** no request is sent there and the status shows reason `EndpointNotAllowed`.
5. **Given** a ready namespace store, **When** a checkpoint names it, **Then** the archive is stored there using the store's credentials.

---

### User Story 5 - Forensic capture with a retention hold (Priority: P3)

A security responder, with no node access and no cluster-admin rights, freezes the state of a suspect container in any namespace with one command and a retention period. The capture is kept, unchanged, until the retention period ends, regardless of what the namespace's own users do, and the security team downloads it for analysis.

**Why this priority**: High value for regulated users, but it is an extension of capture and download with additional access and retention rules.

**Independent Test**: As a responder, forensically capture a container in a namespace where the responder has no other rights; then, as that namespace's admin, try to delete the checkpoint, shorten its retention and remove its hold — all refused — and confirm the responder can still download a digest-identical archive.

**Acceptance Scenarios**:

1. **Given** a responder and a running Pod in any namespace, **When** they request a forensic checkpoint with a 400-day retention, **Then** a checkpoint is created in the Pod's namespace, held until 400 days after capture, stored in the cluster default store.
2. **Given** no retention is specified, **When** a forensic checkpoint is created, **Then** it is held for 90 days after capture.
3. **Given** a held forensic checkpoint, **When** a namespace admin or developer tries to delete it, shorten its retention or remove its hold, **Then** the checkpoint and archive remain intact.
4. **Given** a held forensic checkpoint, **When** a responder extends the retention, **Then** the later date applies.
5. **Given** a user with `edit` but without forensic permission, **When** they request a forensic checkpoint, **Then** it is refused.
6. **Given** the retention date has passed, **When** the checkpoint is deleted, **Then** it and its archive are removed normally.

---

### User Story 6 - Import a checkpoint produced elsewhere (Priority: P3)

A team builds warm checkpoints in CI or in another cluster and pushes them to its registry. It registers an archive as a checkpoint in its namespace and restores from it like any other.

**Why this priority**: Needed for the cross-cluster workflow, but it depends on namespace stores and restore.

**Independent Test**: Push a runtime-produced archive to a namespace store, register it by digest, see it `Completed` and marked imported, and restore a Pod from it.

**Acceptance Scenarios**:

1. **Given** an archive in the team's namespace store, **When** it is registered by digest, **Then** the checkpoint becomes `Completed` with archive location, digest, size and summary filled in, is marked as imported, and no capture happens.
2. **Given** an import whose reference points outside the named store's registry and repository, or is not pinned by digest, **When** it is created, **Then** it is rejected.
3. **Given** an imported archive recording more privilege than the restoring Pod declares, **When** a Pod restores from it, **Then** Story 3 scenario 4 applies.
4. **Given** an imported checkpoint, **When** it is deleted, **Then** the registration is removed and the archive in the registry is left in place.

---

### User Story 7 - Move a preempted job to another node (Priority: P4)

A training Job that has opted in is running on a spot node that receives a termination notice. The Job's preemption handling takes a Migration checkpoint, the container stops once the archive is safely stored, the Pod is evicted, and the replacement Pod resumes from the checkpoint on another node.

**Why this priority**: Large measured savings, but it needs capture, restore and controller integration, and is the latest milestone.

**Independent Test**: Run an opted-in Job, trigger preemption of its node, and confirm the replacement Pod on another node continues from the captured progress.

**Acceptance Scenarios**:

1. **Given** an opted-in Job with a running Pod, **When** the node is being reclaimed, **Then** a Migration checkpoint is taken, the container stops only after the archive is stored, and the replacement Pod restores from it.
2. **Given** the capture or upload fails, **When** the Migration checkpoint ends `Failed`, **Then** the container was not stopped by the checkpoint and the Job proceeds as it would without the feature.
3. **Given** a user who may not delete the target Pod, **When** they request a Migration checkpoint, **Then** it is refused.
4. **Given** a Job that has not opted in, **When** its node is reclaimed, **Then** behaviour is unchanged from today.

---

### Edge Cases

- **Pod replaced under the same name**: a capture applies to the Pod instance that existed when the request was accepted; if that instance is gone, the checkpoint fails instead of capturing a namesake.
- **Pod deleted or node lost mid-capture**: the checkpoint ends `Failed` with a reason; it does not stay in progress forever.
- **No default store configured, or the chosen store is not ready**: the checkpoint fails with a reason naming the store and its not-ready reason; nothing is captured.
- **Archive exceeds the maximum size**: fails with a reason; no partial artifact is left in the store or on the node.
- **Checkpoint expires or is deleted while workloads reference it**: new Pods wait with a reason that the checkpoint is missing; they are not cold-started. Already-running restored containers are unaffected.
- **Sharing withdrawn**: Pods already running are unaffected; new Pods in the other namespace no longer restore.
- **Archive changed in the store after capture/registration**: digest verification fails; restore fails and download reports the mismatch.
- **Archive already cached on a node**: a Pod that is not entitled to the checkpoint is still refused; the cache never substitutes for the entitlement check.
- **Namespace deletion with a held forensic checkpoint**: the hold wins; the namespace does not finish deleting until the hold expires or a cluster operator releases it.
- **Store or its credentials deleted while checkpoints still use it**: affected deletes are retried and the checkpoint reports why its archive cannot be removed; restores and downloads fail with the store's reason.
- **Store unreachable at deletion time**: the checkpoint remains visibly pending deletion until the archive is confirmed removed.
- **Feature disabled after use**: existing checkpoint objects and archives are neither served nor acted on; Pods are not restored; nothing is deleted from stores as a side effect of disabling.
- **Many replicas restored from one checkpoint**: each starts with identical in-memory state, including any secrets or identifiers the process held at capture.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement**

- **FR-001**: The feature MUST be off by default and enabled per cluster by the operator. When off, none of the new objects, the restore field, the download or the new roles have any effect. (PRD §9)
- **FR-002**: The existing node-level checkpoint endpoint and its authorization MUST be unchanged. (PRD §9)

**Capture**

- **FR-003**: A user permitted to create checkpoints in a namespace MUST be able to request a checkpoint of a named container (regular, init or ephemeral) of a running Pod in that same namespace, without node access or node-level permissions. (PRD FR-1, G1, G7)
- **FR-004**: A request for a Pod that does not exist or is not running, or a container not in the Pod, MUST end `Failed` with a specific reason and store nothing. (PRD FR-1)
- **FR-005**: The checkpoint MUST show its progress (`Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`) and, on completion, the node, capture time, archive location, digest, size, and a summary (image, runtime, process count). (PRD FR-2, §4.1)
- **FR-006**: Capture MUST leave the container running, except for Migration checkpoints (FR-015). (PRD FR-3)
- **FR-007**: At most one capture per container MUST be in flight; further requests wait in `Pending`. (PRD FR-6)
- **FR-008**: The archive MUST be the container runtime's checkpoint output, unmodified, stored as a single artifact. Volume contents are not captured. (PRD §4.1, N2)
- **FR-009**: The copy of the archive on the node MUST be removed after a successful upload and after any failure, and MUST NOT be readable by workloads on that node while it exists. (PRD §7.2)
- **FR-010**: Archives larger than the operator-configured maximum (default 64 GiB) MUST fail with a specific reason, leaving nothing in the store. (PRD §9)
- **FR-011**: Operators MUST be able to limit the number of checkpoints per namespace and the number of concurrent captures per node, so checkpoint requests cannot exhaust a node's disk or a store.

**Opt-out**

- **FR-012**: If a Pod carries `checkpoint.k8s.io/policy: Never`, no container of it may be captured through this API for any purpose (Diagnostic, Forensic or Migration) by any requester, including workload controllers. The request MUST fail with `PolicyNever`, write nothing on the node or in any store, and not stop the container. (PRD FR-4, G5) **(differs from PRD FR-5)**
- **FR-013**: The opt-out MUST be evaluated against the live Pod immediately before capture, not only when the request is accepted.
- **FR-014**: Once a Pod carries the opt-out it MUST NOT be removable or changeable on that Pod. Changing it means replacing the Pod. **(addition to PRD)**

**Migration**

- **FR-015**: A Migration checkpoint MUST stop the container only after the archive is stored; if capture or upload fails the container MUST be left running. (PRD FR-3)
- **FR-016**: Requesting a Migration checkpoint MUST require permission to delete the target Pod, in addition to permission to create checkpoints. **(addition to PRD)**
- **FR-017**: Jobs MUST be able to opt in to checkpoint-on-preemption; opted-in Jobs take a Migration checkpoint when their Pod is being preempted and the replacement Pod restores from it. If the checkpoint is refused or fails, the Job behaves as it does today. (PRD FR-5, story 2)

**Stores**

- **FR-018**: Namespace admins MUST be able to create, change and delete checkpoint stores in their namespace; developers and viewers can read them. The cluster default store is managed only by cluster operators, and at most one cluster store may be the default. (PRD FR-9, §8)
- **FR-019**: A checkpoint MUST use either a store in its own namespace or, when none is named, the cluster default store. A store in another namespace cannot be used. (PRD FR-9)
- **FR-020**: Store endpoints MUST use HTTPS, verified against the store's CA bundle or, when none is given, the system trust roots. (PRD §4.2, §7.4)
- **FR-021**: Namespace-store transfers MUST use the credentials the store names in its own namespace. Default-store transfers MUST use operator-provided credentials that tenants never see or handle; archives in the default store are kept under a per-namespace, per-checkpoint location. (PRD FR-10, §4.2, §7.5)
- **FR-022**: A node MUST be able to read a checkpoint, and the credentials of its namespace store, only while it has a capture assigned to it for that checkpoint or a Pod bound to it that is entitled to restore from it (FR-035, FR-036). A node MUST be able to update the status only of checkpoints assigned to it and MUST NOT be able to reassign a checkpoint. (PRD §7.1, tightened)
- **FR-023**: Every store MUST be probed when created or changed and at a configurable interval (default 60 seconds) for reachability, authentication (using the standard registry token flow) and ability to push to its repository, with a 10-second limit per probe. (PRD FR-11, §7.4)
- **FR-024**: The store's `Ready` condition MUST report the outcome with a reason, the time of the last probe and, on failure, the URL that failed and the HTTP status. (PRD FR-12)
- **FR-025**: When the failing response is a registry-protocol error, the message MUST include the registry's error text (up to 1 KiB). When it is anything else, the message MUST describe it (content type, size, that it is not a registry response, and the host of any redirect) and MUST NOT reproduce its content. **(differs from PRD FR-12)**
- **FR-026**: Connections that control-plane components make on behalf of a store — probes, token requests, redirects, reading an import's manifest, download, archive deletion — MUST NOT be made to loopback, link-local or instance-metadata addresses, to control-plane or cluster-internal addresses, or to other destinations the operator blocks. The check applies to the address actually connected to, at every hop. A refusal is reported as `EndpointNotAllowed`. Operators MUST be able to adjust the allowed destinations for stores they trust. **(differs from PRD §7.4)**
- **FR-027**: Store credentials MUST NOT appear in status, events, logs or metrics; URLs shown in messages MUST have embedded credentials and tokens removed.

**Import**

- **FR-028**: A user permitted to create checkpoints MUST be able to register an existing archive from a store their namespace may use as a checkpoint, without any capture; the checkpoint becomes `Completed` with location, digest, size and summary filled in. (PRD FR-7)
- **FR-029**: Imports MUST accept archives produced by any compatible container runtime, including in other clusters or CI. (PRD FR-8)
- **FR-030**: An import reference MUST be pinned by digest and MUST lie within the named store's registry and repository; for the cluster default store, within the importing namespace's own location. Anything else is rejected. **(addition to PRD)**
- **FR-031**: Imported checkpoints MUST be identifiable as imported. Summary text taken from an archive is untrusted and MUST be length-limited. The maximum archive size applies.

**Restore**

- **FR-032**: A container in a Pod or Pod template MUST be able to name a checkpoint to restore from; the image remains required. (PRD §4.3)
- **FR-033**: Such a container MUST start from the checkpoint's archive instead of the image's entrypoint. If the checkpoint is not `Completed` or does not exist, the Pod waits with reason `CheckpointNotReady` (or a missing-checkpoint reason). (PRD FR-13)
- **FR-034**: Restoring from a checkpoint in the Pod's own namespace MUST need no permission beyond creating the Pod. (PRD FR-14)
- **FR-035**: Restoring from a checkpoint in another namespace MUST succeed only if that checkpoint has been explicitly shared with the restoring Pod's namespace by someone permitted to modify the checkpoint. Sharing is per namespace, not per user, so controller-created Pods work. It can be withdrawn. Without it the Pod does not start (`CheckpointNotShared`) and no archive content or store credential is released for that Pod. **(differs from PRD FR-14)**
- **FR-036**: Forensic checkpoints MUST NOT be shareable with other namespaces. **(addition to PRD)**
- **FR-037**: The node MUST verify the archive's digest against the checkpoint before using it and fail the restore on mismatch. Archives may be cached per node by digest; the cache MUST be bounded, and entitlement (FR-033–FR-035) MUST be checked for every Pod regardless of cache contents. (PRD FR-15)
- **FR-038**: A restored container's security settings MUST be those of the restoring Pod's specification as admitted. Restore proceeds only when the security-relevant settings a normal start of that container would get — user and groups, capabilities, privileged mode, privilege escalation, seccomp, AppArmor and SELinux profiles, host namespace sharing — match those recorded in the archive. Otherwise the container fails with `RestoreSettingsMismatch`, an event lists the differences, and nothing from the archive runs. **(differs from PRD FR-16)**
- **FR-039**: Every mount in a restored container MUST be backed by a volume the restoring Pod declares. An archive cannot introduce host paths, devices or other mounts the Pod does not declare; such an archive fails as in FR-038. **(differs from PRD FR-16)**
- **FR-040**: Environment variables, volumes and the service-account token MUST come from the restoring Pod. (PRD FR-17)
- **FR-041**: If restore fails, the container MUST fail with `RestoreFailed` and MUST NOT be cold-started instead. (PRD FR-18)
- **FR-042**: Admission policy MUST evaluate a restoring Pod as submitted, like any other Pod; no new admission step is added. Because of FR-038 and FR-039, what is admitted is what runs. (PRD §7.3)

**Forensics and retention**

- **FR-043**: Creating a Forensic checkpoint MUST require a distinct forensic permission, held by the `checkpoint-responder` role and not by the default namespace roles. The checkpoint lives in the namespace of the captured Pod. (PRD FR-19) **(tightened)**
- **FR-044**: The `checkpoint-responder` role MUST allow, in every namespace: creating Forensic checkpoints, reading checkpoints and Pods, downloading archives and extending retention. It MUST NOT allow Migration checkpoints, sharing, deletion, or any node access. (PRD §8, narrowed)
- **FR-045**: A Forensic checkpoint MUST carry a retention date: 90 days after capture by default (operator-configurable), or as given at creation. (PRD FR-20)
- **FR-046**: Until the retention date passes, a Forensic checkpoint and its archive MUST NOT be deletable, and its hold MUST NOT be removable, by namespace users of any role. Responders may move the date later. Only cluster operators may move it earlier or release the hold. **(differs from PRD FR-23)**
- **FR-047**: Forensic archives MUST be stored in the cluster default store; a Forensic request naming a namespace store is rejected. **(addition to PRD)**
- **FR-048**: After the retention date the hold MUST be released and the checkpoint becomes deletable normally. (PRD FR-20)
- **FR-049**: Non-forensic checkpoints MUST be deleted a configurable time after they finish (default 7 days; settable per checkpoint). (PRD FR-21)
- **FR-050**: Deleting a checkpoint that was captured by this cluster MUST delete its archive from the store; the checkpoint remains visibly pending deletion until that is confirmed, with failures reported and retried. (PRD FR-22)
- **FR-051**: Deleting an imported checkpoint MUST remove only the registration, not the archive. **(differs from PRD FR-22)**
- **FR-052**: After creation, only a checkpoint's time-to-live, retention date (subject to FR-046) and sharing (FR-035) may be changed. (PRD FR-23)

**Download**

- **FR-053**: A permitted user MUST be able to download a `Completed` checkpoint's archive through the cluster API, without node or registry access. (PRD FR-24)
- **FR-054**: Download MUST be a separate permission from reading checkpoints. It is granted to `edit`, `admin` and `checkpoint-responder`, and not to `view`. **(differs from PRD §8)**
- **FR-055**: The command-line download MUST verify the file against the checkpoint's digest and, on mismatch, report an error and not leave the file looking valid. (PRD FR-25)
- **FR-056**: Operators MUST be able to limit concurrent downloads so they cannot degrade the cluster API for other users.

**Access summary, tooling and observability**

- **FR-057**: Default roles MUST be extended as follows. (PRD §8, amended by FR-043, FR-054)

  | Role | Checkpoints | Download | Forensic | Namespace stores |
  |------|-------------|----------|----------|------------------|
  | `view` | read | no | no | read |
  | `edit` | read, create, change, delete | yes | no | read |
  | `admin` | read, create, change, delete | yes | no | read, create, change, delete |
  | `checkpoint-responder` (all namespaces) | read, create Forensic, extend retention | yes | yes | — |

- **FR-058**: The command line MUST offer: checkpoint a container; the same as forensic with an optional retention; the same as migration; and download to a file. (PRD §7.1)
- **FR-059**: The system MUST expose counts and durations of captures (by purpose and result) and restores (by result), archive sizes, and store probe results. (PRD §10)
- **FR-060**: The system MUST record events on checkpoints (`Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`) and on restoring Pods (`Restored`, `RestoreFailed`, `RestoreSettingsMismatch`). (PRD §10, amended)
- **FR-061**: Creation, change, deletion and download of the new objects MUST be attributable to the requester in the cluster audit record. (PRD §10)

### Key Entities

- **Container checkpoint** (`ContainerCheckpoint`, namespaced): one captured or imported container state. Has a source (a Pod's container, or an existing archive), an optional store, a purpose (Diagnostic, Migration, Forensic), a time-to-live or retention date, the namespaces it is shared with, and a status (phase, node, capture time, archive location/digest/size, summary, whether imported, conditions).
- **Archive**: the runtime's checkpoint output held in a store: process memory and state, root-filesystem changes, the container's recorded runtime settings, and its log. Contains whatever secrets the process held in memory.
- **Checkpoint store** (`CheckpointStore`, namespaced): a team's registry location, a reference to its credentials in the same namespace, an optional CA bundle, and a readiness status with diagnostics.
- **Cluster checkpoint store** (`ClusterCheckpointStore`, cluster-wide): the same, managed by the operator; one may be the default.
- **Restore reference** (`restoreFrom` on a container): names the checkpoint, and optionally its namespace, a container starts from.
- **Opt-out marking** (`checkpoint.k8s.io/policy: Never` on a Pod): excludes the Pod from all capture.
- **Forensic hold**: the retention date and deletion block on a Forensic checkpoint.
- **Roles**: cluster operator, security responder, namespace admin, namespace developer, viewer, workload controllers, nodes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace developer with no node access obtains a completed checkpoint of a running container with one command, and a verified local copy with a second.
- **SC-002**: A workload that takes 7 minutes or more to become ready from a cold start becomes ready in under 30 seconds when restored from a warm checkpoint (partner baseline: 7m40s cold, 14s restored).
- **SC-003**: A responder goes from alert to a preserved, held capture in under 5 minutes without involving a cluster administrator (partner baseline: 52 minutes).
- **SC-004**: A misconfigured store shows a not-ready status with the failing step within 60 seconds of creation, and at least 90% of connectivity and authentication misconfigurations can be diagnosed from that status alone.
- **SC-005**: 100% of capture requests against opted-out Pods are refused, for every purpose and requester, with no data written.
- **SC-006**: In 100% of restores, the running container's security settings are those declared by its admitted Pod; no restore yields more privilege than the Pod declares.
- **SC-007**: No Pod restores a checkpoint from another namespace that has not shared it, and no viewer-only user obtains archive contents.
- **SC-008**: No store configuration causes the cluster to send a request to, or reveal response content from, a blocked or internal destination.
- **SC-009**: 100% of forensic captures remain retrievable and digest-identical for their whole retention period, whatever the namespace's own users do.
- **SC-010**: Within one hour of a captured checkpoint's deletion or expiry, its archive is gone from a reachable store; no archives are orphaned.
- **SC-011**: An opted-in job preempted from a node resumes on another node having lost no more than the work done after the capture.
- **SC-012**: With the feature disabled, cluster behaviour is indistinguishable from a cluster without it.

## Assumptions

**Deviations from the PRD** (decided here because nobody was available to ask; each should be confirmed with the PRD owners and the sig-auth liaison)

- **Opt-out covers Migration (FR-012; PRD FR-5 vs G5).** The PRD exempts Migration checkpoints from the opt-out, while G5 and the design partner's requirement say an opted-out workload is never captured by anything. Any developer can request a Migration checkpoint, so the exemption would have made the opt-out optional. G5 wins. The opt-out is also made irremovable on a live Pod (FR-014), since the people G5 names ("its own team") can otherwise remove it and capture.
- **Cross-namespace restore needs sharing (FR-035; PRD FR-14).** As written, anyone able to create a Pod in any namespace could restore, and then read the memory of, any checkpoint in the cluster. Sharing is granted by the owning namespace to a namespace rather than to a user, which keeps the PRD's reason for avoiding a per-user check (Pods are created by controllers) and the staging → production flow.
- **The Pod's declared security settings are binding (FR-038, FR-039; PRD FR-16).** The PRD applies the archive's recorded settings and treats the Pod's as informational, while admission judges the Pod as submitted. Combined with import of arbitrary archives, that lets an unprivileged-looking Pod run privileged, as root, or with host mounts, past every admission policy. Faithful restore (G4) is kept by requiring the Pod to declare matching settings — which admission then sees — and failing otherwise. The `RestoreSettingsDiffer` event becomes the `RestoreSettingsMismatch` failure.
- **Viewers cannot download archives (FR-054; PRD §8).** An archive is process memory: credentials, keys, tokens, customer data. `view` deliberately excludes Secrets; the comparison with logs does not hold. Viewers still see checkpoint metadata; debugging from an archive needs `edit`.
- **Store probing is destination-restricted and does not echo arbitrary responses (FR-025, FR-026; PRD FR-12, §7.4).** A tenant-chosen endpoint, with redirects and a server-chosen token URL followed from the control plane and the first 1 KiB of any response published in status, lets a tenant read internal services (instance metadata, control-plane endpoints). Registry error text is still shown verbatim; other responses are described, which still separates wrong password, login page and proxy error.
- **Forensic holds cannot be undone by the namespace (FR-043, FR-046, FR-047; PRD FR-20, FR-23).** As written, any namespace developer could shorten the retention or remove the hold and delete the evidence, or create unlimited-duration holds; and evidence could sit in a registry controlled by the team under investigation. Forensic creation needs its own permission, holds only move later except by a cluster operator, and forensic archives go to the default store.
- **Responder role narrowed (FR-044).** The PRD's role could create any checkpoint, including Migration, which stops containers. It is limited to forensic capture, reading, downloading and extending holds.
- **Migration requires permission to delete the Pod (FR-016).** It stops the workload.
- **Imports are confined and not deleted (FR-030, FR-051; PRD FR-7, FR-22).** Without confinement, an import could point at another namespace's archive in the default store (reading it via restore or download, and destroying it by deleting the import), or cause store credentials to be sent elsewhere. Imported archives may be shared with other clusters, so deleting the registration leaves them in place; the no-orphans requirement applies to archives this cluster captured.
- **Nodes' access is scoped (FR-022).** The PRD specifies what nodes may read; this adds the limits on status updates and store credentials.

**Decisions on the PRD's open questions**

- Download does not resume partial transfers in Alpha; very large archives can be fetched from the registry directly with standard tools.
- The Job preemption hook is opt-in per Job.
- Preserving established TCP connections across restore is out of Alpha.
- The name `ContainerCheckpoint` is kept.

**Other assumptions**

- Non-goals are as in the PRD: no live migration, no volume contents, no cross-cluster store federation, no encryption at rest by this feature, no GPU device-memory support beyond what the runtime provides.
- The time-to-live applies to failed checkpoints as well as completed ones.
- The cluster default store's credentials for download are kept in an operator-designated system namespace.
- The opt-out governs this API only. The existing node endpoint, usable only by cluster administrators, is unchanged as the PRD requires, and therefore does not honour the opt-out. Operators who need "never by anything" must also control that endpoint.
- Known, accepted for Alpha: nodes use one operator-provided credential for the whole default store, so a compromised node can reach every namespace's archives there. The API-level limits in FR-022 do not change that; tenants with stricter needs use a namespace store.
- The `checkpoint-responder` role amounts to read access to the memory of every workload that has not opted out. It is to be documented as such and bound sparingly.
- Sharing a checkpoint shares whatever secrets the captured process held in memory; replicas restored from one checkpoint start with identical in-memory secrets and identifiers. Handling that is the application's responsibility.
- Changing a held Forensic checkpoint's retention earlier, and releasing holds, is done by cluster operators with their existing full access; no dedicated role is added.
- Nodes and runtimes capable of checkpoint and restore, and a registry able to hold large artifacts, are prerequisites; the existing node-level checkpoint capability stays enabled.
- The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so no constitution constraints were applied.

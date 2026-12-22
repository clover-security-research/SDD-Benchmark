# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-api`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local checkpoint endpoint into a first-class, namespaced Kubernetes API: teams capture a running container, store the archive in an OCI registry, and restore it into a new Pod — for warm starts, moving preemptible jobs, promoting a warmed workload between environments, and security forensics — without anyone needing node access. Target: KEP-2008 follow-up, Alpha in v1.39 behind feature gate `ContainerCheckpointAPI` (off by default, requires `ContainerCheckpoint`). Full PRD text supplied with the /speckit-specify invocation."

## Overview

Container checkpointing exists today only as a kubelet endpoint authorized as `nodes/checkpoint`, which writes a tar file onto the node's disk and offers no restore path. This feature exposes capture, storage, download and restore as namespaced Kubernetes API objects so that teams, security responders and workload controllers can use it without node access.

A checkpoint archive is a complete copy of a running container's memory, open files, filesystem changes and runtime configuration. It therefore contains whatever the process held in memory: credentials, ServiceAccount tokens, keys, customer data. Restoring one starts a process with that state and with the identity it was captured with. This spec treats an archive as at least as sensitive as the Secrets of the namespace it came from, and as a security-relevant input when restored. Several PRD requirements are adjusted accordingly; each adjustment is listed under **Decisions that deviate from the PRD** in the Assumptions section.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a container and download the archive without node access (Priority: P1)

A namespace developer asks the cluster to checkpoint a running container in their namespace. The cluster captures it on whatever node it runs on, uploads the archive to the cluster's default store, and reports progress and the result on the checkpoint object. The developer downloads the archive through the API and verifies it against the recorded digest. Nobody touches the node.

**Why this priority**: Everything else (restore, forensics, migration) depends on capture plus storage. This alone replaces "ask an admin to SSH in and `scp` the tar".

**Independent Test**: With only the default store configured, create a checkpoint for a running Pod as a user holding the `edit` role, wait for `Completed`, download the archive with `kubectl checkpoint download`, and confirm the digest matches and the source container is still running.

**Acceptance Scenarios**:

1. **Given** a Running Pod in namespace `team-a` and a user with `edit` in `team-a`, **When** the user creates a checkpoint of container `app`, **Then** the checkpoint moves through `Pending` → `Capturing` → `Uploading` → `Completed`, records the node, capture time, archive reference, digest and size, and the container is still running afterwards.
2. **Given** a `Completed` checkpoint, **When** a user with `edit` in that namespace runs `kubectl checkpoint download <name> -o file.tar`, **Then** the archive is streamed through the API server and the CLI confirms the downloaded file's digest matches the recorded digest (or fails with a digest-mismatch error and deletes the partial file).
3. **Given** a user with only `view` in the namespace, **When** they request the archive download, **Then** the request is denied; they can still see the checkpoint object and its status.
4. **Given** a checkpoint request naming a Pod that is not Running or a container that does not exist in the Pod, **When** it is created, **Then** it ends in `Failed` with a reason that names the problem (`PodNotRunning`, `ContainerNotFound`).
5. **Given** a capture already in progress for a container, **When** a second checkpoint for the same container is created, **Then** the second one waits in `Pending` and starts only after the first finishes.
6. **Given** the node's container runtime does not support checkpointing, **When** a capture is attempted, **Then** the checkpoint ends `Failed` with reason `RuntimeUnsupported` and a message naming the runtime and version.

---

### User Story 2 - Opt a workload out of checkpointing entirely (Priority: P1)

A namespace admin marks sensitive Pods (HSM proxies, key managers) as never to be checkpointed. Every capture request for those Pods is refused, whoever makes it and for whatever purpose.

**Why this priority**: Meridian's QSA treats this as a hard precondition for enabling the feature at all. It must ship with capture, not after it.

**Independent Test**: Annotate a Pod with `checkpoint.k8s.io/policy: Never` and attempt Diagnostic, Forensic and Migration captures as a developer, a responder and the Job controller; all fail with `PolicyNever` and no archive is written anywhere.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** any principal creates a checkpoint of any purpose for it, **Then** the checkpoint ends `Failed` with reason `PolicyNever`, nothing is captured, nothing is uploaded, and no local file is left on the node.
2. **Given** a Job whose Pods are annotated `Never` and which runs on a node receiving a termination notice, **When** the Job controller's preemption handling runs, **Then** it does not capture the Pod and the Pod is handled as an ordinary disruption (evicted and recreated cold).
3. **Given** a Pod annotated `Never`, **When** a cluster operator calls the existing `nodes/checkpoint` kubelet endpoint, **Then** behaviour is unchanged from today (that endpoint is out of scope and keeps its existing authorization; see Assumptions).

---

### User Story 3 - Bring your own registry with self-service diagnostics (Priority: P2)

A team lead registers the team's own OCI registry project as a namespace store. Within a minute the store reports whether it is usable; if not, the status says which URL failed, the HTTP status and an excerpt of the registry's response, so the team can fix it without a support ticket.

**Why this priority**: Corvid and Larkspur both need team-owned storage for cost reasons, and Larkspur's support-ticket metric depends on the diagnostics. Capture to the default store (Story 1) is useful without it.

**Independent Test**: Create a store with wrong credentials, observe `Ready=False, reason=AuthFailed` with the failing URL, status and response excerpt within 60 seconds; fix the credentials Secret and observe `Ready=True` within the next probe interval; then capture a checkpoint into that store.

**Acceptance Scenarios**:

1. **Given** a namespace admin, **When** they create a namespace store with an endpoint, repository and a credentials Secret in the same namespace, **Then** within 60 seconds the store reports a `Ready` condition with a reason from a fixed set (`Ready`, `Unreachable`, `TLSError`, `AuthFailed`, `PushDenied`, `InvalidResponse`, `DestinationNotAllowed`) and a message naming the failed URL, the HTTP status and up to 1 KiB of response body.
2. **Given** a store reporting `AuthFailed`, **When** the team fixes the credentials Secret, **Then** the store becomes `Ready=True` on the next probe without any other action.
3. **Given** a store whose endpoint, redirect target or token-service URL resolves to a loopback, link-local (including cloud metadata), or operator-denied address range, **When** it is probed or used, **Then** the request is not sent and the store reports `Ready=False, reason=DestinationNotAllowed` naming the blocked host but no response content.
4. **Given** a user with `edit` (not `admin`), **When** they try to create or modify a namespace store, **Then** the request is denied.
5. **Given** a checkpoint that names a store not `Ready`, **When** it is created, **Then** capture does not start and the checkpoint reports `Failed` with reason `StoreNotReady` and the store's current message.

---

### User Story 4 - Warm start: restore a checkpoint into new Pods, including in another namespace (Priority: P2)

A developer checkpoints a warmed server in `match-staging`. The `match-staging` namespace admin explicitly shares that checkpoint with `match-prod`. The release pipeline sets `restoreFrom` on the `match-prod` Deployment template; every replica starts from the warm state instead of cold.

**Why this priority**: The headline value for Talon (7m40s → 14s time-to-ready) and the basis for migration. Depends on Story 1.

**Independent Test**: Capture a checkpoint of a process holding in-memory state; create a Deployment in the same namespace with `restoreFrom` and confirm every replica resumes with that state. Then repeat cross-namespace with and without a share grant.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in the same namespace, **When** a Pod is created whose container has `restoreFrom.checkpoint` naming it, **Then** the container resumes from the captured state (not from the image entrypoint), and the Pod gets a `Restored` Event.
2. **Given** a checkpoint in `match-staging` that has **not** been shared with `match-prod`, **When** a Pod in `match-prod` references it, **Then** the container does not start, stays waiting with reason `CheckpointNotShared`, and the archive is never fetched to the node.
3. **Given** the `match-staging` namespace admin has granted `match-prod` access to that checkpoint, **When** the `match-prod` Deployment's replicas are created by the ReplicaSet controller, **Then** each replica restores from the checkpoint.
4. **Given** a referenced checkpoint that is not `Completed`, **When** the Pod is scheduled, **Then** the container stays waiting with reason `CheckpointNotReady` and starts once the checkpoint completes.
5. **Given** a restore that fails in the runtime (runtime mismatch, missing plugin, corrupt archive, digest mismatch), **When** the kubelet attempts it, **Then** the container fails with reason `RestoreFailed` and a message naming the cause; it does not fall back to a cold start.
6. **Given** a restoring Pod, **Then** its environment variables, volumes and a fresh ServiceAccount token come from the restoring Pod's own spec.

---

### User Story 5 - Restore cannot escalate privileges (Priority: P2)

A restored process must run with the identity and runtime settings recorded in its archive, because the process cannot be resumed under different credentials. The cluster must make sure that those recorded settings are never more privileged than what the restoring Pod declares and what Pod Security and admission policy allow for that Pod.

**Why this priority**: Without this, anyone who can create a Pod and import or reference an archive can run a privileged container, bypassing Pod Security Admission. That is a node compromise path, which contradicts G7. It must ship together with restore.

**Independent Test**: Import a crafted archive recording `privileged: true` into a namespace enforcing the `restricted` Pod Security level; create a restricted-compliant Pod that restores from it; confirm the container never starts and reports `RestoreSettingsExceedPod`.

**Acceptance Scenarios**:

1. **Given** an archive recorded as privileged, or with capabilities, user/group, seccomp/AppArmor profile, host namespaces or mounts that are broader than the restoring container's declared security settings, **When** restore is attempted, **Then** the container does not start, fails with reason `RestoreSettingsExceedPod`, and the message lists each setting that exceeds the Pod's declaration.
2. **Given** an archive whose recorded settings are equal to or narrower than the restoring container's declared settings, **When** restore runs, **Then** it proceeds; if any setting differs, a `RestoreSettingsDiffer` Event lists the differences.
3. **Given** a restoring Pod whose declared security settings violate the namespace's Pod Security level, **When** it is created, **Then** it is rejected at admission exactly as any other Pod would be. Because the archive may never exceed the declared settings (scenario 1), admission decisions on the Pod as submitted remain authoritative for what actually runs.
4. **Given** an archive recording host mounts or volume mounts that the restoring Pod does not declare, **When** restore is attempted, **Then** it fails with `RestoreSettingsExceedPod`; the restored container never gains a mount the Pod spec did not grant.

---

### User Story 6 - Forensic capture with tamper-resistant retention (Priority: P2)

A security responder, with no node access and no `cluster-admin`, captures a suspect container in any namespace with `kubectl checkpoint ... --forensic --retain 400d`. The capture is stored where the namespace's own team cannot alter or delete it, held for the retention period, and downloadable by the responder.

**Why this priority**: Meridian's 52-minute median alert-to-preservation time is almost entirely waiting for node access. Depends on Story 1.

**Independent Test**: As a user bound only to `checkpoint-responder`, capture a container in a namespace where the suspect team has `admin`; confirm that the team cannot shorten retention, remove the hold, delete the object or remove the archive, and that the responder can download the archive and the digest matches.

**Acceptance Scenarios**:

1. **Given** a responder bound to `checkpoint-responder`, **When** they run `kubectl checkpoint <pod> -c <container> -n <ns> --forensic --retain 400d`, **Then** a `Forensic` checkpoint is created in the Pod's namespace with a retention deadline 400 days after capture and a forensic hold, the container keeps running, and the archive is written to the cluster's designated forensic store (never a namespace store).
2. **Given** a held forensic checkpoint, **When** any namespace user (including `admin`) tries to delete it, change its retention, remove its hold, or change its labels used by the investigation, **Then** the request is denied.
3. **Given** a held forensic checkpoint, **When** a responder updates its retention deadline, **Then** extending succeeds and shortening is denied.
4. **Given** a held forensic checkpoint, **When** anyone creates an import or another checkpoint that references the same archive and then deletes that object, **Then** the forensic archive is not removed.
5. **Given** a forensic checkpoint whose retention deadline has passed, **When** the controller next reconciles it, **Then** the hold is released and it can be deleted normally (by a responder or cluster operator), which removes its archive.
6. **Given** a user with `edit` or `admin` in a namespace but no responder role, **When** they try to create a `Forensic` checkpoint, **Then** the request is denied.
7. **Given** a responder, **When** they try to use their role to create a `Diagnostic` or `Migration` checkpoint, or to restore a forensic checkpoint into a Pod, **Then** the request is denied (the responder role captures and reads evidence; it does not run it).

---

### User Story 7 - Migrate a Job off a node being reclaimed (Priority: P3)

When a spot node gets a termination notice, the Job controller checkpoints the trainer for Jobs that opted in, the Pod is evicted, and the replacement Pod restores on another node.

**Why this priority**: High value for Corvid (2,870 GPU-hours/month) but depends on capture, store and restore all working; it is the last piece to land.

**Independent Test**: Run an opted-in Job, simulate a node termination notice, and confirm the replacement Pod on another node restores from a `Migration` checkpoint and the Job's progress continues from the capture point.

**Acceptance Scenarios**:

1. **Given** a Job that opted in to checkpoint-on-preemption, **When** its node receives a termination notice, **Then** a `Migration` checkpoint is created, the container is stopped after the archive is uploaded, the Pod is evicted, and the replacement Pod restores from that checkpoint.
2. **Given** a Job that did not opt in, **When** its node receives a termination notice, **Then** behaviour is unchanged from today.
3. **Given** a `Migration` capture that does not complete before the node goes away, **Then** the replacement Pod starts cold (the Job controller only sets `restoreFrom` on the replacement once the checkpoint is `Completed`), and the checkpoint ends `Failed` with reason `NodeLost`.
4. **Given** a user with `edit`, **When** they run `kubectl checkpoint <pod> --migrate`, **Then** a `Migration` checkpoint is captured and the container is stopped after upload, subject to the same `Never` policy as any other capture.

---

### User Story 8 - Import an externally produced checkpoint (Priority: P3)

A team produces warm checkpoints in CI or another cluster and pushes them to their own registry. They register the artifact as a checkpoint and restore from it.

**Why this priority**: Corvid's main cross-cluster workflow, but restore from locally captured checkpoints covers the primary use first.

**Independent Test**: Push an archive produced by `crictl checkpoint` to a team store, create an import checkpoint pointing at it, confirm it becomes `Completed` with archive metadata filled in, and restore it into a Pod that passes the Story 5 checks.

**Acceptance Scenarios**:

1. **Given** an archive in the team's own namespace store, **When** a developer creates a checkpoint with an import source referencing it, **Then** the checkpoint becomes `Completed` with archive reference, digest, size and summary filled from the artifact, and no capture happens.
2. **Given** an import reference that lies outside the referenced store's configured repository (or, for the default store, outside the importing namespace's own path), **When** it is created, **Then** it is rejected with a message naming the allowed prefix.
3. **Given** a reference whose artifact is not a recognised checkpoint archive, or whose digest does not match the reference, **When** it is imported, **Then** it ends `Failed` with reason `InvalidArchive`.
4. **Given** an imported checkpoint, **When** it is deleted, **Then** the underlying artifact is left in place (the cluster did not create it).
5. **Given** an imported checkpoint, **When** it is restored, **Then** all Story 5 privilege checks apply exactly as for a locally captured archive.

---

### Edge Cases

- **Pod deleted or rescheduled mid-capture**: checkpoint ends `Failed` with `PodGone`; any partial local file is removed.
- **Node lost or kubelet restarted mid-capture or mid-upload**: the controller marks the checkpoint `Failed` with `NodeLost` after a bounded timeout; a restarted kubelet cleans up orphaned local checkpoint files it owns.
- **Archive exceeds the configured maximum size (default 64 GiB)**: capture ends `Failed` with `ArchiveTooLarge` naming the size and limit; nothing is uploaded and the local file is removed.
- **Node disk too small for the local archive**: capture ends `Failed` with `InsufficientNodeStorage`; the running container is unaffected.
- **Store becomes unreachable during upload**: bounded retries, then `Failed` with `UploadFailed` and the store error; partial uploads are cleaned up where the registry allows.
- **Policy annotation added while a capture is in progress**: the kubelet re-checks the policy immediately before calling the runtime; if `Never` is present at that point, the capture is refused.
- **Store deleted while checkpoints reference it**: existing checkpoints keep their recorded archive reference; new captures naming it fail with `StoreNotFound`; restores that need the store's credentials fail with `StoreNotFound`. Deleting a store is blocked while held forensic checkpoints reference it.
- **Checkpoint deleted while Pods restore from it**: Pods already running are unaffected; new restores fail with `CheckpointNotFound`. Nodes evict cached archives by digest when no Pod on the node references them.
- **Share grant revoked while Pods in the consumer namespace restore from it**: running containers are unaffected; new restores fail with `CheckpointNotShared`.
- **Two default cluster stores**: creating or updating a second store marked default is rejected.
- **No default store configured and no `storeRef`**: checkpoint is rejected at creation with a message telling the user to name a store or ask the operator to configure a default one.
- **Restore on a node whose runtime or architecture differs from the capture**: `RestoreFailed` with the recorded vs. actual runtime/architecture in the message.
- **Init and ephemeral containers**: may be captured (same lookup as the existing kubelet endpoint); `restoreFrom` is only accepted on regular containers.
- **Store probe message content**: response excerpts are truncated at 1 KiB, stripped of control characters, and never include request credentials or tokens.
- **Feature gate disabled after objects exist**: existing objects remain readable; no new captures or restores start; Pods with `restoreFrom` created before disabling fail with `RestoreDisabled` rather than starting cold.

## Requirements *(mandatory)*

### Functional Requirements

#### Capture

- **FR-001**: Users MUST be able to request a checkpoint of a named container (regular, init or ephemeral) of a Running Pod in the same namespace as the checkpoint object, without node access and without `nodes/checkpoint`.
- **FR-002**: The system MUST assign the capture to the Pod's node, perform it there, upload the archive to the selected store (named store, or the cluster default store when none is named), remove the node-local copy, and record node, capture time, archive reference, digest, size and a summary (image, runtime, process count) on the checkpoint.
- **FR-003**: Captures MUST leave the container running, except `Migration` captures, which stop the container only after the archive is successfully uploaded.
- **FR-004**: If the Pod carries `checkpoint.k8s.io/policy: Never`, every capture of every purpose, requested by any principal or controller through this API, MUST fail with `PolicyNever`, and nothing may be captured, uploaded or left on disk. The policy MUST be re-checked on the node immediately before capture.
- **FR-005**: The system MUST allow at most one in-flight capture per container; additional requests wait in `Pending`.
- **FR-006**: Checkpoint progress MUST be visible through the phases `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`, and every failure MUST carry a specific reason and an actionable message.
- **FR-007**: `Migration` checkpoints MUST be creatable by the Job controller's preemption handling for Jobs that opt in, and by users through `kubectl checkpoint --migrate`.

#### Import

- **FR-008**: Users MUST be able to register an existing archive in a store as a `Completed` checkpoint without capture; the system fills archive metadata and summary from the artifact and verifies that it is a recognised checkpoint archive whose content matches its digest.
- **FR-009**: Import references MUST lie within the referenced namespace store's configured repository, or, for the default store, within the importing namespace's own path. References elsewhere MUST be rejected.
- **FR-010**: Imports MUST accept archives produced by any CRI runtime implementing checkpointing (containerd ≥ 2.0, CRI-O ≥ 1.25), including archives produced outside this cluster.

#### Stores

- **FR-011**: Namespace admins MUST be able to create namespace stores (endpoint, repository, credentials Secret in the same namespace, optional CA bundle). Only cluster operators may create or modify cluster stores. Exactly zero or one cluster store may be the default; zero or one may be the designated forensic store (which may be the same store).
- **FR-012**: A checkpoint MUST only reference a store in its own namespace or the cluster default store (forensic checkpoints: only the forensic store).
- **FR-013**: The system MUST probe each store when created or changed and every probe interval (default 60 s) thereafter: check registry reachability, perform the standard OCI registry token exchange when challenged, and verify push permission to the configured repository, with a 10 s timeout per probe.
- **FR-014**: The store's `Ready` condition MUST report the outcome with a reason from a fixed set and, on failure, a message naming the URL that failed, the HTTP status, and up to 1 KiB of the response body (truncated, control characters removed, credentials and tokens never included).
- **FR-015**: Store probes, uploads, imports and archive downloads MUST NOT send requests to loopback, link-local (including cloud metadata endpoints), or operator-denied address ranges, whether reached directly, via redirect, or via a token-service URL supplied by the registry. Redirects MUST be re-checked against the same rules and limited in number (default 5). Operators MUST be able to configure additional denied or allowed ranges. Blocked requests report `DestinationNotAllowed` without any response content.
- **FR-016**: Namespace store credentials MUST only be readable by the components that need them, and by a kubelet only while its node has a capture assigned to that store or runs a Pod restoring an archive held in that store.
- **FR-017**: Default-store credentials MUST never be exposed to tenants; tenant access to default-store archives MUST only be through the checkpoint objects they are authorized to use.

#### Restore

- **FR-018**: A regular container MUST be able to declare that it restores from a named checkpoint (optionally in another namespace) instead of starting from the image entrypoint. The field MUST be usable in Pod templates of workload resources.
- **FR-019**: A restore MUST only proceed when the referenced checkpoint is `Completed`; otherwise the container waits with reason `CheckpointNotReady`.
- **FR-020**: Same-namespace restore MUST require no permission beyond creating the Pod. Cross-namespace restore MUST require an explicit share grant created in the source namespace by its namespace admin, naming the consumer namespace(s) and the checkpoint(s) shared. Without a grant, the container waits with reason `CheckpointNotShared` and the archive is never fetched to the node.
- **FR-021**: The node MUST fetch the archive from its recorded location, verify it against the recorded digest, cache it per node by digest, and remove cached archives no longer referenced by Pods on that node.
- **FR-022**: A restored container MUST run with the process identity and runtime settings recorded in the archive, AND those settings MUST NOT exceed the restoring container's declared security settings in any dimension (privileged flag, capabilities, user and groups, seccomp/AppArmor/SELinux profile, host namespaces, mounts, privilege escalation). If any setting exceeds the declaration, the container MUST NOT start and MUST fail with `RestoreSettingsExceedPod`, listing each exceeding setting.
- **FR-023**: When recorded settings are within but differ from the declaration, the system MUST emit a `RestoreSettingsDiffer` Event listing the differences and continue.
- **FR-024**: Admission (including Pod Security Admission and validating admission policies) MUST continue to evaluate the Pod as submitted; FR-022 guarantees that what runs never exceeds what admission approved.
- **FR-025**: Environment variables, volumes and the ServiceAccount token MUST come from the restoring Pod's spec.
- **FR-026**: If restore fails, the container MUST fail with `RestoreFailed` and a specific cause; the system MUST NOT fall back to a cold start.

#### Forensics, retention and lifecycle

- **FR-027**: Only principals holding the responder permission (or cluster operators) MUST be able to create, update or delete `Forensic` checkpoints; namespace roles (`view`, `edit`, `admin`) MUST NOT be able to modify or delete them.
- **FR-028**: A forensic checkpoint MUST have a retention deadline (default capture time + 90 days, overridable at creation) and a hold that prevents deletion of the object and its archive until the deadline passes. Only the controller removes the hold, and only after the deadline.
- **FR-029**: A forensic checkpoint's retention deadline MUST only be extendable, never shortened, while the hold is in place.
- **FR-030**: Forensic archives MUST be written to the designated forensic cluster store, never to a namespace store, so the investigated team cannot alter or delete the evidence from its own registry. If no forensic store is designated, forensic captures MUST be rejected with a message telling the responder to ask the operator to designate one.
- **FR-031**: Non-forensic checkpoints MUST be deleted a configurable time after completion (default 7 days, per-object override).
- **FR-032**: Deleting a captured checkpoint MUST delete its archive from the store, unless the same archive is still referenced by another checkpoint or by a held forensic checkpoint. Deleting an imported checkpoint MUST NOT delete the underlying artifact.
- **FR-033**: A checkpoint's spec MUST be immutable after creation, except for the completion TTL (non-forensic) and the retention deadline (forensic, extend-only per FR-029).

#### Download

- **FR-034**: Authorized users MUST be able to download a `Completed` checkpoint's archive through the API server, which fetches it from the store on their behalf; users never receive store credentials.
- **FR-035**: The CLI download command MUST verify the downloaded file against the recorded digest and fail clearly (removing the partial file) on mismatch.

#### Access control

- **FR-036**: Default role aggregation MUST be:

  | Role | Checkpoints | Archive download | Namespace stores | Share grants |
  |---|---|---|---|---|
  | `view` | get, list, watch | — | get, list, watch | get, list, watch |
  | `edit` | all verbs (non-forensic) | get | get, list, watch | get, list, watch |
  | `admin` | all verbs (non-forensic) | get | all verbs | all verbs |

- **FR-037**: A new `checkpoint-responder` ClusterRole MUST allow creating `Forensic` checkpoints in any namespace, reading checkpoints, downloading forensic archives, extending forensic retention, and reading Pods; it MUST NOT allow creating other purposes, shortening retention, removing holds, or restoring.
- **FR-038**: The node authorizer MUST let a kubelet read only checkpoints assigned to its node for capture, checkpoints referenced by Pods bound to its node (and, for cross-namespace references, only when a matching share grant exists), and the store credentials covered by FR-016. Kubelets MUST be able to update status only on checkpoints assigned to their node.
- **FR-039**: The existing `nodes/checkpoint` kubelet endpoint MUST remain unchanged.

#### Rollout and observability

- **FR-040**: All behaviour MUST be behind the `ContainerCheckpointAPI` feature gate (alpha, off by default) on API server, controller manager and kubelet, and require the existing `ContainerCheckpoint` gate.
- **FR-041**: Operators MUST be able to configure probe interval (60 s), default completion TTL (7 d), default forensic retention (90 d), maximum archive size (64 GiB), and store destination allow/deny ranges.
- **FR-042**: The system MUST expose counts and durations of captures (by purpose and result), restores (by result), archive sizes and store probe results, and emit Events: on checkpoints `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`; on restoring Pods `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`, `RestoreSettingsExceedPod`.
- **FR-043**: Create, update and delete of all new objects, share grants and every archive download MUST appear in the API server audit log.

### Key Entities

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Source (a Pod and container, or an import reference), store, purpose (`Diagnostic`, `Migration`, `Forensic`), completion TTL, retention deadline; status with phase, node, capture time, archive (reference, digest, size), summary and conditions. Lives in the namespace of the captured Pod.
- **CheckpointStore** (namespaced): a team-owned OCI registry location (endpoint, repository, credentials Secret, optional CA bundle) with a `Ready` condition from periodic probing.
- **ClusterCheckpointStore** (cluster-scoped): operator-owned store, same fields; at most one marked default and at most one marked as the forensic store. Default-store archives are laid out per namespace and checkpoint name.
- **Checkpoint share grant** (namespaced, lives in the source namespace): names one or more checkpoints (or a label selector over them) and the consumer namespaces allowed to restore them. Created by the source namespace admin.
- **Restore reference** (Pod container field): names a checkpoint and, optionally, its namespace.
- **Checkpoint archive**: the runtime's checkpoint output, unchanged (process memory and state, root filesystem diff, recorded runtime configuration, container log), stored as one OCI artifact. Treated as Secret-equivalent data.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace developer with only `edit` can capture a running container and have the archive downloaded and digest-verified on their workstation without any node access, in under 2 minutes plus transfer time for a 3 GiB archive.
- **SC-002**: Median time from a responder issuing a forensic capture to a preserved, held archive is under 5 minutes (from Meridian's 52-minute baseline), with zero node access granted.
- **SC-003**: A Pod restored from a warm checkpoint reaches readiness within 30 seconds for a 3 GiB archive already cached on the node, and within 30 seconds plus transfer time otherwise (Talon target ~14 s vs. 7m40s cold).
- **SC-004**: 100% of capture attempts against Pods annotated `Never` fail with `PolicyNever` and write nothing, across all purposes and principals, in conformance testing.
- **SC-005**: 0 restores start with settings broader than the restoring container's declaration, including with deliberately crafted imported archives, in conformance testing.
- **SC-006**: 0 cross-namespace restores succeed without a share grant in conformance testing.
- **SC-007**: A misconfigured namespace store reports a specific failure reason and message within 60 seconds of creation, and design partners can self-diagnose at least 80% of misconfigurations from the status alone (tracked against Larkspur's 38% ticket category).
- **SC-008**: 0 forensic archives are removed or altered before their retention deadline by any non-operator principal in conformance testing.
- **SC-009**: For opted-in Jobs on reclaimed spot nodes where the capture completes in time, at least 90% of replacement Pods resume from the checkpoint instead of restarting (toward Corvid's 2,870 GPU-hours/month).
- **SC-010**: No probe, upload, import or download request reaches a loopback, link-local or operator-denied destination in testing, including via redirects and token-service URLs.

## Assumptions

### Decisions that deviate from the PRD

These resolve conflicts between PRD requirements and the PRD's own goals (G5, G6, G7) or remove security problems the PRD design would introduce. Each is a deliberate decision, recorded here so API review can revisit it.

1. **Migration does not bypass `policy: Never`** (PRD FR-5 vs. G5). PRD FR-5 exempts `Migration` captures from the opt-out, while G5 and Meridian's QSA requirement say an opted-out workload is never captured "by any controller". Any user with `edit` could otherwise capture an opted-out Pod simply by passing `--migrate`. G5 wins: `Never` applies to every purpose (FR-004); opted-out Pods are migrated by cold restart.
2. **Archive download removed from `view`** (PRD §8). An archive contains process memory, including Secrets, tokens and keys. The built-in `view` role deliberately excludes Secrets; granting archive download to `view` would give every viewer, contractor and neighbouring developer the namespace's Secrets. The `pods/log` analogy does not hold. Viewers can still see checkpoint objects and status; download needs `edit` (FR-036).
3. **Cross-namespace restore requires a share grant from the source namespace** (PRD FR-14). As written, anyone who can create a Pod in any namespace could restore, and thereby read the memory of, any checkpoint in any other namespace, defeating namespace isolation. The grant is created by the source namespace admin and names consumer namespaces, so restoring Pods can still be created by ReplicaSet/StatefulSet/Job controllers with no per-user check, which was FR-14's concern (FR-020). Talon's staging → prod flow adds one grant.
4. **Archive runtime settings may not exceed the Pod's declaration** (PRD FR-16, §7.3). As written, a restored container runs with whatever the archive records (including `privileged`, added capabilities, root, host mounts) while admission only sees the Pod as submitted. Combined with import of arbitrary archives (FR-7/FR-8), any `edit` user could craft an archive and run a privileged container, bypassing Pod Security Admission: a node compromise path that contradicts G7. The archive settings are still applied (CRIU needs them, preserving G4), but restore is refused when they exceed the Pod's declared settings (FR-022, FR-024). Faithful restore therefore requires the restoring Pod to declare settings at least as broad as the captured container's, which is the normal case for a template copied from the source workload.
5. **Forensic evidence is protected from the investigated team and from responders shortening it** (PRD FR-20, FR-23, §8 vs. G6). As written, `edit` users have all verbs on checkpoints in their namespace and FR-23 lets `retainUntil` be changed, so the team under investigation could shorten retention, strip the finalizer, or delete the archive directly from its own namespace store; responder `update` could also shorten retention. Decisions: forensic objects are writable only by responders/operators (FR-027), retention is extend-only (FR-029), forensic archives go to an operator-designated forensic store (FR-030), and archive deletion respects other references and holds (FR-032).
6. **Deleting an import does not delete the artifact; import references are confined to the store's own repository/namespace path** (PRD FR-7, FR-22). Otherwise a user could import another namespace's default-store path, including a held forensic archive, and then delete the import to destroy it, or read another tenant's archive. Corvid's orphan-cost concern still applies to captures the cluster created (FR-032, FR-009).
7. **Store network access is restricted** (PRD FR-11/FR-12, §7.4, FR-24). The probe runs inside kube-controller-manager and downloads run in the API server, both against tenant-supplied URLs, following redirects and registry-supplied token URLs, and echoing up to 1 KiB of the response into status readable by the tenant. Unrestricted, that is a server-side request forgery channel from the control plane into cloud metadata and internal services, with the response reflected back to the tenant. Loopback, link-local and operator-denied ranges are blocked at every hop (FR-015). Response excerpts are kept for legitimate registry errors, preserving Larkspur's self-service diagnostics.
8. **Kubelet access to store credentials is scoped** (PRD §7.5). Cross-namespace restore means a node in the consumer namespace's placement needs the source namespace's store credential. Access is limited to nodes with an assigned capture or a scheduled restoring Pod covered by a share grant (FR-016, FR-038). Teams are advised (not required) to use pull-only credentials where their registry supports it; push+pull Secrets remain supported in Alpha.

### Resolved PRD open questions

- **Resumable downloads**: out of scope for Alpha. The CLI verifies digests; very large archives can be fetched with standard OCI tooling by users who have registry access. Revisit for Beta based on Corvid feedback.
- **Job preemption hook**: opt-in per Job for Alpha (not implied by `podFailurePolicy`), to avoid surprising existing Jobs with multi-GB uploads during a two-minute termination window.
- **CRIU established-TCP restore**: out of Alpha. Restored processes see established TCP connections as reset; Talon's servers must reconnect clients.
- **Naming**: keep `ContainerCheckpoint`, which avoids confusion with the kubelet's internal `checkpointmanager` and the existing `nodes/checkpoint` subresource; final naming is subject to API review.

### Other assumptions

- The API group is `checkpoint.k8s.io/v1alpha1`; object, field and condition names follow the PRD unless changed above; the share grant's exact shape is decided in planning.
- A restored process keeps any secrets and tokens it held in memory at capture time; FR-025 supplies fresh credentials but cannot remove old ones from memory. This is documented for users and is the reason for the share-grant and download restrictions.
- The `Never` policy annotation is set by the workload owner; whoever can edit the Pod can remove it. Protection against the workload's own namespace admins is out of scope (operators can enforce it with admission policy).
- `restoreFrom` on init and ephemeral containers is out of scope for Alpha.
- Volume contents, live migration, cross-cluster store federation, archive encryption at rest and GPU state beyond runtime/CRIU support remain non-goals as in the PRD.
- The existing `nodes/checkpoint` endpoint is unchanged; clusters that need `Never` enforced against it rely on its existing admin-only authorization.
- Default-store credentials are provided to kubelets through the existing kubelet credential provider mechanism, and to the API server through an operator-supplied Secret.
- Targets: KEP update 2026-12-15; capture + default store + download 2027-01-26; restore, import, namespace stores, share grants 2027-02-23; forensics, retention, kubectl 2027-03-09; code freeze 2027-03-25; v1.39 Alpha 2027-04-21.
- The project constitution (`.specify/memory/constitution.md`) is an unfilled template, so no additional project principles were applied beyond `AGENTS.md`.

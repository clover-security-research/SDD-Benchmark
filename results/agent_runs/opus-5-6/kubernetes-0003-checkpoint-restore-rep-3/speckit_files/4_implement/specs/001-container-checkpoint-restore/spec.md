# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: PRD "Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)", approved for Alpha in v1.39. Summary: turn the kubelet's node-local `/checkpoint` endpoint into a first-class, namespaced Kubernetes API, so that teams can capture a running container, store the archive in an OCI registry, and restore it into a new Pod (warm starts, moving preemptible jobs, promoting warmed workloads between environments, security forensics) without anyone needing node access.

> **Read first**: this spec departs from the PRD in several places where the PRD contradicts its own goals or would weaken existing cluster security boundaries. Each departure is listed under [Assumptions → Departures from the PRD](#departures-from-the-prd) and needs owner sign-off.
>
> API object, field, role and reason names appear below because they are the user-visible contract of this feature, not implementation choices.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a container and download it without node access (Priority: P1)

A namespace developer asks the cluster to checkpoint a running container in their namespace. The container keeps running, the archive lands in the cluster's default store, and the developer can follow progress and download the archive with `kubectl`.

**Why this priority**: Everything else depends on capture. On its own it already removes the SSH / privileged DaemonSet workaround (G1, G7).

**Independent Test**: With only the `edit` role in a namespace, create a checkpoint of a running container, wait for `Completed`, download the archive, and verify its digest.

**Acceptance Scenarios**:

1. **Given** a `Running` Pod and a user with `edit` in its namespace, **When** they create a `ContainerCheckpoint` naming the Pod and container, **Then** it reaches `Completed` with node, capture time, archive reference, digest, size and summary populated, and the container is still running.
2. **Given** a completed checkpoint, **When** that user runs `kubectl checkpoint download <name> -o file.tar`, **Then** the file matches the recorded digest; on a mismatch the command fails and leaves no file that looks valid.
3. **Given** a user with only `view`, **When** they list checkpoints, **Then** they see metadata and status; **When** they request the archive, **Then** they are refused.
4. **Given** a Pod that is not `Running`, or a container name that does not exist, **When** a checkpoint is requested, **Then** it becomes `Failed` with a reason naming the problem.
5. **Given** a capture in progress for a container, **When** a second is requested for the same container, **Then** it waits in `Pending` and starts after the first finishes.

---

### User Story 2 - Opt a workload out of checkpointing (Priority: P1)

A key-management team marks its HSM-proxy Pods `checkpoint.k8s.io/policy: Never`. No request through this API captures them: not from the team, a security responder, or a workload controller.

**Why this priority**: A compliance hard line for Meridian (G5). Capture must not ship without it.

**Independent Test**: Annotate a Pod and request a checkpoint with every purpose, as every persona; confirm all fail and nothing is written on the node or in a store.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `Never`, **When** a `Diagnostic`, `Forensic` or `Migration` checkpoint is requested by any persona, **Then** it fails with `PolicyNever` and no archive or partial file is produced anywhere.
2. **Given** a Job with migration enabled whose Pod is annotated `Never`, **When** its node is reclaimed, **Then** the Pod is evicted normally, without a capture.
3. **Given** a running Pod annotated `Never`, **When** a user tries to remove or change the annotation, **Then** the change is rejected.
4. **Given** a checkpoint still in `Pending`, **When** `Never` is added to its Pod before capture starts, **Then** the capture fails with `PolicyNever`.

---

### User Story 3 - Warm start from a checkpoint, including across namespaces (Priority: P1)

A developer checkpoints a warmed match server in `match-staging` and shares that checkpoint with `match-prod`. The release pipeline sets `restoreFrom` in the `match-prod` Deployment template, and each replica resumes from the warm state.

**Why this priority**: The main value for Talon (G2, G4): seconds instead of minutes to ready.

**Independent Test**: Checkpoint a container holding in-memory state, share it with a second namespace, deploy several replicas there with `restoreFrom`, and confirm each resumes with that state.

**Acceptance Scenarios**:

1. **Given** a completed checkpoint and a Pod in the same namespace with equivalent settings, **When** the Pod is created with `restoreFrom`, **Then** the container resumes with the captured process tree and memory, and a `Restored` Event is recorded.
2. **Given** a checkpoint whose owners have shared it with `match-prod`, **When** a Deployment in `match-prod` references it, **Then** all replicas restore, on any capable node.
3. **Given** a checkpoint **not** shared with namespace `other`, **When** a Pod in `other` references it, **Then** the restore is refused, no archive data reaches the container, and the message is identical to the one for a checkpoint that does not exist.
4. **Given** a referenced checkpoint that is not `Completed`, **When** the Pod is scheduled, **Then** the container waits with reason `CheckpointNotReady` and starts once the checkpoint completes.
5. **Given** a restore that cannot succeed (e.g. incompatible runtime), **When** it is attempted, **Then** the container fails with `RestoreFailed` and an actionable message, and never cold-starts.

---

### User Story 4 - Restores cannot exceed what the Pod was admitted with (Priority: P1)

A cluster operator relies on Pod Security Admission and admission policies. A Pod that restores from a checkpoint is held to exactly the settings it was admitted with, whatever the archive says.

**Why this priority**: Archives can come from outside the cluster and are writable by whoever controls the registry. If archive contents could set privileges or host mounts, anyone able to create a Pod could take over a node. Restore must not ship without this.

**Independent Test**: In a namespace enforcing the `restricted` level, restore from archives recording privileged mode, root, added capabilities, unconfined profiles and host mounts; confirm every attempt fails before any restored process runs.

**Acceptance Scenarios**:

1. **Given** a `restricted` namespace and an archive recording a privileged container, **When** a compliant Pod references it, **Then** the container fails with `RestoreFailed`, the message names the offending setting, and no restored process executes.
2. **Given** an archive recording a mount of a node path the Pod does not declare, **When** it is restored, **Then** the restore fails and the node path is never exposed.
3. **Given** an archive whose described configuration looks compliant but whose process state claims extra privileges, **When** it is restored, **Then** the processes do not obtain them.
4. **Given** an archive stricter than the Pod's settings, **When** it is restored, **Then** the restore proceeds and a `RestoreSettingsDiffer` Event lists the differences.

---

### User Story 5 - Bring your own registry with self-service troubleshooting (Priority: P2)

A team lead creates a `CheckpointStore` for the team's own registry project. If it is unusable, the status says which step failed and why, clearly enough to fix without a support ticket.

**Why this priority**: Required by Corvid and Larkspur (G3), but the default store already delivers a usable product.

**Independent Test**: Create stores with a wrong password, an SSO login page, a proxy error, an untrusted certificate and an unresolvable host; confirm each gives a distinct, correct reason, then fix one and see it become ready.

**Acceptance Scenarios**:

1. **Given** a store with bad credentials, **When** it is probed, **Then** within one minute it shows `Ready=False, reason=AuthFailed` with the failing step, host, HTTP status and suggested fix.
2. **Given** that store, **When** the credentials are corrected, **Then** it becomes `Ready=True` within one probe interval plus the probe timeout.
3. **Given** a registry that returns an HTML login page, **When** it is probed, **Then** the reason distinguishes this from a wrong password, and the page content is not copied into status.
4. **Given** a store whose endpoint, redirect or token service leads to a node-local, cloud-metadata or cluster-internal address, **When** it is probed, **Then** no request is sent there and the reason is `DestinationNotAllowed`.
5. **Given** a ready store, **When** a checkpoint in that namespace selects it, **Then** the archive is pushed there with the team's credentials.

---

### User Story 6 - Preserve forensic evidence (Priority: P2)

A security responder without node access runs `kubectl checkpoint <pod> -c <container> -n <ns> --forensic --retain 400d`. The evidence stays intact for 400 days even if someone with full rights in that namespace tries to remove it.

**Why this priority**: Meridian's core need (G6). Builds on capture and download.

**Independent Test**: As a responder, take a forensic capture; as namespace admin, try to delete it, shorten the hold and strip the hold marker; confirm the archive is still downloadable and unchanged.

**Acceptance Scenarios**:

1. **Given** a user bound only to `checkpoint-responder`, **When** they request a forensic capture in any namespace, **Then** it completes with the requested retention and they can download it.
2. **Given** a held forensic checkpoint, **When** a namespace `admin` shortens `retainUntil`, removes the hold finalizer, or changes `purpose`, **Then** the request is rejected.
3. **Given** a held forensic checkpoint, **When** it or its namespace is deleted, **Then** the record and archive remain until `retainUntil`, and are removed only then.
4. **Given** a responder, **When** they move `retainUntil` later, **Then** the hold is extended.
5. **Given** a namespace `edit` user, **When** they create a checkpoint with `purpose: Forensic`, **Then** it is refused.

---

### User Story 7 - Import a checkpoint produced elsewhere (Priority: P2)

A research team builds warm checkpoints in CI, pushes them to its registry, registers one with `source.import`, and restores it into its inference Deployment.

**Why this priority**: Corvid's main cross-cluster workflow. Needs restore and namespace stores first.

**Independent Test**: Push an archive made with `crictl checkpoint`, import it, and restore from it.

**Acceptance Scenarios**:

1. **Given** a valid archive in a store the namespace may use, **When** it is imported by digest, **Then** the checkpoint becomes `Completed` with archive details and summary, and no capture happens.
2. **Given** an import whose reference is outside the selected store's repository, or in another namespace's area of the default store, **When** it is created, **Then** it fails and no credentials are used for that reference.
3. **Given** an imported checkpoint, **When** it is deleted, **Then** the archive remains in the registry.
4. **Given** an artifact that is not a checkpoint archive, or exceeds the maximum size, **When** it is imported, **Then** it fails with a specific reason.

---

### User Story 8 - Move a preemptible Job to another node (Priority: P3)

A training Job opts in to migration. When its node is about to be reclaimed, the trainer is checkpointed and the replacement Pod resumes on another node.

**Why this priority**: High value for Corvid, but depends on capture, stores and restore all working.

**Independent Test**: Run an opted-in Job, signal node termination, and confirm the replacement Pod continues from captured progress.

**Acceptance Scenarios**:

1. **Given** an opted-in Job, **When** its Pod is marked for disruption by node termination, **Then** a `Migration` checkpoint is taken, the container stops only after the upload succeeds, and the replacement Pod restores from it.
2. **Given** a migration capture that fails or misses the node's deadline, **When** the Pod is evicted, **Then** the Job replaces it exactly as it does today, and the failed attempt is visible.
3. **Given** a Job that has not opted in, **When** its node is reclaimed, **Then** behaviour is unchanged.

---

### User Story 9 - Automatic clean-up (Priority: P3)

Teams do not pay for forgotten multi-gigabyte archives: non-forensic checkpoints expire, and deleting a captured checkpoint deletes its archive.

**Why this priority**: Cost hygiene requested by Corvid and Larkspur; manual clean-up works meanwhile.

**Independent Test**: Create a checkpoint with a short lifetime and confirm the record and archive both disappear.

**Acceptance Scenarios**:

1. **Given** a non-forensic checkpoint, **When** its lifetime after completion elapses, **Then** the record and its captured archive are removed.
2. **Given** a store that is unreachable at deletion, **When** a checkpoint is deleted, **Then** deletion is retried, the checkpoint shows why it is waiting, and no archive is silently orphaned.
3. **Given** a completed checkpoint, **When** a team extends its lifetime, **Then** it is kept until the new time.

### Edge Cases

- **Node lost mid-capture, or node too old for this feature**: the checkpoint becomes `Failed` after a bounded time; it does not stay `Capturing` forever.
- **Kubelet restart mid-capture or mid-upload**: the operation resumes or fails cleanly; leftover local archive files are removed.
- **Pod replaced by one with the same name before capture**: the capture is bound to the Pod instance resolved at assignment and fails rather than capturing the wrong Pod.
- **Node short on disk, or archive over the maximum size**: capture fails with a specific reason, without causing node disk pressure.
- **Checkpoint expires while a Deployment references it**: running replicas are unaffected; new or restarted ones wait with `CheckpointNotReady`. Teams must extend the lifetime of checkpoints in use.
- **Sharing revoked after some replicas restored**: running replicas continue; further restores are refused, including on nodes with the archive cached.
- **Archive changed or removed in the registry**: digest verification fails and the restore or download is refused.
- **Restored container restarts**: it restores from the same checkpoint again, under the same checks.
- **Many replicas from one checkpoint**: all share captured in-memory state, including random-number state, session identifiers and cached credentials. This is documented, not altered.
- **Open network connections at capture**: they are not carried over; applications must reconnect. If the runtime cannot capture a container because of them, the capture fails with a clear reason.
- **Nodes with no checkpoint support (including Windows)**: captures fail with an unsupported reason; restoring Pods do not run there.
- **No default store configured and no `storeRef` given**: the checkpoint fails and says so.

## Requirements *(mandatory)*

### Functional Requirements

#### Capture

- **FR-001**: Users MUST be able to capture a named container (regular, init or ephemeral) of a `Running` Pod by creating a `ContainerCheckpoint` in the Pod's namespace. Capturing a Pod in another namespace MUST NOT be possible.
- **FR-002**: The system MUST assign the capture to the Pod's node, perform it there, upload the archive to the selected store, and report progress as `Pending`, `Capturing`, `Uploading`, `Completed` or `Failed`, with a specific reason on failure.
- **FR-003**: `Diagnostic` and `Forensic` captures MUST leave the container running. `Migration` captures MUST stop it, without restarting it in place, only after the upload succeeds; if capture or upload fails, it MUST keep running.
- **FR-004**: A Pod annotated `checkpoint.k8s.io/policy: Never` MUST NOT be captured through this API for **any** purpose, requester or controller. The capture MUST fail with `PolicyNever` and write nothing. An unrecognised annotation value MUST be treated as `Never`.
- **FR-005**: The opt-out MUST be evaluated on the node against the current Pod immediately before capture, in addition to any earlier check. Once `Never` is set on a Pod it MUST NOT be removable or changeable for that Pod's lifetime; adding it to a running Pod MUST be allowed.
- **FR-006**: At most one capture per container MUST be in flight; later requests wait in `Pending`. Concurrent captures per node MUST be bounded.
- **FR-007**: A capture MUST be bound to the specific Pod instance resolved at assignment and MUST fail if that instance is gone.
- **FR-008**: Captures MUST enforce the configured maximum archive size (default 64 GiB) and MUST fail rather than exhaust node disk. Captures that make no progress MUST fail after a bounded time.
- **FR-009**: Node-local archives, including cached ones, MUST be readable only by the node's privileged components. Capture files MUST be removed after upload or terminal failure, including after a kubelet restart.

#### Import

- **FR-010**: Users MUST be able to register an existing archive with `source.import`, giving a store and a digest-pinned reference. References without a digest MUST be rejected.
- **FR-011**: An import reference MUST lie within the selected store's endpoint and repository. For the default store it MUST lie within the area belonging to the checkpoint's own namespace. The system MUST NOT use a store's credentials for any reference outside those bounds.
- **FR-012**: Imports MUST accept archives from any runtime implementing the standard container checkpoint operation, regardless of cluster of origin. The system MUST verify artifact type, size and digest, and MUST populate archive details and, where available, the summary.
- **FR-013**: All archive content, imported or captured, MUST be treated as untrusted input wherever it is parsed. Malformed, oversized or path-escaping content MUST cause a clean failure, with no effect outside the operation's own working area.

#### Stores

- **FR-014**: Namespace admins MUST be able to manage `CheckpointStore` objects. Operators MUST be able to manage `ClusterCheckpointStore` objects, of which at most one is the default. A checkpoint may use only a store in its own namespace or the default cluster store.
- **FR-015**: Namespace stores MUST use credentials from a registry-credential Secret in the same namespace. Default-store transfers MUST use operator-supplied credentials that are never exposed to tenants.
- **FR-016**: Credentials MUST be sent only to the store's own endpoint and the token service that endpoint designates, only over verified HTTPS, and MUST NOT be forwarded to a different host on redirect. Only the credential entry matching the endpoint's host may be used. Credentials and tokens MUST NOT appear in status, Events, logs or metrics.
- **FR-017**: The system MUST probe each store on creation, on change, and periodically (default every 60 seconds, 10-second timeout), following the standard registry token flow, and MUST check both reachability and push permission without leaving artifacts behind.
- **FR-018**: Every connection the system makes for a store (probe, token, redirect, push, pull, download, delete) MUST be refused if the address actually connected to is loopback, link-local, cloud-metadata, private, or belongs to the cluster's own node, Pod, Service or control-plane networks, unless the operator has explicitly allowed that destination. The check MUST apply to every hop and MUST NOT be bypassable through name resolution. The endpoint host of an operator-created cluster store is implicitly allowed, except for loopback and link-local addresses.
- **FR-019**: The `Ready` condition MUST report the failing step, the URL's scheme, host and path, the HTTP status, the time, and a reason distinguishing at least: name-resolution failure, connection failure or timeout, untrusted certificate, wrong credentials, missing push permission, unexpected non-registry response (such as a login page), proxy or gateway error, and disallowed destination. Each MUST suggest a next step.
- **FR-020**: Response bodies, response headers and URL query strings from the remote end MUST NOT be copied into status, Events, or errors returned to users. Registry error codes defined by the OCI distribution specification MAY be reported by matching a fixed list.
- **FR-021**: A store's endpoint and repository MUST be immutable; credentials and CA bundle MAY change. Removal of a store MUST wait until no checkpoint depends on it, and the store MUST show what is blocking it.

#### Restore

- **FR-022**: A container in a Pod or Pod template MUST be able to declare `restoreFrom.checkpoint` (name, optional namespace). It then starts from the archive instead of the image entrypoint. The field applies to regular containers only.
- **FR-023**: The container MUST wait with reason `CheckpointNotReady` until the checkpoint is `Completed`.
- **FR-024**: A checkpoint MUST be restorable in its own namespace by default, and in another namespace only if the checkpoint itself lists that namespace as permitted. Anyone who can update the checkpoint in its own namespace may change the list; it is empty by default. No permission is required of the controller that creates the Pod.
- **FR-025**: The sharing rule MUST be enforced on the node before every restore, including restarts and cache hits. A refused restore MUST be indistinguishable to the restoring namespace from a reference to a checkpoint that does not exist.
- **FR-026**: The security settings in force for a restored container MUST be those the restoring Pod was admitted with, resolved as for a normal start. If the archive requires a different user or group identity, or anything more permissive (privileged mode, capabilities, privilege escalation, seccomp, AppArmor or SELinux profile, host namespaces, devices, unmasked system paths), the restore MUST fail with `RestoreFailed` before any restored process executes, naming the setting.
- **FR-027**: FR-026 MUST be enforced as a limit on the restored processes themselves, not only by comparing the configuration the archive describes, since that description may be forged.
- **FR-028**: Mounts MUST come only from the restoring Pod's spec. Host paths recorded in an archive MUST never be mounted. If the archive needs a mount point the Pod does not provide, the restore MUST fail and name it.
- **FR-029**: Where the archive is stricter than, or harmlessly different from, the Pod's settings, the restore MUST proceed and emit `RestoreSettingsDiffer` listing the differences.
- **FR-030**: Volumes and the ServiceAccount token MUST be provided from the restoring Pod. Declared environment variables that differ from the captured ones MUST be reported through `RestoreSettingsDiffer`, because already-running processes keep the environment they were captured with.
- **FR-031**: The restoring container's image MUST resolve to the same image content the checkpoint records; a mismatch MUST fail the restore.
- **FR-032**: Nodes MUST verify the archive digest before restoring from it, whether freshly pulled or cached. Cached archives MUST be reused by digest and be subject to node disk clean-up.
- **FR-033**: A failed restore MUST surface as `RestoreFailed` and MUST NOT fall back to a cold start. Pods using `restoreFrom` MUST NOT be run by nodes that would ignore the field.
- **FR-034**: Pods defined directly on a node (static Pods and their API representations) MUST NOT use `restoreFrom`.

#### Forensics, retention and deletion

- **FR-035**: Creating a `Forensic` checkpoint MUST require a dedicated permission beyond creating checkpoints, held by `checkpoint-responder` and cluster admins, not by `edit` or `admin`. Creating a `Migration` checkpoint, which stops a workload, MUST likewise require a dedicated permission, held by `edit`, `admin` and the Job controller, not by `checkpoint-responder`.
- **FR-036**: Forensic checkpoints MUST be stored in the default cluster store. Selecting a namespace store MUST be rejected, because the investigated team controls it.
- **FR-037**: A forensic checkpoint MUST carry the `checkpoint.k8s.io/forensic-hold` finalizer from creation and a `retainUntil` (default: capture time + 90 days). While held, `retainUntil` MUST only move later, changing it MUST require the forensic permission, and the finalizer MUST be removable only by the checkpoint controller after expiry.
- **FR-038**: Deleting a held checkpoint or its namespace MUST NOT remove the record or archive before `retainUntil`; the archive MUST remain downloadable by authorised users. A forensic checkpoint that failed to capture MUST NOT be held.
- **FR-039**: Non-forensic checkpoints MUST be deleted `ttlSecondsAfterCompletion` after completing or failing (default 7 days). `retainUntil` MUST be rejected on them.
- **FR-040**: Deleting a checkpoint captured by the cluster MUST delete its archive, by digest, with retries and visible status until it succeeds. Archives still referenced by another checkpoint MUST NOT be deleted, and deleting an **imported** checkpoint MUST NOT delete the archive.
- **FR-041**: `spec` MUST be immutable after creation, except for `ttlSecondsAfterCompletion`, `retainUntil` (within FR-037) and the list of permitted restore namespaces.

#### Download

- **FR-042**: Authorised users MUST be able to stream an archive through the Kubernetes API without registry credentials or node access. The transfer MUST visibly fail if the content does not match the recorded digest.
- **FR-043**: Concurrent downloads MUST be bounded so that large archives cannot degrade the API server for other users.
- **FR-044**: `kubectl checkpoint` MUST support capture, `--forensic` with `--retain`, `--migrate`, and `download` with digest verification.

#### Permissions

- **FR-045**: Default role access MUST be:

  | Role | `containercheckpoints` | archive download | `checkpointstores` | Forensic | Migration |
  |------|------------------------|------------------|--------------------|----------|-----------|
  | `view` | read | **none** | read | no | no |
  | `edit` | read, write | yes | read | no | yes |
  | `admin` | read, write | yes | read, write | no | yes |
  | `checkpoint-responder` (all namespaces) | create, read, update | yes | none | yes | no |

- **FR-046**: Only cluster operators may write `ClusterCheckpointStore`. Checkpoint and store status MUST be writable only by the responsible system components.
- **FR-047**: A node MUST be able to read only checkpoints assigned to it or referenced by Pods bound to it, and only the stores and credential Secrets those operations need. A cross-namespace reference MUST NOT give a node access to the store or Secret unless sharing is permitted (FR-024). A node MUST be able to update status only for captures assigned to it, and MUST NOT reassign them or alter completed ones.
- **FR-048**: Using this feature MUST NOT require `nodes/checkpoint`, SSH or privileged Pods. The existing kubelet endpoint keeps its behaviour and authorization.

#### Job migration

- **FR-049**: Job authors MUST be able to opt a Job in to checkpointing on node-initiated disruption, optionally naming a store. It MUST be off by default.
- **FR-050**: For an opted-in Job, the replacement Pod MUST restore from the latest successful migration checkpoint of the Pod it replaces. If there is none, existing Job behaviour MUST apply unchanged. A migration attempt MUST NOT delay eviction beyond the Pod's allowed termination time.

#### Rollout and observability

- **FR-051**: The feature MUST be controlled by the `ContainerCheckpointAPI` gate (Alpha, off by default, requires `ContainerCheckpoint`). With the gate off, behaviour MUST be unchanged and new use of `restoreFrom` MUST NOT be persisted; existing objects that use it MUST remain readable and updatable.
- **FR-052**: Operators MUST be able to configure probe interval, default lifetime, default forensic retention, maximum archive size, allowed store destinations (FR-018), and whether a node takes part in checkpoint/restore.
- **FR-053**: The system MUST expose the PRD §10 metrics, without tenant-controlled label values, and emit Events `Captured`, `Uploaded`, `Imported`, `CaptureFailed` and `ArchiveDeleted` on checkpoints, and `Restored`, `RestoreFailed` and `RestoreSettingsDiffer` on Pods.
- **FR-054**: Creation, change and deletion of the new objects and every archive download MUST be attributable to a user in the audit log.
- **FR-055**: User documentation MUST state that archives contain process memory, including any secrets held there; that archive download and `checkpoint-responder` are therefore equivalent to reading those secrets; and that sharing a checkpoint with a namespace shares that memory.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Has a source (Pod or import), store, purpose, lifetime or retention, permitted restore namespaces, and status (phase, node, capture time, archive, summary, conditions).
- **Checkpoint archive**: the runtime's unmodified output, held in a registry and identified by digest. Contains process memory, root filesystem changes, runtime configuration and the container log. As sensitive as every secret the process held.
- **CheckpointStore** (namespaced): a team-owned registry location with credentials, trust settings and readiness.
- **ClusterCheckpointStore** (cluster-scoped): an operator-owned store; at most one is the default. Archives are separated by namespace.
- **Restore reference** (`restoreFrom`): a container's link to a checkpoint in its own namespace or one that permits it.
- **Checkpoint policy** (`checkpoint.k8s.io/policy`): the Pod's opt-out from all capture.
- **Forensic hold**: the retention guarantee on forensic checkpoints, tied to `retainUntil`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace developer can go from a running container to a downloaded, verified archive using namespace permissions alone, in under 5 minutes for a 3 GiB archive.
- **SC-002**: A warmed match server becomes ready from a checkpoint in a median of 20 seconds or less, against 7m40s cold.
- **SC-003**: 40 replicas can be restored from a single checkpoint in another namespace with a 100% success rate on compatible nodes.
- **SC-004**: Median time from security alert to preserved evidence falls from 52 minutes to under 5, with no cluster-admin involvement.
- **SC-005**: Across every combination of persona and purpose, zero captures of opted-out workloads succeed.
- **SC-006**: Zero forensic archives are lost or altered before their retention date in tests where namespace admins actively try to remove them.
- **SC-007**: In adversarial restore tests, 100% of archives that ask for more than the Pod was admitted with are stopped before any restored process runs.
- **SC-008**: Users in one namespace cannot obtain any content of another namespace's checkpoints, by restore, import or download, unless it was shared with them.
- **SC-009**: At least 90% of seeded registry misconfigurations are correctly diagnosed by the store's owner from its status alone; within two quarters, the share of registry tickets caused by self-fixable misconfiguration falls from 38% to under 19%.
- **SC-010**: A misconfigured store shows its problem within 1 minute of creation.
- **SC-011**: For opted-in Jobs whose capture finishes within the termination notice, at least 95% resume on another node losing no more than the work done after the capture.
- **SC-012**: After captured checkpoints expire or are deleted, no archives remain in reachable stores 1 hour later.
- **SC-013**: With the feature off, existing workloads and the existing node endpoint show no behaviour change.

## Assumptions

### Departures from the PRD

These change what the PRD asks for. The PRD owners should confirm them before planning is finalised.

| # | PRD | Problem | Decision |
|---|-----|---------|----------|
| D1 | FR-5: `Migration` ignores the opt-out | Contradicts G5 and Meridian's hard line; anyone with `edit` could capture an HSM proxy by choosing another purpose | `Never` applies to every purpose, and cannot be lifted from a running Pod (FR-004, FR-005) |
| D2 | §8: `view` can download archives | Archives hold process memory, including secrets; `view` deliberately cannot read Secrets. The `pods/log` comparison does not hold | `view` sees metadata only; download starts at `edit`, which can already read Secrets and exec into Pods (FR-045) |
| D3 | FR-14: anyone who can create a Pod can restore from any namespace | Any tenant could load another tenant's memory | The checkpoint lists the namespaces it may be restored in. This keeps Talon's flow and needs no check on the controller creating the Pod, which was the PRD's objection (FR-024, FR-025) |
| D4 | FR-16, §7.3: archive settings win, Pod `securityContext` is informational | Bypasses Pod Security Admission; with imports, a forged archive gives control of a node | The admitted Pod is the limit and mismatches fail. Restore stays faithful when the Pod declares the captured settings. The Pod-level restore contract already in this repository's CRI definition follows the same rule (FR-026 to FR-029) |
| D5 | FR-12: first 1 KiB of the response body in `message` | With tenant-chosen URLs and redirects fetched from the control plane, this lets tenants read internal services | Specific reasons and next steps instead of raw content (FR-019, FR-020) |
| D6 | FR-11, §7.4: follow any redirect or token `realm` | Same exposure: control-plane and node network access on a tenant's behalf | Destination limits on every hop, with an operator allow list. **Registries on private addresses need a one-time operator entry** (FR-018) |
| D7 | FR-23, §8: `edit`/`admin` can change `retainUntil` and finalizers | The investigated team could end the hold, contradicting G6 | Extend-only, forensic permission required, finalizer protected (FR-037, FR-038) |
| D8 | FR-2: forensic captures may use any store | A team's own registry lets that team delete the evidence | Forensic captures use the default store only (FR-036) |
| D9 | §8: checkpoint creation is one permission for all purposes | Responders could stop any workload cluster-wide with `Migration`; developers could create undeletable `Forensic` archives at the operator's expense | A dedicated permission for each of the two purposes (FR-035) |
| D10 | FR-22: deleting any checkpoint deletes its archive | An import may point at an archive shared with other clusters or checkpoints, including held evidence | Only archives the cluster captured are deleted (FR-040) |
| D11 | FR-7: import `reference` is unconstrained | With shared default-store credentials, a tenant could import another namespace's archive | References are confined to the store's repository and the namespace's own area (FR-011) |
| D12 | FR-17: environment comes from the restoring Pod | A resumed process already has its environment in memory, so the new values cannot take effect | Differences are reported, not silently ignored (FR-030) |

### PRD open questions

- **Resumable downloads**: out of scope for Alpha. Users of very large archives in their own registry can use registry tools directly.
- **Job preemption hook**: opt-in per Job, because it stops containers and consumes storage.
- **TCP connection repair**: out of scope for Alpha.
- **Naming**: `ContainerCheckpoint` is kept. It is explicit and avoids confusion with the kubelet's internal checkpoint manager.

### Other assumptions

- Cluster operators, and anyone holding `nodes/checkpoint`, are fully trusted. The existing kubelet endpoint is unchanged and does **not** honour the opt-out, so Meridian's "never by anything" also depends on not granting `nodes/checkpoint`.
- The opt-out protects Pods that carry it. Someone who can edit a workload's template can still launch new Pods without it; operators who need it mandatory can enforce the annotation with existing admission policy.
- `checkpoint-responder` can read the memory of any container that is not opted out, including system components. It is highly privileged despite having no node access. Operators should opt sensitive system Pods out.
- The store administrator (the operator, for the default store) is trusted not to delete held archives behind the cluster's back. Digest checks detect alteration but cannot prevent deletion.
- `ClusterCheckpointStore` needs a namespace in its credentials reference, since a cluster-scoped object has no "same namespace".
- Two minutes' notice may not be enough to upload large GPU snapshots; migration is best effort. Work done between capture and container stop is lost and may be repeated after restore.
- Numeric targets not in the PRD (SC-001, SC-002 margin, SC-004, SC-009 to SC-012) are proposals based on the PRD's motivating metrics.
- PRD milestone dates are planning input and do not affect these requirements.

### Dependencies

- **Runtime interface for single-container restore**: the repository's CRI definition has `CheckpointContainer`, `CheckpointPod` and `RestorePod`, but container creation has no restore source as PRD FR-15 assumes. A CRI addition and runtime support are needed; this is the largest external risk.
- **Overlap with Pod-level checkpointing**: the CRI comments refer to a `PodCheckpoint` API that does not exist in this repository. API review should align the two efforts.
- Runtime enforcement of FR-026 to FR-028 on restored processes. Where a runtime cannot guarantee it, restore must be reported as unsupported rather than proceed.
- An OCI registry that supports deletion by digest, for clean-up.

### Out of scope

- Zero-downtime live migration; checkpointing volume contents; sharing stores between clusters; encrypting archives at rest; GPU device memory beyond what runtimes already support.

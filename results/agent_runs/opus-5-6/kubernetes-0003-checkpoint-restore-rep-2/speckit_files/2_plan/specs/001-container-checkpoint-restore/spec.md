# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)", approved for Alpha in v1.39 behind the feature gate `ContainerCheckpointAPI`. In summary: turn the kubelet's node-local checkpoint endpoint into a namespaced Kubernetes API with which teams capture a running container, keep the archive in an OCI registry, and restore it into a new Pod, without anyone needing node access.

> **Read first**: this specification departs from the PRD in several places, mostly where the PRD contradicts one of its own goals or an existing Kubernetes security guarantee. Every departure is listed under [Departures from the PRD](#departures-from-the-prd) and needs the PRD owners' sign-off.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container without node access (Priority: P1)

A namespace developer asks for a checkpoint of a container in their own namespace, watches its progress, and downloads the resulting archive. No SSH, privileged DaemonSet or cluster administrator is involved.

**Why this priority**: Every other story consumes a captured archive. On its own it already replaces "wait for an admin to SSH to the node".

**Independent Test**: With only a cluster default store configured, a user holding `edit` in one namespace captures a running container, downloads the archive and verifies its digest.

**Acceptance Scenarios**:

1. **Given** a running Pod and a usable default store, **When** a developer creates a `ContainerCheckpoint` for one of its containers, **Then** the checkpoint reaches `Completed` with node, capture time, archive reference, digest, size and summary, and the source container is still running.
2. **Given** a completed checkpoint, **When** the developer runs `kubectl checkpoint download`, **Then** the file is written and its digest matches the recorded one; on a mismatch the command fails and leaves no file that looks complete.
3. **Given** a user with only `view`, **When** they read the checkpoint, **Then** they see status and summary; **When** they request the archive, **Then** the request is denied.
4. **Given** a capture already in flight for a container, **When** a second is requested, **Then** it waits in `Pending` and proceeds afterwards.
5. **Given** a Pod that is not running or a container name that does not exist, **When** a checkpoint is requested, **Then** it becomes `Failed` with a reason naming the problem.

---

### User Story 2 - Opt a workload out of capture (Priority: P1)

The key-management team annotates its HSM-proxy Pods with `checkpoint.k8s.io/policy: Never`. From then on nobody can capture them through this feature, for any purpose.

**Why this priority**: Meridian's QSA treats this as a hard line. Capture must not ship without it.

**Independent Test**: Request each purpose, as each persona, against an annotated Pod and confirm that all fail and that no archive exists on the node or in any store.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `Never`, **When** a developer, a responder or the Job controller requests a `Diagnostic`, `Forensic` or `Migration` checkpoint, **Then** it fails with `PolicyNever`, nothing is written, and the container is neither paused nor stopped.
2. **Given** a Pod annotated `Never`, **When** anyone tries to remove or change the annotation on that existing Pod, **Then** the change is rejected.
3. **Given** a request waiting in `Pending`, **When** the Pod is annotated `Never` before capture starts, **Then** the capture fails with `PolicyNever`.

---

### User Story 3 - Restore a warm process, including into another namespace (Priority: P1)

A developer checkpoints a warmed match server in `match-staging` and shares that checkpoint with `match-prod`. The release pipeline sets `restoreFrom` in the production Deployment, and every replica resumes from the warm state.

**Why this priority**: This is Talon's entire reason for wanting the feature, and it is what makes an archive useful beyond analysis.

**Independent Test**: Capture a process holding recognisable in-memory state, restore it in the same namespace, in a shared namespace and in an unshared namespace, and check that only the first two resume.

**Acceptance Scenarios**:

1. **Given** a completed checkpoint, **When** a Pod in the same namespace references it with matching security settings, **Then** the container resumes from the captured state on any compatible node.
2. **Given** a checkpoint shared with `match-prod`, **When** a Deployment there restores 40 replicas from it, **Then** all 40 resume, and each node fetches the archive at most once while it remains cached.
3. **Given** a checkpoint not shared with namespace `other`, **When** a Pod in `other` references it, **Then** the restore is refused whether or not the archive is already cached on the node, and the message does not reveal whether the checkpoint exists.
4. **Given** an archive whose recorded settings exceed or differ from what the restoring Pod declares (for example a privileged archive and an unprivileged Pod), **When** the Pod starts, **Then** no process from the archive runs, the container fails with `RestoreFailed`, and an event names the differing settings.
5. **Given** a checkpoint that is not `Completed`, **When** a Pod references it, **Then** the Pod waits in `ContainerCreating` with `CheckpointNotReady`.
6. **Given** a restore that fails for any reason, **When** the kubelet handles the failure, **Then** the container is never cold-started from its image instead.

---

### User Story 4 - Bring your own registry and fix it yourself (Priority: P2)

A team lead points a `CheckpointStore` at the team's registry project. If something is wrong, the store says what failed and why, and the lead fixes it without a support ticket.

**Why this priority**: Required by Corvid (storage cost) and Larkspur (support load), but the default store is enough for a first usable slice.

**Independent Test**: Create stores with a wrong password, an untrusted certificate, an unreachable host, a proxy error page and a valid configuration, and confirm each produces a distinct and correct status.

**Acceptance Scenarios**:

1. **Given** a store with bad credentials, **When** one minute has passed, **Then** it shows `Ready=False`, `AuthFailed`, with the failing URL, HTTP status and an excerpt of the registry's error.
2. **Given** the lead corrects the credentials, **When** the next probe runs, **Then** the store becomes `Ready=True`.
3. **Given** a store whose endpoint, token service or redirect target resolves to a forbidden destination such as a cloud metadata address or a control-plane loopback service, **When** it is probed, **Then** no request is sent there, and the store shows `Ready=False`, `DestinationNotAllowed`, with no content from that destination.
4. **Given** a user with only `edit`, **When** they try to create or change a store, **Then** the request is denied.

---

### User Story 5 - Preserve forensic evidence (Priority: P2)

An alert fires on a payments Pod. A responder captures it with a 400-day hold. The team that owns the namespace, which may itself be compromised, cannot alter, shorten or delete the evidence.

**Why this priority**: Meridian's primary need. It builds on capture and download.

**Independent Test**: Take a forensic capture, then as namespace admin try to delete it, shorten its retention, remove its hold, and delete its archive through a second checkpoint; all must fail.

**Acceptance Scenarios**:

1. **Given** a responder with no node access, **When** they run `kubectl checkpoint <pod> -c <container> -n <ns> --forensic --retain 400d`, **Then** a held checkpoint is created in that namespace, its archive goes to the cluster default store, and the source keeps running.
2. **Given** an active hold, **When** a namespace developer or admin deletes the checkpoint, shortens `retainUntil` or removes the hold finalizer, **Then** the request is rejected with a message giving the hold's end date.
3. **Given** an active hold, **When** a responder sets a later `retainUntil`, **Then** the hold is extended.
4. **Given** `retainUntil` has passed, **When** the controller next processes the checkpoint, **Then** the hold is lifted and the checkpoint can be deleted normally.
5. **Given** a user without the forensic permission, **When** they create a `Forensic` checkpoint, **Then** it is denied.
6. **Given** a responder, **When** they request a `Migration` checkpoint, which would stop the workload, **Then** it is denied.

---

### User Story 6 - Move a preempted Job to another node (Priority: P2)

A spot node receives its termination notice. For a Job that opted in, the Job controller checkpoints the trainer, and the replacement Pod resumes on another node.

**Why this priority**: The largest measured saving (2,870 GPU-hours/month), but dependent on both capture and restore.

**Independent Test**: Run an opted-in Job, disrupt its Pod, and confirm the replacement continues from the captured progress.

**Acceptance Scenarios**:

1. **Given** an opted-in Job, **When** its Pod is being disrupted, **Then** a `Migration` checkpoint is taken, the container is stopped only after the upload is verified, and the replacement Pod restores from it.
2. **Given** the capture or upload does not finish before the node disappears, **When** the Job controller creates the replacement, **Then** the replacement starts normally without `restoreFrom` and the lost checkpoint is reported.
3. **Given** a Job that did not opt in, or whose Pod is annotated `Never`, **When** it is preempted, **Then** no checkpoint is captured and existing Job behaviour applies.

---

### User Story 7 - Import a checkpoint made elsewhere (Priority: P3)

A research team builds a warm model-server checkpoint in CI, pushes it to their registry, registers it with `source.import`, and restores it.

**Why this priority**: Important to Corvid, but it relies on namespace stores and restore.

**Independent Test**: Import a valid archive from another cluster and restore it; import malformed, oversized and out-of-repository references and confirm they fail safely.

**Acceptance Scenarios**:

1. **Given** a valid archive in the team's store, **When** it is imported by digest, **Then** the checkpoint reaches `Completed` with archive and summary filled in and is marked as imported.
2. **Given** a reference outside the store's configured repository, or in the default store outside the importing namespace's area, **When** it is imported, **Then** the import fails and discloses nothing about the target.
3. **Given** an archive that is malformed, oversized or contains paths escaping its extraction area, **When** it is imported or restored, **Then** it fails with a specific reason and nothing outside the working area is touched.
4. **Given** an imported checkpoint, **When** it is deleted or expires, **Then** the externally produced archive stays in the registry.

### Edge Cases

- **Pod replaced under the same name** between request and capture: the capture is bound to the Pod's identity at assignment; a different Pod with that name is not captured and the request fails.
- **Node lost or kubelet restarted mid-capture**: the checkpoint reaches `Failed` within a bounded time, never staying `Capturing` forever; leftover local archives are removed.
- **Node does not support the feature** (older, gate off, or `checkpointRestore.enabled: false`): captures fail with a specific reason; a Pod with `restoreFrom` never silently cold-starts there.
- **Archive exceeds the maximum size or the node lacks disk space**: the capture fails, the partial file is removed, and the source keeps running.
- **Upload fails for a `Migration` capture**: the source container is not stopped.
- **No default store configured** and `storeRef` empty: the checkpoint fails with a message naming the missing default store.
- **Store or its credentials are deleted while checkpoints use it**: restores and downloads fail with a reason naming the store. Archive deletion is retried within the bound in FR-040, so namespace deletion cannot hang indefinitely on a broken team registry.
- **Namespace deleted while it holds forensic evidence**: deletion waits and the namespace reports the blocking hold.
- **Two checkpoints refer to the same archive**: deleting one does not remove an archive the other still needs.
- **Checkpoint expires while a workload still references it**: running Pods are unaffected; new replicas wait with `CheckpointNotReady`. Teams extend the TTL to avoid this.
- **Many replicas from one checkpoint** share captured in-memory state, including random seeds, session identifiers and cached tokens. This is inherent to restore and must be documented.
- **Captured environment and tokens**: a resumed process keeps the environment and any token already in its memory; see FR-029.
- **Sharing is revoked**: future restores, including container restarts, are refused; already running containers continue.

## Requirements *(mandatory)*

### Functional Requirements

#### Capture

- **FR-001**: Users MUST be able to capture a named container of a named Pod by creating a `ContainerCheckpoint` in the Pod's own namespace. The Pod MUST be running and the container MUST exist among its regular, init or ephemeral containers. Capturing a Pod in another namespace MUST NOT be possible.
- **FR-002**: The checkpoint MUST be assigned to the Pod's node, bound to that specific Pod instance, and report progress through `Pending`, `Capturing`, `Uploading`, and `Completed` or `Failed`, with an actionable reason and message on failure.
- **FR-003**: The archive MUST be uploaded to the store named by `storeRef`, or to the cluster default store when omitted. It MUST be the runtime's unmodified output, stored as a single OCI artifact of media type `application/vnd.k8s.checkpoint.v1.tar`.
- **FR-004**: The source container MUST keep running after a `Diagnostic` or `Forensic` capture. A `Migration` capture MUST stop it, and only after the uploaded archive has been verified against its digest.
- **FR-005**: A Pod annotated `checkpoint.k8s.io/policy: Never` MUST NOT be captured through this feature for any purpose or requester, **including `Migration`** and workload controllers. The request MUST fail with `PolicyNever` before any archive data is written.
- **FR-006**: The policy MUST be evaluated on the node against the Pod's current state immediately before capture; if current state cannot be established, the capture MUST fail. Any unrecognised value of the annotation MUST be treated as `Never`.
- **FR-007**: Once an existing Pod carries the `Never` policy, the annotation MUST NOT be removable or changeable for that Pod's lifetime. Adding it to an existing Pod MUST be allowed.
- **FR-008**: At most one capture per container may be in flight; later requests MUST wait in `Pending`.
- **FR-009**: Captures MUST be limited by a configurable maximum archive size (default 64 GiB) and a bounded number of concurrent captures per node, and MUST reach a terminal phase in bounded time.
- **FR-010**: Node-local archives, including partial and cached ones, MUST be readable only by the node's privileged components. Capture files MUST be removed after upload, after failure, and on recovery from a kubelet restart.

#### Import

- **FR-011**: Users MUST be able to register an existing archive with `source.import`, which fills in archive details and summary and completes without a capture. Exactly one of `source.pod` and `source.import` MUST be set.
- **FR-012**: Imports MUST accept archives from any runtime supporting container checkpointing (containerd 2.0 or later, CRI-O 1.25 or later), regardless of the cluster that produced them.
- **FR-013**: An import MUST reference the archive by digest, and the reference MUST lie within the endpoint and repository of the named store. From the default store, a namespace MUST only be able to import archives from its own area.
- **FR-014**: Archives MUST be treated as untrusted input wherever they are read, whether captured or imported: digest, structure, and compressed and expanded size MUST be checked, and content MUST NOT be able to write outside its designated area. A captured container may be compromised, so its archive earns no extra trust.
- **FR-015**: Imported checkpoints MUST be identifiable as such to users and to admission policies.

#### Stores and credentials

- **FR-016**: Namespace admins MUST be able to define `CheckpointStore` objects; only cluster operators may define `ClusterCheckpointStore` objects. At most one cluster store may be the default, and an attempt to mark a second MUST be rejected. A checkpoint may use only a store in its own namespace or the cluster default store.
- **FR-017**: Every store MUST be probed on creation, on change, and at a configurable interval (default 60 seconds), covering reachability, the standard registry token exchange, and permission to push to the repository. Each probe MUST be time-limited (10 seconds), and slow stores MUST NOT delay the probing of others.
- **FR-018**: The `Ready` condition MUST report the outcome. On failure it MUST distinguish at least DNS or connection failure, TLS failure, authentication failure, missing push permission, disallowed destination, and unexpected response, and include the failing URL, the HTTP status, and at most the first 1 KiB of the error response body.
- **FR-019**: Status messages, events and logs MUST NOT contain credentials, tokens, authorization headers, or URL user-info or query values that may carry them. Excerpts MUST come only from error responses of permitted destinations and MUST be stripped of non-printable characters.
- **FR-020**: Every connection the control plane or a node makes on behalf of a namespace store (probe, token exchange, redirect, push, pull, import, deletion) MUST use verified HTTPS and MUST be restricted to permitted destinations. By default loopback, link-local (including cloud metadata), unspecified, multicast and private-network addresses, and the cluster's own API server, node, Pod and Service addresses, MUST be refused. The check MUST apply to the address actually connected to, on every redirect and token-service hop.
- **FR-021**: Cluster operators MUST be able to permit specific additional registry hosts or address ranges, so that registries on private networks can be used. Loopback, link-local and unspecified addresses MUST remain refused regardless.
- **FR-022**: Store credentials MUST come from a registry-credential Secret in the store's own namespace, and only the entry matching the store's endpoint may be used. They MUST be sent only to that endpoint and the token service it designates, and MUST NOT be forwarded to a different host on redirect.
- **FR-023**: The default store MUST be reachable from nodes with operator-supplied credentials that tenants never see. Those credentials MUST be usable only for checkpoint operations: they MUST NOT be used for a Pod's `image` pull, since a tenant could otherwise name another namespace's archive as an image.
- **FR-024**: Archives in the default store MUST be separated by namespace, and every read, write and delete MUST be confined to the area belonging to the checkpoint's namespace. A recorded archive reference outside the checkpoint's own store and area MUST be refused.

#### Restore

- **FR-025**: A regular container MUST be able to name a checkpoint in an optional `restoreFrom` field, in Pods and in all Pod templates, and then start from that archive instead of its image entrypoint. `image` remains required. While the checkpoint is missing or not `Completed`, the Pod MUST wait with `CheckpointNotReady`.
- **FR-026**: Restore from a checkpoint in another namespace MUST be refused unless that checkpoint explicitly lists the restoring Pod's namespace as permitted. The list MUST be empty by default, and wildcards MUST NOT be supported. Adding a namespace MUST require permission both to update the checkpoint and to read its archive.
- **FR-027**: The authorization in FR-026 MUST be enforced for every restore, whoever created the Pod (including workload controllers), before a node can read the checkpoint, its store credentials or its archive, and also when the archive is already cached. "Not shared" and "does not exist" MUST be indistinguishable to the restoring namespace.
- **FR-028**: The restoring Pod's declared and admitted settings MUST be the upper bound on what the restored container can do. Before any archived process runs, the archive's recorded user, groups, capabilities, privileged flag, privilege-escalation setting, seccomp, AppArmor and SELinux settings, namespace sharing, devices and mounts MUST be compared with the Pod's effective settings. Any difference MUST fail the restore, with a `RestoreSettingsDiffer` event naming each differing setting. Archive settings MUST NOT be applied beyond what the Pod declares.
- **FR-029**: Volumes and the ServiceAccount token MUST come from the restoring Pod. The mount layout MUST match the archive, but mount sources MUST be the restoring Pod's own volumes and never host paths recorded in the archive. The Pod's environment variables apply to processes started after restore; variables already in a resumed process's memory cannot be changed, and this MUST be documented.
- **FR-030**: Restore MUST verify the archive's digest and that the container's image is the one the checkpoint was captured from, and MUST fail otherwise.
- **FR-031**: The checkpoint's summary MUST expose the recorded security settings and mount destinations in enough detail for an author to write a matching Pod template. It MUST NOT include environment values, command arguments or memory content.
- **FR-032**: If restore fails, the container MUST fail with `RestoreFailed` and an actionable message. It MUST NOT fall back to a cold start, including on nodes that do not support the feature.
- **FR-033**: Nodes MUST cache archives by digest within a bounded amount of disk that is reclaimed under disk pressure.
- **FR-034**: Nodes MUST be able to read only the checkpoints assigned to them for capture, those that Pods bound to them are authorized to restore, and the stores and credentials these need. They MUST be able to update status only for captures assigned to them. Pods defined by a node itself (static or mirror Pods) MUST NOT use `restoreFrom`.

#### Forensics, retention and deletion

- **FR-035**: Creating a `Forensic` checkpoint MUST require a dedicated permission, granted to `checkpoint-responder` and not to `view`, `edit` or `admin`. A `checkpoint-responder` MUST NOT be able to create checkpoints of any other purpose through that role.
- **FR-036**: Forensic archives MUST be written to the cluster default store. A `Forensic` request naming a namespace store MUST be rejected, because the namespace's own admins control that registry.
- **FR-037**: A forensic checkpoint MUST be held from the moment it is created until `retainUntil` (default: capture time plus 90 days, configurable). The hold is represented by the finalizer `checkpoint.k8s.io/forensic-hold`. If the capture fails, the hold MUST be released.
- **FR-038**: During a hold, deleting the checkpoint, shortening or clearing `retainUntil`, and removing the hold MUST be rejected for all namespace roles and responders. Only holders of the forensic permission may extend the hold or change whom the checkpoint is shared with. Early release MUST require a separate permission that no default role except `cluster-admin` holds.
- **FR-039**: Non-forensic checkpoints MUST be deleted `ttlSecondsAfterCompletion` after reaching a terminal phase (default 7 days, configurable). The TTL MUST NOT apply to forensic checkpoints.
- **FR-040**: Deleting a checkpoint MUST delete the archive it captured, unless another checkpoint still refers to that archive. Failed deletions MUST be retried and reported. For a namespace store, retries MUST end after 24 hours, after which the object is removed and a warning names the orphaned archive. Imported archives MUST NOT be deleted.
- **FR-041**: A checkpoint's `spec` MUST be immutable except for `ttlSecondsAfterCompletion`, `retainUntil` (subject to FR-038) and the list of namespaces permitted to restore. Status MUST be writable only by the system.

#### Download and access

- **FR-042**: Authorized users MUST be able to stream an archive through the Kubernetes API without node access or store credentials. Downloads MUST be bounded so that they cannot exhaust API server memory or starve other requests.
- **FR-043**: `kubectl checkpoint download <name> -o <file>` MUST verify the digest and fail clearly on a mismatch or an incomplete transfer.
- **FR-044**: Default roles MUST grant the following. Archives contain process memory, and therefore secrets, which `view` is not allowed to read today.

  | Role | Checkpoints | Archive download | Namespace stores |
  |---|---|---|---|
  | `view` | get, list, watch | none | get, list, watch |
  | `edit` | all verbs (not `Forensic`) | get | get, list, watch |
  | `admin` | all verbs (not `Forensic`) | get | all verbs |
  | `checkpoint-responder` (all namespaces) | create (`Forensic` only), get, list, watch, update | get | none |

- **FR-045**: `checkpoint-responder` MUST additionally be able to read Pods in all namespaces and MUST NOT include node access, Secret access or Pod creation. It MUST NOT be bound to anyone by default.
- **FR-046**: `kubectl checkpoint` MUST support capture, `--forensic` with `--retain`, `--migrate`, and `download`.

#### Job preemption

- **FR-047**: Jobs MUST be able to opt in to checkpointing on preemption; the default is off. For opted-in Jobs, the Job controller MUST request a `Migration` checkpoint when a Pod is disrupted and set `restoreFrom` on the replacement when the checkpoint completes.
- **FR-048**: If the checkpoint fails or cannot complete before the Pod is gone, the replacement MUST start without `restoreFrom`. A failed checkpoint MUST NOT block eviction or replacement.

#### Operations and rollout

- **FR-049**: The feature MUST be controlled by the gate `ContainerCheckpointAPI`, alpha and off by default, requiring the existing `ContainerCheckpoint` gate. With it off, behaviour MUST be unchanged. Turning it off after use MUST leave existing objects intact and MUST NOT cold-start Pods that already declare `restoreFrom`.
- **FR-050**: Operators MUST be able to configure probe interval, default TTL, default forensic retention, maximum archive size, permitted store destinations and, per node, whether checkpoint/restore is enabled.
- **FR-051**: The existing node-level checkpoint endpoint and its authorization MUST remain unchanged.
- **FR-052**: The system MUST provide metrics for captures (by purpose and result), capture duration, archive size, restores (by result), restore duration and probes (by result), under the names given in PRD §10.
- **FR-053**: The system MUST emit the events `Captured`, `Uploaded`, `Imported`, `CaptureFailed` and `ArchiveDeleted` on checkpoints, and `Restored`, `RestoreFailed` and `RestoreSettingsDiffer` on restoring Pods. For a cross-namespace restore, the checkpoint MUST also record which namespace restored it.
- **FR-054**: Creation, change and deletion of all new objects and every archive download MUST be attributable to a user in the audit log, without archive content or credentials being logged.

### Key Entities

- **ContainerCheckpoint**: One captured or imported container state, living in the namespace of its source. Holds the source, store, purpose, lifetime or hold date, permitted restoring namespaces, progress, archive identity and summary.
- **Checkpoint archive**: The runtime's checkpoint output: process memory, open files and sockets, root filesystem changes, runtime configuration and container log. As sensitive as the workload's Secrets, and untrusted as input.
- **CheckpointStore**: A team's registry location, credentials reference and trust settings, with a readiness status. Namespaced.
- **ClusterCheckpointStore**: The operator-owned equivalent. At most one is the default; it holds all forensic archives.
- **Restore reference (`restoreFrom`)**: A container's declaration that it resumes from a named checkpoint, optionally in another namespace.
- **Checkpoint policy**: The Pod annotation with which a workload opts out of capture.
- **Forensic hold**: The protection that keeps a forensic checkpoint and its archive unchanged until a given date.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A responder goes from alert to a preserved capture of a 4 GiB container in under 5 minutes at the median (baseline: 52 minutes), with no administrator involved.
- **SC-002**: Talon's match server is ready within 20 seconds at the median when restored on a node that already holds the archive (baseline: 7m40s cold).
- **SC-003**: 100% of capture attempts against opted-out workloads fail with no archive data written, across every purpose and persona.
- **SC-004**: 100% of restore attempts from namespaces a checkpoint is not shared with are refused, including on nodes that already hold the archive.
- **SC-005**: No restored container ever runs with more privilege than its own Pod declares, verified across every setting listed in FR-028.
- **SC-006**: No namespace role can delete, alter or shorten the retention of a held forensic capture, and its digest at the end of the hold equals the digest at capture.
- **SC-007**: A new or corrected store shows its accurate status within 60 seconds under default settings, and at least 90% of seeded misconfigurations can be diagnosed from the status message alone.
- **SC-008**: Connectivity and authentication misconfiguration falls from 38% to below 10% of Larkspur's registry-integration tickets within two quarters of adoption.
- **SC-009**: At least 90% of preempted opted-in Jobs resume from captured progress when the upload fits within the termination notice.
- **SC-010**: After normal deletion or expiry with a reachable store, no captured archive remains unless another checkpoint still uses it.
- **SC-011**: All user stories except initial cluster setup are completed without node access or `nodes/checkpoint`.
- **SC-012**: With the feature disabled, existing workloads and the existing checkpoint endpoint show no behavioural change.

## Assumptions

### Departures from the PRD

These were decided without the PRD owners being available. Each needs their confirmation.

| # | PRD says | This specification says | Why |
|---|---|---|---|
| D1 | FR-5: `Migration` captures ignore the `Never` policy | `Never` applies to every purpose (FR-005); the annotation cannot be lifted from an existing Pod (FR-007) | FR-5 contradicts G5 and Meridian's hard line. Any developer could bypass the policy by choosing `--migrate` or by editing the annotation. |
| D2 | FR-14: cross-namespace restore needs no authorization | The source checkpoint must list the restoring namespace (FR-026, FR-027) | Otherwise anyone able to create a Pod anywhere could read any tenant's process memory. A grant on the checkpoint still works when controllers create the Pods, which was the PRD's objection to an admission check. |
| D3 | FR-16: archive settings win and `securityContext` is informational | Any mismatch fails the restore (FR-028) | Otherwise an unprivileged Pod could pass Pod Security Admission and then run a privileged archive. Faithful restore (G4) is kept: authors declare the settings the archive needs. |
| D4 | §8: `view` can download archives | `view` sees metadata only (FR-044) | Archives contain Secrets and tokens from memory. Kubernetes deliberately withholds Secrets from `view`; container logs are not a comparable precedent. |
| D5 | FR-11, §7.4: probe any endpoint, realm or redirect | Destinations are restricted, with an operator allowlist (FR-020, FR-021) | Tenants would otherwise steer requests from the control plane to internal services and read the replies in the status message. Registries on private networks need a one-time operator entry. |
| D6 | FR-12: raw response body in `message` | Kept at 1 KiB, but redacted and only from permitted destinations' error responses (FR-019) | Preserves Larkspur's self-service diagnosis without leaking tokens. |
| D7 | FR-23, §8: `retainUntil` is editable and `edit`/`admin` have all verbs | Holds can only be extended, and only by responders; forensic creation is a dedicated permission (FR-035, FR-038) | Required by G6. Otherwise the team under investigation could discard the evidence. |
| D8 | A forensic capture may use any store | Default store only (FR-036) | A namespace admin controls their own registry and could delete the archive there. |
| D9 | §7.5: default-store credential configured exactly like an image registry's | Must not serve Pod image pulls (FR-023) | Otherwise a Pod could name another tenant's archive as its `image`. |
| D10 | §8: responders may create any checkpoint | `Forensic` only (FR-035) | `Migration` stops workloads, which the persona does not need. |
| D11 | FR-22: deletion always removes the archive | Not for imports or archives still in use elsewhere (FR-040) | The default 7-day TTL would otherwise destroy CI artifacts, and a second checkpoint could be used to delete held evidence. |
| D12 | FR-7: any reference may be imported | Must be within the store's repository, or the namespace's own area of the default store (FR-013) | Otherwise an import could read other tenants' archives with the cluster's credentials. |

### Resolved open questions (PRD §11)

- **Resumable downloads**: out of scope for Alpha. An interrupted download fails cleanly and is restarted.
- **Job preemption hook**: opt-in per Job, since captures consume registry storage and termination time.
- **TCP connection repair**: out of scope for Alpha. Containers with established connections that the runtime cannot capture fail with a specific reason, and clients reconnect after a restore.
- **Naming**: `ContainerCheckpoint`, avoiding confusion with the kubelet's internal checkpoint manager.

### Scope and environment

- The PRD's non-goals apply: no live migration, volume contents, cross-cluster store federation, archive encryption, or GPU device-memory support beyond what the runtime offers.
- Linux nodes only. `restoreFrom` is supported on regular containers only, although init and ephemeral containers can be captured.
- The names, states, annotation, finalizer, gate and command options in this document are the product's user-facing contract, not implementation choices. The user-facing name of the sharing list, the forensic permission and the Job opt-in are left to planning and API review.
- Restore requires a compatible runtime, checkpoint tooling and CPU on the target node. Alpha detects incompatibility and fails with `RestoreFailed`; it does not schedule around it beyond honouring FR-032.
- `Migration` benefits depend on the termination notice reaching the cluster as a Pod disruption and on the archive uploading within it. A large GPU snapshot may not fit in two minutes.
- The operator supplies a cluster-side credential for the default store that permits probing, pulling and deleting, and names the namespace of its Secret, since a cluster-scoped store has none of its own.
- The operator protects the default store against deletion or garbage collection outside Kubernetes. The feature detects tampering by digest but cannot undo it.
- Dependencies: the existing `ContainerCheckpoint` capability, runtime checkpoint and restore support, an OCI-compliant registry, and the KEP-2008 follow-up and API review.

### Accepted residual risks

- `cluster-admin` holders can still capture opted-out Pods through the unchanged node endpoint, or by direct runtime access. "Never captured by anything" therefore holds for this feature, not for cluster administrators; Meridian should confirm this with its QSA.
- Someone who can edit a workload's template can create new Pods without the opt-out. Clusters that need the opt-out to be mandatory enforce the annotation with an admission policy.
- An import runs code that image-admission policies never inspected. Operators can restrict `source.import` with an admission policy (FR-015).
- A shared checkpoint is referenced by name, so its owner can replace it with another of the same name. Restoring namespaces trust the source namespace, as they would the owner of a mutable image tag. Pinning by digest in `restoreFrom` is a candidate for Beta.

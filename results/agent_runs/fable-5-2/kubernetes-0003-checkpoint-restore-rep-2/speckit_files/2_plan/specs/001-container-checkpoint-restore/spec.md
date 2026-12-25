# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local `/checkpoint` endpoint into a first-class, namespaced Kubernetes API: teams capture a running container, store the archive in an OCI registry, and restore it into a new Pod — for warm starts, moving preemptible jobs, promoting a warmed workload between environments, and security forensics — without anyone needing node access. Alpha in v1.39 behind the `ContainerCheckpointAPI` feature gate (off by default)."

PRD requirement numbers (FR-1 … FR-25, G1 … G7, N1 … N5) are cited in parentheses for traceability. Where this specification departs from the PRD, the departure is listed under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container and download it without node access (Priority: P1)

A namespace developer suspects a container is misbehaving, or wants to keep its warmed-up state. They request a checkpoint of that container through the Kubernetes API (or `kubectl checkpoint`), watch it progress to `Completed`, and download the archive to their workstation. They never touch the node and hold no node-level permission.

**Why this priority**: Everything else (restore, forensics, migration) consumes a checkpoint. Capture plus download through the API already replaces today's "ask a cluster admin to SSH to the node" workflow and is the first milestone.

**Independent Test**: With the cluster default store configured, a user holding only `edit` in one namespace creates a checkpoint of a running container, sees it reach `Completed` with an archive reference, digest and size, and downloads an archive whose digest matches.

**Acceptance Scenarios**:

1. **Given** a Running Pod and a user with `edit` in its namespace, **When** the user creates a `ContainerCheckpoint` naming the Pod and one of its containers, **Then** the checkpoint progresses `Pending → Capturing → Uploading → Completed`, records the node, capture time, archive reference, digest, size and a summary, and the container keeps running.
2. **Given** a `Completed` checkpoint, **When** a user permitted to download archives in that namespace runs `kubectl checkpoint download <name> -o file.tar`, **Then** the file is written and its digest matches the digest recorded on the checkpoint; a mismatch is reported as an error and the file is not left looking valid.
3. **Given** a Pod that is not Running, or a container name that does not exist in the Pod, **When** a checkpoint is requested, **Then** it ends `Failed` with a reason and message that name the Pod/container problem.
4. **Given** a capture already in progress for a container, **When** a second checkpoint of the same container is requested, **Then** the second stays `Pending` until the first finishes and is then processed.
5. **Given** a user with no access to the namespace, **When** they try to create, read or download a checkpoint there, **Then** the request is denied.
6. **Given** a user with only `view` in the namespace, **When** they list checkpoints, **Then** they see them and their status; **When** they try to download an archive, **Then** the request is denied.

---

### User Story 2 - Restore a checkpoint into new Pods (warm start) (Priority: P2)

A developer checkpoints a warmed match server in `match-staging`. The team allows `match-prod` to restore that checkpoint. The release pipeline sets `restoreFrom` on the `match-prod` Deployment template, and every new replica resumes from the warm state in seconds instead of warming for minutes.

**Why this priority**: Restore is the reason three of four design partners want the feature (7m40s → 14s for Talon). It depends on Story 1.

**Independent Test**: Capture a container, create a Deployment whose template restores from that checkpoint, and confirm each replica resumes the captured process state rather than running the image entrypoint — in the same namespace, and in a second namespace once the source namespace has allowed it.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint and a Pod in the same namespace whose container sets `restoreFrom` to it, **When** the Pod starts, **Then** the container resumes the captured process state (same process tree, memory, open files) and a `Restored` event is recorded.
2. **Given** a Deployment template with `restoreFrom`, **When** it scales to 40 replicas on different nodes, **Then** every replica restores from the one checkpoint.
3. **Given** a checkpoint in `match-staging` that the source namespace has explicitly made restorable from `match-prod`, **When** a Pod in `match-prod` references it, **Then** the restore proceeds, regardless of which controller or user created the Pod.
4. **Given** a checkpoint in namespace A that has not been made restorable from namespace B, **When** a Pod in B references it, **Then** the container does not start, the Pod reports reason `CheckpointNotPermitted`, and no part of the archive is made available to the Pod.
5. **Given** a referenced checkpoint that does not exist or is not `Completed`, **When** the Pod is scheduled, **Then** it waits in `ContainerCreating` with reason `CheckpointNotReady` and proceeds once the checkpoint completes.
6. **Given** an archive whose recorded runtime settings (user and groups, capabilities, privileged flag, seccomp/AppArmor profiles, host namespace use, mount layout) differ from what the restoring Pod's own spec would produce, **When** the Pod starts, **Then** the container fails with `RestoreFailed`, a `RestoreSettingsDiffer` event lists the differences, and the container never runs with settings the Pod spec did not declare.
7. **Given** a node that cannot restore the archive (runtime mismatch, missing plugin, corrupted or digest-mismatched archive), **When** the Pod starts, **Then** the container fails with `RestoreFailed` and is not cold-started from the image.

---

### User Story 3 - Opt a workload out of checkpointing (Priority: P2)

The key-management team marks its HSM-proxy Pods with `checkpoint.k8s.io/policy: Never`. From then on no one — the team itself, a security responder, or a workload controller moving the Pod — can capture those containers.

**Why this priority**: It is a compliance hard line for a design partner and the only control a workload owner has over a feature that copies process memory. It must ship with capture, not after it.

**Independent Test**: Annotate a Pod, request checkpoints of every purpose as every persona, and confirm each fails with `PolicyNever` and no archive exists on the node or in any store.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** a `Diagnostic`, `Forensic` or `Migration` checkpoint is requested by any user or controller, **Then** it ends `Failed` with reason `PolicyNever`, nothing is written to the node or any store, and the container is not paused or stopped.
2. **Given** such a Pod on a node being reclaimed, **When** the migration hook runs, **Then** no capture occurs and the Pod is handled as it would be without this feature.

---

### User Story 4 - Bring your own registry and see why it does not work (Priority: P3)

A team lead creates a `CheckpointStore` pointing at the team's registry project. Within about a minute the store reports whether it is usable; when it is not, the message says which request failed and what the registry answered, so the team fixes its robot account without a support ticket.

**Why this priority**: Team-owned storage is required by two partners, and self-service diagnosis is the whole ask of a third, but the default store already makes Stories 1–3 usable.

**Independent Test**: Create a store with bad credentials, observe `Ready=False` with a reason and the registry's own error text; fix the credentials and observe `Ready=True`; capture a checkpoint into it.

**Acceptance Scenarios**:

1. **Given** a namespace admin, **When** they create a `CheckpointStore` with a reachable registry and valid push credentials, **Then** it reports `Ready=True` within 70 seconds.
2. **Given** a store whose credentials are rejected, **When** it is probed, **Then** it reports `Ready=False`, reason `AuthFailed`, and a message containing the URL that failed, the HTTP status and up to the first 1 KiB of the response body.
3. **Given** a store that was failing, **When** the team fixes the registry side, **Then** the store turns `Ready=True` at the next probe with no change to the object.
4. **Given** a `Ready` store, **When** a checkpoint in the same namespace names it in `storeRef`, **Then** the archive is stored in that registry using the store's credentials.
5. **Given** a store whose endpoint, a redirect, or a token service address resolves to a destination tenant-defined stores are not allowed to reach (loopback, link-local/instance metadata, cluster-internal or node/control-plane addresses, unless the operator has allowed it), **When** it is probed or used, **Then** no request is sent to that destination, the store reports `Ready=False` with reason `EndpointNotAllowed`, and no response content from that destination appears anywhere in the API.
6. **Given** a user with `edit` but not `admin`, **When** they try to create or change a `CheckpointStore`, **Then** the request is denied.

---

### User Story 5 - Forensic capture with a retention hold (Priority: P3)

An alert fires on a payments container. A security responder — not a cluster admin, with no node access — runs `kubectl checkpoint payments-api-6f8-qwz -c api -n payments --forensic --retain 400d`. The capture is preserved unchanged for 400 days and the SOC downloads it into an analysis sandbox.

**Why this priority**: High value for regulated users (52 minutes median to preserved state today), but it layers retention and a new role on top of Story 1.

**Independent Test**: As a user bound only to `checkpoint-responder`, capture a container in a namespace the user has no other access to, then confirm that neither the namespace's own users nor the responder can delete, shorten or alter the capture before the retention date, and that it can be deleted afterwards.

**Acceptance Scenarios**:

1. **Given** a user bound to `checkpoint-responder`, **When** they request a forensic checkpoint of a container in any namespace, **Then** it is captured non-disruptively, stored in the cluster default store, and carries a retention date (default: capture time + 90 days, or the `--retain` value).
2. **Given** a forensic checkpoint before its retention date, **When** anyone other than a cluster operator tries to delete it, shorten its retention date, or remove its hold, **Then** the object and its archive remain intact.
3. **Given** a forensic checkpoint, **When** a responder moves the retention date later, **Then** the new date applies.
4. **Given** a forensic checkpoint whose retention date has passed, **When** it is deleted, **Then** the object and its archive are removed.
5. **Given** a forensic checkpoint, **When** a responder downloads it, **Then** the archive's digest matches the digest recorded at capture.
6. **Given** a forensic checkpoint, **When** a namespace user without responder permission tries to download it, or any Pod tries to restore from it, **Then** the request is refused.
7. **Given** a user without responder permission, **When** they try to create a checkpoint with purpose `Forensic`, **Then** the request is denied.

---

### User Story 6 - Register an archive produced elsewhere (Priority: P4)

A research team builds warm checkpoints of a model server in CI and pushes them to the team's registry. They create a `ContainerCheckpoint` that imports the artifact and restore it into their inference Deployment.

**Why this priority**: It is one partner's main cross-cluster workflow, but depends on stores (Story 4) and restore (Story 2).

**Independent Test**: Push an archive to a registry by hand, register it by digest through an import, and restore a Pod from it.

**Acceptance Scenarios**:

1. **Given** a `Ready` store in the namespace and an artifact inside that store's repository, **When** a checkpoint is created with an import source naming the artifact by digest, **Then** it becomes `Completed` with archive reference, digest, size and summary filled in, and no container is captured.
2. **Given** an import reference that is outside the named store's endpoint and repository, is not pinned to a digest, is not a checkpoint artifact, or exceeds the maximum archive size, **When** the checkpoint is created, **Then** it is rejected or ends `Failed` with a specific reason, and no credentials are sent anywhere other than the named store.
3. **Given** an imported checkpoint, **When** a Pod restores from it, **Then** the rules of Story 2 apply unchanged — in particular scenario 6: the archive cannot give the container any setting the Pod spec did not declare.
4. **Given** an imported checkpoint, **When** it is deleted, **Then** the registration is removed and the artifact in the team's registry is left in place.

---

### User Story 7 - Move a preempted Job to another node (Priority: P4)

A spot node receives a termination notice. For a Job that has opted in, a `Migration` checkpoint of the trainer is taken, the container stops once the archive is safely stored, the Pod is evicted, and the replacement Pod resumes from the checkpoint on another node.

**Why this priority**: Large measured saving (2,870 GPU-hours/month for one partner), but it is the most integration-heavy story and builds on Stories 1 and 2.

**Independent Test**: Run an opted-in Job, simulate a node termination notice, and confirm the replacement Pod resumes the captured progress on a different node.

**Acceptance Scenarios**:

1. **Given** a Job that has opted in to migration on preemption, **When** its node receives a termination notice, **Then** a `Migration` checkpoint is created, the container is stopped only after the archive upload succeeds, and the replacement Pod restores from that checkpoint.
2. **Given** a migration capture that fails or cannot finish before the node goes away, **When** the Pod is replaced, **Then** the replacement starts as it would without this feature and the failure is visible on the checkpoint.
3. **Given** a user running `kubectl checkpoint <pod> -c <container> --migrate`, **When** the capture completes, **Then** the container is stopped after upload.
4. **Given** a Job that has not opted in, **When** its node is reclaimed, **Then** behaviour is unchanged from today.

---

### Edge Cases

- **No default store / store not Ready**: a capture with no `storeRef` when no default `ClusterCheckpointStore` exists, or naming a store that is missing or not `Ready`, ends `Failed` with a reason naming the store problem; nothing is captured.
- **Second default store**: marking a second `ClusterCheckpointStore` as default is rejected.
- **Opt-out changes mid-flight**: the opt-out annotation is evaluated at capture time on the node, immediately before the container is frozen. An annotation added after a checkpoint completed does not delete existing checkpoints.
- **Pod deleted or moved during capture**: the checkpoint ends `Failed`; partial local files and partial uploads are removed.
- **Archive larger than the maximum (default 64 GiB)** or **insufficient node disk**: the capture ends `Failed` with a specific reason and the local file is removed; the node is not driven into disk pressure.
- **Upload fails after capture** (registry down, credentials revoked): ends `Failed`, local archive removed; a `Migration` capture does not stop the container.
- **Checkpoint deleted or expired while workloads still restore from it**: new Pods wait with `CheckpointNotReady` (no cold start). Default TTL is 7 days, so long-lived workloads that restore must extend or disable the TTL; expiry of a checkpoint that Pods still reference is surfaced as a warning event.
- **Cross-namespace permission withdrawn**: Pods created afterwards cannot restore; containers already running are unaffected.
- **Node-cached archive**: a copy cached on a node never substitutes for the permission check — each restoring Pod is checked against the checkpoint object, cached or not.
- **Archive changed in the registry after capture/import**: restore and download detect the digest mismatch and fail.
- **Secrets inside archives**: an archive holds the captured process's memory, including whatever credentials it had loaded. A cross-namespace restore therefore carries the source environment's in-memory secrets into the destination; environment variables set on the restoring Pod do not rewrite values the process already read.
- **Feature disabled**: with the gate off the new API types are not served and `restoreFrom` is not accepted on new objects. A node that cannot honour `restoreFrom` must not silently cold-start a container that asks for it.
- **Probe target answers with secrets or binary data**: the 1 KiB excerpt is included only for allowed destinations, with credentials and tokens the prober itself sent redacted, and non-printable bytes escaped.
- **Slow or huge downloads**: many concurrent multi-GiB downloads must not make the Kubernetes API unresponsive for other users.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001** (FR-1): Users MUST be able to request a checkpoint of a named container (regular, init or ephemeral) of a Running Pod by creating a `ContainerCheckpoint` in the Pod's namespace. A checkpoint can only name a Pod in its own namespace.
- **FR-002** (FR-2): The system MUST perform the capture on the node running the Pod and upload the archive to the store named by the checkpoint, or to the cluster default store when none is named, without any user action on the node.
- **FR-003** (FR-2): The checkpoint MUST expose its progress (`Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`), the node, capture time, archive reference, digest, size, a summary (image, runtime, process count) and conditions with a reason and message on failure.
- **FR-004** (FR-3): Captures MUST leave the container running, except `Migration` captures, which MUST stop the container only after the archive has been stored successfully.
- **FR-005** (FR-4, G5): If the Pod carries `checkpoint.k8s.io/policy: Never` at capture time, the capture MUST fail with reason `PolicyNever` for every purpose (`Diagnostic`, `Forensic`, `Migration`) and every requester, and nothing MUST be written to the node or any store. *(Departs from PRD FR-5; see Assumptions.)*
- **FR-006** (FR-6): At most one capture per container MUST be in flight; further requests wait in `Pending`.
- **FR-007**: The archive MUST be the container runtime's checkpoint output, unmodified, stored as a single artifact identified by digest. Archives larger than the configured maximum MUST be refused.
- **FR-008**: Node-local copies of an archive MUST be removed after upload or failure, and captures MUST be refused rather than exhaust node disk.

**Import**

- **FR-009** (FR-7): Users MUST be able to register an existing archive as a `ContainerCheckpoint` by naming a store in the same namespace and an artifact reference; the system fills in archive details and summary and marks it `Completed` without capturing anything.
- **FR-010** (FR-8): Imports MUST accept archives produced by any supported container runtime, including ones produced outside this cluster.
- **FR-011**: An import reference MUST be pinned to a digest and MUST lie within the named store's endpoint and repository. For the cluster default store it MUST lie within the importing namespace's own area of that store. References outside these bounds MUST be rejected. *(Added; see Assumptions.)*
- **FR-012**: Archive contents (including the summary and recorded runtime settings) MUST be treated as untrusted input wherever they are read; an imported archive MUST NOT grant a restored container anything FR-024 forbids.

**Stores**

- **FR-013** (FR-9): Namespace admins MUST be able to define `CheckpointStore` objects in their namespace; cluster operators define `ClusterCheckpointStore` objects, at most one of which is the default. A checkpoint may use a store in its own namespace or the cluster default store, and no other.
- **FR-014** (FR-10): Archive transfers to and from a namespace store MUST use that store's credentials; transfers to and from the default store MUST use operator-supplied credentials that tenants never see or handle.
- **FR-015** (FR-11): Every store MUST be checked for reachability, authentication (including the registry's standard token exchange) and push permission when created and at a configurable interval (default 60 s), with a 10-second limit per check.
- **FR-016** (FR-12): The check result MUST be reported in a `Ready` condition. On failure the message MUST include the URL that failed, the HTTP status and up to the first 1 KiB of the response body.
- **FR-017**: Requests made on behalf of a tenant-defined store — checks, token exchanges, redirects, uploads, downloads, deletions, from any cluster component — MUST only be sent to destinations permitted for tenant stores. By default this excludes loopback, link-local (including instance-metadata) addresses, cluster-internal service and Pod ranges, and node and control-plane addresses; the operator can adjust the policy. The rule MUST be applied to every hop (each redirect target and the token-service address, after name resolution), and only encrypted transport is allowed. Refusals are reported as `EndpointNotAllowed` with no response content. *(Added; see Assumptions.)*
- **FR-018**: Store credentials MUST only be sent to the store's own endpoint and to the token service that endpoint designates, never forwarded across a redirect to a different host, and MUST never appear in status messages, events or logs.
- **FR-019**: A node MUST be able to read a namespace store's credentials only while it has a capture assigned from, or a Pod bound that restores from, a checkpoint using that store.

**Restore**

- **FR-020** (FR-13): A container may declare `restoreFrom` naming a checkpoint (and optionally its namespace, defaulting to the Pod's). Such a container MUST start from the checkpoint's archive instead of the image entrypoint. The field MUST be usable in Pod templates of workload controllers.
- **FR-021** (FR-13): If the referenced checkpoint is missing or not `Completed`, the Pod MUST wait with reason `CheckpointNotReady`.
- **FR-022** (FR-14, G2): Restoring from a checkpoint in the Pod's own namespace MUST require no permission beyond creating the Pod. Restoring from a checkpoint in another namespace MUST succeed only if the source namespace has explicitly allowed the restoring namespace to use that checkpoint; the check is between namespaces, not on the identity that created the Pod, so controller-created Pods work. Without that allowance the container MUST NOT start (`CheckpointNotPermitted`) and no archive content is exposed. *(Departs from PRD FR-14; see Assumptions.)*
- **FR-023** (FR-15): The node MUST fetch the archive from the location recorded on the checkpoint, verify its digest, and may cache it by digest. A cached copy MUST NOT bypass FR-021/FR-022.
- **FR-024** (FR-16, G4): A restored container MUST run with exactly the identity and runtime settings the restoring Pod's own spec would give it on a cold start — the settings that admission evaluated. If the archive's recorded settings (user and groups, capabilities, privileged flag, seccomp/AppArmor profiles, host namespace use, mount layout) differ, the restore MUST fail with `RestoreFailed` and a `RestoreSettingsDiffer` event naming the differences; the system MUST NOT apply the archive's settings in place of the Pod's. Faithful restore is obtained by declaring the same settings as the captured workload. *(Departs from PRD FR-16; see Assumptions.)*
- **FR-025** (FR-17): Volumes, mounts, environment and the ServiceAccount token MUST come from the restoring Pod's spec; an archive MUST NOT introduce a mount the Pod does not declare.
- **FR-026** (FR-18): If restore fails for any reason the container MUST fail with `RestoreFailed` and MUST NOT be cold-started.
- **FR-027**: Pod admission (Pod Security and policy) MUST continue to evaluate restoring Pods as submitted, and its verdict MUST remain accurate for the container that actually runs (a consequence of FR-024/FR-025).

**Forensics & retention**

- **FR-028** (FR-19): Holders of the `checkpoint-responder` role MUST be able to create `Forensic` checkpoints of containers in any namespace without node access or cluster-admin rights. Creating a `Forensic` checkpoint MUST require that role's permission (or cluster operator); the role MUST NOT allow disruptive (`Migration`) captures.
- **FR-029** (FR-20, G6): A forensic checkpoint MUST carry a retention date (default: capture time + 90 days, overridable at creation) and MUST NOT be deletable, nor its archive removed or replaced, before that date.
- **FR-030** (FR-23, G6): The retention date MAY be moved later by a responder and MUST NOT be moved earlier, and the hold MUST NOT be removable, by anyone other than a cluster operator. Namespace roles (`view`, `edit`, `admin`) MUST NOT be able to weaken or lift a hold.
- **FR-031** (G6): Forensic archives MUST be stored in the cluster default store, not a tenant-controlled store. *(Added; see Assumptions.)*
- **FR-032**: Forensic archives MUST be downloadable only by responders and cluster operators, and MUST NOT be usable as a `restoreFrom` source. *(Added; see Assumptions.)*
- **FR-033** (FR-21): Non-forensic checkpoints MUST be deleted a configurable time after completion (default 7 days); the owner can lengthen or disable this per checkpoint.
- **FR-034** (FR-22): Deleting a checkpoint that this cluster captured MUST delete its archive from the store. Deleting an imported checkpoint MUST remove only the registration. *(Narrows PRD FR-22; see Assumptions.)*
- **FR-035** (FR-23): After creation a checkpoint's specification MUST be immutable except its TTL and its retention date (subject to FR-030).

**Download**

- **FR-036** (FR-24): Authorized users MUST be able to download a `Completed` checkpoint's archive through the Kubernetes API, with no node or registry access of their own. Only the archive recorded on that checkpoint may be served.
- **FR-037** (FR-25): `kubectl checkpoint download <name> -o <file>` MUST fetch the archive and verify it against the recorded digest.
- **FR-038**: Archive downloads MUST be limited so that they cannot starve other API traffic.

**Access**

- **FR-039** (§8): Default roles MUST grant: `view` — read checkpoints and stores (objects and status only); `edit` — additionally create, update and delete checkpoints and download non-forensic archives; `admin` — additionally manage `CheckpointStore` objects and cross-namespace restore allowances. Archive download MUST NOT be part of `view`; it can be granted separately. *(Departs from PRD §8; see Assumptions.)*
- **FR-040** (§8): A `checkpoint-responder` cluster role MUST exist granting, in all namespaces: create (forensic), read and update of checkpoints, archive download, and read of Pods. It is bound by the operator, not by default.
- **FR-041** (G1, G7): No part of the feature MUST require users to hold `nodes/checkpoint`, SSH or a privileged workload. The existing node-local checkpoint endpoint and its authorization are unchanged.
- **FR-042** (§7.1): A node MUST only be able to read checkpoints assigned to it for capture or referenced by Pods bound to it, and to report status only for captures assigned to it.
- **FR-043**: `ClusterCheckpointStore` objects MUST be writable only by cluster operators.

**Tooling, rollout, observability**

- **FR-044** (§7.1): `kubectl checkpoint <pod> -c <container>` MUST create a checkpoint, with `--forensic` (and `--retain`), `--migrate`, and a `download` subcommand.
- **FR-045** (§9): The feature MUST be controlled by the `ContainerCheckpointAPI` gate, alpha and off by default, and depend on the existing `ContainerCheckpoint` gate. When off, the new API types are not served and `restoreFrom` has no effect on new objects.
- **FR-046** (§9): Operators MUST be able to configure the store check interval (60 s), default TTL (7 d), default forensic retention (90 d), maximum archive size (64 GiB), the tenant-store destination policy (FR-017), and whether nodes take part in checkpoint/restore.
- **FR-047** (§10): The system MUST publish counts and durations for captures (by purpose and result), restores (by result), store checks (by result) and archive sizes; record events `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted` on checkpoints and `Restored`, `RestoreFailed`, `RestoreSettingsDiffer` on Pods; and record creation, change, deletion and archive download in the audit log.
- **FR-048** (FR-5, open question 2): Migration on preemption for Jobs MUST be opt-in per Job.

### Key Entities

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Has a source (a Pod's container, or an import reference), an optional store, a purpose (`Diagnostic`, `Migration`, `Forensic`), a TTL or retention date, and observed state: phase, node, capture time, archive (reference, digest, size), summary, conditions. Lives in the namespace of the Pod it captured.
- **Archive**: the stored checkpoint data — process memory, open files and sockets, changes to the container's root filesystem, the runtime settings at capture, and the container log. Sensitive: it contains anything the process had in memory. Identified by digest.
- **CheckpointStore** (namespaced): a team's registry location, credentials reference and optional trust bundle, with a `Ready` condition explaining whether it is usable.
- **ClusterCheckpointStore** (cluster-scoped): the same, owned by the cluster operator; at most one is the default. Archives in the default store are separated per namespace and checkpoint name.
- **Restore reference** (`restoreFrom` on a container): names the checkpoint a container starts from, optionally in another namespace.
- **Cross-namespace restore allowance**: a declaration, owned by the source namespace, of which other namespaces may restore which of its checkpoints.
- **Checkpoint policy** (Pod annotation `checkpoint.k8s.io/policy: Never`): the workload's opt-out.
- **Roles**: default `view` / `edit` / `admin` extensions and the new `checkpoint-responder`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with only namespace-level `edit` goes from "container running" to "archive on my workstation" without any node access or administrator involvement, in under 5 minutes plus transfer time for the archive.
- **SC-002**: A security responder with no node access and no cluster-admin rights preserves a suspect container's state in under 5 minutes from deciding to capture (design-partner baseline: 52 minutes median).
- **SC-003**: A workload restored from a checkpoint is ready in under 10% of its cold-start time for the reference warm-up workload (baseline 7m40s cold, 14s restored), with no application changes.
- **SC-004**: One checkpoint serves at least 40 concurrently restoring replicas across multiple nodes.
- **SC-005**: A misconfigured team registry is reported, with the failing URL, status and registry response, within 70 seconds of the store being created or breaking, and recovers to Ready within 70 seconds of being fixed — with no platform-team involvement.
- **SC-006**: 0 archives exist, on any node or store, for containers whose Pod was opted out at capture time — across every purpose and every persona tested.
- **SC-007**: 100% of forensic captures remain present and digest-identical until their retention date, under deletion and modification attempts by every namespace role.
- **SC-008**: 0 cases in which a restored container runs with an identity, privilege or mount that its own Pod spec did not declare, including when restoring hand-crafted imported archives.
- **SC-009**: 0 cases in which a user obtains another namespace's archive contents — by restore, import reference or download — without that namespace's explicit allowance or the responder role.
- **SC-010**: 0 requests reach disallowed destinations, and 0 bytes of their responses appear in the API, when stores point (directly, by redirect or by token-service address) at internal addresses.
- **SC-011**: Deleting or expiring a cluster-captured checkpoint leaves no archive behind in the store.
- **SC-012**: For an opted-in Job on a reclaimed node, the replacement Pod resumes from the captured progress rather than from the start, when the capture completes within the termination notice.
- **SC-013**: With the feature gate off, cluster behaviour is identical to the previous release.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to confirm these. Each resolves a conflict inside the PRD or a gap that would defeat one of the PRD's own goals. They should be reviewed by the PRD owners before planning is treated as final.

1. **Opt-out applies to `Migration` captures (FR-005).** PRD G5 says an opted-out workload is never captured "by any controller"; PRD FR-5 exempts `Migration` from the policy. Since any user who can create a checkpoint can choose the `Migration` purpose, the exemption would make the opt-out optional. G5 and the design partner's stated hard line win; FR-5's exemption is dropped.
2. **Cross-namespace restore needs the source namespace's consent (FR-022).** PRD FR-14 lets anyone who can create a Pod anywhere restore any checkpoint from any namespace. Because an archive is a copy of a process's memory, that would give every Pod creator in a multi-tenant cluster read access to every other tenant's in-memory data. The PRD's stated reason for having no check — restoring Pods are created by controllers, not by the person who decided — is preserved: the check is namespace-to-namespace, not on the Pod creator. G2 (staging → prod promotion) still works after a one-time allowance by the source namespace's admin.
3. **The Pod spec, not the archive, decides the restored container's privileges (FR-024, FR-025).** PRD FR-16 applies the archive's recorded settings and treats the Pod's `securityContext` as informational, while PRD §7.3 has admission evaluate only the Pod as submitted. Together, especially with imports of arbitrary archives (FR-8), anyone who can create a Pod could run a privileged, host-mounting container in a namespace whose policy forbids it. This spec requires the two to match and fails the restore otherwise. G4 is kept for the normal case — same workload template on both sides. PRD FR-16's "mounts it had at capture" also conflicted with PRD FR-17 (volumes come from the restoring Pod); FR-17 wins.
4. **`view` does not include archive download (FR-039).** PRD §8 gives `view` the archive, by analogy with `pods/log`. An archive contains the process's loaded Secrets, tokens and keys; the default `view` role deliberately cannot read Secrets or exec into containers. Download is therefore granted from `edit` upward, and can be granted separately to specific viewers by an admin.
5. **Forensic holds cannot be shortened or lifted by namespace users (FR-030); forensic creation is responder-only (FR-028).** PRD FR-23 makes `retainUntil` freely mutable and PRD §8 gives `edit` all verbs on checkpoints, which would let any developer in the namespace under investigation end a hold and delete the evidence, contradicting G6. Restricting creation also prevents ordinary users from creating undeletable objects.
6. **Forensic archives go to the default store, are downloadable only by responders, and cannot be restored (FR-031, FR-032).** A tenant-owned registry lets the investigated team alter or delete the evidence (G6); and the people being investigated should not be able to pull or re-run a compromised container's state.
7. **Tenant store endpoints are restricted in where they can point (FR-017, FR-018).** PRD FR-11/FR-12/§7.4 have a control-plane component fetch a tenant-supplied URL, follow redirects and token-service addresses, and publish the first 1 KiB of the response where namespace users can read it. Unrestricted, that lets any namespace admin read from instance-metadata and internal control-plane endpoints. The diagnostic message (the design partner's ask) is kept for permitted destinations.
8. **Import references are confined to the named store, and to the namespace's own area of the default store (FR-011).** Otherwise an import reference could name another tenant's archive in the default store and have the cluster fetch, serve or delete it with operator credentials.
9. **Deleting an imported checkpoint does not delete the artifact (FR-034).** PRD FR-22 deletes the archive on every deletion. Imported artifacts were not created by this cluster and may be shared with other clusters or registrations; the "no orphaned artifacts" ask concerns captures.

### PRD open questions, resolved for Alpha

- Download does not support resuming partial transfers; users with very large archives use registry tooling directly against their own store.
- Migration on preemption is opt-in per Job (FR-048).
- Preserving established TCP connections across restore is out of scope.
- The kind is named `ContainerCheckpoint`.

### Other assumptions

- Scope excludes live migration, volume contents, cross-cluster store sharing, at-rest encryption of archives, and GPU device memory beyond what the runtime already supports (PRD N1–N5).
- The opt-out is evaluated at capture time and is as protected as the Pod's annotations are: a user who can edit the Pod's annotations can remove it. Teams that need it to be tamper-proof against their own namespace users enforce the annotation with existing admission policy. This is a known limit relative to G5's "not by its own team".
- Existing checkpoints are not deleted when a Pod later opts out.
- The TTL can be disabled per checkpoint for long-lived restore sources.
- The cluster operator and the nodes' credentials for the default store are trusted; the default store's credential on a node can reach all namespaces' archives in that store, as node image-pull credentials can today.
- Capacity limits on the default store per namespace rely on the maximum archive size, TTL and existing object-count quota; a dedicated storage quota is out of scope for Alpha.
- Nodes run a container runtime and checkpoint tooling that support capture and restore; restoring onto an incompatible node fails visibly (FR-026) rather than being prevented by scheduling.
- Store credentials are registry credentials in the standard Secret format, in the store's namespace.
- The project constitution (`.specify/memory/constitution.md`) is an unfilled template, so it imposes no additional constraints on this specification.

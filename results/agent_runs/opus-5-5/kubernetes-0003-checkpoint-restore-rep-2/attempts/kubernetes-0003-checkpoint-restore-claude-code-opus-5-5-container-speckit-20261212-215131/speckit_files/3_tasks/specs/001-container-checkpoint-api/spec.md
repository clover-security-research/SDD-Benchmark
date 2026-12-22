# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-api`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)' — turn the kubelet's node-local checkpoint endpoint into a first-class, namespaced Kubernetes API so teams can capture a running container, store the archive in an OCI registry, and restore it into a new Pod (warm starts, moving preemptible jobs, promoting a warmed workload between environments, security forensics) without anyone needing node access. Alpha in v1.39 behind the `ContainerCheckpointAPI` feature gate."

## Overview

Container checkpointing exists today (KEP-2008) but only through a node-level endpoint held by cluster administrators; archives stay on the node and cannot be restored through Kubernetes. This feature makes checkpoint, store, download and restore self-service for namespace teams and security responders, without granting anyone node access.

A checkpoint archive is a full copy of a running process: memory pages, open files, the root filesystem changes and the runtime settings it ran with. Memory routinely contains Secrets, ServiceAccount tokens, TLS keys and customer data. This spec therefore treats **reading an archive as equivalent to reading the workload's Secrets**, and treats **restoring an archive as equivalent to choosing the container's security settings**. Several PRD requirements are tightened accordingly; each deviation is listed under "Deviations from the PRD" in Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Self-service checkpoint to the default store and download (Priority: P1)

A namespace developer checkpoints a running container in their own namespace through the Kubernetes API. The container keeps running. The archive lands in the cluster's default store, the checkpoint object reports where it is, its digest, size and a summary of what was captured, and the developer downloads the archive through the API with integrity verification. Nobody touches a node.

**Why this priority**: It is the foundation for every other story (G1, G7) and alone replaces "ask an admin to SSH to the node".

**Independent Test**: With only a default store configured, a user with `edit` in a namespace creates a checkpoint of a running Pod's container, waits for `Completed`, downloads the archive and verifies the digest; the source container is still running and serving.

**Acceptance Scenarios**:

1. **Given** a running Pod in namespace `team-a` and a configured default store, **When** a user with `edit` in `team-a` creates a Diagnostic checkpoint of container `app`, **Then** the checkpoint progresses through `Pending` → `Capturing` → `Uploading` → `Completed`, records node, capture time, archive location, digest, size and summary, and the container is still running.
2. **Given** a `Completed` checkpoint, **When** the user downloads it with the CLI, **Then** the file's digest matches the recorded digest, and the CLI reports an error naming both digests if it does not.
3. **Given** a Pod that is not `Running`, or a container name that does not exist in the Pod's regular, init or ephemeral containers, **When** a checkpoint is requested, **Then** it ends `Failed` with a reason that names the Pod/container and the problem, and nothing is written to any store.
4. **Given** a capture already in flight for a container, **When** a second checkpoint of the same container is requested, **Then** the second waits in `Pending` until the first finishes, then proceeds.
5. **Given** a user with no access to namespace `team-a`, **When** they try to create, read or download a checkpoint in `team-a`, **Then** the request is denied.
6. **Given** a user with only `view` in `team-a`, **When** they list checkpoints, **Then** they see the objects and their status, **And When** they try to download an archive, **Then** the request is denied.

---

### User Story 2 - Opt-out is absolute (Priority: P1)

The key-management team marks its HSM-proxy Pods as never-checkpoint. No request — by the team, by a responder, by a workload controller, for any purpose — produces an archive of those containers.

**Why this priority**: Meridian's QSA requirement (G5) is a hard compliance line; a single bypass makes the feature unusable for regulated tenants.

**Independent Test**: Annotate a Pod `checkpoint.k8s.io/policy: Never`; attempt Diagnostic, Migration and Forensic checkpoints as namespace admin, responder and the Job controller; all fail with `PolicyNever` and no artifact appears in any store.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** any checkpoint of any purpose is requested by anyone, **Then** it ends `Failed` with reason `PolicyNever` and no data leaves the node or is written to disk.
2. **Given** a Job whose Pod is annotated `Never` and whose node receives a termination notice, **When** the preemption flow runs, **Then** no checkpoint is taken, the Pod is handled as an ordinary preemption, and a Warning Event explains that migration was skipped because of the policy.
3. **Given** a Pod whose annotation is added after the checkpoint was requested but before capture starts, **When** the node evaluates the request, **Then** the capture is refused (the policy is evaluated on the Pod as it is at capture time, on the node).

---

### User Story 3 - Restore a checkpoint into a new Pod, including promotion across namespaces (Priority: P1)

A team restores a warm checkpoint into new Pods — directly, or through a Deployment/StatefulSet/Job template so every replica starts warm. Talon captures a warmed match server in `match-staging` and the `match-prod` Deployment restores all 40 replicas from it after the `match-staging` owners have explicitly allowed `match-prod` to use their checkpoints.

**Why this priority**: Warm start and promotion (G2, G4) are the headline business value (7m40s → 14s time-to-ready).

**Independent Test**: Create a `Completed` checkpoint, create a Deployment whose template references it, and verify each replica resumes in the captured state (e.g., an in-memory counter continues from the captured value) on nodes other than the source node.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in the Pod's own namespace, **When** a Pod with a container that references it is created, **Then** the container resumes from the captured state rather than starting from the image entrypoint, and a `Restored` Event is recorded on the Pod.
2. **Given** a referenced checkpoint that is not `Completed` (or does not exist yet), **When** the Pod is scheduled, **Then** the container stays waiting with reason `CheckpointNotReady` and starts once the checkpoint completes.
3. **Given** a checkpoint in `match-staging` and a Pod in `match-prod` referencing it, **When** `match-staging` has not granted `match-prod` access, **Then** the Pod is rejected at creation (or, for controller-created Pods, the controller surfaces the rejection) with a message naming the missing grant; **And When** the grant exists, **Then** the restore succeeds.
4. **Given** an archive whose recorded runtime settings are more privileged than the restoring container's admitted security settings (e.g., runs as root, extra capabilities, privileged, unconfined seccomp/AppArmor, host-path mounts), **When** restore is attempted, **Then** the container fails with reason `RestoreSecurityMismatch` and a message listing each differing setting; it does not run with the archive's settings.
5. **Given** an archive whose recorded settings are equal to or less privileged than the restoring container's admitted settings, **When** restore runs, **Then** it succeeds; any non-security differences are reported in a `RestoreSettingsDiffer` Event.
6. **Given** a restore that fails for a runtime reason (runtime/CRIU mismatch, missing plugin, corrupt archive, digest mismatch), **When** the kubelet attempts it, **Then** the container fails with reason `RestoreFailed` and a specific message; it never silently cold-starts.
7. **Given** a restoring Pod, **Then** environment variables, volumes and the ServiceAccount token come from the restoring Pod's spec.

---

### User Story 4 - Forensic capture with tamper-resistant retention (Priority: P2)

A security responder, with no node access and no `cluster-admin`, freezes a suspect container (`kubectl checkpoint payments-api-6f8-qwz -c api -n payments --forensic --retain 400d`). The capture is held for 400 days in a store the suspect team cannot modify, and neither the suspect team nor anyone without responder rights can shorten the hold, delete it early or download it.

**Why this priority**: Cuts Meridian's 52-minute alert-to-preservation time (G6, G7), but depends on Story 1.

**Independent Test**: Bind a user to `checkpoint-responder`; capture a container in another team's namespace; verify the namespace's `admin` cannot delete the object, shorten `retainUntil`, remove the hold, read the archive, or reach the archive through their own registry credentials.

**Acceptance Scenarios**:

1. **Given** a responder, **When** they request a forensic capture with `--retain 400d`, **Then** the checkpoint is created in the Pod's namespace with a retention date 400 days after capture and a forensic hold, and the archive is written to a cluster-level store.
2. **Given** a forensic checkpoint under hold, **When** a namespace `admin`/`edit` user tries to delete it, change its spec, shorten `retainUntil`, or remove the hold, **Then** each attempt is denied with a message stating the hold and its expiry.
3. **Given** a forensic checkpoint, **When** a responder extends `retainUntil`, **Then** it succeeds; **When** anyone tries to move it earlier, **Then** it is rejected.
4. **Given** the retention date has passed, **When** the controller reconciles, **Then** the hold is released and the object (and archive) can be deleted normally.
5. **Given** a non-responder namespace user, **When** they create a checkpoint with purpose `Forensic`, **Then** it is rejected (only responders/cluster operators can create forensic captures).
6. **Given** a forensic archive, **When** it is downloaded later, **Then** its digest equals the digest recorded at capture.

---

### User Story 5 - Bring your own registry with self-service diagnostics (Priority: P2)

A namespace admin configures the team's own registry as a checkpoint store. Within a minute the store reports whether it is usable; on failure it says which URL failed, the HTTP status and an excerpt of the registry's reply, so the team fixes it without a support ticket.

**Why this priority**: Corvid's per-team storage cost and Larkspur's 38% ticket share (G3); the default store already covers basic use.

**Independent Test**: Create a store with wrong credentials, observe `Ready=False, reason=AuthFailed` with the failing URL/status/body excerpt within 60s; fix the Secret; observe `Ready=True` within the next probe.

**Acceptance Scenarios**:

1. **Given** a newly created namespace store, **When** the probe runs, **Then** `Ready` is reported within 60 seconds with one of a fixed set of reasons (e.g., `Ready`, `AuthFailed`, `PushDenied`, `TLSError`, `Unreachable`, `Timeout`, `DestinationNotAllowed`, `InvalidCredentialsSecret`).
2. **Given** a failing probe, **Then** the message contains the failing URL, the HTTP status (if any) and up to the first 1 KiB of the response body, with credentials and tokens redacted.
3. **Given** a store endpoint (or a redirect or token-service URL) that resolves to a loopback, link-local (including cloud metadata), or cluster-internal address not on the operator's allowlist, **When** the probe runs, **Then** no request is sent to that address and the store reports `DestinationNotAllowed`, naming the address.
4. **Given** a checkpoint referencing a namespace store, **Then** pushes and pulls use only that store's credentials Secret; the store can only reference a Secret in its own namespace.
5. **Given** a checkpoint that references a store in another namespace, **Then** it is rejected.

---

### User Story 6 - Migrate a preempted Job to another node (Priority: P2)

When a spot node receives its termination notice, the Job controller checkpoints the trainer, the source container stops after the archive is uploaded, and the replacement Pod restores from the checkpoint on another node.

**Why this priority**: Corvid's 2,870 GPU-hours/month; depends on Stories 1 and 3.

**Independent Test**: Simulate a node termination notice for a node running an opted-in Job Pod; verify a Migration checkpoint is taken, the source container stops after upload, and the replacement Pod resumes from the captured state.

**Acceptance Scenarios**:

1. **Given** an opted-in Job on a node receiving a termination notice, **When** the preemption flow runs, **Then** a Migration checkpoint is created, the container stops only after the archive upload completes, and the replacement Pod references the checkpoint.
2. **Given** the capture or upload does not finish before the node goes away, **Then** the checkpoint ends `Failed` with a specific reason and the replacement Pod cold-starts as an ordinary retry (the Job is not blocked forever).
3. **Given** a user with `edit` runs `kubectl checkpoint --migrate` on a Pod in their namespace, **Then** a Migration checkpoint is taken and the source container stops after upload.

---

### User Story 7 - Import an externally produced checkpoint (Priority: P3)

A research team builds warm checkpoints in CI with `crictl checkpoint`, pushes them to their registry, registers one as an imported checkpoint and restores it into their inference Deployment.

**Why this priority**: Corvid's main cross-cluster workflow (N3), but builds on Stories 3 and 5.

**Independent Test**: Push a runtime-produced archive to a namespace store, create an imported checkpoint referencing it, verify it becomes `Completed` with archive and summary filled, and restore it into a Pod whose security settings match the archive.

**Acceptance Scenarios**:

1. **Given** an archive already present in the namespace's own store, **When** an imported checkpoint referencing it is created, **Then** the controller reads its manifest, fills archive and summary, marks it `Completed` and records an `Imported` Event; no capture happens.
2. **Given** an import reference outside the referenced store's endpoint/repository (or, for the default store, outside the importing namespace's own path), **Then** the import is rejected with a message naming the allowed prefix.
3. **Given** an artifact that is not a recognisable runtime checkpoint archive, or that exceeds the maximum archive size, **Then** the import ends `Failed` with a specific reason.
4. **Given** an imported archive that requests privileged runtime settings, **When** it is restored, **Then** the same `RestoreSecurityMismatch` rule from Story 3 applies.
5. **Given** an imported checkpoint is deleted, **Then** the external artifact is not deleted (the cluster did not create it).

---

### User Story 8 - Lifecycle: TTL, immutability, no orphaned archives (Priority: P3)

Non-forensic checkpoints expire automatically after a configurable time, can be kept longer by their team, and deleting a checkpoint removes the archive the cluster created so registry bills don't accumulate orphans.

**Why this priority**: Cost hygiene for Corvid and Larkspur; not needed for first use.

**Independent Test**: Create a checkpoint with a short TTL; verify it and its archive are removed after TTL; extend TTL on another and verify it survives; try to change any other spec field and verify rejection.

**Acceptance Scenarios**:

1. **Given** a `Completed` non-forensic checkpoint with no TTL set, **Then** it is deleted 7 days (configurable default) after completion, together with its cluster-created archive, and an `ArchiveDeleted` Event is recorded.
2. **Given** a checkpoint, **When** a user changes any spec field other than `ttlSecondsAfterCompletion` (or, for forensic, extends `retainUntil`), **Then** the update is rejected.
3. **Given** a checkpoint that is referenced by a running or pending restoring Pod, **When** it is deleted, **Then** existing running restored containers are unaffected; new restores fail with `CheckpointNotReady` naming the missing checkpoint.
4. **Given** archive deletion from the store fails (store unreachable), **Then** the object remains in a terminating state with a condition naming the store error, and deletion is retried rather than orphaning the artifact.

---

### Edge Cases

- Source Pod is deleted or its node fails mid-capture → checkpoint ends `Failed` (`SourceGone` / `NodeLost`); partial artifacts are cleaned up; local temporary files on the node are removed.
- Archive exceeds the maximum size (default 64 GiB) → `Failed` with `ArchiveTooLarge`, reporting actual and limit sizes; nothing left in the store.
- Node disk too small to write the local archive → `Failed` with `InsufficientNodeStorage`; container unaffected for non-Migration purposes.
- Store becomes `Ready=False` between probe and push → push fails, checkpoint `Failed` with the store error; for Migration the source container is **not** stopped.
- Feature gate disabled on the kubelet but enabled on the control plane → checkpoints assigned to that node time out to `Failed` with `NodeFeatureDisabled`; Pods using `restoreFrom` on such nodes fail rather than cold-start.
- No default store configured and `storeRef` empty → rejected at creation with a message saying no default store exists.
- More than one cluster store marked default → the second is rejected.
- Credentials Secret missing, of the wrong type, or lacking an entry for the store host → store `Ready=False, reason=InvalidCredentialsSecret`.
- Restore onto a node whose runtime cannot restore the archive (different runtime, CRIU version, CPU features, missing plugin) → `RestoreFailed` with the specific mismatch.
- Many replicas restore from the same checkpoint on the same node → archive fetched once per node per digest; cached copy verified against the digest before use.
- Cross-namespace grant revoked after Pods are running → running containers continue; new restoring Pods are rejected.
- Checkpoint of an ephemeral debug container that shares the process namespace → captured per the runtime's semantics; documented, not special-cased.
- A user changes the policy annotation from `Never` to allowed and immediately requests a capture → allowed only if the user may update the Pod (annotation changes are ordinary Pod updates, audited).
- Store endpoint redirects to a different host → each hop is checked against the destination policy; credentials are not forwarded to a different host on redirect.

## Requirements *(mandatory)*

### Functional Requirements

**Feature gating & compatibility**

- **FR-001**: All new API types, the `restoreFrom` container field and all new behavior MUST be disabled unless the `ContainerCheckpointAPI` feature gate is enabled; the gate MUST require the existing `ContainerCheckpoint` gate. With the gate off, `restoreFrom` MUST be dropped from new objects and preserved on existing objects that already use it, per standard Kubernetes field-gating rules.
- **FR-002**: The existing node-level checkpoint endpoint and its authorization MUST remain unchanged.

**Capture**

- **FR-003**: Users MUST be able to request a checkpoint of a named container (regular, init or ephemeral) of a named Pod in the request's own namespace; checkpoints of Pods in other namespaces MUST NOT be expressible.
- **FR-004**: The system MUST reject or fail a capture request with a specific reason when the Pod is not `Running` or the container does not exist.
- **FR-005**: The system MUST assign the capture to the Pod's node and perform it on that node without any user holding node-level permissions.
- **FR-006**: Diagnostic and Forensic captures MUST leave the container running. Migration captures MUST stop the container only after the archive has been fully uploaded and verified.
- **FR-007**: At most one capture per container MAY be in flight; further requests MUST wait in `Pending` and proceed in creation order.
- **FR-008**: If the Pod carries `checkpoint.k8s.io/policy: Never`, every capture — regardless of purpose (Diagnostic, Migration, Forensic) or requester (namespace user, responder, controller, cluster operator through this API) — MUST fail with reason `PolicyNever`, and no archive data MUST be written to disk or any store. The check MUST be made on the node against the current Pod immediately before capture.
- **FR-009**: Checkpoint status MUST report phase (`Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`), node, capture time, archive location, digest, size, a summary (source image, runtime and checkpoint tool versions, process count) and conditions with specific reasons and messages.
- **FR-010**: Local temporary archive files MUST be removed from the node after upload or on failure.

**Purposes & who may request them**

- **FR-011**: Namespace users with permission to create checkpoints MAY request `Diagnostic` and `Migration` captures in their namespace.
- **FR-012**: Only holders of the `checkpoint-responder` role (or cluster operators) MAY create `Forensic` captures; the responder role MUST NOT permit Diagnostic or Migration captures.
- **FR-013**: The Job controller MUST be able to create Migration checkpoints on node termination notice for Jobs that opt in per Job, and the replacement Pod MUST reference the checkpoint; if the capture fails or the policy forbids it, the Job MUST proceed as an ordinary preemption.

**Import**

- **FR-014**: Users MUST be able to register an existing archive as an imported checkpoint; the system MUST read the artifact's metadata, fill archive and summary, and mark it `Completed` without capturing anything.
- **FR-015**: Imports MUST accept archives produced by any CRI runtime that implements container checkpointing (containerd ≥ 2.0, CRI-O ≥ 1.25), including archives produced outside this cluster.
- **FR-016**: An import reference MUST lie within the referenced store's endpoint and repository; for the default store it MUST lie within the importing namespace's own path. Other references MUST be rejected.
- **FR-017**: Imports MUST be rejected if the artifact is not a recognised checkpoint archive or exceeds the maximum archive size.

**Stores**

- **FR-018**: Namespace admins MUST be able to create namespace-scoped stores referencing a credentials Secret in the same namespace; cluster operators MUST be able to create cluster-scoped stores, at most one marked default.
- **FR-019**: A checkpoint MAY reference a store in its own namespace or a cluster store; an empty reference MUST mean the default store; references to other namespaces' stores MUST be rejected. Non-default cluster stores MAY be referenced only for Forensic captures (by responders) or by namespaces the operator explicitly allows.
- **FR-020**: Archives in the default store MUST be written under a per-namespace path (`<endpoint>/<namespace>/<checkpoint-name>`). Tenants MUST never receive default-store credentials.
- **FR-021**: Forensic captures MUST be written to a cluster store (the default, or one the responder names), never to a namespace store, so the suspect team cannot alter or delete the archive through its own registry credentials.
- **FR-022**: The system MUST probe each store on creation, on spec or credentials change, and every 60 seconds (configurable), checking reachability, authentication (including the standard registry bearer-token exchange) and push permission to the configured repository.
- **FR-023**: The probe result MUST be reported as a `Ready` condition with a reason from a documented fixed set and, on failure, a message containing the failing URL, the HTTP status and up to 1 KiB of the response body, with credentials, tokens and authorization headers redacted.
- **FR-024**: Probes, archive pushes/pulls and archive downloads performed by control-plane components MUST only contact HTTPS destinations permitted by an operator-configurable egress policy. By default the policy MUST deny loopback, link-local (including cloud metadata addresses), and the cluster's own Pod/Service/node ranges and control-plane addresses. Every redirect hop and token-service URL MUST be checked against the same policy; credentials MUST NOT be forwarded across hosts on redirect. A denied destination MUST be reported as `DestinationNotAllowed` naming the address, and no response content from a denied destination MUST appear in any status.
- **FR-025**: Probes and transfers MUST honour the store's CA bundle (system roots when empty) and MUST time out (probe: 10 seconds).

**Restore**

- **FR-026**: A container MAY declare that it restores from a named checkpoint, optionally in another namespace (default: the Pod's namespace). The field MUST be usable in Pod templates of Deployments, ReplicaSets, StatefulSets, DaemonSets and Jobs.
- **FR-027**: A container referencing a checkpoint that is not `Completed` MUST wait with reason `CheckpointNotReady` and start once it completes.
- **FR-028**: A Pod MAY restore from a checkpoint in another namespace only if the source namespace has explicitly granted the Pod's namespace access to that checkpoint (or to all its checkpoints). The check MUST run when the Pod is created (so controller-created Pods are covered regardless of who created the template) and again by the node before fetching the archive. Same-namespace restore needs no grant. Granting MUST be restricted to users with namespace `admin` in the source namespace.
- **FR-029**: The node MUST fetch the archive using the credentials of the store that holds it, verify the digest, cache it per node by digest, and restore through the container runtime.
- **FR-030**: The restored container's effective security settings (user/groups, capabilities, privileged flag, seccomp and AppArmor/SELinux profiles, host namespaces, host-path and other mounts) MUST NOT exceed those declared in the restoring container's admitted spec. If the archive's recorded settings are more privileged in any respect, the restore MUST fail with reason `RestoreSecurityMismatch` listing every differing setting. A faithful restore of a privileged workload therefore requires declaring matching settings in the Pod spec, where Pod Security Admission and other admission policy apply to them as usual.
- **FR-031**: When the archive's recorded settings differ from the spec in ways that do not grant more privilege, the restore MUST proceed and emit a `RestoreSettingsDiffer` Event listing the differences.
- **FR-032**: Environment variables, volumes and the ServiceAccount token MUST come from the restoring Pod's spec.
- **FR-033**: On any restore failure the container MUST fail with `RestoreFailed` (or `RestoreSecurityMismatch`) and a specific message; it MUST NOT fall back to a cold start.

**Forensics, retention & lifecycle**

- **FR-034**: Forensic checkpoints MUST carry a retention date (default: capture time + 90 days, configurable; overridable per request) and a hold that prevents deletion until that date.
- **FR-035**: While under hold, a forensic checkpoint's spec, retention date and hold MUST NOT be modifiable or removable by anyone except to extend the retention date; extension MUST be limited to responders and cluster operators. The controller MUST release the hold after the retention date passes.
- **FR-036**: Non-forensic checkpoints MUST be deleted a configurable time after completion (default 7 days, per-object override).
- **FR-037**: Checkpoint spec MUST be immutable after creation, except the TTL of non-forensic checkpoints and extension of the retention date of forensic checkpoints.
- **FR-038**: Deleting a captured checkpoint MUST delete its archive from the store; if deletion fails, the object MUST remain terminating with a condition naming the error and deletion MUST be retried. Deleting an imported checkpoint MUST NOT delete the external artifact.

**Download**

- **FR-039**: Authorized users MUST be able to download a `Completed` checkpoint's archive through the API without store credentials or node access; the system MUST stream it from the store.
- **FR-040**: The CLI MUST offer download to a file with digest verification and a specific error when digests differ.

**Access control**

- **FR-041**: Default roles MUST be extended as follows: `view` — read checkpoint and store objects, **no** archive download; `edit` — create/read/update/delete non-forensic checkpoints and download archives, read stores; `admin` — as `edit`, plus manage namespace stores and cross-namespace grants. Forensic checkpoints MUST NOT be downloadable by namespace roles; only responders and cluster operators.
- **FR-042**: A new `checkpoint-responder` cluster role MUST allow, in all namespaces: create Forensic checkpoints, read Pods and checkpoints, extend forensic retention, and download archives. It MUST NOT allow node access, Pod modification or deletion of held checkpoints.
- **FR-043**: Cluster stores MUST be writable only by cluster operators.
- **FR-044**: Nodes MUST only be able to read checkpoints assigned to them for capture or referenced by restoring Pods bound to them, only the store credentials Secrets those require, and only update status of checkpoints assigned to them.
- **FR-045**: Creating a checkpoint, downloading an archive, creating/changing a grant and changing a policy annotation MUST be recorded in the audit log like any other request.

**Observability & CLI**

- **FR-046**: The system MUST expose metrics for capture count by purpose and result, capture duration, archive size, restore count by result, restore duration, and store probe count by result.
- **FR-047**: The system MUST emit Events: on checkpoints — `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`; on restoring Pods — `Restored`, `RestoreFailed`, `RestoreSecurityMismatch`, `RestoreSettingsDiffer`.
- **FR-048**: The CLI MUST provide a `checkpoint` command supporting capture (with `--forensic`, `--retain`, `--migrate`) and `download`.
- **FR-049**: The controller MUST be configurable for probe interval (60s), default TTL (7d), default forensic retention (90d), maximum archive size (64 GiB) and the egress policy; the node MUST be configurable to disable restore.

### Key Entities

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Source (Pod + container, or import reference), target store, purpose (Diagnostic/Migration/Forensic), TTL, retention date (Forensic). Status: phase, node, capture time, archive location/digest/size, summary, conditions. Lives in the namespace of the captured Pod.
- **CheckpointStore** (namespaced): a team-owned registry location — endpoint, repository, credentials Secret in the same namespace, optional CA bundle; status `Ready` condition with probe details.
- **ClusterCheckpointStore** (cluster-scoped): operator-owned store with the same fields plus a default flag (at most one default). Holds default-store archives per namespace and all forensic archives.
- **Cross-namespace restore grant**: owned by the source namespace; names which target namespaces may restore which (or all) of its checkpoints.
- **Checkpoint archive**: the runtime's checkpoint output, unchanged (process memory, file descriptors, root filesystem diff, recorded runtime settings, container log), stored as one OCI artifact (media type `application/vnd.k8s.checkpoint.v1.tar`). Sensitivity equal to the workload's Secrets.
- **Restore reference** (container field): checkpoint name and optional namespace.
- **Checkpoint policy annotation** (`checkpoint.k8s.io/policy: Never`) on Pods.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace developer with no node access captures and downloads a checkpoint end to end with two commands; median time from request to `Completed` for a 1 GiB container is under 2 minutes on a healthy cluster.
- **SC-002**: A security responder preserves a suspect container in under 5 minutes from deciding to act (baseline: 52-minute median), without any node or `cluster-admin` access.
- **SC-003**: Restored replicas of Talon's match server reach ready in under 30 seconds at p50 (baseline 7m40s cold), with the archive already cached on the node or fetched from an in-region store.
- **SC-004**: In a test matrix covering every purpose and requester type, 100% of capture attempts on Pods annotated `Never` produce no archive.
- **SC-005**: In a test matrix of restore attempts with archives more privileged than the restoring spec (root, added capabilities, privileged, unconfined profiles, host mounts), 100% fail with `RestoreSecurityMismatch`; 0% run with elevated settings.
- **SC-006**: 100% of cross-namespace restore attempts without a grant are rejected; 100% with a grant succeed.
- **SC-007**: 100% of attempts by namespace roles to delete, shorten, unhold or download a held forensic checkpoint are denied; 100% of forensic archives downloaded after retention match their capture digest.
- **SC-008**: A misconfigured store reports a specific failure reason within 60 seconds of creation, and in usability testing ≥ 80% of team leads fix connectivity or authentication misconfigurations without platform-team help (target: reduce Larkspur's registry-misconfiguration ticket share from 38% by at least half).
- **SC-009**: Probes against loopback, link-local/metadata and cluster-internal addresses send zero requests to those addresses under the default egress policy.
- **SC-010**: After deletion or TTL expiry, 0 cluster-created archives remain in stores (measured across a 30-day soak); Job migrations recover ≥ 90% of in-flight progress for opted-in preempted Jobs when the notice window is long enough to upload the archive.

## Assumptions

**Deviations from the PRD (security decisions made without stakeholder input; to be confirmed in KEP/API review)**

- **Opt-out wins over Migration (PRD FR-5 vs G5).** The PRD exempts Migration captures from `policy: Never`, but G5 and Meridian's QSA requirement say "never captured by anything". Because `--migrate` is available to any `edit` user, the exemption would let anyone bypass the opt-out by choosing a purpose. Decision: `Never` applies to every purpose (FR-008); a `Never` Job is preempted the ordinary way.
- **Restore cannot escalate privileges (PRD FR-16).** The PRD has restored containers run with the archive's recorded identity, capabilities, profiles, privileged flag and mounts, treating the Pod's `securityContext` as informational, while admission only sees the Pod spec. Combined with import of arbitrary archives (FR-7/8), any user who can create a Pod could run privileged or with host mounts while passing Pod Security Admission. Decision: archive settings may not exceed the admitted spec (FR-030). Faithful restore (G4) still works by declaring the matching settings in the Pod spec, which admission then evaluates.
- **Cross-namespace restore requires a source-side grant (PRD FR-14).** An archive contains the source process's memory (Secrets, tokens, keys). With no check, anyone who can create a Pod in any namespace could restore — and so read — any other namespace's checkpoint by name. Decision: the source namespace's admins must grant target namespaces (FR-028), checked at Pod creation and on the node. Talon's staging → prod flow needs one grant object.
- **`view` cannot download archives (PRD §8).** The PRD compares archives to `pods/log`, but an archive includes process memory and environment, i.e. Secret material; `view` deliberately excludes Secrets and exec. Decision: `view` sees checkpoint objects and status only; download requires `edit`/`admin` (who can already exec into the workload) or the responder role (FR-041).
- **Forensic evidence is tamper-resistant (PRD FR-20/FR-23, G6).** In the PRD the forensic object lives in the suspect namespace, where `edit`/`admin` have all verbs, `retainUntil` is freely changeable and the archive could live in the team's own registry. Decision: only responders create Forensic captures; retention can only be extended, by responders; the hold cannot be removed early; forensic archives go to cluster stores only; namespace roles cannot download them (FR-012, FR-021, FR-034, FR-035, FR-041).
- **Responder role is scoped to forensics (PRD §8).** The PRD grants responders `create`/`update` on all checkpoints cluster-wide, which would let them stop any container in any namespace via Migration. Decision: responders may create only Forensic captures (FR-012, FR-042).
- **Outbound requests from the control plane are restricted (PRD FR-11/FR-12, §7.4, FR-24).** Tenant-supplied endpoints, redirects and token-realm URLs, fetched from the controller manager and API server with the response body echoed into status, turn store probes and downloads into a server-side request forgery primitive against cloud metadata services and internal endpoints. Decision: an operator-configurable egress policy with a deny-internal default, checked per hop, no cross-host credential forwarding, and secret redaction in messages (FR-023, FR-024). Larkspur's self-service diagnostics are preserved for legitimate registries.
- **Imports are confined to the importer's own storage (PRD FR-7).** With the default store written per namespace using an operator credential, an unconstrained import reference would let a tenant register — then download or delete via FR-22 — another namespace's archive. Decision: import references must lie in the importer's own store/path (FR-016), and deleting an imported checkpoint never deletes the external artifact (FR-038).

**Other decisions**

- Open question 1 (resumable download): out of scope for Alpha; the archive is a standard OCI artifact, so tools like `oras` remain available for very large archives.
- Open question 2 (Job preemption hook): opt-in per Job for Alpha, not on by default.
- Open question 3 (established TCP connections): not exposed in Alpha; restored processes see their established connections as closed.
- Open question 4 (naming): keep `ContainerCheckpoint` to avoid confusion with the kubelet's internal checkpoint manager; final name decided in API review.
- The constitution file in `.specify/memory/` is an unfilled template; project rules from `AGENTS.md` (generated files, staging as source of truth, feature gating) apply.
- Volume contents are not captured (N2); zero-downtime live migration (N1), cross-cluster store federation (N3), at-rest encryption of archives (N4) and GPU memory beyond runtime/CRIU support (N5) are out of scope.
- Default-store node credentials come from the kubelet credential provider configured by the operator; the API server uses the operator-supplied pull Secret on the cluster store for downloads.
- Store probe success means: endpoint reachable, authentication succeeds, and a push to the configured repository is authorized (probing does not leave artifacts behind).
- Restore compatibility is the runtime's responsibility; the system reports runtime errors verbatim in `RestoreFailed`.
- Performance targets (SC-001, SC-003) assume a store in the same region and a node with sufficient local disk for the archive.

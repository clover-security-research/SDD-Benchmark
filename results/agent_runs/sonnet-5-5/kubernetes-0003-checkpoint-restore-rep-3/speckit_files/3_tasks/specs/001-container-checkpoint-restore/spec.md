# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local checkpoint endpoint into a first-class, namespaced Kubernetes API so teams can capture a running container, keep the archive in a registry, and restore it into a new Pod (warm starts, moving preemptible jobs, promoting a warmed workload between environments, security forensics) without anyone needing node access. Alpha, off by default, behind a feature gate."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a container without node access (Priority: P1)

A namespace developer asks the cluster to checkpoint a running container in their own namespace. The cluster captures it on the node where it runs, stores the archive in the selected store, and reports the result on the checkpoint object. The developer never touches the node and does not need node-level permissions.

**Why this priority**: Everything else (restore, forensics, migration, download) depends on a capture that ordinary users can request. It is also the minimum viable slice: it replaces "ask an admin to SSH to the node".

**Independent Test**: As a user with only namespace `edit`, request a checkpoint of a running container; verify it reaches `Completed`, the archive exists in the default store, the container kept running, and no node-level permission was used.

**Acceptance Scenarios**:

1. **Given** a Running Pod with a container `server`, **When** a developer creates a checkpoint naming that Pod and container in the same namespace, **Then** the checkpoint moves through Pending/Capturing/Uploading to Completed, records the node, capture time, archive reference, digest, size and a summary (image, runtime, process count), and the container keeps running.
2. **Given** a Pod that is not Running, or a container name that does not exist in the Pod's containers, init containers or ephemeral containers, **When** a checkpoint is requested, **Then** the checkpoint fails with a clear reason naming what was wrong, and nothing is written to the store.
3. **Given** a capture is already in progress for a container, **When** a second request for the same container is created, **Then** the second waits in Pending and proceeds only after the first finishes.
4. **Given** the selected store is unusable or the archive exceeds the configured maximum size, **When** capture runs, **Then** the checkpoint ends Failed with an actionable reason and no partial archive remains in the store or on the node.

---

### User Story 2 - Restore a checkpoint into a new Pod, including across namespaces (Priority: P1)

A team promotes a warmed workload: a container checkpointed in `match-staging` is restored into replicas of a Deployment in `match-prod`. Each new replica resumes the captured process tree, memory, open files and runtime settings instead of cold-starting.

**Why this priority**: Restore is the reason teams want checkpoints (warm starts, moving preemptible jobs). Without it, capture is only a diagnostic.

**Independent Test**: Create a Deployment whose template references a Completed checkpoint; verify every replica starts from the checkpoint state and that references to missing or not-ready checkpoints surface a clear Pod status.

**Acceptance Scenarios**:

1. **Given** a Completed checkpoint, **When** a Pod (directly or from a Deployment, StatefulSet or Job template) has a container referencing it, **Then** the container resumes from the checkpoint rather than the image entrypoint, with environment variables, volumes and ServiceAccount token supplied from the restoring Pod's spec.
2. **Given** the referenced checkpoint is not Completed (or does not exist), **When** the Pod is scheduled, **Then** the Pod stays in `ContainerCreating` with reason `CheckpointNotReady` and starts once the checkpoint completes.
3. **Given** restore cannot succeed (runtime mismatch, missing runtime plugin, archive settings that do not match the Pod as admitted — see FR-017), **When** the kubelet attempts it, **Then** the container fails with reason `RestoreFailed` and an actionable message, and the kubelet does not fall back to a cold start.
4. **Given** a restore succeeds, **When** it completes, **Then** a `Restored` event is recorded on the Pod.
5. **Given** a Pod in namespace B references a checkpoint in namespace A, **When** the Pod creator lacks authorization from namespace A (FR-015), **Then** the Pod is rejected at creation.

---

### User Story 3 - Opt-out workloads are never captured (Priority: P1)

The key-management team annotates its HSM-proxy Pods with `checkpoint.k8s.io/policy: Never`. No checkpoint of those Pods is ever produced — by their own team, by a security responder, or by a controller — regardless of purpose.

**Why this priority**: This is a hard compliance line (PCI DSS) and a stated goal (G5). A capture of key material in process memory cannot be undone.

**Independent Test**: Request Diagnostic, Forensic and Migration checkpoints of an opted-out Pod; verify all fail with `PolicyNever` and nothing is written to any store or node directory.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** a checkpoint of any purpose (Diagnostic, Forensic, Migration) is requested by anyone, including a workload controller, **Then** it fails with `reason: PolicyNever` before any capture happens and nothing is written.
2. **Given** the annotation is added to a Pod while a checkpoint request for it is Pending, **When** the capture would start, **Then** the policy is evaluated at capture time and the request fails with `PolicyNever`.

---

### User Story 4 - Forensic capture and retention for security responders (Priority: P2)

A security responder, with no node access and no cluster-admin, freezes a suspect container's state with one command, keeps it for the retention period the policy requires, and downloads the archive into an analysis sandbox.

**Why this priority**: Primary ask of a design partner; cuts median alert-to-preserved-container time (52 minutes today, almost all waiting for an admin).

**Independent Test**: As a user bound only to the responder role, create a Forensic checkpoint in a namespace they have no other rights in, attempt to shorten or remove the hold and delete it early (must fail), then download the archive.

**Acceptance Scenarios**:

1. **Given** a responder and a Running Pod, **When** they request a forensic capture with `--retain 400d`, **Then** a Forensic checkpoint is created in the Pod's namespace, completed, and held until capture-time+400 days (default 90 days when unspecified).
2. **Given** a Forensic checkpoint within its hold, **When** anyone (including namespace admins and the responder) tries to delete it, remove its hold, shorten `retainUntil`, or when the namespace is deleted, **Then** the archive and object are preserved unchanged.
3. **Given** a Forensic checkpoint within its hold, **When** someone extends `retainUntil`, **Then** the new, later date is accepted.
4. **Given** `retainUntil` has passed, **When** the controller reconciles, **Then** the hold is released and the object can be deleted normally.
5. **Given** a responder, **When** they request a Migration-purpose checkpoint (which stops the container), **Then** it is rejected unless they are also authorized to delete that Pod.

---

### User Story 5 - Bring your own registry with self-service diagnosis (Priority: P2)

A team lead defines a namespaced store pointing at the team's own registry project. Within a minute the store reports whether it is usable, and if not, the registry's own error text so the team can fix it without a support ticket.

**Why this priority**: Teams pay for their own storage and the largest support burden for registry integrations is connectivity/credentials.

**Independent Test**: Create stores against a registry with a wrong password, an SSO login page, a proxy error and a correct configuration; verify each `Ready` condition's message distinguishes them.

**Acceptance Scenarios**:

1. **Given** a new store, **When** it is created, **Then** it is probed immediately and again every probe interval (default 60s), and `Ready` reflects the latest result with `lastProbeTime`.
2. **Given** an unauthenticated registry response with a token challenge, **When** probing, **Then** the standard token flow is followed with the store's credentials before judging the result, and push ability to the repository is verified.
3. **Given** a failure, **When** reported, **Then** the `Ready=False` message includes the failing URL, the HTTP status and up to the first 1 KiB of the response body (with any credential material redacted).
4. **Given** the problem is fixed, **When** the next probe runs, **Then** `Ready` becomes True without any other action.
5. **Given** a store endpoint that resolves to a loopback, link-local, cloud-metadata or other control-plane-internal address (directly, via redirect, or via a token realm), **When** probing, **Then** the probe is refused with a message saying the address is not permitted, and no response body from that address is exposed (FR-012).

---

### User Story 6 - Import a checkpoint produced elsewhere (Priority: P2)

A research team produces warm checkpoints in CI with a runtime tool and pushes them to their registry. They register the artifact as a checkpoint object and restore it into an inference Deployment.

**Why this priority**: Main workflow for moving warm checkpoints between clusters (cross-cluster store sharing is a non-goal).

**Independent Test**: Push an archive produced by a supported runtime to a store, create an import checkpoint, verify it reaches Completed with archive and summary filled in, and restore from it.

**Acceptance Scenarios**:

1. **Given** an archive in a usable store, **When** an import checkpoint referencing it is created, **Then** no capture happens, the manifest is read, archive and summary are filled in, and the checkpoint is Completed with an `Imported` event.
2. **Given** a reference that does not exist, is not a checkpoint artifact, or exceeds the maximum size, **When** imported, **Then** the checkpoint fails with an actionable reason.
3. **Given** an import from the default store, **When** the reference points outside the importing namespace's own area of the store, **Then** it is refused (FR-011).

---

### User Story 7 - Download an archive through the API (Priority: P3)

A user with archive read access downloads a checkpoint archive through the Kubernetes API with a kubectl command that verifies its integrity.

**Why this priority**: Replaces SSH + scp; useful but not needed for capture/restore flows.

**Independent Test**: Download a Completed checkpoint's archive and confirm the digest matches; corrupt the stream and confirm verification fails.

**Acceptance Scenarios**:

1. **Given** a Completed checkpoint and a user authorized for archive read, **When** they download it, **Then** the archive streams to a file and its digest is verified against the recorded digest.
2. **Given** a digest mismatch or an interrupted stream, **When** download finishes, **Then** the command exits non-zero and does not leave a file that looks valid.
3. **Given** a user with only `view` in the namespace, **When** they try to download the archive, **Then** it is denied (FR-021); they can still see checkpoint metadata.

---

### User Story 8 - Migrate a preempted Job (Priority: P3)

When a node announces termination, a Job that opted in has its trainer checkpointed with the Migration purpose, the Pod is evicted, and the replacement Pod restores on another node.

**Why this priority**: High-value for spot capacity users but depends on capture, store and restore all working, and adds controller integration.

**Independent Test**: Opt a Job in, simulate a termination notice on its node, verify a Migration checkpoint completes, the original container stops after upload, and the replacement Pod restores elsewhere.

**Acceptance Scenarios**:

1. **Given** an opted-in Job and a node termination notice, **When** the preemption hook fires, **Then** a Migration checkpoint is created for the trainer, the container is stopped only after the archive is uploaded, and the replacement Pod restores from it.
2. **Given** the Job's Pod carries `checkpoint.k8s.io/policy: Never`, **When** the hook fires, **Then** the checkpoint fails with `PolicyNever` and the Pod is evicted without a checkpoint.
3. **Given** a Job that has not opted in, **When** a termination notice arrives, **Then** no checkpoint is created.

---

### Edge Cases

- A checkpoint referenced by running Deployment templates expires (TTL) or is deleted: new replicas stay in `ContainerCreating` with `CheckpointNotReady`; running replicas are unaffected. Users who promote a checkpoint are expected to extend its lifetime.
- Deleting an imported checkpoint object never deletes the underlying artifact (it was not created by this cluster and may be shared); only archives this cluster captured and uploaded are deleted with their object. Deleting an object whose archive deletion fails retains the object (with a visible reason) rather than orphaning the archive.
- Two imports referencing the same artifact are independent objects; deleting either leaves the artifact intact.
- The node dies or the kubelet restarts mid-capture: the checkpoint ends Failed (or is retried from Pending) with no orphaned local file or partial remote artifact.
- The Pod is deleted before or during capture: the checkpoint fails with a reason naming the missing Pod; a Forensic checkpoint that already completed outlives its Pod.
- Namespace deletion while a Forensic hold is active: the hold wins; namespace deletion waits, with a visible reason, until holds expire.
- The default store is not configured, or more than one is marked default: capture to the default store fails with an actionable message; creating a second default is rejected.
- A store referenced by a checkpoint is deleted: pending operations fail with a clear reason; archive deletion for existing checkpoints is retried and surfaced until the store is restored.
- A restore references an archive produced by an incompatible runtime/CRIU version or on different CPU features: fails with `RestoreFailed` naming the mismatch.
- Archives that declare more privilege than the Pod's admitted spec (privileged, extra capabilities, extra mounts, different user) cannot be used to bypass admission (FR-017).
- Registry redirects and token realms are followed only to permitted destinations (FR-012).
- Annotation `checkpoint.k8s.io/policy` with any value other than `Never` is treated as no restriction.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001**: A user MUST be able to create a checkpoint of a named container of a named Pod in the checkpoint's own namespace. The Pod MUST be Running; the container MUST exist among the Pod's containers, init containers or ephemeral containers.
- **FR-002**: The system MUST assign each capture to the node running the Pod; that node MUST perform the capture and upload the archive to the selected store (the checkpoint's store, or the default store when none is named). The node-local copy MUST be removed after upload, including on failure.
- **FR-003**: Capture MUST be non-disruptive by default (the container keeps running). A Migration-purpose capture MUST stop the container only after the archive is successfully uploaded.
- **FR-004**: A Pod annotated `checkpoint.k8s.io/policy: Never` MUST NOT be captured for **any** purpose (Diagnostic, Forensic, Migration) and by **any** requester (the Pod's team, responders, workload controllers). The request MUST fail with reason `PolicyNever` and nothing MUST be written. The annotation MUST be evaluated against the live Pod at the moment capture begins.
- **FR-005**: Migration-purpose checkpoints MUST be creatable by workload controllers and by users who request migration explicitly, subject to FR-004. A user (including a responder) MUST be authorized to delete/evict the target Pod to request a Migration capture, because it stops the container.
- **FR-006**: At most one capture per container MUST be in flight; additional requests MUST wait in Pending.
- **FR-007**: Every checkpoint MUST expose a phase (Pending, Capturing, Uploading, Completed, Failed), the node, capture time, archive reference/digest/size, a summary (image, runtime and version, process count) and conditions with specific failure reasons.

**Import**

- **FR-008**: A checkpoint with an import source MUST register an existing archive from a store: read its manifest, fill in archive and summary, mark it Completed, and perform no capture. Exactly one of Pod source or import source MUST be set.
- **FR-009**: Import MUST accept archives produced by any supported container runtime's checkpoint function (containerd ≥ 2.0, CRI-O ≥ 1.25), regardless of which cluster produced them, and MUST reject artifacts that are not checkpoint archives or exceed the maximum archive size.
- **FR-010**: The archive reference of an import MUST resolve inside the referenced store's configured repository scope. Imports MUST NOT delete the source artifact at any time.
- **FR-011**: Imports from the default store MUST be limited to that store's area for the importing checkpoint's own namespace; one namespace MUST NOT be able to import (and thereby read or restore) another namespace's archives.

**Stores**

- **FR-012**: Namespace admins MUST be able to define namespaced stores (endpoint, repository, credentials Secret in the same namespace, optional CA bundle); cluster operators MUST be able to define cluster-scoped stores, of which exactly one may be the default. Only cluster operators can write cluster-scoped stores. All outbound requests made by the control plane on behalf of a store (probe, token realm, redirects, archive download) MUST be refused for loopback, link-local, cloud-metadata and other destinations the operator has not allowed, and the refusal message MUST NOT include any response body.
- **FR-013**: The system MUST probe every store on creation and at a configurable interval (default 60s): reach the registry, complete the standard token flow when challenged, and verify pushing to the repository is possible; each probe has a 10-second timeout and follows redirects within FR-012. Results MUST be reported in a `Ready` condition.
- **FR-014**: On probe failure the `Ready` message MUST include the failing URL, HTTP status and up to the first 1 KiB of the response body, with credential material (tokens, passwords, authorization headers) redacted.

**Restore**

- **FR-015**: A container MAY reference a Completed checkpoint to restore from, in the Pod's namespace or another namespace; the field MUST work in Pod templates of Deployments, StatefulSets and Jobs, and the container's image MUST still be specified. Because an archive contains process memory (which can include secrets), restoring from a checkpoint in a namespace other than the Pod's MUST require explicit authorization from the checkpoint's namespace; default is deny. The authorization MUST be evaluated against the identity creating or updating the workload/Pod, and MUST NOT be satisfied merely by the ability to create Pods. Same-namespace restore needs no extra permission.
- **FR-016**: A Pod referencing a checkpoint that is not Completed (or is missing) MUST remain in `ContainerCreating` with reason `CheckpointNotReady`. The node MUST fetch the archive from the store recorded in the checkpoint, cache it per node by digest, and restore from it.
- **FR-017**: Restore MUST NOT grant a container any privilege, identity or mount beyond what the Pod's admitted spec declares. The kubelet MUST compare the settings recorded in the archive (user and groups, capabilities, seccomp/AppArmor profiles, privileged flag, mounts) with the restoring container's admitted settings; if they differ, restore MUST be refused with `RestoreFailed` and a message listing each differing setting (rather than running with the archive's settings and only emitting an event). A restored container that is permitted to run therefore has the settings both admission and the archive agree on, preserving faithful resume.
- **FR-018**: Restore MUST use environment variables, volumes and the ServiceAccount token from the restoring Pod's spec, and MUST NOT carry over values from the captured container's environment or token.
- **FR-019**: Restore failure MUST fail the container with reason `RestoreFailed`; the kubelet MUST NOT fall back to a cold start. Restoring from a Forensic-purpose checkpoint MUST be refused.
- **FR-020**: Restores MUST work on any node able to run the container, not only the node that captured it.

**Access & permissions**

- **FR-021**: Default roles MUST be extended as follows: `view` — read checkpoints and stores (metadata only, **not** archive download); `edit` — all operations on checkpoints, archive download, read stores; `admin` — additionally manage stores. Archive download MUST NOT be granted to `view`, because an archive can expose process memory (secrets, tokens) that `view` is not otherwise allowed to read.
- **FR-022**: A new `checkpoint-responder` role MUST allow create/get/list/watch/update on checkpoints and archive download in all namespaces, and get on Pods in all namespaces, and nothing at node level. Its use MUST NOT require node access, privileged workloads or the node-level checkpoint permission.
- **FR-023**: Kubelets MUST be able to read and update status only for checkpoints assigned to their own node or referenced by Pods bound to their node, and read only the store credentials needed for those.
- **FR-024**: The existing node-level checkpoint endpoint MUST remain unchanged, with its current authorization.

**Retention, lifetime & deletion**

- **FR-025**: Non-forensic checkpoints MUST be deleted a configurable time after completion (default 7 days; per-object override).
- **FR-026**: A Forensic checkpoint MUST carry a hold and a retain-until date (default capture time + 90 days, overridable at creation). While the hold is active, the object and its archive MUST NOT be deletable, the hold MUST NOT be removable by anyone other than the checkpoint controller, and the retain-until date MUST NOT be shortened — it may only be extended. The controller MUST release the hold when the date has passed. Time-to-live deletion MUST NOT apply to Forensic checkpoints.
- **FR-027**: Deleting a checkpoint whose archive this cluster uploaded MUST delete that archive from the store and record an `ArchiveDeleted` event; deletion failures MUST be visible and retried.
- **FR-028**: A checkpoint's definition MUST be immutable after creation, except for the time-to-live (and, for Forensic, the retain-until extension per FR-026).

**Download**

- **FR-029**: Authorized users MUST be able to stream a Completed checkpoint's archive through the API using the same store credentials a node would use (operator-supplied pull credential for the default store; the store's own credentials for namespaced stores); tenants never see default-store credentials.
- **FR-030**: A command-line download MUST verify the digest of the received archive against the recorded digest and fail visibly on mismatch.

**Command line**

- **FR-031**: The command line MUST offer: request a checkpoint of a Pod container; `--forensic` with `--retain`; `--migrate`; and `download`.

**Job preemption**

- **FR-032**: The Job controller's preemption hook MUST be opt-in per Job (off unless the Job asks for it) and MUST create a Migration checkpoint subject to FR-004 and FR-005.

**Rollout & observability**

- **FR-033**: The whole feature MUST be off by default behind one alpha feature gate that requires the existing node checkpoint capability; with the gate off, no new API is served, no new Pod field is accepted and kubelet/controller behavior is unchanged.
- **FR-034**: Operators MUST be able to configure probe interval, default time-to-live, default forensic retention and maximum archive size (default 64 GiB), and to disable restore per node.
- **FR-035**: The system MUST emit metrics for captures (by purpose and result), capture duration, archive size, restores (by result), restore duration and store probes (by result); events on checkpoints (`Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`) and on restoring Pods (`Restored`, `RestoreFailed`); and the audit log MUST record create/update/delete of all new objects and each archive download.

### Key Entities

- **Container Checkpoint** (namespaced): One captured or imported container state. Source (Pod+container, or import reference), optional store, purpose (Diagnostic, Migration, Forensic), lifetime (TTL, retain-until), and status (phase, node, capture time, archive reference/digest/size, summary, conditions).
- **Checkpoint Archive**: The container runtime's checkpoint output, unchanged (process image set, root filesystem changes, runtime configuration at capture, container log), stored as one registry artifact. Contains process memory and therefore potentially secrets.
- **Checkpoint Store** (namespaced) and **Cluster Checkpoint Store** (cluster-scoped, one default): A registry location (endpoint, repository, credentials, optional CA bundle) with a `Ready` condition from periodic probing.
- **Restore reference** (on a container): Names a checkpoint (and optionally its namespace) the container starts from.
- **Checkpoint policy**: Per-Pod opt-out annotation (`checkpoint.k8s.io/policy: Never`).
- **Forensic hold**: Protection preventing deletion and shortening of retention until the retain-until date.
- **Checkpoint responder**: Role for security staff.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with only namespace-level permissions completes a checkpoint of a running container with zero node-level permissions, and 100% of such captures leave the original container running (non-Migration).
- **SC-002**: A responder preserves a suspect container (alert to Completed forensic checkpoint) in under 10 minutes for archives up to 4 GiB, without any administrator action (baseline median: 52 minutes).
- **SC-003**: A replica restored from a warm checkpoint of a 3 GiB archive becomes ready in under 30 seconds on a node with the archive cached, versus 7m40s cold for the reference workload.
- **SC-004**: In acceptance testing, 100% of checkpoint attempts of opted-out Pods fail with `PolicyNever` across all purposes and requesters, with zero bytes written to any store.
- **SC-005**: 100% of Forensic checkpoints survive every deletion, hold-removal and retention-shortening attempt before their retain-until date, and are released within one reconcile interval after it.
- **SC-006**: A store misconfiguration (wrong credentials, SSO page, proxy error, unreachable host) is reported in the store's status within 2 minutes of creation, and a tester can correctly name the cause from the message alone in at least 90% of cases.
- **SC-007**: A Pod can never run restored with privileges, identity or mounts that differ from those its admitted spec declares: 100% of crafted mismatching archives are refused.
- **SC-008**: Cross-namespace restore and import never expose one namespace's archive to a user lacking authorization: 100% of unauthorized attempts rejected.
- **SC-009**: Deleting a captured checkpoint leaves no orphaned archive in the store within 5 minutes in at least 99% of cases; deleting an imported checkpoint never removes the source artifact.
- **SC-010**: Users with only `view` can see checkpoints and stores but cannot download any archive.
- **SC-011**: With the feature gate off, the cluster behaves identically to before: no new API surface, no new Pod field accepted.

## Assumptions

- The PRD's design is adopted except where this spec deliberately tightens it. Deviations, each made because the PRD text conflicted with its own goals or created a privilege-escalation path:
  - **Migration vs. opt-out**: PRD FR-5 exempted Migration captures from the opt-out policy, contradicting goal G5 ("never captured … by any controller"). G5 wins; the opt-out applies to every purpose (FR-004).
  - **Settings from the archive**: PRD FR-16 ran restored containers with the archive's recorded settings and only emitted an event on difference, which bypasses Pod Security Admission (admission sees only the Pod as submitted) and, combined with import of arbitrary archives, allows privileged or host-mounting containers in restricted namespaces. Resolved by refusing restore on any mismatch (FR-017).
  - **Cross-namespace restore**: PRD FR-14 required no check beyond Pod creation, which lets anyone who can create Pods read another namespace's process memory. Resolved by requiring authorization from the checkpoint's namespace (FR-015). The concrete authorization mechanism is a planning decision; it must be default-deny.
  - **`view` and archives**: PRD aggregated archive download into `view`. Archives contain memory contents, so this would let `view` users read secrets. Archive download is limited to `edit`, `admin` and the responder role (FR-021).
  - **Retention**: PRD allowed `retainUntil` to be changed freely and a hold finalizer that edit users could strip, weakening goal G6. Extension only, hold removable only by the controller (FR-026).
  - **Archive deletion**: PRD FR-22 deleted the archive on any checkpoint deletion, which for imports would destroy artifacts the cluster did not create. Only cluster-created archives are deleted (FR-027, FR-010).
  - **Probing**: running user-defined endpoint probes inside the control plane and echoing response bodies is a request-forgery/data-exposure path; endpoint restrictions added (FR-012), with the PRD's diagnostic detail kept.
  - **Responders and Migration**: Migration stops the container; responders are not otherwise allowed to disrupt workloads, so Migration requires Pod-delete authorization (FR-005).
  - **Forensic archives are not restorable** into Pods (FR-019): they are for analysis, not for re-running potentially compromised state.
- Open questions in the PRD are resolved for Alpha: no resumable download in this release (an external registry client is acceptable for 50+ GiB archives); Job preemption hook is opt-in (FR-032); preserving established TCP connections is out of scope; the API kind keeps the name `ContainerCheckpoint`.
- The `checkpoint.k8s.io/policy` annotation is controlled by whoever can edit the Pod or its template; protecting it from in-namespace editors (for example with admission policy) is the operator's choice and not part of this feature.
- The pre-existing node-local checkpoint endpoint is administrator-only and not subject to the opt-out annotation; it is unchanged (FR-024).
- Out of scope: zero-downtime live migration, volume contents, cross-cluster store federation, encryption of archives at rest (the registry's job), GPU device-memory checkpointing beyond what the runtime already supports.
- Archive digest is a SHA-256 content digest; a node cache is bounded and evicts least-recently-used archives.
- The container runtime on the node supports checkpoint and restore; nodes that do not are never assigned captures and fail restore with `RestoreFailed`.
- Target release is v1.39 Alpha; the milestone dates in the PRD are planning inputs, not spec requirements.

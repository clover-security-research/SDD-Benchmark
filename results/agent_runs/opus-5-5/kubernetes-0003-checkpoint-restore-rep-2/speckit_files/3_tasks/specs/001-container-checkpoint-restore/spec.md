# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)': turn the kubelet's node-local checkpoint endpoint into a first-class, namespaced Kubernetes API so teams can capture a running container, store the archive in an OCI registry, and restore it into a new Pod (warm starts, moving preemptible Jobs, promoting a warmed workload between environments, security forensics) without anyone needing node access. Target: KEP Alpha in v1.39 behind the `ContainerCheckpointAPI` feature gate (off by default, requires the existing `ContainerCheckpoint` gate)."

## Overview

Today a container can only be checkpointed through a kubelet endpoint that is authorized as `nodes/checkpoint` (held only by cluster administrators in practice), writes the archive to the node's disk, and has no restore path through Kubernetes. This feature adds a namespaced API to capture, store, download, import and restore container checkpoints, so namespace users, security responders and workload controllers can use checkpointing without node access.

Because a checkpoint archive contains the full memory of a process — including any credentials, keys and tokens it held — and the runtime settings it ran with, this specification treats an archive as being at least as sensitive as the Secrets of the namespace it was captured in, and treats restore as equivalent to starting a container with the archive's settings. Several requirements below therefore tighten the PRD; every deviation is listed in [Decisions that deviate from the PRD](#decisions-that-deviate-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container through the API (Priority: P1)

A namespace developer checkpoints a container of a running Pod in their own namespace by creating a checkpoint object (directly or with `kubectl checkpoint`). The capture is non-disruptive: the container keeps running. The archive is written to the cluster's default store, and the developer can see the checkpoint's progress, node, size and a summary (image, runtime, process count, recorded security settings) from the API.

**Why this priority**: Everything else (restore, forensics, download) depends on being able to capture and store an archive without node access. This alone already delivers G1 and G7.

**Independent Test**: With only the default store configured, create a checkpoint for a running container as a user holding `edit` in the namespace and no node permissions; verify it reaches `Completed`, the container is still running, the archive exists in the store at the namespace-scoped location, and no file remains on the node.

**Acceptance Scenarios**:

1. **Given** a running Pod `web-1` with container `app` in namespace `team-a` and a user with `edit` in `team-a` only, **When** the user creates a `Diagnostic` checkpoint of `web-1/app`, **Then** the checkpoint moves through `Pending` → `Capturing` → `Uploading` → `Completed`, `status.nodeName`, `status.capturedAt`, `status.archive` (reference, digest, size) and `status.summary` are populated, and `app` is still running with an unchanged restart count.
2. **Given** a second checkpoint is requested for the same container while one is `Capturing`, **When** it is created, **Then** it stays `Pending` until the first finishes and then proceeds.
3. **Given** the named Pod is not `Running`, or the named container does not exist in its regular, init or ephemeral containers, **When** a checkpoint is created, **Then** it moves to `Failed` with a reason (`PodNotRunning` / `ContainerNotFound`) and a message naming the Pod and container.
4. **Given** the checkpoint names a Pod in a different namespace, **When** it is created, **Then** the request is rejected: a checkpoint always captures a Pod in its own namespace.
5. **Given** the archive exceeds the configured maximum archive size, **When** the capture completes, **Then** the checkpoint is `Failed` with reason `ArchiveTooLarge`, nothing is uploaded, and the local file is removed.

---

### User Story 2 - Restore a checkpoint into a new Pod (Priority: P1)

A developer references a `Completed` checkpoint from a container's `restoreFrom` field (directly in a Pod or in a Deployment/StatefulSet/Job template). Each new Pod resumes from the captured state on whatever node it is scheduled to, with its own environment, volumes and ServiceAccount token. Restoring into a different namespace (Talon's `match-staging` → `match-prod`) works when the checkpoint's owners have explicitly allowed that namespace.

**Why this priority**: Warm starts and migration are the main business value (Talon: 7m40s cold vs 14s restored; Corvid: 2,870 GPU-hours/month).

**Independent Test**: Capture a stateful test process (e.g. a counter held in memory), create a Deployment with 3 replicas restoring from it, and verify each replica continues from the captured value, on any node, with the Pod's environment and volumes.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in `team-a`, **When** a Pod in `team-a` restores from it, **Then** the container resumes from the captured state and a `Restored` Event is recorded on the Pod.
2. **Given** a `Completed` checkpoint in `match-staging` whose restore grant lists `match-prod`, **When** the `match-prod` Deployment template references it with `namespace: match-staging`, **Then** every replica restores successfully.
3. **Given** a checkpoint in `payments` that does **not** grant restore to `team-b`, **When** anyone creates a Pod in `team-b` referencing it (directly or through a controller), **Then** Pod creation is rejected with a message naming the checkpoint, the source namespace and the missing grant — regardless of who created the Pod.
4. **Given** the referenced checkpoint is not yet `Completed`, **When** the Pod is scheduled, **Then** the container stays waiting with reason `CheckpointNotReady` and starts once the checkpoint completes.
5. **Given** the archive's recorded runtime settings require more privilege than the restoring container's spec declares (for example the archive was `privileged`, ran as UID 0, or had capabilities or host mounts the Pod does not declare), **When** the kubelet prepares the restore, **Then** the container fails with reason `RestoreSettingsExceedPod` and a message listing each offending setting; it is not started and does not fall back to a cold start.
6. **Given** the archive's recorded settings are equal to or less privileged than the Pod's declared settings but not identical, **When** the container restores, **Then** it runs with the archive's settings and a `RestoreSettingsDiffer` Event lists the differences.
7. **Given** restore fails for a runtime reason (runtime mismatch, missing plugin, image mismatch), **When** the container starts, **Then** it fails with reason `RestoreFailed` and an actionable message; no cold start occurs.

---

### User Story 3 - Forensic capture without node access (Priority: P1)

A security responder bound to `checkpoint-responder` freezes the state of a suspicious container in any namespace with `kubectl checkpoint <pod> -c <container> -n <ns> --forensic --retain 400d`. The archive goes to a store the namespace team does not control, is held unchanged for the retention period, and can be downloaded by responders into an analysis sandbox. The namespace team cannot shorten, delete, alter or download the capture.

**Why this priority**: Meridian's median of 52 minutes from alert to preserved state was almost entirely waiting for node access; this is the forensic use case KEP-2008 was named for.

**Independent Test**: As a responder with no node access and no namespace role, capture a container in a namespace; then, as that namespace's `admin`, attempt to delete the checkpoint, remove its finalizer, shorten `retainUntil`, download the archive and delete the archive from the store; all must fail. Advance past `retainUntil` and verify the hold is released.

**Acceptance Scenarios**:

1. **Given** a responder and a running Pod in `payments`, **When** the responder runs `kubectl checkpoint … --forensic --retain 400d`, **Then** a `Forensic` checkpoint is created in `payments`, stored in the cluster forensic store, with `retainUntil` = capture time + 400 days and the `checkpoint.k8s.io/forensic-hold` finalizer.
2. **Given** no `--retain`, **When** a forensic checkpoint is created, **Then** `retainUntil` defaults to capture time + 90 days (configurable).
3. **Given** a forensic checkpoint under hold, **When** any principal other than the checkpoint controller tries to remove the finalizer, set `retainUntil` earlier, or change any other spec field, **Then** the request is rejected; **When** a responder sets `retainUntil` later, **Then** it succeeds.
4. **Given** a forensic checkpoint, **When** a namespace `view`, `edit` or `admin` user requests its archive, **Then** the request is denied; **When** a responder requests it, **Then** the archive streams and its digest matches `status.archive.digest`.
5. **Given** a forensic checkpoint, **When** any Pod references it in `restoreFrom`, **Then** Pod creation is rejected: forensic captures are evidence and are never restored.
6. **Given** `retainUntil` has passed, **When** the controller reconciles, **Then** it removes the finalizer and the checkpoint (and its archive) can then be deleted normally.
7. **Given** a namespace `edit` user, **When** they try to create a checkpoint with `purpose: Forensic`, **Then** it is rejected; only principals with the forensic permission can create forensic captures.

---

### User Story 4 - Opt-out workloads are never captured (Priority: P1)

The key-management team annotates its HSM-proxy Pods with `checkpoint.k8s.io/policy: Never`. No checkpoint of those Pods is ever written — whether requested by the team, by a responder, by `kubectl checkpoint --migrate` or by a workload controller's preemption hook.

**Why this priority**: G5 is a hard compliance line for Meridian's QSA; violating it blocks adoption for regulated users.

**Independent Test**: Annotate a Pod with the opt-out and attempt captures of every purpose (`Diagnostic`, `Migration`, `Forensic`) as every persona and via the Job preemption hook; verify all fail with `PolicyNever` and nothing is written to any store or to node disk.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** a checkpoint of any purpose is requested by anyone, **Then** it fails with reason `PolicyNever` and no archive is created on the node or in any store.
2. **Given** a Job whose Pod carries the opt-out runs on a node receiving a termination notice, **When** the preemption hook runs, **Then** no checkpoint is created and the Pod is handled by normal eviction (cold restart).
3. **Given** the annotation is added after the checkpoint was created but before the node performs the capture, **When** the node evaluates the request, **Then** it re-reads the Pod and fails the capture with `PolicyNever`.

---

### User Story 5 - Bring your own registry with self-service troubleshooting (Priority: P2)

A team lead creates a `CheckpointStore` in their namespace pointing at the team's registry project with a push credential Secret from the same namespace. Within about a minute the store reports `Ready=True`, or `Ready=False` with a reason and the registry's own error, so the team can fix it without a support ticket.

**Why this priority**: Required by Corvid and Larkspur for cost ownership and by Larkspur for support load, but capture/restore work without it using the default store.

**Independent Test**: Create stores with (a) a wrong password, (b) an endpoint that answers with an HTML SSO page, (c) an unreachable host, (d) a correct configuration; verify each shows the expected `Ready` status, reason and message within 90 seconds, and that (d) flips to `Ready=True` after (a) is corrected.

**Acceptance Scenarios**:

1. **Given** a store with invalid credentials, **When** it is probed, **Then** `Ready=False, reason=AuthFailed` and the message contains the URL that failed, the HTTP status and up to the first 1 KiB of the response body, with any credential or token values redacted.
2. **Given** the credentials are fixed, **When** the next probe runs (within 60 seconds), **Then** the store turns `Ready=True`.
3. **Given** a store whose endpoint (or a redirect, or the token-service URL it announces) resolves to a loopback, link-local, cloud-metadata, or cluster-internal address not allowlisted by the operator, **When** it is probed, **Then** the probe does not connect, and the store shows `Ready=False, reason=EndpointNotAllowed` naming the refused address.
4. **Given** a store whose endpoint is plain `http://`, **When** it is created, **Then** it is rejected at validation: stores must use HTTPS.
5. **Given** a checkpoint referencing a namespace store, **When** it is captured, **Then** the archive is pushed with that store's credentials into that store's repository.
6. **Given** a checkpoint referencing a store in another namespace, **When** it is created, **Then** it is rejected.

---

### User Story 6 - Migrate a preempted Job (Priority: P2)

A Job opts in to the preemption hook. When its node receives a termination notice, the Job controller creates a `Migration` checkpoint of the trainer; after the archive is uploaded the container is stopped and the Pod evicted; the replacement Pod restores from the checkpoint on another node.

**Why this priority**: Corvid's largest saving, but depends on capture (US1) and restore (US2) and is opt-in per Job.

**Independent Test**: Run an opted-in Job with an in-memory progress counter, simulate a node termination notice, verify the replacement Pod on a different node resumes from the captured counter.

**Acceptance Scenarios**:

1. **Given** an opted-in Job on a node that receives a termination notice, **When** the hook fires, **Then** a `Migration` checkpoint is created, the container stops only after upload succeeds, and the replacement Pod restores from it.
2. **Given** the upload fails or the notice window expires first, **When** the hook gives up, **Then** the container is not stopped by the checkpoint flow, the checkpoint is `Failed`, and the replacement Pod starts cold.
3. **Given** a namespace `edit` user, **When** they run `kubectl checkpoint --migrate`, **Then** a `Migration` checkpoint is created in their namespace and the container is stopped after upload.

---

### User Story 7 - Import an externally produced checkpoint (Priority: P3)

A research team builds warm checkpoints in CI with `crictl checkpoint`, pushes them to their team registry, and registers one with a checkpoint whose source is an import from that store. It becomes `Completed` without any capture, and can be restored like any other checkpoint.

**Why this priority**: Corvid's cross-cluster workflow; useful but builds on stores and restore.

**Independent Test**: Push a runtime-produced archive to a namespace store, import it, verify `Completed` with archive and summary filled, then restore it.

**Acceptance Scenarios**:

1. **Given** an archive in the team's store repository, **When** a checkpoint imports it, **Then** status shows archive reference, digest, size and summary (including the recorded security settings) and phase `Completed`.
2. **Given** an import reference that is outside the referenced store's endpoint and repository (or, for the default store, outside the importing namespace's own path), **When** the checkpoint is created, **Then** it is rejected.
3. **Given** an imported archive that is malformed, exceeds the maximum size, or is not a checkpoint artifact, **When** it is imported, **Then** the checkpoint is `Failed` with reason `InvalidArchive` and a specific message.
4. **Given** an imported checkpoint is deleted, **When** deletion completes, **Then** the underlying artifact is left in the store (the cluster did not create it).
5. **Given** an imported archive whose recorded settings exceed the restoring Pod's declared settings, **When** it is restored, **Then** User Story 2 scenario 5 applies.

---

### User Story 8 - Download an archive through the API (Priority: P3)

An authorized user downloads an archive via the API (`kubectl checkpoint download <name> -o file.tar`); the client verifies the digest.

**Why this priority**: Replaces "SSH and scp"; needed for forensics (covered for responders in US3) and debugging.

**Independent Test**: Download a completed checkpoint as `edit` and verify the digest; attempt as `view` and verify denial.

**Acceptance Scenarios**:

1. **Given** a completed non-forensic checkpoint and a user with `edit` or `admin` in its namespace, **When** they download it, **Then** the archive streams and the client verifies it against `status.archive.digest`, failing loudly on mismatch.
2. **Given** a user with only `view`, **When** they request the archive, **Then** access is denied; they can still see the checkpoint object and its status.
3. **Given** the store is unreachable, **When** the download is requested, **Then** the error names the store, the URL and the failure.

---

### User Story 9 - Lifetime management (Priority: P3)

Non-forensic checkpoints expire after their TTL (default 7 days); deleting a checkpoint the cluster wrote also deletes its archive, so no multi-GB artifacts are orphaned. Owners can extend a useful checkpoint's TTL.

**Why this priority**: Cost control for Corvid and Larkspur.

**Independent Test**: Create a checkpoint with a short TTL; verify object and archive are both removed after expiry; extend TTL on another and verify it survives.

**Acceptance Scenarios**:

1. **Given** a completed `Diagnostic` checkpoint with TTL T, **When** T elapses after completion, **Then** the object is deleted and an `ArchiveDeleted` Event is recorded.
2. **Given** a checkpoint whose archive cannot be deleted (store unreachable), **When** it is deleted, **Then** the object remains in deletion with a condition explaining the store error and deletion is retried until it succeeds or an operator intervenes.
3. **Given** a user with `edit`, **When** they change `ttlSecondsAfterCompletion` on a non-forensic checkpoint, **Then** it succeeds; **When** they change any other spec field, **Then** it is rejected.

---

### Edge Cases

- **Source Pod deleted or node lost mid-capture**: the checkpoint is `Failed` (`PodGone` / `NodeLost`) after a configurable capture deadline (default 30 minutes); any partial local file is removed by the node when it next reconciles.
- **No default store configured and no `storeRef`**: the checkpoint is `Failed` with reason `NoDefaultStore` and a message telling the user to set `storeRef` or ask the operator.
- **More than one `ClusterCheckpointStore` marked default**: rejected at validation.
- **Referenced store is `Ready=False` at capture time**: capture still proceeds (forensic captures must not wait on a probe); if the upload fails the checkpoint is `Failed` with the store error, and the local file is removed.
- **Migration capture whose upload fails**: the container is not stopped.
- **Checkpoint deleted while Pods/templates still reference it**: running restored containers are unaffected; new Pods wait with `CheckpointNotReady` and an Event naming the missing checkpoint.
- **Restore grant removed after Pods were created**: existing containers keep running; new Pods referencing it are rejected at creation and, if already admitted but not yet started, fail with `RestoreNotPermitted` at the node.
- **Restoring Pod's image differs from the archive's base image**: fails with `RestoreFailed` (reason detail `ImageMismatch`), showing both image references.
- **Archive records mounts not declared as volumes in the restoring Pod**: treated as exceeding the Pod's settings (`RestoreSettingsExceedPod`).
- **Namespace deletion with forensic holds**: the namespace stays `Terminating` until every hold expires or a cluster operator explicitly releases it; this is intentional and surfaced in the namespace's conditions.
- **Opt-out annotation removed after a request was rejected**: a new checkpoint must be created; failed checkpoints are not retried automatically.
- **Two checkpoints referencing the same artifact (imports of the same digest)**: deleting one does not delete an artifact still referenced by another.
- **Feature gate disabled after use**: new checkpoint objects cannot be created; `restoreFrom` is dropped from new Pods per standard field-gating rules; existing stored objects and archives are left untouched.
- **Kubelet restore disabled on a node (`checkpointRestore.enabled: false`)**: restoring containers on that node fail with `RestoreFailed` and a message naming the node setting.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001**: The system MUST allow a principal authorized to create checkpoint objects in a namespace to capture a named container (regular, init or ephemeral) of a named `Running` Pod in that same namespace, without any node-level permission.
- **FR-002**: The system MUST assign each capture to the node running the Pod and record that node in the checkpoint's status; only that node's agent may perform the capture and update the checkpoint's status.
- **FR-003**: Captures MUST be non-disruptive (the container keeps running) except for `purpose: Migration`, which stops the container only after the archive has been uploaded successfully.
- **FR-004**: The system MUST refuse to capture any Pod annotated `checkpoint.k8s.io/policy: Never`, for every purpose (`Diagnostic`, `Migration`, `Forensic`) and every requester (users, responders, workload controllers), failing with reason `PolicyNever` and writing nothing to node disk or any store. The policy MUST be checked both when the checkpoint is accepted and again on the node immediately before capture.
- **FR-005**: The system MUST allow at most one in-flight capture per container; further requests wait in `Pending` and proceed in creation order.
- **FR-006**: The system MUST report phase (`Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`), node, capture time, archive reference/digest/size, and a summary (base image, runtime, process count, and the recorded user, groups, capabilities, privileged flag, seccomp/AppArmor profiles and mounts) for each checkpoint, plus conditions with specific reasons on failure.
- **FR-007**: The system MUST enforce a configurable maximum archive size (default 64 GiB) for captures and imports.
- **FR-008**: The node MUST remove its local copy of the archive after upload, after failure, and after the capture deadline expires.

**Import**

- **FR-009**: The system MUST allow registering an existing archive from a store as a `Completed` checkpoint without capture, filling archive and summary from the artifact, for archives produced by any CRI runtime that implements container checkpointing.
- **FR-010**: An import reference MUST lie within the referenced store's endpoint and repository; for the default store it MUST lie within the importing namespace's own path. Other references MUST be rejected.
- **FR-011**: Imported archives MUST be validated (artifact type, structure, size) and treated as untrusted input; invalid archives MUST fail with `InvalidArchive`.

**Stores**

- **FR-012**: Namespace admins MUST be able to create stores in their namespace; a checkpoint MAY reference only a store in its own namespace or the cluster default store. Only cluster operators can create or change cluster-scoped stores, and at most one may be the default.
- **FR-013**: Pushes and pulls to a namespace store MUST use the credential Secret named by the store, which MUST be in the store's namespace. Default-store access MUST use operator-supplied credentials that tenants never see; archives in the default store MUST be written under `<endpoint>/<namespace>/<checkpoint-name>`.
- **FR-014**: The system MUST probe every store on creation and at a configurable interval (default 60 s) for reachability, authentication (including the standard registry token flow) and push permission to its repository, with a 10-second timeout per probe.
- **FR-015**: The store's `Ready` condition MUST report the outcome with a specific reason (`AuthFailed`, `Unreachable`, `TLSError`, `PushDenied`, `EndpointNotAllowed`, …) and on failure a message containing the failing URL, HTTP status and up to the first 1 KiB of the response body, with credentials and tokens redacted.
- **FR-016**: Every outbound connection the control plane makes on a user's behalf (probe, token request, import manifest read, archive download) MUST: use HTTPS with the store's CA bundle or system roots; refuse destinations — including after DNS resolution, on every redirect, and for the token-service URL — in loopback, link-local (including cloud metadata), unspecified, and operator-designated cluster-internal ranges, unless the operator allowlists them; and not forward credentials across a redirect to a different host.

**Restore**

- **FR-017**: A container in `containers[]` (including in Pod templates) MUST be able to specify `restoreFrom.checkpoint` (name, optional namespace defaulting to the Pod's), and start from that checkpoint's archive instead of its image entrypoint.
- **FR-018**: Restoring from a checkpoint in another namespace MUST be permitted only when that checkpoint explicitly grants restore to the restoring Pod's namespace. The grant MUST be controlled solely by principals who can modify the checkpoint in its source namespace, and MUST be checked at Pod admission (independent of which principal or controller creates the Pod) and again by the node before restore. Same-namespace restore needs no grant.
- **FR-019**: Forensic checkpoints MUST NOT be restorable.
- **FR-020**: A restored container MUST NOT run with more privilege than the restoring container's spec declares. Before restoring, the node MUST compare the archive's recorded settings (user/groups, capabilities, privileged, seccomp/AppArmor, mounts) with the container's effective declared settings; if the archive exceeds them, the container MUST fail with `RestoreSettingsExceedPod` listing each offending setting. If the archive is equal or less privileged but different, it MUST restore and emit `RestoreSettingsDiffer`. Admission controls (including Pod Security Admission) therefore remain authoritative for what a restored container can do.
- **FR-021**: A container whose checkpoint is not `Completed` MUST wait with reason `CheckpointNotReady`.
- **FR-022**: Environment variables, volumes and the ServiceAccount token MUST come from the restoring Pod's spec.
- **FR-023**: The node MUST fetch the archive from the store recorded in the checkpoint, verify its digest, and cache it per node by digest; cached archives MUST be subject to node disk garbage collection.
- **FR-024**: If restore fails, the container MUST fail with `RestoreFailed` and an actionable message; it MUST NOT fall back to a cold start.
- **FR-025**: The node agent MUST be able to read a checkpoint (and the store credentials it needs) only if the checkpoint is assigned to its node for capture, or is referenced by a Pod bound to its node and that reference is permitted under FR-018.

**Forensics & retention**

- **FR-026**: Creating `purpose: Forensic` checkpoints MUST require a dedicated permission granted by the new `checkpoint-responder` role, not by `edit` or `admin`.
- **FR-027**: Forensic archives MUST be written to an operator-configured cluster store (the forensic store, defaulting to the default store) regardless of `storeRef`, so namespace members cannot delete evidence through their own registry.
- **FR-028**: A forensic checkpoint MUST carry `retainUntil` (default capture time + 90 days, configurable) and the `checkpoint.k8s.io/forensic-hold` finalizer. Until `retainUntil` passes, only the checkpoint controller may remove the finalizer; `retainUntil` may only be extended; no other spec field may change; and the object and archive cannot be deleted.
- **FR-029**: Non-forensic checkpoints MUST be deleted `ttlSecondsAfterCompletion` after completion (default 7 days); TTL MUST NOT apply to forensic checkpoints.
- **FR-030**: Deleting a checkpoint whose archive the cluster wrote MUST delete that archive from its store; archives registered by import, or still referenced by another checkpoint, MUST NOT be deleted.
- **FR-031**: Checkpoint `spec` MUST be immutable after creation except: `ttlSecondsAfterCompletion` (non-forensic), the restore grant (non-forensic), and extending `retainUntil` (forensic, responders only).

**Download & access**

- **FR-032**: The system MUST stream an archive through the API to authorized principals, pulling with the same credentials the node would use and subject to FR-016, and the CLI MUST verify the digest.
- **FR-033**: Default role aggregation MUST be: `view` — read checkpoint objects and stores, **no** archive access; `edit` — all verbs on checkpoints and archive read for non-forensic checkpoints, read stores; `admin` — as `edit` plus all verbs on stores. No default namespace role grants archive access to forensic checkpoints or the forensic permission.
- **FR-034**: The `checkpoint-responder` ClusterRole MUST grant, across all namespaces: get on Pods; create/get/list/watch of checkpoints limited to `purpose: Forensic`; extending `retainUntil` on forensic checkpoints; and archive read for forensic checkpoints only. It MUST NOT allow `Migration` captures, use of namespace stores, or reading non-forensic archives.
- **FR-035**: The existing `nodes/checkpoint` endpoint and its authorization MUST remain unchanged.

**CLI**

- **FR-036**: `kubectl checkpoint` MUST support capturing (`--forensic`, `--retain`, `--migrate`, store selection), and `kubectl checkpoint download <name> -o <file>` with digest verification; errors MUST state what failed and what to do next.

**Rollout & observability**

- **FR-037**: All behavior MUST be behind the `ContainerCheckpointAPI` alpha feature gate (apiserver, controller-manager, kubelet), off by default, requiring `ContainerCheckpoint`; node restore MUST be switchable per node (`checkpointRestore.enabled`, default on when the gate is on).
- **FR-038**: Controller settings MUST be configurable: probe interval (60 s), default TTL (7 d), default forensic retention (90 d), maximum archive size (64 GiB), capture deadline (30 min), forensic store, and the probe destination allowlist.
- **FR-039**: The system MUST expose the metrics `checkpoint_captures_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_bytes`, `checkpoint_restores_total{result}`, `checkpoint_restore_duration_seconds`, `checkpoint_store_probe_total{result}`; Events `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted` on checkpoints and `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`, `RestoreSettingsExceedPod` on Pods; and audit entries for all create/update/delete of new objects and every archive read.

### Key Entities

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Source (a Pod+container in the same namespace, or an import reference in a store), store reference, purpose (`Diagnostic` | `Migration` | `Forensic`), TTL, `retainUntil`, restore grant (list of namespaces allowed to restore it). Status: phase, node, capture time, archive (reference, digest, size), summary (image, runtime, process count, recorded security settings), conditions.
- **CheckpointStore** (namespaced): a team-owned OCI registry location (HTTPS endpoint, repository, credential Secret in the same namespace, optional CA bundle) with a `Ready` condition reflecting the latest probe.
- **ClusterCheckpointStore** (cluster-scoped): operator-owned store; at most one is the default; one is designated (via controller configuration) as the forensic store.
- **Checkpoint archive**: the runtime's unmodified checkpoint output stored as a single OCI artifact; contains process memory, open files, root filesystem diff, recorded runtime configuration and container log. Sensitivity equal to the source namespace's Secrets.
- **restoreFrom** (container field): reference to a checkpoint by name and optional namespace.
- **checkpoint-responder** (ClusterRole): forensic capture, retention extension and forensic archive read across namespaces.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with only namespace `edit` and no node access completes a capture of a running container end-to-end; in the conformance-style test suite, 100% of capture tests pass without any node-level permission or node login.
- **SC-002**: For a workload whose runtime-level restore takes ~14 s (Talon's match server), time from Pod scheduling to container ready using an archive already cached on the node is within 20% of the runtime-level restore time; with an uncached archive, the added time is no more than the archive transfer time.
- **SC-003**: A security responder can go from decision to a preserved, held forensic archive in under 5 minutes for a 4 GiB container (Meridian's baseline: 52 minutes median).
- **SC-004**: A misconfigured store shows `Ready=False` with a reason and the failing URL/status within 90 seconds of creation, and a corrected store shows `Ready=True` within 90 seconds of the fix, in 100% of the test matrix (bad password, SSO page, proxy error, TLS error, unreachable, refused destination).
- **SC-005**: Zero archives are written for opt-out Pods across all purposes, personas and the preemption hook in the test matrix.
- **SC-006**: Zero cross-namespace restores succeed without a grant, and zero restored containers run with settings exceeding their Pod's declared settings, across the test matrix (including crafted imported archives).
- **SC-007**: Zero forensic checkpoints or archives can be deleted, shortened, altered, restored or downloaded by namespace `view`/`edit`/`admin` principals before `retainUntil`.
- **SC-008**: After TTL expiry or deletion, 100% of cluster-written archives are removed from their stores within 10 minutes when the store is reachable.
- **SC-009**: For Corvid's pilot, at least 80% of preempted opted-in Job Pods resume from a migration checkpoint instead of restarting cold.
- **SC-010**: Larkspur sees at least a 50% reduction in store connectivity/authentication support tickets relative to their H2 baseline (38% of registry-integration tickets) during the design-partner beta.

## Assumptions

### Decisions that deviate from the PRD

These were made because the PRD as written conflicts with its own goals (G4–G7) or with existing Kubernetes security boundaries. Each should be confirmed in KEP/API review.

- **D1 — Cross-namespace restore requires an explicit grant from the source namespace (replaces PRD FR-14).** The PRD lets anyone who can create a Pod restore any checkpoint from any namespace. Since an archive contains the source process's memory (database passwords, keys, ServiceAccount tokens), that would let any namespace user read any other namespace's secrets by restoring and exec-ing. The grant is a list on the checkpoint, editable only by its own namespace's writers, and enforced at Pod admission (so it does not matter that controllers create the Pods) and on the node. Talon's flow still works: the staging team grants `match-prod`.
- **D2 — The archive's recorded settings may not exceed the restoring Pod's declared settings (replaces PRD FR-16 "securityContext is informational").** Otherwise Pod Security Admission and admission policies evaluate a spec that the node then ignores, and an imported, hand-crafted archive declaring `privileged` or host mounts yields a privileged container from an `edit` user. Faithful restore (G4) is preserved: the archive's settings are still applied exactly; the Pod must simply declare at least those settings, so admission sees the truth. Mismatch where the archive needs more → `RestoreSettingsExceedPod`, no start.
- **D3 — `policy: Never` applies to Migration captures too (replaces PRD FR-5).** FR-5 contradicted G5 ("not by any controller") and Meridian's hard requirement, and `kubectl checkpoint --migrate` would have been a trivial bypass. Opted-out Pods are evicted and restart cold.
- **D4 — Forensic integrity (tightens PRD FR-20/FR-23, §8).** Forensic creation needs the responder permission; archives go to an operator-controlled forensic store; only extension of `retainUntil` is allowed; only the controller may remove the hold finalizer; namespace roles cannot download or restore forensic archives. Otherwise a namespace `edit` user (possibly the subject of the investigation) could shorten the hold, strip the finalizer, or delete the artifact from their own registry, defeating G6.
- **D5 — `view` does not get archive access (replaces PRD §8 table).** Archives are memory dumps; `view` intentionally excludes Secrets, so granting it archive read would be a privilege escalation. The `pods/log` analogy does not hold. `edit`/`admin` can already read Secrets and exec, so they get archive read for non-forensic checkpoints.
- **D6 — `checkpoint-responder` is limited to forensic actions (narrows PRD §8).** The PRD role could create `Migration` captures (stopping any container cluster-wide), point captures at any namespace store, and read every archive in the cluster. It is narrowed to forensic captures, retention extension and forensic archive read.
- **D7 — Control-plane egress to user-supplied endpoints is restricted (tightens PRD FR-11/12, §7.4).** Probing arbitrary URLs from kube-controller-manager (and streaming from the apiserver), following redirects and token-realm URLs and echoing 1 KiB of the response, is an SSRF primitive into the control-plane network (cloud metadata, internal services). HTTPS only; loopback/link-local/metadata/cluster-internal destinations refused unless allowlisted, checked after DNS resolution and on every redirect and realm URL; credentials not forwarded across hosts; credentials redacted from messages. The 1 KiB diagnostic excerpt is kept, since it is the point of Larkspur's ask and is safe once destinations are restricted.
- **D8 — Import references are scoped to the store (new).** Without this, a tenant could import another namespace's default-store path (or any URL) and the cluster would fetch it with the operator's default-store credentials.
- **D9 — Imported archives are not deleted on checkpoint deletion (refines PRD FR-22).** The cluster did not create them and they may be shared across clusters (Corvid's CI); deleting them would break the cross-cluster workflow. Cluster-written archives are still always deleted.
- **D10 — Forensic checkpoints are not restorable (new).** Restoring a suspected-compromised process into a running cluster is a hazard; analysis happens on downloaded archives in a sandbox.

### PRD open questions, resolved

- **OQ1 (resumable downloads)**: Out of scope for Alpha; large archives can be fetched with standard OCI tooling directly from the store. Revisit for Beta.
- **OQ2 (preemption hook default)**: Opt-in per Job for Alpha; default-on would silently stop containers and push multi-GB archives for Jobs that never asked.
- **OQ3 (established TCP connections)**: Not exposed in Alpha; restored processes see their established connections as broken and must reconnect.
- **OQ4 (naming)**: Keep `ContainerCheckpoint` to avoid confusion with the kubelet's internal checkpoint manager; final name is an API-review item.

### Other assumptions

- The runtime and node support the existing checkpoint capability (containerd ≥ 2.0 or CRI-O ≥ 1.25 with CRIU); restore requires a compatible runtime on the target node; otherwise `RestoreFailed`.
- Volume contents are not captured (N2); live migration (N1), store federation (N3), at-rest encryption (N4) and GPU memory beyond runtime support (N5) are out of scope.
- A restored process carries in memory whatever credentials the source process held, including the source Pod's ServiceAccount token until it expires; granting cross-namespace restore (D1) is therefore documented as equivalent to sharing those credentials.
- The restoring container must use the same base image (by digest) as the captured container.
- Capture proceeds even if the selected store's last probe failed; upload errors surface on the checkpoint.
- Capture deadline defaults to 30 minutes; failed checkpoints are not retried automatically.
- Namespace teams can see that a forensic checkpoint exists in their namespace (it is an ordinary namespaced object), but cannot act on it; hiding it is out of scope for Alpha.
- Namespace deletion is blocked by active forensic holds until they expire or an operator releases them.
- Store credential Secrets use the standard registry-credential Secret type.
- The milestone schedule in the PRD (Alpha in v1.39, code freeze 2027-03-25) is unchanged; D1–D10 add validation and authorization work that must be scoped into the 2027-01-26 and 2027-02-23 milestones.
